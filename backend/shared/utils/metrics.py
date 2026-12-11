"""CloudWatch Embedded Metric Format helper.

Printing one JSON line to stdout inside Lambda creates a custom metric without
any extra IAM permission or API call.
"""
from __future__ import annotations

import json
import time

NAMESPACE = "DisasterWatch"


def emit(name: str, value: float = 1, unit: str = "Count", **dimensions: str) -> None:
    doc = {
        "_aws": {
            "Timestamp": int(time.time() * 1000),
            "CloudWatchMetrics": [
                {
                    "Namespace": NAMESPACE,
                    "Dimensions": [sorted(dimensions)] if dimensions else [[]],
                    "Metrics": [{"Name": name, "Unit": unit}],
                }
            ],
        },
        name: value,
        **dimensions,
    }
    print(json.dumps(doc))


def log(level: str, message: str, **fields) -> None:
    """Structured log line. Never pass tokens, secrets or email addresses."""
    print(json.dumps({"level": level, "message": message, **fields}, default=str))
