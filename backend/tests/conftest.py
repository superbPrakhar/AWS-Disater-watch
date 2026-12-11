from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from shared.config.ruleset import load_ruleset
from shared.utils.timeutil import iso_z

AS_OF = datetime(2026, 12, 12, 6, 0, tzinfo=timezone.utc)
NOW = AS_OF + timedelta(minutes=20)


@pytest.fixture
def ruleset():
    return load_ruleset()


def make_obs(as_of=AS_OF, past=72, future=72, per_hour=0.0, forecast_per_hour=None, skip=(), quality="validated"):
    """Synthetic *test* observations (never presented as live data)."""
    fph = per_hour if forecast_per_hour is None else forecast_per_hour
    out = []
    for k in range(-past + 1, future + 1):
        t = as_of + timedelta(hours=k)
        if k in skip:
            continue
        out.append(
            {
                "recordId": f"t:{iso_z(t)}",
                "observedAt": iso_z(t),
                "value": per_hour if k <= 0 else fph,
                "quality": quality,
                "dataKind": "analysis" if k <= 0 else "forecast",
            }
        )
    return out
