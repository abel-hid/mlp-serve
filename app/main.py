"""The prediction API. Run it with: uvicorn app.main:create_app --factory"""

import logging
import time
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from prometheus_client import CollectorRegistry
from prometheus_fastapi_instrumentator import Instrumentator, metrics
from sqlalchemy import select
from sqlalchemy.exc import InterfaceError, OperationalError, SQLAlchemyError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import ModelVersion, PredictionRecord, make_engine, register_model
from app.logs import RequestLogMiddleware, configure_logging
from app.metrics import PredictionMetrics
from app.model import FEATURE_NAMES, Classifier
from app.schemas import BatchRequest, BatchResponse, Features, HistoryResponse, PredictionOut

log = logging.getLogger("app")

# In seconds. Fine steps around the usual response times, so percentiles read accurately.
LATENCY_BUCKETS = (
    *(0.005, 0.01, 0.02, 0.03, 0.04, 0.05, 0.075, 0.1, 0.125, 0.15, 0.175, 0.2, 0.25, 0.3),
    *(0.4, 0.5, 0.75, 1, 2.5, 5, 10),
)


def get_session(request: Request):
    with Session(request.app.state.engine, expire_on_commit=False) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


def predict_and_store(request: Request, session: Session, items: list) -> list[PredictionRecord]:
    classifier = request.app.state.classifier
    inputs = [item.model_dump() for item in items]
    start = time.perf_counter()
    predictions = classifier.predict([[row[name] for name in FEATURE_NAMES] for row in inputs])
    seconds = time.perf_counter() - start
    latency_ms = seconds * 1000 / len(items)  # model time per row

    records = [
        PredictionRecord(
            model_version=classifier.version,
            input=row,
            label=prediction.label,
            probability=prediction.probability,
            latency_ms=latency_ms,
        )
        for row, prediction in zip(inputs, predictions, strict=True)
    ]
    # The row predictions refer to. Repeating it costs one no-op insert and means the API
    # recovers by itself if the database was down when the process started.
    register_model(session, classifier.metadata)
    session.add_all(records)
    session.commit()
    request.app.state.metrics.observe(records, seconds)
    return records


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.classifier = Classifier.load(settings.model_path)
        app.state.engine = make_engine(settings.database_url)
        log.info("model loaded", extra={"fields": {"model": app.state.classifier.version}})
        yield
        app.state.engine.dispose()

    app = FastAPI(title="mlp-serve", version="0.1.0", lifespan=lifespan)

    registry = CollectorRegistry()
    app.state.metrics = PredictionMetrics(registry)
    instrumentator = Instrumentator(
        excluded_handlers=["/healthz", "/readyz", "/metrics"], registry=registry
    )
    instrumentator.add(metrics.default(latency_highr_buckets=LATENCY_BUCKETS, registry=registry))
    instrumentator.instrument(app).expose(app, include_in_schema=False)
    app.add_middleware(RequestLogMiddleware)

    @app.exception_handler(OperationalError)
    @app.exception_handler(InterfaceError)
    @app.exception_handler(PoolTimeoutError)
    async def database_unavailable(request: Request, exc: Exception):
        log.error("database unavailable", exc_info=exc)
        return JSONResponse({"detail": "database unavailable"}, status_code=503)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError):
        # The default handler echoes the input back, which fails on NaN (not valid JSON).
        errors = [{k: e[k] for k in ("loc", "msg", "type")} for e in exc.errors()]
        return JSONResponse({"detail": errors}, status_code=422)

    @app.post("/v1/predict", response_model=PredictionOut)
    def predict(features: Features, request: Request, session: SessionDep):
        return predict_and_store(request, session, [features])[0]

    @app.post("/v1/predict/batch", response_model=BatchResponse)
    def predict_batch(batch: BatchRequest, request: Request, session: SessionDep):
        return {"predictions": predict_and_store(request, session, batch.items)}

    @app.get("/v1/predictions", response_model=HistoryResponse)
    def recent_predictions(session: SessionDep, limit: Annotated[int, Query(ge=1, le=100)] = 20):
        """Most recent first."""
        newest = select(PredictionRecord).order_by(PredictionRecord.id.desc()).limit(limit)
        return {"predictions": session.scalars(newest).all()}

    @app.get("/healthz")
    async def healthz():
        """The process is alive. It ignores the database: a restart would not fix that."""
        return {"status": "ok"}

    @app.get("/readyz")
    def readyz(session: SessionDep):
        """The model is loaded (startup fails otherwise) and the migrated database answers."""
        try:
            session.execute(select(ModelVersion.version).limit(1))
        except SQLAlchemyError as exc:
            log.warning("not ready: %s", type(exc).__name__)
            return JSONResponse({"status": "database unavailable"}, status_code=503)
        return {"status": "ready"}

    return app
