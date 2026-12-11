from datetime import timedelta

from shared.notify import build_email, dedupe_key, match_subscriptions, notification_id, threshold_met
from shared.presentation import present_indicator

from .conftest import NOW

INDICATOR = {
    "locationId": "in-mumbai", "hazardType": "flood", "observedAt": "2026-12-12T06:00:00Z",
    "calculatedAt": "2026-12-12T06:20:00Z", "riskLevel": "elevated_indicator", "riskScore": 61,
    "rulesetVersion": "prototype-1.0", "dataQuality": {"status": "validated", "stale": False},
}


def sub(**kw):
    base = {"userId": "u1", "subscriptionId": "s1", "locationId": "in-mumbai", "hazardType": "flood",
            "threshold": "watch_indicator", "channel": "email", "enabled": True, "email": "a@example.com"}
    return {**base, **kw}


def test_threshold_logic():
    assert threshold_met("high_indicator", "elevated_indicator")
    assert threshold_met("watch_indicator", "watch_indicator")
    assert not threshold_met("lower_indicator", "watch_indicator")
    assert not threshold_met("insufficient_data", "watch_indicator")  # missing data never alerts


def test_matching_respects_enabled_and_threshold():
    subs = [sub(), sub(subscriptionId="s2", enabled=False), sub(subscriptionId="s3", threshold="high_indicator"),
            sub(subscriptionId="s4", channel="sms")]
    events = match_subscriptions(INDICATOR, subs)
    assert [e["subscriptionId"] for e in events] == ["s1"]


def test_dedupe_key_is_deterministic_per_day_and_level():
    a = dedupe_key("u1", "s1", "elevated_indicator", "2026-12-12T06:00:00Z")
    assert a == dedupe_key("u1", "s1", "elevated_indicator", "2026-12-12T09:00:00Z")
    assert a != dedupe_key("u1", "s1", "high_indicator", "2026-12-12T06:00:00Z")
    assert a != dedupe_key("u1", "s1", "elevated_indicator", "2026-12-13T06:00:00Z")
    assert notification_id("s1", "elevated_indicator", "2026-12-12T06:00:00Z") == \
        notification_id("s1", "elevated_indicator", "2026-12-12T21:00:00Z")


def test_email_is_cautious_and_complete():
    ev = match_subscriptions(INDICATOR, [sub()])[0]
    subject, body = build_email(ev, "Mumbai", "https://app.example")
    assert "not an official warning" in subject.lower()
    for needle in ("NOT AN OFFICIAL WARNING", "2026-12-12T06:00:00Z", "Uncertainty", "imd.gov.in",
                   "prototype-1.0", "https://app.example/subscriptions"):
        assert needle in body


def test_fresh_indicator_is_presented(ruleset):
    p = present_indicator({**INDICATOR, "series": {"values": []}}, NOW, ruleset, include_series=True)
    assert p["riskScore"] == 61 and p["riskLevel"] == "elevated_indicator"
    assert p["methodology"]["version"] == "prototype-1.0"
    assert "Not an official warning" in p["methodology"]["limitations"]
    assert p["officialLinks"] and p["attribution"] and "series" in p


def test_old_indicator_becomes_stale_not_low(ruleset):
    later = NOW + timedelta(hours=6)
    p = present_indicator(INDICATOR, later, ruleset)
    assert p["riskLevel"] == "insufficient_data" and p["riskScore"] is None
    assert p["dataQuality"]["status"] == "stale" and p["dataQuality"]["stale"] is True
    assert p["lastKnown"]["riskScore"] == 61
    assert "does NOT mean" in p["message"]
