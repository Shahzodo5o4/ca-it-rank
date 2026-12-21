#!/usr/bin/env python3
"""Ask what the region actually produces — Nizom v5.1 §42, §44.

    python scripts/probe_denominators.py --mailto you@example.uz

Before an indicator is written off as "the region has none of this", the
denominator has to be known. Four of them are missing from the cycle, and each
one decides whether a published finding is about Central Asia or about our own
matching:

  * indicator 4 — thirteen CORE-ranked conference papers. Out of how many
    conference papers? Thirteen of twenty is a finding about the region;
    thirteen of eight hundred is a finding about the venue matcher.
  * indicator 7 — three qualifying software deposits. Out of how many Zenodo
    records of type software, before the publication-link condition?
  * indicator 5 vs 6 — how much of the open-access output sits in venues no
    register indexes.
  * indicator 8 — how many works carry a patent-family identifier at all.

Counts only. No institution is scored from this, nothing is written to the
store, and the numbers exist to be published beside the findings under §42 so
that a reader can check them.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catrank.config import load_config                            # noqa: E402
from catrank.connectors.base import HttpSource                    # noqa: E402
from catrank.connectors.openalex import API, ITScope              # noqa: E402

DEFAULT_SUBFIELDS = ROOT.parent / "openalex_probe" / "results" / "it_subfields.json"


def count(http: HttpSource, filt: str) -> int | None:
    """``meta.count`` for one filter, or None when the query fails."""
    try:
        payload, _ = http.get("works", {"filter": filt, "per-page": 1,
                                        "select": "id"})
    except Exception as exc:                                      # noqa: BLE001
        print(f"    query failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return None
    return int(((payload or {}).get("meta") or {}).get("count", 0))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mailto", required=True)
    ap.add_argument("--subfields", type=Path, default=DEFAULT_SUBFIELDS)
    ap.add_argument("--cache", type=Path, default=ROOT / "cache" / "denominators")
    ap.add_argument("--outdir", type=Path, default=ROOT / "out")
    args = ap.parse_args()

    cfg = load_config()
    countries = [str(c).lower() for c in cfg.s("coverage", "countries",
                                               default=["uz", "kz", "kg", "tj"])]
    year_from = int(cfg.s("cycle", "publication_period", "from"))
    year_to = int(cfg.s("cycle", "publication_period", "to"))
    scope = ITScope.from_json(args.subfields)
    args.outdir.mkdir(parents=True, exist_ok=True)

    http = HttpSource(name="openalex", base_url=API, cache_dir=args.cache,
                      mailto=args.mailto, polite_delay=0.2)

    base = (f"authorships.institutions.country_code:{'|'.join(countries)},"
            f"publication_year:{year_from}-{year_to}")
    it = base + f",primary_topic.subfield.id:{'|'.join(scope.subfield_ids)}"

    print(f"Region {'/'.join(c.upper() for c in countries)}, "
          f"{year_from}-{year_to}, {len(scope.subfield_ids)} IT subfields\n")

    rows: dict[str, int | None] = {}

    def ask(label: str, filt: str) -> int | None:
        n = count(http, filt)
        rows[label] = n
        print(f"  {label:<52} {n if n is not None else '—':>8}")
        return n

    print("SCOPE")
    all_works = ask("all works from the region", base)
    it_works = ask("of those, IT by subfield", it)

    print("\nINDICATOR 4 — the denominator behind '13 CORE-ranked papers'")
    conf = ask("IT works whose venue type is 'conference'",
               it + ",primary_location.source.type:conference")
    ask("IT works in a book series (venue not judgeable)",
        it + ",primary_location.source.type:book series")

    # Which venues those conference papers are actually in. This is the only
    # thing that separates the two readings of "13 out of 525": if the list is
    # local conferences that CORE has never ranked, the finding is about the
    # region; if it is well-known international conferences we failed to match,
    # the finding is about our matcher and 7 points were written off wrongly.
    print("\n  the venues behind those conference papers:")
    try:
        payload, _ = http.get("works", {
            "filter": it + ",primary_location.source.type:conference",
            "group_by": "primary_location.source.id",
            "per-page": 200,
        })
        groups = (payload or {}).get("group_by") or []
        rows["conference_venues"] = len(groups)
        for g in groups[:15]:
            print(f"    {int(g.get('count', 0)):>5}  "
                  f"{str(g.get('key_display_name') or '')[:62]}")
        if len(groups) > 15:
            print(f"    ... and {len(groups) - 15} more venues")
    except Exception as exc:                                      # noqa: BLE001
        print(f"    venue breakdown failed: {type(exc).__name__}: {exc}",
              file=sys.stderr)

    print("\nINDICATOR 5 vs 6 — open access and where it goes")
    ask("IT works, open access", it + ",open_access.is_oa:true")
    ask("IT works, in DOAJ-listed venues",
        it + ",primary_location.source.is_in_doaj:true")

    print("\nINDICATOR 7 — research software, before the publication-link test")
    ask("IT works hosted on Zenodo",
        it + ",primary_location.source.id:S4306402567")

    print("\nINDICATOR 8 — is there anything patent-shaped at all")
    ask("works of type 'patent' anywhere in the region",
        base + ",type:patent")

    path = args.outdir / "denominators.json"
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=2),
                    encoding="utf-8")

    print()
    if conf is not None:
        # 13 is what the cycle measured: 0 at A*, 2 at A, 11 at B.
        if conf == 0:
            print("No conference-type IT work in the region at all, so the "
                  "13 ranked papers cannot have come from this filter — check "
                  "the venue types the collector actually sees.")
        else:
            print(f"Indicator 4: 13 ranked out of {conf} conference papers "
                  f"= {13 / conf:.0%}. Compare with the share of conference "
                  f"papers that are CORE-ranked in a mature system; a very low "
                  f"share points at the matcher, a high one at the region.")
    print(f"wrote {path.name}")
    print(http.stats)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
