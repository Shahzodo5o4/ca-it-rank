"""Indicator formulas — Appendix 3 as transcribed in config/indicators.yaml (13 indicators)."""

import math

import pytest

from catrank.config import load_config
from catrank.scoring.formulas import (
    FormulaError,
    apply_transform,
    compute_raw,
)


@pytest.fixture(scope="module")
def cfg():
    return load_config()


def test_indicator_1_quality_weighted_productivity(cfg):
    ind = cfg.indicator(1)
    values = {"P1": 2, "P2": 5, "P3": 10, "P4": 20, "P5": 30, "P6": 40, "TA": 100}
    # Coefficients confirmed for Phase I: 10 / 7 / 5 / 3 / 2 / 1.
    expected_num = 10 * 2 + 7 * 5 + 5 * 10 + 3 * 20 + 2 * 30 + 1 * 40
    assert compute_raw(ind, values) == pytest.approx(expected_num / 100)
    k = apply_transform(ind, compute_raw(ind, values))
    assert k == pytest.approx(math.log1p(expected_num / 100))


def test_indicator_2_citations_are_log_transformed(cfg):
    ind = cfg.indicator(2)
    raw = compute_raw(ind, {"C": 4000, "TA": 400})
    assert raw == pytest.approx(10.0)
    assert apply_transform(ind, raw) == pytest.approx(math.log1p(10.0))


def test_indicator_3_share_is_a_percentage(cfg):
    ind = cfg.indicator(3)
    assert compute_raw(ind, {"P_top10": 120, "PALL": 1000}) == pytest.approx(12.0)


def test_indicator_4_overall_productivity_is_log_of_pall_per_ta(cfg):
    ind = cfg.indicator(4)
    raw = compute_raw(ind, {"PALL": 300, "TA": 100})
    assert raw == pytest.approx(3.0)
    assert apply_transform(ind, raw) == pytest.approx(math.log1p(3.0))


def test_indicator_6_integrity_is_inverted_inside_the_formula(cfg):
    ind = cfg.indicator(6)
    # No problems at all -> a perfect 100.
    assert compute_raw(ind, {"R": 0, "D": 0, "U": 0, "P_total": 500}) == pytest.approx(100.0)
    # 3*2 + 2*5 + 1*10 = 26 problem-weighted papers out of 500 -> 5.2% penalty.
    assert compute_raw(ind, {"R": 2, "D": 5, "U": 10, "P_total": 500}) == pytest.approx(94.8)


def test_indicator_6_penalty_is_capped_so_score_never_goes_negative(cfg):
    ind = cfg.indicator(6)
    # More weighted problems than papers: min(100, ...) must clamp.
    assert compute_raw(ind, {"R": 100, "D": 0, "U": 0, "P_total": 10}) == 0.0


def test_indicator_8_competitions_are_absolute_and_log_transformed(cfg):
    ind = cfg.indicator(8)
    raw = compute_raw(ind, {"A1": 1, "A2": 2, "A3": 3})
    assert raw == pytest.approx(9 * 1 + 5 * 2 + 3 * 3)
    assert apply_transform(ind, raw) == pytest.approx(math.log1p(28))
    # A single World Finals appearance already clears the 1.39 activation floor.
    assert apply_transform(ind, compute_raw(ind, {"A1": 1, "A2": 0, "A3": 0})) > 1.39


def test_indicator_12_criteria_sum_is_boolean_and_capped(cfg):
    ind = cfg.indicator(12)
    points = {k: float(v["points"]) for k, v in ind.criteria.items()}
    everything = {k: 1 for k in ind.criteria}
    assert compute_raw(ind, everything) == pytest.approx(min(100.0, sum(points.values())))
    assert compute_raw(ind, {"email_security": 1, "ipv6": 1}) == pytest.approx(
        points["email_security"] + points["ipv6"])
    # A criterion that was checked and failed scores zero.
    assert compute_raw(ind, {"email_security": 0, "ipv6": 0}) == pytest.approx(0.0)


def test_indicator_13_criteria_are_proportional(cfg):
    ind = cfg.indicator(13)
    values = {
        "ror_completeness": 1.0,     # 25
        "orcid_share": 0.5,          # 15
        "doi_share": 1.0,            # 20
        "ror_in_affiliation": 0.2,   # 5
    }
    assert compute_raw(ind, values) == pytest.approx(65.0)


def test_proportional_criterion_rejects_out_of_range_input(cfg):
    ind = cfg.indicator(13)
    with pytest.raises(FormulaError):
        compute_raw(ind, {"orcid_share": 57.8})  # percent instead of fraction


def test_missing_input_makes_the_indicator_unmeasurable_not_zero(cfg):
    """§36 a) coverage depends on telling 'no data' apart from 'measured zero'."""
    ind = cfg.indicator(3)
    assert compute_raw(ind, {"P_top10": None, "PALL": 1000}) is None
    assert compute_raw(ind, {"P_top10": 0, "PALL": 1000}) == 0.0


def test_zero_ta_is_an_error_not_a_silent_infinity(cfg):
    ind = cfg.indicator(2)
    with pytest.raises(FormulaError):
        compute_raw(ind, {"C": 100, "TA": 0})


def test_log_transform_applies_only_to_1_2_4_8(cfg):
    logged = {i.id for i in cfg.indicators if i.log_transform}
    assert logged == {1, 2, 4, 8}
    for ind in cfg.indicators:
        if ind.id not in logged:
            assert apply_transform(ind, 42.0) == 42.0


def test_criteria_sum_is_unmeasurable_when_nothing_was_scanned(cfg):
    """None across every criterion means 'not scanned', not 'failed everything'."""
    ind = cfg.indicator(12)
    assert compute_raw(ind, {}) is None
    assert compute_raw(ind, {k: None for k in ind.criteria}) is None
    # One measured criterion is enough to make the indicator measurable.
    assert compute_raw(ind, {"email_security": 0}) == pytest.approx(0.0)
