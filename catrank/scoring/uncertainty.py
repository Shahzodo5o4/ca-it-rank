"""Measurement uncertainty — Nizom v5.1 §40.

Every score carries measurement uncertainty.  Hiding it would present the
index as more precise than it is, so each institution is published with a
confidence interval obtained by Monte Carlo over 1000 iterations.

Relative standard deviation by indicator type (§40 table):

    share indicators (3, 5, 6, 10, 11, 12)      2 % x (1 / BSK)
    TA-denominated indicators (1, 2, 4, 8)      4 % x (1 / BSK)
    absolute indicator (9)                      6 %
    criteria-sum indicators (13, 14)            2 %

Scaling by 1/BSK means a university with weak affiliation linkage
automatically gets a wider interval — a direct incentive to fix linkage
(§24, §40).

Kref is recomputed inside every iteration.  Holding it fixed would understate
the uncertainty, because Kref is itself estimated from the same noisy values.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..config import Config
from ..model import ActivationDecision, IndicatorValue, Institution, Score
from .kref import compute_kref
from .score import indicator_score
from .weights import Weighting


@dataclass(frozen=True)
class Interval:
    low: float
    high: float
    mean: float
    sd: float


def relative_sd(cfg: Config, indicator_id: int, bsk: float) -> float:
    """Relative standard deviation for one indicator at one institution."""
    ind = cfg.indicator(indicator_id)
    spec = cfg.uncertainty.get("by_kind", {}).get(ind.kind)
    if spec is None:
        raise KeyError(f"no uncertainty model for indicator kind {ind.kind!r}")
    rel = float(spec["rel_sd"])
    if spec.get("bsk_scaled"):
        if bsk <= 0:
            raise ValueError(
                f"BSK must be positive to scale uncertainty, got {bsk} "
                f"(indicator {indicator_id})"
            )
        rel /= bsk
    return rel


def monte_carlo(
    cfg: Config,
    institutions: list[Institution],
    values: dict[str, dict[int, IndicatorValue]],
    decisions: dict[int, ActivationDecision],
    weighting: Weighting,
    *,
    iterations: int | None = None,
    seed: int | None = None,
) -> dict[str, Interval]:
    """Return a 95 % confidence interval on the total score per institution."""
    unc = cfg.uncertainty
    n_iter = int(iterations or unc.get("monte_carlo_iterations", 1000))
    rng = np.random.default_rng(seed if seed is not None else unc.get("random_seed"))

    active_ids = [i for i, d in decisions.items() if d.active and i in weighting.indicator_weights]
    scored = [inst for inst in institutions if inst.scored]
    if not scored or not active_ids:
        return {inst.ror_id: Interval(0.0, 0.0, 0.0, 0.0) for inst in institutions}

    index = {inst.ror_id: pos for pos, inst in enumerate(scored)}
    n_inst = len(scored)

    # Base matrices: K values and their relative standard deviations.
    k_base = np.full((len(active_ids), n_inst), np.nan)
    rel_sd = np.zeros_like(k_base)
    for row, ind_id in enumerate(active_ids):
        for inst in scored:
            col = index[inst.ror_id]
            v = values.get(inst.ror_id, {}).get(ind_id)
            if v is not None and v.k is not None:
                k_base[row, col] = v.k
                rel_sd[row, col] = relative_sd(cfg, ind_id, inst.bsk)

    kref_cfg = dict(
        percentile=float(cfg.s("kref", "percentile", default=95)),
        min_for_percentile=int(cfg.s("kref", "min_universities_for_percentile", default=20)),
        top_n=int(cfg.s("kref", "top_n_fallback", default=3)),
        min_league_size=int(cfg.s("kref", "min_league_size", default=6)),
    )
    weights = np.array([weighting.indicator_weights[i] for i in active_ids])

    totals = np.zeros((n_iter, n_inst))
    measured_mask = ~np.isnan(k_base)

    for it in range(n_iter):
        noise = rng.normal(loc=1.0, scale=rel_sd)
        perturbed = np.where(measured_mask, k_base * noise, np.nan)
        # A count-derived quantity cannot go negative.
        perturbed = np.where(measured_mask, np.clip(perturbed, 0.0, None), np.nan)

        for row, ind_id in enumerate(active_ids):
            sample = perturbed[row][measured_mask[row]]
            res = compute_kref(list(map(float, sample)), **kref_cfg)
            if res.value is None or res.value <= 0:
                # Should not happen for an activated indicator; treat the
                # iteration's contribution as zero rather than crashing.
                totals[it] += 0.0
                continue
            bm = weights[row]
            scores = np.where(
                measured_mask[row],
                np.minimum(bm * np.nan_to_num(perturbed[row]) / res.value, bm),
                0.0,
            )
            totals[it] += scores

    out: dict[str, Interval] = {}
    for inst in institutions:
        if inst.ror_id not in index:
            continue
        col = index[inst.ror_id]
        column = totals[:, col]
        out[inst.ror_id] = Interval(
            low=float(np.percentile(column, 2.5)),
            high=float(np.percentile(column, 97.5)),
            mean=float(column.mean()),
            sd=float(column.std(ddof=1)) if n_iter > 1 else 0.0,
        )
    return out


def attach_intervals(scores: list[Score], intervals: dict[str, Interval]) -> None:
    """Copy Monte Carlo results onto the Score objects."""
    for s in scores:
        iv = intervals.get(s.institution)
        if iv is None:
            continue
        s.ci_low, s.ci_high = iv.low, iv.high


def indicator_score_for_test(k: float | None, kref: float | None, bm: float) -> float:
    """Re-exported for tests so the Monte Carlo path and §34 stay in sync."""
    return indicator_score(k, kref, bm)
