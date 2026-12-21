"""Indicator activation — Nizom v5.1 §36."""

import pytest

from catrank.config import load_config
from catrank.model import IndicatorValue
from catrank.scoring.activation import decide_activation, distinct_share


@pytest.fixture(scope="module")
def cfg():
    return load_config()


def values_for(indicator_id: int, ks: list[float | None]) -> list[IndicatorValue]:
    return [
        IndicatorValue(institution=f"inst{n}", indicator_id=indicator_id, raw=k, k=k)
        for n, k in enumerate(ks)
    ]


# --- condition (c): discrimination -----------------------------------------

def test_distinct_share_is_zero_when_every_value_is_identical():
    assert distinct_share([5.0] * 30) == 0.0


def test_distinct_share_is_high_when_values_spread():
    assert distinct_share([float(i) for i in range(30)]) == pytest.approx(29 / 30)


def test_distinct_share_of_empty_is_zero():
    assert distinct_share([]) == 0.0


# --- the four conditions ----------------------------------------------------

def test_indicator_activates_when_all_four_conditions_hold(cfg):
    ind = cfg.indicator(5)                      # open access, kref_min 10.0
    ks = [float(40 + i) for i in range(30)]     # p95 well above 10
    d = decide_activation(cfg, ind, values_for(5, ks))
    assert d.active
    assert d.kref_method == "p95"
    assert d.coverage_share == 1.0


def test_condition_d_league_below_six_deactivates(cfg):
    ind = cfg.indicator(5)
    d = decide_activation(cfg, ind, values_for(5, [40.0, 50.0, 60.0, 70.0, 80.0]))
    assert not d.active
    assert any("§36 d)" in r for r in d.reasons)


def test_condition_a_coverage_below_seventy_percent_deactivates(cfg):
    ind = cfg.indicator(5)
    ks: list[float | None] = [float(40 + i) for i in range(20)] + [None] * 15
    d = decide_activation(cfg, ind, values_for(5, ks))
    assert d.coverage_share == pytest.approx(20 / 35)
    assert not d.active
    assert any("§36 a)" in r for r in d.reasons)


def test_condition_b_kref_below_appendix3_floor_deactivates(cfg):
    ind = cfg.indicator(5)                      # requires Kref > 10.0
    d = decide_activation(cfg, ind, values_for(5, [1.0 + i * 0.1 for i in range(30)]))
    assert not d.active
    assert any("§36 b)" in r for r in d.reasons)


def test_condition_c_identical_values_deactivate(cfg):
    """The v5.1 calibration failure mode: a denominator with no discrimination."""
    ind = cfg.indicator(5)
    d = decide_activation(cfg, ind, values_for(5, [50.0] * 30))
    assert d.distinct_share == 0.0
    assert not d.active
    assert any("§36 c)" in r for r in d.reasons)


def test_decision_is_league_wide_not_per_institution(cfg):
    """§36 final paragraph: an indicator cannot be switched off for one university."""
    ind = cfg.indicator(5)
    ks: list[float | None] = [float(40 + i) for i in range(29)] + [None]
    d = decide_activation(cfg, ind, values_for(5, ks))
    assert d.active, "one missing value must not deactivate the indicator"
    # The institution with no value scores 0 under §38, handled in scoring.


# --- always-active indicators ----------------------------------------------

# Indicator 8 is also always_active but needs its extra condition (below).
@pytest.mark.parametrize("ind_id", [6, 12, 13])
def test_permanently_active_indicators_ignore_the_four_conditions(cfg, ind_id):
    ind = cfg.indicator(ind_id)
    assert ind.always_active
    # Identical values would fail condition (c) for any other indicator.
    d = decide_activation(cfg, ind, values_for(ind_id, [90.0] * 30))
    assert d.active
    assert d.kref is not None


def test_permanently_active_indicator_still_needs_a_kref(cfg):
    ind = cfg.indicator(13)
    d = decide_activation(cfg, ind, values_for(13, [90.0, 91.0, 92.0]))  # league of 3
    assert not d.active
    assert any("Kref" in r for r in d.reasons)


# --- indicator 8's extra condition -----------------------------------------
#
# Indicator 8 is declared always_active, but the Appendix 3 extra condition
# (at least five universities with A1 + A2 > 0) takes precedence.

def test_indicator_8_requires_five_universities_with_icpc_results(cfg):
    ind = cfg.indicator(8)
    assert ind.always_active
    ks = [float(2 + i * 0.1) for i in range(30)]     # comfortably above 1.39
    raw = {f"inst{n}": {"A1": 1 if n < 3 else 0, "A2": 0, "A3": 1} for n in range(30)}
    d = decide_activation(cfg, ind, values_for(8, ks), raw_by_institution=raw)
    assert not d.active
    assert any("A1 + A2" in r for r in d.reasons)

    raw_ok = {f"inst{n}": {"A1": 1 if n < 6 else 0, "A2": 0, "A3": 1} for n in range(30)}
    d_ok = decide_activation(cfg, ind, values_for(8, ks), raw_by_institution=raw_ok)
    assert d_ok.active


def test_indicator_8_without_raw_inputs_cannot_be_confirmed(cfg):
    ind = cfg.indicator(8)
    ks = [float(2 + i * 0.1) for i in range(30)]
    d = decide_activation(cfg, ind, values_for(8, ks))
    assert not d.active
    assert any("could not be checked" in r for r in d.reasons)


def test_reasons_are_always_recorded_for_publication(cfg):
    """§42: the reason an indicator was not activated must be publishable."""
    ind = cfg.indicator(5)
    for ks in ([50.0] * 30, [1.0] * 3, [float(i) for i in range(30)]):
        d = decide_activation(cfg, ind, values_for(5, list(ks)))
        assert d.reasons, "every decision must carry a reason"
        assert d.as_dict()["reasons"]


def test_permanently_active_indicator_deactivates_when_kref_is_zero(cfg):
    """A scanner that never ran must not become a league of perfect zeros."""
    ind = cfg.indicator(13)
    d = decide_activation(cfg, ind, values_for(13, [0.0] * 30))
    assert not d.active
    assert any("no scale to score against" in r for r in d.reasons)


def test_section_36c_admits_an_indicator_with_only_two_values():
    """Not a bug — a limit of the rule, and worth pinning so it is not lost.

    §36 c) measures the share of values outside the single largest identical
    group. A league split 55/55 scores exactly 50.0% and passes, while the
    indicator distinguishes two states. The live case is indicator 13: 50.9%
    under the rule, five distinct values across 110 universities.
    """
    from catrank.scoring.activation import distinct_share

    assert distinct_share([0.0] * 55 + [1.0] * 55) == pytest.approx(0.50)
    assert distinct_share([0.0] * 54 + [1.0] * 56) < 0.50
    # And the failure it was calibrated against is still caught.
    assert distinct_share([1.0] * 110) == 0.0


def test_weak_discrimination_is_reported_even_when_36c_passes(capsys):
    import importlib.util
    from pathlib import Path

    spec = importlib.util.spec_from_file_location(
        "run_cycle_wd",
        Path(__file__).resolve().parent.parent / "scripts" / "run_cycle.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    class FakeScore:
        def __init__(self, v):
            self.indicator_scores = {13: v, 1: v * 7.3}

    class FakeResult:
        active_indicators = [13, 1]
        scores = [FakeScore(0.0) for _ in range(54)] + \
                 [FakeScore(1.0) for _ in range(56)]

    mod.report_weak_discrimination(FakeResult())
    out = capsys.readouterr().out
    assert "indicator 13" in out
    assert "2 distinct values across 110" in out
