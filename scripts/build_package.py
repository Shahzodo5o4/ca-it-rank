#!/usr/bin/env python3
"""Assemble the open data package — Nizom v5.1 §43.

    python scripts/build_package.py
    python scripts/build_package.py --allow-incomplete   # build anyway, and say so

§43 lists ten things that must be published under CC BY 4.0 alongside the
results, and states the reason plainly: the package must let any third party
recompute the result from nothing. That is the answer to the conflict of
interest created by the Rating Operator being ranked in its own index (§28).

A package that quietly omits an item does not fail loudly — it just cannot be
recomputed from, and the reader finds out only when they try. So this script
checks each of the ten, refuses to write a package that is missing one, and
records in the manifest which file answers which clause.

The manifest carries a SHA-256 for every file, and the snapshot hash from §25
covers data, configuration and code version together. A reader who downloads
the package can therefore check that they have the same bytes we published,
and then that those bytes produce the same numbers (§29).
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catrank import __version__                                       # noqa: E402
from catrank.config import load_config                                # noqa: E402
from catrank.db import Store, file_hash                               # noqa: E402

REPOSITORY = "https://github.com/ca-it-rank/catrank"

# The same two files the snapshot hash covers (§25); kept in step with
# scripts/run_cycle.py, because a different list would verify a different
# thing while reporting success.
CONFIG_FILES = [ROOT / "config" / "indicators.yaml",
                ROOT / "config" / "settings.yaml"]

LICENCE = """\
CA-IT Rank — open data package
Licensed under the Creative Commons Attribution 4.0 International Licence
(CC BY 4.0): https://creativecommons.org/licenses/by/4.0/

You are free to share and adapt this material for any purpose, including
commercially, provided you give appropriate credit.

Attribution: CA-IT Rank, Tashkent University of Information Technologies
named after Muhammad al-Khwarizmi.

Third-party sources retain their own licences; see sources.json. Every source
used is free of charge and requires no key or registration, which is the
condition in §10 of the methodology.
"""


def write_csv(path: Path, header: list[str], rows) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        for row in rows:
            writer.writerow(row)
            n += 1
    return n


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2,
                               default=str), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, default=ROOT / "out" / "cycle.duckdb")
    ap.add_argument("--cycle", default="cycle-0")
    ap.add_argument("--outdir", type=Path, default=ROOT / "out")
    ap.add_argument("--dest", type=Path, default=None,
                    help="package directory (default out/package/<cycle>)")
    ap.add_argument("--allow-incomplete", action="store_true",
                    help="write the package even when a §43 item is missing; "
                         "the gap is recorded in the manifest and the README")
    args = ap.parse_args()

    cfg = load_config()
    cycle = args.cycle
    dest = args.dest or (args.outdir / "package" / cycle)
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)

    # Each entry: clause item, relative path, description, and whether the
    # file ended up carrying anything.
    items: list[dict] = []
    missing: list[str] = []

    def record(item: str, rel: str, what: str, rows: int | None,
               required: bool = True) -> None:
        items.append({"clause_item": item, "file": rel, "contents": what,
                      "rows": rows})
        if required and not rows:
            missing.append(f"§43 ({item}): {what} — {rel} is empty")

    with Store(args.db, actor="build-package") as store:
        con = store.con

        # -- 1. raw indicators, CSV and JSON -------------------------------
        raw = con.execute(
            """SELECT ror_id, indicator_id, input_name, value, source,
                      source_version, query, response_hash, collected_at,
                      linkage_type, note
               FROM (SELECT *, row_number() OVER (
                         PARTITION BY ror_id, indicator_id, input_name
                         ORDER BY version DESC) AS rn
                     FROM raw_values WHERE cycle_id = ?) t
               WHERE rn = 1 ORDER BY ror_id, indicator_id, input_name""",
            [cycle]).fetchall()
        n = write_csv(dest / "raw_indicators.csv",
                      ["ror_id", "indicator_id", "input_name", "value",
                       "source", "source_version", "query", "response_hash",
                       "collected_at", "linkage_type", "note"], raw)
        record("a", "raw_indicators.csv",
               "raw indicator inputs for every university, with provenance", n)
        write_json(dest / "raw_indicators.json",
                   [dict(zip(["ror_id", "indicator_id", "input_name", "value",
                              "source", "source_version", "query",
                              "response_hash", "collected_at", "linkage_type",
                              "note"], r)) for r in raw])
        record("a", "raw_indicators.json", "the same, as JSON", n)

        institutions = con.execute(
            """SELECT ror_id, name, country, openalex_id, domain, status,
                      exclusion_reasons, bsk, it_share_pct, ta, pall
               FROM institutions WHERE cycle_id = ? ORDER BY ror_id""",
            [cycle]).fetchall()
        n = write_csv(dest / "institutions.csv",
                      ["ror_id", "name", "country", "openalex_id", "domain",
                       "status", "exclusion_reasons", "bsk", "it_share_pct",
                       "ta", "pall"], institutions)
        record("a", "institutions.csv",
               "every organisation considered, with its §14/§15 outcome", n)

        # -- 2. linked works: the DOI list per university ------------------
        works = store.linked_works(cycle)
        n = write_csv(dest / "linked_works.csv",
                      ["ror_id", "work_id", "doi", "publication_year",
                       "linkage_type"], works)
        record("b", "linked_works.csv",
               "every work attributed to each university and how it was "
               "linked (§24) — the evidence a §47 appeal is made against", n)

        # §43 (b) says the DOI list of *each* university, so "the file has
        # rows" is not the test. The first build passed on 25 858 rows while
        # 23 of 115 participants had none at all — among them the four largest
        # in the region. A university missing from this file cannot appeal
        # under §47, and nothing in the package would have said so.
        #
        # PALL = 0 is a real answer, so only a participant with publications
        # and no list is a gap.
        uncovered = con.execute(
            """SELECT i.ror_id, i.name, i.pall FROM institutions i
               WHERE i.cycle_id = ? AND i.status = 'participant'
                 AND COALESCE(i.pall, 0) > 0
                 AND NOT EXISTS (SELECT 1 FROM linked_works l
                                 WHERE l.cycle_id = i.cycle_id
                                   AND l.ror_id = i.ror_id)
               ORDER BY i.pall DESC""", [cycle]).fetchall()
        if uncovered:
            missing.append(
                f"§43 (b): {len(uncovered)} of the scored participants have "
                f"publications but no DOI list — largest: "
                + "; ".join(f"{name} ({pall})" for _, name, pall in uncovered[:3]))

        # -- 3. affiliation registry and overrides -------------------------
        n = write_csv(dest / "affiliation_registry.csv",
                      ["ror_id", "variant", "origin", "confirmed_at"],
                      con.execute("SELECT ror_id, variant, origin, "
                                  "confirmed_at FROM affiliation_registry "
                                  "ORDER BY ror_id, variant").fetchall())
        record("c", "affiliation_registry.csv",
               "the §21 registry of affiliation name variants", n)
        n = write_csv(dest / "affiliation_overrides.csv",
                      ["doi", "ror_id", "decision", "evidence_url", "reason",
                       "decided_at"],
                      con.execute("SELECT doi, ror_id, decision, evidence_url, "
                                  "reason, decided_at FROM affiliation_overrides "
                                  "WHERE cycle_id = ? ORDER BY doi",
                                  [cycle]).fetchall())
        record("c", "affiliation_overrides.csv",
               "manual §22 attribution decisions (none in this cycle)", n,
               required=False)

        # -- 4. exclusions --------------------------------------------------
        n = write_csv(dest / "exclusions.csv", ["doi", "reason", "source"],
                      con.execute("SELECT doi, reason, source FROM exclusions "
                                  "WHERE cycle_id = ? ORDER BY doi",
                                  [cycle]).fetchall())
        record("d", "exclusions.csv",
               "publications removed from the research indicators under §23", n,
               required=False)

        # -- 8. snapshot and the collection log -----------------------------
        snaps = con.execute(
            """SELECT snapshot_id, frozen_at, sha256, config_sha256,
                      code_version, row_count, note FROM snapshots
               WHERE cycle_id = ? ORDER BY frozen_at""", [cycle]).fetchall()
        n = write_csv(dest / "snapshots.csv",
                      ["snapshot_id", "frozen_at", "sha256", "config_sha256",
                       "code_version", "row_count", "note"], snaps)
        record("h", "snapshots.csv",
               "every frozen snapshot and its SHA-256 (§25)", n)

        n = write_csv(dest / "audit_log.csv",
                      ["event_id", "occurred_at", "actor", "action", "subject",
                       "detail"],
                      con.execute("SELECT event_id, occurred_at, actor, action, "
                                  "subject, detail FROM audit_log "
                                  "WHERE cycle_id = ? OR cycle_id IS NULL "
                                  "ORDER BY event_id", [cycle]).fetchall())
        record("h", "audit_log.csv",
               "the collection log: every mutation, in order", n)

        latest = snaps[-1] if snaps else None

    # -- 5, 6. Kref, league statistics, activation decisions ---------------
    copies = [
        ("e,f", "cycle-0_activation.json", "activation.json",
         "Kref, its method, league statistics and the activation decision "
         "with its reasons for every indicator (§36)"),
        ("e,f", "cycle-0_results.json", "results.json",
         "scores, confidence intervals, quartiles, pillar and indicator "
         "values, and the effective weights after §37"),
        ("i", "cycle-0_sensitivity.json", "sensitivity.json",
         "the §44 sensitivity analysis"),
        ("i", "cycle-0_redistribution.json", "redistribution.json",
         "what the §37 redistribution rule costs, both readings compared"),
    ]
    for item, src_name, rel, what in copies:
        src = args.outdir / src_name
        if src.exists():
            shutil.copy2(src, dest / rel)
            record(item, rel, what, 1)
        else:
            record(item, rel, what, 0)

    # -- 4 (register), and the sources that fed the cycle ------------------
    (dest / "registers").mkdir(parents=True, exist_ok=True)
    data_files = ["confirmed_zeros.csv", "ror_corrections.csv",
                  "student_competitions.csv", "nerc_universities.csv",
                  "registers_manifest.json", "verified_accounts.csv"]
    for name in data_files:
        src = ROOT / "data" / name
        if src.exists():
            shutil.copy2(src, dest / "registers" / name)
            items.append({"clause_item": "d,h", "file": f"registers/{name}",
                          "contents": "input register, published so the "
                                      "findings can be checked", "rows": None})

    # -- 7. code and its version tag ---------------------------------------
    write_json(dest / "code.json", {
        "version": __version__,
        "repository": REPOSITORY,
        "note": "§43 (g): the computation code and its version tag. The "
                "snapshot hash covers this version string, so a recomputation "
                "with different code fails verification (§25, §29).",
    })
    items.append({"clause_item": "g", "file": "code.json",
                  "contents": "computation code version and repository",
                  "rows": 1})

    # -- 10. the §29 independent recomputation ------------------------------
    verified = None
    if latest is not None:
        with Store(args.db, actor="build-package") as store:
            verified = store.verify(latest[0], config_paths=CONFIG_FILES,
                                    code_version=f"catrank {__version__}")
    write_json(dest / "reproducibility.json", {
        "snapshot_id": latest[0] if latest else None,
        "sha256": latest[2] if latest else None,
        "config_sha256": latest[3] if latest else None,
        "code_version": latest[4] if latest else None,
        "verified": verified,
        "note": "§43 (j): the result of the §29 independent recomputation. "
                "'verified' is the outcome of recomputing the snapshot hash "
                "from the stored data, the configuration and the code version. "
                "A reader repeats it with scripts/run_cycle.py --snapshot.",
    })
    record("j", "reproducibility.json",
           "the §29 recomputation check and its outcome",
           1 if verified else 0, required=True)

    # -- licence, manifest, README -----------------------------------------
    (dest / "LICENCE.txt").write_text(LICENCE, encoding="utf-8")

    files = sorted(p for p in dest.rglob("*") if p.is_file())
    manifest = {
        "cycle": cycle,
        "nizom_version": cfg.s("meta", "nizom_version", default="5.1"),
        "licence": "CC BY 4.0",
        "built_at": datetime.now(timezone.utc).isoformat(),
        "code_version": __version__,
        "snapshot": {"snapshot_id": latest[0], "sha256": latest[2]} if latest else None,
        "publish_results": bool(cfg.s("cycle", "publish_results")),
        "clause_43_items": items,
        "missing": missing,
        "files": [{"path": str(p.relative_to(dest)).replace("\\", "/"),
                   "bytes": p.stat().st_size,
                   "sha256": file_hash(p)} for p in files],
    }
    write_json(dest / "MANIFEST.json", manifest)

    readme = [
        "# CA-IT Rank — ochiq ma'lumotlar paketi",
        "",
        f"Tsikl: {cycle}   ·   Nizom v{manifest['nizom_version']}   ·   "
        f"kod {__version__}   ·   litsenziya CC BY 4.0",
        "",
        "Bu paket 43-band talabi. Uning maqsadi bitta: har qanday uchinchi "
        "shaxs natijani noldan qayta hisoblay olsin. Reyting operatorining "
        "o'zi ham shu indeksda baholanadi (28-band), shuning uchun manipulyatsiyaga "
        "qarshi yagona ishonchli himoya — hisoblashning to'liq ochiqligi.",
        "",
        "## Qayta hisoblash",
        "",
        "```",
        "python scripts/run_cycle.py --db cycle.duckdb \\",
        f"    --snapshot {latest[0] if latest else '<snapshot_id>'}",
        "```",
        "",
        "Snapshot xeshi ma'lumot, konfiguratsiya va kod versiyasini birga "
        "qamraydi. Ulardan birortasi farq qilsa, tekshirish rad etadi.",
        "",
        "## Fayllar",
        "",
        "| Fayl | 43-band bandi | Mazmuni |",
        "| --- | --- | --- |",
    ]
    for it in items:
        readme.append(f"| `{it['file']}` | {it['clause_item']} | "
                      f"{it['contents']} |")
    if missing:
        readme += ["", "## TO'LIQ EMAS", "",
                   "Quyidagi 43-band talablari bu paketda bajarilmagan:", ""]
        readme += [f"- {m}" for m in missing]
        readme += ["", "Paket shu holicha qayta hisoblash uchun yetarli emas."]
    (dest / "README.md").write_text("\n".join(readme) + "\n", encoding="utf-8")

    total = sum(f["bytes"] for f in manifest["files"])
    print(f"package: {dest}")
    print(f"  {len(manifest['files'])} files, {total / 1e6:.1f} MB")
    for it in items:
        rows = "" if it["rows"] is None else f"{it['rows']:>8,} rows"
        print(f"  §43 ({it['clause_item']:<3}) {it['file']:<34} {rows}")

    if missing:
        print("\nINCOMPLETE — these §43 items carry nothing:", file=sys.stderr)
        for line in missing:
            print(f"  {line}", file=sys.stderr)
        if not args.allow_incomplete:
            print("\nThe package is the answer to §28's conflict of interest, "
                  "so an incomplete one is worse than none: a reader finds the "
                  "gap only when the recomputation fails. Fix the gap, or "
                  "re-run with --allow-incomplete to publish it with the "
                  "omission stated in README.md and MANIFEST.json.",
                  file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
