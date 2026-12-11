"""End-to-end pipeline test with S3/SQS replaced by in-memory fakes."""
import json
from datetime import datetime, timezone

import pytest

from functions.calculate_risk import app as calc
from functions.validate_normalize import app as norm
from shared.repositories import storage

RETRIEVED = datetime(2026, 12, 12, 6, 10, tzinfo=timezone.utc)


def payload(per_hour=0.5, bad_at=None):
    times = [f"2026-12-{d:02d}T{h:02d}:00" for d in range(9, 16) for h in range(24)]
    first = times.index("2026-12-09T07:00")  # as_of 06:00 -> 72 h back .. 72 h forward
    times = times[first : first + 144]
    values = [per_hour] * len(times)
    if bad_at is not None:
        values[bad_at] = 999.0
    return {"timezone": "GMT", "hourly_units": {"precipitation": "mm"}, "hourly": {"time": times, "precipitation": values}}


@pytest.fixture
def fakes(monkeypatch):
    s3, queue = {}, []
    monkeypatch.setattr(storage, "get_bytes", lambda k: s3[k])
    monkeypatch.setattr(storage, "put_bytes", lambda k, b, ct, metadata=None: s3.__setitem__(k, b))
    monkeypatch.setattr(storage, "put_jsonl", lambda k, rows: s3.__setitem__(k, "\n".join(json.dumps(r) for r in rows).encode()))
    monkeypatch.setattr(storage, "get_jsonl", lambda k: [json.loads(l) for l in s3[k].decode().splitlines()])
    monkeypatch.setattr(storage, "send", lambda q, m: queue.append((q, m)))
    return s3, queue


def message(s3, doc):
    key = "raw/provider=open-meteo/x.json"
    s3[key] = json.dumps(doc).encode()
    return {"rawKey": key, "locationId": "in-mumbai", "provider": "open-meteo", "retrievedAt": "2026-12-12T06:10:00Z"}


def test_raw_to_indicator(fakes):
    s3, queue = fakes
    result = norm.process(message(s3, payload(per_hour=0.5, bad_at=3)))
    assert result["invalid"] == 1 and result["valid"] == 143
    assert any(k.startswith("quarantine/") for k in s3)  # invalid record quarantined, not dropped
    assert any(k.startswith("curated/") for k in s3)

    q, risk_msg = queue[-1]
    assert q == "RISK_QUEUE_URL" and risk_msg["counts"]["invalid"] == 1
    obs = storage.get_jsonl(risk_msg["curatedKey"])
    item = calc.build_item(risk_msg, obs, now=RETRIEVED)

    assert item["observedAt"] == "2026-12-12T06:00:00Z"
    assert item["rulesetVersion"] == "prototype-1.0"
    assert item["riskLevel"] != "insufficient_data" and "riskScore" in item
    assert item["dataQuality"]["invalidCount"] == 1
    assert len(item["series"]["values"]) == 144
    assert item["sourceRefs"][0]["rawKey"] == risk_msg["rawKey"]


def test_reprocessing_is_idempotent(fakes):
    s3, queue = fakes
    msg = message(s3, payload())
    norm.process(msg)
    keys_first = set(s3)
    norm.process(msg)  # SQS redelivery
    assert set(s3) == keys_first  # deterministic keys: same objects overwritten


def test_unparsable_payload_is_quarantined_not_retried(fakes):
    s3, queue = fakes
    msg = message(s3, {"unexpected": True})
    assert norm.process(msg) == {"status": "quarantined"}
    assert not queue and any(k.startswith("quarantine/") for k in s3)


def test_empty_forecast_yields_insufficient_item_without_score(fakes):
    s3, queue = fakes
    doc = payload()
    doc["hourly"]["time"], doc["hourly"]["precipitation"] = doc["hourly"]["time"][:72], doc["hourly"]["precipitation"][:72]
    norm.process(message(s3, doc))
    _, risk_msg = queue[-1]
    item = calc.build_item(risk_msg, storage.get_jsonl(risk_msg["curatedKey"]), now=RETRIEVED)
    assert item["riskLevel"] == "insufficient_data" and "riskScore" not in item
