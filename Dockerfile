# Image Linux contenant Python, FFmpeg et la toolbox.
FROM python:3.14-slim

ARG TOOLBOX_VERSION=1.0.0

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TOOLBOX_HOST=0.0.0.0 \
    TOOLBOX_VERSION=${TOOLBOX_VERSION}

LABEL org.opencontainers.image.version=${TOOLBOX_VERSION}

# FFmpeg fournit egalement FFprobe, utilise par les traitements video et image.
RUN apt-get update \
    && apt-get install --no-install-recommends -y ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Installer les dependances avant le code optimise le cache de construction.
COPY pyproject.toml README.md ./
COPY toolbox_pb ./toolbox_pb
RUN python -m pip install --upgrade pip \
    && python -m pip install .

# Les dossiers sont aussi montes depuis Windows par docker-compose.yml.
RUN mkdir -p /app/data/input /app/data/output /app/data/segment /app/log

EXPOSE 8080
CMD ["python", "-m", "toolbox_pb.ui.nicegui_app"]
