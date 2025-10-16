pipeline {
    agent {
        docker {
            image 'amazon/aws-cli:latest'
            args '--entrypoint=""'
        }
    }

    parameters {
        string(name: 'IMAGE_TAG', defaultValue: 'latest', description: '배포할 Docker 이미지의 태그')
        booleanParam(name: 'DEBUG_MODE', defaultValue: false, description: '디버깅 모드 (순차 실행)')
        choice(name: 'DEPLOY_TARGET', choices: ['all', 'backend', 'frontend', 'mcp-gdrive', 'mcp-redmine', 'mcp-gitlab'], description: '배포할 서비스 선택')
    }

    environment {
        AWS_REGION                    = 'ap-northeast-2'
        AWS_ACCOUNT_ID                = '851725558253'
        ECR_BACKEND_REPO_NAME         = 'butler/backend'
        ECR_FRONTEND_REPO_NAME        = 'butler/frontend'
        ECR_MCP_GDRIVE_REPO_NAME      = 'butler/mcp-google-drive'
        ECR_MCP_REDMINE_REPO_NAME     = 'butler/mcp-redmine'
        ECR_MCP_GITLAB_REPO_NAME      = 'butler/mcp-gitlab'
        ECS_CLUSTER_NAME              = 'butler-cluster'
        ECS_BACKEND_SERVICE_NAME      = 'butler-backend-service'
        ECS_FRONTEND_SERVICE_NAME     = 'butler-frontend-service'
        ECS_MCP_GDRIVE_SERVICE_NAME   = 'butler-mcp-google-drive-service'
        ECS_MCP_REDMINE_SERVICE_NAME  = 'butler-mcp-redmine-service'
        ECS_MCP_GITLAB_SERVICE_NAME   = 'butler-mcp-gitlab-service'
        AWS_CREDENTIALS_ID            = 'butler-ECS'
    }

    stages {
        stage('ECS 배포') {
            when {
                anyOf {
                    expression { params.DEPLOY_TARGET == 'all' }
                    expression { params.DEPLOY_TARGET == 'backend' }
                    expression { params.DEPLOY_TARGET == 'frontend' }
                    expression { params.DEPLOY_TARGET == 'mcp-gdrive' }
                    expression { params.DEPLOY_TARGET == 'mcp-redmine' }
                    expression { params.DEPLOY_TARGET == 'mcp-gitlab' }
                }
            }
            parallel {
                stage('backend ECS 배포') {
                    when {
                        anyOf {
                            expression { params.DEPLOY_TARGET == 'all' }
                            expression { params.DEPLOY_TARGET == 'backend' }
                        }
                    }
                    steps {
                        script {
                            deployECSService(
                                serviceName: ECS_BACKEND_SERVICE_NAME,
                                repoName: ECR_BACKEND_REPO_NAME,
                                imageTag: params.IMAGE_TAG
                            )
                        }
                    }
                }

                stage('frontend ECS 배포') {
                    when {
                        anyOf {
                            expression { params.DEPLOY_TARGET == 'all' }
                            expression { params.DEPLOY_TARGET == 'frontend' }
                        }
                    }
                    steps {
                        script {
                            deployECSService(
                                serviceName: ECS_FRONTEND_SERVICE_NAME,
                                repoName: ECR_FRONTEND_REPO_NAME,
                                imageTag: params.IMAGE_TAG
                            )
                        }
                    }
                }

                stage('MCP Google Drive ECS 배포') {
                    when {
                        anyOf {
                            expression { params.DEPLOY_TARGET == 'all' }
                            expression { params.DEPLOY_TARGET == 'mcp-gdrive' }
                        }
                    }
                    steps {
                        script {
                            deployECSService(
                                serviceName: ECS_MCP_GDRIVE_SERVICE_NAME,
                                repoName: ECR_MCP_GDRIVE_REPO_NAME,
                                imageTag: params.IMAGE_TAG
                            )
                        }
                    }
                }

                stage('MCP Redmine ECS 배포') {
                    when {
                        anyOf {
                            expression { params.DEPLOY_TARGET == 'all' }
                            expression { params.DEPLOY_TARGET == 'mcp-redmine' }
                        }
                    }
                    steps {
                        script {
                            deployECSService(
                                serviceName: ECS_MCP_REDMINE_SERVICE_NAME,
                                repoName: ECR_MCP_REDMINE_REPO_NAME,
                                imageTag: params.IMAGE_TAG
                            )
                        }
                    }
                }

                stage('MCP GitLab ECS 배포') {
                    when {
                        anyOf {
                            expression { params.DEPLOY_TARGET == 'all' }
                            expression { params.DEPLOY_TARGET == 'mcp-gitlab' }
                        }
                    }
                    steps {
                        script {
                            deployECSService(
                                serviceName: ECS_MCP_GITLAB_SERVICE_NAME,
                                repoName: ECR_MCP_GITLAB_REPO_NAME,
                                imageTag: params.IMAGE_TAG
                            )
                        }
                    }
                }
            }
        }
    }

    post {
        always {
            script {
                echo "배포 파이프라인이 종료되었습니다."
            }
        }
        success {
            script {
                echo "ECS 배포가 성공적으로 요청되었습니다."
                echo "ECS 콘솔에서 서비스의 상태 변화를 확인하세요."
            }
        }
        failure {
            script {
                echo "ECS 배포 요청에 실패했습니다."
            }
        }
    }
}

def deployECSService(Map config) {
    withCredentials([aws(credentialsId: AWS_CREDENTIALS_ID)]) {
        def serviceName = config.serviceName
        def repoName = config.repoName
        def imageTag = config.imageTag
        def newImage = "${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${repoName}:${imageTag}"

        try {
            echo "=== 시작: ${serviceName} 배포 ==="
            sh """
            set -e
            set -x  # 실행되는 명령어들 출력
            echo "========================================="
            echo "Starting deployment for ${serviceName}"
            echo "Image: ${newImage}"
            echo "Region: ${AWS_REGION}"
            echo "Cluster: ${ECS_CLUSTER_NAME}"
            echo "========================================="

            # AWS CLI 버전 확인
            echo "AWS CLI Version:"
            aws --version || echo "AWS CLI not found"

            # jq 설치 (JSON 파싱용)
            echo "Installing jq for JSON parsing..."
            apk add --no-cache jq 2>/dev/null || echo "jq installation skipped"

            # 클러스터 존재 여부 확인
            echo "[STEP 1/6] Checking if cluster ${ECS_CLUSTER_NAME} exists..."
            echo "🔧 Executing: aws ecs describe-clusters --region ${AWS_REGION} --clusters ${ECS_CLUSTER_NAME}"

            if ! CLUSTER_OUTPUT=\$(aws ecs describe-clusters --region ${AWS_REGION} --clusters ${ECS_CLUSTER_NAME} 2>&1); then
                echo "❌ ERROR: AWS CLI command failed"
                echo "Output: \${CLUSTER_OUTPUT}"
                exit 1
            fi

            echo "AWS CLI output received successfully"
            CLUSTER_STATUS=\$(echo "\${CLUSTER_OUTPUT}" | jq -r '.clusters[0].status' 2>/dev/null || echo "NOT_FOUND")
            echo "Cluster status: \${CLUSTER_STATUS}"

            if [ "\${CLUSTER_STATUS}" != "ACTIVE" ]; then
                echo "❌ ERROR: Cluster ${ECS_CLUSTER_NAME} does not exist or is not active"
                echo "Full cluster info:"
                echo "\${CLUSTER_OUTPUT}"
                exit 1
            fi
            echo "✅ STEP 1 완료: Cluster is ACTIVE"

            # 서비스 존재 여부 확인
            echo "[STEP 2/6] Checking if service ${serviceName} exists..."
            echo "🔧 Executing: aws ecs describe-services --region ${AWS_REGION} --cluster ${ECS_CLUSTER_NAME} --services ${serviceName}"

            if ! SERVICE_OUTPUT=\$(aws ecs describe-services --region ${AWS_REGION} --cluster ${ECS_CLUSTER_NAME} --services ${serviceName} 2>&1); then
                echo "❌ ERROR: AWS CLI command failed"
                echo "Output: \${SERVICE_OUTPUT}"
                exit 1
            fi

            echo "AWS CLI output received successfully"
            SERVICE_STATUS=\$(echo "\${SERVICE_OUTPUT}" | jq -r '.services[0].status' 2>/dev/null || echo "NOT_FOUND")
            echo "Service status: \${SERVICE_STATUS}"

            if [ "\${SERVICE_STATUS}" != "ACTIVE" ]; then
                echo "❌ ERROR: Service ${serviceName} does not exist or is not active"
                echo "Full service info:"
                echo "\${SERVICE_OUTPUT}"
                echo ""
                echo "Available services in cluster:"
                aws ecs list-services --region ${AWS_REGION} --cluster ${ECS_CLUSTER_NAME} --query 'serviceArns' --output table || echo "No services found"
                exit 1
            fi
            echo "✅ STEP 2 완료: Service is ACTIVE"

            # 현재 task definition ARN 가져오기
            echo "[STEP 3/6] Getting current task definition..."
            TASK_DEFINITION_ARN=\$(aws ecs describe-services --region ${AWS_REGION} --cluster ${ECS_CLUSTER_NAME} --services ${serviceName} --query 'services[0].taskDefinition' --output text)
            echo "Current task definition ARN: \${TASK_DEFINITION_ARN}"

            if [ "\${TASK_DEFINITION_ARN}" = "None" ] || [ -z "\${TASK_DEFINITION_ARN}" ]; then
                echo "ERROR: No task definition found for service ${serviceName}. Please check the service configuration."
                echo "Service details:"
                aws ecs describe-services --region ${AWS_REGION} --cluster ${ECS_CLUSTER_NAME} --services ${serviceName} --query 'services[0]' --output table
                exit 1
            fi

            # Task definition 상세 정보 가져오기
            echo "[STEP 4/6] Fetching task definition details..."
            TASK_DEFINITION_JSON=\$(aws ecs describe-task-definition --region ${AWS_REGION} --task-definition "\${TASK_DEFINITION_ARN}" --query 'taskDefinition')

            # 새로운 task definition JSON 생성 (이미지만 업데이트)
            echo "[STEP 5/6] Creating new task definition with updated image..."
            NEW_TASK_DEF_JSON=\$(echo "\${TASK_DEFINITION_JSON}" | python3 -c 'import json,sys;d=json.load(sys.stdin);d["containerDefinitions"][0]["image"]="${newImage}";print(json.dumps({k: v for k, v in d.items() if k in ["family", "taskRoleArn", "executionRoleArn", "networkMode", "containerDefinitions", "volumes", "placementConstraints", "requiresCompatibilities", "cpu", "memory", "tags"]}))')

            echo "Registering new task definition..."
            NEW_TASK_INFO=\$(aws ecs register-task-definition --region ${AWS_REGION} --cli-input-json "\${NEW_TASK_DEF_JSON}")
            NEW_TASK_DEF_ARN=\$(echo "\${NEW_TASK_INFO}" | python3 -c 'import json,sys;print(json.load(sys.stdin)["taskDefinition"]["taskDefinitionArn"])')
            echo "Registered new task definition ARN: \${NEW_TASK_DEF_ARN}"

            echo "[STEP 6/6] Updating ECS service ${serviceName}..."
            aws ecs update-service --region ${AWS_REGION} --cluster ${ECS_CLUSTER_NAME} --service ${serviceName} --task-definition "\${NEW_TASK_DEF_ARN}" --force-new-deployment
            echo "SUCCESS: Service update command sent for ${serviceName}"
        """
            echo "=== 성공: ${serviceName} 배포 완료 ==="
        } catch (Exception e) {
            echo "=== 실패: ${serviceName} 배포 오류 ==="
            echo "오류 내용: ${e.getMessage()}"
            echo "오류 클래스: ${e.getClass().getSimpleName()}"

            // Shell 스크립트의 실제 출력을 보기 위해 추가 정보 출력
            if (e.getMessage().contains("script returned exit code")) {
                echo "Shell 스크립트에서 오류가 발생했습니다. 위의 출력을 확인해주세요."
                echo "가능한 원인:"
                echo "  - AWS 권한 문제"
                echo "  - ECS 클러스터/서비스가 존재하지 않음"
                echo "  - 네트워크 연결 문제"
                echo "  - Task Definition 처리 오류"
            }

            throw e
        }
    }
}