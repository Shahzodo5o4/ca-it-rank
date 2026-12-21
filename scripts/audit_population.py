#!/usr/bin/env python3
"""Who is missing from the league — Nizom v5.1 §13, §14, §6.

    python scripts/audit_population.py --db out/cycle.duckdb --mailto you@example.uz

§14 defines the population from ROR: a ROR identifier is the sole condition of
entry, and §13 says every qualifying university is included whether it asked to
be or not.  The implementation does the opposite — it discovers candidates by
asking OpenAlex for institutions with a given country code, and only then looks
them up in ROR.

That inversion has already cost the index one university.  The successor record
for the Kostanay regional university carries no ``country_code`` in OpenAlex,
so it appeared in no country query, and its 439 publications were invisible.
The predecessor was found instead, with 114.  Nobody would have noticed if a
missing domain had not forced a look at the ROR record.

This script asks the question the right way round: take every ROR organisation
of type "education" in the covered countries, subtract the ones the store
already knows, and report what is left — with its OpenAlex publication count,
so the secretariat can see immediately whether an omission would have been a
scored participant or a developing one.

It writes nothing to the store.  Deciding to admit a university is a §13
matter, and the point of this run is to make the decision visible rather than
to take it automatically.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catrank.config import load_config                            # noqa: E402
from catrank.connectors.base import HttpSource                    # noqa: E402
from catrank.connectors.ror import API_V2, parse_record           # noqa: E402
from catrank.db import Store                                      # noqa: E402

OPENALEX = "https://api.openalex.org"


class EnumerationFailed(RuntimeError):
    """The list came back short. Never a finding, always a fault."""


ROR_DUMP_CONCEPT = "6347574"          # Zenodo concept record, always the latest
ROR_DUMP_PAGE = "https://zenodo.org/doi/10.5281/zenodo.6347574"


def load_ror_dump(path: Path, countries: Iterable[str]
                  ) -> tuple[dict[str, list[dict]], str]:
    """Read the ROR data dump and group education records by country.

    The API cannot enumerate. ``/organizations`` reports 126 education records
    for Uzbekistan and returns 94 of them across its pages, the same 94 on a
    second pass; the other 32 appear nowhere and nothing in the response says
    so. Paging is built for browsing, not for a census, and §13 needs a census:
    every qualifying university is in the index whether it applied or not.

    The dump is the right source for three separate reasons. It is complete.
    It is versioned, so the exact release goes into the snapshot and §29's
    independent recomputation starts from the same file rather than from
    whatever the API happens to serve that day. And it is CC0, which §10 asks
    for.
    """
    import zipfile

    path = Path(path)
    wanted = {c.upper() for c in countries}
    by_country: dict[str, list[dict]] = {c: [] for c in wanted}
    version = path.name

    def consume(records: Iterable[dict]) -> None:
        for record in records:
            types = [str(t).lower() for t in (record.get("types") or [])]
            if "education" not in types:
                continue
            for location in record.get("locations") or []:
                code = str((location.get("geonames_details") or {})
                           .get("country_code", "")).upper()
                if code in wanted:
                    by_country[code].append(record)
                    break

    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as archive:
            names = [n for n in archive.namelist() if n.endswith(".json")]
            if not names:
                raise EnumerationFailed(
                    f"{path.name} contains no JSON file: {archive.namelist()[:5]}")
            version = names[0]
            with archive.open(names[0]) as handle:
                consume(json.load(handle))
    else:
        consume(json.loads(path.read_text(encoding="utf-8")))

    return by_country, version


def ror_education(http: HttpSource, country: str, *, floor: int,
                  max_pages: int = 60, passes: int = 6
                  ) -> tuple[list[dict], str]:
    """Every ROR record of type education in one country.

    Two checks, and the second one is the one that matters.

    The first compares what came back against ROR's own ``number_of_results``.
    That check passed on the first run of this script while returning nothing
    at all, because the query was malformed and the server answered "0 results"
    — so the enumeration agreed with the server and the script concluded the
    league was complete. Comparing two numbers is worthless when both can be
    wrong in the same direction.

    The second is an absolute floor taken from data we already hold: the store
    contains N organisations from this country, every one of them carrying a
    ROR identifier of type Education. ROR must therefore return at least N. A
    smaller answer is not a small country; it is a broken query, and it raises
    rather than reporting.
    """
    out: list[dict] = []
    seen_ids: set[str] = set()
    expected: int | None = None

    # ROR's ordering is not stable across a paged enumeration: a record can
    # appear on two pages, and when it does another record appears on none.
    # Uzbekistan reports 126 education organisations; one full pass over all
    # seven pages returns 126 rows containing 113 distinct ones, so thirteen
    # universities are simply absent from the enumeration — with no error and
    # no gap in the page sequence to notice.
    #
    # Repeating the pass is crude and it works, because the reshuffling that
    # loses a record on one pass surfaces it on another. It terminates on its
    # own: either every record ROR counted has been seen, or a whole pass adds
    # nothing new and the shortfall is reported rather than hidden.
    for attempt in range(1, passes + 1):
        before = len(out)
        page = 1
        while page <= max_pages:
            # Only parameters ROR documents. An unrecognised one is answered
            # with an empty result set rather than an error, so a made-up
            # cache-busting key does not break the cache — it breaks the query
            # and reports the country as having no universities. That mistake
            # was made twice here: first with ``mailto``, then with a ``_pass``
            # counter added to work around the caching this loop needs to
            # avoid. The cache is switched off at the source instead (see
            # main()), which is where the decision belongs.
            payload, _ = http.get("/organizations", {
                "filter": f"country.country_code:{country.upper()},types:education",
                "page": page,
            })
            if expected is None:
                expected = int((payload or {}).get("number_of_results") or 0)
                print(f"  {country}: ROR reports {expected} education records")
            items = (payload or {}).get("items") or []
            if not items:
                break
            for item in items:
                key = str(item.get("id", "")).rsplit("/", 1)[-1]
                if key and key not in seen_ids:
                    seen_ids.add(key)
                    out.append(item)
            page += 1
            time.sleep(0.3)

        if expected and len(out) >= expected:
            break
        if len(out) == before:
            break   # a whole pass added nothing; more will not help
        print(f"  {country}: pass {attempt} reached {len(out)} of "
              f"{expected} — ROR repeated records across pages, retrying")

    if len(out) < floor:
        raise EnumerationFailed(
            f"{country}: ROR returned {len(out)} education records but the "
            f"store already holds {floor} organisations from this country, "
            f"each with a ROR id of type Education. The enumeration is at "
            f"fault, not the region — this run cannot say who is missing and "
            f"must not report that nobody is."
        )

    note = ""
    if expected is not None and len(out) != expected:
        note = (f"ROR reported {expected} records for {country}; repeated "
                f"passes reached {len(out)} distinct ones. The remaining "
                f"{expected - len(out)} are counted by the server and returned "
                f"by no page. Anything this run says about {country} is a "
                f"lower bound — the ROR data dump is the source that would "
                f"settle it")
    return out, note


def openalex_works(http: HttpSource, ror_id: str) -> tuple[int, str]:
    """Works count and display name for a ROR id, or (0, '') when absent."""
    try:
        payload, _ = http.get(f"/institutions/ror:{ror_id}")
    except Exception:                                          # noqa: BLE001
        return 0, ""
    if not payload:
        return 0, ""
    return int(payload.get("works_count") or 0), str(payload.get("display_name") or "")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, default=ROOT / "out" / "cycle.duckdb")
    ap.add_argument("--mailto", default="")
    ap.add_argument("--cache", type=Path, default=ROOT / "cache")
    ap.add_argument("--outdir", type=Path, default=ROOT / "out")
    ap.add_argument("--countries", nargs="*", default=None)
    ap.add_argument("--no-openalex", action="store_true",
                    help="skip the publication counts (much faster)")
    ap.add_argument("--ror-dump", type=Path, default=None,
                    help="the ROR data dump (.zip or .json). Defaults to the "
                         "newest data/*ror-data*.zip. Required for a complete "
                         "census: the API's paging returns only part of the "
                         "register and says nothing about the rest")
    args = ap.parse_args()

    if args.ror_dump is None:
        # Keep the archive as downloaded. The filename carries the release —
        # v2.11-2026-08-03 — and that string is the only thing that lets §29's
        # independent recomputation start from the same register we did.
        # Unzipping discards it into a directory name nobody records.
        found = sorted((ROOT / "data").glob("*ror-data*.zip")) + \
                sorted((ROOT / "data").glob("*ror-data*.json"))
        if found:
            args.ror_dump = found[-1]

    cfg = load_config()
    cycle_id = str(cfg.s("cycle", "id"))
    countries = args.countries or list(cfg.s("coverage", "countries",
                                             default=["UZ", "KZ", "KG", "TJ"]))
    args.outdir.mkdir(parents=True, exist_ok=True)

    with Store(args.db, actor="population-audit") as store:
        rows = store.con.execute(
            "SELECT ror_id, name, status, country FROM institutions "
            "WHERE cycle_id = ?", [cycle_id]).fetchall()
    known = {r[0]: (r[1], r[2]) for r in rows}
    floors: dict[str, int] = {}
    for _, _, _, country in rows:
        key = (country or "").upper()
        floors[key] = floors.get(key, 0) + 1
    print(f"store holds {len(known)} organisations for {cycle_id}: "
          + ", ".join(f"{c} {n}" for c, n in sorted(floors.items())))

    # No mailto for ROR. HttpSource appends it to every query, ROR documents
    # no such parameter, and the list endpoint answers an unrecognised one
    # with an empty result set instead of an error — which is how the first
    # run of this script came back with nothing and called it good news. The
    # contact address still reaches ROR: it is in the User-Agent.
    # Not cached, on purpose. This enumeration is repeated because ROR returns
    # a different subset each time; replaying the first attempt from disk would
    # make every later pass identical and guarantee the shortfall it exists to
    # close. Caching an unstable listing also stores a snapshot that is wrong
    # in a way nothing downstream can detect.
    ror = HttpSource(name="ror", base_url=API_V2, cache_dir=args.cache / "ror-list",
                     mailto=args.mailto, mailto_in_query=False,
                     polite_delay=0.3, use_cache=False)
    oa = HttpSource(name="openalex", base_url=OPENALEX,
                    cache_dir=args.cache / "openalex-audit",
                    mailto=args.mailto, polite_delay=0.15)

    missing: list[dict] = []
    warnings: list[str] = []
    seen_total = 0

    dump: dict[str, list[dict]] | None = None
    if args.ror_dump:
        if not args.ror_dump.exists():
            print(f"ROR dump not found: {args.ror_dump}", file=sys.stderr)
            return 2
        dump, dump_version = load_ror_dump(args.ror_dump, countries)
        # §25 wants the exact bytes identified, not just the filename: two
        # files can carry the same release string and differ.
        import hashlib
        digest = hashlib.sha256(args.ror_dump.read_bytes()).hexdigest()
        dump_release = args.ror_dump.name
        print(f"ROR data dump: {dump_release} ({dump_version})")
        print(f"  sha256 {digest[:16]}…  "
              + ", ".join(f"{c} {len(v)}" for c, v in sorted(dump.items())))
        warnings.append(f"population enumerated from the ROR data dump "
                        f"{dump_release} (sha256 {digest}), not the API — the "
                        f"API's paging returns only part of the register")
    else:
        print("no --ror-dump given: falling back to the API, which cannot "
              "enumerate completely. Download the dump from "
              f"{ROR_DUMP_PAGE} for a census that satisfies §13.",
              file=sys.stderr)

    for country in countries:
        if dump is not None:
            items, note = dump.get(country.upper(), []), ""
            floor = floors.get(country.upper(), 0)
            if len(items) < floor:
                print(f"\nSTOP — {country}: the dump holds {len(items)} "
                      f"education records and the store already has {floor} "
                      f"organisations from this country. Either the dump is "
                      f"older than the store or the filter is wrong; either "
                      f"way this run cannot say who is missing.",
                      file=sys.stderr)
                return 1
        else:
            try:
                items, note = ror_education(
                    ror, country, floor=floors.get(country.upper(), 0))
            except EnumerationFailed as exc:
                print(f"\nSTOP — {exc}", file=sys.stderr)
                return 1
        seen_total += len(items)
        if note:
            warnings.append(note)
            print(f"  WARNING {note}", file=sys.stderr)
        gap = [it for it in items
               if str(it.get("id", "")).rsplit("/", 1)[-1] not in known]
        print(f"{country}: ROR has {len(items)} education records, "
              f"{len(items) - len(gap)} already in the store, {len(gap)} not")

        for item in gap:
            record = parse_record(item)
            works, oa_name = (0, "")
            if not args.no_openalex:
                works, oa_name = openalex_works(oa, record.ror_id)
            missing.append({
                "ror_id": record.ror_id,
                "name": record.name,
                "country": country,
                "status": record.status,
                "domain": record.primary_domain,
                "openalex_works": works,
                "openalex_name": oa_name,
                "in_openalex": bool(oa_name),
            })

    missing.sort(key=lambda m: -m["openalex_works"])

    print()
    print(f"ROR education records across {', '.join(countries)}: {seen_total}")
    print(f"not in the store: {len(missing)}")

    # The threshold that matters: §15 needs PALL >= 10 IT publications, so an
    # organisation with fewer than ~10 works of any kind cannot become a
    # scored participant and its absence costs the league nothing. One with
    # hundreds is a different matter entirely.
    material = [m for m in missing if m["openalex_works"] >= 10]
    invisible = [m for m in missing if m["in_openalex"] and not m["openalex_works"]]

    # §18 puts a branch inside its parent, so one of these is not a new
    # participant but a correction to an existing one — and admitting it as a
    # university in its own right would count the same publications twice.
    import re as _re
    branches = [m for m in material
                if _re.search(r"\bbranch\b|filial|фили", m["name"], _re.I)]
    if branches:
        print(f"\n§18 — {len(branches)} of these name themselves as branches. "
              f"They belong inside a parent, not beside it:")
        for m in branches:
            print(f"  {m['openalex_works']:>7}  {m['ror_id']:<10} {m['name'][:52]}")

    if material:
        print(f"\nWOULD HAVE MATTERED — {len(material)} with 10 or more works "
              f"in OpenAlex:")
        for m in material[:40]:
            print(f"  {m['openalex_works']:>7}  {m['country']}  "
                  f"{m['ror_id']:<10} {m['name'][:46]}")
        if len(material) > 40:
            print(f"  ... and {len(material) - 40} more")
        print("  §13 admits every qualifying university whether it applied or "
              "not. Each of these needs a §14 screen and, if it passes, "
              "collection before the cycle can be called complete.")
    else:
        print("\nNo missing organisation reaches 10 works — the OpenAlex-first "
              "discovery happened to be complete for this cycle. That is a "
              "result about this cycle, not a property of the method.")

    if invisible:
        print(f"\n{len(invisible)} exist in OpenAlex with zero works — no loss, "
              f"but they confirm the records are reachable by ROR id even when "
              f"a country query misses them.")

    path = args.outdir / f"{cycle_id}_population_audit.json"
    path.write_text(json.dumps({
        "cycle": cycle_id,
        "countries": countries,
        "ror_education_records": seen_total,
        # The register this census was taken from, by name and by content.
        # §29 recomputes from the same file or it is not recomputing.
        "source": ("ror_data_dump" if dump is not None else "ror_api_paged"),
        "ror_dump": (args.ror_dump.name if dump is not None else None),
        "ror_dump_sha256": (digest if dump is not None else None),
        "in_store": len(known),
        "missing": missing,
        "material": len(material),
        "warnings": warnings,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nwrote {path.name}")
    print(f"ROR: {ror.stats}")
    if not args.no_openalex:
        print(f"OpenAlex: {oa.stats}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
