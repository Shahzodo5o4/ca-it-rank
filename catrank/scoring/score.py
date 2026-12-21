"""Score computation — Nizom v5.1 §34, §38, §39, §40.

    I_t = min( Bm * K_t / Kref ,  Bm )

Bm is the *effective* maximum after §37 redistribution.  Any institution whose
K reaches or exceeds Kref receives the full Bm — the scale is capped, not
rank-based, so nobody is pushed down by someone else's outlier.

§38: for an ACTIVE indicator with no value in the open sources, the score is 0.
There is no "not supplied" marker in Phase I, because nothing is supplied.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from ..config import Config
from ..model import ActivationDecision, IndicatorValue, Score
from .weights import Weighting


def indicator_score(k: float | None, kref: float | None, bm: float) -> float:
    """Nizom §34. ``k is None`` means no value in the open sources -> 0 (§38)."""
    if k is None:
        return 0.0
    if kref is None or kref <= 0:
        # Guarded upstream by §36 b): an indicator with a non-positive Kref is
        # never activated, so reaching here is a programming error.
        raise ValueError(f"Kref must be positive to score an active indicator, got {kref}")
    return min(bm * k / kref, bm)


def score_institution(
    cfg: Config,
    institution: str,
    values: dict[int, IndicatorValue],
    decisions: dict[int, ActivationDecision],
    weighting: Weighting,
) -> Score:
    """Compute indicator, pillar and total scores for one institution."""
    indicator_scores: dict[int, float] = {}
    effective_weights: dict[int, float] = {}

    for ind_id, bm in weighting.indicator_weights.items():
        decision = decisions.get(ind_id)
        if decision is None or not decision.active:
            continue
        value = values.get(ind_id)
        k = value.k if value else None
        indicator_scores[ind_id] = indicator_score(k, decision.kref, bm)
        effective_weights[ind_id] = bm

    pillar_scores: dict[str, float] = {}
    for p in cfg.pillars:
        pillar_scores[p.id] = sum(
            s for i, s in indicator_scores.items() if cfg.indicator(i).pillar == p.id
        )

    total = sum(pillar_scores.values())
    return Score(
        institution=institution,
        indicator_scores=indicator_scores,
        effective_weights=effective_weights,
        pillar_scores=pillar_scores,
        total=total,
    )


# --------------------------------------------------------------------------
# Ordering, grouping and the "no exact rank" rule
# --------------------------------------------------------------------------

def tiebreak_key(cfg: Config, score: Score, name: str) -> tuple:
    """Nizom §39 ordering key (descending on scores, ascending on name).

    Priority: total, then pillar I, then pillar II, then pillar IV, then name.
    The pillar order comes from ``tiebreak_order`` in indicators.yaml.
    """
    ordered = sorted(cfg.pillars, key=lambda p: p.tiebreak_order)
    return (
        -score.total,
        *(-score.pillar_scores.get(p.id, 0.0) for p in ordered),
        name.casefold(),
    )


@dataclass(frozen=True)
class Grouping:
    quartile: dict[str, int]
    boundaries: list[float]


def assign_quartiles(scores: list[Score]) -> Grouping:
    """Nizom §40 box: quartile groups, not exact ranks, in Phase I.

    Q1 is the top quarter.  Boundaries are the 75th, 50th and 25th percentiles
    of total scores; institutions with equal scores always land in the same
    group.
    """
    if not scores:
        return Grouping(quartile={}, boundaries=[])

    ordered = sorted((s.total for s in scores), reverse=True)
    n = len(ordered)

    def cut(fraction: float) -> float:
        idx = min(int(math.floor(fraction * n)), n - 1)
        return ordered[idx]

    q1_cut, q2_cut, q3_cut = cut(0.25), cut(0.50), cut(0.75)
    boundaries = [q1_cut, q2_cut, q3_cut]

    quartile: dict[str, int] = {}
    for s in scores:
        if s.total >= q1_cut:
            quartile[s.institution] = 1
        elif s.total >= q2_cut:
            quartile[s.institution] = 2
        elif s.total >= q3_cut:
            quartile[s.institution] = 3
        else:
            quartile[s.institution] = 4
    return Grouping(quartile=quartile, boundaries=boundaries)


def mark_indistinguishable(scores: list[Score]) -> None:
    """Nizom §40: flag pairs whose score gap is inside their combined uncertainty.

    Requires ``ci_low``/``ci_high`` to be populated by the Monte Carlo step.
    Mutates the Score objects in place.
    """
    with_ci = [s for s in scores if s.ci_low is not None and s.ci_high is not None]
    for i, a in enumerate(with_ci):
        for b in with_ci[i + 1:]:
            # Overlapping confidence intervals -> not separable by this index.
            if a.ci_low <= b.ci_high and b.ci_low <= a.ci_high:
                a.indistinguishable_from.append(b.institution)
                b.indistinguishable_from.append(a.institution)
