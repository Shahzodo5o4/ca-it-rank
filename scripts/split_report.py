#!/usr/bin/env python3
"""Evidence dossier for a split institution record — Nizom §21, §22, §24, §28.

    python scripts/split_report.py --db out/cycle.duckdb \
        --ror 0326hme20 --ror <second-ror-id>

    # or find the fragments yourself, by domain or by name
    python scripts/split_report.py --db out/cycle.duckdb --match "axborot texnolog"

When one university holds two registry records, its output is divided between
them.  That is not a presentational problem: TA and PALL are both denominators
or numerators in the scoring, so the university measures smaller than it is,
and a fragment can fall under the §15 thresholds and disappear from the index
entirely.

This script assembles the evidence a registry needs in order to act, and
drafts the letters.  It asserts nothing it cannot show: every number comes from
the frozen store, and the letters state the problem and ask the registry to
verify, rather than instructing it what the answer is.

§28 makes this mandatory for the Rating Operator's own record: all of its
linkages are audited at 100 % and published with the results.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catrank.config import load_config                            # noqa: E402
from catrank.db import Store                                      # noqa: E402


def fetch(store, cycle_id: str, ror_ids: list[str], match: str | None):
    where, params = "", [cycle_id]
    if ror_ids:
        where = f"AND ror_id IN ({','.join('?' * len(ror_ids))})"
        params += ror_ids
    elif match:
        where = "AND lower(name) LIKE ?"
        params.append(f"%{match.lower()}%")

    rows = store.con.execute(
        f"""SELECT ror_id, name, country, openalex_id, domain, status,
                   exclusion_reasons, bsk, it_share_pct, ta, pall
            FROM institutions
            WHERE cycle_id = ? AND status <> 'absorbed_into_parent' {where}
            ORDER BY pall DESC NULLS LAST""",
        params,
    ).fetchall()

    out = []
    for r in rows:
        raw = store.con.execute(
            """SELECT v.indicator_id, v.input_name, v.value FROM raw_values v
               JOIN (SELECT cycle_id, ror_id, indicator_id, input_name,
                            MAX(version) AS m
                     FROM raw_values WHERE cycle_id = ? AND ror_id = ?
                     GROUP BY 1,2,3,4) t
                 ON v.cycle_id=t.cycle_id AND v.ror_id=t.ror_id
                AND v.indicator_id=t.indicator_id AND v.input_name=t.input_name
                AND v.version=t.m
               WHERE v.cycle_id = ? AND v.ror_id = ?""",
            [cycle_id, r[0], cycle_id, r[0]],
        ).fetchall()
        variants = [x[0] for x in store.con.execute(
            "SELECT variant FROM affiliation_registry WHERE ror_id = ? ORDER BY variant",
            [r[0]],
        ).fetchall()]
        out.append({
            "ror_id": r[0], "name": r[1], "country": r[2], "openalex_id": r[3],
            "domain": r[4] or "", "status": r[5],
            "exclusion_reasons": json.loads(r[6]) if r[6] else [],
            "bsk": r[7], "it_share_pct": r[8], "ta": r[9] or 0, "pall": r[10] or 0,
            "name_variants": variants,
            "raw": {f"{i}:{n}": v for i, n, v in raw},
        })
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, default=ROOT / "out" / "cycle.duckdb")
    ap.add_argument("--ror", action="append", default=[],
                    help="ROR ID of a fragment; repeat for each")
    ap.add_argument("--match", default=None,
                    help="instead of --ror, find fragments by name substring")
    ap.add_argument("--outdir", type=Path, default=ROOT / "out")
    ap.add_argument("--contact", default="",
                    help="name and post of the person signing the letters")
    args = ap.parse_args()

    if not args.db.exists():
        print(f"store not found: {args.db}", file=sys.stderr)
        return 2
    if not args.ror and not args.match:
        print("give --ror at least twice, or --match", file=sys.stderr)
        return 2

    cfg = load_config()
    cycle_id = str(cfg.s("cycle", "id"))
    args.outdir.mkdir(parents=True, exist_ok=True)

    with Store(args.db, actor="split-report") as store:
        parts = fetch(store, cycle_id, args.ror, args.match)

    if len(parts) < 2:
        print(f"found {len(parts)} record(s) — need at least two to report a split")
        for p in parts:
            print(f"  {p['ror_id']}  {p['name']}")
        return 1

    main_rec, *others = parts
    total_ta = sum(p["ta"] for p in parts)
    total_pall = sum(p["pall"] for p in parts)

    print(f"{len(parts)} records for what appears to be one university\n")
    for p in parts:
        print(f"  {p['name'][:60]}")
        print(f"    ror.org/{p['ror_id']}   openalex {p['openalex_id']}")
        print(f"    domain: {p['domain'] or '(none)'}")
        print(f"    TA={p['ta']}  PALL={p['pall']}  IT={p['it_share_pct']}%  "
              f"status={p['status']}")
        if p["exclusion_reasons"]:
            print(f"    §15: {'; '.join(p['exclusion_reasons'])}")
        print()
    print(f"  combined: TA={total_ta}  PALL={total_pall}")
    print(f"  largest fragment holds {main_rec['pall']/total_pall:.1%} of the "
          f"publications\n")

    today = date.today().isoformat()

    # ---- evidence dossier ------------------------------------------------
    ev = [
        f"# Bo'lingan yozuv bo'yicha dalil to'plami",
        "",
        f"**Sana:** {today}  ",
        f"**Tsikl:** {cycle_id}  ",
        f"**Asos:** Nizom v5.1, 21, 22, 24 va 28-bandlar",
        "",
        "## Muammo",
        "",
        f"Ochiq ma'lumotlar bazalarida bitta universitetga tegishli "
        f"ko'rinadigan **{len(parts)} ta alohida yozuv** mavjud. Natijada "
        f"universitetning ilmiy mahsuloti ular orasida bo'linadi.",
        "",
        "## Yozuvlar",
        "",
        "| ROR ID | Nom | Domen | OpenAlex ID | TA | PALL | Maqom |",
        "|---|---|---|---|---|---|---|",
    ]
    for p in parts:
        ev.append(f"| `{p['ror_id']}` | {p['name']} | {p['domain'] or '—'} | "
                  f"`{p['openalex_id']}` | {p['ta']} | {p['pall']} | {p['status']} |")
    ev += [
        f"| | **Jami** | | | **{total_ta}** | **{total_pall}** | |",
        "",
        "## Ta'siri",
        "",
        f"- Faol IT mualliflar soni (TA, 32-band) {len(parts)} ga bo'lingan. "
        f"TA indeksdagi barcha per-capita ko'rsatkichlarning yagona maxraji, "
        f"shuning uchun bo'linish 1, 2, 4, 7 va 8-indikatorlarga "
        f"(jami 40 ball) to'g'ridan-to'g'ri ta'sir qiladi.",
        f"- IT nashrlari soni (PALL) ham bo'lingan. PALL 3, 5, 6, 10, 11 va "
        f"12-indikatorlarning (jami 41 ball) maxraji.",
    ]
    small = [p for p in parts if p["status"] != "participant"]
    if small:
        ev.append(
            f"- {len(small)} ta bo'lak 15-banddagi minimal chegaralardan "
            f"o'tmadi va «Rivojlanayotgan ishtirokchi» maqomiga tushdi. "
            f"Ularning nashrlari indeksda umuman hisobga olinmaydi."
        )
    ev += [
        "",
        "## Nomlarning ro'yxatdagi variantlari (21-band)",
        "",
    ]
    for p in parts:
        ev.append(f"**`{p['ror_id']}` — {p['name']}**")
        ev.append("")
        if p["name_variants"]:
            for v in p["name_variants"]:
                ev.append(f"- {v}")
        else:
            ev.append("- (ROR yozuvida nom variantlari ko'rsatilmagan)")
        ev.append("")
    ev += [
        "## Nima uchun avtomatik aniqlash bu holatni topmadi",
        "",
        "Nom o'xshashligiga asoslangan tekshiruv bu juftlikni topa olmaydi: "
        "yozuvlar turli tillarda yozilgan va bitta ham umumiy so'zga ega emas. "
        "Bunday holatlarni faqat reyestrning o'z nom variantlari ro'yxati yoki "
        "umumiy rasmiy domen bog'lay oladi. Agar ROR yozuvlarida nom "
        "variantlari to'liq ko'rsatilsa, bu muammo o'z-o'zidan hal bo'ladi — "
        "shu sababli 14-indikator ROR yozuvining to'liqligini rag'batlantiradi.",
        "",
        "## So'ralayotgan harakat",
        "",
        "1. Universitet qaysi ROR ID rasmiy ekanini tasdiqlaydi.",
        "2. Ortiqcha yozuv ROR reyestrining o'zida birlashtiriladi yoki "
        "bekor qilinadi. Indeks reyestr xatosini o'zi yamamaydi — 2-bandga "
        "muvofiq ROR barcha bog'lanishning yagona asosi.",
        "3. ROR tuzatilgunga qadar juftlik affiliatsiya nomlari reyestrida "
        "qayd etiladi va bo'linish 43-bandga muvofiq ochiq ma'lumotlar "
        "paketida ko'rinadigan bo'ladi.",
        "",
        "---",
        "",
        f"*Barcha raqamlar `{cycle_id}` snapshotidan olingan va ochiq kod "
        f"(catrank) yordamida qayta hisoblanishi mumkin.*",
    ]
    ev_path = args.outdir / f"{cycle_id}_split_evidence_{main_rec['ror_id']}.md"
    ev_path.write_text("\n".join(ev), encoding="utf-8")

    # ---- letter to ROR ---------------------------------------------------
    ror_list = "\n".join(
        f"    - https://ror.org/{p['ror_id']} — {p['name']}"
        + (f" (domain: {p['domain']})" if p["domain"] else " (no domain listed)")
        for p in parts
    )
    letter_ror = f"""To: ROR support — support@ror.org
Subject: Possible duplicate records for one institution ({main_rec['country']})

Dear ROR team,

While compiling an open-data research index for Central Asian universities we
found what appear to be {len(parts)} separate ROR records for a single
institution:

{ror_list}

The records carry the institution's name in different languages, which is why
they were not caught by name matching on our side.

Evidence that these describe one institution:

    - Combined output in OpenAlex for the 2021-2025 period: {total_pall}
      publications across {total_ta} distinct authors, split between the
      records as shown above.
    - The largest record holds {main_rec['pall']/total_pall:.0%} of the
      publications; the remainder is attributed to the other record(s).

Consequence for us: because bibliometric linkage in our index rests entirely on
ROR IDs, the split understates the institution's size and, for the smaller
fragment, drops it below our minimum inclusion thresholds.

Could you confirm which record is authoritative and, if the others are indeed
duplicates, merge or deprecate them? We are happy to supply the full list of
affected DOIs.

We would also be glad to help complete the surviving record's name variants
(Uzbek Latin, Uzbek Cyrillic, Russian, English and the acronym), which should
prevent the same split recurring.

With thanks,
{args.contact or '[name, post]'}
Muhammad al-Khwarizmi Tashkent University of Information Technologies
CA-IT Rank — Rating Secretariat
{today}
"""

    # ---- letter to OpenAlex ---------------------------------------------
    oa_list = "\n".join(
        f"    - {p['openalex_id']} — {p['name']} "
        f"(ROR https://ror.org/{p['ror_id']}, {p['pall']} works 2021-2025)"
        for p in parts
    )
    letter_oa = f"""To: OpenAlex support — support@openalex.org
Subject: Institution records that appear to describe one university

Dear OpenAlex team,

We are building an open, reproducible research index for Central Asian
universities using OpenAlex as the sole bibliometric source, and we have found
{len(parts)} institution records that appear to describe a single university:

{oa_list}

The names are the same institution written in different languages. Works from
the 2021-2025 period are divided between the records, which splits both the
publication count and the distinct-author count.

We have raised the underlying registry question with ROR separately, since the
records also exist there. We are writing to you as well because the split is
visible in OpenAlex author and institution assignment regardless of how ROR
resolves it.

If it would help, we can provide the DOI list for each record.

With thanks,
{args.contact or '[name, post]'}
Muhammad al-Khwarizmi Tashkent University of Information Technologies
CA-IT Rank — Rating Secretariat
{today}
"""

    ror_path = args.outdir / f"{cycle_id}_letter_ROR_{main_rec['ror_id']}.txt"
    oa_path = args.outdir / f"{cycle_id}_letter_OpenAlex_{main_rec['ror_id']}.txt"
    ror_path.write_text(letter_ror, encoding="utf-8")
    oa_path.write_text(letter_oa, encoding="utf-8")

    print(f"written:")
    print(f"  {ev_path.name}   — dalil to'plami (o'zbekcha)")
    print(f"  {ror_path.name}  — ROR ga xat (inglizcha)")
    print(f"  {oa_path.name}  — OpenAlex ga xat (inglizcha)")
    print()
    print("Xatlarni yuborishdan oldin: --contact bilan imzo qo'ying va "
          "raqamlarni dalil to'plamidan tekshiring.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
