FROM docker.io/library/python:3.13-slim

WORKDIR /app

COPY backend/ .

RUN pip install --no-cache-dir --upgrade -r requirements.txt

# 단순한 entrypoint 스크립트 생성 (OAuth2 기반이므로 Google Keys 처리 제거)
RUN echo '#!/bin/sh' > /entrypoint.sh && \
    echo 'set -e' >> /entrypoint.sh && \
    echo '' >> /entrypoint.sh && \
    echo 'echo "--- [INFO] Starting Butler Backend Service ---"' >> /entrypoint.sh && \
    echo 'echo "--- [INFO] Current directory: $(pwd) ---"' >> /entrypoint.sh && \
    echo 'echo "--- [INFO] Environment: $LLM_HOST ---"' >> /entrypoint.sh && \
    echo '' >> /entrypoint.sh && \
    echo 'exec "$@"' >> /entrypoint.sh && \
    chmod +x /entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/entrypoint.sh"]

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]