from __future__ import annotations

from boto3.dynamodb.conditions import Key

from shared.repositories import dynamo

MAX_PER_USER = 10


def list_for_user(user_id: str) -> list[dict]:
    resp = dynamo.table("SUBSCRIPTIONS_TABLE").query(KeyConditionExpression=Key("userId").eq(user_id))
    return [dynamo.from_dynamo(i) for i in resp.get("Items", [])]


def put(item: dict) -> None:
    dynamo.table("SUBSCRIPTIONS_TABLE").put_item(Item=dynamo.to_dynamo(item))


def update(user_id: str, subscription_id: str, changes: dict) -> dict | None:
    """Update only an item owned by ``user_id`` (key includes userId). None if absent."""
    from botocore.exceptions import ClientError

    names = {f"#{k}": k for k in changes}
    values = {f":{k}": v for k, v in changes.items()}
    expr = "SET " + ", ".join(f"#{k} = :{k}" for k in changes)
    try:
        resp = dynamo.table("SUBSCRIPTIONS_TABLE").update_item(
            Key={"userId": user_id, "subscriptionId": subscription_id},
            UpdateExpression=expr,
            ConditionExpression="attribute_exists(userId) AND attribute_exists(subscriptionId)",
            ExpressionAttributeNames=names,
            ExpressionAttributeValues=dynamo.to_dynamo(values),
            ReturnValues="ALL_NEW",
        )
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return None
        raise
    return dynamo.from_dynamo(resp["Attributes"])


def delete(user_id: str, subscription_id: str) -> bool:
    from botocore.exceptions import ClientError

    try:
        dynamo.table("SUBSCRIPTIONS_TABLE").delete_item(
            Key={"userId": user_id, "subscriptionId": subscription_id},
            ConditionExpression="attribute_exists(userId)",
        )
        return True
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise


def for_location(location_id: str) -> list[dict]:
    """All subscriptions for a location via the byLocation GSI (no table scan)."""
    t = dynamo.table("SUBSCRIPTIONS_TABLE")
    items, kwargs = [], {
        "IndexName": "byLocation",
        "KeyConditionExpression": Key("locationId").eq(location_id),
    }
    while True:
        page = t.query(**kwargs)
        items.extend(page.get("Items", []))
        if "LastEvaluatedKey" not in page:
            break
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
    return [dynamo.from_dynamo(i) for i in items]
