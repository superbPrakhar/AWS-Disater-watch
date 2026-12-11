"""Admin/analyst API: provider freshness and pipeline health."""
from __future__ import annotations

import os
from functools import lru_cache

from shared.config.ruleset import load_ruleset
from shared.models import PROVIDER_OPEN_METEO
from shared.repositories import indicators, locations, runs
from shared.utils.http import make_handler, require_group
from shared.utils.timeutil import hours, iso_z, parse_utc, utcnow


@lru_cache(maxsize=1)
def _sqs():
    import boto3

    return boto3.client("sqs")


def _queue_depth(url_env: str) -> dict:
    url = os.environ.get(url_env)
    if not url:
        return {}
    attrs = _sqs().get_queue_attributes(
        QueueUrl=url,
        AttributeNames=["ApproximateNumberOfMessages", "ApproximateNumberOfMessagesNotVisible"],
    )["Attributes"]
    return {k: int(v) for k, v in attrs.items()}


def source_health(event):
    require_group(event, "admin", "analyst")
    now, ruleset = utcnow(), load_ruleset()
    limit = hours(ruleset["freshness"]["maxIndicatorAgeHours"])

    recent_runs = runs.recent(PROVIDER_OPEN_METEO, 20)
    last_success = next((r for r in recent_runs if r.get("succeeded", 0) > 0), None)
    freshness = []
    for loc in locations.list_locations():
        item = indicators.latest(loc["locationId"])
        calc = item.get("calculatedAt") if item else None
        freshness.append(
            {
                "locationId": loc["locationId"],
                "name": loc["name"],
                "calculatedAt": calc,
                "ageMinutes": int((now - parse_utc(calc)).total_seconds() // 60) if calc else None,
                "stale": calc is None or now - parse_utc(calc) > limit,
                "status": (item or {}).get("dataQuality", {}).get("status", "missing"),
                "invalidCount": (item or {}).get("dataQuality", {}).get("invalidCount", 0),
                "rulesetVersion": (item or {}).get("rulesetVersion"),
            }
        )
    return {
        "generatedAt": iso_z(now),
        "provider": PROVIDER_OPEN_METEO,
        "lastSuccessfulRunAt": last_success["startedAt"] if last_success else None,
        "recentRuns": recent_runs,
        "locations": freshness,
        "queues": {
            "processing": _queue_depth("PROCESSING_QUEUE_URL"),
            "processingDlq": _queue_depth("PROCESSING_DLQ_URL"),
            "risk": _queue_depth("RISK_QUEUE_URL"),
            "notification": _queue_depth("NOTIFICATION_QUEUE_URL"),
            "notificationDlq": _queue_depth("NOTIFICATION_DLQ_URL"),
        },
        "ruleset": {"version": ruleset["version"], "status": ruleset["status"], "freshness": ruleset["freshness"]},
    }


handler = make_handler({"GET /admin/source-health": source_health})
