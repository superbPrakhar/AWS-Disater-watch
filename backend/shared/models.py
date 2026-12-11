"""Shared constants and vocabulary for DisasterWatch.

Everything here is deliberately plain data so it can be imported by every Lambda
and by the unit tests without touching AWS.
"""
from __future__ import annotations

HAZARD_FLOOD = "flood"
SCHEMA_VERSION = "1.0"
PROCESSING_VERSION = "processor-1.0"

PROVIDER_OPEN_METEO = "open-meteo"
DATASET_HOURLY_PRECIP = "hourly-precipitation"

# Data quality states (spec section 10)
Q_VALIDATED = "validated"
Q_SUSPECT = "suspect"
Q_INVALID = "invalid"
Q_MISSING = "missing"
Q_STALE = "stale"
USABLE_QUALITY = (Q_VALIDATED, Q_SUSPECT)

# Risk vocabulary. These are *indicator* labels, never official warning levels.
INSUFFICIENT = "insufficient_data"
LEVEL_LOWER = "lower_indicator"
LEVEL_WATCH = "watch_indicator"
LEVEL_ELEVATED = "elevated_indicator"
LEVEL_HIGH = "high_indicator"
LEVEL_RANK = {LEVEL_LOWER: 0, LEVEL_WATCH: 1, LEVEL_ELEVATED: 2, LEVEL_HIGH: 3}
# Levels a user may pick as a notification threshold ("lower" is never worth an alert).
THRESHOLD_LEVELS = (LEVEL_WATCH, LEVEL_ELEVATED, LEVEL_HIGH)

# Notification statuses
N_PENDING = "pending"
N_SENT = "sent"
N_FAILED = "failed"
N_SUPPRESSED = "suppressed"

DISCLAIMER = (
    "DisasterWatch is an educational decision-support prototype. Its indicators are "
    "estimates from public data and documented assumptions. It is NOT an official "
    "warning service and must not replace guidance from local authorities."
)

LIMITATIONS = [
    "Not an official warning",
    "Not validated for emergency decision-making",
    "Thresholds are prototype assumptions, not calibrated local standards",
]

ATTRIBUTION = "Weather data by Open-Meteo.com (CC BY 4.0)"

OFFICIAL_LINKS = [
    {"name": "India Meteorological Department", "url": "https://mausam.imd.gov.in/"},
    {"name": "National Disaster Management Authority", "url": "https://ndma.gov.in/"},
    {"name": "India-WRIS Flood Forecasting", "url": "https://ffs.india-water.gov.in/"},
]
