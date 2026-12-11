import json
import urllib.error
from datetime import datetime, timezone

import pytest

from shared.providers import open_meteo
from shared.utils.timeutil import floor_hour, iso_z, parse_utc
from shared.utils.units import to_mm
from shared.validation import dedupe_records, validate_coordinates, validate_observation

RETRIEVED = datetime(2026, 12, 12, 6, 10, tzinfo=timezone.utc)
PAYLOAD = {
    "timezone": "GMT",
    "hourly_units": {"precipitation": "mm"},
    "hourly": {
        "time": ["2026-12-12T05:00", "2026-12-12T06:00", "2026-12-12T07:00", "2026-12-12T08:00"],
        "precipitation": [1.5, None, 0.2, 400.0],
    },
}


def test_unit_conversion():
    assert to_mm(1, "inch") == 25.4
    assert to_mm(2.5, "mm") == 2.5
    assert to_mm(None, "mm") is None
    with pytest.raises(ValueError):
        to_mm(1, "furlongs")


def test_timestamp_parsing_normalises_to_utc():
    assert iso_z(parse_utc("2026-12-12T05:30:00+05:30")) == "2026-12-12T00:00:00Z"
    assert iso_z(parse_utc("2026-12-12T00:00")) == "2026-12-12T00:00:00Z"
    assert iso_z(parse_utc("2026-12-12T00:00:00Z")) == "2026-12-12T00:00:00Z"
    with pytest.raises(ValueError):
        parse_utc("not a date")
    assert floor_hour(RETRIEVED).minute == 0


def test_parse_labels_analysis_vs_forecast_and_keeps_provenance(ruleset):
    recs = open_meteo.parse(json.dumps(PAYLOAD), "loc-1", RETRIEVED)
    assert [r["dataKind"] for r in recs] == ["analysis", "analysis", "forecast", "forecast"]
    first = recs[0]
    assert first["recordId"] == "open-meteo:loc-1:rainfall:2026-12-12T05:00:00Z"
    assert first["retrievedAt"] == "2026-12-12T06:10:00Z"
    assert first["unit"] == "mm" and first["originalUnit"] == "mm"
    assert first["license"] and first["schemaVersion"] == "1.0"


def test_parse_rejects_malformed_payload():
    with pytest.raises(ValueError):
        open_meteo.parse(b'{"hourly": {}}', "loc-1", RETRIEVED)
    with pytest.raises(ValueError):
        open_meteo.parse(b"not json", "loc-1", RETRIEVED)


def test_quality_states(ruleset):
    recs = open_meteo.parse(PAYLOAD, "loc-1", RETRIEVED)
    states = [validate_observation(r, ruleset)[0] for r in recs]
    assert states == ["validated", "missing", "validated", "invalid"]  # 400 mm/h is implausible


def test_suspect_negative_and_missing_field(ruleset):
    rec = open_meteo.parse(PAYLOAD, "loc-1", RETRIEVED)[0]
    assert validate_observation({**rec, "value": 150.0}, ruleset)[0] == "suspect"
    assert validate_observation({**rec, "value": -1.0}, ruleset)[0] == "invalid"
    assert validate_observation({**rec, "value": float("nan")}, ruleset)[0] == "invalid"
    assert validate_observation({**rec, "observedAt": "garbage"}, ruleset)[0] == "invalid"
    no_id = {k: v for k, v in rec.items() if k != "recordId"}
    assert validate_observation(no_id, ruleset)[0] == "invalid"


def test_invalid_coordinates_are_flagged():
    assert validate_coordinates(95, 10) == ["latitude_out_of_range"]
    assert validate_coordinates(10, 200) == ["longitude_out_of_range"]
    assert validate_coordinates("x", 1) == ["coordinates_not_numeric"]
    assert validate_coordinates(19.07, 72.87) == []
    with pytest.raises(ValueError):
        open_meteo.build_url(95, 10)


def test_duplicate_records_are_dropped():
    recs = open_meteo.parse(PAYLOAD, "loc-1", RETRIEVED)
    assert len(dedupe_records(recs + recs)) == len(recs)


def test_fetch_retries_then_succeeds(monkeypatch):
    calls = {"n": 0}

    class Resp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b"{}"

    def fake_urlopen(req, timeout):
        calls["n"] += 1
        if calls["n"] < 3:
            raise urllib.error.HTTPError(req.full_url, 503, "busy", {}, None)
        return Resp()

    monkeypatch.setattr(open_meteo.urllib.request, "urlopen", fake_urlopen)
    sleeps = []
    assert open_meteo.fetch("https://x", sleep=sleeps.append) == b"{}"
    assert calls["n"] == 3 and sleeps == [1.0, 2.0]


def test_fetch_gives_up_and_does_not_retry_client_errors(monkeypatch):
    def always_503(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 503, "busy", {}, None)

    monkeypatch.setattr(open_meteo.urllib.request, "urlopen", always_503)
    with pytest.raises(open_meteo.ProviderError):
        open_meteo.fetch("https://x", attempts=2, sleep=lambda s: None)

    calls = {"n": 0}

    def not_found(req, timeout):
        calls["n"] += 1
        raise urllib.error.HTTPError(req.full_url, 404, "nope", {}, None)

    monkeypatch.setattr(open_meteo.urllib.request, "urlopen", not_found)
    with pytest.raises(open_meteo.ProviderError):
        open_meteo.fetch("https://x", sleep=lambda s: None)
    assert calls["n"] == 1
