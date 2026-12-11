"""SQS consumer: curated records -> versioned risk indicator in DynamoDB."""
from __future__ import annotations

import json

from shared.config.ruleset import load_ruleset
from shared.models import ATTRIBUTION, HAZARD_FLOOD
from shared.repositories import indicators, storage
from shared.risk import build_series, compute_risk
from shared.utils.metrics import emit, log
from shared.utils.timeutil import floor_hour, iso_z, parse_utc, utcnow


def build_item(message: dict, observations: list[dict], now=None) -> dict:
    ruleset = load_ruleset()
    now = now or utcnow()
    retrieved_at = parse_utc(message["retrievedAt"])
    as_of = floor_hour(retrieved_at)
    result = compute_risk(observations, as_of, now, ruleset, counts=message.get("counts"))
    item = {
        "locationId": message["locationId"],
        "observedAt": iso_z(as_of),  # sort key: re-delivery overwrites the same hour
        "calculatedAt": iso_z(now),
        "hazardType": HAZARD_FLOOD,
        "riskScore": result["riskScore"],
        "riskLevel": result["riskLevel"],
        "indicators": result["indicators"],
        "contributions": result["contributions"],
        "dataQuality": result["dataQuality"],
        "rulesetVersion": result["rulesetVersion"],
        "series": build_series(observations, as_of),
        "sourceRefs": [
            {
                "provider": message.get("provider"),
                "retrievedAt": message["retrievedAt"],
                "rawKey": message.get("rawKey"),
                "curatedKey": message.get("curatedKey"),
                "quarantineKey": message.get("quarantineKey"),
                "attribution": ATTRIBUTION,
            }
        ],
    }
    if item["riskScore"] is None:
        del item["riskScore"]  # absent, never zero
    return item


def process(message: dict) -> dict:
    observations = storage.get_jsonl(message["curatedKey"])
    item = build_item(message, observations)
    indicators.put_indicator(item)
    emit("IndicatorsCalculated", 1, level=item["riskLevel"])
    return item


def handler(event, context=None):
    failures = []
    for rec in event.get("Records", []):
        try:
            process(json.loads(rec["body"]))
        except Exception as exc:  # noqa: BLE001
            log("ERROR", "risk calculation failed", messageId=rec.get("messageId"), error=type(exc).__name__)
            failures.append({"itemIdentifier": rec["messageId"]})
    return {"batchItemFailures": failures}
