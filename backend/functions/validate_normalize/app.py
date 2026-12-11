"""SQS consumer: raw payload -> validated curated records (+ quarantine) -> risk queue."""
from __future__ import annotations

import json

from shared.config.ruleset import load_ruleset
from shared.models import HAZARD_FLOOD, Q_INVALID, Q_MISSING, USABLE_QUALITY
from shared.providers import open_meteo
from shared.repositories import storage
from shared.utils.metrics import emit, log
from shared.utils.timeutil import parse_utc
from shared.validation import dedupe_records, validate_observation


def process(message: dict) -> dict:
    """Pure-ish core (S3/SQS calls only) so it is easy to test with stubs."""
    ruleset = load_ruleset()
    location_id = message["locationId"]
    retrieved_at = parse_utc(message["retrievedAt"])
    curated_key = storage.curated_key(HAZARD_FLOOD, location_id, retrieved_at)
    quarantine_key = storage.quarantine_key(HAZARD_FLOOD, location_id, retrieved_at)

    raw = storage.get_bytes(message["rawKey"])
    try:
        records = dedupe_records(open_meteo.parse(raw, location_id, retrieved_at))
    except ValueError as exc:
        # Permanent failure: retrying cannot help. Quarantine a marker and move on.
        storage.put_jsonl(quarantine_key, [{"rawKey": message["rawKey"], "reason": f"unparsable_payload: {exc}"}])
        emit("InvalidRecords", 1, provider=message.get("provider", "unknown"))
        log("ERROR", "payload quarantined", rawKey=message["rawKey"])
        return {"status": "quarantined"}

    good, bad, counts = [], [], {"invalid": 0, "missing": 0}
    for rec in records:
        quality, reasons = validate_observation(rec, ruleset)
        rec["quality"], rec["qualityReasons"] = quality, reasons
        if quality in USABLE_QUALITY:
            good.append(rec)
        else:
            bad.append(rec)
            counts["invalid" if quality == Q_INVALID else "missing"] += 1

    storage.put_jsonl(curated_key, good)
    if bad:
        storage.put_jsonl(quarantine_key, bad)
    emit("InvalidRecords", counts["invalid"], provider=message.get("provider", "unknown"))
    emit("MissingRecords", counts["missing"], provider=message.get("provider", "unknown"))

    storage.send(
        "RISK_QUEUE_URL",
        {
            "locationId": location_id,
            "curatedKey": curated_key,
            "quarantineKey": quarantine_key if bad else None,
            "rawKey": message["rawKey"],
            "provider": message.get("provider"),
            "retrievedAt": message["retrievedAt"],
            "counts": counts,
        },
    )
    return {"status": "ok", "valid": len(good), **counts}


def handler(event, context=None):
    failures = []
    for rec in event.get("Records", []):
        try:
            process(json.loads(rec["body"]))
        except Exception as exc:  # noqa: BLE001
            log("ERROR", "processing failed", messageId=rec.get("messageId"), error=type(exc).__name__)
            failures.append({"itemIdentifier": rec["messageId"]})
    return {"batchItemFailures": failures}
