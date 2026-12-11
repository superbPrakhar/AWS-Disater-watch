"""Open-Meteo adapter (hourly precipitation).

Open-Meteo returns one hourly series per request that spans past and future
hours. ``precipitation`` at time T is the sum over the preceding hour. Hours up
to the retrieval hour are *model analysis* (not rain-gauge readings); later hours
are forecast. We label them ``analysis`` / ``forecast`` and the UI explains it.

Always confirm Open-Meteo's current terms (non-commercial use on the free API,
attribution requirements, rate limits) before relying on it: docs/data-governance.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

from shared.models import (
    DATASET_HOURLY_PRECIP,
    HAZARD_FLOOD,
    PROCESSING_VERSION,
    PROVIDER_OPEN_METEO,
    SCHEMA_VERSION,
)
from shared.utils.timeutil import floor_hour, iso_z, parse_utc
from shared.utils.units import to_mm

BASE_URL = "https://api.open-meteo.com/v1/forecast"
LICENSE = "CC BY 4.0 (Open-Meteo.com)"
USER_AGENT = "DisasterWatch-educational/1.0"


class ProviderError(Exception):
    """Temporary or permanent provider failure."""


def build_url(latitude: float, longitude: float, past_days: int = 3, forecast_days: int = 3) -> str:
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise ValueError("coordinates out of range")
    query = urllib.parse.urlencode(
        {
            "latitude": f"{latitude:.4f}",
            "longitude": f"{longitude:.4f}",
            "hourly": "precipitation",
            "past_days": past_days,
            "forecast_days": forecast_days,
            "timezone": "UTC",
        }
    )
    return f"{BASE_URL}?{query}"


def fetch(url: str, timeout: float = 15.0, attempts: int = 3, sleep=time.sleep) -> bytes:
    """GET with bounded exponential backoff on 429/5xx/network errors."""
    delay = 1.0
    last: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - https constant
                return resp.read()
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504):
                raise ProviderError(f"provider returned HTTP {exc.code}") from exc
            last = exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = exc
        if attempt < attempts:
            sleep(delay)
            delay = min(delay * 2, 8.0)
    raise ProviderError(f"provider unavailable after {attempts} attempts: {last}")


def parse(raw: bytes | str | dict, location_id: str, retrieved_at: datetime) -> list[dict]:
    """Turn a provider payload into normalised observation records (unvalidated)."""
    try:
        doc = raw if isinstance(raw, dict) else json.loads(raw)
        times = doc["hourly"]["time"]
        values = doc["hourly"]["precipitation"]
        unit = doc.get("hourly_units", {}).get("precipitation", "mm")
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"unexpected provider payload: {exc}") from exc
    if len(times) != len(values):
        raise ValueError("provider time/value arrays differ in length")

    cutoff = floor_hour(retrieved_at)
    out: list[dict] = []
    for t, v in zip(times, values):
        observed = parse_utc(t)
        converted = None
        reasons: list[str] = []
        if v is None:
            reasons.append("value_missing")
        else:
            try:
                converted = to_mm(v, unit)
            except (ValueError, TypeError):
                reasons.append("unit_or_value_unusable")
        out.append(
            {
                "recordId": f"{PROVIDER_OPEN_METEO}:{location_id}:rainfall:{iso_z(observed)}",
                "provider": PROVIDER_OPEN_METEO,
                "dataset": DATASET_HOURLY_PRECIP,
                "locationId": location_id,
                "hazardType": HAZARD_FLOOD,
                "observedAt": iso_z(observed),
                "retrievedAt": iso_z(retrieved_at),
                "metric": "rainfall",
                "value": converted,
                "unit": "mm",
                "originalValue": v,
                "originalUnit": unit,
                "dataKind": "analysis" if observed <= cutoff else "forecast",
                "quality": None,
                "qualityReasons": reasons,
                "sourceReference": BASE_URL,
                "sourceTimezone": doc.get("timezone", "UTC"),
                "geographicResolution": "model grid cell (point query)",
                "license": LICENSE,
                "schemaVersion": SCHEMA_VERSION,
                "processingVersion": PROCESSING_VERSION,
            }
        )
    return out
