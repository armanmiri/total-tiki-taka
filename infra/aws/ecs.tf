# ECS Fargate cluster + the predictor API service.
# Inference on AWS uses Bedrock (no GPU tasks), so this stays cheap.

resource "aws_ecs_cluster" "main" {
  name = "${var.project}-cluster"
  setting {
    name  = "containerInsights"
    value = "enabled"
  }
}

resource "aws_cloudwatch_log_group" "predictor" {
  name              = "/ecs/${var.project}/predictor"
  retention_in_days = 14
}

# --- task execution role (pull image, write logs) ---
data "aws_iam_policy_document" "ecs_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "execution" {
  name               = "${var.project}-exec-role"
  assume_role_policy = data.aws_iam_policy_document.ecs_assume.json
}

resource "aws_iam_role_policy_attachment" "execution" {
  role       = aws_iam_role.execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

# --- task role (app permissions: invoke Bedrock) ---
resource "aws_iam_role" "task" {
  name               = "${var.project}-task-role"
  assume_role_policy = data.aws_iam_policy_document.ecs_assume.json
}

data "aws_iam_policy_document" "bedrock" {
  statement {
    actions   = ["bedrock:InvokeModel"]
    resources = ["*"]
  }
}

resource "aws_iam_role_policy" "bedrock" {
  name   = "${var.project}-bedrock-invoke"
  role   = aws_iam_role.task.id
  policy = data.aws_iam_policy_document.bedrock.json
}

# --- service security group ---
resource "aws_security_group" "predictor" {
  name        = "${var.project}-predictor-sg"
  description = "ALB -> predictor tasks"
  vpc_id      = aws_vpc.main.id

  ingress {
    from_port       = 8000
    to_port         = 8000
    protocol        = "tcp"
    security_groups = [aws_security_group.alb.id]
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# --- task definition ---
resource "aws_ecs_task_definition" "predictor" {
  family                   = "${var.project}-predictor"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = var.predictor_cpu
  memory                   = var.predictor_memory
  execution_role_arn       = aws_iam_role.execution.arn
  task_role_arn            = aws_iam_role.task.arn

  container_definitions = jsonencode([
    {
      name         = "predictor"
      image        = var.predictor_image
      essential    = true
      portMappings = [{ containerPort = 8000, protocol = "tcp" }]
      environment = [
        { name = "DEPLOY_ENV", value = "aws" },
        { name = "AWS_REGION", value = var.aws_region },
        { name = "BEDROCK_MODEL_ID", value = var.bedrock_model_id },
        { name = "LANGFUSE_HOST", value = var.deploy_langfuse ? "http://${aws_lb.main.dns_name}:3000" : "" },
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.predictor.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "predictor"
        }
      }
    }
  ])
}

resource "aws_ecs_service" "predictor" {
  name            = "${var.project}-predictor"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.predictor.arn
  desired_count   = var.predictor_desired_count
  launch_type     = "FARGATE"

  network_configuration {
    subnets         = aws_subnet.private[*].id
    security_groups = [aws_security_group.predictor.id]
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.predictor.arn
    container_name   = "predictor"
    container_port   = 8000
  }

  depends_on = [aws_lb_listener.http]
}

# Container registry for the image referenced by var.predictor_image.
resource "aws_ecr_repository" "app" {
  name                 = var.project
  image_tag_mutability = "MUTABLE"
  image_scanning_configuration {
    scan_on_push = true
  }
}
