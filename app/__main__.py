"""Production entry point: python -m app. WEB_CONCURRENCY sets the number of workers."""

import os
import tempfile

import uvicorn

from app.config import Settings
from app.logs import configure_logging


def main():
    configure_logging(Settings().log_level)  # the parent process logs JSON too
    with tempfile.TemporaryDirectory(prefix="metrics-") as metrics_dir:
        # Workers share their counters through files here. Without it, /metrics would report
        # only the worker that happened to answer.
        if int(os.environ.get("WEB_CONCURRENCY", "1")) > 1:
            os.environ["PROMETHEUS_MULTIPROC_DIR"] = metrics_dir
        uvicorn.run("app.main:create_app", factory=True, host="0.0.0.0", port=8000, log_config=None)


if __name__ == "__main__":
    main()
