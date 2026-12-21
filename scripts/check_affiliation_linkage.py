"""Affiliatsiya bog'lanishidagi ko'rinmas yo'qotishni o'lchash.

Muammo.  ``catrank/connectors/openalex.py`` universitetning ishlarini FAQAT
``authorships.institutions.lineage:<OpenAlex ID>`` bo'yicha topadi.  Bu OpenAlex
disambiguation'iga to'liq ishonadi: agar OpenAlex maqoladagi affiliatsiya
satrini universitetga bog'lamagan bo'lsa, nashr pipeline'ga UMUMAN kelmaydi.
PALL, C, TA — hammasi shu yo'qotish ustida hisoblanadi va yo'qotish hech qaysi
metrikada ko'rinmaydi: ``ror_in_affiliation`` faqat TOPILGANLAR ichidagi ulush.

Usul.  Har bir nom varianti uchun OpenAlex'dan ikkita sanoq olinadi:

    orphan_all = works[ raw_affiliation_strings.search:"<variant>"
                        AND publication_year:Y0-Y1
                        AND authorships.institutions.lineage:!<OID> ]
    orphan_it  = orphan_all AND topics.subfield.id:<Ilova 2 scope>

Ya'ni "affiliatsiya satrida universitet nomi bor, lekin OpenAlex uni shu
universitetga bog'lamagan" nashrlar.  ``orphan_it`` — PALL'ga qo'shilishi
kerak bo'lgan, lekin qo'shilmagan nashrlarning yuqori chegarasi.

Chegaralar (halol o'qilishi uchun).
* Variant qo'shtirnoqda (aniq ibora) qidiriladi: qo'shtirnoqsiz ``search`` so'zlarni
  BOSHQA mualliflarning affiliatsiyalaridan ham yig'ib, 70-100% false positive
  bergan (2026-09-17 namunasi).  Shunda ham ibora filial nomida uchrashi mumkin
  ("Ferghana branch of ...") — shuning uchun ``orphan_*`` YUQORI chegara, aniq son emas.  Qo'l bilan
  tekshirish uchun ``--sample`` bering.
* Qisqa va noaniq variantlar (akronimlar: "ASU", "ADU") false positive'ni
  portlatadi, shuning uchun ular tashlab yuboriladi va hisobotda
  ``skipped_variants`` da ochiq yoziladi.  ``--min-variant-len`` bilan
  boshqariladi.
* Bir nashr bir nechta variantda sanalishi mumkin; shuning uchun institut
  darajasidagi ``orphan_it_max`` variantlar yig'indisi EMAS, maksimumi.

Narx.  2026-yildan OpenAlex API hisoblanadi (~$0.0001/so'rov, kunlik budjet
UTC yarim kechada tiklanadi).  ``--dry-run`` bitta ham so'rov yubormasdan
so'rov sonini va taxminiy narxni chiqaradi.  Budjet tugasa skript toza
to'xtaydi va shu paytgacha yig'ilgan natijani yozadi.

Kesh.  Har bir muvaffaqiyatli javob ``--cache`` faylga (JSONL) yoziladi.  Qayta
ishga tushirilganda keshdagi so'rovlar budjet sarflamaydi, shuning uchun skript
kunlik budjet tugagan joyidan davom etadi — har kuni bir xil buyruqni berish
kifoya.  Hisobot har safar keshdagi hamma natijadan qayta yig'iladi.

Ishga tushirish:
    python scripts/check_affiliation_linkage.py --dry-run
    python scripts/check_affiliation_linkage.py --mailto you@example.com
    python scripts/check_affiliation_linkage.py --only 05987a729 --sample 25
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DB = ROOT / "out" / "cycle.duckdb"
DEFAULT_SCOPE = ROOT.parent / "openalex_probe" / "results" / "it_subfields.json"
DEFAULT_OUT = ROOT / "out" / "cycle-0_affiliation_linkage.json"
DEFAULT_CACHE = ROOT / "out" / "cache" / "affiliation_linkage_cache.jsonl"
API = "https://api.openalex.org"
# 2026-yil narxi: oddiy /works so'rovi 1 kredit ($0.0001), ammo `*.search`
# filtri 10 kredit ($0.001).  Bu skriptning HAR BIR so'rovi search ishlatadi,
# shuning uchun qimmat tarif olinadi.  Manba: 429 javobidagi `costUsd` maydoni.
COST_PER_REQUEST_USD = 0.001


class BudgetExhausted(RuntimeError):
    """OpenAlex kunlik budjeti tugadi — qolgan so'rovlar bekor."""


# --------------------------------------------------------------------------
# HTTP
# --------------------------------------------------------------------------
class Api:
    def __init__(self, mailto: str, sleep: float = 0.15, tries: int = 4,
                 cache: Path | None = None) -> None:
        self.mailto = mailto
        self.sleep = sleep
        self.tries = tries
        self.requests = 0
        self.cache_hits = 0
        self.cache_path = cache
        self.cache: dict[str, dict] = {}
        if cache and cache.exists():
            with cache.open(encoding="utf-8") as fh:
                for line in fh:
                    try:
                        row = json.loads(line)
                    except json.JSONDecodeError:   # yozilayotganda uzilgan satr
                        continue
                    self.cache[row["key"]] = row["response"]

    def get(self, path: str, params: dict) -> dict:
        params = {k: v for k, v in params.items() if v not in (None, "")}
        # mailto kalitga kirmaydi — javobga ta'sir qilmaydi
        key = f"{path}?" + urllib.parse.urlencode(sorted(params.items()), safe=":|,!*")
        if key in self.cache:
            self.cache_hits += 1
            return self.cache[key]
        data = self._fetch(path, params)
        self.cache[key] = data
        if self.cache_path:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            with self.cache_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({"key": key, "response": data},
                                    ensure_ascii=False) + "\n")
        return data

    def _fetch(self, path: str, params: dict) -> dict:
        params = dict(params)
        if self.mailto:
            params["mailto"] = self.mailto
        url = f"{API}/{path}?" + urllib.parse.urlencode(params, safe=":|,!*")
        last: Exception | None = None
        for attempt in range(self.tries):
            req = urllib.request.Request(url, headers={
                "User-Agent": f"ca-it-rank-linkage-audit/0.1 (mailto:{self.mailto})",
                "Accept": "application/json",
            })
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    self.requests += 1
                    time.sleep(self.sleep)
                    return json.load(resp)
            except urllib.error.HTTPError as exc:
                body = ""
                try:
                    body = exc.read().decode("utf-8", "replace")
                except Exception:
                    pass
                # Budjet tugashi qayta urinish bilan hal bo'lmaydi — darhol chiqamiz.
                if exc.code == 429 and "Insufficient budget" in body:
                    raise BudgetExhausted(body[:300]) from exc
                last = exc
                if exc.code not in (429, 500, 502, 503, 504):
                    raise
            except Exception as exc:               # tarmoq uzilishi
                last = exc
            time.sleep(2.0 * (attempt + 1))
        raise RuntimeError(f"{url} -> {last}")

    def count(self, filt: str) -> int:
        return int(self.get("works", {"filter": filt, "per-page": 1})["meta"]["count"])

    def sample(self, filt: str, n: int) -> list[dict]:
        page = self.get("works", {
            "filter": filt, "per-page": min(n, 50),
            "select": "id,doi,display_name,publication_year,authorships",
        })
        return page.get("results") or []


# --------------------------------------------------------------------------
# Kirish ma'lumotlari
# --------------------------------------------------------------------------
def load_institutions(db: Path) -> list[dict]:
    """(ror_id, name, country, openalex_id, pall) — cycle.duckdb dan."""
    import duckdb

    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "cycle.duckdb"
        shutil.copy(db, copy)
        con = duckdb.connect(str(copy), read_only=True)
        rows = con.execute(
            """
            SELECT ror_id, any_value(name), any_value(country),
                   any_value(openalex_id), any_value(status), any_value(pall),
                   any_value(exclusion_reasons)
            FROM institutions GROUP BY ror_id
            """).fetchall()
        variants = con.execute(
            "SELECT ror_id, variant FROM affiliation_registry").fetchall()
        con.close()

    by_ror: dict[str, list[str]] = {}
    for ror, variant in variants:
        by_ror.setdefault(ror, []).append(variant)

    # §18: filial ota universitet ichida o'lchanadi (catrank/connectors/
    # branches.py) — uning OpenAlex ID'siga bog'langan nashr PALL'da BOR, ya'ni
    # "bog'lanmagan" emas.  Ota ROR ID absorb_institution() yozgan sababda turadi.
    branch_oids: dict[str, list[str]] = {}
    for ror, name, country, oid, status, pall, reasons in rows:
        m = re.search(r"§18: measured inside .*\(([0-9a-z]{9})\)", reasons or "")
        oid = str(oid or "").rsplit("/", 1)[-1]
        if status == "absorbed_into_parent" and m and oid.startswith("I"):
            branch_oids.setdefault(m.group(1), []).append(oid)

    out = []
    for ror, name, country, oid, status, pall, _ in rows:
        oid = str(oid or "").rsplit("/", 1)[-1]
        if not oid.startswith("I") or status == "absorbed_into_parent":
            continue
        names = [name, *by_ror.get(ror, [])]
        out.append({
            "ror_id": ror, "name": name, "country": country, "openalex_id": oid,
            "branch_openalex_ids": branch_oids.get(ror, []),
            "status": status, "pall": int(pall or 0),
            "variants": list(dict.fromkeys(v for v in names if v)),
        })
    out.sort(key=lambda r: -r["pall"])
    return out


def scope_expression(path: Path) -> str:
    data = json.loads(path.read_text(encoding="utf-8"))
    return "|".join(
        f"https://openalex.org/subfields/{s}" for s in data["subfield_ids"])


def usable(variant: str, min_len: int) -> bool:
    """Akronim va juda qisqa variantlar false positive beradi — tashlanadi."""
    v = variant.strip()
    if len(v) < min_len:
        return False
    if "," in v:                      # vergul OpenAlex filter'ini buzadi
        return False
    letters = [c for c in v if c.isalpha()]
    if letters and all(c.isupper() for c in letters):   # "TATU", "KBTU"
        return False
    if len(v.split()) < 2:            # bitta so'z: "Manas", "Narxoz" — noaniq
        return False
    return True


# --------------------------------------------------------------------------
# O'lchov
# --------------------------------------------------------------------------
def audit_one(api: Api, inst: dict, scope: str, years: str,
              min_len: int, sample_n: int) -> dict:
    oid = inst["openalex_id"]
    # Ota va §18 filiallari: ularning har biriga bog'langan nashr PALL'da bor.
    not_ours = ",".join(f"authorships.institutions.lineage:!{i}"
                        for i in [oid, *inst["branch_openalex_ids"]])
    per_variant: list[dict] = []
    skipped: list[str] = []

    for variant in inst["variants"]:
        if not usable(variant, min_len):
            skipped.append(variant)
            continue
        base = (f"raw_affiliation_strings.search:\"{variant}\","
                f"publication_year:{years},{not_ours}")
        n_all = api.count(base)
        n_it = api.count(f"{base},topics.subfield.id:{scope}") if n_all else 0
        per_variant.append({"variant": variant, "orphan_all": n_all,
                            "orphan_it": n_it})

    orphan_it_max = max((v["orphan_it"] for v in per_variant), default=0)
    orphan_all_max = max((v["orphan_all"] for v in per_variant), default=0)
    pall = inst["pall"]

    examples: list[dict] = []
    if sample_n and per_variant:
        best = max(per_variant, key=lambda v: v["orphan_it"])
        if best["orphan_it"]:
            filt = (f"raw_affiliation_strings.search:\"{best['variant']}\","
                    f"publication_year:{years},{not_ours},"
                    f"topics.subfield.id:{scope}")
            for work in api.sample(filt, sample_n):
                raws, assigned = [], []
                for a in work.get("authorships") or []:
                    raws.extend(a.get("raw_affiliation_strings") or [])
                    for i in a.get("institutions") or []:
                        assigned.append(i.get("display_name"))
                examples.append({
                    "work_id": str(work.get("id", "")).rsplit("/", 1)[-1],
                    "doi": work.get("doi"),
                    "year": work.get("publication_year"),
                    "title": (work.get("display_name") or "")[:140],
                    "raw_affiliations": sorted({r for r in raws if r})[:6],
                    "openalex_assigned_to": sorted(set(assigned))[:6],
                })

    return {
        "ror_id": inst["ror_id"], "name": inst["name"], "country": inst["country"],
        "openalex_id": oid, "status": inst["status"],
        "pall_linked": pall,
        "orphan_it_max": orphan_it_max,
        "orphan_all_max": orphan_all_max,
        # PALL qancha foizga o'sishi mumkin (yuqori chegara)
        "potential_pall_uplift_pct": round(100 * orphan_it_max / pall, 1) if pall else None,
        "per_variant": per_variant,
        "skipped_variants": skipped,
        "examples": examples,
    }


def write_reports(results: list[dict], out: Path, api: Api, partial: bool) -> None:
    payload = {
        "generated_by": "scripts/check_affiliation_linkage.py",
        "requests_spent": api.requests,
        "requests_from_cache": api.cache_hits,
        "estimated_cost_usd": round(api.requests * COST_PER_REQUEST_USD, 4),
        "complete": not partial,
        "institutions": results,
    }
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8")

    tsv = out.with_suffix(".tsv")
    with tsv.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter="\t")
        w.writerow(["ror_id", "name", "country", "status", "pall_linked",
                    "orphan_it_max", "orphan_all_max", "potential_pall_uplift_pct"])
        for r in sorted(results, key=lambda r: -r["orphan_it_max"]):
            w.writerow([r["ror_id"], r["name"], r["country"], r["status"],
                        r["pall_linked"], r["orphan_it_max"],
                        r["orphan_all_max"], r["potential_pall_uplift_pct"]])
    print(f"\n{out}\n{tsv}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    ap.add_argument("--subfields", type=Path, default=DEFAULT_SCOPE)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--years", default="2021-2025",
                    help="settings.yaml dagi publication_period bilan bir xil bo'lsin")
    ap.add_argument("--mailto", default="", help="OpenAlex polite pool")
    ap.add_argument("--only", nargs="*", default=None,
                    help="faqat shu ROR ID'lar")
    ap.add_argument("--participants-only", action="store_true",
                    help="faqat status=participant")
    ap.add_argument("--limit", type=int, default=0,
                    help="PALL bo'yicha eng katta N tashkilot (0 = hammasi)")
    ap.add_argument("--min-variant-len", type=int, default=12)
    ap.add_argument("--sample", type=int, default=0,
                    help="har bir tashkilot uchun N ta bog'lanmagan nashr misoli")
    ap.add_argument("--sleep", type=float, default=0.15)
    ap.add_argument("--cache", type=Path, default=DEFAULT_CACHE,
                    help="javoblar keshi (JSONL); qayta ishga tushirishda budjet tejaladi")
    ap.add_argument("--dry-run", action="store_true",
                    help="so'rov yubormaydi, faqat hajm va narxni chiqaradi")
    a = ap.parse_args()

    insts = load_institutions(a.db)
    if a.participants_only:
        insts = [i for i in insts if i["status"] == "participant"]
    if a.only:
        wanted = {r.rsplit("/", 1)[-1] for r in a.only}
        insts = [i for i in insts if i["ror_id"] in wanted]
    if a.limit:
        insts = insts[:a.limit]

    n_variants = sum(
        sum(1 for v in i["variants"] if usable(v, a.min_variant_len)) for i in insts)
    n_skipped = sum(
        sum(1 for v in i["variants"] if not usable(v, a.min_variant_len)) for i in insts)
    planned = 2 * n_variants + (len(insts) if a.sample else 0)

    print(f"tashkilot: {len(insts)}")
    print(f"tekshiriladigan nom varianti: {n_variants} "
          f"(noaniq/akronim sababli tashlangan: {n_skipped})")
    print(f"so'rov: ~{planned}, taxminiy narx: ${planned * COST_PER_REQUEST_USD:.2f}")
    if a.dry_run:
        print("\n--dry-run: so'rov yuborilmadi.")
        return 0

    scope = scope_expression(a.subfields)
    api = Api(a.mailto, a.sleep, cache=a.cache)
    print(f"keshda: {len(api.cache)} ta javob ({a.cache})")
    results: list[dict] = []
    partial = False
    try:
        for n, inst in enumerate(insts, 1):
            r = audit_one(api, inst, scope, a.years, a.min_variant_len, a.sample)
            results.append(r)
            print(f"[{n}/{len(insts)}] {inst['name'][:46]:46} "
                  f"PALL={r['pall_linked']:>5} bog'lanmagan_IT<={r['orphan_it_max']:>5} "
                  f"(+{r['potential_pall_uplift_pct'] or 0:.0f}%)", flush=True)
    except BudgetExhausted as exc:
        partial = True
        print(f"\nOpenAlex budjeti tugadi, to'xtatildi: {exc}", file=sys.stderr)
        print("Budjet UTC yarim kechada tiklanadi. Shu paytgacha yig'ilgani yoziladi.",
              file=sys.stderr)
    except KeyboardInterrupt:
        partial = True
        print("\nfoydalanuvchi to'xtatdi", file=sys.stderr)

    if results:
        write_reports(results, a.out, api, partial)
        print(f"tarmoq so'rovi: {api.requests} "
              f"(~${api.requests * COST_PER_REQUEST_USD:.3f}), keshdan: {api.cache_hits}")
        worst = sorted(results, key=lambda r: -r["orphan_it_max"])[:10]
        print("\nEng ko'p yo'qotishi mumkin bo'lganlar:")
        for r in worst:
            print(f"  {r['name'][:46]:46} PALL={r['pall_linked']:>5} "
                  f"+{r['orphan_it_max']:>5} (<= +{r['potential_pall_uplift_pct'] or 0:.0f}%)")
    return 2 if partial else 0


if __name__ == "__main__":
    raise SystemExit(main())
