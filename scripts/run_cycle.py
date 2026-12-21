#!/usr/bin/env python3
"""Compute a cycle from a frozen store — Nizom v5.1 §31.

    python scripts/run_cycle.py --db out/cycle.duckdb

Reads whatever the connectors collected, verifies the snapshot, runs the eight
computation steps and writes the open data package (§43).  Separate from
collection on purpose: recomputation must be possible without touching the
network, which is what an independent third party does under §29.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catrank import __version__                                  # noqa: E402
from catrank.config import load_config                           # noqa: E402
from catrank.db import Store                                     # noqa: E402
from catrank.model import Institution, Status                    # noqa: E402
from catrank.pipeline import run_cycle, summary, to_json         # noqa: E402

CONFIG_FILES = [ROOT / "config" / "indicators.yaml", ROOT / "config" / "settings.yaml"]


def load_institutions(store: Store, cycle_id: str) -> list[Institution]:
    rows = store.con.execute(
        """SELECT ror_id, name, country, openalex_id, domain, status,
                  exclusion_reasons, bsk, it_share_pct, ta, pall
           FROM institutions
           WHERE cycle_id = ? AND status <> 'absorbed_into_parent'
           ORDER BY ror_id""",
        [cycle_id],
    ).fetchall()
    out = []
    for r in rows:
        out.append(Institution(
            ror_id=r[0], name=r[1], country=r[2], openalex_id=r[3] or "",
            domain=r[4] or "", status=Status(r[5]),
            exclusion_reasons=json.loads(r[6]) if r[6] else [],
            bsk=float(r[7]), it_share_pct=r[8], ta=r[9], pall=r[10],
        ))
    return apply_opt_outs(out)


OPT_OUT_FILE = ROOT / "data" / "opt_out.csv"


def apply_opt_outs(institutions: list[Institution]) -> list[Institution]:
    """``data/opt_out.csv`` dagi OTMlar jadvaldan chiqariladi (Status.OPT_OUT).

    Ular ball olmaydi va Kref ga kirmaydi. Fayl alohida saqlanadi, shunda
    ma'lumotlarni qayta yig'ish (status qayta yoziladi) qarorni bekor qilmaydi.
    """
    if not OPT_OUT_FILE.exists():
        return institutions
    import csv
    with OPT_OUT_FILE.open(encoding="utf-8") as f:
        rows = {r["ror_id"].strip(): r for r in csv.DictReader(f) if r.get("ror_id")}
    for inst in institutions:
        r = rows.get(inst.ror_id)
        if r:
            inst.status = Status.OPT_OUT
            reason = f"opt_out: {r.get('reason', '').strip()}"
            if reason not in inst.exclusion_reasons:
                inst.exclusion_reasons = [*inst.exclusion_reasons, reason]
    return institutions


CONFIRMED_ZEROS = ROOT / "data" / "confirmed_zeros.csv"


class ConfirmedZero(str):
    """A settled finding, and whether it blocks publication.

    Subclasses ``str`` so the reporting code that only wants the text keeps
    working, while ``bars_publication`` carries the part that has to be acted
    on. The distinction exists because the register already contained a row
    asserting "§42 bars publication until this register is filled" — and
    nothing enforced it. The cycle printed the sentence and carried on. A rule
    written in a data file and nowhere else is not a rule; it is a note to
    ourselves that reads like one.
    """

    bars_publication = False
    checked_on = ""

    def __new__(cls, text: str, *, bars: bool = False, checked_on: str = ""):
        obj = super().__new__(cls, text)
        obj.bars_publication = bars
        obj.checked_on = checked_on
        return obj


def load_confirmed_zeros(path) -> dict[tuple[int, str], "ConfirmedZero"]:
    """Population-wide zeros the secretariat has investigated and stands behind.

    A warning that fires every cycle with a known explanation is worse than no
    warning: it teaches the reader to skim past the whole section, including
    the line that matters. Recording the finding turns the repeat into a
    published statement — and it has to be published anyway, because §42
    requires the reason an indicator is inactive.
    """
    out: dict[tuple[int, str], str] = {}
    path = Path(path)
    if not path.exists():
        return out
    import csv as _csv
    with path.open(encoding="utf-8-sig", newline="") as fh:
        for row in _csv.DictReader(fh):
            try:
                indicator = int(str(row.get("indicator", "")).strip())
            except ValueError:
                continue
            name = (row.get("input") or "").strip()
            reason = (row.get("finding") or "").strip()
            checked = (row.get("checked_on") or "").strip()
            bars = (row.get("bars_publication") or "").strip().lower() in (
                "1", "yes", "true", "ha")
            if indicator and name:
                out[(indicator, name)] = ConfirmedZero(
                    f"{reason} ({checked})" if checked else reason,
                    bars=bars, checked_on=checked)
    return out


def report_publication_bars(raw, institutions) -> None:
    """Enforce the bars the confirmed-findings register declares.

    §42 lets the secretariat record that a settled finding is nonetheless a
    reason not to publish — typically because the finding is safe only while
    it holds for everyone. Indicator 7's S2 is the standing example: a floor of
    zero costs nobody anything while no university has declared an
    organisation account, and becomes a reward for answering the letter the
    moment one does.
    """
    confirmed = load_confirmed_zeros(CONFIRMED_ZEROS)
    barring = [(ind, name, text) for (ind, name), text in confirmed.items()
               if text.bars_publication]
    if not barring:
        return

    scored = {i.ror_id for i in institutions if i.scored}
    still: list[tuple[int, str, str]] = []
    for ind, name, text in barring:
        values = [r.values.get(name) for r in raw
                  if r.indicator_id == ind and r.institution in scored
                  and name in r.values]
        # The bar lifts by itself once the input stops being uniformly empty.
        if values and not any(values):
            still.append((ind, name, text))

    if not still:
        return
    print("\nSTOP — the confirmed-findings register bars publication:")
    for ind, name, text in still:
        print(f"  indicator {ind} / {name}: {text}")
    print("  This cycle may be recomputed and audited, but not published, "
          "until the condition above is resolved or the Committee amends the "
          "finding (§42).")


def report_mixed_treatment(raw, institutions) -> None:
    """Refuse to let half a league be measured one way and half another.

    Indicator 2 subtracts self-citations, and that pass is expensive enough to
    be interrupted by the source's daily quota. When it is, the store holds a
    mixture: some universities scored on citations net of their own, the rest
    on gross citations. The arithmetic cannot see the difference — both are
    just numbers in the C column — but the universities that were measured are
    penalised for having been reached first.

    This is not a rounding concern. Indicator 2 carries 14.4 points, and
    self-citation rates in this region run high enough to move a university
    several places. §28 makes it worse rather than better: the Rating Operator
    is in the same table, and "we ran out of quota" is not a defence anyone
    outside would accept.
    """
    scored = {i.ror_id for i in institutions if i.scored}
    gross, net = [], []
    for r in raw:
        if r.institution not in scored or r.indicator_id != 2:
            continue
        note = (r.provenance.note or "") if r.provenance else ""
        (gross if "self-citations not excluded" in note else net).append(r.institution)

    if not gross or not net:
        return
    print(f"\nSTOP — indicator 2 is measured two different ways in one league:")
    print(f"  {len(net)} universities scored on citations NET of self-citations")
    print(f"  {len(gross)} scored on GROSS citations, because the pass did not "
          f"reach them")
    print("  The two are not comparable, and the ones that were measured are "
          "the ones penalised. §42 bars publication of this cycle until the "
          "self-citation pass covers the whole league — rerun the collector "
          "with --resume once the source quota resets.")


BRANCH_WORDS = re.compile(r"\bbranch\b|filial|фили", re.IGNORECASE)


def report_branch_like_participants(institutions) -> None:
    """A record that calls itself a branch, scored beside its parent (§18).

    §18 measures a branch inside its parent, and the grouping that does it
    works from ROR's parent relationships. When ROR records none — which is
    common here — the branch is invisible to the grouping and enters the league
    on its own. The Jizzakh branch of the National University of Uzbekistan
    arrived exactly that way: held back from the explicit admission list by
    name, then found independently by discovery and scored with 41
    publications.

    Nothing is merged on the strength of a word in a name. A name is not an
    identifier, and a wrong merge deletes a university's row rather than
    misplacing a decimal. But it must not pass unnoticed either: if those
    publications also carry the parent's affiliation they are counted twice,
    which is the one arithmetic error §18 exists to prevent. So this names them
    and leaves the decision where §22 puts it.
    """
    flagged = [i for i in institutions
               if i.scored and BRANCH_WORDS.search(i.name or "")]
    if not flagged:
        return
    print("\n§18 — scored separately while naming themselves a branch:")
    for inst in flagged:
        print(f"  {inst.ror_id:<11} PALL={inst.pall or 0:<5} {inst.name[:56]}")
    print("  ROR records no parent for these, so the §18 grouping cannot see "
          "them. Either ROR is missing the relationship — in which case the "
          "correction belongs in the letter to ROR — or the institution is "
          "independent despite its name. Until the secretariat confirms which "
          "(§22), the publications may be counted twice.")


def report_weak_discrimination(result, *, floor: float = 0.25) -> None:
    """Name indicators that pass §36 c) and still barely separate anyone.

    §36 c) measures the share of values outside the single largest identical
    group. That catches the failure it was calibrated against — every
    university reporting the same number — and nothing else. An indicator that
    splits the league 55/55 scores exactly 50.0% and is admitted, while
    distinguishing two states.

    Indicator 13 is the live case: 50.9% under §36 c), and five distinct values
    across 110 universities. Fifty-four share one score and twenty-five share
    another, so for seventy-nine participants the indicator contributes exactly
    the same amount — while the §44 analysis shows it moves the table more per
    point of weight than any other. Both facts are true at once, and the reader
    of the published table can see neither.

    So the run reports the count of distinct values and the normalised entropy
    beside the rule's own number. Nothing is deactivated on this basis: §36 is
    the Nizom's test, not this script's, and changing what deactivates an
    indicator is a Committee decision (§37).
    """
    import math
    from collections import Counter

    rows = []
    for indicator_id in result.active_indicators:
        values = [round(s.indicator_scores.get(indicator_id, 0.0), 9)
                  for s in result.scores]
        if len(values) < 10:
            continue
        counts = Counter(values)
        n = len(values)
        share = len(counts) / n
        entropy = -sum((c / n) * math.log2(c / n) for c in counts.values())
        normalised = entropy / math.log2(n) if n > 1 else 0.0
        if normalised < floor or share < floor:
            rows.append((indicator_id, len(counts), n, max(counts.values()),
                         normalised))

    if not rows:
        return
    print("\nPasses §36 c) but barely discriminates:")
    for ind, distinct, n, largest, normalised in rows:
        print(f"  indicator {ind:>2}: {distinct} distinct values across {n} "
              f"universities; the largest group holds {largest} "
              f"({largest / n:.0%}); entropy {normalised:.0%} of maximum")
    print("  §36 c) only fails when one identical group dominates, so an "
          "indicator resolving the league into a handful of blocks passes it. "
          "This is a finding about the rule, not about the data, and §37 is "
          "where it would be changed.")


def report_dead_inputs(raw, institutions) -> None:
    """Warn where an active indicator rests on an input that is zero for all.

    §38 turns a missing value into a zero, which is right for one university
    that genuinely has none.  Applied to an input nobody has, it is a lie the
    arithmetic cannot detect: the indicator activates, takes its full weight
    under §37, and ranks everyone on the inputs that did arrive.

    That is not hypothetical.  Indicator 1 combines top-percentile counts with
    journal-quartile counts; without a Scimago table the quartile inputs are
    unmeasured, and an earlier version of the collector wrote them as zero.
    The store is append-only and ``--resume`` does not revisit an institution
    already present, so those zeros survive every later run.  The indicator
    then carries 14 points of the index while measuring half of what Appendix
    3 defines for it.

    A whole-population zero is almost never a fact about the region.  It is a
    source that did not load.
    """
    scored = {i.ror_id for i in institutions if i.scored}
    seen: dict[tuple[int, str], list[float]] = {}
    blank: dict[tuple[int, str], int] = {}
    for r in raw:
        if r.institution not in scored:
            continue
        for name, value in r.values.items():
            if value is not None:
                seen.setdefault((r.indicator_id, name), []).append(float(value))
            else:
                blank[(r.indicator_id, name)] = blank.get((r.indicator_id, name), 0) + 1

    # An input that is None for every university is invisible to everything
    # else in this report. It never enters ``seen``, so the whole-league zero
    # check cannot see it; and §36 a) coverage is computed per indicator, so an
    # indicator with five measured criteria and one unmeasurable one still
    # reads 100%. eduroam sat in exactly that blind spot: 25 of indicator 13's
    # 100 points, unmeasured for all 168 universities, and not one line of
    # output said so.
    never = sorted((ind, name, n) for (ind, name), n in blank.items()
                   if (ind, name) not in seen)
    if never:
        confirmed_now = load_confirmed_zeros(CONFIRMED_ZEROS)
        print("\nInputs never measured for anyone — the indicator still "
              "activates on the rest:")
        for ind, name, n in never:
            finding = confirmed_now.get((ind, name))
            mark = f"— {finding}" if finding else "<- NOT INVESTIGATED"
            print(f"  indicator {ind:>2}  {name:<18} unmeasured for all {n} "
                  f"{mark}")
        print("  Where this is a fact about the region rather than a gap in "
              "the collection, §37 should redistribute the criterion's points "
              "and §42 should publish why. Where it is a gap, the indicator is "
              "reporting a score out of a maximum nobody can reach.")

    dead = sorted(
        (ind, name, len(vals))
        for (ind, name), vals in seen.items()
        if vals and not any(vals) and name not in ("TA", "PALL")
    )
    if not dead:
        return

    confirmed = load_confirmed_zeros(CONFIRMED_ZEROS)
    open_items = [d for d in dead if (d[0], d[1]) not in confirmed]
    settled = [d for d in dead if (d[0], d[1]) in confirmed]

    if settled:
        print("\nZero across the whole league, investigated and confirmed:")
        for ind, name, n in settled:
            print(f"  indicator {ind:>2}  {name:<12} 0 for all {n} — "
                  f"{confirmed[(ind, name)]}")

    if not open_items:
        return
    print("\nWARNING — inputs that are zero for every scored university:")
    for ind, name, n in open_items:
        print(f"  indicator {ind:>2}  {name:<12} 0 for all {n}")
    print("  A population-wide zero is far more often a source that failed to "
          "load than a fact about the region. §38 converts it to a scored "
          "zero, so the indicator still activates and still takes its full "
          "weight. Check the collector's source for these before publishing.")
    print(f"  Once checked, record the finding in {CONFIRMED_ZEROS.name} so "
          f"the next cycle reports it as settled rather than as a question.")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--db", type=Path, default=ROOT / "out" / "cycle.duckdb")
    ap.add_argument("--outdir", type=Path, default=ROOT / "out")
    ap.add_argument("--iterations", type=int, default=1000)
    ap.add_argument("--snapshot", default=None,
                    help="verify this snapshot before computing")
    args = ap.parse_args()

    if not args.db.exists():
        print(f"store not found: {args.db}", file=sys.stderr)
        return 2

    cfg = load_config()
    cycle_id = str(cfg.s("cycle", "id"))
    args.outdir.mkdir(parents=True, exist_ok=True)

    with Store(args.db, actor="run-cycle") as store:
        if args.snapshot:
            ok = store.verify(args.snapshot, config_paths=CONFIG_FILES,
                              code_version=f"catrank {__version__}")
            print(f"snapshot {args.snapshot}: {'VERIFIED' if ok else 'MISMATCH'}")
            if not ok:
                print("§29: results must not be published when the recomputation "
                      "does not match. Stopping.", file=sys.stderr)
                return 1
        institutions = load_institutions(store, cycle_id)
        raw = store.latest_raw(cycle_id)

    if not institutions:
        print(f"no institutions stored for cycle {cycle_id}", file=sys.stderr)
        return 2

    result = run_cycle(cfg, institutions, raw, monte_carlo_iterations=args.iterations)
    print(summary(cfg, result))

    print("\nActivation (§36, §42):")
    for d in result.activation_report():
        mark = "ON " if d["active"] else "off"
        kref = f"{d['kref']:.4g}" if d["kref"] is not None else "—"
        print(f"  [{mark}] {d['indicator_id']:>2}  cov {d['coverage_share']:>6.1%}  "
              f"dist {d['distinct_share']:>6.1%}  Kref {kref}")

    report_branch_like_participants(institutions)
    report_weak_discrimination(result)
    report_mixed_treatment(raw, institutions)
    report_publication_bars(raw, institutions)
    report_dead_inputs(raw, institutions)

    results_path = args.outdir / f"{cycle_id}_results.json"
    results_path.write_text(to_json(cfg, result), encoding="utf-8")
    activation_path = args.outdir / f"{cycle_id}_activation.json"
    activation_path.write_text(
        json.dumps(result.activation_report(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"\nwrote {results_path.name}, {activation_path.name}")

    if not cfg.s("cycle", "publish_results"):
        print("\nREMINDER: this cycle is not published (Appendix 1).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
