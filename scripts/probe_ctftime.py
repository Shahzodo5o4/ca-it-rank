#!/usr/bin/env python3
"""Ask CTFtime what it actually stores about a team — Nizom v5.1 §22, §24.

    python scripts/probe_ctftime.py --mailto you@example.uz

Indicator 9 counts teams in the CTFtime global top 500 (A3), and the whole
question for the connector is whether CTFtime records *which university* a
team belongs to.  The v5.1 text assumes it does not, and the competitions
connector was built on that assumption — declared by the university, verified
against CTFtime's rating.

An assumption in a methodology document is worth exactly as much as the check
behind it, so this probe prints every field CTFtime returns for the region's
ranked teams.  If an affiliation field turns out to exist, A3 can be measured
from the source and §22 stops being needed for it; if it does not, the
assumption is now evidenced rather than asserted, and that evidence belongs in
the §42 publication.

Reads nothing from the store and writes nothing to it.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catrank.connectors.base import HttpSource                    # noqa: E402
from catrank.connectors.competitions import CTFTIME_API           # noqa: E402

# The four covered countries, as CTFtime spells them.
COUNTRIES = ("UZ", "KZ", "KG", "TJ")

# Fields that would let a team be attributed without a §22 declaration.
ATTRIBUTION_FIELDS = ("academic", "affiliation", "university", "school",
                      "institution", "organization", "organisation", "email")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mailto", default="")
    ap.add_argument("--years", type=int, nargs="*",
                    default=[2021, 2022, 2023, 2024, 2025])
    ap.add_argument("--cache", type=Path, default=ROOT / "cache" / "ctftime")
    ap.add_argument("--outdir", type=Path, default=ROOT / "out")
    args = ap.parse_args()
    args.outdir.mkdir(parents=True, exist_ok=True)

    http = HttpSource(name="ctftime", base_url=CTFTIME_API,
                      cache_dir=args.cache, mailto=args.mailto,
                      polite_delay=1.0, max_attempts=3, backoff_start=10.0,
                      max_wait=90.0)

    # 1. What does a team record look like at all?
    print("=== one team record, every field ===")
    sample_id = None
    found: dict[int, list[dict]] = {}

    for year in args.years:
        try:
            payload, _ = http.get(f"/api/v1/top/{year}/", {"limit": 500})
        except Exception as exc:                                # noqa: BLE001
            print(f"{year}: {type(exc).__name__}: {exc}", file=sys.stderr)
            continue
        teams = (payload or {}).get(str(year)) or (
            payload if isinstance(payload, list) else [])
        found[year] = teams
        if teams and sample_id is None:
            sample_id = str(teams[0].get("team_id") or "")

    if sample_id:
        try:
            record, _ = http.get(f"/api/v1/teams/{sample_id}/")
            print(json.dumps(record, indent=1, ensure_ascii=False)[:2500])
            print()
            print("keys:", sorted(record))
            present = [f for f in ATTRIBUTION_FIELDS if f in record]
            print(f"attribution-capable fields present: {present or 'NONE'}")
        except Exception as exc:                                # noqa: BLE001
            print(f"team {sample_id}: {type(exc).__name__}: {exc}",
                  file=sys.stderr)

    # 2. How long is the "top 500" the connector verifies against?
    #
    # This matters more than it looks. verify() rejects a declared placing that
    # is not in the list it fetched, so if CTFtime caps the response at 100 the
    # connector silently checks a top-100 rule while Appendix 3 defines a
    # top-500 one — and rejects four fifths of the true placings as false
    # claims. A limit parameter the server ignores is worse than one it
    # refuses, because nothing in the response says so.
    print()
    print("=== how many rows does the global list actually return? ===")
    for year, teams in sorted(found.items()):
        note = "" if len(teams) >= 500 else "   <-- SHORTER THAN THE §9 RULE"
        print(f"  {year}: {len(teams)} rows{note}")

    # 3. The region's teams. The global list carries no country, so it has to
    #    be asked per country; the team record then carries the yearly
    #    rating_place directly, which is what A3 is defined on.
    print()
    print("=== ranked teams from the covered countries ===")
    rows = []
    for country in COUNTRIES:
        try:
            payload, _ = http.get(f"/api/v1/top-by-country/{country}/")
        except Exception as exc:                                # noqa: BLE001
            print(f"  {country}: {type(exc).__name__}: {exc}", file=sys.stderr)
            continue
        teams = payload if isinstance(payload, list) else (
            (payload or {}).get(country) or [])
        if not teams:
            print(f"  {country}: no ranked teams at all")
            continue
        for team in teams:
            team_id = str(team.get("team_id") or team.get("id") or "")
            try:
                detail, _ = http.get(f"/api/v1/teams/{team_id}/")
            except Exception as exc:                            # noqa: BLE001
                detail = {"_error": f"{type(exc).__name__}: {exc}"}
            attribution = {f: detail.get(f) for f in ATTRIBUTION_FIELDS
                           if detail.get(f) not in (None, "", [], {}, False)}
            places = {y: (v or {}).get("rating_place")
                      for y, v in (detail.get("rating") or {}).items()
                      if y.isdigit() and int(y) in set(args.years)
                      and (v or {}).get("rating_place")}
            qualifying = {y: p for y, p in places.items() if p <= 500}
            rows.append({"country": country, "team_id": team_id,
                         "name": detail.get("name") or team.get("team_name"),
                         "academic": detail.get("academic"),
                         "rating_places": places,
                         "top500_years": qualifying,
                         "attribution": attribution})
            print(f"  {country}  {team_id:<8} "
                  f"{str(detail.get('name') or '')[:26]:<26} "
                  f"academic={str(detail.get('academic')):<5} "
                  f"top500={qualifying or '{}'}  "
                  f"{attribution or '— no university named'}")

    path = args.outdir / "ctftime_probe.json"
    path.write_text(json.dumps(rows, indent=2, ensure_ascii=False),
                    encoding="utf-8")
    print()
    print(f"{len(rows)} ranked teams in the region -> {path.name}")
    qualifying = [r for r in rows if r["top500_years"]]
    academic = [r for r in rows if r["academic"]]
    print(f"  in the global top 500 in {min(args.years)}-{max(args.years)}: "
          f"{len(qualifying)}")
    print(f"  flagged academic by CTFtime: {len(academic)}")
    if rows and not any(r["attribution"] for r in rows):
        print()
        print("CTFtime has an 'academic' boolean and no university field. It "
              "can tell us a team is a student team; it cannot tell us whose. "
              "So §22 declaration stands for A3 — and this run is the evidence "
              "for saying so under §42, rather than an assumption.")
    print(http.stats)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
