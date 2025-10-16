FROM python:3.13-slim

WORKDIR /app

COPY . /app

RUN pip install --upgrade pip \
    && pip install uv \
    && uv sync

# HTTP/SSE 서버로 실행
CMD ["uv", "run", "--directory", "/app", "-m", "mcp_google_drive.server", "main", "--transport", "sse"]

EXPOSE 8080