FROM node:24-slim AS screens
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npx vite build

FROM python:3.14-slim
COPY --from=public.ecr.aws/awsguru/aws-lambda-adapter:0.9.1 /lambda-adapter /opt/extensions/lambda-adapter
COPY --from=ghcr.io/astral-sh/uv:0.7.11 /uv /usr/local/bin/uv
WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project --compile-bytecode
COPY backend/src ./src
RUN uv sync --frozen --no-dev --compile-bytecode
COPY data/beans.json /app/data/beans.json
COPY --from=screens /app/frontend/dist /app/frontend/dist
# Lambda Web Adapter が、Lambda への呼び出しをこの番号へ渡す。Lambda の外では動かない。
ENV PYTHONDONTWRITEBYTECODE=1 AWS_LWA_PORT=8000
CMD [".venv/bin/uvicorn", "--factory", "coffee_app.main:cloud_app", "--host", "0.0.0.0", "--port", "8000"]
