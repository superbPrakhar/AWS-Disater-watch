"""Turn a stored indicator item into the public API shape (spec section 13)."""
from __future__ import annotations

from datetime import datetime

from shared.models import ATTRIBUTION, DISCLAIMER, INSUFFICIENT, LIMITATIONS, OFFICIAL_LINKS, Q_STALE
from shared.utils.timeutil import hours, parse_utc

INSUFFICIENT_MESSAGE = (
    "Insufficient or stale data: no risk indicator is shown. "
    "This does NOT mean the risk is low."
)


def present_indicator(item: dict, now: datetime, ruleset: dict, include_series: bool = False) -> dict:
    dq = dict(item.get("dataQuality", {}))
    level = item.get("riskLevel", INSUFFICIENT)
    score = item.get("riskScore")
    last_known = None

    # A score older than the freshness window must not keep looking current.
    age_limit = hours(ruleset["freshness"]["maxIndicatorAgeHours"])
    if level != INSUFFICIENT and now - parse_utc(item["calculatedAt"]) > age_limit:
        last_known = {"riskScore": score, "riskLevel": level, "calculatedAt": item["calculatedAt"]}
        level, score = INSUFFICIENT, None
        dq.update(status=Q_STALE, stale=True)

    out = {
        "locationId": item["locationId"],
        "hazardType": item.get("hazardType", "flood"),
        "riskScore": score,
        "riskLevel": level,
        "calculatedAt": item["calculatedAt"],
        "asOf": item.get("observedAt"),
        "dataQuality": dq,
        "indicators": item.get("indicators", {}),
        "contributions": item.get("contributions", {}),
        "methodology": {
            "type": "configurable_weighted_rules",
            "version": item.get("rulesetVersion", ruleset["version"]),
            "limitations": LIMITATIONS,
        },
        "sources": item.get("sourceRefs", []),
        "attribution": ATTRIBUTION,
        "disclaimer": DISCLAIMER,
        "officialLinks": OFFICIAL_LINKS,
    }
    if level == INSUFFICIENT:
        out["message"] = INSUFFICIENT_MESSAGE
    if last_known:
        out["lastKnown"] = last_known
    if include_series and "series" in item:
        out["series"] = item["series"]
    return out
