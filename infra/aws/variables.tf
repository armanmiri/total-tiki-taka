variable "aws_region" {
  description = "AWS region for all resources."
  type        = string
  default     = "us-west-2"
}

variable "project" {
  description = "Name prefix for all resources."
  type        = string
  default     = "total-tiki-taka"
}

variable "vpc_cidr" {
  type    = string
  default = "10.20.0.0/16"
}

variable "predictor_image" {
  description = "ECR image URI for the predictor API (built from infra/docker/Dockerfile)."
  type        = string
  default     = "PLACEHOLDER.dkr.ecr.us-west-2.amazonaws.com/total-tiki-taka:latest"
}

variable "predictor_desired_count" {
  type    = number
  default = 1
}

variable "predictor_cpu" {
  type    = number
  default = 512
}

variable "predictor_memory" {
  type    = number
  default = 1024
}

variable "bedrock_model_id" {
  description = "Bedrock model used for inference on AWS."
  type        = string
  default     = "anthropic.claude-3-5-haiku-20241022-v1:0"
}

variable "deploy_langfuse" {
  description = "Whether to deploy a self-hosted Langfuse service on Fargate."
  type        = bool
  default     = true
}

variable "langfuse_image" {
  type    = string
  default = "langfuse/langfuse:3"
}

# Secrets are read from AWS Secrets Manager at runtime (ARNs passed in), never
# hardcoded. See langfuse.tf for which secret keys are expected.
variable "langfuse_secret_arn" {
  description = "ARN of a Secrets Manager secret holding Langfuse SALT/ENCRYPTION_KEY/NEXTAUTH_SECRET and DB creds."
  type        = string
  default     = ""
}
