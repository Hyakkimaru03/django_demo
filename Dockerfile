# syntax=docker/dockerfile:1

# --- build: install deps with uv ---
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# deps first (cached on lockfile + manifest)
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --frozen --no-install-project --no-dev

# then the project
COPY . /app
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

# --- test: builder + dev deps, runs the test suite ---
FROM builder AS test
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen
ENV DJANGO_SETTINGS_MODULE=config.settings.test
CMD ["uv", "run", "--frozen", "pytest"]

# --- runtime ---
FROM python:3.13-slim-bookworm AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH" \
    DJANGO_SETTINGS_MODULE=config.settings.prod

RUN groupadd -r app && useradd -r -g app -d /app app

COPY --from=builder --chown=app:app /app /app

RUN chmod +x /app/docker/entrypoint.sh \
    && mkdir -p /app/staticfiles /app/media \
    && chown -R app:app /app/staticfiles /app/media

USER app
WORKDIR /app/src

EXPOSE 8000

ENTRYPOINT ["/app/docker/entrypoint.sh"]
# gunicorn + uvicorn workers (ASGI)
CMD ["gunicorn", "config.asgi:application", \
     "-k", "uvicorn_worker.UvicornWorker", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "3", \
     "--access-logfile", "-"]
