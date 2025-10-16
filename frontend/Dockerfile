# Build stage
FROM docker.io/library/node:24.3.0-slim AS builder

WORKDIR /app

# Copy package files
COPY frontend/package.json frontend/package-lock.json ./

# Install dependencies
RUN npm ci

# Copy source code
COPY frontend/ ./

# Build the application
RUN npm run build

# Production stage
FROM docker.io/library/node:24.3.0-slim

WORKDIR /frontend

RUN npm install -g serve

# Copy built files from builder stage
COPY --from=builder /app/dist ./dist
COPY frontend/entrypoint.sh .
RUN chmod +x ./entrypoint.sh

EXPOSE 80

ENTRYPOINT ["./entrypoint.sh"]
CMD ["serve", "-s", "dist", "-l", "80"]
