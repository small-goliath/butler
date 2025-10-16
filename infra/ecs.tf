# ECS 클러스터 생성
resource "aws_ecs_cluster" "main" {
  name = "${var.project_name}-cluster"

  tags = {
    Name = "${var.project_name}-cluster"
  }
}

# CloudWatch 로그 그룹 생성 (Backend)
resource "aws_cloudwatch_log_group" "backend" {
  name = "/ecs/${var.project_name}/backend"
  retention_in_days = 7

  tags = {
    Name = "${var.project_name}-backend-log-group"
  }
}

# CloudWatch 로그 그룹 생성 (Frontend)
resource "aws_cloudwatch_log_group" "frontend" {
  name = "/ecs/${var.project_name}/frontend"
  retention_in_days = 7

  tags = {
    Name = "${var.project_name}-frontend-log-group"
  }
}

# Backend ECS 작업 정의
resource "aws_ecs_task_definition" "backend" {
  family                   = "${var.project_name}-backend-task"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "256"  # 0.25 vCPU (HTTP/SSE 방식으로 변경되어 감소)
  memory                   = "512"  # 512 MiB (HTTP/SSE 방식으로 변경되어 감소)
  execution_role_arn       = aws_iam_role.ecs_task_execution_role.arn

  # 컨테이너 정의
  container_definitions = jsonencode([
    {
      name  = "${var.project_name}-backend-container"
      image = "${aws_ecr_repository.backend.repository_url}:latest"
      portMappings = [
        {
          containerPort = 8000
          hostPort      = 8000
        }
      ]
      environment = [
        { name = "PROJECT_NAME", value = "butler" },
        { name = "LOGGER_CONFIG_PATH", value = "/app/.config/logging.conf" },
        { name = "LLM_HOST", value = "http://10.32.3.155:11434" },
        { name = "LLM_MODEL", value = "claude-3-5-sonnet-20241022" },
        { name = "LLM_TEMPERATURE", value = "0.1" },
        { name = "LLM_PROVIDER", value = "claude" },
        { name = "REDMINE_HOST", value = "https://your.redmine.host.com" },
        { name = "GITLAB_HOST", value = "https://your.gitlab.host.com" },
        { name = "FRONTEND_HOST", value = "http://${aws_lb.main.dns_name}" },
        { name = "BACKEND_CORS_ORIGINS", value = "http://${aws_lb.main.dns_name}" },
        { name = "GOOGLE_CLIENT_ID", value = var.google_client_id },
        { name = "GOOGLE_REDIRECT_URI", value = "http://${aws_lb.main.dns_name}/oauth/callback" },
        { name = "ALGORITHM", value = "HS256" },
        { name = "ACCESS_TOKEN_EXPIRE_MINUTES", value = "1440" }
      ]
      secrets = [
        {
          name      = "SECRET_KEY"
          valueFrom = aws_secretsmanager_secret.jwt_secret_key.arn
        },
        {
          name      = "GOOGLE_CLIENT_SECRET"
          valueFrom = aws_secretsmanager_secret.google_client_secret.arn
        },
        {
          name      = "ANTHROPIC_API_KEY"
          valueFrom = aws_secretsmanager_secret.anthropic_api_key.arn
        }
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.backend.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "ecs"
        }
      }
    }
  ])
}

# Backend ECS 서비스 생성
resource "aws_ecs_service" "backend" {
  name            = "${var.project_name}-backend-service"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.backend.arn
  desired_count   = 1
  launch_type     = "FARGATE"

  network_configuration {
    subnets         = aws_subnet.private[*].id
    security_groups = [aws_security_group.ecs_service.id]
  }

  service_registries {
    registry_arn = aws_service_discovery_service.backend.arn
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.backend.arn
    container_name   = "${var.project_name}-backend-container"
    container_port   = 8000
  }

  depends_on = [
    aws_lb_listener.frontend_http,
    aws_ecs_service.mcp_redmine,
    aws_ecs_service.mcp_google_drive,
    aws_ecs_service.mcp_gitlab
  ]
}

# Frontend ECS 작업 정의
resource "aws_ecs_task_definition" "frontend" {
  family                   = "${var.project_name}-frontend-task"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "256"
  memory                   = "512"
  execution_role_arn       = aws_iam_role.ecs_task_execution_role.arn

  container_definitions = jsonencode([
    {
      name  = "${var.project_name}-frontend-container"
      image = "${aws_ecr_repository.frontend.repository_url}:latest"
      portMappings = [
        {
          containerPort = 80
          hostPort      = 80
        }
      ]
      environment = [
        { name = "VITE_BACKEND_HOST", value = "http://${aws_lb.main.dns_name}" }
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.frontend.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "ecs"
        }
      }
    }
  ])
}

# Frontend ECS 서비스 생성
resource "aws_ecs_service" "frontend" {
  name            = "${var.project_name}-frontend-service"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.frontend.arn
  desired_count   = 1
  launch_type     = "FARGATE"

  network_configuration {
    subnets         = aws_subnet.public[*].id
    security_groups = [aws_security_group.ecs_service.id]
    assign_public_ip = true
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.frontend.arn
    container_name   = "${var.project_name}-frontend-container"
    container_port   = 80
  }

  depends_on = [aws_lb_listener.frontend_http]
}

# Private DNS 네임스페이스
resource "aws_service_discovery_private_dns_namespace" "main" {
  name = "${var.project_name}.local"
  vpc  = aws_vpc.main.id
}

resource "aws_service_discovery_service" "backend" {
  name = "backend"

  dns_config {
    namespace_id = aws_service_discovery_private_dns_namespace.main.id

    dns_records {
      ttl  = 10
      type = "A"
    }

    routing_policy = "MULTIVALUE"
  }
}

# CloudWatch 로그 그룹 생성 (MCP Google Drive)
resource "aws_cloudwatch_log_group" "mcp_google_drive" {
  name = "/ecs/${var.project_name}/mcp-google-drive"
  retention_in_days = 7

  tags = {
    Name = "${var.project_name}-mcp-google-drive-log-group"
  }
}

# CloudWatch 로그 그룹 생성 (MCP Redmine)
resource "aws_cloudwatch_log_group" "mcp_redmine" {
  name = "/ecs/${var.project_name}/mcp-redmine"
  retention_in_days = 7

  tags = {
    Name = "${var.project_name}-mcp-redmine-log-group"
  }
}

# MCP Google Drive ECS 작업 정의 (HTTP/SSE 서버)
resource "aws_ecs_task_definition" "mcp_google_drive" {
  family                   = "${var.project_name}-mcp-google-drive-task"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "256"
  memory                   = "512"
  execution_role_arn       = aws_iam_role.ecs_task_execution_role.arn

  container_definitions = jsonencode([
    {
      name  = "${var.project_name}-mcp-google-drive-container"
      image = "${aws_ecr_repository.mcp_google_drive.repository_url}:latest"
      portMappings = [
        {
          containerPort = 8080
          hostPort      = 8080
          protocol      = "tcp"
        }
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.mcp_google_drive.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "ecs"
        }
      }
    }
  ])
}

# MCP Google Drive ECS 서비스 생성
resource "aws_ecs_service" "mcp_google_drive" {
  name            = "${var.project_name}-mcp-google-drive-service"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.mcp_google_drive.arn
  desired_count   = 1
  launch_type     = "FARGATE"

  network_configuration {
    subnets         = aws_subnet.private[*].id
    security_groups = [aws_security_group.ecs_service.id]
  }

  service_registries {
    registry_arn = aws_service_discovery_service.mcp_google_drive.arn
  }
}

# MCP Redmine ECS 작업 정의 (HTTP/SSE 서버)
resource "aws_ecs_task_definition" "mcp_redmine" {
  family                   = "${var.project_name}-mcp-redmine-task"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "256"
  memory                   = "512"
  execution_role_arn       = aws_iam_role.ecs_task_execution_role.arn

  container_definitions = jsonencode([
    {
      name  = "${var.project_name}-mcp-redmine-container"
      image = "${aws_ecr_repository.mcp_redmine.repository_url}:latest"
      portMappings = [
        {
          containerPort = 8080
          hostPort      = 8080
          protocol      = "tcp"
        }
      ]
      environment = [
        { name = "REDMINE_HOST", value = "https://your.redmine.host.com/" }
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.mcp_redmine.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "ecs"
        }
      }
    }
  ])
}

# MCP Redmine ECS 서비스 생성
resource "aws_ecs_service" "mcp_redmine" {
  name            = "${var.project_name}-mcp-redmine-service"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.mcp_redmine.arn
  desired_count   = 1
  launch_type     = "FARGATE"

  network_configuration {
    subnets         = aws_subnet.private[*].id
    security_groups = [aws_security_group.ecs_service.id]
  }

  service_registries {
    registry_arn = aws_service_discovery_service.mcp_redmine.arn
  }
}

# Service Discovery for MCP services
resource "aws_service_discovery_service" "mcp_google_drive" {
  name = "mcp-google-drive"

  dns_config {
    namespace_id = aws_service_discovery_private_dns_namespace.main.id

    dns_records {
      ttl  = 10
      type = "A"
    }

    routing_policy = "MULTIVALUE"
  }
}

resource "aws_service_discovery_service" "mcp_redmine" {
  name = "mcp-redmine"

  dns_config {
    namespace_id = aws_service_discovery_private_dns_namespace.main.id

    dns_records {
      ttl  = 10
      type = "A"
    }

    routing_policy = "MULTIVALUE"
  }
}

# CloudWatch 로그 그룹 생성 (MCP GitLab)
resource "aws_cloudwatch_log_group" "mcp_gitlab" {
  name = "/ecs/${var.project_name}/mcp-gitlab"
  retention_in_days = 7

  tags = {
    Name = "${var.project_name}-mcp-gitlab-log-group"
  }
}

# MCP GitLab ECS 작업 정의 (HTTP/SSE 서버)
resource "aws_ecs_task_definition" "mcp_gitlab" {
  family                   = "${var.project_name}-mcp-gitlab-task"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "256"
  memory                   = "512"
  execution_role_arn       = aws_iam_role.ecs_task_execution_role.arn

  container_definitions = jsonencode([
    {
      name  = "${var.project_name}-mcp-gitlab-container"
      image = "${aws_ecr_repository.mcp_gitlab.repository_url}:latest"
      portMappings = [
        {
          containerPort = 8080
          hostPort      = 8080
          protocol      = "tcp"
        }
      ]
      environment = [
        { name = "GITLAB_HOST", value = "https://your.gitlab.host.com/" }
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          "awslogs-group"         = aws_cloudwatch_log_group.mcp_gitlab.name
          "awslogs-region"        = var.aws_region
          "awslogs-stream-prefix" = "ecs"
        }
      }
    }
  ])
}

# MCP GitLab ECS 서비스 생성
resource "aws_ecs_service" "mcp_gitlab" {
  name            = "${var.project_name}-mcp-gitlab-service"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.mcp_gitlab.arn
  desired_count   = 1
  launch_type     = "FARGATE"

  network_configuration {
    subnets         = aws_subnet.private[*].id
    security_groups = [aws_security_group.ecs_service.id]
  }

  service_registries {
    registry_arn = aws_service_discovery_service.mcp_gitlab.arn
  }
}

# Service Discovery for MCP GitLab
resource "aws_service_discovery_service" "mcp_gitlab" {
  name = "mcp-gitlab"

  dns_config {
    namespace_id = aws_service_discovery_private_dns_namespace.main.id

    dns_records {
      ttl  = 10
      type = "A"
    }

    routing_policy = "MULTIVALUE"
  }
}
