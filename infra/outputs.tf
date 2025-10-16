output "backend_ecr_repository_url" {
  description = "Backend ECR 리포지토리 URL"
  value       = aws_ecr_repository.backend.repository_url
}

output "frontend_ecr_repository_url" {
  description = "Frontend ECR 리포지토리 URL"
  value       = aws_ecr_repository.frontend.repository_url
}

output "mcp_google_drive_ecr_repository_url" {
  description = "MCP Google Drive ECR 리포지토리 URL"
  value       = aws_ecr_repository.mcp_google_drive.repository_url
}

output "mcp_redmine_ecr_repository_url" {
  description = "MCP Redmine ECR 리포지토리 URL"
  value       = aws_ecr_repository.mcp_redmine.repository_url
}

output "alb_dns_name" {
  description = "Application Load Balancer의 DNS 이름 (Frontend 접속 주소)"
  value       = aws_lb.main.dns_name
}

output "ecs_cluster_name" {
  description = "ECS 클러스터 이름"
  value       = aws_ecs_cluster.main.name
}

output "backend_ecs_service_name" {
  description = "Backend ECS 서비스 이름"
  value       = aws_ecs_service.backend.name
}

output "frontend_ecs_service_name" {
  description = "Frontend ECS 서비스 이름"
  value       = aws_ecs_service.frontend.name
}

output "mcp_google_drive_ecs_service_name" {
  description = "MCP Google Drive ECS 서비스 이름"
  value       = aws_ecs_service.mcp_google_drive.name
}

output "mcp_redmine_ecs_service_name" {
  description = "MCP Redmine ECS 서비스 이름"
  value       = aws_ecs_service.mcp_redmine.name
}
