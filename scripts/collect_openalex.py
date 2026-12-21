#!/usr/bin/env python3
"""Collect one cycle's OpenAlex data — Nizom v5.1 Appendix 4.

Run this on a machine with internet access.  It fetches from OpenAlex only
(CC0, no authentication, no subscription) and writes everything it reads into
``cache/``, so the run is repeatable and the cache can travel with the open
data package (§43).

    # full run over the four covered countries
    python scripts/collect_openalex.py --mailto you@example.uz

    # quick smoke test
    python scripts/collect_openalex.py --mailto you@example.uz \
        --countries UZ --limit 3 --no-self-citations

    # with journal quartiles for indicator 1 (P3-P6)
    #   download once from scimagojr.com/journalrank.php?out=xls&year=2025
    python scripts/collect_openalex.py --mailto you@example.uz \
        --scimago data/scimagojr_2025.csv

Timing: expect 1-3 hours for the full region on a first run.  The
self-citation pass roughly doubles it, because it reads every work of every
institution across all fields.  Everything is cached, so an interrupted run
resumes cheaply.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catrank import __version__                                    # noqa: E402
from catrank.config import load_config                             # noqa: E402
from catrank.connectors.openalex import (                          # noqa: E402
    ITScope, OpenAlexConnector, to_institution, to_raw_inputs,
)
from catrank.connectors.base import QuotaExhausted, SourceError     # noqa: E402
from catrank.connectors.branches import (                          # noqa: E402
    build_groups, load_closure_years,
)
from catrank.connectors.ror import RorConnector, parse_record       # noqa: E402
from catrank.connectors.conferences import (                        # noqa: E402
    empty_ranking, load_core_by_year, single_edition,
)
from catrank.connectors.integrity import IntegrityRegisters        # noqa: E402
from catrank.connectors.scimago import (                            # noqa: E402
    empty_table, load_scimago, load_scimago_by_year, single_year,
)
from catrank.db import Store                                       # noqa: E402
from catrank.model import Status                                   # noqa: E402

DEFAULT_SUBFIELDS = ROOT.parent / "openalex_probe" / "results" / "it_subfields.json"


BRANCH_WORDS = re.compile(r"\bbranch\b|filial|фили", re.IGNORECASE)


def make_ror_country(connector) -> "callable":
    """``ror_id -> country code``, asked once per organisation and remembered.

    Only consulted when OpenAlex has left ``country_code`` null, which is rare
    enough that this adds a handful of requests to a run, and decisive enough
    that without it the Kostanay regional university — 439 publications, plainly
    in Kazakhstan — is screened out as foreign.
    """
    cache: dict[str, str] = {}

    def country_of(ror_url: str | None) -> str:
        if not ror_url:
            return ""
        ror_id = str(ror_url).rsplit("/", 1)[-1]
        if ror_id in cache:
            return cache[ror_id]
        try:
            record = connector.fetch(ror_id)
        except SourceError:
            record = None
        cache[ror_id] = record.country_code if record else ""
        return cache[ror_id]

    return country_of


def read_included_rors(path: Path, *, include_branches: bool
                       ) -> tuple[list[str], list[str]]:
    """ROR ids to admit explicitly. Accepts a plain list or the audit JSON.

    Branches are held back unless asked for. §18 measures a branch inside its
    parent, so admitting one as a university in its own right counts the same
    publications twice — and the population audit found three of them among
    the organisations discovery had missed, together carrying nearly a
    thousand works. "Fix the omission" and "add every row we found" are not
    the same instruction.
    """
    text = Path(path).read_text(encoding="utf-8-sig").strip()
    branches: list[str] = []
    wanted: list[str] = []

    if text.startswith("{"):
        payload = json.loads(text)
        seen: set[str] = set()
        for entry in payload.get("missing", []):
            ror_id = str(entry.get("ror_id", "")).strip()
            if not ror_id or ror_id in seen:
                continue
            seen.add(ror_id)
            name = str(entry.get("name", ""))
            if BRANCH_WORDS.search(name) and not include_branches:
                branches.append(f"{ror_id}  {name[:56]}")
                continue
            wanted.append(ror_id)
        return wanted, branches

    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            wanted.append(line.rsplit("/", 1)[-1])
    return wanted, branches


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mailto", required=True,
                    help="your email — OpenAlex's polite pool is faster and more stable")
    ap.add_argument("--countries", nargs="*", default=None,
                    help="override the coverage list from settings.yaml")
    ap.add_argument("--subfields", type=Path, default=DEFAULT_SUBFIELDS,
                    help="frozen IT scope (Appendix 2)")
    ap.add_argument("--retractions", type=Path, default=None,
                    help="Retraction Watch export (CC0, via Crossref Labs); "
                         "without it R rests on the sparse OpenAlex flag alone")
    ap.add_argument("--dblp", type=Path, default=None,
                    help="DBLP venue register: one venue name per line, or a "
                         "CSV with name/issn columns. Without it, conference "
                         "and preprint output is left out of U rather than "
                         "counted against the university")
    ap.add_argument("--dblp-lookup", action="store_true",
                    help="ask DBLP about venues that failed DOAJ and Scimago. "
                         "Off by default: DBLP is a small academic service "
                         "that rate-limits hard, so a first run costs minutes. "
                         "Without it, conference and repository output is left "
                         "untested rather than counted against the university "
                         "— U is then a floor and §42 bars publication.")
    ap.add_argument("--core", type=Path, default=None,
                    help="CORE/ICORE conference ranking export; without it "
                         "indicator 4 is unmeasured, not zero")
    ap.add_argument("--scimago", type=Path, default=None,
                    help="Scimago journal rank CSV; without it indicator 1 has no P3-P6")
    ap.add_argument("--cache-mailto", default="",
                    help="the --mailto used when the existing cache was "
                         "written. mailto is no longer part of the cache key, "
                         "but files written before that fix are named with it; "
                         "supply it once and they are re-filed on read")
    ap.add_argument("--cache", type=Path, default=ROOT / "cache" / "openalex")
    ap.add_argument("--db", type=Path, default=ROOT / "out" / "cycle.duckdb")
    ap.add_argument("--outdir", type=Path, default=ROOT / "out")
    ap.add_argument("--floor", type=int, default=5,
                    help="minimum IT works for an organisation to be a candidate")
    ap.add_argument("--limit", type=int, default=None,
                    help="stop after N institutions (testing only)")
    ap.add_argument("--no-self-citations", action="store_true",
                    help="skip the second pass; Appendix 3 requires it for a real cycle")
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--resume", action="store_true",
                    help="skip institutions already stored in --db")
    ap.add_argument("--include-ror", type=Path, default=None,
                    help="admit these ROR ids regardless of what OpenAlex "
                         "country discovery finds — a plain list, or the JSON "
                         "written by scripts/audit_population.py (§13)")
    ap.add_argument("--include-branches", action="store_true",
                    help="with --include-ror, also admit records naming "
                         "themselves as branches; off by default because §18 "
                         "measures a branch inside its parent and admitting "
                         "one separately counts its works twice")
    ap.add_argument("--fast-discovery", action="store_true",
                    help="use only the group_by pass. Faster, but OpenAlex caps "
                         "it at 200 groups per country, so smaller universities "
                         "may never be seen (§13).")
    ap.add_argument("--closures", type=Path,
                    default=ROOT / "data" / "branch_closures.csv",
                    help="declared closure years for branches (§18)")
    ap.add_argument("--no-branches", action="store_true",
                    help="measure every ROR record separately, without rolling "
                         "branches into their parent university")
    ap.add_argument("--max-wait", type=float, default=900.0,
                    help="longest wait for one throttled request, in seconds. "
                         "A longer Retry-After means the daily quota is gone; "
                         "the run then stops cleanly instead of sleeping.")
    args = ap.parse_args()

    cfg = load_config()
    cycle_id = str(cfg.s("cycle", "id"))
    countries = args.countries or list(cfg.s("coverage", "countries", default=["UZ"]))
    year_from = int(cfg.s("cycle", "publication_period", "from"))
    year_to = int(cfg.s("cycle", "publication_period", "to"))

    if not args.subfields.exists():
        print(f"IT scope file not found: {args.subfields}", file=sys.stderr)
        return 2
    scope = ITScope.from_json(args.subfields)

    # One Scimago edition per publication year. A single table applied to the
    # whole period judges a 2021 choice with 2025 information, in one
    # direction only: the author is charged for the venue's later decline.
    # Files are found by the year in their name, so scimagojr_2021.csv ...
    # scimagojr_2025.csv are picked up without further flags.
    if args.scimago is not None:
        # An explicitly requested table that cannot be found is an error, not a
        # reason to carry on quietly: the difference decides whether indicator 1
        # (10 points) enters the cycle at all.
        if not args.scimago.exists():
            print(f"Scimago table not found: {args.scimago.resolve()}", file=sys.stderr)
            print("Download it once per year (free, no account):", file=sys.stderr)
            print("  https://www.scimagojr.com/journalrank.php?out=xls&year=2025",
                  file=sys.stderr)
            print("and save it at that path. Omit --scimago to run without "
                  "journal quartiles; indicator 1 will then be deactivated "
                  "under §36 a).", file=sys.stderr)
            return 2

        by_year = {}
        for y in range(year_from, year_to + 1):
            candidate = args.scimago.with_name(
                re.sub(r"20\d{2}", str(y), args.scimago.name))
            if candidate.exists():
                by_year[y] = candidate
        if by_year:
            scimago = load_scimago_by_year(by_year)
            print(f"Scimago: {len(scimago)} ISSNs across editions "
                  f"{', '.join(map(str, scimago.years))}")
            missing = [y for y in range(year_from, year_to + 1)
                       if y not in scimago.years]
            if missing:
                print(f"  no edition for {', '.join(map(str, missing))} — the "
                      f"nearest year is used and recorded in the provenance")
        else:
            scimago = single_year(load_scimago(args.scimago))
            print(f"Scimago: {len(scimago)} ISSNs, one edition only "
                  f"({args.scimago.name}) applied to {year_from}-{year_to}")
            print("  A single edition scores a 2021 paper by today's quartile. "
                  "Download one file per year to remove that bias — see "
                  "data/README.md.")
        if len(scimago) == 0:
            print(f"WARNING: {args.scimago.name} parsed to zero ISSNs — check the "
                  f"file format (semicolon-separated export, 'Issn' and "
                  f"'SJR Best Quartile' columns).", file=sys.stderr)
    else:
        scimago = single_year(empty_table("not supplied"))
        print("Scimago not supplied — indicator 1 will have no P3-P6 (journal "
              "quartiles) and will be DEACTIVATED under §36 a)")

    # ---- indicator 4 register ---------------------------------------------
    if args.core is not None and not args.core.exists():
        print(f"CORE ranking not found: {args.core.resolve()}", file=sys.stderr)
        print("See data/README.md. Omit --core to leave indicator 4 unmeasured.",
              file=sys.stderr)
        return 2
    if args.core:
        # Every core_ranking*.csv beside the named file is loaded. Each export
        # states its own edition, so the year comes from the contents and a
        # mis-named file cannot be read as the wrong year.
        found = sorted(args.core.parent.glob("core_ranking*.csv"))
        core = load_core_by_year(found or [args.core])
    else:
        core = single_edition(empty_ranking("not supplied"))
    if core.available:
        print(f"CORE: {len(core)} ranked venues ({core.edition})")
        if len(core.years) == 1:
            print("  one edition only — CORE does not publish annually; the "
                  "edition in force is used for every year of the period")
        # An edition published after the reporting period cannot govern any
        # paper in it. Loading one is harmless — edition_for never selects it —
        # but silence would leave the secretariat believing it was used.
        future = [y for y in core.years if y > year_to]
        if future:
            print(f"  ignored for this cycle: "
                  f"{', '.join(f'CORE{y}' for y in future)} — published after "
                  f"{year_to}, so no paper in the period could have been "
                  f"judged by it. Keep the file for the next cycle.")
    else:
        print("CORE ranking not supplied — indicator 4 will be UNMEASURED "
              "(not zero) and deactivated under §36 a)")

    # ---- indicator 6 registers -------------------------------------------
    for flag, path in (("--retractions", args.retractions), ("--dblp", args.dblp)):
        if path is not None and not path.exists():
            print(f"{flag} register not found: {path.resolve()}", file=sys.stderr)
            print("See data/README.md for where to download it. Omit the flag "
                  "to run without it — indicator 6 is then measured "
                  "conservatively and must not be published (§42).",
                  file=sys.stderr)
            return 2
    integrity = IntegrityRegisters.from_files(
        retractions=args.retractions,
        dblp=args.dblp,
        # Without a frozen venue file, fall back to live DBLP lookups. Only
        # venues that already failed DOAJ and Scimago are ever asked about, so
        # this is a few hundred requests for a whole region, and the verdicts
        # are cached for every later run (§29).
        dblp_cache=(args.cache.parent / "dblp") if args.dblp_lookup else None,
        mailto=args.mailto,
        use_cache=not args.no_cache,
    )
    for note in integrity.notes():
        print(f"  {note}")

    args.outdir.mkdir(parents=True, exist_ok=True)

    # §6 falls back to this whenever OpenAlex has no country for a record.
    ror_country = make_ror_country(
        RorConnector(cache_dir=ROOT / "cache" / "ror",
                     mailto=args.mailto, use_cache=not args.no_cache))

    connector = OpenAlexConnector(
        cache_dir=args.cache,
        mailto=args.mailto,
        it_scope=scope,
        year_from=year_from,
        year_to=year_to,
        scimago=scimago,
        integrity=integrity,
        core=core,
        ta_min_works=int(cfg.s("ta_definition", "min_works_per_author", default=2)),
        ta_variants=cfg.s("ta_definition", "sensitivity_variants", default=[1, 2, 3]),
        use_cache=not args.no_cache,
        legacy_mailto=args.cache_mailto,
    )
    connector.http.max_wait = args.max_wait

    print(f"cycle {cycle_id}: {countries}, {year_from}-{year_to}, "
          f"{len(scope.subfield_ids)} IT subfields")

    # ---- indicator 12 reference list ------------------------------------
    print("fetching the global top-500 organisations (indicator 12)...")
    top = connector.fetch_top_organisations(500)
    print(f"  {len(top)} organisations")
    (args.outdir / f"{cycle_id}_top500_organisations.json").write_text(
        json.dumps(sorted(top), indent=2), encoding="utf-8"
    )

    # ---- candidates ------------------------------------------------------
    print(f"discovering candidates (>= {args.floor} IT works)...")
    if args.fast_discovery:
        candidates = connector.discover_institutions(countries, floor=args.floor)
        for msg in connector.discovery_coverage_report(args.floor):
            print(f"  {msg}")
    else:
        candidates = connector.discover_exhaustive(countries, floor=args.floor)
    if args.include_ror:
        wanted, skipped_branches = read_included_rors(
            args.include_ror, include_branches=args.include_branches)
        if skipped_branches:
            print(f"  §18: {len(skipped_branches)} branch record(s) not "
                  f"admitted separately; they are measured inside a parent")
            for line in skipped_branches:
                print(f"      {line}")
        already = {c["openalex_id"] for c in candidates}
        extra, absent = connector.candidates_from_ror(wanted)
        extra = [c for c in extra if c["openalex_id"] not in already]
        candidates.extend(extra)
        print(f"  §13: {len(extra)} organisation(s) admitted by ROR id that "
              f"country discovery had missed")
        for c in sorted(extra, key=lambda c: c["name"])[:60]:
            print(f"      {c['openalex_id']:<12} {c['name'][:52]}")
        if absent:
            print(f"  {len(absent)} ROR id(s) have no OpenAlex record at all: "
                  f"{', '.join(absent[:12])}"
                  + (" ..." if len(absent) > 12 else ""))

    if args.limit:
        candidates = candidates[: args.limit]
    print(f"  {len(candidates)} candidates")

    # ---- §18: which records are branches of which university -------------
    absorbed: dict[str, str] = {}
    branch_openalex: dict[str, dict[str, int | None]] = {}
    ror_names: dict[str, str] = {}
    if not args.no_branches:
        print("reading ROR hierarchy to group branches with their parent (§18)...")
        ror = RorConnector(cache_dir=ROOT / "cache" / "ror",
                           use_cache=not args.no_cache)
        closures = load_closure_years(args.closures)
        records, ror_to_openalex = [], {}
        # This loop asks ROR about every candidate at a 0.2 s pace, so it runs
        # for minutes and used to print nothing at all while it did. A step
        # that is silent for five minutes is indistinguishable from a hang,
        # and the first person to see it reasonably assumed the run had died.
        total = len(candidates)
        for seen, candidate in enumerate(candidates, 1):
            if seen % 25 == 0 or seen == total:
                print(f"    {seen}/{total} candidates, {len(records)} ROR "
                      f"records read", flush=True)
            meta = candidate.get("meta") or connector.fetch_institution(
                candidate["openalex_id"])
            if not meta or not meta.get("ror"):
                continue
            if not connector.in_coverage(meta, countries,
                                         ror_country(meta.get("ror"))):
                continue
            ror_id = str(meta["ror"]).rsplit("/", 1)[-1]
            ror_to_openalex[ror_id] = candidate["openalex_id"]
            try:
                record = ror.fetch(ror_id)
            except SourceError:
                continue
            if record:
                records.append(record)

        ror_names.update({r.ror_id: r.name for r in records})
        groups, absorbed = build_groups(records, closure_years=closures,
                                        countries=countries)
        for g in groups:
            if not g.has_branches:
                continue
            parent_oa = ror_to_openalex.get(g.parent_ror)
            if not parent_oa:
                continue
            branch_openalex[parent_oa] = {
                ror_to_openalex[b]: until
                for b, until in g.branches.items() if b in ror_to_openalex
            }
            print(f"  {g.describe()}")
            for note in g.notes:
                print(f"    note: {note}")
        if not branch_openalex:
            print("  no parent-branch relationships found in ROR")
        print(f"  {len(absorbed)} records will be measured inside their parent")

    thresholds = {
        "min_ta": float(cfg.s("minimum_thresholds", "min_ta", default=5)),
        "min_pall": float(cfg.s("minimum_thresholds", "min_pall", default=10)),
        "min_active_years": float(cfg.s("minimum_thresholds", "min_active_years", default=3)),
        "min_it_share_pct": float(cfg.s("minimum_thresholds", "min_it_share_pct", default=10.0)),
    }

    institutions = []
    raw_written = 0
    works_written = 0
    collected_at = date.today()
    skipped_no_ror: list[str] = []
    skipped_outside: int = 0
    skipped_not_education: int = 0
    failed: list[dict] = []
    quota_exhausted: QuotaExhausted | None = None

    # Written institution by institution rather than at the end: a full region
    # takes hours, and losing all of it to an interruption at number 150 would
    # be avoidable waste. The store is append-only, so resuming is safe.
    with Store(args.db, actor="openalex-collector") as store:
        # "Already stored" is not the same as "already measured the way this
        # run is measuring". Resuming a self-citation run against a store
        # filled by a --no-self-citations run skipped every institution and
        # made no progress at all, while printing that it was resuming.
        already: set[str] = set()
        if args.resume:
            already = {
                row[0] for row in store.con.execute(
                    "SELECT ror_id FROM institutions WHERE cycle_id = ?",
                    [cycle_id],
                ).fetchall()
            }
            if not args.no_self_citations:
                pending = {
                    row[0] for row in store.con.execute(
                        """WITH latest AS (
                             SELECT ror_id, note, ROW_NUMBER() OVER (
                                 PARTITION BY ror_id ORDER BY version DESC) rn
                             FROM raw_values
                             WHERE cycle_id = ? AND indicator_id = 2
                               AND input_name = 'C')
                           SELECT ror_id FROM latest
                           WHERE rn = 1 AND note LIKE '%self-citations not excluded%'""",
                        [cycle_id],
                    ).fetchall()
                }
                already -= pending
                if pending:
                    print(f"resuming: {len(pending)} institutions still need the "
                          f"self-citation pass and will be re-measured")

            # "Already stored" was written when the store held only raw values.
            # §43 (b) later added the attributed-works list, and an institution
            # measured before that has complete raw values and no DOI list at
            # all — so resume would call it done and it would never be filled.
            # 23 of the 115 participants were in exactly that state, including
            # the four largest in the region.
            no_works = {
                row[0] for row in store.con.execute(
                    """SELECT i.ror_id FROM institutions i
                       WHERE i.cycle_id = ? AND i.status = 'participant'
                         AND COALESCE(i.pall, 0) > 0
                         AND NOT EXISTS (SELECT 1 FROM linked_works l
                                         WHERE l.cycle_id = i.cycle_id
                                           AND l.ror_id = i.ror_id)""",
                    [cycle_id]).fetchall()
            }
            already -= no_works
            if no_works:
                print(f"resuming: {len(no_works)} participants have no "
                      f"attributed-works list (§43 b) and will be re-measured")
        if already:
            print(f"resuming: {len(already)} institutions already complete")

        print("filtering candidates against §6 coverage and §14 eligibility...")
        for n, candidate in enumerate(candidates, 1):
            # Exhaustive discovery already carries the institution record;
            # only the group_by path needs a separate fetch.
            meta = candidate.get("meta") or connector.fetch_institution(
                candidate["openalex_id"]
            )
            if not meta:
                continue

            # §6: discovery returns foreign co-author organisations too. Screen
            # them out BEFORE measuring — measuring is the expensive part.
            #
            # Where OpenAlex has no country for an institution, ask ROR, which
            # §14 makes the register of record for the population. Without this
            # the screen reads a blank field as "abroad" and drops a university
            # that is plainly inside the region.
            if not connector.in_coverage(meta, countries,
                                         ror_country(meta.get("ror"))):
                skipped_outside += 1
                continue
            if (meta.get("type") or "") != "education":
                skipped_not_education += 1
                continue
            if not meta.get("ror"):
                # §14: no ROR ID means no place in the index. The list is
                # published so the secretariat can offer registration support.
                skipped_no_ror.append(meta.get("display_name", candidate["openalex_id"]))
                continue

            ror_id = str(meta["ror"]).rsplit("/", 1)[-1]
            if ror_id in already:
                continue
            if ror_id in absorbed:
                # §18: measured inside its parent, not as a participant.
                continue

            print(f"[{n}/{len(candidates)}] {meta.get('display_name', '')[:55]}", flush=True)
            try:
                m = connector.measure(
                    meta, with_self_citations=not args.no_self_citations,
                    branch_ids=branch_openalex.get(candidate["openalex_id"]),
                    ror_country=ror_country(meta.get("ror")),
                )
            except QuotaExhausted as exc:
                # Every remaining institution would fail the same way. Stop the
                # loop, keep everything already committed, and say when to come
                # back — do not burn the retry budget one university at a time.
                quota_exhausted = exc
                print(f"\n{exc}", file=sys.stderr)
                break
            except SourceError as exc:
                # One unreachable institution must not end a multi-hour run.
                # It is recorded and retried on the next pass with --resume;
                # everything measured so far is already committed.
                failed.append({
                    "openalex_id": candidate["openalex_id"],
                    "name": meta.get("display_name", ""),
                    "error": str(exc)[:300],
                })
                print(f"      FAILED: {exc}"[:200], file=sys.stderr, flush=True)
                continue

            inst = to_institution(m, thresholds)
            institutions.append(inst)
            branch_note = ""
            if m.members:
                branch_note = f" +{len(m.members)} filial"
                if m.branch_works_after_closure:
                    branch_note += (f" ({m.branch_works_after_closure} nashr "
                                    f"yopilishdan keyin, hisobga olinmadi)")
            print(f"      TA={m.ta} PALL={m.pall} IT={m.it_share_pct:.1f}% "
                  f"BSK={m.bsk:.2f} top10={m.p_top10} "
                  f"{inst.status.value}{branch_note}")

            store.put_institutions(cycle_id, [inst])
            if inst.status is Status.PARTICIPANT:
                for raw in to_raw_inputs(
                    m,
                    collected_at=collected_at,
                    source_version=connector.http.version,
                    query=f"institutions.lineage:{m.openalex_id} {year_from}-{year_to}",
                ):
                    store.put_raw(cycle_id, raw)
                    raw_written += 1
                # §43 publishes the DOI list beside the counts, and §47 lets a
                # university appeal against a work it does not recognise. Both
                # need this written, not just tallied.
                works_written += store.put_linked_works(
                    cycle_id, inst.ror_id, m.linked_works)

            if len(institutions) % 20 == 0:
                print(f"      -- {connector.http.stats}")

        # A branch is skipped above rather than measured, so a run made before
        # branch grouping existed leaves it in the table as an ordinary
        # participant. Skipping is not enough: the store is append-only, the
        # stale row survives, and the branch is then scored twice — once
        # inside its parent's publication counts and once on its own, on
        # whatever per-domain criteria a later connector happens to fill in.
        # Mark it explicitly instead of deleting it, so the secretariat can
        # still answer "why is our branch not in the table" (§42).
        demoted = 0
        for branch_ror, parent_ror in absorbed.items():
            demoted += store.absorb_institution(
                cycle_id, branch_ror, parent_ror,
                parent_name=ror_names.get(parent_ror, parent_ror),
            )
        if demoted:
            print(f"              {demoted} stale branch row(s) from an earlier "
                  f"run marked '{Status.ABSORBED.value}'")

        # Written before the freeze so the verdicts are part of what the
        # snapshot hash covers travelling with the package (§43).
        integrity.save()

        snap = store.freeze(
            cycle_id,
            config_paths=[ROOT / "config" / "indicators.yaml",
                          ROOT / "config" / "settings.yaml"],
            code_version=f"catrank {__version__}",
            note=f"OpenAlex collection {collected_at.isoformat()}",
        )

    participants = [i for i in institutions if i.status is Status.PARTICIPANT]
    print()
    print(f"candidates:   {len(candidates)} discovered")
    print(f"              -{skipped_outside} outside the covered countries (§6)")
    print(f"              -{skipped_not_education} not ROR type 'Education' (§14 b)")
    print(f"              -{len(skipped_no_ror)} without a ROR ID (§14)")
    print(f"institutions: {len(institutions)} ({len(participants)} participants, "
          f"{len(institutions) - len(participants)} developing)")
    print(f"raw records:  {raw_written}")
    print(f"linked works: {works_written}   (§43 DOI list, §47 appeals)")
    if absorbed:
        path = args.outdir / f"{cycle_id}_branches_absorbed.json"
        path.write_text(json.dumps(absorbed, ensure_ascii=False, indent=2),
                        encoding="utf-8")
        print(f"branches:     {len(absorbed)} rolled into their parent (§18) "
              f"-> {path.name}")

    if failed:
        path = args.outdir / f"{cycle_id}_failed.json"
        path.write_text(json.dumps(failed, ensure_ascii=False, indent=2),
                        encoding="utf-8")
        print(f"FAILED:       {len(failed)} institutions could not be measured "
              f"-> {path.name}")
        print(f"              rerun the same command with --resume to retry them")
    print(f"requests:     {connector.http.stats}")
    print(f"snapshot:     {snap.snapshot_id}")
    print(f"sha256:       {snap.sha256}")

    if skipped_no_ror:
        path = args.outdir / f"{cycle_id}_no_ror_id.json"
        path.write_text(json.dumps(sorted(skipped_no_ror), ensure_ascii=False, indent=2),
                        encoding="utf-8")
        print(f"\n{len(skipped_no_ror)} organisations have no ROR ID and are outside "
              f"the index (§14). Published to {path.name}.")

    if quota_exhausted is not None:
        resume_at = datetime.now() + timedelta(seconds=quota_exhausted.seconds)
        print()
        print("STOPPED: the source's daily quota is exhausted.")
        print(f"  everything measured so far is committed to {args.db.name}")
        print(f"  come back after ~{resume_at:%Y-%m-%d %H:%M} and rerun the same "
              f"command with --resume")
        print(f"  to make progress now, add --no-self-citations: it removes the "
              f"second pass, which is most of the request volume")

    if args.no_self_citations:
        print("\nWARNING: self-citations were NOT excluded from indicator 2. "
              "Appendix 3 requires the exclusion; do not publish this cycle.")

    print(f"\nnext: python scripts/run_cycle.py --db {args.db}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
