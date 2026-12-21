"""5-indikator: eski qoida bilan saqlangan P_OA ni hozirgi qoidaga keltirish.

Hozirgi qoida (connector): ochiq kirishdagi IT nashr faqat indekslangan manbada
(DOAJ, Scopus/SCImago, DBLP) bo'lsa sanaladi. Ba'zi OTMlar bu qoidadan oldin
o'lchangan va ularda P_OA barcha OA nashrlar soni bo'lib qolgan.

Kirish: scripts/simulate_it_filter.py natijasi (A ssenariy — hozirgi qoida bilan
keshdan qayta o'lchov). Yangi versiya faqat shunda yoziladi:
  saqlangan P_OA != A dagi P_OA  VA  saqlangan P_OA == barcha OA IT nashrlar soni
(ya'ni farq aynan eski qoidadan kelib chiqqan bo'lsa).

    python scripts/fix_poa_legacy.py --db out/cycle.duckdb --cache cache/openalex --sim sim.json [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from catrank.db import Store  # noqa: E402
from catrank.model import Provenance, RawInputs  # noqa: E402


def short(x) -> str:
    return str(x or "").rsplit("/", 1)[-1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(ROOT / "out" / "cycle.duckdb"))
    ap.add_argument("--cache", default=str(ROOT / "cache" / "openalex"))
    ap.add_argument("--sim", required=True)
    ap.add_argument("--cycle", default="cycle-0")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    sim = json.loads(Path(a.sim).read_text())
    store = Store(a.db)
    con = store.con
    stored = dict(con.execute(
        """SELECT ror_id, value FROM (SELECT *, row_number() OVER (PARTITION BY ror_id
               ORDER BY version DESC, recorded_at DESC) rn FROM raw_values
             WHERE cycle_id = ? AND indicator_id = 5 AND input_name = 'P_OA' AND status = 'active')
           WHERE rn = 1""", [a.cycle]).fetchall())
    cand = {r for r, d in sim.items() if "A" in d and r in stored
            and int(stored[r]) != int(d["A"]["5:P_OA"])}
    print(f"farq qilganlar: {sorted(cand)}")
    if not cand:
        return 0
    linked = {}
    for r, w in con.execute("SELECT ror_id, work_id FROM linked_works WHERE ror_id IN (%s)"
                            % ",".join("?" * len(cand)), sorted(cand)).fetchall():
        linked.setdefault(r, set()).add(w)
    is_oa = {}
    for f in os.listdir(a.cache):
        try:
            d = json.loads((Path(a.cache) / f).read_text(encoding="utf-8"))
        except Exception:
            continue
        url = ((d.get("meta") or {}).get("x_query") or {}).get("url", "")
        if "topics.subfield.id" not in url:
            continue
        for w in d.get("results") or []:
            if isinstance(w, dict) and "open_access" in w:
                is_oa[short(w["id"])] = bool((w.get("open_access") or {}).get("is_oa"))
    rc = 0
    for r in sorted(cand):
        oa_all = sum(1 for w in linked.get(r, ()) if is_oa.get(w))
        new = int(sim[r]["A"]["5:P_OA"])
        legacy = int(stored[r]) == oa_all
        print(f"{r}: saqlangan {int(stored[r])}, barcha OA {oa_all}, hozirgi qoida {new} -> "
              f"{'eski qoida, tuzatiladi' if legacy else 'SABABI NOMA`LUM, tegilmaydi'}")
        if not legacy:
            rc = 1
            continue
        if not a.dry_run:
            store.put_raw(a.cycle, RawInputs(r, 5, {"P_OA": float(new)}, Provenance(
                source="openalex", source_version="cache (fix_poa_legacy)",
                query="OA va indekslangan manba (joriy qoida)", collected_at=date.today(),
                note=f"P_OA joriy qoidaga keltirildi (avval barcha OA = {int(stored[r])})")))
    store.con.close()
    return rc


if __name__ == "__main__":
    sys.exit(main())
