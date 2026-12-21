"""rankdata.ts ni pipeline natijalaridan yaratish (qo'lda tahrirlamang).

    python scripts/export_rankdata_ts.py [--out web/src/data/rankdata.ts]

Manbalar: out/cycle-0_results.json, out/cycle.duckdb, config/indicators.yaml,
web/src/data/uni_meta.json. Indikator nomlari shu faylda (3 tilda) saqlanadi,
lekin id / ustun / maksimal ball config bilan solishtiriladi — mos kelmasa
eksport to'xtaydi.
"""
import argparse
import json
import duckdb
import re
import shutil
import tempfile
import unicodedata
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "out" / "cycle.duckdb"
RESULTS_PATH = ROOT / "out" / "cycle-0_results.json"
CONFIG_PATH = ROOT / "config" / "indicators.yaml"
WEB_DATA_DIR = ROOT / "web" / "src" / "data"
WEB_DATA_DIR.mkdir(parents=True, exist_ok=True)

def slugify(text):
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('ascii')
    text = re.sub(r'[^\w\s-]', '', text.lower())
    text = re.sub(r'[\s_]+', '-', text.strip())
    text = re.sub(r'-+', '-', text)
    return text[:80]

def make_short(name):
    # Common known acronyms
    known = {
        "University of Central Asia": "UCA",
        "Westminster International University in Tashkent": "WIUT",
        "New Uzbekistan University": "NewUU",
        "National University of Uzbekistan": "NUU",
        "Central Asian University": "CAU",
        "Nazarbayev University": "NU",
        "Tashkent State University of Economics": "TSUE",
        "Academy of Sciences of the Republic of Tajikistan": "ASRT",
        "University of International Business": "UIB",
        "Turin Polytechnic University in Tashkent": "TTPU",
        "Turin Polytechnic University": "TTPU",
        "Atyrau University of Oil and Gas": "AOGU",
        "International University of Tourism and Hospitality": "IUTH",
        "L. N. Gumilyov Eurasian National University": "ENU",
        "International Information Technologies University": "IITU",
        "Kazakh-American University": "KAU",
        "Kazakh Technology and Business University named after K.Kulazhanov": "KazTBU",
        "Technological University of Tajikistan": "TUT",
        "National Pedagogical University of Uzbekistan": "NPU",
        "Narxoz University": "Narxoz",
        "KIMEP University": "KIMEP",
        "Suleyman Demirel University": "SDU",
        "Tajik National University": "TNU",
        "Karshi State Technical University": "KSTU",
        "Kyrgyz-Turkish Manas University": "KTMU",
        "Kyrgyz-Turkish Manas University": "KTMU",
        "Almaty Management University": "AlmaU",
        "Kazakh-British Technical University": "KBTU",
        "Al-Farabi Kazakh National University": "KazNU",
        "Tashkent Institute of Irrigation and Agricultural Mechanization Engineers": "TIIAME",
        "South Kazakhstan Medical Academy": "SKMA",
        "International Islamic Academy of Uzbekistan": "IIAU",
        "Satbayev University": "Satbayev",
        "Almaty Technological University": "ATU",
        "Yessenov University": "YU",
        "Andijon davlat texnika insituti": "ASTI",
        "Khalel Dosmukhamedov Atyrau University": "KhDAU",
        "Ahmet Yesevi University": "AYU",
        "Kokshetau State University": "KSU",
        "Almaty University of Power Engineering and Telecommunications": "AUPET",
        "Samarkand State University named after Sharof Rashidov": "SamSU",
        "Astana Medical University": "AMU",
        "Tashkent Chemical-Technological Institute": "TKTI",
        "Urgench State University": "UrSU",
        "Andijan State University": "ASU",
        "Abai Kazakh National Pedagogical University": "KazNPU",
        "Tashkent Financial Institute": "TFI",
        "Jizzakh Polytechnic Institute": "JizPI",
        "Jalalabad State University": "JASU",
        "Ala-Too International University": "AIU-KG",
        "Inha University in Tashkent": "IUT",
        "Tashkent State Technical University named after Islam Karimov": "TSTU",
        "Tashkent University of Information Technology": "TUIT",
        "Tashkent University of Information Technologies": "TUIT",
        "Kyrgyz State Technical University": "KSTU-KG",
    }
    if name in known:
        return known[name]
    # Clean words
    words = [w for w in re.split(r'[\s\-]+', name) if w.lower() not in ['of', 'and', 'the', 'in', 'named', 'after', 'state', 'republic', 'institution', 'private']]
    if len(words) >= 2:
        return ''.join(w[0].upper() for w in words[:4])
    return name[:6].upper()

COUNTRY_NAMES = {
    "UZ": "Uzbekistan",
    "KZ": "Kazakhstan",
    "KG": "Kyrgyzstan",
    "TJ": "Tajikistan",
    "TM": "Turkmenistan"
}

def latest_raw_values(con, names):
    """Har bir (ror, input) uchun eng so'nggi faol versiya."""
    placeholders = ",".join("?" for _ in names)
    rows = con.execute(f"""
        SELECT ror_id, input_name, value FROM (
          SELECT *, row_number() OVER (PARTITION BY ror_id, input_name ORDER BY version DESC, recorded_at DESC) rn
          FROM raw_values WHERE status = 'active' AND input_name IN ({placeholders})
        ) WHERE rn = 1
    """, list(names)).fetchall()
    out = {}
    for ror, name, val in rows:
        out.setdefault(ror, {})[name] = val
    return out


def export(out_file: Path):
    results_raw = json.loads(RESULTS_PATH.read_text(encoding='utf-8'))
    rows = results_raw["results"]
    
    meta_path = WEB_DATA_DIR / "uni_meta.json"
    uni_meta = {}
    if meta_path.exists():
        uni_meta = json.loads(meta_path.read_text(encoding='utf-8'))
    
    # Sinxronlanadigan papkada DuckDB qulflanmasligi uchun nusxadan o'qiladi
    tmpdir = tempfile.mkdtemp()
    db_copy = Path(tmpdir) / "cycle.duckdb"
    shutil.copy(DB_PATH, db_copy)
    con = duckdb.connect(str(db_copy), read_only=True)
    insts = con.execute("SELECT ror_id, name, country, domain, openalex_id FROM institutions").fetchall()
    inst_dict = {i[0]: {"name": i[1], "country": i[2], "domain": i[3], "openalex_id": i[4]} for i in insts}
    total_scanned = len(insts)
    status_counts = dict(con.execute("SELECT status, count(*) FROM institutions GROUP BY 1").fetchall())

    raw_dict = latest_raw_values(con, (
        "tls_grade", "dnssec", "security_headers", "ipv6", "email_security", "open_repository",
        "ror_completeness", "orcid_share", "P_OA", "C", "PALL"))
    con.close()
    shutil.rmtree(tmpdir, ignore_errors=True)

    missing_country = [r["ror_id"] for r in rows if not (inst_dict.get(r["ror_id"], {}).get("country") in COUNTRY_NAMES)]
    if missing_country:
        raise SystemExit(f"Davlati noma'lum yoki qamrovdan tashqari tashkilotlar: {missing_country}")
    
    # Sort descending by total score
    rows = sorted(rows, key=lambda r: -r["total"])
    
    weights = results_raw["weights"]
    eff_weights = {
        "I": weights["pillars"]["I"]["effective"],
        "II": weights["pillars"]["II"]["effective"],
        "III": weights["pillars"]["III"]["effective"],
        "IV": weights["pillars"]["IV"]["effective"],
        "V": weights["pillars"]["V"]["effective"]
    }
    
    PILLAR_COLORS = {
        "I": "#2563EB",
        "II": "#14B8A6",
        "III": "#7C3AED",
        "IV": "#F59E0B",
        "V": "#0891B2"
    }
    
    unis = []
    for idx, r in enumerate(rows):
        ror = r["ror_id"]
        meta = inst_dict.get(ror, {})
        cc = meta["country"]
        country_full = COUNTRY_NAMES[cc]
        domain = meta.get("domain") or ""
        slug = slugify(r["name"])
        short = make_short(r["name"])
        openalex = meta.get("openalex_id") or ""
        
        # Calculate ranks with ties
        rank = 1 + sum(1 for o in rows if o["total"] > r["total"])
        
        # Pillar arrays
        praw = []
        p_norm = []
        for pid in ["I", "II", "III", "IV", "V"]:
            val = r["pillars"].get(pid, 0.0)
            praw.append(round(val, 1))
            eff = eff_weights[pid]
            p_norm.append(round((val / eff * 100) if eff > 0 else 0.0, 1))
            
        ind_scores = {str(k): round(v, 2) for k, v in r.get("indicators", {}).items()}
        
        logo = f"https://www.google.com/s2/favicons?domain={domain}&sz=128" if domain else ""
        
        umeta = uni_meta.get(ror, {})
        city = umeta.get("city")
        lat = umeta.get("lat")
        lng = umeta.get("lng")
        founded = umeta.get("founded")
        students = umeta.get("students")
        faculty = umeta.get("faculty")
        if umeta.get("logo"):
            logo = umeta["logo"]
        
        rv = raw_dict.get(ror, {})
        metrics = {
            "tls_grade": rv.get("tls_grade", 0.0) or 0.0,
            "dnssec": rv.get("dnssec", 0.0) or 0.0,
            "security_headers": rv.get("security_headers", 0.0) or 0.0,
            "ipv6": rv.get("ipv6", 0.0) or 0.0,
            "email_security": rv.get("email_security", 0.0) or 0.0,
            "open_repository": rv.get("open_repository", 0.0) or 0.0,
            "ror_completeness": rv.get("ror_completeness", 0.0) or 0.0,
            "orcid_share": rv.get("orcid_share", 0.0) or 0.0,
            "P_OA": rv.get("P_OA", 0.0) or 0.0,
            "C": rv.get("C", 0.0) or 0.0,
            "PALL": rv.get("PALL", 0.0) or 0.0
        }
        
        unis.append({
            "id": ror,
            "rank": rank,
            "name": r["name"],
            "short": short,
            "slug": slug,
            "country": country_full,
            "countryCode": cc,
            "domain": domain,
            "openalex": openalex,
            "logo": logo,
            "total": round(r["total"], 1),
            "totalPrecise": round(r["total"], 4),
            "ci_low": round(r["ci_low"], 1),
            "ci_high": round(r["ci_high"], 1),
            "pillars": {pid: round(r["pillars"].get(pid, 0.0), 2) for pid in ["I", "II", "III", "IV", "V"]},
            "praw": praw,
            "p": p_norm,
            "indicators": ind_scores,
            "tied": len(r.get("indistinguishable_from", [])),
            "indistinguishable_from": r.get("indistinguishable_from", []),
            "city": city,
            "latitude": lat,
            "longitude": lng,
            "founded": founded,
            "students": students,
            "faculty": faculty,
            "metrics": metrics
        })
        
    pillars = [
        {"id": "I", "name_en": "IT Research", "name_uz": "IT ilmiy mahsuldorligi", "name_ru": "IT научная продуктивность", "full_en": "IT research productivity and impact", "full_uz": "IT ilmiy mahsuldorligi va ta'siri", "full_ru": "Продуктивность и влияние IT исследований", "nominal": 36, "effective": round(eff_weights["I"], 1), "color": "#2563EB"},
        {"id": "II", "name_en": "Open Science", "name_uz": "Ochiq fan", "name_ru": "Открытая наука", "full_en": "Open science and research integrity", "full_uz": "Ochiq fan va ilmiy halollik", "full_ru": "Открытая наука и академическая честность", "nominal": 22, "effective": round(eff_weights["II"], 1), "color": "#14B8A6"},
        {"id": "III", "name_en": "Innovation", "name_uz": "Innovatsiya", "name_ru": "Инновации", "full_en": "Innovation and student achievement", "full_uz": "Innovatsiya va talaba yutuqlari", "full_ru": "Инновации и достижения студентов", "nominal": 14, "effective": round(eff_weights["III"], 1), "color": "#7C3AED"},
        {"id": "IV", "name_en": "Integration", "name_uz": "Integratsiya", "name_ru": "Интеграция", "full_en": "Regional and international integration", "full_uz": "Mintaqaviy va xalqaro integratsiya", "full_ru": "Региональная и международная интеграция", "nominal": 16, "effective": round(eff_weights["IV"], 1), "color": "#F59E0B"},
        {"id": "V", "name_en": "Digital Maturity", "name_uz": "Raqamli yetuklik", "name_ru": "Цифровая зрелость", "full_en": "Digital maturity and open identifiers", "full_uz": "Raqamli yetuklik va ochiq identifikatorlar", "full_ru": "Цифровая зрелость и открытые идентификаторы", "nominal": 12, "effective": round(eff_weights["V"], 1), "color": "#0891B2"}
    ]
    
    indicators = [
        {"id": 1, "pillar": "I", "max": 10.0, "name_en": "Quality-weighted IT publication productivity", "name_uz": "IT nashrlarining sifat bo'yicha vaznlangan mahsuldorligi", "name_ru": "Взвешенная по качеству продуктивность IT публикаций", "active": True},
        {"id": 2, "pillar": "I", "max": 10.0, "name_en": "Citations to IT publications", "name_uz": "IT nashrlariga iqtiboslar", "name_ru": "Цитирования IT публикаций", "active": True},
        {"id": 3, "pillar": "I", "max": 9.0, "name_en": "Share of highly cited publications — PP(top 10%)", "name_uz": "Yuqori ta'sirli nashrlar ulushi — PP(top 10 %)", "name_ru": "Доля высокоцитируемых публикаций — PP(top 10%)", "active": True},
        {"id": 4, "pillar": "I", "max": 7.0, "name_en": "Overall IT publication productivity", "name_uz": "Umumiy IT ilmiy nashrlar mahsuldorligi", "name_ru": "Общая продуктивность IT публикаций", "active": True},
        {"id": 5, "pillar": "II", "max": 10.0, "name_en": "Open access share of IT publications", "name_uz": "IT nashrlarida ochiq kirish (Open Access) ulushi", "name_ru": "Доля открытого доступа (Open Access) в IT", "active": True},
        {"id": 6, "pillar": "II", "max": 12.0, "name_en": "Research integrity index", "name_uz": "Ilmiy halollik indeksi", "name_ru": "Индекс академической честности", "active": True},
        {"id": 7, "pillar": "III", "max": 7.0, "name_en": "Industry and IT company co-authorship", "name_uz": "Sanoat va IT kompaniyalari bilan hammualliflik", "name_ru": "Соавторство с промышленными и IT-компаниями", "active": True},
        {"id": 8, "pillar": "III", "max": 7.0, "name_en": "Student results in international competitions", "name_uz": "Xalqaro talabalar musobaqalari natijalari", "name_ru": "Результаты студентов в международных соревнованиях", "active": True},
        {"id": 9, "pillar": "IV", "max": 7.0, "name_en": "Regional research collaboration", "name_uz": "Mintaqaviy ilmiy hamkorlik", "name_ru": "Региональное научное сотрудничество", "active": True},
        {"id": 10, "pillar": "IV", "max": 5.0, "name_en": "International research collaboration", "name_uz": "Xalqaro ilmiy hamkorlik", "name_ru": "Международное научное сотрудничество", "active": True},
        {"id": 11, "pillar": "IV", "max": 4.0, "name_en": "Collaboration with leading research organisations", "name_uz": "Yetakchi ilmiy markazlar bilan hamkorlik", "name_ru": "Сотрудничество с ведущими научными центрами", "active": True},
        {"id": 12, "pillar": "V", "max": 7.0, "name_en": "Network and web infrastructure maturity", "name_uz": "Tarmoq va veb-infrastruktura yetukligi", "name_ru": "Зрелость сетевой и веб-инфраструктуры", "active": True},
        {"id": 13, "pillar": "V", "max": 5.0, "name_en": "Open identifiers and data readiness", "name_uz": "Ochiq identifikatorlar va ma'lumotlar tayyorligi", "name_ru": "Открытые идентификаторы и готовность данных", "active": True}
    ]
    
    # Indikatorlar ro'yxati config bilan mos bo'lishi shart
    cfg = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
    cfg_ind = {i["id"]: i for i in cfg["indicators"]}
    problems = []
    for ind in indicators:
        c = cfg_ind.get(ind["id"])
        if c is None:
            problems.append(f"{ind['id']}: config'da yo'q")
        elif c["pillar"] != ind["pillar"] or float(c["max_score"]) != float(ind["max"]):
            problems.append(f"{ind['id']}: config {c['pillar']}/{c['max_score']} != {ind['pillar']}/{ind['max']}")
    if set(cfg_ind) != {i["id"] for i in indicators}:
        problems.append(f"id to'plami farq qiladi: config {sorted(cfg_ind)}")
    if problems:
        raise SystemExit("Indikatorlar config bilan mos emas: " + "; ".join(problems))
    active = {int(k) for k in weights["indicators"]}
    for ind in indicators:
        ind["active"] = ind["id"] in active

    # Country stats
    import statistics
    c_groups = {}
    for u in unis:
        c = u["country"]
        if c not in c_groups:
            c_groups[c] = []
        c_groups[c].append(u)
        
    country_stats = []
    for c, ulist in c_groups.items():
        scores = [x["total"] for x in ulist]
        country_stats.append({
            "country": c,
            "countryCode": ulist[0]["countryCode"],
            "count": len(ulist),
            "avg": round(sum(scores)/len(scores), 1),
            "med": round(statistics.median(scores), 1),
            "min": round(min(scores), 1),
            "max": round(max(scores), 1),
            "topUni": ulist[0]["name"]
        })
        
    country_stats.sort(key=lambda x: -x["count"])
    
    # Distribution buckets
    dist_map = {"80-100": 0, "70-79": 0, "60-69": 0, "50-59": 0, "40-49": 0, "30-39": 0, "<30": 0}
    for u in unis:
        t = u["total"]
        if t >= 80: dist_map["80-100"] += 1
        elif t >= 70: dist_map["70-79"] += 1
        elif t >= 60: dist_map["60-69"] += 1
        elif t >= 50: dist_map["50-59"] += 1
        elif t >= 40: dist_map["40-49"] += 1
        elif t >= 30: dist_map["30-39"] += 1
        else: dist_map["<30"] += 1
        
    score_dist = [{"range": k, "count": v} for k, v in dist_map.items()]
    
    meta = {
        "cycleId": results_raw["cycle"]["id"],
        "labelUz": results_raw["cycle"]["label_uz"],
        "labelEn": results_raw["cycle"]["label_en"],
        "reportingYear": results_raw["cycle"]["reporting_year"],
        "pubPeriod": f"{results_raw['cycle']['publication_period']['from']}–{results_raw['cycle']['publication_period']['to']}",
        "license": results_raw["license"],
        "namingRule": results_raw["naming_rule"],
        "nActiveIndicators": len(weights["indicators"]),
        "totalRanked": len(unis),
        "totalScanned": total_scanned,
        "statusCounts": {k: int(v) for k, v in sorted(status_counts.items())}
    }

    # Indikatorlar holati (§36, §42) — Kref va faollashtirish sababi
    indicator_status = []
    for a in results_raw["activation"]:
        indicator_status.append({
            "id": int(a["indicator_id"]),
            "active": bool(a["active"]),
            "kref": round(a["kref"], 4) if a.get("kref") is not None else None,
            "krefMin": a.get("kref_min"),
            "krefMethod": a.get("kref_method"),
            "coverage": round(a.get("coverage_share") or 0, 4),
            "distinct": round(a.get("distinct_share") or 0, 4),
            "leagueSize": a.get("league_size"),
            "weight": round(float(weights["indicators"].get(str(a["indicator_id"]), 0.0)), 4),
            "reasons": a.get("reasons") or [],
        })
    indicator_status.sort(key=lambda x: x["id"])
    
    ts_code = f"""// CA-IT Rank — Cycle 0 Complete Real Dataset
// Auto-generated from cycle-0_results.json and cycle.duckdb

export interface University {{
  id: string;
  rank: number;
  name: string;
  short: string;
  slug: string;
  country: string;
  countryCode: string;
  domain: string;
  openalex?: string;
  logo: string;
  total: number;
  totalPrecise: number;
  ci_low: number;
  ci_high: number;
  pillars: Record<string, number>;
  praw: number[];
  p: number[];
  indicators: Record<string, number>;
  tied: number;
  indistinguishable_from: string[];
  city?: string;
  latitude?: number;
  longitude?: number;
  founded?: number;
  students?: number;
  faculty?: number;
  metrics: {{
    tls_grade: number;
    dnssec: number;
    security_headers: number;
    ipv6: number;
    email_security: number;
    open_repository: number;
    ror_completeness: number;
    orcid_share: number;
    P_OA: number;
    C: number;
    PALL: number;
  }};
}}

export interface Pillar {{
  id: string;
  name_en: string;
  name_uz: string;
  name_ru: string;
  full_en: string;
  full_uz: string;
  full_ru: string;
  nominal: number;
  effective: number;
  color: string;
}}

export interface Indicator {{
  id: number;
  pillar: string;
  max: number;
  name_en: string;
  name_uz: string;
  name_ru: string;
  active: boolean;
}}

export interface IndicatorStatus {{
  id: number;
  active: boolean;
  kref: number | null;
  krefMin: number | null;
  krefMethod: string | null;
  coverage: number;
  distinct: number;
  leagueSize: number;
  weight: number;
  reasons: string[];
}}

export interface CountryStat {{
  country: string;
  countryCode: string;
  count: number;
  avg: number;
  med: number;
  min: number;
  max: number;
  topUni: string;
}}

export const META = {json.dumps(meta, indent=2)};
export const PILLARS: Pillar[] = {json.dumps(pillars, indent=2)};
export const INDICATORS: Indicator[] = {json.dumps(indicators, indent=2)};
export const COUNTRY_STATS: CountryStat[] = {json.dumps(country_stats, indent=2)};
export const SCORE_DIST = {json.dumps(score_dist, indent=2)};
export const INDICATOR_STATUS: IndicatorStatus[] = {json.dumps(indicator_status, indent=2, ensure_ascii=False)};
export const UNIVERSITIES: University[] = {json.dumps(unis, indent=2)};
"""
    
    with open(out_file, "w", encoding="utf-8", newline="\r\n") as fh:
        fh.write(ts_code)
    print(f"Exported {len(unis)} universities to {out_file}")

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=WEB_DATA_DIR / "rankdata.ts")
    export(ap.parse_args().out)
