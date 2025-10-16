#!/bin/sh
set -e

# /frontend/dist/config.js 파일의 플레이스홀더를 환경 변수 값으로 대체
if [ -f /frontend/dist/config.js ]; then
  sed -i "s|__VITE_BACKEND_HOST__|${VITE_BACKEND_HOST:-}|g" /frontend/dist/config.js
else
  echo "/frontend/dist/config.js not found!"
  exit 1
fi

exec "$@"
