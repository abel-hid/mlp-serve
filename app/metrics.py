"""The service's own metrics. The HTTP metrics come from the instrumentator in main.py."""

from prometheus_client import Counter, Histogram


class PredictionMetrics:
    def __init__(self, registry):
        self._predictions = Counter(
            "predictions_total",
            "Predictions stored, by predicted label and model version",
            ["label", "model_version"],
            registry=registry,
        )
        # The model takes well under a millisecond, so the default buckets are far too coarse.
        self._duration = Histogram(
            "prediction_duration_seconds",
            "Time spent in the model for one request, single or batch",
            ["model_version"],
            buckets=(0.00005, 0.0001, 0.00025, 0.0005, 0.001, 0.0025, 0.005, 0.01, 0.05, 0.1),
            registry=registry,
        )

    def observe(self, records, seconds):
        self._duration.labels(records[0].model_version).observe(seconds)
        for record in records:
            self._predictions.labels(record.label, record.model_version).inc()
