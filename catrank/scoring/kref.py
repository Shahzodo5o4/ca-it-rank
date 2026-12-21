"""Reference value (Kref) — Nizom v5.1 §33.

The rule exists so that one outlier cannot depress everyone else's score:
Kref is *not* the maximum.

  a) league size >= 20  ->  95th percentile, linear interpolation
  b) league size <  20  ->  arithmetic mean of the three highest values
  c) league size <   6  ->  indicator not activated, league merged (§36 d)
  d) "Developing participant" and opted-out institutions never contribute

Only (a) and (b) live here; (c) is enforced in activation.py, and (d) is
enforced upstream by passing in scored participants only.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class KrefResult:
    value: float | None
    method: str            # "p95" | "top3_mean" | "insufficient"
    n: int
    detail: str = ""


def percentile_linear(sorted_values: list[float], pct: float) -> float:
    """Linear-interpolation percentile, matching NumPy's default ('linear').

    Implemented explicitly rather than delegated so the published methodology
    is readable without reference to a library version (Nizom §29, §43).
    """
    if not sorted_values:
        raise ValueError("percentile of an empty sequence")
    if len(sorted_values) == 1:
        return sorted_values[0]
    rank = (pct / 100.0) * (len(sorted_values) - 1)
    lower = int(rank)
    upper = min(lower + 1, len(sorted_values) - 1)
    frac = rank - lower
    return sorted_values[lower] + frac * (sorted_values[upper] - sorted_values[lower])


def compute_kref(
    values: list[float],
    *,
    percentile: float = 95.0,
    min_for_percentile: int = 20,
    top_n: int = 3,
    min_league_size: int = 6,
) -> KrefResult:
    """Compute Kref for one indicator from the scored league's K values.

    ``values`` must already exclude non-measurable entries and non-scored
    institutions (§33 d).
    """
    n = len(values)

    if n < min_league_size:
        return KrefResult(
            value=None,
            method="insufficient",
            n=n,
            detail=(
                f"league has {n} measured values, below the §33 c) minimum of "
                f"{min_league_size}; indicator is not activated"
            ),
        )

    ordered = sorted(values)

    if n >= min_for_percentile:
        return KrefResult(
            value=percentile_linear(ordered, percentile),
            method="p95" if percentile == 95.0 else f"p{percentile:g}",
            n=n,
            detail=f"{percentile:g}th percentile of {n} values, linear interpolation (§33 a)",
        )

    top = ordered[-top_n:] if n >= top_n else ordered
    return KrefResult(
        value=sum(top) / len(top),
        method=f"top{len(top)}_mean",
        n=n,
        detail=(
            f"league has {n} values (< {min_for_percentile}); Kref is the mean of "
            f"the {len(top)} highest values (§33 b)"
        ),
    )
