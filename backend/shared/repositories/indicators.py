from __future__ import annotations

from boto3.dynamodb.conditions import Key

from shared.repositories import dynamo


def put_indicator(item: dict) -> None:
    """Idempotent: the sort key is the as-of hour, so a re-delivered message overwrites itself."""
    dynamo.table("INDICATORS_TABLE").put_item(Item=dynamo.to_dynamo(item))


def latest(location_id: str) -> dict | None:
    resp = dynamo.table("INDICATORS_TABLE").query(
        KeyConditionExpression=Key("locationId").eq(location_id), ScanIndexForward=False, Limit=1
    )
    items = resp.get("Items", [])
    return dynamo.from_dynamo(items[0]) if items else None


def history(location_id: str, limit: int = 48) -> list[dict]:
    resp = dynamo.table("INDICATORS_TABLE").query(
        KeyConditionExpression=Key("locationId").eq(location_id),
        ScanIndexForward=False,
        Limit=limit,
        ProjectionExpression=(
            "locationId, observedAt, calculatedAt, riskScore, riskLevel, rulesetVersion, "
            "dataQuality.#s, indicators"
        ),
        ExpressionAttributeNames={"#s": "status"},
    )
    return [dynamo.from_dynamo(i) for i in resp.get("Items", [])]
