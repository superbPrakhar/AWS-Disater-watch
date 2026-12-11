"""Record validation. Invalid records are quarantined, never silently dropped."""
from __future__ import annotations

import math

from shared.models import Q_INVALID, Q_MISSING, Q_SUSPECT, Q_VALIDATED
from shared.utils.timeutil import parse_utc

REQUIRED_FIELDS = (
    "recordId",
    "provider",
    "locationId",
    "observedAt",
    "retrievedAt",
    "metric",
    "unit",
    "schemaVersion",
)


def validate_coordinates(lat, lon) -> list[str]:
    problems = []
    try:
        if not -90 <= float(lat) <= 90:
            problems.append("latitude_out_of_range")
        if not -180 <= float(lon) <= 180:
            problems.append("longitude_out_of_range")
    except (TypeError, ValueError):
        problems.append("coordinates_not_numeric")
    return problems


def validate_observation(rec: dict, ruleset: dict) -> tuple[str, list[str]]:
    """Return (quality, reasons) for one normalised observation."""
    reasons: list[str] = [r for r in rec.get("qualityReasons", []) if r != "value_missing"]

    for field in REQUIRED_FIELDS:
        if rec.get(field) in (None, ""):
            reasons.append(f"missing_field:{field}")
    for field in ("observedAt", "retrievedAt"):
        if rec.get(field):
            try:
                parse_utc(rec[field])
            except ValueError:
                reasons.append(f"bad_timestamp:{field}")
    if rec.get("unit") not in (None, "", "mm"):
        reasons.append("unit_not_normalised")
    if reasons:
        return Q_INVALID, reasons

    value = rec.get("value")
    if value is None:
        return Q_MISSING, ["value_missing"]
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return Q_INVALID, ["value_not_finite_number"]

    limits = ruleset["validation"]
    if value < 0:
        return Q_INVALID, ["negative_rainfall"]
    if value > limits["maxHourlyMm"]:
        return Q_INVALID, ["implausible_hourly_rainfall"]
    if value > limits["suspectHourlyMm"]:
        return Q_SUSPECT, ["very_high_hourly_rainfall"]
    return Q_VALIDATED, []


def dedupe_records(records: list[dict]) -> list[dict]:
    """Keep the first record per recordId (deterministic keys make re-runs idempotent)."""
    seen: set[str] = set()
    unique = []
    for r in records:
        rid = r.get("recordId")
        if rid in seen:
            continue
        seen.add(rid)
        unique.append(r)
    return unique
