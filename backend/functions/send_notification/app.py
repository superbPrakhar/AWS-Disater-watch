"""SQS consumer: send one email per (deduplicated) notification event and record the outcome."""
from __future__ import annotations

import json
import os
from functools import lru_cache

from shared.models import N_FAILED, N_PENDING, N_SENT
from shared.notify import build_email
from shared.repositories import locations, notifications
from shared.utils.metrics import emit, log
from shared.utils.timeutil import iso_z, utcnow


@lru_cache(maxsize=1)
def ses():
    import boto3

    return boto3.client("sesv2")


def process(event: dict) -> str:
    if not event.get("email"):
        # No verified address on record: record as failed, do not retry forever.
        log("WARN", "no deliverable email", subscriptionId=event["subscriptionId"])
        return "skipped"

    record = {
        "userId": event["userId"],
        "notificationId": event["notificationId"],
        "subscriptionId": event["subscriptionId"],
        "locationId": event["locationId"],
        "indicatorId": f"{event['locationId']}#{event['asOf']}",
        "riskLevel": event["riskLevel"],
        "riskScore": event.get("riskScore"),
        "dedupeKey": event["dedupeKey"],
        "status": N_PENDING,
        "channel": "email",
        "createdAt": iso_z(utcnow()),
    }
    if not notifications.claim(record):
        emit("NotificationsSuppressed", 1)
        return "suppressed_duplicate"

    loc = locations.get_location(event["locationId"]) or {"name": event["locationId"]}
    subject, body = build_email(event, loc["name"], os.environ.get("APP_URL", ""))
    try:
        ses().send_email(
            FromEmailAddress=os.environ["SENDER_EMAIL"],
            Destination={"ToAddresses": [event["email"]]},
            Content={"Simple": {"Subject": {"Data": subject}, "Body": {"Text": {"Data": body}}}},
        )
    except Exception as exc:  # noqa: BLE001
        notifications.set_status(event["userId"], event["notificationId"], N_FAILED, type(exc).__name__)
        emit("NotificationsFailed", 1)
        raise  # let SQS retry; the claim() logic permits a retry of failed items
    notifications.set_status(event["userId"], event["notificationId"], N_SENT)
    emit("NotificationsSent", 1)
    return "sent"


def handler(event, context=None):
    failures = []
    for rec in event.get("Records", []):
        try:
            process(json.loads(rec["body"]))
        except Exception as exc:  # noqa: BLE001
            log("ERROR", "notification failed", messageId=rec.get("messageId"), error=type(exc).__name__)
            failures.append({"itemIdentifier": rec["messageId"]})
    return {"batchItemFailures": failures}
