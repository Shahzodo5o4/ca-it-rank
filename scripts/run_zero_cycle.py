#!/usr/bin/env python3
"""Run the zero cycle end to end over the 2026-07-28 calibration measurement.

    python scripts/run_zero_cycle.py [--iterations 1000] [--db out/catrank.duckdb]

The zero cycle is a technical trial: Appendix 1 states its results are NOT
published, only each university's own linkage report is sent to it.  This
script therefore writes to ``out/`` and prints a diagnostic summary.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catrank import __version__                              # noqa: E402
from catrank.config import load_config                       # noqa: E402
from catrank.db import Store                                 # noqa: E402
from catrank.io.probe_csv import load_probe                   # noqa: E402
from catrank.model import Status                              # noqa: E402
from catrank.pipeline import run_cycle, summary, to_json      # noqa: E402

PROBE_CSV = ROOT.parent / "openalex_probe" / "results" / "natijalar.csv"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--probe", type=Path, default=PROBE_CSV)
    ap.add_argument("--db", type=Path, default=None,
                    help="store path; defaults to a scratch directory. DuckDB "
                         "needs to create and remove a WAL file, which some "
                         "synced or mounted folders disallow.")
    ap.add_argument("--iterations", type=int, default=1000)
    ap.add_argument("--outdir", type=Path, default=ROOT / "out")
    ap.add_argument("--export-db", action="store_true",
                    help="copy the store into --outdir when the run finishes")
    args = ap.parse_args()

    if not args.probe.exists():
        print(f"measurement file not found: {args.probe}", file=sys.stderr)
        return 2

    cfg = load_config()
    cycle_id = str(cfg.s("cycle", "id"))
    args.outdir.mkdir(parents=True, exist_ok=True)

    scratch: tempfile.TemporaryDirectory | None = None
    if args.db is None:
        scratch = tempfile.TemporaryDirectory(prefix="catrank-")
        db_path = Path(scratch.name) / "catrank.duckdb"
    else:
        db_path = args.db
        if db_path.exists():
            try:
                db_path.unlink()
            except OSError as exc:
                # The store is append-only and the snapshot hashes only the
                # effective (latest) rows, so re-running over an existing file
                # is safe — it just grows the version history.
                print(f"note: keeping existing store ({exc.strerror}); "
                      f"raw values will be appended as new versions")

    institutions, raw_inputs = load_probe(args.probe)
    print(f"loaded {len(institutions)} institutions, {len(raw_inputs)} raw records")

    # ---- store, then freeze (§25) ---------------------------------------
    with Store(db_path, actor="zero-cycle-script") as store:
        store.put_institutions(cycle_id, institutions)
        for ri in raw_inputs:
            store.put_raw(cycle_id, ri)

        snap = store.freeze(
            cycle_id,
            config_paths=[ROOT / "config" / "indicators.yaml",
                          ROOT / "config" / "settings.yaml"],
            code_version=f"catrank {__version__}",
            note="zero cycle over the 2026-07-28 OpenAlex measurement",
        )
        print(f"snapshot {snap.snapshot_id}")
        print(f"  sha256 {snap.sha256}")
        print(f"  rows   {snap.row_count}")
        assert store.verify(
            snap.snapshot_id,
            config_paths=[ROOT / "config" / "indicators.yaml",
                          ROOT / "config" / "settings.yaml"],
            code_version=f"catrank {__version__}",
        ), "snapshot failed its own verification"

        stored_raw = store.latest_raw(cycle_id)

    # ---- compute (§31) ---------------------------------------------------
    result = run_cycle(cfg, institutions, stored_raw,
                       monte_carlo_iterations=args.iterations)

    print()
    print(summary(cfg, result))
    print()
    print("Activation decisions (§36, §42):")
    for d in result.activation_report():
        mark = "ON " if d["active"] else "off"
        kref = f"{d['kref']:.4g}" if d["kref"] is not None else "—"
        print(f"  [{mark}] indicator {d['indicator_id']:>2}  "
              f"coverage {d['coverage_share']:>6.1%}  "
              f"distinct {d['distinct_share']:>6.1%}  Kref {kref}")
        for reason in d["reasons"]:
            print(f"          {reason}")

    print()
    print("Effective weights after §37:")
    for ind_id in sorted(result.weighting.indicator_weights):
        nominal = cfg.indicator(ind_id).max_score
        eff = result.weighting.indicator_weights[ind_id]
        print(f"  indicator {ind_id:>2}: {nominal:>5.2f} -> {eff:>6.2f}")

    ordered = result.ordered_scores(cfg)
    names = {i.ror_id: i.name for i in institutions}
    print()
    print(f"Top 15 by total score (quartile groups only — no exact ranks, §40):")
    for s in ordered[:15]:
        ci = (f"[{s.ci_low:.1f}, {s.ci_high:.1f}]"
              if s.ci_low is not None else "—")
        print(f"  Q{s.quartile}  {s.total:6.2f}  {ci:>16}  "
              f"{names.get(s.institution, s.institution)[:48]}")

    # ---- outputs ---------------------------------------------------------
    results_path = args.outdir / f"{cycle_id}_results.json"
    results_path.write_text(to_json(cfg, result), encoding="utf-8")

    csv_path = args.outdir / f"{cycle_id}_results.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        import csv as _csv
        w = _csv.writer(fh)
        active = result.active_indicators
        w.writerow(["ror_id", "name", "country", "status", "total",
                    "ci_low", "ci_high", "quartile"]
                   + [f"I{i}" for i in active])
        by_ror = {i.ror_id: i for i in institutions}
        for s in ordered:
            inst = by_ror[s.institution]
            w.writerow([
                inst.ror_id, inst.name, inst.country, inst.status.value,
                round(s.total, 4),
                None if s.ci_low is None else round(s.ci_low, 4),
                None if s.ci_high is None else round(s.ci_high, 4),
                s.quartile,
            ] + [round(s.indicator_scores.get(i, 0.0), 4) for i in active])

    activation_path = args.outdir / f"{cycle_id}_activation.json"
    activation_path.write_text(
        json.dumps(result.activation_report(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    if args.export_db:
        try:
            shutil.copy2(db_path, args.outdir / db_path.name)
            print(f"exported store to {args.outdir / db_path.name}")
        except OSError as exc:
            print(f"could not export the store: {exc}", file=sys.stderr)
    if scratch is not None:
        scratch.cleanup()

    developing = [i for i in institutions if i.status is Status.DEVELOPING]
    print()
    print(f"wrote {results_path.name}, {csv_path.name}, {activation_path.name}")
    print(f"developing participants (no score, §15): {len(developing)}")
    if not cfg.s("cycle", "publish_results"):
        print()
        print("REMINDER: Appendix 1 — zero cycle results are NOT published. "
              "Only per-university linkage reports may be sent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
