# Vayu Agent Orchestration Engine — Production Container
# Minimal-privilege Python 3.12 runtime running as non-root user `vayu`.

FROM python:3.12-slim AS builder

WORKDIR /build
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

COPY pyproject.toml ./
COPY vayu_engine ./vayu_engine

RUN --mount=type=secret,id=ca,target=/run/secrets/ca.pem \
    if [ -f /run/secrets/ca.pem ]; then export PIP_CERT=/run/secrets/ca.pem; fi && pip install --prefix=/install .

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VAYU_ENV=production \
    VAYU_HOST=0.0.0.0 \
    VAYU_PORT=8420 \
    VAYU_DATA_DIR=/var/lib/vayu

# Dedicated unprivileged user & isolated data directory
RUN groupadd --system --gid 10001 vayu \
    && useradd --system --uid 10001 --gid vayu --no-create-home --shell /usr/sbin/nologin vayu \
    && mkdir -p /var/lib/vayu \
    && chown -R vayu:vayu /var/lib/vayu

COPY --from=builder /install /usr/local

WORKDIR /app
USER vayu

EXPOSE 8420

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python3 -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.getenv('PORT', os.environ['VAYU_PORT'])+'/health', timeout=3)" || exit 1

CMD ["sh","-c","exec uvicorn vayu_engine.api.app:app --no-access-log --host 0.0.0.0 --port ${PORT:-$VAYU_PORT}"]
