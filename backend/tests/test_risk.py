from datetime import timedelta

import pytest

from shared.config.ruleset import validate_ruleset
from shared.models import INSUFFICIENT
from shared.risk import build_series, compute_risk, level_for, normalise

from .conftest import AS_OF, NOW, make_obs


def test_zero_rain_is_lower_indicator_with_validated_data(ruleset):
    r = compute_risk(make_obs(per_hour=0.0), AS_OF, NOW, ruleset)
    assert r["riskScore"] == 0
    assert r["riskLevel"] == "lower_indicator"
    assert r["dataQuality"]["status"] == "validated"


def test_heavy_rain_scores_high(ruleset):
    r = compute_risk(make_obs(per_hour=50.0), AS_OF, NOW, ruleset)  # every component above full scale -> capped
    assert r["riskScore"] == 100
    assert r["riskLevel"] == "high_indicator"
    assert r["contributions"]["recent"]["score"] == 100.0


def test_score_is_weighted_combination(ruleset):
    # recent: 1 mm/h -> 24 mm/24h, 72 mm/72h, peak 1 -> 0.4*24 + 0.4*36 + 0.2*2.5 = 24.5
    # forecast: 0 -> 0 ; S = 0.5*24.5 = 12.25 -> 12
    r = compute_risk(make_obs(per_hour=1.0, forecast_per_hour=0.0), AS_OF, NOW, ruleset)
    assert r["riskScore"] == 12
    assert r["indicators"]["recentRainfall"]["accum24h"] == 24.0


@pytest.mark.parametrize(
    "score,level",
    [(0, "lower_indicator"), (24, "lower_indicator"), (25, "watch_indicator"), (49, "watch_indicator"),
     (50, "elevated_indicator"), (74, "elevated_indicator"), (75, "high_indicator"), (100, "high_indicator")],
)
def test_band_boundaries(ruleset, score, level):
    assert level_for(score, ruleset) == level


def test_normalise_clamps():
    assert normalise(-5, 100) == 0
    assert normalise(250, 100) == 100
    assert normalise(50, 100) == 50


def test_missing_forecast_gives_insufficient_not_low(ruleset):
    obs = [o for o in make_obs(per_hour=0.0) if o["dataKind"] == "analysis"]
    r = compute_risk(obs, AS_OF, NOW, ruleset)
    assert r["riskScore"] is None
    assert r["riskLevel"] == INSUFFICIENT
    assert "forecast_rainfall" in r["dataQuality"]["missingInputs"]
    assert r["dataQuality"]["status"] == "missing"


def test_gaps_below_coverage_threshold_are_insufficient(ruleset):
    obs = make_obs(per_hour=0.0, skip=set(range(-30, -10)))  # 20 missing hours of 72
    r = compute_risk(obs, AS_OF, NOW, ruleset)
    assert r["riskLevel"] == INSUFFICIENT
    assert "recent_rainfall" in r["dataQuality"]["missingInputs"]


def test_small_gap_within_coverage_still_scores(ruleset):
    r = compute_risk(make_obs(per_hour=0.0, skip={-5, -6}), AS_OF, NOW, ruleset)
    assert r["riskScore"] == 0 and r["riskLevel"] == "lower_indicator"


def test_stale_observations_are_flagged_and_unscored(ruleset):
    # newest observation is 10 h before as_of (> 6 h limit)
    obs = [o for o in make_obs(per_hour=0.0) if not (-9 <= int(round((_h(o) - AS_OF).total_seconds() / 3600)) <= 0)]
    r = compute_risk(obs, AS_OF, NOW, ruleset)
    assert r["dataQuality"]["stale"] is True
    assert r["dataQuality"]["status"] == "stale"
    assert r["riskScore"] is None and r["riskLevel"] == INSUFFICIENT


def test_pipeline_lag_marks_stale(ruleset):
    r = compute_risk(make_obs(per_hour=0.0), AS_OF, AS_OF + timedelta(hours=5), ruleset)
    assert r["dataQuality"]["status"] == "stale"
    assert r["riskScore"] is None


def test_invalid_records_are_excluded(ruleset):
    obs = make_obs(per_hour=0.0)
    for o in obs[:5]:  # 67/72 coverage still meets the 0.9 minimum
        o["quality"], o["value"] = "invalid", 9999
    r = compute_risk(obs, AS_OF, NOW, ruleset, counts={"invalid": 5})
    assert r["indicators"]["recentRainfall"]["accum72h"] == 0.0
    assert r["dataQuality"]["invalidCount"] == 5


def test_suspect_data_is_used_but_flagged(ruleset):
    obs = make_obs(per_hour=0.0)
    obs[70]["quality"], obs[70]["value"] = "suspect", 120.0
    r = compute_risk(obs, AS_OF, NOW, ruleset)
    assert r["dataQuality"]["status"] == "suspect"
    assert r["riskScore"] is not None


def test_required_geographic_input_missing_is_insufficient(ruleset):
    rs = dict(ruleset, weights={"recent": 0.4, "forecast": 0.4, "geographic": 0.2})
    r = compute_risk(make_obs(per_hour=1.0), AS_OF, NOW, rs)
    assert r["riskLevel"] == INSUFFICIENT
    assert "geographic_context" in r["dataQuality"]["missingInputs"]
    assert compute_risk(make_obs(per_hour=1.0), AS_OF, NOW, rs, geographic=50)["riskScore"] is not None


def test_ruleset_validation_rejects_bad_weights(ruleset):
    bad = dict(ruleset, weights={"recent": 0.9, "forecast": 0.5, "geographic": 0.0})
    with pytest.raises(ValueError):
        validate_ruleset(bad)


def test_series_is_144_hours_with_gaps_as_none():
    s = build_series(make_obs(per_hour=1.0, skip={-3}), AS_OF)
    assert len(s["values"]) == 144
    assert s["values"].count(None) == 1


def _h(o):
    from shared.utils.timeutil import parse_utc

    return parse_utc(o["observedAt"])
