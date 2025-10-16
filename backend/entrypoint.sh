#!/bin/sh
set -e

echo "--- Listing root directory ---"
ls -la /
echo "--- Listing /app directory ---"
ls -la /app

if [ -n "$GOOGLE_KEYS_JSON_CONTENT" ]; then
  echo "Creating Google application keys file at $GOOGLE_APPLICATION_KEYS"
  # 스크립트 내에서 디렉토리 생성을 보장합니다.
  mkdir -p "$(dirname "$GOOGLE_APPLICATION_KEYS")"
  echo "$GOOGLE_KEYS_JSON_CONTENT" > "$GOOGLE_APPLICATION_KEYS"
fi

exec "$@"