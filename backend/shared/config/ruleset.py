from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

_PATH = Path(__file__).with_name("ruleset.json")


def validate_ruleset(rs: dict) -> dict:
    """Fail fast on a malformed ruleset instead of producing silent nonsense scores."""
    weights = rs["weights"]
    total = sum(weights.values())
    if abs(total - 1.0) > 1e-6:
        raise ValueError(f"ruleset weights must sum to 1, got {total}")
    for group in ("recent", "forecast"):
        comps = rs[group]["components"]
        if not comps:
            raise ValueError(f"ruleset group {group!r} has no components")
        for name, c in comps.items():
            if c["weight"] <= 0 or c["fullScaleMm"] <= 0:
                raise ValueError(f"component {group}.{name} needs positive weight and fullScaleMm")
    bands = sorted(rs["bands"], key=lambda b: b["min"])
    if bands[0]["min"] != 0 or bands[-1]["max"] != 100:
        raise ValueError("bands must cover 0..100")
    for prev, cur in zip(bands, bands[1:]):
        if cur["min"] != prev["max"] + 1:
            raise ValueError("bands must be contiguous integer ranges")
    if not 0 < rs["freshness"]["minCoverage"] <= 1:
        raise ValueError("minCoverage must be in (0, 1]")
    return rs


@lru_cache(maxsize=1)
def load_ruleset() -> dict:
    with _PATH.open("r", encoding="utf-8") as fh:
        return validate_ruleset(json.load(fh))
