"""Weight redistribution (§37) and score computation (§34, §38, §39, §40)."""

import pytest

from catrank.config import load_config
from catrank.model import ActivationDecision, IndicatorValue, Score
from catrank.scoring.score import (
    assign_quartiles,
    indicator_score,
    mark_indistinguishable,
    tiebreak_key,
)
from catrank.scoring.weights import build_weighting

ALL = set(range(1, 14))  # 13 indicators


@pytest.fixture(scope="module")
def cfg():
    return load_config()


# --- §37 redistribution -----------------------------------------------------

def test_baseline_weights_match_appendix_3(cfg):
    w = build_weighting(cfg, ALL)
    assert w.total == pytest.approx(100.0)
    assert w.weight_of(1) == pytest.approx(10)
    assert w.weight_of(3) == pytest.approx(9)
    assert w.weight_of(13) == pytest.approx(5)
    for p in cfg.pillars:
        assert w.pillars[p.id].effective_weight == pytest.approx(p.max_score)


def test_composition_protection_is_inert_at_baseline(cfg):
    """The literal 30% floor would fire on pillars I, III and V with nothing changed."""
    w = build_weighting(cfg, ALL)
    assert not any("composition protection" in n for pw in w.pillars.values() for n in pw.notes)


def test_inactive_indicator_redistributes_within_its_pillar(cfg):
    # Deactivate indicator 11 (balanced share, 4 pts) in pillar IV, which is all-share.
    w = build_weighting(cfg, ALL - {11})
    assert w.pillars["IV"].effective_weight == pytest.approx(16.0)
    # 16 spread over 9 (7) and 10 (5) in proportion: 7/12 and 5/12.
    assert w.weight_of(9) == pytest.approx(16 * 7 / 12)
    assert w.weight_of(10) == pytest.approx(16 * 5 / 12)
    assert w.weight_of(11) == 0.0
    assert w.total == pytest.approx(100.0)


def test_total_stays_at_100_for_every_single_deactivation(cfg):
    for ind_id in range(1, 14):
        w = build_weighting(cfg, ALL - {ind_id})
        assert w.total == pytest.approx(100.0), f"broke when deactivating {ind_id}"


def test_deactivating_the_only_share_indicator_shrinks_pillar_I(cfg):
    """Composition protection: indicator 3's weight must not inflate 1, 2 and 4."""
    w = build_weighting(cfg, ALL - {3})
    assert w.pillars["I"].effective_weight == pytest.approx(27.0)
    assert w.weight_of(1) == pytest.approx(10.0), "TA indicators keep their nominal Bm"
    assert w.weight_of(2) == pytest.approx(10.0)
    assert w.weight_of(4) == pytest.approx(7.0)
    # The freed 9 points went to the other pillars.
    assert w.total == pytest.approx(100.0)
    assert w.pillars["IV"].effective_weight > 16.0
    assert any("composition protection" in n for n in w.pillars["I"].notes)


def test_pillar_with_no_active_indicator_gives_up_all_its_weight(cfg):
    w = build_weighting(cfg, ALL - {7, 8})
    assert w.pillars["III"].effective_weight == 0.0
    assert w.weight_of(7) == 0.0 and w.weight_of(8) == 0.0
    assert w.total == pytest.approx(100.0)


def test_worst_case_only_permanently_active_indicators_survive(cfg):
    """Indicators 6, 8, 12, 13 are always active — the floor case for a cycle."""
    always = {i.id for i in cfg.indicators if i.always_active}
    assert always == {6, 8, 12, 13}
    w = build_weighting(cfg, always)
    assert set(w.indicator_weights) == always
    # The 2x redistribution ceiling (settings.yaml, max_redistribution_factor)
    # stops four indicators from absorbing the whole index: no active indicator
    # may exceed twice its nominal Bm, so the scale stays below 100 and the
    # shortfall is reported (the §36-1 quorum then blocks publication).
    factor = float(cfg.s("weight_redistribution", "max_redistribution_factor"))
    for i, bm in w.indicator_weights.items():
        assert bm <= factor * cfg.indicator(i).max_score + 1e-9
    # Composition protection can bind as well (pillar III keeps only the
    # size-dependent indicator 8), so the total is at most factor x nominal.
    nominal = sum(cfg.indicator(i).max_score for i in always)
    assert w.total <= factor * nominal + 1e-9
    assert w.total < 100.0
    assert any("could not be redistributed" in n for n in w.notes)


# --- §34 scoring ------------------------------------------------------------

def test_score_is_proportional_below_kref(cfg):
    assert indicator_score(k=5.0, kref=10.0, bm=8.0) == pytest.approx(4.0)


def test_score_is_capped_at_bm_at_and_above_kref(cfg):
    assert indicator_score(k=10.0, kref=10.0, bm=8.0) == pytest.approx(8.0)
    assert indicator_score(k=1000.0, kref=10.0, bm=8.0) == pytest.approx(8.0)


def test_missing_value_on_an_active_indicator_scores_zero(cfg):
    """§38: absence of a value in the open sources means zero, not exclusion."""
    assert indicator_score(k=None, kref=10.0, bm=8.0) == 0.0


def test_zero_kref_is_rejected_rather_than_dividing_by_zero(cfg):
    with pytest.raises(ValueError):
        indicator_score(k=1.0, kref=0.0, bm=8.0)


# --- §39 tie-break and §40 grouping ----------------------------------------

def make_score(name: str, total: float, pillars: dict[str, float]) -> Score:
    return Score(
        institution=name,
        indicator_scores={},
        effective_weights={},
        pillar_scores=pillars,
        total=total,
    )


def test_tiebreak_prefers_pillar_I_then_II_then_IV(cfg):
    a = make_score("A", 50.0, {"I": 20.0, "II": 10.0, "III": 5.0, "IV": 10.0, "V": 5.0})
    b = make_score("B", 50.0, {"I": 25.0, "II": 5.0, "III": 5.0, "IV": 10.0, "V": 5.0})
    order = sorted([a, b], key=lambda s: tiebreak_key(cfg, s, s.institution))
    assert [s.institution for s in order] == ["B", "A"]


def test_tiebreak_falls_back_to_alphabetical(cfg):
    pillars = {"I": 10.0, "II": 10.0, "III": 10.0, "IV": 10.0, "V": 10.0}
    z = make_score("Zarafshon", 50.0, pillars)
    a = make_score("Andijon", 50.0, pillars)
    order = sorted([z, a], key=lambda s: tiebreak_key(cfg, s, s.institution))
    assert [s.institution for s in order] == ["Andijon", "Zarafshon"]


def test_quartiles_split_the_league_into_four_groups(cfg):
    scores = [make_score(f"i{n}", float(n), {}) for n in range(100)]
    g = assign_quartiles(scores)
    counts: dict[int, int] = {}
    for q in g.quartile.values():
        counts[q] = counts.get(q, 0) + 1
    assert set(counts) == {1, 2, 3, 4}
    assert all(20 <= c <= 30 for c in counts.values())
    assert g.quartile["i99"] == 1
    assert g.quartile["i0"] == 4


def test_equal_scores_land_in_the_same_group(cfg):
    scores = [make_score(f"i{n}", 50.0, {}) for n in range(10)]
    g = assign_quartiles(scores)
    assert len(set(g.quartile.values())) == 1


def test_overlapping_intervals_are_flagged_indistinguishable(cfg):
    a = make_score("A", 50.0, {})
    a.ci_low, a.ci_high = 48.0, 52.0
    b = make_score("B", 51.0, {})
    b.ci_low, b.ci_high = 49.0, 53.0
    c = make_score("C", 80.0, {})
    c.ci_low, c.ci_high = 78.0, 82.0
    mark_indistinguishable([a, b, c])
    assert b.institution in a.indistinguishable_from
    assert a.institution in b.indistinguishable_from
    assert c.indistinguishable_from == []
