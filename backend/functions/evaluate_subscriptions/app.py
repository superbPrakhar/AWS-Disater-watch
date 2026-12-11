"""DynamoDB Streams consumer: new indicator -> matching subscriptions -> notification queue."""
from __future__ import annotations

from shared.notify import match_subscriptions
from shared.repositories import dynamo, storage, subscriptions
from shared.utils.metrics import emit, log


def _deserialize(image: dict) -> dict:
    from boto3.dynamodb.types import TypeDeserializer

    d = TypeDeserializer()
    return dynamo.from_dynamo({k: d.deserialize(v) for k, v in image.items()})


def handler(event, context=None):
    queued = 0
    for rec in event.get("Records", []):
        if rec.get("eventName") not in ("INSERT", "MODIFY"):
            continue
        indicator = _deserialize(rec["dynamodb"]["NewImage"])
        subs = subscriptions.for_location(indicator["locationId"])
        for ev in match_subscriptions(indicator, subs):
            storage.send("NOTIFICATION_QUEUE_URL", ev)
            queued += 1
    log("INFO", "subscriptions evaluated", queued=queued)
    emit("NotificationsQueued", queued)
    return {"queued": queued}
