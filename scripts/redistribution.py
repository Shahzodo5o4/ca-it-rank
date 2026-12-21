#!/usr/bin/env python3
"""What the weight redistribution rule costs — Nizom v5.1 §37, §42, §44.

    python scripts/redistribution.py

Four indicators cannot activate in the zero cycle, and each has a documented
reason in ``data/confirmed_zeros.csv``:

    4  prestigious IT conferences   7 pts   no CORE A* venue exists in the region
    7  research software            6 pts   no open register links a repo to a university
    8  patents                      7 pts   the region files ~1 PCT application a year
    9  student competitions         7 pts   4 universities have ICPC results, §36 needs 5

That is 27 of 100 designed points. §37 redistributes them and the published
weights still sum to 100, so nothing in the output looks wrong — which is the
problem. A reader sees a complete index; what they are actually being shown is
73 points of measurement stretched over a 100-point scale, with pillar III
gone and every surviving point worth 16.28% more than the Nizom designed.

§37 does not say *how* the weight moves, and the choice is not neutral:

  A  proportional across the whole league — every surviving indicator grows by
     the same factor, so a dead indicator's weight leaves its pillar
  B  within the pillar first — indicator 4's seven points stay inside pillar I
     and are shared by indicators 1-3; only a pillar with no surviving
     indicator at all spills over (this is what the code implements today)

B is the more faithful reading: indicator 4 measures IT research, so its weight
belongs to the other IT research indicators, not to international
collaboration. But it was never put to the Committee, and it is not free — the
script measures what it costs in places and in quartiles, because quartiles are
what §42 publishes.

Nothing is written to the store. This reads the frozen results and reweights
them; it does not recompute any indicator.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catrank.config import load_config                                # noqa: E402

DEAD_REASON = {
    4: "no CORE A* venue exists in the region (measured zero)",
    7: "no open register links a repository to a university (§28)",
    8: "the region files about one PCT application a year (WIPO)",
    9: "4 universities have ICPC results, §36 requires 5 (NERC)",
}


def quartile(rank: int, n: int) -> int:
    return min(4, (rank - 1) * 4 // n + 1)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", type=Path,
                    default=ROOT / "out" / "cycle-0_results.json")
    ap.add_argument("--out", type=Path,
                    default=ROOT / "out" / "cycle-0_redistribution.json")
    args = ap.parse_args()

    cfg = load_config()
    nominal = {i.id: float(i.max_score) for i in cfg.indicators}
    results = json.loads(args.results.read_text(encoding="utf-8"))

    weights_b = {int(k): float(v)
                 for k, v in results["weights"]["indicators"].items()}
    active = sorted(weights_b)
    dead = sorted(set(nominal) - set(active))

    designed = sum(nominal.values())
    surviving = sum(nominal[i] for i in active)
    weights_a = {i: nominal[i] * designed / surviving for i in active}

    print(f"designed {designed:.0f} points, "
          f"{designed - surviving:.0f} of them on indicators that cannot "
          f"activate, {surviving:.0f} measuring")
    for i in dead:
        print(f"  {i:>2}  {nominal[i]:>4.0f} pts  {DEAD_REASON.get(i, '—')}")
    print(f"\nevery surviving point is carrying "
          f"{designed / surviving:.4f}x its designed weight\n")

    print(f"{'ind':>4} {'designed':>9} {'A: league-wide':>15} "
          f"{'B: pillar first':>16} {'B - A':>7}")
    for i in active:
        print(f"{i:>4} {nominal[i]:>9.0f} {weights_a[i]:>15.2f} "
              f"{weights_b[i]:>16.2f} {weights_b[i] - weights_a[i]:>+7.2f}")
    print(f"{'sum':>4} {surviving:>9.0f} {sum(weights_a.values()):>15.2f} "
          f"{sum(weights_b.values()):>16.2f}")

    # --- what the choice costs in places ----------------------------------
    rows = []
    for row in results["results"]:
        scored = {int(k): float(v) for k, v in row["indicators"].items()}
        # The stored score is already weight x normalised value, so dividing
        # by the weight recovers the value and lets it be reweighted. An
        # indicator with zero weight contributes nothing either way.
        unit = {i: (scored.get(i, 0.0) / weights_b[i] if weights_b[i] else 0.0)
                for i in active}
        rows.append({
            "ror_id": row["ror_id"], "name": row["name"],
            "total_b": float(row["total"]),
            "total_a": sum(unit[i] * weights_a[i] for i in active),
        })

    n = len(rows)
    rank_b = {r["ror_id"]: k for k, r in
              enumerate(sorted(rows, key=lambda r: -r["total_b"]), 1)}
    rank_a = {r["ror_id"]: k for k, r in
              enumerate(sorted(rows, key=lambda r: -r["total_a"]), 1)}
    shifts = {i: rank_a[i] - rank_b[i] for i in rank_b}
    moved = [r for r in rows
             if quartile(rank_a[r["ror_id"]], n) != quartile(rank_b[r["ror_id"]], n)]

    sizes = [abs(v) for v in shifts.values()]
    print(f"\nleague of {n}. Choosing A instead of B moves the table:")
    print(f"  mean {statistics.mean(sizes):.2f} places, "
          f"median {statistics.median(sizes):.0f}, largest {max(sizes)}")
    print(f"  unchanged: {sum(1 for s in sizes if s == 0)}   "
          f"moved more than five: {sum(1 for s in sizes if s > 5)}")
    print(f"  crossing a quartile boundary: {len(moved)} — and the quartile is "
          f"what §42 publishes")
    print("\n  largest movements:")
    for ror in sorted(shifts, key=lambda k: -abs(shifts[k]))[:10]:
        name = next(r["name"] for r in rows if r["ror_id"] == ror)
        print(f"    {rank_b[ror]:>4} -> {rank_a[ror]:>4} "
              f"({shifts[ror]:+3d})  {name[:48]}")

    args.out.write_text(json.dumps({
        "designed_total": designed,
        "surviving_total": surviving,
        "multiplier": designed / surviving,
        "inactive": {str(i): {"points": nominal[i],
                              "reason": DEAD_REASON.get(i, "")} for i in dead},
        "weights_league_wide": {str(i): weights_a[i] for i in active},
        "weights_pillar_first": {str(i): weights_b[i] for i in active},
        "rank_shift": {"mean": statistics.mean(sizes),
                       "median": statistics.median(sizes),
                       "max": max(sizes),
                       "quartile_changes": len(moved)},
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nwrote {args.out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
