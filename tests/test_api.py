"""API tests against a real Postgres: a throwaway container, or TEST_DATABASE_URL if set."""

import json
import logging
import os

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.config import ROOT, Settings
from app.logs import JsonFormatter
from app.main import create_app
from app.model import FEATURE_NAMES
from training.data import load_dataset


@pytest.fixture(scope="module")
def database_url():
    if url := os.environ.get("TEST_DATABASE_URL"):
        yield url
        return
    from testcontainers.community.postgres import PostgresContainer

    with PostgresContainer("postgres:17-alpine", driver=None) as postgres:
        yield postgres.get_connection_url()


@pytest.fixture(scope="module")
def alembic_config(database_url):
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("DATABASE_URL", database_url)
        config = Config(ROOT / "alembic.ini")
        command.upgrade(config, "head")
        yield config


@pytest.fixture(scope="module")
def running_app(alembic_config, database_url):
    with TestClient(create_app(Settings(database_url=database_url))) as client:
        yield client


@pytest.fixture
def client(running_app, database_url):
    """The API with empty tables."""
    engine = create_engine(database_url)
    with engine.begin() as connection:
        connection.execute(text("TRUNCATE predictions, model_versions"))
    engine.dispose()
    return running_app


@pytest.fixture(scope="module")
def samples():
    """The first malignant and the first benign row of the dataset, as request bodies."""
    x, y = load_dataset()
    rows = (x[y == 1][0], x[y == 0][0])
    return [dict(zip(FEATURE_NAMES, map(float, row), strict=True)) for row in rows]


def test_migrations_match_the_models_and_can_be_reversed(alembic_config):
    command.check(alembic_config)
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "head")


def test_predict_answers_and_stores_the_prediction(client, samples):
    response = client.post("/v1/predict", json=samples[0])
    assert response.status_code == 200
    body = response.json()
    assert body["label"] == "malignant"
    assert 0.5 <= body["probability"] <= 1
    assert body["model_version"] == "v1"

    [stored] = client.get("/v1/predictions").json()["predictions"]
    assert {key: stored[key] for key in body} == body
    assert stored["input"] == samples[0]
    assert stored["latency_ms"] > 0
    assert stored["created_at"]


def test_feature_order_in_the_body_does_not_matter(client, samples):
    reordered = dict(reversed(samples[0].items()))
    first, second = (client.post("/v1/predict", json=s).json() for s in (samples[0], reordered))
    assert first["probability"] == second["probability"]


def test_batch_keeps_order_and_history_is_newest_first(client, samples):
    response = client.post("/v1/predict/batch", json={"items": samples})
    assert response.status_code == 200
    predictions = response.json()["predictions"]
    assert [p["label"] for p in predictions] == ["malignant", "benign"]

    history = client.get("/v1/predictions").json()["predictions"]
    assert [p["id"] for p in history] == [predictions[1]["id"], predictions[0]["id"]]
    assert len(client.get("/v1/predictions?limit=1").json()["predictions"]) == 1


@pytest.mark.parametrize(
    "change",
    [
        {"radius_mean": None},
        {"radius_mean": "wide"},
        {"radius_mean": -1},
        {"radius_mean": 1e300},
        {"radius_mean": float("nan")},
        {"unknown_feature": 1},
    ],
)
def test_bad_values_return_422_and_store_nothing(client, samples, change):
    # json.dumps, because httpx refuses to send NaN and a careless client would not.
    content = json.dumps(samples[0] | change)
    headers = {"Content-Type": "application/json"}
    response = client.post("/v1/predict", content=content, headers=headers)
    assert response.status_code == 422
    assert next(iter(change)) in response.json()["detail"][0]["loc"]
    assert client.get("/v1/predictions").json() == {"predictions": []}


def test_missing_feature_returns_422(client, samples):
    body = {k: v for k, v in samples[0].items() if k != "area_worst"}
    response = client.post("/v1/predict", json=body)
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "area_worst"]


@pytest.mark.parametrize("size", [0, 101])
def test_batch_size_is_limited(client, samples, size):
    response = client.post("/v1/predict/batch", json={"items": samples[:1] * size})
    assert response.status_code == 422


@pytest.mark.parametrize("limit", [0, 101])
def test_history_limit_is_bounded(client, limit):
    assert client.get(f"/v1/predictions?limit={limit}").status_code == 422


def test_health_and_metrics(client, samples):
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").json() == {"status": "ready"}
    client.post("/v1/predict", json=samples[0])
    metrics = client.get("/metrics")
    assert metrics.status_code == 200
    assert 'handler="/v1/predict"' in metrics.text


def test_predictions_are_counted_by_label_and_model(client, samples):
    def scrape():
        lines = client.get("/metrics").text.splitlines()
        return {k: float(v) for k, v in (li.rsplit(" ", 1) for li in lines if li[0] != "#")}

    malignant = 'predictions_total{label="malignant",model_version="v1"}'
    benign = 'predictions_total{label="benign",model_version="v1"}'
    requests = 'prediction_duration_seconds_count{model_version="v1"}'
    before = scrape()
    client.post("/v1/predict/batch", json={"items": [samples[0], samples[0], samples[1]]})
    client.post("/v1/predict", json={"radius_mean": -1})  # rejected, so not counted
    after = scrape()
    changes = [after[key] - before.get(key, 0) for key in (malignant, benign, requests)]
    assert changes == [2, 1, 1]


def test_request_id_is_reused_when_safe_and_replaced_when_not(client):
    def returned_id(sent):
        return client.get("/healthz", headers={"X-Request-ID": sent}).headers["x-request-id"]

    assert returned_id("abc-123") == "abc-123"
    assert returned_id("bad id!") != "bad id!"


def test_logs_are_json_with_the_request_id(client, samples):
    lines = []

    class Capture(logging.Handler):
        def emit(self, record):
            lines.append(json.loads(JsonFormatter().format(record)))

    handler = Capture()
    logging.getLogger("app.access").addHandler(handler)
    try:
        client.post("/v1/predict", json=samples[0], headers={"X-Request-ID": "trace-me"})
    finally:
        logging.getLogger("app.access").removeHandler(handler)
    [entry] = lines
    assert (entry["request_id"], entry["path"], entry["status"]) == ("trace-me", "/v1/predict", 200)


def test_database_down_means_alive_but_not_ready(samples):
    url = "postgresql://nobody:nothing@127.0.0.1:1/none"
    with TestClient(create_app(Settings(database_url=url))) as client:
        assert client.get("/healthz").status_code == 200
        assert client.get("/readyz").status_code == 503
        assert client.post("/v1/predict", json=samples[0]).status_code == 503
