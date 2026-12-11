"""Unit conversion to the documented standard (rainfall: millimetres)."""
from __future__ import annotations

_TO_MM = {
    "mm": 1.0,
    "millimeter": 1.0,
    "millimetre": 1.0,
    "cm": 10.0,
    "inch": 25.4,
    "in": 25.4,
}


def to_mm(value: float | int | None, unit: str | None) -> float | None:
    """Convert a precipitation amount to mm. Returns None for a None value.

    Raises ValueError for an unknown unit rather than guessing.
    """
    if value is None:
        return None
    key = (unit or "").strip().lower()
    if key not in _TO_MM:
        raise ValueError(f"unsupported precipitation unit: {unit!r}")
    return round(float(value) * _TO_MM[key], 4)
