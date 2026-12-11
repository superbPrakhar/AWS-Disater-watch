"""Authenticated user API: subscriptions CRUD and notification history.

Every operation derives the user from the verified JWT ``sub`` claim and addresses
items by (userId, subscriptionId), so one user can never reach another's data.
"""
from __future__ import annotations

import re
import uuid

from shared.models import HAZARD_FLOOD, THRESHOLD_LEVELS
from shared.repositories import dynamo, locations, notifications, subscriptions
from shared.utils.http import ApiError, json_body, make_handler, query_int, require_user
from shared.utils.timeutil import iso_z, utcnow

LOCATION_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
SUB_ID = re.compile(r"^[0-9a-f-]{36}$")
ALLOWED_CREATE = {"locationId", "hazardType", "threshold", "channel", "enabled"}
ALLOWED_PATCH = {"threshold", "enabled"}


def _public(sub: dict) -> dict:
    # The stored email is never echoed back to the browser.
    return {k: v for k, v in sub.items() if k not in ("email", "userId")}


def _sub_id(event: dict) -> str:
    sid = (event.get("pathParameters") or {}).get("subscriptionId", "")
    if not SUB_ID.match(sid):
        raise ApiError(400, "Invalid subscriptionId")
    return sid


def _check_threshold(value):
    if value not in THRESHOLD_LEVELS:
        raise ApiError(400, f"threshold must be one of: {', '.join(THRESHOLD_LEVELS)}")
    return value


def _check_enabled(value):
    if not isinstance(value, bool):
        raise ApiError(400, "enabled must be a boolean")
    return value


def list_subs(event):
    user = require_user(event)
    items = sorted(subscriptions.list_for_user(user["userId"]), key=lambda s: s.get("createdAt", ""))
    return {"items": [_public(s) for s in items]}


def create_sub(event):
    user = require_user(event)
    body = json_body(event)
    unknown = set(body) - ALLOWED_CREATE
    if unknown:
        raise ApiError(400, f"Unknown field(s): {', '.join(sorted(unknown))}")
    lid = body.get("locationId", "")
    if not isinstance(lid, str) or not LOCATION_ID.match(lid):
        raise ApiError(400, "locationId is required")
    if body.get("hazardType", HAZARD_FLOOD) != HAZARD_FLOOD:
        raise ApiError(400, "Only the 'flood' hazard is supported")
    if body.get("channel", "email") != "email":
        raise ApiError(400, "Only the 'email' channel is supported")
    threshold = _check_threshold(body.get("threshold"))
    enabled = _check_enabled(body.get("enabled", True))
    if not user["email"]:
        raise ApiError(400, "A verified email address is required to create an email subscription")
    if not locations.get_location(lid):
        raise ApiError(404, "Location not found")

    existing = subscriptions.list_for_user(user["userId"])
    if len(existing) >= subscriptions.MAX_PER_USER:
        raise ApiError(409, f"Subscription limit reached ({subscriptions.MAX_PER_USER})")
    if any(s["locationId"] == lid and s.get("hazardType") == HAZARD_FLOOD for s in existing):
        raise ApiError(409, "You already subscribe to this location")

    sub = {
        "userId": user["userId"],
        "subscriptionId": str(uuid.uuid4()),
        "locationId": lid,
        "hazardType": HAZARD_FLOOD,
        "threshold": threshold,
        "channel": "email",
        "enabled": enabled,
        "email": user["email"],  # needed to deliver; minimised and never returned by the API
        "createdAt": iso_z(utcnow()),
    }
    subscriptions.put(sub)
    return 201, _public(sub)


def patch_sub(event):
    user = require_user(event)
    sid = _sub_id(event)
    body = json_body(event)
    unknown = set(body) - ALLOWED_PATCH
    if unknown or not body:
        raise ApiError(400, "Provide 'threshold' and/or 'enabled' only")
    changes = {}
    if "threshold" in body:
        changes["threshold"] = _check_threshold(body["threshold"])
    if "enabled" in body:
        changes["enabled"] = _check_enabled(body["enabled"])
    updated = subscriptions.update(user["userId"], sid, changes)
    if updated is None:
        raise ApiError(404, "Subscription not found")  # same answer for "not yours"
    return _public(updated)


def delete_sub(event):
    user = require_user(event)
    if not subscriptions.delete(user["userId"], _sub_id(event)):
        raise ApiError(404, "Subscription not found")
    return 204, None


def list_notifications(event):
    user = require_user(event)
    limit = query_int(event, "limit", 20, 1, 50)
    token = (event.get("queryStringParameters") or {}).get("nextToken")
    start = dynamo.decode_token(token, ("userId", user["userId"]))
    items, last = notifications.list_for_user(user["userId"], limit, start)
    return {
        "items": [{k: v for k, v in i.items() if k not in ("userId", "dedupeKey")} for i in items],
        "nextToken": dynamo.encode_token(last),
    }


handler = make_handler(
    {
        "GET /subscriptions": list_subs,
        "POST /subscriptions": create_sub,
        "PATCH /subscriptions/{subscriptionId}": patch_sub,
        "DELETE /subscriptions/{subscriptionId}": delete_sub,
        "GET /notifications": list_notifications,
    }
)
