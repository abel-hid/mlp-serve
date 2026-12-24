"""Inference only: loads a versioned artifact and runs the forward pass."""

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from app.model.activations import ACTIVATIONS
from app.model.features import CLASS_NAMES, FEATURE_NAMES


@dataclass(frozen=True)
class Prediction:
    label: str
    probability: float  # probability of the predicted label


class Classifier:
    def __init__(self, weights, biases, activations, mean, std, metadata):
        unknown = set(activations) - set(ACTIVATIONS)
        if unknown:
            raise ValueError(f"unknown activations: {sorted(unknown)}")
        if not len(weights) == len(biases) == len(activations):
            raise ValueError("weights, biases and activations differ in length")
        if mean.shape != (len(FEATURE_NAMES),) or std.shape != mean.shape:
            raise ValueError(f"scaler must hold {len(FEATURE_NAMES)} values")

        self._layers = list(zip(weights, biases, activations, strict=True))
        self._mean = mean
        self._std = std
        self.metadata = metadata

    @property
    def version(self) -> str:
        return self.metadata["version"]

    @classmethod
    def load(cls, path: str | Path) -> "Classifier":
        """Load model-vN.npz and the model-vN.json that sits beside it."""
        path = Path(path)
        metadata = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
        with np.load(path, allow_pickle=False) as archive:
            activations = archive["activations"].tolist()
            n = len(activations)
            return cls(
                weights=[archive[f"W{i}"] for i in range(n)],
                biases=[archive[f"b{i}"] for i in range(n)],
                activations=activations,
                mean=archive["mean"],
                std=archive["std"],
                metadata=metadata,
            )

    def predict_proba(self, features) -> np.ndarray:
        """Raw (unscaled) features, shape (n, 30) -> probabilities, shape (n, 2)."""
        x = np.asarray(features, dtype=float)
        if x.ndim != 2 or x.shape[1] != len(FEATURE_NAMES):
            raise ValueError(f"expected shape (n, {len(FEATURE_NAMES)}), got {x.shape}")
        if not np.isfinite(x).all():
            raise ValueError("features must be finite numbers")

        out = (x - self._mean) / self._std
        for weights, bias, activation in self._layers:
            out = ACTIVATIONS[activation](out @ weights + bias)
        return out

    def predict(self, features) -> list[Prediction]:
        probabilities = self.predict_proba(features)
        return [
            Prediction(label=CLASS_NAMES[i], probability=float(row[i]))
            for row, i in zip(probabilities, probabilities.argmax(axis=1), strict=True)
        ]
