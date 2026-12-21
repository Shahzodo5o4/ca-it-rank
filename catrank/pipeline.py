"""Cycle orchestration — the eight steps of Nizom v5.1 §31.

    (1) compute K for every indicator
    (2) apply the §35 log transform
    (3) test activation per §36
    (4) determine Kref per §33
    (5) compute scores per §34
    (6) pillar scores, with §37 redistribution
    (7) total score on the 0-100 scale
    (8) confidence interval and group per §40

Steps (3) and (4) are interdependent — §36 b) tests Kref — so activation.py
computes Kref and the activation decision together.

The whole computation is deterministic: same snapshot plus same config plus
same seed yields the same numbers, which is what §29 (independent
recomputation) and §43 (open data package) require.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from .config import Config
from .model import (
    ActivationDecision,
    IndicatorValue,
    Institution,
    RawInputs,
    Score,
    Status,
)
from .scoring.activation import decide_activation
from .scoring.formulas import FormulaError, compute_indicator_value
from .scoring.score import (
    Grouping,
    Grouping,
    assign_quartiles,
    mark_indistinguishable,
    score_institution,
    tiebreak_key,
)
from .scoring.uncertainty import Interval, attach_intervals, monte_carlo
from .scoring.weights import Weighting, build_weighting


@dataclass
class CycleResult:
    institutions: list[Institution]
    values: dict[str, dict[int, IndicatorValue]]
    decisions: dict[int, ActivationDecision]
    weighting: Weighting
    scores: list[Score]
    grouping: Grouping
    intervals: dict[str, Interval]
    notes: list[str] = field(default_factory=list)

    # -- reporting helpers ------------------------------------------------
    @property
    def active_indicators(self) -> list[int]:
        return sorted(i for i, d in self.decisions.items() if d.active)

    @property
    def inactive_indicators(self) -> list[int]:
        return sorted(i for i, d in self.decisions.items() if not d.active)

    def ordered_scores(self, cfg: Config) -> list[Score]:
        names = {i.ror_id: i.name for i in self.institutions}
        return sorted(
            self.scores,
            key=lambda s: tiebreak_key(cfg, s, names.get(s.institution, s.institution)),
        )

    def activation_report(self) -> list[dict[str, Any]]:
        """Nizom §42: the list of inactive indicators and the reason why."""
        return [self.decisions[i].as_dict() for i in sorted(self.decisions)]


def run_cycle(
    cfg: Config,
    institutions: list[Institution],
    raw_inputs: list[RawInputs],
    *,
    monte_carlo_iterations: int | None = None,
    seed: int | None = None,
) -> CycleResult:
    """Run one full computation cycle over a frozen snapshot."""
    notes: list[str] = []

    # ---- step (1) and (2): K per institution per indicator --------------
    values: dict[str, dict[int, IndicatorValue]] = {i.ror_id: {} for i in institutions}
    raw_by_ind: dict[int, dict[str, dict[str, float | None]]] = {}
    # One line per institution, not per input row. An absorbed branch carries
    # a dozen indicator rows, so the per-row form buried every other note under
    # the same message repeated ten times.
    ignored: dict[str, int] = {}
    unusable: list[str] = []
    for ri in raw_inputs:
        if ri.institution not in values:
            ignored[ri.institution] = ignored.get(ri.institution, 0) + 1
            continue
        try:
            values[ri.institution][ri.indicator_id] = compute_indicator_value(cfg, ri)
        except FormulaError as exc:
            # One malformed row must not end the cycle. The store is
            # append-only, so a row written by an earlier, buggier collector
            # survives every later run — and a single institution that was
            # never going to be scored took the other 110 with it.
            #
            # The row is dropped, not repaired: a guess at what it should have
            # said would be indistinguishable from a measurement.
            unusable.append(f"{ri.institution} indicator {ri.indicator_id}: {exc}")
            continue
        raw_by_ind.setdefault(ri.indicator_id, {})[ri.institution] = ri.values

    for reason in sorted(unusable):
        notes.append(f"unusable raw row dropped — {reason}")

    for ror_id, count in sorted(ignored.items()):
        notes.append(
            f"{ror_id}: {count} raw input row(s) ignored — not in this cycle's "
            f"institution list (absorbed into a parent under §18, or excluded)"
        )

    # §33 d): only scored participants form the league.
    league = [i for i in institutions if i.scored]
    if not league:
        notes.append("no scored participants — nothing to compute")

    # ---- steps (3) and (4): activation and Kref -------------------------
    decisions: dict[int, ActivationDecision] = {}
    for ind in cfg.indicators:
        league_values = [
            values[i.ror_id].get(ind.id)
            or IndicatorValue(
                institution=i.ror_id,
                indicator_id=ind.id,
                raw=None,
                k=None,
                note="no raw inputs supplied for this indicator",
            )
            for i in league
        ]
        decisions[ind.id] = decide_activation(
            cfg,
            ind,
            league_values,
            raw_by_institution=raw_by_ind.get(ind.id),
        )

    active_ids = {i for i, d in decisions.items() if d.active}
    
    # Check activation quorum (§36¹)
    quorum_failures = []
    if len(active_ids) < 8:
        quorum_failures.append(f"only {len(active_ids)} indicators active (min 8)")
    
    active_weight = sum(cfg.indicator(i).max_score for i in active_ids)
    if active_weight < 60:
        quorum_failures.append(f"nominal weight {active_weight:g} (min 60)")
    
    active_pillars = {cfg.indicator(i).pillar for i in active_ids}
    if len(active_pillars) < 4:
        quorum_failures.append(f"only {len(active_pillars)} pillars active (min 4)")
        
    if "I" not in active_pillars:
        quorum_failures.append("Pillar I has no active indicators")
        
    if quorum_failures:
        notes.append(
            "ACTIVATION QUORUM FAILED (§36¹). Results must not be published. "
            "Reasons: " + "; ".join(quorum_failures)
        )
    elif not active_ids:
        notes.append(
            "no indicator satisfied §36 in this cycle; results must not be published"
        )

    # ---- step (6) prerequisite: §37 weights -----------------------------
    weighting = build_weighting(cfg, active_ids)
    notes.extend(weighting.notes)

    # ---- steps (5), (6), (7): scores ------------------------------------
    scores = [
        score_institution(cfg, inst.ror_id, values[inst.ror_id], decisions, weighting)
        for inst in league
    ]
    for inst in league:
        if inst.bsk < float(cfg.s("bsk", "low_quality_threshold", default=0.60)):
            for s in scores:
                if s.institution == inst.ror_id:
                    s.flags.append(
                        f"low linkage quality: BSK = {inst.bsk:.2f} (§24)"
                    )

    # ---- step (8): uncertainty and grouping -----------------------------
    intervals = monte_carlo(
        cfg,
        league,
        values,
        decisions,
        weighting,
        iterations=monte_carlo_iterations,
        seed=seed,
    )
    attach_intervals(scores, intervals)
    if bool(cfg.s("ranking", "flag_indistinguishable", default=True)):
        mark_indistinguishable(scores)

    # §40: yo aniq o'rin, yo kvartil guruhlari — ikkalasi emas.
    if bool(cfg.s("ranking", "assign_exact_ranks", default=False)):
        grouping = Grouping(quartile={}, boundaries=[])
        for pos, s in enumerate(sorted(scores, key=lambda x: -x.total), start=1):
            s.rank = 1 + sum(1 for o in scores if o.total > s.total)
            s.quartile = None
    else:
        grouping = assign_quartiles(scores)
        for s in scores:
            s.quartile = grouping.quartile.get(s.institution)

    return CycleResult(
        institutions=institutions,
        values=values,
        decisions=decisions,
        weighting=weighting,
        scores=scores,
        grouping=grouping,
        intervals=intervals,
        notes=notes,
    )


def summary(cfg: Config, result: CycleResult) -> str:
    """A short human-readable cycle summary for the console and the log."""
    lines: list[str] = []
    lines.append(f"Cycle: {cfg.s('cycle', 'id')} — {cfg.s('cycle', 'label_en')}")
    lines.append(
        f"Reporting year {cfg.s('cycle', 'reporting_year')}, "
        f"period {cfg.s('cycle', 'publication_period', 'from')}-"
        f"{cfg.s('cycle', 'publication_period', 'to')}"
    )
    league = [i for i in result.institutions if i.scored]
    developing = [i for i in result.institutions if i.status is Status.DEVELOPING]
    lines.append(f"League: {len(league)} participants, {len(developing)} developing")
    lines.append(
        f"Active indicators: {result.active_indicators or 'none'} | "
        f"inactive: {result.inactive_indicators or 'none'}"
    )
    lines.append(f"Effective weight total: {result.weighting.total:.4g} / 100")
    for pid, pw in result.weighting.pillars.items():
        lines.append(
            f"  pillar {pid}: {pw.nominal_weight:g} -> {pw.effective_weight:.4g}"
        )
    if result.notes:
        lines.append("Notes:")
        lines.extend(f"  - {n}" for n in result.notes)
    return "\n".join(lines)


def to_json(cfg: Config, result: CycleResult) -> str:
    """Serialise the cycle for the open data package (§43)."""
    names = {i.ror_id: i.name for i in result.institutions}
    payload = {
        "cycle": cfg.settings.get("cycle"),
        "nizom_version": cfg.meta.get("nizom_version"),
        "license": cfg.s("output", "license"),
        "naming_rule": cfg.s("output", "naming_rule_uz"),
        "activation": result.activation_report(),
        "weights": {
            "total": result.weighting.total,
            "indicators": result.weighting.indicator_weights,
            "pillars": {
                pid: {
                    "nominal": pw.nominal_weight,
                    "effective": pw.effective_weight,
                    "inactive": pw.inactive,
                    "notes": pw.notes,
                }
                for pid, pw in result.weighting.pillars.items()
            },
        },
        "results": [
            {
                "ror_id": s.institution,
                "name": names.get(s.institution, ""),
                "total": round(s.total, 4),
                "ci_low": None if s.ci_low is None else round(s.ci_low, 4),
                "ci_high": None if s.ci_high is None else round(s.ci_high, 4),
                "rank": s.rank,
                "quartile": s.quartile,
                "pillars": {k: round(v, 4) for k, v in s.pillar_scores.items()},
                "indicators": {str(k): round(v, 4) for k, v in s.indicator_scores.items()},
                "indistinguishable_from": s.indistinguishable_from,
                "flags": s.flags,
            }
            for s in result.ordered_scores(cfg)
        ],
        "notes": result.notes,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)
