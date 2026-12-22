# syntax=docker/dockerfile:1.7

# ---------------------------------------------------------------------------
# Stage 1: Build React/Vite production bundle
# ---------------------------------------------------------------------------
FROM node:22-alpine AS builder

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY index.html tsconfig.json vite.config.ts ./
COPY src ./src

RUN npm run build

# ---------------------------------------------------------------------------
# Stage 2: Serve static SPA and reverse-proxy /api/* (including SSE) via Nginx
# ---------------------------------------------------------------------------
FROM nginx:1.27-alpine AS runtime

ENV PORTAL_PORT=5173 \
    COORDINATOR_UPSTREAM=http://127.0.0.1:8080 \
    NGINX_ENVSUBST_FILTER="^(PORTAL_PORT|COORDINATOR_UPSTREAM)$"

COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf.template /etc/nginx/templates/default.conf.template

EXPOSE 5173
