from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Identity, create_engine, func
from sqlalchemy.dialects.postgresql import JSONB, insert
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column


class Base(DeclarativeBase):
    pass


class ModelVersion(Base):
    __tablename__ = "model_versions"

    version: Mapped[str] = mapped_column(primary_key=True)
    trained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    details: Mapped[dict] = mapped_column(JSONB)
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class PredictionRecord(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    model_version: Mapped[str] = mapped_column(ForeignKey("model_versions.version"))
    input: Mapped[dict] = mapped_column(JSONB)
    label: Mapped[str]
    probability: Mapped[float]
    latency_ms: Mapped[float]


def make_engine(url: str):
    # Short timeouts: an unreachable database becomes a 503 instead of a hanging request.
    return create_engine(
        url, pool_pre_ping=True, pool_timeout=5, connect_args={"connect_timeout": 3}
    )


def register_model(session: Session, metadata: dict) -> None:
    """Record the loaded model. Safe to repeat, and safe from several pods at once."""
    session.execute(
        insert(ModelVersion)
        .values(
            version=metadata["version"],
            trained_at=datetime.fromisoformat(metadata["trained_at"]),
            details=metadata,
        )
        .on_conflict_do_nothing()
    )
