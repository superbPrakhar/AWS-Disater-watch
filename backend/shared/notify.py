"""Pure notification logic: matching, de-duplication keys and message text."""
from __future__ import annotations

import hashlib

from shared.models import (
    ATTRIBUTION,
    DISCLAIMER,
    INSUFFICIENT,
    LEVEL_RANK,
    OFFICIAL_LINKS,
)

LEVEL_LABEL = {
    "lower_indicator": "Lower indicator",
    "watch_indicator": "Watch indicator",
    "elevated_indicator": "Elevated indicator",
    "high_indicator": "High indicator",
}


def threshold_met(risk_level: str, threshold: str) -> bool:
    """True when the computed level reaches the user's threshold. Insufficient data never alerts."""
    if risk_level == INSUFFICIENT or risk_level not in LEVEL_RANK or threshold not in LEVEL_RANK:
        return False
    return LEVEL_RANK[risk_level] >= LEVEL_RANK[threshold]


def dedupe_key(user_id: str, subscription_id: str, risk_level: str, as_of: str) -> str:
    """One alert per subscription, per level, per UTC day (as_of is ISO-8601)."""
    return f"{user_id}|{subscription_id}|{risk_level}|{as_of[:10]}"


def notification_id(subscription_id: str, risk_level: str, as_of: str) -> str:
    """Deterministic sort key: re-delivery of the same event maps to the same item."""
    digest = hashlib.sha256(f"{subscription_id}|{risk_level}".encode()).hexdigest()[:10]
    return f"{as_of[:10]}#{digest}"


def match_subscriptions(indicator: dict, subscriptions: list[dict]) -> list[dict]:
    """Build notification events for subscriptions whose threshold the indicator meets."""
    events = []
    level, as_of = indicator.get("riskLevel"), indicator.get("observedAt", "")
    for sub in subscriptions:
        if not sub.get("enabled", False) or sub.get("channel") != "email":
            continue
        if sub.get("hazardType", "flood") != indicator.get("hazardType", "flood"):
            continue
        if not threshold_met(level, sub.get("threshold", "")):
            continue
        events.append(
            {
                "userId": sub["userId"],
                "subscriptionId": sub["subscriptionId"],
                "locationId": indicator["locationId"],
                "email": sub.get("email"),
                "riskLevel": level,
                "riskScore": indicator.get("riskScore"),
                "asOf": as_of,
                "calculatedAt": indicator.get("calculatedAt"),
                "rulesetVersion": indicator.get("rulesetVersion"),
                "threshold": sub["threshold"],
                "dedupeKey": dedupe_key(sub["userId"], sub["subscriptionId"], level, as_of),
                "notificationId": notification_id(sub["subscriptionId"], level, as_of),
            }
        )
    return events


def build_email(event: dict, location_name: str, app_url: str) -> tuple[str, str]:
    """Return (subject, plain-text body). Factual and cautious by design."""
    label = LEVEL_LABEL.get(event["riskLevel"], event["riskLevel"])
    subject = f"DisasterWatch: {label} for {location_name} (not an official warning)"
    links = "\n".join(f"  - {l['name']}: {l['url']}" for l in OFFICIAL_LINKS)
    body = f"""DisasterWatch rainfall indicator update

Location: {location_name}
Flood-related rainfall indicator: {label} (score {event.get('riskScore')}/100)
Why you received this: the indicator reached your chosen threshold ({LEVEL_LABEL.get(event['threshold'], event['threshold'])}).
Data time (UTC): {event['asOf']}   Calculated (UTC): {event.get('calculatedAt')}
Method: configurable weighted rainfall rules, version {event.get('rulesetVersion')}.

Uncertainty: this is an estimate from model analysis and forecast data. Forecasts can
change and local conditions may differ. Check the times above before relying on it.

THIS IS NOT AN OFFICIAL WARNING. For official alerts and instructions, consult:
{links}

View details or pause/delete this subscription: {app_url}/subscriptions

{DISCLAIMER}
{ATTRIBUTION}
"""
    return subject, body
