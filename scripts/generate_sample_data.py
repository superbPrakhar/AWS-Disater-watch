"""Generate clearly-labelled SYNTHETIC sample data for the frontend's sample mode.

    python scripts/generate_sample_data.py frontend/disasterwatch-ui/public/sample

The output runs through the real risk engine and presenter, so the UI exercises
every state (all four bands, insufficient data, stale data). Every file carries
``"sample": true`` and the UI shows a permanent banner. It is never live data.
"""
import json
import math
import random
import sys
from datetime import timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from shared.config.ruleset import load_ruleset  # noqa: E402
from shared.models import ATTRIBUTION, DISCLAIMER, INSUFFICIENT, OFFICIAL_LINKS  # noqa: E402
from shared.presentation import INSUFFICIENT_MESSAGE, present_indicator  # noqa: E402
from shared.risk import build_series, compute_risk  # noqa: E402
from shared.utils.timeutil import floor_hour, hours, iso_z, utcnow  # noqa: E402

LABEL = "SAMPLE DATA - synthetic, generated for demonstration. Not live observations."

# name -> (peak mm/h, centre hour relative to now, width h, scenario)
SCENARIOS = {
    "in-mumbai": (14, -6, 14, "normal"),
    "in-thane": (11, -10, 14, "normal"),
    "in-alibag": (9, -4, 12, "no_forecast"),
    "in-ratnagiri": (25, -2, 16, "normal"),
    "in-pune": (0.4, 0, 20, "normal"),
    "in-nashik": (1.6, 6, 18, "normal"),
    "in-satara": (3, -8, 12, "stale"),
    "in-kolhapur": (4, 20, 14, "normal"),
}


def rain(k: int, peak: float, centre: int, width: int, rng: random.Random) -> float:
    base = peak * math.exp(-(((k - centre) / width) ** 2))
    return round(max(0.0, base * (0.75 + 0.5 * rng.random())), 2)


def observations(as_of, spec, seed):
    peak, centre, width, scenario = spec
    rng = random.Random(seed)
    obs = []
    for k in range(-135, 73):
        if scenario == "no_forecast" and k > 0:
            continue
        if scenario == "stale" and k > -12:
            continue  # feed stopped: newest hour is 12 h old
        t = as_of + timedelta(hours=k)
        obs.append({"observedAt": iso_z(t), "value": rain(k, peak, centre, width, rng), "quality": "validated",
                    "dataKind": "analysis" if k <= 0 else "forecast"})
    return obs


def main(out: Path) -> None:
    ruleset = load_ruleset()
    now = utcnow()
    as_of = floor_hour(now)
    locations = json.loads((ROOT / "data" / "sample" / "locations.json").read_text(encoding="utf-8"))
    (out / "risk").mkdir(parents=True, exist_ok=True)
    (out / "history").mkdir(parents=True, exist_ok=True)

    rows = []
    for i, loc in enumerate(locations):
        spec = SCENARIOS[loc["locationId"]]
        obs = observations(as_of, spec, seed=100 + i)
        stale = spec[3] == "stale"
        calc_at = now - hours(30) if stale else now - timedelta(minutes=12)
        result = compute_risk(obs, as_of if not stale else as_of, calc_at, ruleset)
        item = {
            "locationId": loc["locationId"], "observedAt": iso_z(as_of), "calculatedAt": iso_z(calc_at),
            "hazardType": "flood", "riskLevel": result["riskLevel"], "indicators": result["indicators"],
            "contributions": result["contributions"], "dataQuality": result["dataQuality"],
            "rulesetVersion": result["rulesetVersion"], "series": build_series(obs, as_of),
            "sourceRefs": [{"provider": "sample-generator", "retrievedAt": iso_z(calc_at), "attribution": LABEL}],
        }
        if result["riskScore"] is not None:
            item["riskScore"] = result["riskScore"]
        presented = present_indicator(item, now, ruleset, include_series=True)
        public = {k: loc[k] for k in ("locationId", "name", "region", "latitude", "longitude")}
        presented.update(location=public, sample=True, sampleLabel=LABEL)
        (out / "risk" / f"{loc['locationId']}.json").write_text(json.dumps(presented, indent=1), encoding="utf-8")

        points = []
        for h in range(47, -1, -1):
            a = as_of - hours(h)
            r = compute_risk(obs, a, a + timedelta(minutes=12), ruleset)
            points.append({"asOf": iso_z(a), "riskScore": r["riskScore"], "riskLevel": r["riskLevel"],
                           "status": r["dataQuality"]["status"],
                           "recentAccum24h": r["indicators"]["recentRainfall"]["accum24h"],
                           "forecastAccum24h": r["indicators"]["forecastRainfall"]["accum24h"],
                           "rulesetVersion": r["rulesetVersion"]})
        if stale:
            points = points[:20]
        (out / "history" / f"{loc['locationId']}.json").write_text(
            json.dumps({"locationId": loc["locationId"], "items": points, "sample": True}, indent=1), encoding="utf-8")

        rows.append({"location": public, "risk": {k: presented[k] for k in ("riskScore", "riskLevel", "calculatedAt", "dataQuality")}})

    summary = {
        "items": rows, "lastUpdated": max(r["risk"]["calculatedAt"] for r in rows),
        "insufficientMessage": INSUFFICIENT_MESSAGE, "attribution": ATTRIBUTION, "disclaimer": DISCLAIMER,
        "officialLinks": OFFICIAL_LINKS, "sample": True, "sampleLabel": LABEL,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    levels = {r["location"]["name"]: r["risk"]["riskLevel"] for r in rows}
    print("wrote sample data to", out)
    for name, lvl in levels.items():
        print(f"  {name:18} {lvl}")
    assert INSUFFICIENT in levels.values(), "sample set should include an insufficient/stale case"


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "sample-output")
