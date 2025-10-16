# Backend 애플리케이션을 위한 ECR 리포지토리 생성
resource "aws_ecr_repository" "backend" {
  name                 = "${var.project_name}/backend"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  tags = {
    Name = "${var.project_name}-backend-repo"
  }
}

# Frontend 애플리케이션을 위한 ECR 리포지토리 생성
resource "aws_ecr_repository" "frontend" {
  name                 = "${var.project_name}/frontend"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  tags = {
    Name = "${var.project_name}-frontend-repo"
  }
}

# MCP Google Drive를 위한 ECR 리포지토리 생성
resource "aws_ecr_repository" "mcp_google_drive" {
  name                 = "${var.project_name}/mcp-google-drive"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  tags = {
    Name = "${var.project_name}-mcp-google-drive-repo"
  }
}

# MCP Redmine을 위한 ECR 리포지토리 생성
resource "aws_ecr_repository" "mcp_redmine" {
  name                 = "${var.project_name}/mcp-redmine"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  tags = {
    Name = "${var.project_name}-mcp-redmine-repo"
  }
}

# MCP GitLab을 위한 ECR 리포지토리 생성
resource "aws_ecr_repository" "mcp_gitlab" {
  name                 = "${var.project_name}/mcp-gitlab"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  tags = {
    Name = "${var.project_name}-mcp-gitlab-repo"
  }
}
