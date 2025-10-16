variable "aws_region" {
  description = "배포할 AWS 리전"
  type        = string
  default     = "ap-northeast-2"
}

variable "project_name" {
  description = "프로젝트 이름 (리소스 태깅에 사용)"
  type        = string
  default     = "butler"
}

variable "vpc_cidr" {
  description = "VPC의 CIDR 블록"
  type        = string
  default     = "10.0.0.0/16"
}

variable "public_subnet_cidrs" {
  description = "Public 서브넷의 CIDR 블록 리스트"
  type        = list(string)
  default     = ["10.0.1.0/24", "10.0.2.0/24"]
}

variable "private_subnet_cidrs" {
  description = "Private 서브넷의 CIDR 블록 리스트"
  type        = list(string)
  default     = ["10.0.101.0/24", "10.0.102.0/24"]
}

variable "google_client_id" {
  description = "Google OAuth 2.0 클라이언트 ID"
  type        = string
}

variable "google_client_secret" {
  description = "Google OAuth 2.0 클라이언트 시크릿"
  type        = string
  sensitive   = true
}

variable "jwt_secret_key" {
  description = "JWT 토큰 서명에 사용할 비밀 키"
  type        = string
  sensitive   = true
}

variable "anthropic_api_key" {
  description = "Anthropic API 키"
  type        = string
  sensitive   = true
}
