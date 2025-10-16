#!/bin/bash

# PlantUML 파일을 PNG로 변환하는 스크립트

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "🚀 PlantUML 다이어그램을 PNG로 변환합니다..."

# 한글 폰트가 설치된 Docker 이미지 확인
if ! docker image inspect plantuml-korean:latest >/dev/null 2>&1; then
    echo "📦 한글 폰트가 설치된 PlantUML Docker 이미지를 빌드합니다..."
    docker build -t plantuml-korean -f Dockerfile.plantuml .
    echo "✅ Docker 이미지 빌드 완료"
fi

# .puml 파일 찾기
PUML_FILES=$(find . -maxdepth 1 -name "*.puml" -type f)

if [ -z "$PUML_FILES" ]; then
    echo "❌ .puml 파일을 찾을 수 없습니다."
    exit 1
fi

echo "📄 발견된 .puml 파일:"
echo "$PUML_FILES"
echo ""

# PlantUML 파일을 PNG로 변환
echo "🔄 PNG 변환 중..."
docker run --rm -v "$(pwd)":/data plantuml-korean:latest -tpng -charset UTF-8 *.puml 2>&1 || true

# 생성된 PNG 파일명 변경
echo ""
for puml_file in *.puml; do
    base_name="${puml_file%.puml}"

    # PlantUML이 생성한 PNG 파일명 찾기 (@startuml 뒤의 이름 사용)
    diagram_name=$(grep -m 1 "@startuml" "$puml_file" | sed 's/@startuml[[:space:]]*//' | sed 's/[[:space:]]*$//' | tr -d '\r\n')

    if [ -n "$diagram_name" ]; then
        # 생성된 PNG 파일이 존재하는지 확인하고 이름 변경
        if [ -f "${diagram_name}.png" ]; then
            # 이미 올바른 이름이면 건너뛰기 (대소문자 구분 없이 비교)
            diagram_lower=$(echo "$diagram_name" | tr '[:upper:]' '[:lower:]')
            base_lower=$(echo "$base_name" | tr '[:upper:]' '[:lower:]')

            if [ "$diagram_lower" != "$base_lower" ]; then
                # 임시 파일명 사용 (macOS는 기본적으로 대소문자를 구분하지 않음)
                temp_name="temp_$$.png"
                mv "${diagram_name}.png" "$temp_name"
                mv "$temp_name" "${base_name}.png"
            elif [ "${diagram_name}" != "${base_name}" ]; then
                # 같은 이름이지만 대소문자가 다른 경우
                temp_name="temp_$$.png"
                mv "${diagram_name}.png" "$temp_name"
                mv "$temp_name" "${base_name}.png"
            fi
            echo "✅ ${base_name}.png 생성 완료"
        else
            echo "⚠️  ${diagram_name}.png 파일을 찾을 수 없습니다 (from ${puml_file})"
        fi
    else
        echo "⚠️  ${puml_file}에서 다이어그램 이름을 찾을 수 없습니다"
    fi
done

echo ""
echo "🎉 모든 다이어그램 변환 완료!"
echo ""
echo "📊 생성된 PNG 파일:"
ls -lh *.png 2>/dev/null || echo "PNG 파일이 없습니다."
