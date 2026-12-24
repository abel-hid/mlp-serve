from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, create_model

from app.model import FEATURE_NAMES

MAX_BATCH = 100

# Every feature is a non-negative measurement. The largest in the dataset is about 4,300, so
# the upper bound only stops absurd values from overflowing the network.
Measurement = Annotated[float, Field(ge=0, le=100_000, allow_inf_nan=False)]

Features = create_model(
    "Features",
    __config__=ConfigDict(extra="forbid"),
    **{name: (Measurement, ...) for name in FEATURE_NAMES},
)


class BatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[Features] = Field(min_length=1, max_length=MAX_BATCH)


class PredictionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    label: str
    probability: float = Field(description="Probability of the predicted label")
    model_version: str


class BatchResponse(BaseModel):
    predictions: list[PredictionOut]


class PredictionHistory(PredictionOut):
    created_at: datetime
    input: dict[str, float]
    latency_ms: float


class HistoryResponse(BaseModel):
    predictions: list[PredictionHistory]
