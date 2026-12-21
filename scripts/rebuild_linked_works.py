"""linked_works (§43) jadvalida ro'yxati yo'q ishtirokchilar uchun uni OpenAlex
keshidan tiklash.

Ba'zi OTMlar linked_works jadvali paydo bo'lishidan oldin o'lchangan, shuning
uchun ularning PALL qiymati bor, lekin nashrlar ro'yxati yo'q. Skript keshdagi
aynan shu o'lchov so'rovining (lineage + IT subfield + 2021–2025) sahifalarini
o'qiydi, connector bilan bir xil qoidani qo'llaydi (IT nashr, retracted
chiqariladi) va natija raw_values dagi PALL ga TENG bo'lsagina yozadi.

    python scripts/rebuild_linked_works.py --db out/cycle.duckdb --cache cache/openalex [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from catrank.connectors.integrity import IntegrityRegisters  # noqa: E402
from catrank.connectors.openalex import ITScope  # noqa: E402
from catrank.db import Store  # noqa: E402

SUBFIELDS = ROOT.parent / "openalex_probe" / "results" / "it_subfields.json"


def short(x: str) -> str:
    return str(x).rsplit("/", 1)[-1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(ROOT / "out" / "cycle.duckdb"))
    ap.add_argument("--cache", default=str(ROOT / "cache" / "openalex"))
    ap.add_argument("--cycle", default="cycle-0")
    ap.add_argument("--retractions", default=str(ROOT / "data" / "retraction_watch.csv"))
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    scope = ITScope.from_json(SUBFIELDS)
    integrity = IntegrityRegisters.from_files(retractions=a.retractions)
    store = Store(a.db)
    con = store.con
    missing = con.execute(
        """SELECT i.ror_id FROM institutions i
           WHERE i.cycle_id = ? AND i.status = 'participant' AND COALESCE(i.pall, 0) > 0
             AND NOT EXISTS (SELECT 1 FROM linked_works l
                             WHERE l.cycle_id = i.cycle_id AND l.ror_id = i.ror_id)""",
        [a.cycle]).fetchall()
    missing = sorted({r[0] for r in missing})
    print(f"ro'yxati yo'q ishtirokchilar: {missing}")

    # Keshdan: IT o'lchov so'rovi (lineage -> ishlar)
    pages: dict[str, dict[str, dict]] = {}
    for f in os.listdir(a.cache):
        try:
            d = json.loads((Path(a.cache) / f).read_text(encoding="utf-8"))
        except Exception:
            continue
        url = ((d.get("meta") or {}).get("x_query") or {}).get("url", "")
        flt = (parse_qs(urlparse(url).query).get("filter") or [""])[0]
        parts = dict(p.split(":", 1) for p in flt.split(",") if ":" in p)
        if "topics.subfield.id" not in parts or parts.get("publication_year") != "2021-2025":
            continue
        lin = parts.get("authorships.institutions.lineage")
        if not lin:
            continue
        for w in d.get("results") or []:
            pages.setdefault(lin, {})[short(w["id"])] = w

    rc = 0
    for ror in missing:
        oid = short(con.execute("SELECT openalex_id FROM institutions WHERE cycle_id=? AND ror_id=?",
                                [a.cycle, ror]).fetchone()[0] or "")
        pall = con.execute(
            """SELECT value FROM raw_values WHERE cycle_id=? AND ror_id=? AND input_name='PALL'
               ORDER BY version DESC, recorded_at DESC LIMIT 1""", [a.cycle, ror]).fetchone()
        pall = int(pall[0]) if pall else None
        keys = [k for k in pages if oid in k.split("|")]
        if len(keys) != 1:
            print(f"{ror}: kesh so'rovi topilmadi yoki bir nechta ({keys}) — o'tkazildi")
            rc = 1
            continue
        own = set(keys[0].split("|"))
        rows = []
        for wid, w in pages[keys[0]].items():
            if not scope.is_it_work(w):
                continue
            doi = (w.get("doi") or "").lower().replace("https://doi.org/", "")
            if integrity.is_retracted(doi=doi, openalex_flag=bool(w.get("is_retracted"))):
                continue
            by_ror = any(short(i.get("id", "")) in own and i.get("ror")
                         for au in w.get("authorships") or [] for i in au.get("institutions") or [])
            rows.append((wid, doi, int(w.get("publication_year") or 0), "ror" if by_ror else "name"))
        ok = pall is not None and len(rows) == pall
        print(f"{ror} ({keys[0]}): tiklangan {len(rows)}, PALL {pall} -> {'MOS' if ok else 'MOS EMAS'}")
        if not ok:
            rc = 1
            continue
        if not a.dry_run:
            store.put_linked_works(a.cycle, ror, rows)
            print(f"  yozildi: {len(rows)}")
    store.con.close()
    return rc


if __name__ == "__main__":
    sys.exit(main())
