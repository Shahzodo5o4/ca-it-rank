#!/usr/bin/env python3
"""Scan university domains for indicator 13 — Nizom v5.1 Appendix 3.

    python scripts/scan_web.py --db out/cycle.duckdb \
        --repositories data/opendoar_domains.txt

Reads the institutions already stored by the OpenAlex collector, scans each
one's official domain and writes indicator 13 inputs back into the same store.

Touches no bibliographic source, so it is independent of the OpenAlex rate
limit and can run while that quota is exhausted.

Domains come from the ROR record where available; ``--domains`` supplies or
overrides them from a CSV of ``ror_id,domain``.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catrank import __version__                                   # noqa: E402
from catrank.config import load_config                            # noqa: E402
from catrank.connectors.webscan import (                          # noqa: E402
    CRITERIA_POINTS, RESCANNABLE, RegistryLists, dnssec_capability,
    network_control, normalise_domain, scan_domain, to_raw_inputs,
)
from catrank.db import Store                                      # noqa: E402


def load_domain_overrides(path: Path | None) -> dict[str, str]:
    if not path or not path.exists():
        return {}
    out: dict[str, str] = {}
    with path.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            ror = (row.get("ror_id") or "").strip().rsplit("/", 1)[-1]
            domain = normalise_domain(row.get("domain") or "")
            if ror and domain:
                out[ror] = domain
    return out



def print_summary(results: list[dict], report_name: str, written: int,
                  unmeasured: int, *, snapshot: str = "") -> None:
    """Coverage and TLS breakdown. Reusable so a saved report can be re-read."""
    print()
    print(f"scanned:    {len(results)}")
    print(f"written:    {written}")
    print(f"unmeasured: {unmeasured}")
    print(f"snapshot:   {snapshot}")
    print(f"report:     {report_name}")

    # ---- per-criterion coverage ------------------------------------------
    # "Checked and failed" and "never checked" both show up as zero points,
    # but they are not the same thing and §36 a) turns on the difference.
    print()
    print("Per-criterion coverage (§36 a):")
    print(f"  {'criterion':<20} {'points':>6} {'passed':>7} {'failed':>7} "
          f"{'UNMEASURED':>11}")
    partial: list[str] = []
    for name, points in CRITERIA_POINTS.items():
        values = [r["values"].get(name) for r in results]
        unmeasured_n = sum(1 for v in values if v is None)
        passed = sum(1 for v in values if v)
        failed = len(values) - passed - unmeasured_n
        flag = ""
        if unmeasured_n == len(values) and values:
            flag = "  <- nobody measured"
        elif 0 < unmeasured_n < len(values):
            flag = "  <- PARTIAL"
            partial.append(name)
        print(f"  {name:<20} {points:>6} {passed:>7} {failed:>7} "
              f"{unmeasured_n:>11}{flag}")

    if partial:
        print()
        print("WARNING: these criteria were measured for some universities and "
              "not others: " + ", ".join(partial) + ".")
        print("  Inside a criteria-sum indicator an unmeasured criterion scores "
              "zero, so a university the scanner could not reach is penalised "
              "for the scanner's failure rather than for its own configuration.")
        print("  Fix the scan (timeout, DNS, network) and rerun before "
              "publishing. See docs/KONNEKTORLAR.md.")

    # A criterion nobody could measure is harmless: everyone loses the same
    # points and Kref falls with them, so the relative order is untouched.

    grades: dict[str, int] = {}
    for r in results:
        grade = r["detail"].get("tls_grade") or "unreachable"
        grades[grade] = grades.get(grade, 0) + 1
    print()
    print("TLS grades: " + ", ".join(
        f"{g}={n}" for g, n in sorted(grades.items())
    ))
    bad = [r for r in results if r["detail"].get("tls_grade") == "F"]
    if bad:
        print(f"  {len(bad)} domains graded F. Reason recorded per domain in "
              f"{report_name}; the usual cause is an incomplete certificate "
              f"chain, which browsers hide but strict verification does not.")
        for r in bad[:5]:
            err = (r["detail"].get("tls") or {}).get("error", "")
            print(f"    {r['domain']}: {err[:90]}")




def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, default=ROOT / "out" / "cycle.duckdb")

    ap.add_argument("--repositories", type=Path, default=None,
                    help="OpenDOAR / ROAR domains, one per line")
    ap.add_argument("--domains", type=Path, default=None,
                    help="CSV of ror_id,domain to supply or override domains")
    ap.add_argument("--outdir", type=Path, default=ROOT / "out")
    ap.add_argument("--workers", type=int, default=8,
                    help="parallel scans; these are independent hosts, not one "
                         "rate-limited API")
    ap.add_argument("--timeout", type=int, default=12)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--no-oai-probe", action="store_true",
                    help="do not probe for OAI-PMH endpoints; the repository "
                         "criterion then depends entirely on --repositories")
    ap.add_argument("--no-retry", dest="retry_unmeasured", action="store_false",
                    help="skip the serial retry pass over domains left "
                         "incomplete by the parallel pass")
    ap.add_argument("--from-report", type=Path, default=None,
                    help="re-print the summary from a saved *_webscan.json "
                         "instead of scanning again")
    args = ap.parse_args()

    if not args.db.exists():
        print(f"store not found: {args.db}", file=sys.stderr)
        print("run scripts/collect_openalex.py first", file=sys.stderr)
        return 2

    cfg = load_config()
    cycle_id = str(cfg.s("cycle", "id"))
    args.outdir.mkdir(parents=True, exist_ok=True)

    if args.from_report:
        if not args.from_report.exists():
            print(f"report not found: {args.from_report}", file=sys.stderr)
            return 2
        saved = json.loads(args.from_report.read_text(encoding="utf-8"))
        print_summary(saved, args.from_report.name, len(saved), 0)
        return 0

    for flag, path, points in [("--repositories", args.repositories, 15)]:
        # Naming a file that is not there is a mistake worth stopping for: the
        # difference is whether a 15-point criterion is measured at all.
        if path is not None and not path.exists():
            print(f"{flag} list not found: {path.resolve()}", file=sys.stderr)
            print(f"That criterion is worth {points} points. See data/README.md "
                  f"for where to download it, or omit {flag} to record the "
                  f"criterion as unmeasured on purpose.", file=sys.stderr)
            return 2

    registries = RegistryLists.from_files(
        repositories=args.repositories
    )
    if not registries.repository_domains:
        print("no repository register supplied — the 15-point criterion will be "
              "measured by probing for an OAI-PMH interface directly "
              "(Appendix 3 allows either)")

    # A capability of this machine, not of the universities. If the DNSKEY
    # question cannot be asked at all, every domain looks like it has an
    # unmeasured criterion, the retry pass rescans all of them serially, and
    # nothing improves. Say it once and take the criterion out of the retry
    # comparison — the scan itself still records it as unmeasured, which is
    # the truth.
    dnssec_ok, dnssec_reason = dnssec_capability()
    rescannable = RESCANNABLE if dnssec_ok else tuple(
        n for n in RESCANNABLE if n != "dnssec"
    )
    if not dnssec_ok:
        print(f"DNSSEC cannot be measured on this machine: {dnssec_reason}")
        print("  That is a 15-point criterion. Install dnspython and re-run "
              "before these results are published — leaving it unmeasured "
              "penalises every university for our own setup.")

    # Before any domain is called unreachable, prove that this machine can
    # reach anything at all. Without the control, a scanner behind a broken
    # connection produces a full table of confident zeros.
    net_ok, net_reason = network_control()
    print(f"network control: {net_reason}")
    if not net_ok:
        print("REFUSING to scan: every 'unreachable' this run produced would "
              "be a statement about us, not about the universities (§28). "
              "Fix the connection and re-run.", file=sys.stderr)
        return 1

    overrides = load_domain_overrides(args.domains)

    with Store(args.db, actor="web-scanner") as store:
        rows = store.con.execute(
            # Ineligible organisations are not in the index, so scanning them
            # buys nothing and costs something: a closed university's dead
            # domain came back "unmeasured" and was counted against the run's
            # own §36 a) coverage, making our reach look worse than it is.
            """SELECT ror_id, name, domain FROM institutions
               WHERE cycle_id = ?
                 AND status NOT IN ('absorbed_into_parent', 'ineligible')
               ORDER BY ror_id""",
            [cycle_id],
        ).fetchall()

        targets: list[tuple[str, str, str]] = []
        missing_domain: list[str] = []
        for ror_id, name, domain in rows:
            chosen = overrides.get(ror_id) or normalise_domain(domain or "")
            if chosen:
                targets.append((ror_id, name, chosen))
            else:
                missing_domain.append(f"{ror_id}\t{name}")

        if args.limit:
            targets = targets[: args.limit]

        print(f"{len(targets)} domains to scan, {len(missing_domain)} institutions "
              f"have no domain on record")
        if not targets:
            print("nothing to scan: no institution carries a domain. Supply one "
                  "with --domains, or add the ROR connector so domains are "
                  "filled from the ROR record (§14 d).", file=sys.stderr)
            return 1

        collected_at = date.today()
        results = []
        written = 0
        unmeasured = 0
        nonexistent: list[str] = []

        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = {
                pool.submit(scan_domain, domain, registries,
                            timeout=args.timeout,
                            probe_oai=not args.no_oai_probe):
                    (ror_id, name, domain)
                for ror_id, name, domain in targets
            }
            for n, future in enumerate(as_completed(futures), 1):
                ror_id, name, domain = futures[future]
                try:
                    scan = future.result()
                except Exception as exc:                     # noqa: BLE001
                    print(f"[{n}/{len(targets)}] {domain}: scan failed — {exc}",
                          file=sys.stderr)
                    continue

                row = to_raw_inputs(ror_id, scan, collected_at=collected_at,
                                    registries=registries)
                if row is None:
                    unmeasured += 1
                    # "Unreachable" hid two different findings behind one word.
                    # A name the DNS root says does not exist is a §14 d)
                    # failure the university can be told about; a name we
                    # merely failed to look up is ours. Six of the eight
                    # cycle-0 "unreachable" domains were the first kind.
                    verdict = (scan.detail.get("tls", {}) or {}).get("resolution")
                    if verdict == "nxdomain":
                        nonexistent.append(f"{domain}\t{name}")
                        print(f"[{n}/{len(targets)}] {domain}: DOMAIN DOES NOT "
                              f"EXIST (NXDOMAIN) — §14 d) {name[:32]}")
                    elif verdict == "refused":
                        nonexistent.append(f"{domain}\t{name}\tlame delegation")
                        print(f"[{n}/{len(targets)}] {domain}: delegated but its "
                              f"nameservers do not answer — §14 d) {name[:26]}")
                    else:
                        print(f"[{n}/{len(targets)}] {domain}: we could not reach "
                              f"it; unmeasured, not a failure (§36 a)")
                else:
                    store.put_raw(cycle_id, row)
                    written += 1
                    grade = scan.detail.get("tls_grade", "—")
                    print(f"[{n}/{len(targets)}] {domain}: {scan.points:.0f}/100 "
                          f"(TLS {grade}) {name[:35]}")

                results.append({
                    "ror_id": ror_id, "name": name, "domain": domain,
                    "points": scan.points, "values": scan.as_inputs(),
                    "detail": scan.detail, "errors": scan.errors,
                })

        # ---- second pass over anything left unmeasured --------------------
        # Eight concurrent scans on one link will time out against a slow
        # server that answers perfectly well on its own. Recording that as
        # the university's gap would be charging them for our impatience, so
        # the leftovers are retried serially with a longer timeout before any
        # unmeasured value is committed.
        if args.retry_unmeasured:
            def gaps(values: dict) -> set[str]:
                return {n for n in rescannable if values.get(n) is None}

            stragglers = [r for r in results if gaps(r["values"])]
            if stragglers:
                long_timeout = args.timeout * 3
                print()
                print(f"retrying {len(stragglers)} domains with incomplete "
                      f"results, one at a time, {long_timeout}s timeout")
                by_domain = {r["domain"]: r for r in results}
                recovered = 0
                for r in stragglers:
                    scan = scan_domain(r["domain"], registries,
                                       timeout=long_timeout,
                                       probe_oai=not args.no_oai_probe)
                    before, after = gaps(r["values"]), scan.gaps(rescannable)
                    if not (before - after):
                        print(f"  {r['domain']}: still missing "
                              f"{', '.join(sorted(after))}")
                        continue

                    # Something improved, so this scan replaces the earlier one.
                    row = to_raw_inputs(r["ror_id"], scan,
                                        collected_at=collected_at,
                                        registries=registries)
                    if row is not None:
                        store.put_raw(cycle_id, row)
                    by_domain[r["domain"]].update({
                        "points": scan.points, "values": scan.as_inputs(),
                        "detail": scan.detail, "errors": scan.errors,
                    })
                    recovered += 1
                    fixed = ", ".join(sorted(before - after))
                    print(f"  {r['domain']}: recovered {fixed} — now "
                          f"{scan.points:.0f}/100")
                print(f"  {recovered} of {len(stragglers)} recovered")

        snap = store.freeze(
            cycle_id,
            config_paths=[ROOT / "config" / "indicators.yaml",
                          ROOT / "config" / "settings.yaml"],
            code_version=f"catrank {__version__}",
            note=f"web scan {collected_at.isoformat()}",
        )

    report = args.outdir / f"{cycle_id}_webscan.json"
    report.write_text(json.dumps(results, ensure_ascii=False, indent=2),
                      encoding="utf-8")

    print_summary(results, report.name, written, unmeasured,
                  snapshot=snap.snapshot_id)

    if nonexistent:
        path = args.outdir / f"{cycle_id}_domain_does_not_exist.tsv"
        path.write_text("\n".join(nonexistent), encoding="utf-8")
        print()
        print(f"§14 d): {len(nonexistent)} domains do not exist in DNS "
              f"-> {path.name}")
        for line in nonexistent:
            print(f"  {line}")
        print("  These are findings about the universities, not gaps in the "
              "scan, and §46 lets each of them be told in one sentence. "
              "Either the address in ROR is wrong or the university has no "
              "working domain; both are theirs to fix.")

    if missing_domain:
        path = args.outdir / f"{cycle_id}_no_domain.tsv"
        path.write_text("\n".join(missing_domain), encoding="utf-8")
        print(f"no domain:  {len(missing_domain)} -> {path.name}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
