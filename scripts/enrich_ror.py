#!/usr/bin/env python3
"""Enrich stored institutions from ROR — Nizom v5.1 §14, §21, indicator 14.

    python scripts/enrich_ror.py --db out/cycle.duckdb

Three outcomes per institution:

  * the official domain is filled in, which is what unlocks the indicator 13
    web scan (§14 d);
  * the §14 eligibility screen is re-applied against the authoritative record,
    so an organisation that is not ROR type "Education" leaves the index;
  * the ``ror_completeness`` criterion of indicator 14 is measured (25 points).

It also builds the §21 affiliation name registry from ROR's aliases, acronyms
and translated labels — the list the secretariat carries from cycle to cycle
and publishes in full.

Touches no bibliographic source, so it runs regardless of the OpenAlex quota.
ROR allows 2000 requests per five minutes; a full region is a few hundred.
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
from catrank.connectors.base import QuotaExhausted, SourceError   # noqa: E402
from catrank.connectors.corrections import (                      # noqa: E402
    apply_corrections, load_corrections,
)
from catrank.connectors.ror import (                              # noqa: E402
    RorConnector, apply_to_institution, registry_rows, to_raw_inputs,
)
from catrank.connectors.webscan import resolution_status          # noqa: E402
from catrank.db import Store                                      # noqa: E402
from catrank.model import Institution, Status                     # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, default=ROOT / "out" / "cycle.duckdb")
    ap.add_argument("--cache", type=Path, default=ROOT / "cache" / "ror")
    ap.add_argument("--outdir", type=Path, default=ROOT / "out")
    ap.add_argument("--countries", nargs="*", default=None)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--v1", action="store_true", help="use the ROR v1 API")
    ap.add_argument("--corrections", type=Path,
                    default=ROOT / "data" / "ror_corrections.csv",
                    help="ror_id,field,value,source,evidence_url,confirmed_on")
    args = ap.parse_args()

    if not args.db.exists():
        print(f"store not found: {args.db}", file=sys.stderr)
        print("run scripts/collect_openalex.py first", file=sys.stderr)
        return 2

    cfg = load_config()
    cycle_id = str(cfg.s("cycle", "id"))
    countries = args.countries or list(cfg.s("coverage", "countries", default=["UZ"]))
    args.outdir.mkdir(parents=True, exist_ok=True)

    connector = RorConnector(cache_dir=args.cache, use_cache=not args.no_cache,
                             use_v2=not args.v1)

    corrections = load_corrections(args.corrections)
    if corrections.available:
        print(f"register corrections: {len(corrections.rows)} rows from "
              f"{args.corrections.name}")
        for problem in corrections.problems:
            print(f"  ignored: {problem}", file=sys.stderr)
        for row in corrections.unconfirmed:
            print(f"  inert (§22 needs confirmed_on + evidence_url): "
                  f"{row.ror_id} {row.field}")

    with Store(args.db, actor="ror-enricher") as store:
        rows = store.con.execute(
            """SELECT ror_id, name, country, openalex_id, domain, status,
                      exclusion_reasons, bsk, it_share_pct, ta, pall
               FROM institutions
               WHERE cycle_id = ? AND status <> 'absorbed_into_parent'
               ORDER BY ror_id""",
            [cycle_id],
        ).fetchall()

        if args.limit:
            rows = rows[: args.limit]
        print(f"{len(rows)} institutions to enrich from ROR")
        if not rows:
            return 1

        collected_at = date.today()
        completeness_report = []
        not_found: list[str] = []
        newly_ineligible: list[str] = []
        registry: list[tuple[str, str, str]] = []
        corrected: list[str] = []
        successors: list[str] = []
        unexplained: list[str] = []
        with_domain = 0

        for n, r in enumerate(rows, 1):
            inst = Institution(
                ror_id=r[0], name=r[1], country=r[2], openalex_id=r[3] or "",
                domain=r[4] or "", status=Status(r[5]),
                exclusion_reasons=json.loads(r[6]) if r[6] else [],
                bsk=float(r[7]), it_share_pct=r[8], ta=r[9], pall=r[10],
            )
            try:
                record = connector.fetch(inst.ror_id)
            except QuotaExhausted as exc:
                print(f"\n{exc}", file=sys.stderr)
                break
            except SourceError as exc:
                print(f"[{n}/{len(rows)}] {inst.ror_id}: {exc}", file=sys.stderr)
                not_found.append(inst.ror_id)
                continue

            if record is None:
                not_found.append(inst.ror_id)
                print(f"[{n}/{len(rows)}] {inst.ror_id}: not in ROR")
                continue

            before = inst.status
            apply_to_institution(inst, record, countries)
            corrected.extend(apply_corrections(
                inst, record, corrections, countries,
                resolution=resolution_status))

            # A successor correction is recorded, never applied here: merging
            # into an institution the store has not collected yet would delete
            # the predecessor's publications instead of moving them.
            fix = corrections.successor_of(inst.ror_id)
            if fix:
                successors.append(
                    f"{inst.ror_id} ({inst.name}) -> {fix.value}: {fix.note}")

            if inst.status is Status.INELIGIBLE and not inst.exclusion_reasons:
                # §42 requires a published reason for every exclusion, so an
                # institution barred for nothing is a defect, not an outcome.
                # This fired once, silently, for a whole cycle.
                unexplained.append(f"{inst.ror_id}\t{inst.name}")

            if before is not Status.INELIGIBLE and inst.status is Status.INELIGIBLE:
                newly_ineligible.append(f"{inst.ror_id}\t{record.name}\t"
                                        f"{'; '.join(inst.exclusion_reasons)}")
            if inst.domain:
                with_domain += 1

            store.put_institutions(cycle_id, [inst])
            store.put_raw(cycle_id, to_raw_inputs(
                record, collected_at=collected_at,
                source_version=connector.http.version,
            ))

            registry.extend(registry_rows(record))
            fraction, present = record.completeness()
            completeness_report.append({
                "ror_id": record.ror_id, "name": record.name,
                "completeness": fraction, "elements": present,
                "domain": record.primary_domain,
                "name_variants": list(record.name_variants),
            })

            missing = [k for k, ok in present.items() if not ok]
            print(f"[{n}/{len(rows)}] {record.name[:45]:<45} "
                  f"{fraction:>4.0%} {record.primary_domain or '(no domain)'}"
                  + (f"  missing: {', '.join(missing)}" if missing else ""))

        # §21: the affiliation name registry, carried across cycles.
        for ror_id, variant, origin in registry:
            store.con.execute(
                """INSERT OR REPLACE INTO affiliation_registry
                   VALUES (?, ?, ?, ?)""",
                [ror_id, variant, origin, collected_at],
            )
        store.log("ror_enrich", cycle_id=cycle_id,
                  detail=f"{len(completeness_report)} records, "
                         f"{len(registry)} name variants")

        snap = store.freeze(
            cycle_id,
            config_paths=[ROOT / "config" / "indicators.yaml",
                          ROOT / "config" / "settings.yaml"],
            code_version=f"catrank {__version__}",
            note=f"ROR enrichment {collected_at.isoformat()}",
        )

    report = args.outdir / f"{cycle_id}_ror_completeness.json"
    report.write_text(json.dumps(completeness_report, ensure_ascii=False, indent=2),
                      encoding="utf-8")

    registry_path = args.outdir / f"{cycle_id}_affiliation_registry.csv"
    with registry_path.open("w", encoding="utf-8", newline="") as fh:
        import csv as _csv
        w = _csv.writer(fh)
        w.writerow(["ror_id", "name_variant", "origin"])
        w.writerows(sorted(set(registry)))

    scored = [c for c in completeness_report]
    average = (sum(c["completeness"] for c in scored) / len(scored)) if scored else 0.0

    print()
    print(f"enriched:        {len(completeness_report)}")
    print(f"with a domain:   {with_domain}  (indicator 13 can now be scanned)")
    print(f"mean ROR completeness: {average:.1%}")
    print(f"name variants:   {len(set(registry))} -> {registry_path.name}")
    print(f"snapshot:        {snap.snapshot_id}")

    if not_found:
        path = args.outdir / f"{cycle_id}_ror_not_found.json"
        path.write_text(json.dumps(not_found, indent=2), encoding="utf-8")
        print(f"not in ROR:      {len(not_found)} -> {path.name}")

    if unexplained:
        print()
        print(f"STOP — {len(unexplained)} institutions are excluded with no "
              f"reason recorded:")
        for line in unexplained:
            print(f"  {line}")
        print("  §42 requires the reason for every exclusion to be published. "
              "An institution barred for nothing cannot appear in the open "
              "data package, and cannot answer an appeal under §47.")

    if corrected:
        print()
        print("Supplied from the register-corrections file (§22, published "
              "under §43):")
        for line in corrected:
            print(f"  {line}")
        print("  These unlock the indicator 13 scan and the §14 d) screen "
              "only. Indicator 14 is still measured on the ROR record as it "
              "stands, so the university keeps the incentive to fix it.")

    if successors:
        print()
        print("ROR successor links recorded but NOT yet merged (§18):")
        for line in successors:
            print(f"  {line}")
        print("  Collect the successor first, then merge — otherwise the "
              "predecessor's publications are dropped rather than moved.")

    if newly_ineligible:
        path = args.outdir / f"{cycle_id}_ineligible.tsv"
        path.write_text("\n".join(newly_ineligible), encoding="utf-8")
        print(f"newly ineligible under §14: {len(newly_ineligible)} -> {path.name}")

    print()
    print("next: python scripts/scan_web.py --db "
          f"{args.db} --eduroam data/eduroam_domains.txt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
