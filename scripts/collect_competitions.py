#!/usr/bin/env python3
"""Write indicator 9 into the store — Nizom v5.1 Appendix 3, §36, §38.

    python scripts/collect_competitions.py --dry-run
    python scripts/collect_competitions.py

Why this exists
---------------
Indicator 9 had no path into the store at all. Nothing read
``data/student_competitions.csv``, so ``run_cycle`` saw no values and
``cycle-0_activation.json`` reported:

    §36 a): only 0.0% of the league has a value, minimum is 70%

That sentence is false, and falsely in the direction that flatters us. It
describes a collection gap. What is actually true is that the region's ICPC
and CTF results have been read in full from open sources, that four scored
universities have them, and that 111 of 115 have none — which is a finding
about Central Asia, not about our reach. §38's whole point is that an
unmeasured gap and a measured zero are different facts, and this script is
what turns one into the other.

What it writes
--------------
For every scored participant, all three inputs, always:

    A1  ICPC World Finals teams        NERC World Finalists page
    A2  medal or top-10 at the final   NERC standings, 2021-2025
    A3  CTFtime global top 500         CTFtime's own per-team rating

A university with no result gets 0, not None, because the sources were read
end to end — every team in five years of standings, every ranked team in the
four countries. That is what makes the zero a measurement.

The safety condition
--------------------
Zero may only be written where the scan was complete. If a name the crosswalk
could not resolve turns out to qualify, the scan was *not* complete for that
university, and writing 0 would take points off a university because of our
own gap. Indicator 9 rewards, so the script refuses to write in that case and
says which name has to be settled first.
"""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catrank.config import load_config                                # noqa: E402
from catrank.connectors.competitions import (                         # noqa: E402
    CtftimeConnector, TIER_INPUT, load_declared_results, verify,
)
from catrank.connectors.nerc import (                                 # noqa: E402
    FINALISTS_URL, STANDINGS_URL, fetch, parse_finalists, parse_standings,
)
from catrank.db import Store                                          # noqa: E402
from catrank.model import LinkageType, Provenance, RawInputs          # noqa: E402

sys.path.insert(0, str(ROOT / "scripts"))
from collect_nerc import CROSSWALK, load_crosswalk                    # noqa: E402

DECLARED = ROOT / "data" / "student_competitions.csv"
INPUTS = ("A1", "A2", "A3")


def nerc_evidence(cache: Path, resolved: dict[str, str],
                  unresolved: dict[str, str], year_from: int, year_to: int
                  ) -> tuple[set[tuple[str, str, int]], list[str]]:
    """What NERC actually shows, plus any unresolved name that qualifies."""
    found: list[tuple[str, str, int]] = []
    blocking: list[str] = []

    html, _ = fetch(FINALISTS_URL, cache)
    for f in parse_finalists(html):
        if year_from <= f.year <= year_to and f.university in resolved:
            found.append((resolved[f.university], "icpc_world_finals", f.year))

    for year in range(year_from, year_to + 1):
        html, _ = fetch(STANDINGS_URL.format(year=year), cache)
        for team in parse_standings(html, year=year):
            if not team.qualifies_a2:
                continue
            if team.prefix in resolved:
                found.append((resolved[team.prefix], "icpc_regional", year))
            elif team.prefix in unresolved:
                blocking.append(f"{year} rank {team.rank}: {team.prefix}")
    return found, blocking


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, default=ROOT / "out" / "cycle.duckdb")
    ap.add_argument("--cycle", default="cycle-0")
    ap.add_argument("--cache", type=Path, default=ROOT / "cache" / "nerc")
    ap.add_argument("--ctftime-cache", type=Path, default=ROOT / "cache" / "ctftime")
    ap.add_argument("--mailto", default="")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = load_config()
    year_from = int(cfg.s("cycle", "publication_period", "from"))
    year_to = int(cfg.s("cycle", "publication_period", "to"))

    declared, problems = load_declared_results(DECLARED, year_from=year_from,
                                               year_to=year_to)
    for line in problems:
        print(f"  {line}", file=sys.stderr)
    print(f"{len(declared)} declared results in {DECLARED.name}")

    resolved, unresolved, _foreign = load_crosswalk(CROSSWALK)
    evidence, blocking = nerc_evidence(args.cache, resolved, unresolved,
                                       year_from, year_to)
    print(f"NERC shows {len(evidence)} qualifying result-years")

    if blocking:
        print("\nREFUSING TO WRITE — these teams qualify under A2 and the "
              "crosswalk cannot say which university they are:", file=sys.stderr)
        for line in blocking:
            print(f"  {line}", file=sys.stderr)
        print("Writing 0 for the league now would take points off a university "
              "because of our own gap (§38). Settle them in "
              "data/nerc_universities.csv first.", file=sys.stderr)
        return 2

    ctftime = CtftimeConnector(args.ctftime_cache, mailto=args.mailto)
    result = verify(declared, ctftime=ctftime, icpc=evidence)
    print(f"  accepted {len(result.accepted)}, rejected {len(result.rejected)}, "
          f"unconfirmed {len(result.unconfirmed)}, "
          f"unverifiable {len(result.unverifiable)}")
    for row, why in result.rejected:
        print(f"    rejected {row.ror_id} {row.tier} {row.year}: {why}")
    for row, why in result.unverifiable:
        print(f"    unverifiable {row.ror_id} {row.tier} {row.year}: {why}")

    # A zero is only a measurement where the source was actually read. If
    # CTFtime could not be reached, A3 is unknown for the whole league and
    # must stay None — writing 0 would turn an outage into a finding about
    # every university at once, which is the one confusion §38 exists to stop.
    # This is not hypothetical: the first run of this script wrote A3 = 0 for
    # all 115 while CTFtime was returning 403.
    a3_readable = ctftime is not None and not ctftime.unreachable
    if not a3_readable:
        print(f"\n  CTFtime unreachable ({ctftime.last_error or 'no error'}); "
              f"A3 will be written as unmeasured, not as zero.", file=sys.stderr)

    zero: dict[str, float | None] = {
        "A1": 0.0, "A2": 0.0, "A3": 0.0 if a3_readable else None}
    counts: dict[str, dict[str, float | None]] = defaultdict(dict(zero).copy)
    for row in result.accepted:
        if row.tier == "ctftime" and row.input_name:
            counts[row.ror_id][row.input_name] = \
                (counts[row.ror_id][row.input_name] or 0.0) + 1.0

    for ror_id, tier, year in evidence:
        input_name = TIER_INPUT.get(tier)
        if input_name:
            counts[ror_id][input_name] = (counts[ror_id][input_name] or 0.0) + 1.0

    prov = Provenance(
        source="nerc+ctftime",
        source_version=f"NEF {year_from}-{year_to}",
        query=f"{FINALISTS_URL}; {STANDINGS_URL.format(year='{year}')}",
        collected_at=date.today(),
        linkage_type=LinkageType.NAME,
        note=("A1 and A2 read from NERC's published standings, A3 from "
              "CTFtime's per-team rating. A zero here is measured, not "
              "missing: every team in five years of regional finals and every "
              "ranked team in the four countries was read (§38)."),
    )

    with Store(args.db, actor="collect-competitions") as store:
        league = [r[0] for r in store.con.execute(
            "SELECT ror_id FROM institutions WHERE cycle_id = ? "
            "AND status = 'participant'", [args.cycle]).fetchall()]
        if not league:
            print(f"no scored participants in {args.cycle}", file=sys.stderr)
            return 2

        scored = sum(1 for r in league if any(counts[r][i] for i in INPUTS))
        unmeasured = [i for i in INPUTS if zero[i] is None]
        print(f"\nleague of {len(league)}; {scored} with a result, "
              f"{len(league) - scored} measured zero"
              + (f"; {','.join(unmeasured)} unmeasured" if unmeasured else ""))
        for ror in sorted(league):
            values = counts[ror]
            if any(values[i] for i in INPUTS):
                shown = " ".join(
                    f"{i}={values[i]:.0f}" if values[i] is not None
                    else f"{i}=unmeasured" for i in INPUTS)
                print(f"    {ror}  {shown}")

        if args.dry_run:
            print("\ndry run: nothing written")
            return 0

        written = 0
        for ror in league:
            written += store.put_raw(args.cycle, RawInputs(
                institution=ror, indicator_id=9,
                values={i: counts[ror][i] for i in INPUTS},
                provenance=prov))
        print(f"\nwrote {written} raw values for indicator 9")
        print("Re-run scripts/run_cycle.py: §36 a) should now read 100% "
              "coverage, and the reason indicator 9 stays off should be c), "
              "not a missing collection.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
