# Self-hosted Langfuse on Fargate (optional, gated by var.deploy_langfuse).
#
# Langfuse v3 needs Postgres + ClickHouse + Redis + S3. This file provisions the
# Postgres (RDS) and the Langfuse-web Fargate service skeleton, and documents the
# remaining datastore wiring as a clearly-marked contract. ClickHouse/Redis are
# left as inputs because, for production, you'll likely reuse the same managed
# datastores pattern already running in the Argus Langfuse stack (ECS Fargate,
# rewards-dev us-west-2) rather than stand up brand-new ones here.
#
# IMPORTANT (data-loss prevention): SALT + ENCRYPTION_KEY + NEXTAUTH_SECRET must
# come from a STABLE Secrets Manager secret. Rotating them makes stored traces
# unreadable. Pass the secret ARN via var.langfuse_secret_arn.

locals {
  langfuse_enabled = var.deploy_langfuse ? 1 : 0
}

# --- Postgres (RDS) for Langfuse metadata ---
resource "aws_db_subnet_group" "langfuse" {
  count      = local.langfuse_enabled
  name       = "${var.project}-langfuse-db-subnets"
  subnet_ids = aws_subnet.private[*].id
}

resource "aws_security_group" "langfuse_db" {
  count       = local.langfuse_enabled
  name        = "${var.project}-langfuse-db-sg"
  description = "Langfuse web -> Postgres"
  vpc_id      = aws_vpc.main.id

  ingress {
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [aws_security_group.langfuse_web[0].id]
  }
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_db_instance" "langfuse" {
  count                       = local.langfuse_enabled
  identifier                  = "${var.project}-langfuse"
  engine                      = "postgres"
  engine_version              = "16"
  instance_class              = "db.t4g.micro"
  allocated_storage           = 20
  db_name                     = "langfuse"
  username                    = "langfuse"
  manage_master_user_password = true # stored in Secrets Manager by RDS
  db_subnet_group_name        = aws_db_subnet_group.langfuse[0].name
  vpc_security_group_ids      = [aws_security_group.langfuse_db[0].id]
  skip_final_snapshot         = true
  deletion_protection         = false # flip to true for real prod
}

# --- Langfuse web service ---
resource "aws_security_group" "langfuse_web" {
  count       = local.langfuse_enabled
  name        = "${var.project}-langfuse-web-sg"
  description = "ALB -> Langfuse web"
  vpc_id      = aws_vpc.main.id

  ingress {
    from_port       = 3000
    to_port         = 3000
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

resource "aws_cloudwatch_log_group" "langfuse" {
  count             = local.langfuse_enabled
  name              = "/ecs/${var.project}/langfuse"
  retention_in_days = 14
}

resource "aws_ecs_task_definition" "langfuse" {
  count                    = local.langfuse_enabled
  family                   = "${var.project}-langfuse"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 1024
  memory                   = 2048
  execution_role_arn       = aws_iam_role.execution.arn
  task_role_arn            = aws_iam_role.task.arn

  container_definitions = jsonencode([
    {
      name         = "langfuse-web"
      image        = var.langfuse_image
      essential    = true
      portMappings = [{ containerPort = 3000, protocol = "tcp" }]
      # Non-secret config inline; secrets injected from Secrets Manager. The
      # ClickHouse/Redis/S3 endpoints are passed as TF vars or secret keys —
      # see variables.tf and the SETUP doc for the exact contract.
      environment = [
        { name = "NEXTAUTH_URL", value = "http://${aws_lb.main.dns_name}:3000" },
      ]
      secrets = var.langfuse_secret_arn == "" ? [] : [
        { name = "DATABASE_URL", valueFrom = "${var.langfuse_secret_arn}:DATABASE_URL::" },
        { name = "SALT", valueFrom = "${var.langfuse_secret_arn}:SALT::" },
        { name = "ENCRYPTION_KEY", valueFrom = "${var.langfuse_secret_arn}:ENCRYPTION_KEY::" },
        { name = "NEXTAUTH_SECRET", valueFrom = "${var.langfuse_secret_arn}:NEXTAUTH_SECRET::" },
        { name = "CLICKHOUSE_URL", valueFrom = "${var.langfuse_secret_arn}:CLICKHOUSE_URL::" },
        { name = "REDIS_CONNECTION_STRING", valueFrom = "${var.langfuse_secret_arn}:REDIS_CONNECTION_STRING::" },
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.langfuse[0].name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "langfuse"
        }
      }
    }
  ])
}

resource "aws_ecs_service" "langfuse" {
  count           = local.langfuse_enabled
  name            = "${var.project}-langfuse"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.langfuse[0].arn
  desired_count   = 1
  launch_type     = "FARGATE"

  network_configuration {
    subnets         = aws_subnet.private[*].id
    security_groups = [aws_security_group.langfuse_web[0].id]
  }
}
