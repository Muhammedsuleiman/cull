# Standalone image of the Cull API (cull.app), for running Cull on its own. In production Cull is mounted
# inside the shared host instead (README.md). Build from the repository root, so the image includes the shared scorer (demo/score.py) and the
# email templates (web/emails/):   docker build -f api/Dockerfile -t cull-api .
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.10.0 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=/opt/venv PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1

WORKDIR /app/api
COPY api/pyproject.toml api/uv.lock ./
RUN uv sync --frozen --no-dev

COPY demo/score.py /app/demo/score.py
COPY web/emails /app/web/emails
COPY api/ /app/api/

RUN useradd --create-home cull && mkdir -p /app/api/outbox && chown -R cull /app/api/outbox
USER cull

ENV CULL_ENV=production PORT=8000
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn cull.app:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
