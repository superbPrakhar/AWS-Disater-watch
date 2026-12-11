"""Thin DynamoDB helpers. boto3 is imported lazily so unit tests need no AWS setup."""
from __future__ import annotations

import base64
import json
import os
from decimal import Decimal
from functools import lru_cache


@lru_cache(maxsize=1)
def resource():
    import boto3

    return boto3.resource("dynamodb")


def table(env_var: str):
    return resource().Table(os.environ[env_var])


def to_dynamo(obj):
    """floats -> Decimal (DynamoDB rejects float)."""
    return json.loads(json.dumps(obj, default=str), parse_float=Decimal)


def from_dynamo(obj):
    if isinstance(obj, list):
        return [from_dynamo(v) for v in obj]
    if isinstance(obj, dict):
        return {k: from_dynamo(v) for k, v in obj.items()}
    if isinstance(obj, Decimal):
        return int(obj) if obj == obj.to_integral_value() else float(obj)
    return obj


def encode_token(key: dict | None) -> str | None:
    if not key:
        return None
    return base64.urlsafe_b64encode(json.dumps(key).encode()).decode()


def decode_token(token: str | None, expected_pk: tuple[str, str]) -> dict | None:
    """Decode a pagination token and make sure it belongs to the caller's partition."""
    if not token:
        return None
    try:
        key = json.loads(base64.urlsafe_b64decode(token.encode()))
        name, value = expected_pk
        if not isinstance(key, dict) or key.get(name) != value:
            raise ValueError("token does not match caller")
        return key
    except Exception as exc:  # noqa: BLE001
        from shared.utils.http import ApiError

        raise ApiError(400, "Invalid nextToken") from exc
