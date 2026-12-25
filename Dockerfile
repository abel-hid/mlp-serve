FROM python:3.12-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /bin/uv
ENV UV_PROJECT_ENVIRONMENT=/venv UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_PYTHON_DOWNLOADS=never
WORKDIR /build
# Exact runtime versions from the lock file. Copying just these files keeps this slow layer
# cached until the dependencies change.
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project --no-cache

FROM python:3.12-slim
# A numeric user lets Kubernetes verify runAsNonRoot.
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app
WORKDIR /srv
COPY --from=build /venv /venv
# Owned by root, so the running process cannot change its own code or model.
COPY alembic.ini ./
COPY migrations ./migrations
COPY models ./models
COPY app ./app
ENV PATH=/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    WEB_CONCURRENCY=1
USER 10001
EXPOSE 8000
CMD ["python", "-m", "app"]
