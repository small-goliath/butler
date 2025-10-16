# Google OAuth Client Secret을 위한 Secrets Manager 보안 정보 생성
resource "aws_secretsmanager_secret" "google_client_secret" {
  name        = "${var.project_name}/google-client-secret"
  description = "butler project Google OAuth 2.0 Client Secret"

  tags = {
    Project = var.project_name
  }
}

# Secrets Manager에 Google Client Secret 값 저장
resource "aws_secretsmanager_secret_version" "google_client_secret_value" {
  secret_id     = aws_secretsmanager_secret.google_client_secret.id
  secret_string = var.google_client_secret
}

# JWT Secret Key를 위한 Secrets Manager 보안 정보 생성
resource "aws_secretsmanager_secret" "jwt_secret_key" {
  name        = "${var.project_name}/jwt-secret-key"
  description = "butler project JWT Secret Key"

  tags = {
    Project = var.project_name
  }
}

# Secrets Manager에 JWT Secret Key 값 저장
resource "aws_secretsmanager_secret_version" "jwt_secret_key_value" {
  secret_id     = aws_secretsmanager_secret.jwt_secret_key.id
  secret_string = var.jwt_secret_key
}

# Anthropic API Key를 위한 Secrets Manager 보안 정보 생성
resource "aws_secretsmanager_secret" "anthropic_api_key" {
  name        = "${var.project_name}/anthropic-api-key"
  description = "butler project Anthropic API Key"

  tags = {
    Project = var.project_name
  }
}

# Secrets Manager에 Anthropic API Key 값 저장
resource "aws_secretsmanager_secret_version" "anthropic_api_key_value" {
  secret_id     = aws_secretsmanager_secret.anthropic_api_key.id
  secret_string = var.anthropic_api_key
}
