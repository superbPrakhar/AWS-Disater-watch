from __future__ import annotations

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from shared.models import N_FAILED, N_PENDING
from shared.repositories import dynamo
from shared.utils.timeutil import iso_z, utcnow


def claim(item: dict) -> bool:
    """Atomically claim a deterministic notification id.

    Returns True when this invocation should attempt delivery: either the item is
    new, or a previous attempt left it pending/failed (SQS redelivery). Returns
    False when it was already sent/suppressed, i.e. a duplicate.
    """
    t = dynamo.table("NOTIFICATIONS_TABLE")
    try:
        t.put_item(Item=dynamo.to_dynamo(item), ConditionExpression="attribute_not_exists(notificationId)")
        return True
    except ClientError as exc:
        if exc.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise
    existing = t.get_item(Key={"userId": item["userId"], "notificationId": item["notificationId"]}).get("Item", {})
    return existing.get("status") in (N_PENDING, N_FAILED)


def set_status(user_id: str, notification_id: str, status: str, error: str | None = None) -> None:
    expr = "SET #s = :s, sentAt = :t"
    values = {":s": status, ":t": iso_z(utcnow())}
    if error:
        expr += ", errorType = :e"
        values[":e"] = error
    dynamo.table("NOTIFICATIONS_TABLE").update_item(
        Key={"userId": user_id, "notificationId": notification_id},
        UpdateExpression=expr,
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues=values,
    )


def list_for_user(user_id: str, limit: int, start_key: dict | None) -> tuple[list[dict], dict | None]:
    kwargs = {
        "KeyConditionExpression": Key("userId").eq(user_id),
        "ScanIndexForward": False,
        "Limit": limit,
    }
    if start_key:
        kwargs["ExclusiveStartKey"] = start_key
    resp = dynamo.table("NOTIFICATIONS_TABLE").query(**kwargs)
    return [dynamo.from_dynamo(i) for i in resp.get("Items", [])], resp.get("LastEvaluatedKey")
