"""End-to-end pipeline over the real 2026-07-28 measurement.

This is the reproducibility test the Nizom demands: §29 requires an
independent third party to recompute the result from the open package and get
the same numbers, and §43 requires the package to make that possible.
"""

from pathlib import Path

import pytest

from catrank.config import load_config
from catrank.io.probe_csv import load_probe
from catrank.model import Status
from catrank.pipeline import run_cycle

PROBE = Path(__file__).resolve().parents[2] / "openalex_probe" / "results" / "natijalar.csv"

pytestmark = pytest.mark.skipif(
    not PROBE.exists(), reason="measurement CSV not available"
)


@pytest.fixture(scope="module")
def cfg():
    return load_config()


@pytest.fixture(scope="module")
def loaded():
    return load_probe(PROBE)


@pytest.fixture(scope="module")
def result(cfg, loaded):
    institutions, raw = loaded
    return run_cycle(cfg, institutions, raw, monte_carlo_iterations=50, seed=1)


def test_probe_reproduces_the_appendix_6_league(loaded):
    """Appendix 6 §1: 160 organisations examined, 113 eligible participants."""
    institutions, _ = loaded
    assert len(institutions) == 160
    assert sum(1 for i in institutions if i.status is Status.PARTICIPANT) == 113
    assert sum(1 for i in institutions if i.status is Status.DEVELOPING) == 47


def test_only_connected_indicators_activate(result):
    """Indicators with no connector must deactivate, not silently score zero."""
    # The July probe carries citations, OA, regional / international
    # collaboration and identifiers — 2, 5, 9, 10, 13 in the 13-indicator numbering.
    assert result.active_indicators == [2, 5, 9, 10, 13]
    assert result.inactive_indicators == [1, 3, 4, 6, 7, 8, 11, 12]


def test_kref_matches_the_published_measurement(result):
    """Appendix 6 §6 reports a p95 of 88.6 for the open-access share.

    The pipeline computes over the 113 eligible participants only (§33 d),
    so the value is close but not identical. Indicators 9 and 10 are now
    balanced shares, ln(1 + n) x share, so the Appendix 6 plain-share p95
    values (9.1 and 69.9) no longer apply to them.
    """
    assert result.decisions[5].kref == pytest.approx(88.6, abs=1.5)
    for ind_id in (2, 5, 9, 10, 13):
        assert result.decisions[ind_id].kref_method == "p95"
        assert result.decisions[ind_id].kref > 0
    # balanced share >= plain share whenever n >= 2 (ln(1 + n) > 1)
    assert result.decisions[9].kref > 9.1
    assert result.decisions[10].kref > 69.9


def test_quorum_blocks_publication_and_the_scale_stays_below_100(result):
    """Five active indicators fail the §36-1 quorum (min 8), and the 2x
    redistribution ceiling keeps the survivors from absorbing the whole index."""
    assert any("ACTIVATION QUORUM FAILED" in n for n in result.notes)
    assert result.weighting.total < 100.0
    assert any("could not be redistributed" in n for n in result.notes)


def test_every_score_is_inside_the_published_scale(result):
    for s in result.scores:
        assert 0.0 <= s.total <= 100.0, f"{s.institution} scored {s.total}"


def test_developing_participants_receive_no_score(cfg, loaded, result):
    institutions, _ = loaded
    developing = {i.ror_id for i in institutions if i.status is Status.DEVELOPING}
    scored = {s.institution for s in result.scores}
    assert not (developing & scored), "§15: developing participants get no score"


def test_developing_participants_do_not_influence_kref(cfg, loaded):
    """§33 d): excluded institutions must not move the reference value."""
    institutions, raw = loaded
    only_participants = [i for i in institutions if i.status is Status.PARTICIPANT]
    a = run_cycle(cfg, institutions, raw, monte_carlo_iterations=10, seed=1)
    b = run_cycle(cfg, only_participants, raw, monte_carlo_iterations=10, seed=1)
    for ind_id in a.active_indicators:
        assert a.decisions[ind_id].kref == pytest.approx(b.decisions[ind_id].kref)


def test_the_computation_is_deterministic(cfg, loaded):
    """Same snapshot + same config + same seed => identical totals (§29)."""
    institutions, raw = loaded
    a = run_cycle(cfg, institutions, raw, monte_carlo_iterations=50, seed=42)
    b = run_cycle(cfg, institutions, raw, monte_carlo_iterations=50, seed=42)
    totals_a = {s.institution: s.total for s in a.scores}
    totals_b = {s.institution: s.total for s in b.scores}
    assert totals_a == totals_b
    ci_a = {s.institution: (s.ci_low, s.ci_high) for s in a.scores}
    ci_b = {s.institution: (s.ci_low, s.ci_high) for s in b.scores}
    assert ci_a == ci_b, "Monte Carlo must be seeded, not wall-clock random"


def test_confidence_intervals_bracket_the_point_estimate(result):
    for s in result.scores:
        assert s.ci_low is not None and s.ci_high is not None
        assert s.ci_low <= s.ci_high
        # A 2% relative sd on shares should not move a score by more than a
        # few points; a wildly wide interval means the noise model is wrong.
        assert (s.ci_high - s.ci_low) < 15.0


def test_exact_ranks_are_assigned_and_ties_share_a_rank(result):
    """ranking.assign_exact_ranks: true — aniq o'rin beriladi, kvartil emas."""
    assert all(s.quartile is None for s in result.scores)
    ranks = {s.institution: s.rank for s in result.scores}
    assert all(r is not None and r >= 1 for r in ranks.values())
    by_total = sorted(result.scores, key=lambda s: -s.total)
    assert by_total[0].rank == 1
    for a, b in zip(by_total, by_total[1:]):
        assert (a.rank == b.rank) == (a.total == b.total)
        assert a.rank <= b.rank


def test_pillar_with_no_active_indicator_scores_zero_for_everyone(result):
    """Pillar III has no connector yet; nobody may collect points there."""
    for s in result.scores:
        assert s.pillar_scores["III"] == 0.0


def test_composition_protection_caps_pillar_I(cfg, result):
    """§37 box: with only indicator 2 active, pillar I must shrink, not inflate.

    Indicators 1, 3 and 4 are inactive. Composition protection alone would
    keep the pillar at 36 - 9 = 27; the 2x redistribution ceiling then limits
    indicator 2 (Bm 10) to 20, which is what the pillar ends up with.
    """
    pw = result.weighting.pillars["I"]
    assert pw.effective_weight == pytest.approx(20.0)
    assert any("composition protection" in n for n in pw.notes)
    assert any("redistribution ceiling" in n for n in pw.notes)


def test_redistribution_is_capped_at_twice_the_nominal_weight(cfg, result):
    """The finding the zero cycle surfaced (docs/NOL_TSIKL_XULOSASI.md §1) is
    now resolved in code: settings.yaml max_redistribution_factor = 2.0, plus
    the §36-1 quorum. No surviving indicator may exceed 2x its nominal Bm."""
    factor = float(cfg.s("weight_redistribution", "max_redistribution_factor"))
    for ind_id in result.active_indicators:
        nominal = cfg.indicator(ind_id).max_score
        effective = result.weighting.indicator_weights[ind_id]
        assert nominal <= effective <= factor * nominal + 1e-9


def test_one_malformed_row_does_not_end_the_cycle():
    """The store is append-only: a row from an earlier, buggier collector
    survives every later run.

    A TA-denominated row with TA = 0 — written for a developing participant
    that §15 never intended to score — raised FormulaError and took the other
    110 universities' results with it.
    """
    from catrank.config import load_config
    from catrank.model import Institution, Provenance, RawInputs, Status
    from catrank.pipeline import run_cycle
    from datetime import date

    cfg = load_config()
    prov = Provenance(source="test", collected_at=date(2026, 1, 1))
    institutions = [
        Institution(ror_id=f"u{i}", name=f"U{i}", country="UZ", ta=10, pall=100)
        for i in range(6)
    ]
    institutions.append(Institution(ror_id="dev", name="Developing",
                                    country="UZ", ta=0, pall=20,
                                    status=Status.DEVELOPING))
    raw = [RawInputs(institution=f"u{i}", indicator_id=5,
                     values={"P_OA": 50.0, "PALL": 100.0}, provenance=prov)
           for i in range(6)]
    raw.append(RawInputs(institution="dev", indicator_id=4,
                         values={"PALL": 20.0, "TA": 0.0},
                         provenance=prov))

    result = run_cycle(cfg, institutions, raw, monte_carlo_iterations=10)
    assert len(result.scores) == 6, "the scored league survives"
    assert any("unusable raw row dropped" in n for n in result.notes)
    assert any("indicator 4" in n for n in result.notes)
