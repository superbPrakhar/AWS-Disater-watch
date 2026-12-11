"""Transparent, configurable rainfall indicator engine.

S = w_recent * R + w_forecast * F (+ w_geo * G when enabled)

Each of R and F is a weighted mean of components, each component being
``min(value / fullScale, 1) * 100``. All numbers come from ``ruleset.json`` and
the ruleset version is stored with every score.

Safety rule: missing, stale or incomplete inputs NEVER become a low score. The
engine returns ``insufficient_data`` with ``riskScore = None`` instead.
"""
from __future__ import annotations

from datetime import datetime, timedelta

from shared.models import (
    INSUFFICIENT,
    Q_MISSING,
    Q_STALE,
    Q_SUSPECT,
    Q_VALIDATED,
    USABLE_QUALITY,
)
from shared.utils.timeutil import hours, iso_z, parse_utc

HOUR = timedelta(hours=1)


def level_for(score: int, ruleset: dict) -> str:
    for band in sorted(ruleset["bands"], key=lambda b: b["min"], reverse=True):
        if score >= band["min"]:
            return band["level"]
    return ruleset["bands"][0]["level"]


def normalise(value: float, full_scale: float) -> float:
    return max(0.0, min(value / full_scale, 1.0)) * 100.0


def _window(usable: dict[datetime, float], start_excl: datetime, end_incl: datetime) -> dict:
    expected = int((end_incl - start_excl) / HOUR)
    vals = [usable[t] for k in range(1, expected + 1) if (t := start_excl + k * HOUR) in usable]
    return {
        "sum": round(sum(vals), 2) if vals else None,
        "peak": round(max(vals), 2) if vals else None,
        "present": len(vals),
        "expected": expected,
        "coverage": round(len(vals) / expected, 3) if expected else 0.0,
    }


def _group_score(components: dict, values: dict[str, float | None]) -> float | None:
    total_w = 0.0
    acc = 0.0
    for name, cfg in components.items():
        v = values.get(name)
        if v is None:
            return None  # a required component is unavailable: no silent zero
        acc += cfg["weight"] * normalise(v, cfg["fullScaleMm"])
        total_w += cfg["weight"]
    return acc / total_w if total_w else None


def compute_risk(
    observations: list[dict],
    as_of: datetime,
    now: datetime,
    ruleset: dict,
    geographic: float | None = None,
    counts: dict | None = None,
) -> dict:
    """Compute one indicator. ``as_of`` is the hour boundary splitting observed/forecast."""
    counts = counts or {}
    fresh = ruleset["freshness"]
    usable: dict[datetime, float] = {}
    suspect = 0
    for o in observations:
        if o.get("quality") in USABLE_QUALITY and o.get("value") is not None:
            usable[parse_utc(o["observedAt"])] = float(o["value"])
            suspect += o["quality"] == Q_SUSPECT

    w = {
        "recent24h": _window(usable, as_of - hours(24), as_of),
        "recent72h": _window(usable, as_of - hours(72), as_of),
        "forecast24h": _window(usable, as_of, as_of + hours(24)),
        "forecast48h": _window(usable, as_of, as_of + hours(48)),
    }
    min_cov = fresh["minCoverage"]
    ok = {k: v["coverage"] >= min_cov for k, v in w.items()}

    observed_times = [t for t in usable if t <= as_of]
    latest = max(observed_times) if observed_times else None
    # No observation at all is "missing" (handled below), not "stale".
    stale = latest is not None and (
        (as_of - latest) > hours(fresh["maxObservationAgeHours"])
        or (now - as_of) > hours(fresh["maxIndicatorAgeHours"])
    )

    missing: list[str] = []
    if not (ok["recent24h"] and ok["recent72h"]):
        missing.append("recent_rainfall")
    if not (ok["forecast24h"] and ok["forecast48h"]):
        missing.append("forecast_rainfall")
    if ruleset["weights"].get("geographic", 0) > 0 and geographic is None:
        missing.append("geographic_context")

    recent_vals = {
        "accum_24h": w["recent24h"]["sum"] if ok["recent24h"] else None,
        "accum_72h": w["recent72h"]["sum"] if ok["recent72h"] else None,
        "peak_hourly_24h": w["recent24h"]["peak"] if ok["recent24h"] else None,
    }
    fc_vals = {
        "accum_24h": w["forecast24h"]["sum"] if ok["forecast24h"] else None,
        "accum_48h": w["forecast48h"]["sum"] if ok["forecast48h"] else None,
    }

    score: int | None = None
    contributions: dict = {}
    if not missing and not stale:
        r = _group_score(ruleset["recent"]["components"], recent_vals)
        f = _group_score(ruleset["forecast"]["components"], fc_vals)
        if r is not None and f is not None:
            wt = ruleset["weights"]
            total = wt["recent"] * r + wt["forecast"] * f
            contributions = {
                "recent": {"score": round(r, 1), "weight": wt["recent"]},
                "forecast": {"score": round(f, 1), "weight": wt["forecast"]},
            }
            if wt.get("geographic", 0) > 0:
                total += wt["geographic"] * float(geographic)
                contributions["geographic"] = {"score": round(float(geographic), 1), "weight": wt["geographic"]}
            score = max(0, min(100, int(total + 0.5)))

    if stale:
        status = Q_STALE
    elif missing or score is None:
        status = Q_MISSING
    else:
        status = Q_SUSPECT if suspect else Q_VALIDATED

    def r1(x):
        return None if x is None else round(x, 1)

    return {
        "hazardType": ruleset.get("hazard", "flood"),
        "riskScore": score,
        "riskLevel": level_for(score, ruleset) if score is not None else INSUFFICIENT,
        "asOf": iso_z(as_of),
        "rulesetVersion": ruleset["version"],
        "dataQuality": {
            "status": status,
            "latestObservationAt": iso_z(latest) if latest else None,
            "stale": bool(stale),
            "missingInputs": missing,
            "coverage": {k: v["coverage"] for k, v in w.items()},
            "suspectCount": suspect,
            "invalidCount": int(counts.get("invalid", 0)),
            "missingCount": int(counts.get("missing", 0)),
        },
        "indicators": {
            "recentRainfall": {
                "accum24h": r1(recent_vals["accum_24h"]),
                "accum72h": r1(recent_vals["accum_72h"]),
                "peakHourly24h": r1(recent_vals["peak_hourly_24h"]),
                "unit": "mm",
                "window": f"72 h ending {iso_z(as_of)} (model analysis, not gauge readings)",
            },
            "forecastRainfall": {
                "accum24h": r1(fc_vals["accum_24h"]),
                "accum48h": r1(fc_vals["accum_48h"]),
                "unit": "mm",
                "window": f"48 h starting {iso_z(as_of)} (forecast)",
            },
        },
        "contributions": contributions,
    }


def build_series(observations: list[dict], as_of: datetime) -> dict:
    """Compact hourly series (-72 h .. +72 h) for charts. Missing hours stay None."""
    usable = {
        parse_utc(o["observedAt"]): float(o["value"])
        for o in observations
        if o.get("quality") in USABLE_QUALITY and o.get("value") is not None
    }
    start = as_of - hours(71)
    values = [usable.get(start + k * HOUR) for k in range(0, 144)]
    return {"start": iso_z(start), "stepHours": 1, "observedUntil": iso_z(as_of), "unit": "mm", "values": values}
