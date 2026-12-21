"""1-indikator: P2 ni "keyingi 9%" (top 2–10%) ga tuzatish.

Avval connector P2 ga butun top 10% ni (top 1% ni ham) qo'shgan, shuning uchun
top 1% maqola K1 da ikki marta (10 + 7) hisoblangan. config/indicators.yaml:
P2 = "Top 2-10% most-cited (Keyingi 9%)", P1..P6 da takroriy sanash yo'q.

OpenAlex'da top 1% maqola doim top 10% ichida (keshdagi barcha foizli ishlar
tekshiriladi — istisno bo'lsa skript to'xtaydi). Shuning uchun o'lchov paytidagi
qiymatlardan aniq: P2 = P_top10 − P1. Faqat eski xato belgisi (P2 == P_top10)
bor yozuvlar tuzatiladi; raw_values versiyalanadi, eski qiymat saqlanadi.

    python scripts/fix_p2_top10.py --db out/cycle.duckdb --cache cache/openalex [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from catrank.db import Store  # noqa: E402
from catrank.model import Provenance, RawInputs  # noqa: E402


def short(x: str) -> str:
    return str(x).rsplit("/", 1)[-1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=str(ROOT / "out" / "cycle.duckdb"))
    ap.add_argument("--cache", default=str(ROOT / "cache" / "openalex"))
    ap.add_argument("--cycle", default="cycle-0")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    flags: dict[str, tuple[bool, bool]] = {}
    for f in os.listdir(a.cache):
        try:
            d = json.loads((Path(a.cache) / f).read_text(encoding="utf-8"))
        except Exception:
            continue
        for w in d.get("results") or []:
            if isinstance(w, dict) and "citation_normalized_percentile" in w:
                cnp = w.get("citation_normalized_percentile") or {}
                flags[short(w["id"])] = (bool(cnp.get("is_in_top_1_percent")),
                                         bool(cnp.get("is_in_top_10_percent")))
    print(f"keshdagi foizli ishlar: {len(flags)}; top1 lekin top10 emas: "
          f"{sum(1 for t1, t10 in flags.values() if t1 and not t10)}")

    store = Store(a.db)
    con = store.con
    latest = {}
    for ror, name, val in con.execute(
            """SELECT ror_id, input_name, value FROM (
                 SELECT *, row_number() OVER (PARTITION BY ror_id, indicator_id, input_name
                        ORDER BY version DESC, recorded_at DESC) rn
                 FROM raw_values WHERE cycle_id = ? AND status = 'active'
                   AND ((indicator_id = 1 AND input_name IN ('P1','P2'))
                        OR (indicator_id = 3 AND input_name = 'P_top10'))) WHERE rn = 1""",
            [a.cycle]).fetchall():
        latest.setdefault(ror, {})[name] = val

    exceptions = sum(1 for t1, t10 in flags.values() if t1 and not t10)
    if exceptions:
        print("top 1% ⊂ top 10% sharti buzilgan — to'xtatildi")
        return 1
    ok, bad, changed = 0, [], 0
    for ror, cur in sorted(latest.items()):
        if not {"P1", "P2", "P_top10"} <= set(cur):
            continue
        p1, p2, t10 = int(cur["P1"]), int(cur["P2"]), int(cur["P_top10"])
        if p2 == t10 - p1:
            ok += 1
            continue                      # allaqachon to'g'ri
        if p2 != t10 or p1 > t10:
            bad.append((ror, cur))
            continue
        ok += 1
        changed += 1
        if not a.dry_run:
            store.put_raw(a.cycle, RawInputs(ror, 1, {"P2": float(t10 - p1)}, Provenance(
                source="openalex", source_version="derived (fix_p2_top10)",
                query="P2 = P_top10 - P1",
                collected_at=date.today(),
                note=f"P2 tuzatildi: top 2-10% (avval top 10% to'liq = {p2})")))
    print(f"tekshirildi: {ok}, mos kelmadi: {len(bad)}, P2 o'zgaradi: {changed}")
    for b in bad[:10]:
        print("  MOS EMAS:", b)
    store.con.close()
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
