from __future__ import annotations

from boto3.dynamodb.conditions import Key

from shared.repositories import dynamo

TTL_DAYS = 90


def record_run(run: dict) -> None:
    """One row per ingestion run: provider (PK) + startedAt (SK)."""
    item = dict(run)
    item["expiresAt"] = int(__import__("time").time()) + TTL_DAYS * 86400
    dynamo.table("RUNS_TABLE").put_item(Item=dynamo.to_dynamo(item))


def recent(provider: str, limit: int = 20) -> list[dict]:
    resp = dynamo.table("RUNS_TABLE").query(
        KeyConditionExpression=Key("provider").eq(provider), ScanIndexForward=False, Limit=limit
    )
    return [dynamo.from_dynamo(i) for i in resp.get("Items", [])]
