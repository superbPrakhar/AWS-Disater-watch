"""Scheduled ingestion: fetch provider data, store the raw payload, queue processing.

Invoked by EventBridge Scheduler. For a controlled manual refresh, invoke the
function with ``{"locationIds": ["in-mumbai"]}``.
"""
from __future__ import annotations

import json
import time

from shared.models import HAZARD_FLOOD, PROVIDER_OPEN_METEO
from shared.providers import open_meteo
from shared.repositories import locations, runs, storage
from shared.utils.metrics import emit, log
from shared.utils.timeutil import iso_z, utcnow
from shared.utils.timeutil import compact

PAUSE_BETWEEN_CALLS_S = 0.3  # be polite to a free public API


def handler(event, context=None):
    started = utcnow()
    wanted = set((event or {}).get("locationIds") or [])
    locs = [l for l in locations.list_locations(force=True) if not wanted or l["locationId"] in wanted]

    ok, failed = [], []
    for loc in locs:
        retrieved_at = utcnow()
        try:
            url = open_meteo.build_url(float(loc["latitude"]), float(loc["longitude"]))
            raw = open_meteo.fetch(url)
            key = storage.raw_key(PROVIDER_OPEN_METEO, loc["locationId"], retrieved_at)
            storage.put_bytes(
                key,
                raw,
                "application/json",
                metadata={"provider": PROVIDER_OPEN_METEO, "retrieved-at": iso_z(retrieved_at), "license": open_meteo.LICENSE},
            )
            storage.send(
                "PROCESSING_QUEUE_URL",
                {
                    "rawKey": key,
                    "locationId": loc["locationId"],
                    "provider": PROVIDER_OPEN_METEO,
                    "retrievedAt": iso_z(retrieved_at),
                    "runId": compact(started),
                },
            )
            ok.append(loc["locationId"])
        except Exception as exc:  # noqa: BLE001 - one bad location must not stop the run
            failed.append({"locationId": loc["locationId"], "error": type(exc).__name__})
            log("ERROR", "ingestion failed", locationId=loc["locationId"], error=type(exc).__name__)
        time.sleep(PAUSE_BETWEEN_CALLS_S)

    run = {
        "provider": PROVIDER_OPEN_METEO,
        "startedAt": iso_z(started),
        "finishedAt": iso_z(utcnow()),
        "hazardType": HAZARD_FLOOD,
        "attempted": len(locs),
        "succeeded": len(ok),
        "failed": failed,
        "status": "success" if ok and not failed else ("partial" if ok else "failed"),
    }
    runs.record_run(run)
    emit("IngestionSuccess", len(ok), provider=PROVIDER_OPEN_METEO)
    emit("IngestionFailure", len(failed), provider=PROVIDER_OPEN_METEO)
    if locs and not ok:
        raise RuntimeError("all locations failed to ingest")  # visible in Lambda error alarm
    return json.loads(json.dumps(run))
