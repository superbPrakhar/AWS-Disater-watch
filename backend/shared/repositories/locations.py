from __future__ import annotations

import time

from shared.repositories import dynamo

_CACHE: dict = {"at": 0.0, "items": []}
_TTL = 300  # seconds; the pilot reference table is tiny and changes rarely


def list_locations(force: bool = False) -> list[dict]:
    """All locations. A Scan is acceptable here only because the pilot table has
    a handful of rows; it is cached per container. Move to an index/S3 manifest
    before scaling the geography."""
    if not force and time.time() - _CACHE["at"] < _TTL and _CACHE["items"]:
        return _CACHE["items"]
    t = dynamo.table("LOCATIONS_TABLE")
    items, kwargs = [], {}
    while True:
        page = t.scan(**kwargs)
        items.extend(page.get("Items", []))
        if "LastEvaluatedKey" not in page:
            break
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
    _CACHE.update(at=time.time(), items=sorted((dynamo.from_dynamo(i) for i in items), key=lambda i: i["name"]))
    return _CACHE["items"]


def get_location(location_id: str) -> dict | None:
    item = dynamo.table("LOCATIONS_TABLE").get_item(Key={"locationId": location_id}).get("Item")
    return dynamo.from_dynamo(item) if item else None


def search(query: str, limit: int = 20) -> list[dict]:
    q = query.strip().lower()
    items = list_locations()
    if q:
        items = [i for i in items if q in i["name"].lower() or q in i.get("region", "").lower()]
    return items[:limit]
