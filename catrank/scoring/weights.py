"""Weight redistribution and composition protection — Nizom v5.1 §37.

Two rules, applied in order.

1. Redistribution.  When an indicator is not activated for the whole league,
   its maximum score is redistributed among the *active* indicators of the
   same pillar, in proportion to their weights.  The pillar's total is
   unchanged and the overall scale stays at 100.

   Redistribution never applies because a single institution lacks a value —
   that case scores 0 (§37 second paragraph, §38).

2. Composition protection ("Tarkib himoyasi qoidasi", §37 box).  Redistribution
   must not silently turn a balanced pillar into a size-dependent one.  If the
   share-form (size-independent) indicators would lose too much of the pillar,
   the pillar's total weight is reduced proportionally and the freed points go
   to the other pillars in proportion to their weights.

   INTERPRETATION NOTE.  The Nizom states the floor as a flat "30 %".  Read
   literally that floor is already breached at baseline, before any
   deactivation: pillar I holds 25 % share-form weight (indicator 3, 9 of 36)
   and pillars III and V hold 0 %.  A rule that fires when nothing has changed
   cannot be what §37 intends, since its stated purpose is to stop the pillar's
   composition from *changing*.  This module therefore applies

       required_fraction = min(configured_floor, baseline_fraction)

   which is inert at baseline and binds only when deactivation would push a
   pillar below where it started.  With indicator 3 deactivated, pillar I
   correctly drops from 36 to 27 points and the freed 9 move to other pillars,
   instead of inflating the TA-denominated indicators 1, 2 and 4.

   This interpretation is flagged for the Methodology and Data Committee
   (§45) and is recorded in docs/METHODOLOGY_NOTES.md.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from ..config import Config


@dataclass
class PillarWeighting:
    pillar_id: str
    nominal_weight: float          # Bm of the pillar per Appendix 3
    effective_weight: float        # after composition protection
    indicator_weights: dict[int, float]   # effective Bm per active indicator
    inactive: list[int] = field(default_factory=list)
    baseline_share_fraction: float = 0.0
    active_share_fraction: float = 0.0
    required_share_fraction: float = 0.0
    notes: list[str] = field(default_factory=list)


@dataclass
class Weighting:
    pillars: dict[str, PillarWeighting]
    indicator_weights: dict[int, float]
    total: float
    notes: list[str] = field(default_factory=list)

    def weight_of(self, indicator_id: int) -> float:
        return self.indicator_weights.get(indicator_id, 0.0)


def _fraction(cfg: Config, ids: list[int], size_independent_kinds: set[str]) -> float:
    total = sum(cfg.indicator(i).max_score for i in ids)
    if total <= 0:
        return 0.0
    si = sum(
        cfg.indicator(i).max_score
        for i in ids
        if cfg.indicator(i).kind in size_independent_kinds
    )
    return si / total


def build_weighting(cfg: Config, active_ids: set[int]) -> Weighting:
    """Compute effective indicator weights for one cycle.

    ``active_ids`` is the set of indicators activated for the league by §36.
    """
    enabled = bool(cfg.s("weight_redistribution", "enabled", default=True))
    floor = float(cfg.s("weight_redistribution", "min_share_indicator_fraction", default=0.30))
    allow_cross = bool(cfg.s("weight_redistribution", "allow_cross_pillar_transfer", default=True))
    kinds = set(
        cfg.s("weight_redistribution", "size_independent_kinds", default=["share"])
    )

    pillars: dict[str, PillarWeighting] = {}
    freed = 0.0
    notes: list[str] = []

    # ---- pass 1: per-pillar redistribution and composition cap -----------
    for p in cfg.pillars:
        all_ids = [i.id for i in cfg.indicators_of(p.id)]
        active = [i for i in all_ids if i in active_ids]
        inactive = [i for i in all_ids if i not in active_ids]

        baseline_f = _fraction(cfg, all_ids, kinds)
        pw = PillarWeighting(
            pillar_id=p.id,
            nominal_weight=p.max_score,
            effective_weight=p.max_score,
            indicator_weights={},
            inactive=inactive,
            baseline_share_fraction=baseline_f,
        )

        if not active:
            pw.effective_weight = 0.0
            pw.notes.append(
                f"no indicator of pillar {p.id} was activated; its whole weight "
                f"({p.max_score:g}) is transferred to the other pillars (§37)"
            )
            freed += p.max_score
            pillars[p.id] = pw
            continue

        active_total = sum(cfg.indicator(i).max_score for i in active)
        active_f = _fraction(cfg, active, kinds)
        required_f = min(floor, baseline_f)
        pw.active_share_fraction = active_f
        pw.required_share_fraction = required_f

        effective = p.max_score
        if enabled and inactive and active_f < required_f - 1e-12:
            # Size-dependent part of the pillar may not exceed its original
            # ceiling of (1 - required_f) * nominal weight.
            n_frac = 1.0 - active_f          # non-share share of active weight
            if n_frac > 0:
                cap = (1.0 - required_f) * p.max_score / n_frac
                if cap < effective:
                    pw.notes.append(
                        f"composition protection: share-form indicators would hold "
                        f"{active_f:.1%} of pillar {p.id} against a baseline of "
                        f"{baseline_f:.1%}; pillar weight reduced "
                        f"{effective:g} -> {cap:g} and the difference moved to "
                        f"other pillars (§37 box)"
                    )
                    freed += effective - cap
                    effective = cap

        max_redist = float(cfg.s("weight_redistribution", "max_redistribution_factor", default=2.0))
        if max_redist > 0 and active_total > 0:
            max_allowed = active_total * max_redist
            if max_allowed < effective:
                pw.notes.append(
                    f"redistribution ceiling: active indicators of pillar {p.id} "
                    f"(nominal {active_total:g}) capped at {max_redist}x nominal "
                    f"({max_allowed:g}); excess {effective - max_allowed:g} moved to other pillars (§37)"
                )
                freed += effective - max_allowed
                effective = max_allowed

        pw.effective_weight = effective
        scale = effective / active_total if active_total else 0.0
        pw.indicator_weights = {
            i: cfg.indicator(i).max_score * scale for i in active
        }
        if inactive:
            pw.notes.append(
                f"indicators {sorted(inactive)} not activated; their weight is "
                f"redistributed among {sorted(active)} in proportion to their "
                f"Bm (§37)"
            )
        pillars[p.id] = pw

    # ---- pass 2: transfer freed points to pillars with headroom ---------
    if freed > 1e-12 and allow_cross:
        remaining = freed
        for _ in range(100):
            if remaining <= 1e-9:
                break
            # Headroom = how much a pillar can still absorb without breaching
            # its own composition floor.
            candidates: dict[str, float] = {}
            for pid, pw in pillars.items():
                if not pw.indicator_weights:
                    continue
                if pw.active_share_fraction >= pw.required_share_fraction - 1e-12:
                    headroom = math.inf          # no composition constraint
                else:
                    n_frac = 1.0 - pw.active_share_fraction
                    cap = (1.0 - pw.required_share_fraction) * pw.nominal_weight / n_frac
                    headroom = cap - pw.effective_weight
                
                max_redist = float(cfg.s("weight_redistribution", "max_redistribution_factor", default=2.0))
                if max_redist > 0:
                    nominal_active = sum(cfg.indicator(i).max_score for i in pw.indicator_weights)
                    max_allowed = nominal_active * max_redist
                    headroom = min(headroom, max_allowed - pw.effective_weight)
                
                if headroom > 1e-12:
                    candidates[pid] = headroom
            if not candidates:
                notes.append(
                    f"{remaining:.4g} points could not be redistributed: every "
                    f"pillar is at its composition ceiling. Total score scale is "
                    f"below 100 and this MUST be reported (§37, §42)."
                )
                break

            base = sum(pillars[pid].nominal_weight for pid in candidates)
            allocated = 0.0
            for pid in candidates:
                pw = pillars[pid]
                want = remaining * pw.nominal_weight / base
                give = min(want, candidates[pid])
                if give <= 0:
                    continue
                pw.effective_weight += give
                allocated += give
            if allocated <= 1e-12:
                break
            remaining -= allocated

        # Rescale each pillar's indicator weights to its new effective weight.
        for pw in pillars.values():
            if not pw.indicator_weights:
                continue
            nominal_active = sum(
                cfg.indicator(i).max_score for i in pw.indicator_weights
            )
            scale = pw.effective_weight / nominal_active if nominal_active else 0.0
            pw.indicator_weights = {
                i: cfg.indicator(i).max_score * scale for i in pw.indicator_weights
            }

    indicator_weights = {
        i: w for pw in pillars.values() for i, w in pw.indicator_weights.items()
    }
    total = sum(indicator_weights.values())

    expected = float(cfg.meta.get("total_score", 100))
    if indicator_weights and not math.isclose(total, expected, rel_tol=1e-9, abs_tol=1e-6):
        notes.append(
            f"total effective weight is {total:.6g}, not {expected:g}; "
            f"see the redistribution notes above (§37)"
        )

    return Weighting(
        pillars=pillars,
        indicator_weights=indicator_weights,
        total=total,
        notes=notes,
    )
