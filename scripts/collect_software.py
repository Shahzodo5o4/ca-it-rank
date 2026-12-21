#!/usr/bin/env python3
"""Collect indicator 7 — research software and open source.

    python scripts/collect_software.py --db out/cycle.duckdb --mailto you@example.uz

Reads the institutions and the §21 affiliation registry already in the store,
asks Zenodo about each one, and writes indicator 7's inputs back.

Touches no bibliographic source, so it is independent of the OpenAlex rate
limit and can run on its own schedule.

S2 — organisation accounts — is written only when a verified accounts file is
supplied.  Without one it is reported as unmeasured, which deactivates the
indicator under §36 a).  That is the intended behaviour: no open register
links a university to its GitHub organisation, and the Rating Operator
guessing which account belongs to which competitor is precisely the discretion
§28 exists to prevent.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catrank import __version__                                   # noqa: E402
from catrank.config import load_config                            # noqa: E402
from catrank.connectors.software import (                         # noqa: E402
    SoftwareCounts, ZenodoConnector, load_verified_accounts,
)
from catrank.db import Store                                      # noqa: E402
from catrank.model import Provenance, RawInputs                   # noqa: E402


def to_raw_inputs(counts: SoftwareCounts, ta: float, *, collected_at: date,
                  s2: float | None, source_version: str = "",
                  query: str = "") -> RawInputs | None:
    """One indicator 7 row, or None when S1 could not be measured at all."""
    if not counts.queried:
        return None
    note_parts = [
        f"S1 by ROR id: {counts.s1_ror_linked}, by name: {counts.s1_name_matched}",
        f"software deposits without a linked publication: "
        f"{counts.software_without_publication}",
    ]
    if s2 is None:
        # A floor, not an absence. Writing None here made _weighted_sum return
        # None for the whole indicator, so a run that queried 166 universities
        # and found three software deposits was reported as "cov 0.0%" — the
        # form that means "no connector was built". S1 was measured; hiding it
        # behind S2 tells the reader the opposite of what happened.
        #
        # Zero is safe here for the same reason it is safe for eduroam: no
        # university has a declared account, so every K7 falls by the same
        # term, Kref falls with them, and the relative order is untouched. It
        # stops being safe the moment some universities declare and others do
        # not — which is why §42 bars publication until the register exists.
        s2 = 0.0
        note_parts.append(
            "S2 = 0 as a floor: no verified organisation accounts declared "
            "(§22). K7 can only rise once the register exists; §42 bars "
            "publication until then")
    prov = Provenance(
        source="zenodo", source_version=source_version, query=query,
        collected_at=collected_at, note="; ".join(note_parts + counts.notes),
    )
    return RawInputs(counts.ror_id, 7,
                     {"S1": float(counts.s1), "S2": s2, "TA": ta}, prov)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, default=ROOT / "out" / "cycle.duckdb")
    ap.add_argument("--mailto", default="", help="sent to Zenodo as a contact")
    ap.add_argument("--accounts", type=Path,
                    default=ROOT / "data" / "verified_accounts.csv",
                    help="ror_id,platform,account,confirmed_on,evidence_url")
    ap.add_argument("--cache", type=Path, default=ROOT / "cache" / "zenodo")
    ap.add_argument("--outdir", type=Path, default=ROOT / "out")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--no-cache", action="store_true")
    args = ap.parse_args()

    if not args.db.exists():
        print(f"store not found: {args.db}", file=sys.stderr)
        print("run scripts/collect_openalex.py first", file=sys.stderr)
        return 2

    cfg = load_config()
    cycle_id = str(cfg.s("cycle", "id"))
    year_from = int(cfg.s("cycle", "short_period", "from"))
    year_to = int(cfg.s("cycle", "short_period", "to"))
    args.outdir.mkdir(parents=True, exist_ok=True)

    accounts = load_verified_accounts(args.accounts)
    if accounts.available:
        print(f"verified organisation accounts: {len(accounts)} "
              f"from {accounts.source}")
    else:
        print("no verified organisation accounts declared — S2 will be "
              "UNMEASURED (not zero) and indicator 7 deactivated under §36 a)")
        print("  There is no open register linking a university to its GitHub "
              "organisation. Guessing one would be the discretion §28 forbids.")

    connector = ZenodoConnector(args.cache, mailto=args.mailto,
                                year_from=year_from, year_to=year_to,
                                use_cache=not args.no_cache)

    with Store(args.db, actor="software-collector") as store:
        # Participants only, exactly as the OpenAlex collector does. §33 d)
        # says the league is the scored participants, and §15 guarantees them
        # TA >= 5 — the formula's divisor. A developing participant can have
        # TA = 0, and writing it a row made the whole cycle raise rather than
        # skip one institution.
        rows = store.con.execute(
            """SELECT ror_id, name, ta FROM institutions
               WHERE cycle_id = ? AND status = 'participant'
               ORDER BY ror_id""",
            [cycle_id],
        ).fetchall()
        variants: dict[str, list[str]] = {}
        for ror_id, variant in store.con.execute(
            "SELECT ror_id, variant FROM affiliation_registry"
        ).fetchall():
            variants.setdefault(ror_id, []).append(variant)

        if args.limit:
            rows = rows[: args.limit]
        print(f"{len(rows)} institutions to query, "
              f"software window {year_from}-{year_to}")

        collected_at = date.today()
        results, written = [], 0
        for n, (ror_id, name, ta) in enumerate(rows, 1):
            counts = connector.measure(ror_id, variants.get(ror_id, [name]))
            s2 = float(len(accounts.accounts_for(ror_id))) if accounts.available else None
            if counts.s1 or counts.software_without_publication:
                print(f"[{n}/{len(rows)}] {name[:44]:<44} "
                      f"S1={counts.s1} "
                      f"(ROR {counts.s1_ror_linked} / nom {counts.s1_name_matched}), "
                      f"nashrga bog'lanmagan {counts.software_without_publication}")
            if not ta:
                # Cannot happen for a participant under §15, but a divisor of
                # zero must never reach the formula.
                counts.notes.append("TA = 0; no row written")
                results.append({"ror_id": ror_id, "name": name, "s1": 0,
                                "s1_ror": 0, "s1_name": 0,
                                "without_publication": 0, "records_seen": 0,
                                "queried": False})
                continue
            row = to_raw_inputs(counts, float(ta or 0),
                                collected_at=collected_at, s2=s2,
                                source_version=connector.http.version,
                                query=connector._query(ror_id, variants.get(ror_id, [])))
            if row is not None:
                store.put_raw(cycle_id, row)
                written += 1
            results.append({
                "ror_id": ror_id, "name": name,
                "s1": counts.s1, "s1_ror": counts.s1_ror_linked,
                "s1_name": counts.s1_name_matched,
                "without_publication": counts.software_without_publication,
                "records_seen": counts.records_seen,
                "queried": counts.queried,
            })
            if n % 25 == 0:
                print(f"      -- {connector.http.stats}")

        snap = store.freeze(
            cycle_id,
            config_paths=[ROOT / "config" / "indicators.yaml",
                          ROOT / "config" / "settings.yaml"],
            code_version=f"catrank {__version__}",
            note=f"zenodo software {collected_at.isoformat()}",
        )

    report = args.outdir / f"{cycle_id}_software.json"
    report.write_text(json.dumps(results, ensure_ascii=False, indent=2),
                      encoding="utf-8")

    with_software = [r for r in results if r["s1"]]
    unlinked = sum(r["without_publication"] for r in results)
    print()
    print(f"queried:            {sum(1 for r in results if r['queried'])}")
    print(f"written:            {written}")
    print(f"with any S1:        {len(with_software)} of {len(results)}")
    print(f"S1 total:           {sum(r['s1'] for r in results)}")
    print(f"  of which by name: {sum(r['s1_name'] for r in results)} (§24)")
    print(f"software deposits without a linked publication: {unlinked}")
    print(f"snapshot:           {snap.snapshot_id}")
    print(f"report:             {report.name}")

    answered = sum(1 for r in results if r["queried"])
    if answered == 0:
        # The two conclusions are not interchangeable and an earlier version of
        # this script printed both. "Nobody has software" is a finding about
        # the region; "we could not ask" is a fact about us. Getting them the
        # wrong way round is the single failure this system exists to prevent.
        print()
        print("NOT A RESULT: Zenodo answered none of the queries, so S1 is "
              "unmeasured for every university. This is not a zero.",
              file=sys.stderr)
        if connector.last_error:
            print(f"  last error: {connector.last_error}", file=sys.stderr)
        print("  Nothing was written to the store. Fix the query or the "
              "connection and run again.", file=sys.stderr)
        return 1

    if not with_software:
        print()
        print(f"Zenodo answered for {answered} of {len(results)} universities "
              f"and none has publication-linked software in this window. That "
              f"is a measured zero: §36 b) will deactivate indicator 7 on "
              f"Kref, and §42 requires the reason to be published. Record it "
              f"in data/confirmed_zeros.csv.")
    if connector.unreachable:
        print()
        print(f"WARNING: Zenodo stopped answering after {answered} "
              f"universities. The rest are unmeasured — do not treat this run "
              f"as a complete result.", file=sys.stderr)
        if connector.last_error:
            print(f"  last error: {connector.last_error}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
