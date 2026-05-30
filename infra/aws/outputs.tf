output "alb_dns_name" {
  description = "Public DNS of the load balancer (predictor API on :80/health)."
  value       = aws_lb.main.dns_name
}

output "ecr_repository_url" {
  description = "Push the predictor image here, then set var.predictor_image."
  value       = aws_ecr_repository.app.repository_url
}

output "ecs_cluster" {
  value = aws_ecs_cluster.main.name
}

output "langfuse_db_endpoint" {
  description = "Langfuse RDS endpoint (only when deploy_langfuse=true)."
  value       = var.deploy_langfuse ? aws_db_instance.langfuse[0].endpoint : "(langfuse disabled)"
}
