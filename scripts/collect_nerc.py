#!/usr/bin/env python3
"""ICPC results for indicator 9, from NERC's published standings — §10, §36.

    python scripts/collect_nerc.py
    python scripts/collect_nerc.py --write     # update data/student_competitions.csv

What this answers
-----------------
Indicator 9 is worth 7 points and has been carrying none, because nobody had
established whether the region has ICPC results at all. §36 will not let the
indicator activate unless at least five universities have A1 + A2 > 0, and
"we don't know" is not a finding — it is a gap in our own collection that was
being redistributed onto other indicators in silence (§37).

So the question is settled here from a source a third party can re-read:

  A1  teams that competed in the ICPC World Finals
      -> nerc.itmo.ru/archive/finalists.html, one table per season
  A2  a medal or a top-10 finish in the regional final
      -> nerc.itmo.ru/archive/{year}/standings.html, ranks and award codes

The script prints the whole medal table for every year in the window, not just
the Central Asian rows. A finding of "no medals" is only checkable if the
reader can see who did win them.

A2 and the wording of Appendix 3
--------------------------------
Appendix 3 says "ICPC **Asia** regional". None of the four countries competes
in an Asia regional; ICPC places them in Northern Eurasia. Until the Committee
says which contest it meant, this script measures the closest reading — the
Northern Eurasia Finals, the regional final those universities actually enter
— and reports it as a reading, not as the rule.

Nothing is written to the store. The output is CSV rows for
``data/student_competitions.csv``, which §22 then governs: each row carries the
evidence URL it came from, and the secretariat confirms it by opening that URL.
"""

from __future__ import annotations

import argparse
import collections
import csv
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catrank.config import load_config                                # noqa: E402
from catrank.connectors.nerc import (                                 # noqa: E402
    FINALISTS_URL, STANDINGS_URL, SourceChanged, TOP_N,
    fetch, parse_finalists, parse_standings,
)

CROSSWALK = ROOT / "data" / "nerc_universities.csv"
DECLARED = ROOT / "data" / "student_competitions.csv"
DECLARED_FIELDS = ["ror_id", "tier", "year", "team", "evidence_url",
                   "confirmed_on", "ctftime_team_id", "note"]


OUT_OF_SCOPE = "--"


def load_crosswalk(path: Path
                   ) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    """Three states, and the difference between them decides whether we may
    write a zero.

    * **resolved** — the name maps to a ROR id.
    * **unresolved** — a Central Asian institution we could not identify. Our
      gap. A result under such a name is not measurable, so no zero may be
      written for the league until it is settled.
    * **out of scope** (country ``--``) — a Russian, Georgian, Armenian or
      Azerbaijani university, or a branch campus of a foreign parent. Not our
      gap and not a covered institution; it simply does not participate.

    Collapsing the last two was itself a bug: "Moscow SU" placed 9th at NEF
    2021 and blocked the collector as an unidentified Central Asian team.
    """
    resolved: dict[str, str] = {}
    unresolved: dict[str, str] = {}
    foreign: dict[str, str] = {}
    text = "\n".join(line for line in path.read_text(encoding="utf-8").splitlines()
                     if not line.lstrip().startswith("#"))
    for row in csv.DictReader(text.splitlines()):
        name = (row.get("nerc_name") or "").strip()
        if not name:
            continue
        ror = (row.get("ror_id") or "").strip()
        note = (row.get("note") or "").strip()
        if ror:
            resolved[name] = ror
        elif (row.get("country") or "").strip() == OUT_OF_SCOPE:
            foreign[name] = note
        else:
            unresolved[name] = note
    return resolved, unresolved, foreign


STOPWORDS = {"university", "universiteti", "state", "national", "institute",
             "named", "after", "of", "the", "and", "davlat", "universitet",
             "academy", "technical", "research", "branch"}


def _words(text: str) -> set[str]:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    return {w for w in cleaned.split() if w not in STOPWORDS and len(w) > 2}


def audit_unclassified(names: set[str], known: set[str], db: Path) -> list[str]:
    """Names the crosswalk has never seen that could be a covered university.

    A crosswalk is matched by exact string, so a second spelling is invisible:
    the page writes "IITU" in the standings and "International IT University"
    on the finalists page, the two share no word, and a university with four
    World Finals appearances was reported as having none. That is a silent
    subtraction from a rewarding indicator, and §36's quorum turned on it.

    So every unclassified name is checked for a shared significant word with
    a covered-country institution and reported for a human to settle. The test
    is deliberately loose — it produces false positives like "Moscow SU"
    against the Dushanbe branch of Moscow State University — because the cost
    of a name to check is a minute and the cost of a name missed is a wrong
    published finding.
    """
    try:
        import duckdb
    except ImportError:                                           # pragma: no cover
        return []
    if not db.exists():
        return []
    con = duckdb.connect(str(db), read_only=True)
    rows = con.execute(
        "SELECT name FROM institutions WHERE country IN ('UZ','KZ','KG','TJ')"
    ).fetchall()
    con.close()
    covered = [_words(r[0]) for r in rows]
    out = []
    for name in sorted(names - known):
        w = _words(name)
        if w and any(w & c for c in covered):
            out.append(name)
    return out


# Appendix 3's A2 as written, and the wider readings the Committee could adopt.
# Kept here rather than in the connector because they are candidate rules, not
# the rule.
A2_READINGS = [
    ("a medal or top-10 (as written)", lambda t: t.medal or t.rank <= TOP_N),
    ("a medal or top-25", lambda t: t.medal or t.rank <= 25),
    ("a medal or top-50", lambda t: t.medal or t.rank <= 50),
    ("a medal or top-100", lambda t: t.medal or t.rank <= 100),
    ("entering the regional final at all", lambda t: True),
]


def league_participants(db: Path) -> set[str]:
    """The institutions §36 actually measures — scored participants only."""
    try:
        import duckdb
    except ImportError:                                           # pragma: no cover
        return set()
    if not db.exists():
        return set()
    con = duckdb.connect(str(db), read_only=True)
    rows = con.execute(
        "SELECT ror_id FROM institutions WHERE status = 'participant'").fetchall()
    con.close()
    return {r[0] for r in rows}


def discrimination(league: set[str], a1: dict[str, int],
                   a2: dict[str, int]) -> tuple[float, int]:
    """§36 c): the share of K9 values that are not the most common one.

    K9 = ln(1 + 10*A1 + 6*A2). If most of the league has no result the value
    is zero for most of the league, and an indicator that gives the same
    number to eighty universities cannot rank them.
    """
    values = [math.log(1 + 10 * a1.get(r, 0) + 6 * a2.get(r, 0))
              for r in sorted(league)]
    if not values:
        return 0.0, 0
    largest = collections.Counter(values).most_common(1)[0][1]
    return 1.0 - largest / len(values), sum(1 for v in values if v > 0)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cache", type=Path, default=ROOT / "cache" / "nerc")
    ap.add_argument("--write", action="store_true",
                    help="rewrite the ICPC rows of data/student_competitions.csv")
    ap.add_argument("--confirmed-on", default="",
                    help="§22 confirmation date to stamp on written rows "
                         "(without it the rows are inert claims)")
    args = ap.parse_args()

    cfg = load_config()
    year_from = int(cfg.s("cycle", "publication_period", "from"))
    year_to = int(cfg.s("cycle", "publication_period", "to"))
    resolved, unresolved, foreign = load_crosswalk(CROSSWALK)

    print(f"NERC — Northern Eurasia, {year_from}-{year_to}")
    print(f"crosswalk: {len(resolved)} resolved, {len(unresolved)} Central "
          f"Asian names still unresolved, {len(foreign)} outside the covered "
          f"countries\n")

    rows: list[dict[str, str]] = []
    seen: set[str] = set()

    # ---- A1: World Finals -------------------------------------------------
    print("A1 — ICPC World Finals participants from the region")
    html, digest = fetch(FINALISTS_URL, args.cache)
    finalists = parse_finalists(html)
    if len(finalists) < 100:
        print(f"  finalists page parsed to {len(finalists)} rows — too few; "
              f"the markup has changed", file=sys.stderr)
        return 2
    print(f"  source sha256 {digest[:16]}…, {len(finalists)} finalist rows\n")

    a1: dict[str, list[tuple[int, str]]] = defaultdict(list)
    for f in finalists:
        if not (year_from <= f.year <= year_to):
            continue
        seen.add(f.university)
        ror = resolved.get(f.university)
        if ror is None:
            continue
        a1[ror].append((f.year, f.university))
        rows.append({
            "ror_id": ror, "tier": "icpc_world_finals", "year": str(f.year),
            "team": f"{f.university} ({f.season} season)",
            "evidence_url": FINALISTS_URL,
            "confirmed_on": args.confirmed_on,
            "ctftime_team_id": "",
            "note": f"NERC World Finalists page, season {f.season}"
                    + (f", final rank {f.rank}" if f.rank else ""),
        })
        print(f"  {f.season}  {f.university:<44} rank {f.rank or '—'}")
    print(f"\n  {len(rows)} team-years, {len(a1)} distinct universities\n")

    # ---- A2: medal or top-10 at the regional final ------------------------
    print(f"A2 — medal or top-{TOP_N} at the Northern Eurasia Finals")
    a2: set[str] = set()
    a1_counts: dict[str, int] = {k: len(v) for k, v in a1.items()}
    standings: dict[int, list] = {}
    missed: list[str] = []
    for year in range(year_from, year_to + 1):
        url = STANDINGS_URL.format(year=year)
        try:
            html, digest = fetch(url, args.cache)
            teams = parse_standings(html, year=year)
        except SourceChanged as exc:
            print(f"  {year}: {exc}", file=sys.stderr)
            return 2
        seen.update(t.prefix for t in teams)
        standings[year] = teams
        winners = [t for t in teams if t.qualifies_a2]
        print(f"\n  NEF {year} — {len(teams)} teams, sha256 {digest[:16]}…")
        for t in winners:
            ror = resolved.get(t.prefix)
            mark = ""
            if ror:
                a2.add(ror)
                mark = "  <- covered university"
                rows.append({
                    "ror_id": ror, "tier": "icpc_regional", "year": str(year),
                    "team": t.team, "evidence_url": url,
                    "confirmed_on": args.confirmed_on, "ctftime_team_id": "",
                    "note": f"NEF {year}, rank {t.rank}, award {t.award or '—'}",
                })
            elif t.prefix in unresolved:
                mark = "  <- CENTRAL ASIAN, ROR UNRESOLVED — must be fixed"
                missed.append(f"{year} rank {t.rank}: {t.prefix}")
            print(f"    {t.rank:>3}  {t.award or '--':<3} {t.prefix:<28}{mark}")

        best = min((t for t in teams if t.prefix in resolved or t.prefix in unresolved),
                   key=lambda t: t.rank, default=None)
        if best is not None:
            print(f"    best Central Asian placing: {best.rank} — {best.prefix} "
                  f"({best.award or 'no award'})")

    if missed:
        print("\n  UNRESOLVED qualifying teams — indicator 9 rewards, so these "
              "cannot be left at zero:", file=sys.stderr)
        for line in missed:
            print(f"    {line}", file=sys.stderr)

    # ---- §36's quorum -----------------------------------------------------
    quorum = a1.keys() | a2
    need = int(cfg.indicator(9).extra_activation.get(
        "min_universities_with_positive", 5))
    # §36 tests the league, not the region. A university with results that
    # fails the §15 thresholds is not scored and cannot count towards the
    # quorum — Astana IT University has four World Finals appearances and
    # TA = 0, so it is the region's strongest competitive-programming school
    # and invisible to the condition that is about competitive programming.
    league = league_participants(ROOT / "out" / "cycle.duckdb")
    in_league = {r for r in quorum if r in league} if league else quorum

    print(f"\n§36 extra condition — at least {need} universities with "
          f"A1 + A2 > 0")
    print(f"  A1: {len(a1)}   A2: {len(a2)}   union: {len(quorum)} across the "
          f"region, {len(in_league)} inside the scored league")
    for ror in sorted(quorum):
        name = next((k for k, v in resolved.items() if v == ror), ror)
        where = "scored" if ror in league else "NOT SCORED (§15)"
        print(f"    {ror}  {name:<44} {where}")
    if len(in_league) >= need:
        print("  -> met; indicator 9 can activate if §36 a), b), c) and d) "
              "also hold.")
    else:
        print(f"  -> NOT met: {len(in_league)} of {need}.")

    # §36 c) is the binding constraint, and it is the one a change of
    # definition could plausibly fix — so it is measured rather than asserted.
    if league:
        print(f"\n§36 c) — how far any widening of A2 could get "
              f"(league of {len(league)}, minimum 50% distinct)")
        print(f"    {'A2 read as':<34} {'universities':>12} {'distinct':>9}")
        for label, rule in A2_READINGS:
            counts = collections.Counter()
            for teams in standings.values():
                for t in teams:
                    if rule(t) and t.prefix in resolved:
                        counts[resolved[t.prefix]] += 1
            share, nonzero = discrimination(league, a1_counts, counts)
            print(f"    {label:<34} {nonzero:>12} {share:>8.1%}")
        print("    Widening A2 raises the count but not enough: most of the "
              "league has never entered the contest at all, so the indicator "
              "cannot separate them however generously a result is defined.")

    unclassified = audit_unclassified(
        seen, set(resolved) | set(unresolved) | set(foreign),
        ROOT / "out" / "cycle.duckdb")
    if unclassified:
        print(f"\nCROSSWALK AUDIT — {len(unclassified)} names the crosswalk has "
              f"never seen that share a word with a covered university.")
        print("  Each must be settled in data/nerc_universities.csv before the "
              "quorum above can be published (§42).")
        for name in unclassified:
            print(f"    {name}")
    else:
        print("\ncrosswalk audit: every name seen is classified")

    if args.write:
        # Only the two ICPC tiers come from NERC. CTFtime rows are collected
        # elsewhere and must survive a refresh, or A3 quietly disappears every
        # time this script runs.
        kept: list[dict[str, str]] = []
        if DECLARED.exists():
            with DECLARED.open(encoding="utf-8-sig", newline="") as fh:
                kept = [r for r in csv.DictReader(fh)
                        if (r.get("tier") or "").strip() not in
                        ("icpc_world_finals", "icpc_regional")]
        rows.extend({k: (r.get(k) or "") for k in DECLARED_FIELDS} for r in kept)
        rows.sort(key=lambda r: (r["ror_id"], r["tier"], r["year"]))
        with DECLARED.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=DECLARED_FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        print(f"\nwrote {len(rows)} rows to {DECLARED.relative_to(ROOT)}")
        if not args.confirmed_on:
            print("  confirmed_on is empty, so every row is an unconfirmed "
                  "claim under §22 and scores nothing until the secretariat "
                  "signs it off.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
