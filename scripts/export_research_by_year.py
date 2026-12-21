"""Yillik IT nashrlar va iqtiboslarni frontend/PDF uchun eksport qilish.

Hamma qiymat pipeline ishlatgan haqiqiy manbalardan qayta hisoblanadi:

* Nashrlar  — out/cycle.duckdb -> linked_works (PALL aynan shu jadvaldan).
* Iqtiboslar — OpenAlex kesh javoblari (cache/openalex, collect_openalex.py
  yozgan). Har bir IT nashrning ``cited_by_count`` qiymati nashr yiliga
  qo'shiladi, so'ng o'z-o'zini iqtibos qilish (universitetning o'z
  ishlaridagi ``referenced_works``) shu nashr yilidan ayriladi — xuddi
  catrank/connectors/openalex.py dagi indikator 2 kabi.

Tekshiruv qoidalari (to'qima ma'lumot chiqmasligi uchun):
* ``pubs_verified``  — yillar yig'indisi == PALL (raw_values).
* ``cits_verified``  — yillar yig'indisi C (raw_values) dan ko'pi bilan
  max(2, 0.5 %) ga farq qiladi. Kesh bir nashrni turli kunlarda olgan bo'lishi
  mumkin, shuning uchun 1–2 iqtibos farq tabiiy; farq ``cits_diff`` da saqlanadi
  va hisobotda ochiq yoziladi.
Tekshiruvdan o'tmagan qator frontendda ko'rsatilmaydi.

Natija: web/src/data/research_by_year.json

Ishga tushirish:
    python scripts/export_research_by_year.py --cache cache/openalex
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web" / "src" / "data" / "research_by_year.json"
Y0, Y1 = 2021, 2025
def parse_filter(url: str) -> dict[str, str]:
    """`/works?filter=a:b,c:d&...` -> {"a": "b", "c": "d"} (tartibga bog'liq emas)."""
    from urllib.parse import parse_qs, urlparse
    f = (parse_qs(urlparse(url).query).get("filter") or [""])[0]
    out = {}
    for part in f.split(","):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k] = v
    return out


def oid_set(group: str) -> frozenset:
    # §18 bo'yicha filiallar bilan birga o'lchanganda lineage bir nechta ID bo'ladi: I1|I2
    return frozenset(re.findall(r"I\d+", group or ""))


def short(x: str) -> str:
    return str(x).rsplit("/", 1)[-1]


def load_cache(cache: Path):
    """Keshdan: (a) har bir nashrning cited_by_count versiyalari,
    (b) har bir tashkilot uchun iqtibos qiluvchi ishlar va ularning referenced_works."""
    versions: dict[str, list] = collections.defaultdict(list)   # wid -> [(mtime, cbc, is_main, oids, year)]
    citing: dict[frozenset, dict] = collections.defaultdict(dict) # oids -> {wid: [(mtime, refs)]}
    for f in os.listdir(cache):
        p = cache / f
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        res = d.get("results") or []
        if not res or not isinstance(res[0], dict):
            continue
        url = ((d.get("meta") or {}).get("x_query") or {}).get("url", "")
        mt = p.stat().st_mtime
        flt = parse_filter(url)
        if "cited_by_count" in res[0]:
            is_main = "citation_normalized_percentile" in res[0]
            oids = oid_set(flt.get("authorships.institutions.lineage", ""))
            for w in res:
                versions[short(w["id"])].append((mt, int(w.get("cited_by_count") or 0), is_main, oids, w.get("publication_year")))
        elif "referenced_works" in res[0]:
            lineage = flt.get("authorships.institutions.lineage")
            # indikator 2 dagi o'z-o'zini iqtibos o'tishi: publication_year:2021-<joriy yil>
            if not lineage or not flt.get("publication_year", "").startswith(f"{Y0}-"):
                continue
            for w in res:
                refs = [short(r) for r in (w.get("referenced_works") or [])]
                citing[oid_set(lineage)].setdefault(short(w["id"]), []).append((mt, refs))
    return versions, citing


def pick_cbc(vers: list, oids: frozenset) -> int:
    """Shu tashkilotning asosiy yig'imidagi eng so'nggi qiymat."""
    own = [v for v in vers if v[2] and v[3] == oids] or [v for v in vers if v[2] and oids & v[3]] or [v for v in vers if v[2]] or vers
    return max(own, key=lambda v: v[0])[1]


def citing_for(citing: dict, oid: str) -> tuple[frozenset, dict]:
    """Tashkilot uchun iqtibos qiluvchi ishlar: uni o'z ichiga olgan eng keng lineage to'plami."""
    keys = [k for k in citing if oid in k]
    if not keys:
        return frozenset(), {}
    key = max(keys, key=len)
    return key, citing[key]


def latest_raw(con, name: str) -> dict[str, float]:
    return dict(con.execute(
        """
        SELECT ror_id, value FROM (
          SELECT *, row_number() OVER (PARTITION BY ror_id ORDER BY version DESC, recorded_at DESC) rn
          FROM raw_values
          WHERE input_name = ? AND indicator_id = (SELECT min(indicator_id) FROM raw_values WHERE input_name = ?)
        ) WHERE rn = 1
        """, [name, name]).fetchall())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(ROOT / "out" / "cycle.duckdb"))
    ap.add_argument("--cache", default=str(ROOT / "cache" / "openalex"))
    a = ap.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "cycle.duckdb"
        shutil.copy(a.db, db)
        con = duckdb.connect(str(db), read_only=True)
        links = con.execute(
            "SELECT ror_id, work_id, publication_year FROM linked_works WHERE publication_year BETWEEN ? AND ?",
            [Y0, Y1]).fetchall()
        oids = {r: short(o or "") for r, o in con.execute("SELECT ror_id, openalex_id FROM institutions").fetchall()}
        pall, cits = latest_raw(con, "PALL"), latest_raw(con, "C")
        con.close()

    versions, citing = load_cache(Path(a.cache))

    works_by_ror: dict[str, dict[str, int]] = collections.defaultdict(dict)
    year_mismatch = 0
    for ror, wid, year in links:
        w = short(wid)
        works_by_ror[ror][w] = int(year)
        cy = {v[4] for v in versions.get(w, [])}
        if cy and year not in cy:
            year_mismatch += 1

    out, n_pub, n_cit, missing_cache = {}, 0, 0, 0
    for ror in sorted(set(pall) | set(works_by_ror)):
        ws = works_by_ror.get(ror, {})
        pubs = {str(y): 0 for y in range(Y0, Y1 + 1)}
        for y in ws.values():
            pubs[str(y)] += 1
        pubs_ok = ror in pall and sum(pubs.values()) == int(pall[ror])

        oid = oids.get(ror, "")
        oidkey, cpages = citing_for(citing, oid)
        gross = {str(y): 0 for y in range(Y0, Y1 + 1)}
        have_all = True
        for w, y in ws.items():
            if w not in versions:
                have_all = False
                missing_cache += 1
                continue
            gross[str(y)] += pick_cbc(versions[w], oidkey or frozenset([oid]))
        selfc = {str(y): 0 for y in range(Y0, Y1 + 1)}
        for _wid, vs in cpages.items():
            for ref in max(vs, key=lambda v: v[0])[1]:
                if ref in ws:
                    selfc[str(ws[ref])] += 1
        net = {y: gross[y] - selfc[y] for y in gross}
        diff = sum(net.values()) - int(cits[ror]) if ror in cits else None
        cits_ok = (bool(ws) and have_all and bool(cpages) and diff is not None
                   and abs(diff) <= max(2, round(0.005 * int(cits[ror]))))

        out[ror] = {
            "pubs": pubs if ws else None,
            "pubs_verified": pubs_ok,
            "cits": net if cits_ok else None,
            "cits_verified": cits_ok,
            "cits_diff": diff if cits_ok else None,
        }
        n_pub += pubs_ok
        n_cit += cits_ok

    OUT.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{len(out)} tashkilot -> {OUT}")
    print(f"  nashrlar tekshiruvdan o'tdi: {n_pub}; iqtiboslar: {n_cit}")
    print(f"  keshda topilmagan nashr: {missing_cache}; yil nomuvofiqligi: {year_mismatch}")


if __name__ == "__main__":
    main()
