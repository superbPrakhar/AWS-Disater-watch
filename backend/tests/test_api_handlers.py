"""API handler tests using an in-memory fake of the repositories (no AWS needed)."""
import json

import pytest

from functions.get_dashboard import app as dash
from functions.manage_subscriptions import app as subs_app
from functions.admin_source_health import app as admin_app
from shared.repositories import subscriptions as sub_repo
from shared.utils.http import make_handler, parse_groups

LOCATIONS = {"in-mumbai": {"locationId": "in-mumbai", "name": "Mumbai", "region": "Maharashtra",
                           "latitude": 19.07, "longitude": 72.87}}


def event(route, user=None, body=None, path=None, query=None, email_verified="true", groups=None):
    claims = {}
    if user:
        claims = {"sub": user, "email": f"{user}@example.com", "email_verified": email_verified}
        if groups:
            claims["cognito:groups"] = groups
    return {
        "routeKey": route,
        "requestContext": {"requestId": "req-1", "authorizer": {"jwt": {"claims": claims}}},
        "pathParameters": path, "queryStringParameters": query,
        "body": json.dumps(body) if body is not None else None,
    }


@pytest.fixture
def fake_store(monkeypatch):
    db = {}

    monkeypatch.setattr(sub_repo, "list_for_user", lambda uid: [v for (u, _), v in db.items() if u == uid])
    monkeypatch.setattr(sub_repo, "put", lambda item: db.__setitem__((item["userId"], item["subscriptionId"]), item))

    def update(uid, sid, changes):
        if (uid, sid) not in db:
            return None
        db[(uid, sid)].update(changes)
        return db[(uid, sid)]

    monkeypatch.setattr(sub_repo, "update", update)
    monkeypatch.setattr(sub_repo, "delete", lambda uid, sid: db.pop((uid, sid), None) is not None)
    monkeypatch.setattr(subs_app.locations, "get_location", lambda lid: LOCATIONS.get(lid))
    return db


def call(handler, ev):
    res = handler(ev, None)
    return res["statusCode"], (json.loads(res["body"]) if res["body"] else None)


def create(user="alice", **over):
    body = {"locationId": "in-mumbai", "threshold": "watch_indicator", **over}
    return call(subs_app.handler, event("POST /subscriptions", user, body))


def test_unauthenticated_request_is_401(fake_store):
    status, body = call(subs_app.handler, event("GET /subscriptions"))
    assert status == 401 and body["error"]["code"] == "UNAUTHENTICATED"
    assert body["error"]["requestId"] == "req-1"


def test_create_list_and_hide_email(fake_store):
    status, body = create()
    assert status == 201 and "email" not in body and "userId" not in body
    status, listing = call(subs_app.handler, event("GET /subscriptions", "alice"))
    assert status == 200 and len(listing["items"]) == 1
    assert next(iter(fake_store.values()))["email"] == "alice@example.com"  # stored, never returned


@pytest.mark.parametrize("over", [{"threshold": "lower_indicator"}, {"threshold": None}, {"locationId": "../x"},
                                  {"hazardType": "cyclone"}, {"channel": "sms"}, {"enabled": "yes"}, {"extra": 1}])
def test_malformed_create_is_400(fake_store, over):
    assert create(**over)[0] == 400


def test_unknown_location_404_and_duplicate_409(fake_store):
    assert create(locationId="nowhere")[0] == 404
    assert create()[0] == 201
    assert create()[0] == 409


def test_unverified_email_cannot_subscribe(fake_store):
    ev = event("POST /subscriptions", "bob", {"locationId": "in-mumbai", "threshold": "watch_indicator"}, email_verified="false")
    assert call(subs_app.handler, ev)[0] == 400


def test_user_cannot_touch_another_users_subscription(fake_store):
    _, created = create("alice")
    sid = created["subscriptionId"]
    path = {"subscriptionId": sid}
    patch = event("PATCH /subscriptions/{subscriptionId}", "mallory", {"enabled": False}, path)
    assert call(subs_app.handler, patch)[0] == 404
    delete = event("DELETE /subscriptions/{subscriptionId}", "mallory", path=path)
    assert call(subs_app.handler, delete)[0] == 404
    assert len(fake_store) == 1 and next(iter(fake_store.values()))["enabled"] is True
    # the owner can
    assert call(subs_app.handler, event("PATCH /subscriptions/{subscriptionId}", "alice", {"enabled": False}, path))[0] == 200
    assert call(subs_app.handler, event("DELETE /subscriptions/{subscriptionId}", "alice", path=path))[0] == 204


def test_patch_validation_and_bad_ids(fake_store):
    _, created = create()
    path = {"subscriptionId": created["subscriptionId"]}
    assert call(subs_app.handler, event("PATCH /subscriptions/{subscriptionId}", "alice", {"locationId": "x"}, path))[0] == 400
    assert call(subs_app.handler, event("PATCH /subscriptions/{subscriptionId}", "alice", {}, path))[0] == 400
    bad = event("DELETE /subscriptions/{subscriptionId}", "alice", path={"subscriptionId": "../../etc"})
    assert call(subs_app.handler, bad)[0] == 400


def test_invalid_json_and_oversized_body(fake_store):
    ev = event("POST /subscriptions", "alice")
    ev["body"] = "{not json"
    assert call(subs_app.handler, ev)[0] == 400
    ev["body"] = json.dumps({"x": "a" * 9000})
    assert call(subs_app.handler, ev)[0] == 400


def test_subscription_limit(fake_store, monkeypatch):
    monkeypatch.setattr(sub_repo, "MAX_PER_USER", 1)
    monkeypatch.setitem(LOCATIONS, "in-pune", {**LOCATIONS["in-mumbai"], "locationId": "in-pune"})
    assert create()[0] == 201
    assert create(locationId="in-pune")[0] == 409


def test_unexpected_error_does_not_leak_internals():
    def boom(_):
        raise RuntimeError("secret table name xyz")

    status, body = call(make_handler({"GET /x": boom}), event("GET /x"))
    assert status == 500 and "secret" not in json.dumps(body) and body["error"]["code"] == "INTERNAL_ERROR"
    assert call(make_handler({}), event("GET /nope"))[0] == 404


def test_admin_route_requires_group(monkeypatch):
    ev = event("GET /admin/source-health", "alice")
    assert call(admin_app.handler, ev)[0] == 403
    assert call(admin_app.handler, event("GET /admin/source-health"))[0] == 401


def test_group_claim_parsing():
    assert parse_groups("[admin analyst]") == ["admin", "analyst"]
    assert parse_groups("admin") == ["admin"]
    assert parse_groups(None) == []
    assert parse_groups(["admin"]) == ["admin"]


def test_dashboard_validates_ids_and_returns_404(monkeypatch):
    monkeypatch.setattr(dash.locations, "get_location", lambda lid: None)
    bad = event("GET /locations/{locationId}/risk", path={"locationId": "A;DROP"})
    assert call(dash.handler, bad)[0] == 400
    ok_id = event("GET /locations/{locationId}/risk", path={"locationId": "nowhere"})
    assert call(dash.handler, ok_id)[0] == 404
    long_q = event("GET /locations/search", query={"q": "x" * 100})
    assert call(dash.handler, long_q)[0] == 400
    assert call(dash.handler, event("GET /health"))[1]["status"] == "ok"


def test_risk_endpoint_marks_data_unavailable(monkeypatch):
    monkeypatch.setattr(dash.locations, "get_location", lambda lid: LOCATIONS[lid])
    monkeypatch.setattr(dash.indicators, "latest", lambda lid: None)
    status, body = call(dash.handler, event("GET /locations/{locationId}/risk", path={"locationId": "in-mumbai"}))
    assert status == 404 and body["error"]["code"] == "DATA_UNAVAILABLE"


def test_summary_treats_locations_without_data_as_insufficient(monkeypatch):
    monkeypatch.setattr(dash.locations, "list_locations", lambda: list(LOCATIONS.values()))
    monkeypatch.setattr(dash.indicators, "latest", lambda lid: None)
    status, body = call(dash.handler, event("GET /dashboard/summary"))
    row = body["items"][0]["risk"]
    assert status == 200 and row["riskLevel"] == "insufficient_data" and row["riskScore"] is None
