FROM python:3.11-slim

# Docker CLI (статический) + Compose plugin — для POST /api/system/shutdown из контейнера.
# В slim-образах пакет docker.io часто без клиента /usr/bin/docker.
ARG DOCKER_STATIC_VERSION=27.4.1
ARG DOCKER_COMPOSE_VERSION=2.29.7
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl \
 && ARCH=$(uname -m) \
 && case "$ARCH" in \
      x86_64) DARCH=x86_64 ;; \
      aarch64) DARCH=aarch64 ;; \
      *) DARCH=x86_64 ;; \
    esac \
 && curl -fsSL "https://download.docker.com/linux/static/stable/${DARCH}/docker-${DOCKER_STATIC_VERSION}.tgz" \
    | tar xz --strip-components=1 -C /usr/bin docker/docker \
 && mkdir -p /usr/local/lib/docker/cli-plugins \
 && curl -fsSL "https://github.com/docker/compose/releases/download/v${DOCKER_COMPOSE_VERSION}/docker-compose-linux-${DARCH}" \
      -o /usr/local/lib/docker/cli-plugins/docker-compose \
 && chmod +x /usr/local/lib/docker/cli-plugins/docker-compose \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

RUN mkdir -p /app/artifacts

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
