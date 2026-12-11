"""S3 + SQS helpers with the project's key layout (spec section 8.1)."""
from __future__ import annotations

import json
import os
from datetime import datetime
from functools import lru_cache

from shared.utils.timeutil import compact


@lru_cache(maxsize=1)
def s3():
    import boto3

    return boto3.client("s3")


@lru_cache(maxsize=1)
def sqs():
    import boto3

    return boto3.client("sqs")


def _date_path(dt: datetime) -> str:
    return f"year={dt:%Y}/month={dt:%m}/day={dt:%d}"


def raw_key(provider: str, location_id: str, retrieved_at: datetime) -> str:
    return f"raw/provider={provider}/{_date_path(retrieved_at)}/{location_id}-{compact(retrieved_at)}.json"


def curated_key(hazard: str, location_id: str, retrieved_at: datetime) -> str:
    return f"curated/hazard={hazard}/{_date_path(retrieved_at)}/{location_id}-{compact(retrieved_at)}.jsonl"


def quarantine_key(hazard: str, location_id: str, retrieved_at: datetime) -> str:
    return f"quarantine/hazard={hazard}/{_date_path(retrieved_at)}/{location_id}-{compact(retrieved_at)}.jsonl"


def bucket() -> str:
    return os.environ["DATA_BUCKET"]


def put_bytes(key: str, body: bytes, content_type: str, metadata: dict | None = None) -> None:
    s3().put_object(
        Bucket=bucket(), Key=key, Body=body, ContentType=content_type,
        ServerSideEncryption="AES256", Metadata=metadata or {},
    )


def get_bytes(key: str) -> bytes:
    return s3().get_object(Bucket=bucket(), Key=key)["Body"].read()


def put_jsonl(key: str, rows: list[dict]) -> None:
    body = "\n".join(json.dumps(r, separators=(",", ":")) for r in rows).encode()
    put_bytes(key, body, "application/x-ndjson")


def get_jsonl(key: str) -> list[dict]:
    text = get_bytes(key).decode()
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def send(queue_env: str, message: dict) -> None:
    sqs().send_message(QueueUrl=os.environ[queue_env], MessageBody=json.dumps(message))
