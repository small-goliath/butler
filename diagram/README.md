# Butler 다이어그램

이 디렉토리에는 Butler 시스템의 아키텍처 및 시퀀스 다이어그램이 포함되어 있습니다.

## 파일 목록

- `updated_architecture.puml` - 시스템 아키텍처 다이어그램
- `updated_sequence.puml` - 인증, 스트리밍 쿼리 & 파일 업로드 플로우
- `ci_cd_pipeline.puml` - CI/CD 파이프라인 다이어그램

## PNG 변환

PlantUML 파일을 PNG 이미지로 변환하려면 다음 스크립트를 실행하세요:

```bash
chmod +x convert-to-png.sh
./convert-to-png.sh
```

### 동작 방식

1. 한글 폰트(나눔고딕)가 설치된 PlantUML Docker 이미지를 자동으로 빌드합니다 (최초 1회)
2. 디렉토리 내의 모든 `.puml` 파일을 찾아 PNG로 변환합니다
3. PlantUML이 생성한 PNG 파일명을 소스 파일명과 동일하게 변경합니다
4. macOS 파일시스템의 대소문자 비구분 이슈를 자동으로 처리합니다

### 요구사항

- Docker가 설치되어 있어야 합니다
- `Dockerfile.plantuml` 파일이 동일 디렉토리에 있어야 합니다

### 기술적 세부사항

- **한글 폰트 지원**: Ubuntu 기반 PlantUML Docker 이미지에 나눔고딕 폰트를 설치하여 한글이 깨지지 않도록 처리
- **파일명 정규화**: `@startuml` 지시어 뒤의 다이어그램 이름과 실제 파일명이 다를 경우 자동으로 매칭
- **대소문자 처리**: macOS의 대소문자 비구분 파일시스템에서도 정상 작동하도록 임시 파일을 사용하여 이름 변경

## 다이어그램 수정 후

PlantUML 파일을 수정한 후에는 반드시 `convert-to-png.sh` 스크립트를 실행하여 PNG 파일을 업데이트하세요:

```bash
# 다이어그램 수정
vim updated_architecture.puml

# PNG로 변환
./convert-to-png.sh
```

## 새로운 다이어그램 추가

새로운 PlantUML 다이어그램을 추가할 때는 다음 형식을 따르세요:

```plantuml
@startuml diagram_name

skinparam defaultFontName NanumGothic
skinparam defaultFontSize 12

title 다이어그램 제목

' 다이어그램 내용...

@enduml
```

**중요**: `@startuml` 뒤의 다이어그램 이름은 파일명과 동일하게 작성하는 것을 권장합니다 (예: `ci_cd_pipeline.puml` → `@startuml ci_cd_pipeline`). 다른 경우 스크립트가 자동으로 파일명에 맞춰 변환합니다.

## 트러블슈팅

### Docker 이미지 재빌드

한글 폰트가 제대로 표시되지 않거나 Docker 이미지에 문제가 있는 경우:

```bash
docker rmi plantuml-korean:latest
./convert-to-png.sh
```

### PNG 파일이 생성되지 않는 경우

1. PlantUML 문법 오류 확인:
```bash
docker run --rm -v "$(pwd)":/data plantuml-korean:latest -tpng -charset UTF-8 -verbose your_file.puml
```

2. Docker가 실행 중인지 확인:
```bash
docker ps
```

### 한글이 깨지는 경우

각 `.puml` 파일에 다음 설정이 포함되어 있는지 확인:

```plantuml
skinparam defaultFontName NanumGothic
skinparam defaultFontSize 12
```
