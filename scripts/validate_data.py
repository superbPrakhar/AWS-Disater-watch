"""Validate repo data files: locations, ruleset, and (optionally) a curated JSONL file.

    python scripts/validate_data.py [path/to/curated.jsonl]
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from shared.config.ruleset import load_ruleset  # noqa: E402
from shared.validation import validate_coordinates, validate_observation  # noqa: E402


def main(argv: list[str]) -> int:
    errors = []
    ruleset = load_ruleset()  # raises on a malformed ruleset
    print(f"ruleset {ruleset['version']} ok")

    locs = json.loads((ROOT / "data" / "sample" / "locations.json").read_text(encoding="utf-8"))
    seen = set()
    for l in locs:
        if not re.match(r"^[a-z0-9][a-z0-9-]{0,63}$", l["locationId"]):
            errors.append(f"bad id {l['locationId']}")
        if l["locationId"] in seen:
            errors.append(f"duplicate id {l['locationId']}")
        seen.add(l["locationId"])
        errors += [f"{l['locationId']}: {p}" for p in validate_coordinates(l["latitude"], l["longitude"])]
    print(f"{len(locs)} locations checked")

    if argv:
        bad = 0
        for line in Path(argv[0]).read_text(encoding="utf-8").splitlines():
            q, reasons = validate_observation(json.loads(line), ruleset)
            if q not in ("validated", "suspect"):
                bad += 1
                errors.append(f"{q}: {reasons}")
        print(f"curated file checked, {bad} unusable records")

    for e in errors:
        print("ERROR", e)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
