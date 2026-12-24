# Stage 1: build the web page.
FROM node:24-slim AS web
WORKDIR /app/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web ./
RUN npm run build

# Stage 2: the API, which also serves the page.
FROM python:3.12-slim
RUN pip install --no-cache-dir uv==0.14.0
WORKDIR /app/api
COPY api/pyproject.toml api/uv.lock ./
RUN uv sync --locked --no-dev --no-cache --compile-bytecode
COPY api/app ./app
COPY dictionary /app/dictionary
COPY --from=web /app/web/dist /app/web/dist

# The API tells which version it is, so we can see what is online.
ARG VERSION=local
ENV VERSION=$VERSION
LABEL org.opencontainers.image.source=https://github.com/kashish-g1/hidden-ingredient-detector

# A program on the internet shouldn't be allowed to change the whole machine.
RUN useradd --system scanner
USER scanner

# Some hosts choose another port. They set it in the PORT variable.
EXPOSE 8000
CMD [".venv/bin/fastapi", "run", "app/main.py"]
