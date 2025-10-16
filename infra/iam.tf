# ECS Task 실행을 위한 IAM 역할
resource "aws_iam_role" "ecs_task_execution_role" {
  name = "${var.project_name}-ecs-task-execution-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17",
    Statement = [
      {
        Action = "sts:AssumeRole",
        Effect = "Allow",
        Principal = {
          Service = "ecs-tasks.amazonaws.com"
        }
      }
    ]
  })

  tags = {
    Name = "${var.project_name}-ecs-task-execution-role"
  }
}

# AWS에서 관리하는 기본 ECS Task 실행 정책 연결
resource "aws_iam_role_policy_attachment" "ecs_task_execution_role_policy" {
  role       = aws_iam_role.ecs_task_execution_role.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

# Secrets Manager 접근을 위한 인라인 정책을 역할에 직접 연결
resource "aws_iam_role_policy" "secrets_manager_access_inline" {
  name = "${var.project_name}-secrets-manager-access-inline-policy"
  role = aws_iam_role.ecs_task_execution_role.id

  policy = jsonencode({
    Version = "2012-10-17",
    Statement = [
      {
        Effect = "Allow",
        Action = [
          "secretsmanager:GetSecretValue"
        ],
        Resource = [
          aws_secretsmanager_secret.google_client_secret.arn,
          aws_secretsmanager_secret.jwt_secret_key.arn,
          aws_secretsmanager_secret.anthropic_api_key.arn
        ]
      }
    ]
  })
}

# ECS Task를 위한 IAM 역할 (Docker 실행 권한 포함)
resource "aws_iam_role" "ecs_task_role" {
  name = "${var.project_name}-ecs-task-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17",
    Statement = [
      {
        Action = "sts:AssumeRole",
        Effect = "Allow",
        Principal = {
          Service = "ecs-tasks.amazonaws.com"
        }
      }
    ]
  })

  tags = {
    Name = "${var.project_name}-ecs-task-role"
  }
}

# Docker 실행을 위한 정책 (현재 MCP는 Docker-in-Docker 방식이므로 추가하지 않음)
# MCP 서버들이 별도 서비스로 실행되므로 Docker 실행 권한은 필요 없음
