"""API Gateway (HTTP API, payload v2) helpers: responses, errors, auth claims, routing."""
from __future__ import annotations

import base64
import json
import uuid
from decimal import Decimal
from typing import Callable

from shared.utils.metrics import log

MAX_BODY_BYTES = 8 * 1024

_STATUS_CODES = {
    400: "BAD_REQUEST",
    401: "UNAUTHENTICATED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    409: "CONFLICT",
    429: "RATE_LIMITED",
    503: "DEPENDENCY_UNAVAILABLE",
}


class ApiError(Exception):
    def __init__(self, status: int, message: str, code: str | None = None):
        super().__init__(message)
        self.status = status
        self.message = message
        self.code = code or _STATUS_CODES.get(status, "ERROR")


def _default(o):
    if isinstance(o, Decimal):
        return int(o) if o == o.to_integral_value() else float(o)
    raise TypeError(f"not JSON serialisable: {type(o).__name__}")


def response(status: int, body=None, headers: dict | None = None) -> dict:
    h = {"Content-Type": "application/json", "Cache-Control": "no-store"}
    h.update(headers or {})
    return {
        "statusCode": status,
        "headers": h,
        "body": "" if body is None else json.dumps(body, default=_default),
    }


def error_response(status: int, code: str, message: str, request_id: str) -> dict:
    return response(status, {"error": {"code": code, "message": message, "requestId": request_id}})


def request_id(event: dict, context=None) -> str:
    return (
        event.get("requestContext", {}).get("requestId")
        or getattr(context, "aws_request_id", None)
        or str(uuid.uuid4())
    )


def claims(event: dict) -> dict:
    return event.get("requestContext", {}).get("authorizer", {}).get("jwt", {}).get("claims", {}) or {}


def require_user(event: dict) -> dict:
    """Return {'userId', 'email', 'groups'} from the *verified* JWT, else 401.

    API Gateway has already validated the signature; we only read claims it passed on.
    A userId supplied by the browser is never used.
    """
    c = claims(event)
    sub = c.get("sub")
    if not sub:
        raise ApiError(401, "Authentication required")
    return {
        "userId": sub,
        "email": c.get("email") if str(c.get("email_verified", "")).lower() == "true" else None,
        "groups": parse_groups(c.get("cognito:groups")),
    }


def parse_groups(raw) -> list[str]:
    if not raw:
        return []
    if isinstance(raw, list):
        return [str(g) for g in raw]
    text = str(raw).strip().strip("[]")
    return [g.strip().strip("\"'") for g in text.replace(",", " ").split() if g.strip()]


def require_group(event: dict, *allowed: str) -> dict:
    user = require_user(event)
    if not set(user["groups"]) & set(allowed):
        raise ApiError(403, "You do not have access to this resource")
    return user


def json_body(event: dict) -> dict:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode("utf-8", "replace")
    if len(raw.encode("utf-8")) > MAX_BODY_BYTES:
        raise ApiError(400, "Request body too large")
    try:
        body = json.loads(raw) if raw else {}
    except ValueError as exc:
        raise ApiError(400, "Request body must be valid JSON") from exc
    if not isinstance(body, dict):
        raise ApiError(400, "Request body must be a JSON object")
    return body


def query_int(event: dict, name: str, default: int, lo: int, hi: int) -> int:
    raw = (event.get("queryStringParameters") or {}).get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ApiError(400, f"{name} must be an integer") from exc
    if not lo <= value <= hi:
        raise ApiError(400, f"{name} must be between {lo} and {hi}")
    return value


def make_handler(routes: dict[str, Callable[[dict], dict | tuple]]):
    """Build a Lambda handler dispatching on API Gateway's ``routeKey``.

    Route functions return a body (200) or ``(status, body)``. ApiError becomes a
    structured error; anything else becomes a generic 500 with no internals leaked.
    """

    def handler(event, context=None):
        rid = request_id(event, context)
        try:
            fn = routes.get(event.get("routeKey", ""))
            if fn is None:
                raise ApiError(404, "Route not found")
            result = fn(event)
            status, body = result if isinstance(result, tuple) else (200, result)
            return response(status, body, {"X-Request-Id": rid})
        except ApiError as exc:
            return error_response(exc.status, exc.code, exc.message, rid)
        except Exception as exc:  # noqa: BLE001
            log("ERROR", "unhandled error", requestId=rid, error=type(exc).__name__)
            return error_response(500, "INTERNAL_ERROR", "An unexpected error occurred.", rid)

    return handler
