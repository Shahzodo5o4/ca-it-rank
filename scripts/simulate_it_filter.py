"""IT filtri simulyatsiyasi: OpenAlex keshidan openalex indikatorlari kirish
qiymatlarini qayta hisoblaydi (tarmoqqa chiqmaydi).

  A — hozirgi qoida: maqolaning istalgan mavzusi (asosiy yoki qo'shimcha) IT
  B — faqat asosiy mavzu IT

Natija: JSON {ror_id: {"A": {...}, "B": {...}, "meta": {...}}}
    python scripts/simulate_it_filter.py --db <copy> --cache <openalex cache> --out sim.json
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import duckdb  # noqa: E402

from catrank.connectors.conferences import load_core_by_year  # noqa: E402
from catrank.connectors.integrity import IntegrityRegisters  # noqa: E402
from catrank.connectors.openalex import (  # noqa: E402
    InstitutionMeasurement, ITScope, OpenAlexConnector, to_raw_inputs,
)
from catrank.connectors.scimago import load_scimago_by_year  # noqa: E402


def _no_net(*a, **k):
    raise RuntimeError("simulyatsiya tarmoqqa chiqmaydi")


socket.socket.connect = _no_net  # type: ignore

SUBFIELDS = ROOT.parent / "openalex_probe" / "results" / "it_subfields.json"


def short(x) -> str:
    return str(x or "").rsplit("/", 1)[-1]


def filt(url: str) -> dict:
    f = (parse_qs(urlparse(url).query).get("filter") or [""])[0]
    return dict(p.split(":", 1) for p in f.split(",") if ":" in p)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--cache", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    scope = ITScope.from_json(SUBFIELDS)
    it_ids = set(scope.id_set)
    scimago = load_scimago_by_year({y: ROOT / "data" / f"scimagojr_{y}.csv" for y in range(2021, 2026)})
    core = load_core_by_year(sorted((ROOT / "data").glob("core_ranking*.csv")))
    integrity = IntegrityRegisters.from_files(retractions=ROOT / "data" / "retraction_watch.csv")
    top = set(json.loads((ROOT / "out" / "cycle-0_top500_organisations.json").read_text()))
    conn = OpenAlexConnector(cache_dir=a.cache, mailto="offline", it_scope=scope,
                             year_from=2021, year_to=2025, scimago=scimago, core=core,
                             integrity=integrity, top_org_ids=top, ta_min_works=2,
                             ta_variants=[1, 2, 3])

    main_pages: dict[str, dict[str, tuple[float, dict]]] = defaultdict(dict)
    citing: dict[str, dict[str, tuple[float, list]]] = defaultdict(dict)
    for f in os.listdir(a.cache):
        p = Path(a.cache) / f
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        res = d.get("results") or []
        if not res or not isinstance(res[0], dict):
            continue
        fl = filt(((d.get("meta") or {}).get("x_query") or {}).get("url", ""))
        lin = fl.get("authorships.institutions.lineage")
        if not lin:
            continue
        mt = p.stat().st_mtime
        if "topics.subfield.id" in fl and fl.get("publication_year") == "2021-2025" and "authorships" in res[0]:
            for w in res:
                k = short(w["id"])
                if k not in main_pages[lin] or main_pages[lin][k][0] < mt:
                    main_pages[lin][k] = (mt, w)
        elif "referenced_works" in res[0] and fl.get("publication_year", "").startswith("2021-"):
            for w in res:
                k = short(w["id"])
                if k not in citing[lin] or citing[lin][k][0] < mt:
                    citing[lin][k] = (mt, [short(r) for r in (w.get("referenced_works") or [])])

    con = duckdb.connect(a.db, read_only=True)
    insts = con.execute("""SELECT ror_id, name, country, openalex_id FROM institutions
                           WHERE cycle_id='cycle-0' AND status='participant'""").fetchall()
    linked = defaultdict(set)
    for r, w in con.execute("SELECT ror_id, work_id FROM linked_works").fetchall():
        linked[r].add(w)
    con.close()

    out = {}
    for ror, name, country, oa in insts:
        oid = short(oa)
        keys = [k for k in main_pages if oid in k.split("|")]
        if not keys:
            out[ror] = {"error": "kesh topilmadi"}
            continue
        lin = max(keys, key=len)
        group = lin.split("|")
        works = [w for _, w in main_pages[lin].values()]
        res = {}
        for scen in ("A", "B"):
            m = InstitutionMeasurement(ror_id=ror, openalex_id=group[0], name=name, country=country,
                                       quartiles_available=conn.scimago.available,
                                       core_available=conn.core.available)
            aw, ys, itw, orc = Counter(), set(), set(), {}
            for w in works:
                if not scope.is_it_work(w):
                    continue
                k = short(w["id"])
                doi = (w.get("doi") or "").lower().replace("https://doi.org/", "")
                retracted = integrity.is_retracted(doi=doi, openalex_flag=bool(w.get("is_retracted")))
                if k not in linked[ror] and not retracted:
                    continue          # filial oynasidan tashqari (o'lchovda ham chiqarilgan)
                if scen == "B":
                    prim = short(((w.get("primary_topic") or {}).get("subfield") or {}).get("id"))
                    if prim not in it_ids:
                        continue
                conn._accumulate(m, w, group[0], set(), aw, ys, itw, orc, extra_ids=set(group[1:]))
            m.pall = len(itw)
            for t in (1, 2, 3):
                m.ta_variants[t] = sum(1 for c in aw.values() if c >= t)
            m.ta = m.ta_variants[2]
            m.authors_with_orcid = sum(1 for v in orc.values() if v)
            m.self_citations = sum(1 for _, refs in citing.get(lin, {}).values() for r in refs if r in itw)
            vals = {}
            for row in to_raw_inputs(m, collected_at=date.today(), source_version="sim", query="sim"):
                for kk, vv in row.values.items():
                    vals.setdefault(kk, vv)
                    vals[f"{row.indicator_id}:{kk}"] = vv
            res[scen] = vals
        out[ror] = res
    Path(a.out).write_text(json.dumps(out, indent=1))
    print(f"{len(out)} ta ishtirokchi -> {a.out}")


if __name__ == "__main__":
    main()
