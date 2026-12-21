#!/usr/bin/env python3
"""Sensitivity analysis — Nizom v5.1 §44.

    python scripts/sensitivity.py --db out/cycle.duckdb

§44 asks whether the result is a property of the region or a property of our
choices.  It is the one analysis whose purpose is to look for a reason to
distrust the table, so it is written to report what it finds rather than to
produce a reassuring number.

Four variants are specified in config/settings.yaml.  Two of them can be
computed from a frozen store and two cannot, and the distinction is worth
stating rather than quietly dropping:

  * weight perturbation (±20 %) — pure recomputation, done here;
  * indicator redundancy above r = 0.90 — pure recomputation, done here;
  * TA definition variants (1, 2, 3 works per author) — TA is fixed by the
    query sent to OpenAlex, so the variants have to be *collected*, not
    analysed. A frozen snapshot holds one of them and cannot produce the
    others;
  * period shifted by one year — same problem.

That is a finding about §44 itself: half of it belongs in the collection
phase, not the analysis phase, and the text should say so. Until it does, a
cycle that runs this script has completed half of §44 and should not claim
otherwise.

Reads the store, writes a report, changes nothing.
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catrank.config import load_config                            # noqa: E402
from catrank.db import Store                                      # noqa: E402
from catrank.pipeline import run_cycle                            # noqa: E402

sys.path.insert(0, str(ROOT / "scripts"))
from run_cycle import load_institutions                           # noqa: E402


# ---------------------------------------------------------------------------
# Rank helpers — no scipy dependency, so a third party reproducing this needs
# nothing beyond the standard library (§29).
# ---------------------------------------------------------------------------

def ranks(values: dict[str, float]) -> dict[str, int]:
    """Dense competition ranks, 1 = highest score."""
    order = sorted(values, key=lambda k: -values[k])
    return {k: i for i, k in enumerate(order, 1)}


def spearman(a: list[float], b: list[float]) -> float:
    """Rank correlation. Returns 0.0 when either side is constant."""
    n = len(a)
    if n < 3:
        return 0.0
    ra = _rank_vector(a)
    rb = _rank_vector(b)
    ma, mb = statistics.mean(ra), statistics.mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    da = sum((x - ma) ** 2 for x in ra)
    db = sum((y - mb) ** 2 for y in rb)
    if da <= 0 or db <= 0:
        return 0.0
    return num / (da * db) ** 0.5


def _rank_vector(values: list[float]) -> list[float]:
    """Average ranks, so ties do not distort the correlation."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    out = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        shared = (i + j) / 2 + 1
        for k in range(i, j + 1):
            out[order[k]] = shared
        i = j + 1
    return out


def quartiles(totals: dict[str, float]) -> dict[str, int]:
    order = sorted(totals, key=lambda k: -totals[k])
    n = len(order)
    return {k: min(4, i * 4 // n + 1) for i, k in enumerate(order)}


# ---------------------------------------------------------------------------
# A. Weight perturbation
# ---------------------------------------------------------------------------

def perturb_weights(result, *, pct: float, draws: int, seed: int) -> dict:
    """Redraw every indicator weight within ±pct and rescore.

    The scores are recomputed from the stored per-indicator scores rather than
    by rerunning the pipeline, because §37's redistribution is what is being
    tested: the question is whether the *particular* weights the Nizom fixed
    are load-bearing, not whether the arithmetic is deterministic.
    """
    base_total = {s.institution: s.total for s in result.scores}
    base_rank = ranks(base_total)
    base_q = quartiles(base_total)
    weights = dict(result.weighting.indicator_weights)
    total_weight = sum(weights.values())

    rng = random.Random(seed)
    rank_shift: list[float] = []
    max_shift = 0
    worst: tuple[str, int] | None = None
    q_changed = 0
    q_seen = 0
    top10_churn: list[int] = []

    base_top10 = {k for k, r in base_rank.items() if r <= 10}

    for _ in range(draws):
        drawn = {i: w * rng.uniform(1 - pct / 100, 1 + pct / 100)
                 for i, w in weights.items()}
        scale = total_weight / sum(drawn.values())
        drawn = {i: w * scale for i, w in drawn.items()}

        totals = {}
        for s in result.scores:
            totals[s.institution] = sum(
                # I_t was computed at the stored weight; rescale it to the
                # drawn one. §34 caps the indicator at Bm, and rescaling a
                # capped value keeps it capped, so the cap is preserved.
                (s.indicator_scores.get(i, 0.0) / w) * drawn[i] if w else 0.0
                for i, w in s.effective_weights.items() if w
            )
        r = ranks(totals)
        q = quartiles(totals)
        for inst, before in base_rank.items():
            shift = abs(r[inst] - before)
            rank_shift.append(shift)
            if shift > max_shift:
                max_shift, worst = shift, (inst, shift)
            q_seen += 1
            if q[inst] != base_q[inst]:
                q_changed += 1
        top10_churn.append(len({k for k, rr in r.items() if rr <= 10} - base_top10))

    return {
        "draws": draws,
        "perturbation_pct": pct,
        "mean_rank_shift": statistics.mean(rank_shift),
        "median_rank_shift": statistics.median(rank_shift),
        "p95_rank_shift": sorted(rank_shift)[int(0.95 * len(rank_shift))],
        "max_rank_shift": max_shift,
        "worst": worst,
        "quartile_change_share": q_changed / q_seen if q_seen else 0.0,
        "mean_top10_churn": statistics.mean(top10_churn),
    }


# ---------------------------------------------------------------------------
# B. Indicator redundancy
# ---------------------------------------------------------------------------

def redundancy(result, threshold: float) -> list[tuple[int, int, float]]:
    """Pairs of active indicators whose K values move together.

    Two indicators correlating above the threshold are, for ranking purposes,
    one indicator counted twice — and the pair carries twice the weight the
    Nizom intended for the thing they both measure.
    """
    active = result.active_indicators
    series: dict[int, dict[str, float]] = {i: {} for i in active}
    for ror, per_ind in result.values.items():
        for ind in active:
            v = per_ind.get(ind)
            if v is not None and v.k is not None:
                series[ind][ror] = v.k

    out = []
    for a_i in range(len(active)):
        for b_i in range(a_i + 1, len(active)):
            a, b = active[a_i], active[b_i]
            shared = sorted(set(series[a]) & set(series[b]))
            if len(shared) < 10:
                continue
            r = spearman([series[a][k] for k in shared],
                         [series[b][k] for k in shared])
            if abs(r) >= threshold:
                out.append((a, b, r))
    return sorted(out, key=lambda t: -abs(t[2]))


# ---------------------------------------------------------------------------
# C. Leave one indicator out
# ---------------------------------------------------------------------------

def leave_one_out(result) -> list[dict]:
    """How much of the ranking does each indicator actually decide?

    An indicator whose removal changes nothing is carrying weight without
    carrying information; one whose removal reshuffles the table is deciding
    the index on its own. Both are worth knowing before publication, and
    neither is visible in the score.
    """
    base_total = {s.institution: s.total for s in result.scores}
    base_rank = ranks(base_total)
    base_q = quartiles(base_total)
    weights = dict(result.weighting.indicator_weights)
    total_weight = sum(weights.values())

    out = []
    for dropped in result.active_indicators:
        remaining = {i: w for i, w in weights.items() if i != dropped}
        if not remaining or sum(remaining.values()) <= 0:
            continue
        scale = total_weight / sum(remaining.values())
        totals = {}
        for s in result.scores:
            totals[s.institution] = sum(
                (s.indicator_scores.get(i, 0.0) / w) * (w * scale)
                for i, w in s.effective_weights.items()
                if w and i != dropped
            )
        r = ranks(totals)
        shifts = [abs(r[k] - base_rank[k]) for k in base_rank]
        q = quartiles(totals)
        out.append({
            "indicator": dropped,
            "weight": round(weights[dropped], 2),
            "mean_rank_shift": statistics.mean(shifts),
            "max_rank_shift": max(shifts),
            "quartile_changes": sum(1 for k in base_q if q[k] != base_q[k]),
            "spearman_with_base": spearman(
                [base_total[k] for k in sorted(base_total)],
                [totals[k] for k in sorted(totals)]),
        })
    return sorted(out, key=lambda d: -d["mean_rank_shift"])


# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, default=ROOT / "out" / "cycle.duckdb")
    ap.add_argument("--outdir", type=Path, default=ROOT / "out")
    ap.add_argument("--draws", type=int, default=500)
    ap.add_argument("--seed", type=int, default=20260812)
    ap.add_argument("--iterations", type=int, default=400,
                    help="Monte Carlo iterations for the base cycle")
    args = ap.parse_args()

    cfg = load_config()
    cycle_id = str(cfg.s("cycle", "id"))
    pct = float(cfg.s("sensitivity", "weight_perturbation_pct", default=20))
    thr = float(cfg.s("sensitivity", "correlation_flag_threshold", default=0.90))
    args.outdir.mkdir(parents=True, exist_ok=True)

    with Store(args.db, actor="sensitivity") as store:
        institutions = load_institutions(store, cycle_id)
        raw = store.latest_raw(cycle_id)

    result = run_cycle(cfg, institutions, raw,
                       monte_carlo_iterations=args.iterations)
    scored = len(result.scores)
    print(f"Sensitivity analysis (§44) — {scored} scored participants, "
          f"{len(result.active_indicators)} active indicators")

    # ---- A ---------------------------------------------------------------
    print(f"\nA. WEIGHT PERTURBATION  (±{pct:g} %, {args.draws} draws)")
    a = perturb_weights(result, pct=pct, draws=args.draws, seed=args.seed)
    print(f"  mean rank shift        {a['mean_rank_shift']:.2f} places")
    print(f"  median rank shift      {a['median_rank_shift']:.2f}")
    print(f"  95th percentile        {a['p95_rank_shift']:.0f}")
    print(f"  worst single shift     {a['max_rank_shift']}")
    print(f"  quartile changed in    {a['quartile_change_share']:.1%} of cases")
    print(f"  mean churn in the top 10  {a['mean_top10_churn']:.2f} institutions")
    if a["quartile_change_share"] > 0.10:
        print("  WARNING — more than one in ten quartile assignments depends "
              "on the exact weights. The quartiles are not robust to the "
              "Nizom's own tolerance, and §44 exists to surface this.")
    else:
        print("  Quartiles hold under the Nizom's own ±"
              f"{pct:g} % tolerance.")

    # ---- B ---------------------------------------------------------------
    print(f"\nB. INDICATOR REDUNDANCY  (|Spearman| >= {thr})")
    pairs = redundancy(result, thr)
    if not pairs:
        print("  No pair of active indicators reaches the threshold.")
    for x, y, r in pairs:
        print(f"  indicator {x:>2} and {y:>2}:  r = {r:+.3f}   "
              f"combined weight {result.weighting.weight_of(x) + result.weighting.weight_of(y):.1f}")
        print("     These rank the league almost identically. Whatever they "
              "measure is counted twice, at twice the intended weight.")

    # ---- C ---------------------------------------------------------------
    print("\nC. LEAVE ONE INDICATOR OUT")
    print(f"  {'ind':>4} {'weight':>7} {'mean shift':>11} {'max':>5} "
          f"{'quartile moves':>15} {'rho':>7}")
    loo = leave_one_out(result)
    for row in loo:
        print(f"  {row['indicator']:>4} {row['weight']:>7.2f} "
              f"{row['mean_rank_shift']:>11.2f} {row['max_rank_shift']:>5} "
              f"{row['quartile_changes']:>15} {row['spearman_with_base']:>7.3f}")
    if loo:
        top = loo[0]
        print(f"  Indicator {top['indicator']} moves the table most: removing "
              f"it shifts the average university {top['mean_rank_shift']:.1f} "
              f"places.")
        idle = [r for r in loo if r["mean_rank_shift"] < 0.5]
        if idle:
            print(f"  Carrying weight without moving the ranking: "
                  f"{', '.join(str(r['indicator']) for r in idle)}. Worth "
                  f"asking what they add that the others do not.")

    # ---- what this run did not do ---------------------------------------
    print("\nNOT COMPUTED FROM THIS SNAPSHOT")
    print("  TA variants (1, 2, 3 works per author) and the one-year period "
          "shift are fixed by the query sent to the source, so they must be "
          "collected as separate passes. A frozen store holds one variant and "
          "cannot produce the others.")
    print("  §44 therefore is half a collection-phase requirement and half an "
          "analysis-phase one. This run completed the analysis half; the "
          "cycle should not report §44 as satisfied until the other two "
          "variants have been collected.")

    path = args.outdir / f"{cycle_id}_sensitivity.json"
    path.write_text(json.dumps({
        "cycle": cycle_id,
        "scored": scored,
        "active_indicators": result.active_indicators,
        "weight_perturbation": a,
        "redundant_pairs": [{"a": x, "b": y, "spearman": r} for x, y, r in pairs],
        "leave_one_out": loo,
        "not_computed": ["ta_variants", "period_shift"],
    }, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(f"\nwrote {path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
