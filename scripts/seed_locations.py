"""Load the pilot locations into the DynamoDB Locations table.

    python scripts/seed_locations.py --table <LocationsTableName> [--region ap-south-1]

The table name is a stack output (LocationsTableName). Coordinates are
representative points, not administrative boundaries. Safe to re-run.
"""
import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from shared.utils.timeutil import iso_z, utcnow  # noqa: E402
from shared.validation import validate_coordinates  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--table", required=True)
    ap.add_argument("--region")
    ap.add_argument("--file", default=str(ROOT / "data" / "sample" / "locations.json"))
    args = ap.parse_args()

    import boto3

    table = boto3.resource("dynamodb", region_name=args.region).Table(args.table)
    items = json.loads(Path(args.file).read_text(encoding="utf-8"))
    for loc in items:
        problems = validate_coordinates(loc["latitude"], loc["longitude"])
        if problems:
            print(f"skip {loc['locationId']}: {problems}")
            continue
        item = json.loads(json.dumps(loc), parse_float=Decimal)
        item["updatedAt"] = iso_z(utcnow())
        table.put_item(Item=item)
        print(f"seeded {loc['locationId']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
