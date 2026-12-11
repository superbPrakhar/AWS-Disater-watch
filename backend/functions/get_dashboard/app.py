"""Public read API: health, location search, risk, history, dashboard summary."""
from __future__ import annotations

import re

from shared.config.ruleset import load_ruleset
from shared.models import ATTRIBUTION, DISCLAIMER, INSUFFICIENT, OFFICIAL_LINKS, Q_MISSING
from shared.presentation import INSUFFICIENT_MESSAGE, present_indicator
from shared.repositories import indicators, locations
from shared.utils.http import ApiError, make_handler, query_int
from shared.utils.timeutil import iso_z, utcnow

LOCATION_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


def _location_id(event: dict) -> str:
    lid = (event.get("pathParameters") or {}).get("locationId", "")
    if not LOCATION_ID.match(lid):
        raise ApiError(400, "Invalid locationId")
    return lid


def _public_location(loc: dict) -> dict:
    return {k: loc.get(k) for k in ("locationId", "name", "region", "latitude", "longitude")}


def health(event):
    return {"status": "ok", "time": iso_z(utcnow())}


def search(event):
    q = (event.get("queryStringParameters") or {}).get("q", "")
    if len(q) > 64:
        raise ApiError(400, "q must be at most 64 characters")
    limit = query_int(event, "limit", 20, 1, 50)
    return {"items": [_public_location(l) for l in locations.search(q, limit)]}


def risk(event):
    lid = _location_id(event)
    loc = locations.get_location(lid)
    if not loc:
        raise ApiError(404, "Location not found")
    item = indicators.latest(lid)
    if not item:
        raise ApiError(404, "Current data is not available for this location.", "DATA_UNAVAILABLE")
    out = present_indicator(item, utcnow(), load_ruleset(), include_series=True)
    out["location"] = _public_location(loc)
    return out


def history(event):
    lid = _location_id(event)
    if not locations.get_location(lid):
        raise ApiError(404, "Location not found")
    limit = query_int(event, "limit", 48, 1, 168)
    points = []
    for it in indicators.history(lid, limit):
        points.append(
            {
                "asOf": it["observedAt"],
                "calculatedAt": it.get("calculatedAt"),
                "riskScore": it.get("riskScore"),
                "riskLevel": it.get("riskLevel", INSUFFICIENT),
                "status": it.get("dataQuality", {}).get("status"),
                "recentAccum24h": it.get("indicators", {}).get("recentRainfall", {}).get("accum24h"),
                "forecastAccum24h": it.get("indicators", {}).get("forecastRainfall", {}).get("accum24h"),
                "rulesetVersion": it.get("rulesetVersion"),
            }
        )
    return {"locationId": lid, "items": list(reversed(points))}


def summary(event):
    ruleset, now = load_ruleset(), utcnow()
    rows, newest = [], None
    for loc in locations.list_locations():
        item = indicators.latest(loc["locationId"])
        if item:
            p = present_indicator(item, now, ruleset)
            newest = max(newest or p["calculatedAt"], p["calculatedAt"])
            risk_part = {k: p[k] for k in ("riskScore", "riskLevel", "calculatedAt", "dataQuality")}
        else:
            risk_part = {
                "riskScore": None,
                "riskLevel": INSUFFICIENT,
                "calculatedAt": None,
                "dataQuality": {"status": Q_MISSING, "stale": False, "missingInputs": ["all"]},
            }
        rows.append({"location": _public_location(loc), "risk": risk_part})
    return {
        "items": rows,
        "lastUpdated": newest,
        "insufficientMessage": INSUFFICIENT_MESSAGE,
        "attribution": ATTRIBUTION,
        "disclaimer": DISCLAIMER,
        "officialLinks": OFFICIAL_LINKS,
    }


handler = make_handler(
    {
        "GET /health": health,
        "GET /locations/search": search,
        "GET /locations/{locationId}/risk": risk,
        "GET /locations/{locationId}/history": history,
        "GET /dashboard/summary": summary,
    }
)
