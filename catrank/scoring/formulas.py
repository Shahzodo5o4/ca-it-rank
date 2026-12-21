"""Indicator formulas — Nizom v5.1 Appendix 3, step (1) and (2) of §31.

Every formula reads its coefficients from indicators.yaml rather than
hard-coding them, so the configuration file remains the single auditable
source of the methodology.  The Python here supplies only the *shape* of each
formula.

Convention:
  * ``raw``  is the quantity before the §35 log transform.
  * ``k``    is the value actually scored; for indicators 1, 2 and 9 it is
             ln(1 + raw), otherwise it equals raw.
  * ``None`` means "not measurable from open sources" — this is what §36 a)
             coverage counts, and is different from a measured zero (§38).
"""

from __future__ import annotations

import math
from typing import Callable

from ..config import Config, Indicator
from ..model import IndicatorValue, RawInputs


class FormulaError(ValueError):
    pass


# --------------------------------------------------------------------------
# Generic shapes
# --------------------------------------------------------------------------

def _weighted_sum(values: dict[str, float | None], coeffs: dict[str, float]) -> float | None:
    total = 0.0
    for name, weight in coeffs.items():
        v = values.get(name)
        if v is None:
            return None
        total += weight * v
    return total


def _ratio_ta(ind: Indicator, values: dict[str, float | None]) -> float | None:
    """K = (weighted sum of counts) / TA — Nizom §32 denominator."""
    numerator = _weighted_sum(values, ind.coefficients)
    if numerator is None:
        return None
    ta = values.get("TA")
    if ta is None:
        return None
    if ta <= 0:
        # §15 guarantees TA >= 5 for participants; a zero here means the
        # institution should not have been scored at all.
        raise FormulaError(
            f"indicator {ind.id}: TA = {ta}; participants must satisfy §15 (TA >= 5)"
        )
    return numerator / ta


def _share(ind: Indicator, values: dict[str, float | None]) -> float | None:
    """K = 100 * numerator / PALL — size-independent share."""
    num_name, den_name = ind.inputs[0], ind.inputs[1]
    num, den = values.get(num_name), values.get(den_name)
    if num is None or den is None:
        return None
    if den <= 0:
        raise FormulaError(
            f"indicator {ind.id}: {den_name} = {den}; participants must satisfy §15"
        )
    return 100.0 * num / den


def _balanced_share(ind: Indicator, values: dict[str, float | None]) -> float | None:
    """K = ln(1 + num) * (100 * num / den) — volume-weighted share."""
    num_name, den_name = ind.inputs[0], ind.inputs[1]
    num, den = values.get(num_name), values.get(den_name)
    if num is None or den is None:
        return None
    if den <= 0:
        raise FormulaError(
            f"indicator {ind.id}: {den_name} = {den}; participants must satisfy §15"
        )
    return math.log1p(num) * (100.0 * num / den)


def _criteria_sum(ind: Indicator, values: dict[str, float | None]) -> float | None:
    """K = sum of externally verifiable criteria, capped at 100.

    A criterion marked ``proportional`` takes a 0..1 input and awards that
    fraction of its points; otherwise the input is treated as a boolean.

    An individual missing criterion scores zero rather than making the whole
    indicator unmeasurable: absence of eduroam membership *is* the
    measurement.  But if NO criterion was measured at all, the indicator is
    unmeasurable (None), not a perfect zero — otherwise a scanner that never
    ran would look identical to a university that failed every check, and
    §36 a) coverage would be silently overstated.
    """
    if all(values.get(name) is None for name in ind.criteria):
        return None

    total = 0.0
    for name, spec in ind.criteria.items():
        points = float(spec["points"])
        v = values.get(name)
        if v is None:
            continue
        if spec.get("proportional"):
            frac = float(v)
            if not 0.0 <= frac <= 1.0:
                raise FormulaError(
                    f"indicator {ind.id}, criterion {name}: proportional input "
                    f"must be in [0, 1], got {frac}"
                )
            total += points * frac
        else:
            total += points if float(v) > 0 else 0.0
    return min(total, 100.0)


# --------------------------------------------------------------------------
# Indicator-specific shapes
# --------------------------------------------------------------------------

def _integrity_index(ind: Indicator, values: dict[str, float | None]) -> float | None:
    """Indicator 6: K6 = 100 - min(100, 100 * (3R + 2D + U) / P_total).

    Inverted inside the formula so that "higher is better" holds everywhere
    and no division-by-zero inversion is needed (Nizom §34).
    """
    problematic = _weighted_sum(values, ind.coefficients)
    if problematic is None:
        return None
    p_total = values.get("P_total")
    if p_total is None:
        return None
    if p_total <= 0:
        raise FormulaError(f"indicator 6: P_total = {p_total}; must be > 0")
    penalty = 100.0 * problematic / p_total
    return 100.0 - min(100.0, penalty)


def _absolute_weighted(ind: Indicator, values: dict[str, float | None]) -> float | None:
    """Indicator 9: raw = 10*A1 + 6*A2 + 3*A3, not normalised by size."""
    return _weighted_sum(values, ind.coefficients)


_SHAPES: dict[int, Callable[[Indicator, dict[str, float | None]], float | None]] = {
    6: _integrity_index,
    8: _absolute_weighted,
}


def _shape_for(ind: Indicator) -> Callable[[Indicator, dict[str, float | None]], float | None]:
    if ind.id in _SHAPES:
        return _SHAPES[ind.id]
    if ind.kind == "ratio_ta":
        return _ratio_ta
    if ind.kind == "share":
        return _share
    if ind.kind == "balanced_share":
        return _balanced_share
    if ind.kind == "criteria_sum":
        return _criteria_sum
    if ind.kind == "absolute":
        return _absolute_weighted
    raise FormulaError(f"indicator {ind.id}: no formula shape for kind {ind.kind!r}")


# --------------------------------------------------------------------------
# Public API
# --------------------------------------------------------------------------

def compute_raw(ind: Indicator, values: dict[str, float | None]) -> float | None:
    """Compute the pre-transform quantity for one indicator."""
    return _shape_for(ind)(ind, values)


def apply_transform(ind: Indicator, raw: float | None) -> float | None:
    """Step (2) of §31 — the §35 log transform, where it applies."""
    if raw is None:
        return None
    if not ind.log_transform:
        return raw
    if raw < 0:
        raise FormulaError(f"indicator {ind.id}: ln(1 + K) needs K >= 0, got {raw}")
    return math.log1p(raw)


def compute_indicator_value(cfg: Config, raw_inputs: RawInputs) -> IndicatorValue:
    """Turn raw counts into a stored IndicatorValue (§31 steps 1-2)."""
    ind = cfg.indicator(raw_inputs.indicator_id)
    raw = compute_raw(ind, raw_inputs.values)
    k = apply_transform(ind, raw)
    note = ""
    if raw is None:
        note = "not measurable: missing inputs " + ", ".join(raw_inputs.missing())
    return IndicatorValue(
        institution=raw_inputs.institution,
        indicator_id=ind.id,
        raw=raw,
        k=k,
        provenance=raw_inputs.provenance,
        note=note,
    )
