"""Indicator activation — Nizom v5.1 §36.

An indicator enters a cycle only if ALL four conditions hold:

  a) at least 70% of the league has a computed value for it;
  b) Kref exceeds the per-indicator minimum set in Appendix 3;
  c) at least 50% of the values differ from one another;
  d) the league has at least 6 institutions (§33 c).

Two properties of the rule matter and are enforced here:

  * The decision is taken at LEAGUE level and applies uniformly.  An indicator
    can never be switched off for a single institution (§36, final paragraph,
    and §37 second paragraph).
  * The decision is taken BEFORE scoring begins, automatically, and the reason
    is published (§36, §42).

Indicator 9 carries an extra condition from Appendix 3: at least five
universities must have A1 + A2 > 0.
"""

from __future__ import annotations

from ..config import Config, Indicator
from ..model import ActivationDecision, IndicatorValue
from .kref import KrefResult, compute_kref


def distinct_share(values: list[float], *, tolerance: float = 1e-9) -> float:
    """Share of values that differ from one another — condition (c).

    Read as: the fraction of measured values that are not part of the single
    largest group of identical values.  If every institution reports the same
    number, this is 0 and the indicator cannot discriminate — which is exactly
    the failure mode the v5.1 calibration found with TA defined as ">= 1 work"
    (Appendix 6 §4).
    """
    if not values:
        return 0.0
    buckets: dict[float, int] = {}
    for v in values:
        key = round(v / tolerance) * tolerance if tolerance else v
        buckets[key] = buckets.get(key, 0) + 1
    largest = max(buckets.values())
    return 1.0 - (largest / len(values))


def _extra_conditions(
    ind: Indicator,
    raw_by_institution: dict[str, dict[str, float | None]] | None,
) -> tuple[bool, str | None]:
    """Appendix 3 conditions that are specific to a single indicator."""
    need = ind.extra_activation.get("min_universities_with_positive")
    if need is None:
        return True, None
    if raw_by_institution is None:
        return False, (
            f"extra condition for indicator {ind.id} could not be checked: "
            f"raw inputs were not supplied"
        )
    # Appendix 3, indicator 8: at least N universities with A1 + A2 > 0.
    count = 0
    for values in raw_by_institution.values():
        a1 = values.get("A1") or 0
        a2 = values.get("A2") or 0
        if (a1 + a2) > 0:
            count += 1
    if count >= int(need):
        return True, None
    return False, (
        f"§Appendix 3: only {count} universities have A1 + A2 > 0, "
        f"at least {need} required"
    )


def decide_activation(
    cfg: Config,
    ind: Indicator,
    league_values: list[IndicatorValue],
    *,
    raw_by_institution: dict[str, dict[str, float | None]] | None = None,
) -> ActivationDecision:
    """Run the four §36 tests for one indicator over one league.

    ``league_values`` must contain exactly one entry per SCORED institution in
    the league, including institutions whose K is None (that is what condition
    (a) measures).
    """
    league_size = len(league_values)
    measured = [v.k for v in league_values if v.k is not None]
    coverage = (len(measured) / league_size) if league_size else 0.0
    distinct = distinct_share(measured)

    min_coverage = float(cfg.s("activation", "min_coverage_share", default=0.70))
    min_distinct = float(cfg.s("activation", "min_distinct_share", default=0.50))
    min_size = int(cfg.s("activation", "min_league_size", default=6))

    kref_res: KrefResult = compute_kref(
        measured,
        percentile=float(cfg.s("kref", "percentile", default=95)),
        min_for_percentile=int(cfg.s("kref", "min_universities_for_percentile", default=20)),
        top_n=int(cfg.s("kref", "top_n_fallback", default=3)),
        min_league_size=min_size,
    )

    reasons: list[str] = []

    # (d) league size — checked first because (a)-(c) are meaningless below it.
    if league_size < min_size:
        reasons.append(
            f"§36 d): league has {league_size} institutions, minimum is {min_size}"
        )

    # (a) coverage
    if coverage < min_coverage:
        reasons.append(
            f"§36 a): only {coverage:.1%} of the league has a value, "
            f"minimum is {min_coverage:.0%}"
        )

    # (c) discrimination
    if distinct < min_distinct:
        reasons.append(
            f"§36 c): only {distinct:.1%} of values differ from one another, "
            f"minimum is {min_distinct:.0%}"
        )

    # (b) Kref floor
    if not ind.always_active:
        if kref_res.value is None:
            reasons.append(f"§36 b): Kref could not be computed — {kref_res.detail}")
        elif ind.kref_min is not None and kref_res.value <= ind.kref_min:
            reasons.append(
                f"§36 b): Kref = {kref_res.value:.4g} does not exceed the "
                f"Appendix 3 minimum of {ind.kref_min:g}"
            )

    ok_extra, extra_reason = _extra_conditions(ind, raw_by_institution)
    if not ok_extra and extra_reason:
        reasons.append(extra_reason)

    if ind.always_active:
        # Indicators 6, 12 and 13 are permanently active by Appendix 3.  They
        # still need a usable Kref: §34 divides by it.  A Kref of zero means
        # every institution measured zero, so the indicator carries no
        # information and must not enter the cycle.
        active = kref_res.value is not None and kref_res.value > 0
        if kref_res.value is None:
            reasons.append(
                f"indicator {ind.id} is declared permanently active but Kref "
                f"is undefined — {kref_res.detail}"
            )
        elif kref_res.value <= 0:
            reasons.append(
                f"indicator {ind.id} is declared permanently active but Kref "
                f"= {kref_res.value:g}; every measured value is zero, so §34 "
                f"has no scale to score against"
            )
        elif not ok_extra:
            # Indicator 8 is declared permanently active AND carries the
            # Appendix 3 extra condition (at least five universities with
            # A1 + A2 > 0). The extra condition wins: without it a handful of
            # universities would share the indicator's whole weight.
            active = False
        else:
            reasons = [
                f"permanently active by Appendix 3 (kind: {ind.kind})"
            ]
    else:
        active = not reasons

    if active and not reasons:
        reasons.append(
            f"all four §36 conditions met: coverage {coverage:.1%}, "
            f"distinct {distinct:.1%}, Kref {kref_res.value:.4g} "
            f"({kref_res.method}), league {league_size}"
        )

    return ActivationDecision(
        indicator_id=ind.id,
        active=active,
        coverage_share=coverage,
        distinct_share=distinct,
        league_size=league_size,
        kref=kref_res.value,
        kref_min=ind.kref_min,
        kref_method=kref_res.method,
        reasons=reasons,
    )
