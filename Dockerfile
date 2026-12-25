FROM python:3.12-slim AS build
WORKDIR /build
COPY pyproject.toml .
# Runtime dependencies only, read from pyproject.toml. Copying just that file keeps this slow
# layer cached until the dependencies change.
RUN python -c "import tomllib; print(*tomllib.load(open('pyproject.toml', 'rb'))['project']['dependencies'], sep='\n')" > requirements.txt \
    && python -m venv --without-pip /venv \
    && pip --python /venv/bin/python install --no-cache-dir --disable-pip-version-check -r requirements.txt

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
