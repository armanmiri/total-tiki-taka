# AWS Deployment (Terraform — ECS Fargate)

A ready-to-deploy stack for the predictor API (and optional self-hosted
Langfuse) on ECS Fargate, fronted by an ALB. Inference uses **Amazon Bedrock**,
so there are no GPU tasks and the running cost stays low.

> This stack is intentionally **not applied**. The CI only runs
> `terraform validate`. You run `apply` yourself when ready.

## Files

| File | Contents |
|------|----------|
| `versions.tf` | Terraform + AWS provider pins, default tags, (commented) S3 backend |
| `variables.tf` | All inputs (region, image, sizing, Bedrock model, Langfuse toggle/secret ARN) |
| `network.tf` | VPC, 2 public + 2 private subnets, 1 NAT gateway |
| `alb.tf` | Public ALB + `/health` target group on :8000 |
| `ecs.tf` | Fargate cluster, predictor task/service, IAM (exec + Bedrock task role), ECR repo |
| `langfuse.tf` | Optional self-hosted Langfuse (RDS Postgres + web service skeleton) |
| `outputs.tf` | ALB DNS, ECR URL, cluster name, Langfuse DB endpoint |

## Deploy sequence

```bash
# 0. Authenticate
aws configure        # profile with VPC/ECS/RDS/IAM/ECR permissions
# Request Bedrock access for the model in var.bedrock_model_id (console).

# 1. Create the base stack (ECR repo is created here)
terraform init
terraform plan       # review
terraform apply

# 2. Build & push the image
ECR=$(terraform output -raw ecr_repository_url)
aws ecr get-login-password --region us-west-2 | docker login --username AWS --password-stdin "$ECR"
docker build -f ../docker/Dockerfile -t "$ECR:latest" ../..
docker push "$ECR:latest"

# 3. Point the service at the image and re-apply
terraform apply -var="predictor_image=$ECR:latest"

# 4. Hit it
curl "http://$(terraform output -raw alb_dns_name)/health"
```

## Langfuse on AWS

`var.deploy_langfuse=true` provisions RDS Postgres and the Langfuse-web Fargate
service. Langfuse v3 also needs **ClickHouse + Redis + S3**; those endpoints and
all secrets are injected from a Secrets Manager secret whose ARN you pass via
`var.langfuse_secret_arn`. The expected secret keys are:

```
DATABASE_URL, SALT, ENCRYPTION_KEY, NEXTAUTH_SECRET,
CLICKHOUSE_URL, REDIS_CONNECTION_STRING
```

Reuse your existing managed-datastore pattern rather than standing up new
ClickHouse/Redis here. Set `deploy_langfuse=false` to skip Langfuse entirely and
point the app at an external Langfuse host instead.

## Cost & teardown

- Main cost drivers: the NAT gateway (~hourly), the ALB, and RDS if Langfuse is
  on. Fargate + Bedrock are pay-per-use.
- `terraform destroy` removes everything. `deletion_protection` is off on RDS
  for easy teardown — flip it on for anything real.
