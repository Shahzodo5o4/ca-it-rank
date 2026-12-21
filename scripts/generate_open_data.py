"""Ochiq ma'lumotlar paketi: web/public/data/{rankings,publications}_dataset.{json,xlsx}

    python scripts/generate_open_data.py

Manbalar: web/src/data/rankdata.ts (export_rankdata_ts.py yaratadi) va
web/src/data/research_by_year.json (export_research_by_year.py yaratadi).
Yillik qiymatlar faqat tekshiruvdan o'tgan bo'lsa yoziladi, aks holda bo'sh.
"""
import os
import re
import json
import pandas as pd

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUBLIC_DATA_DIR = os.path.join(ROOT_DIR, 'web', 'public', 'data')
RANKDATA_TS = os.path.join(ROOT_DIR, 'web', 'src', 'data', 'rankdata.ts')
RESEARCH_FILE = os.path.join(ROOT_DIR, 'web', 'src', 'data', 'research_by_year.json')

os.makedirs(PUBLIC_DATA_DIR, exist_ok=True)

def _ts_const(src, name):
    m = re.search(r'export const %s(?:: [\w\[\]]+)? = (.*?);\s*\n(?=export|\Z)' % name, src, re.S)
    if not m:
        raise SystemExit(f"rankdata.ts da {name} topilmadi")
    return json.loads(m.group(1))


def load_rankdata():
    with open(RANKDATA_TS, 'r', encoding='utf-8') as f:
        src = f.read().replace('\r\n', '\n')
    return _ts_const(src, 'UNIVERSITIES'), _ts_const(src, 'PILLARS'), _ts_const(src, 'INDICATORS')

def generate_rankings_dataset(universities, pillars, indicators):
    ind_dict = {str(i['id']): i for i in indicators if i['active']}
    universities = sorted(universities, key=lambda x: x['rank'])
    country_rank = {}
    for u in universities:
        cc = u.get('countryCode', '')
        country_rank[u['id']] = sum(1 for v in universities if v.get('countryCode') == cc and v['rank'] < u['rank']) + 1
    
    json_data = []
    
    for uni in universities:
        uni_data = {
            "Rank": uni['rank'],
            "University Name": uni['name'],
            "ROR ID": uni['id'],
            "OpenAlex ID": uni.get('openalex', ''),
            "Domain": uni.get('domain', ''),
            "Country Code": uni.get('countryCode', ''),
            "Country Rank": country_rank[uni['id']],
            "Total Score": round(uni.get('totalPrecise', uni['total']), 4),
            "CI Low (95%)": uni.get('ci_low'),
            "CI High (95%)": uni.get('ci_high'),
        }
        
        for pillar in pillars:
            pid = pillar['id']
            p_name = pillar.get('name_en', '')
            uni_data[f"Pillar {pid}: {p_name}"] = round(uni['pillars'].get(pid, 0), 4)
            
            pillar_inds = [ind for ind in indicators if ind['pillar'] == pid and ind['active']]
            for ind in pillar_inds:
                ind_id = str(ind['id'])
                ind_name = ind.get('name_en', '')
                uni_data[f"Ind {ind_id}: {ind_name}"] = round(uni['indicators'].get(ind_id, 0), 4)
        
        json_data.append(uni_data)
        
    # Write JSON
    json_path = os.path.join(PUBLIC_DATA_DIR, 'rankings_dataset.json')
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(json_data, f, ensure_ascii=False, indent=2)
        
    # Write Excel with merged cells
    xlsx_path = os.path.join(PUBLIC_DATA_DIR, 'rankings_dataset.xlsx')
    workbook = pd.ExcelWriter(xlsx_path, engine='xlsxwriter').book
    worksheet = workbook.add_worksheet('Rankings cycle-0')
    
    # Formats
    header_fmt = workbook.add_format({
        'bold': True, 'bg_color': '#1E293B', 'font_color': 'white', 
        'border': 1, 'text_wrap': True, 'valign': 'vcenter', 'align': 'center'
    })
    
    pillar_colors = {
        'I': '#2563EB', 'II': '#14B8A6', 'III': '#EA580C', 'IV': '#059669', 'V': '#E11D48'
    }
    
    # Base columns
    base_cols = [
        ("Rank", 8), ("University Name", 40), ("ROR ID", 12), 
        ("OpenAlex ID", 15), ("Domain", 20), ("Country Code", 10), ("Country Rank", 10),
        ("Total Score", 12), ("CI Low (95%)", 10), ("CI High (95%)", 10)
    ]
    
    col_idx = 0
    # Write base headers (merged over row 0 and 1)
    for col_name, width in base_cols:
        worksheet.merge_range(0, col_idx, 1, col_idx, col_name, header_fmt)
        worksheet.set_column(col_idx, col_idx, width)
        col_idx += 1
        
    # Write pillars and indicators
    for pillar in pillars:
        pid = pillar['id']
        p_name = pillar.get('name_en', '')
        pillar_inds = [ind for ind in indicators if ind['pillar'] == pid and ind['active']]
        
        p_fmt = workbook.add_format({
            'bold': True, 'bg_color': pillar_colors.get(pid, '#2563EB'), 'font_color': 'white', 
            'border': 1, 'text_wrap': True, 'valign': 'vcenter', 'align': 'center'
        })
        
        i_fmt = workbook.add_format({
            'bold': True, 'bg_color': '#F1F5F9', 'font_color': '#0F172A', 
            'border': 1, 'text_wrap': True, 'valign': 'vcenter', 'align': 'center'
        })
        
        num_inds = len(pillar_inds)
        # Merge over pillar total + its indicators
        start_col = col_idx
        end_col = col_idx + num_inds
        worksheet.merge_range(0, start_col, 0, end_col, f"Pillar {pid}: {p_name}", p_fmt)
        
        # Row 1 sub-headers
        worksheet.write(1, col_idx, "Pillar Total", p_fmt)
        worksheet.set_column(col_idx, col_idx, 12)
        col_idx += 1
        
        for ind in pillar_inds:
            ind_id = str(ind['id'])
            worksheet.write(1, col_idx, f"Ind {ind_id}", i_fmt)
            worksheet.set_column(col_idx, col_idx, 10)
            col_idx += 1
            
    # Write data rows
    row_idx = 2
    for uni in universities:
        c = 0
        worksheet.write(row_idx, c, uni['rank']); c+=1
        worksheet.write(row_idx, c, uni['name']); c+=1
        worksheet.write(row_idx, c, uni['id']); c+=1
        worksheet.write(row_idx, c, uni.get('openalex', '')); c+=1
        worksheet.write(row_idx, c, uni.get('domain', '')); c+=1
        worksheet.write(row_idx, c, uni.get('countryCode', '')); c+=1
        worksheet.write(row_idx, c, country_rank[uni['id']]); c+=1
        worksheet.write(row_idx, c, round(uni.get('totalPrecise', uni['total']), 4)); c+=1
        worksheet.write(row_idx, c, uni.get('ci_low')); c+=1
        worksheet.write(row_idx, c, uni.get('ci_high')); c+=1
        
        for pillar in pillars:
            pid = pillar['id']
            worksheet.write(row_idx, c, round(uni['pillars'].get(pid, 0), 4)); c+=1
            pillar_inds = [ind for ind in indicators if ind['pillar'] == pid and ind['active']]
            for ind in pillar_inds:
                ind_id = str(ind['id'])
                worksheet.write(row_idx, c, round(uni['indicators'].get(ind_id, 0), 4)); c+=1
                
        row_idx += 1
        
    worksheet.freeze_panes(2, 2)
    workbook.close()
    
    print(f"Generated {len(json_data)} rows for Rankings Dataset")


def generate_publications_dataset(universities):
    with open(RESEARCH_FILE, 'r', encoding='utf-8') as f:
        research = json.load(f)

    json_data = []
    years = list(range(2021, 2026))  # 2021-2025

    for uni in sorted(universities, key=lambda u: u['rank']):
        ror = uni['id']
        e = research.get(ror) or {}
        pubs = e.get('pubs') if e.get('pubs_verified') else None
        cits = e.get('cits') if e.get('cits_verified') else None
        record = {
            "University Name": uni['name'],
            "ROR ID": ror,
            "OpenAlex ID": uni.get('openalex', ''),
            "Domain": uni.get('domain', ''),
            "Country Code": uni.get('countryCode', ''),
        }
        for yr in years:
            record[f"{yr} Publications"] = pubs.get(str(yr), 0) if pubs else None
            record[f"{yr} Citations"] = cits.get(str(yr), 0) if cits else None
        # Jami qiymatlar — reyting hisoblangan rasmiy PALL va C (o'z-o'zini iqtibos ayrilgan)
        record["Total Publications (2021-2025)"] = int(uni['metrics']['PALL'])
        record["Total Citations (2021-2025)"] = int(uni['metrics']['C'])
        record["Yearly publications verified"] = bool(pubs)
        record["Yearly citations verified"] = bool(cits)
        json_data.append(record)

    # Write JSON
    json_path = os.path.join(PUBLIC_DATA_DIR, 'publications_dataset.json')
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(json_data, f, ensure_ascii=False, indent=2)
        
    # Write Excel
    xlsx_path = os.path.join(PUBLIC_DATA_DIR, 'publications_dataset.xlsx')
    workbook = pd.ExcelWriter(xlsx_path, engine='xlsxwriter').book
    worksheet = workbook.add_worksheet('Publications & Citations')
    
    header_fmt = workbook.add_format({
        'bold': True, 'bg_color': '#1E293B', 'font_color': 'white', 
        'border': 1, 'text_wrap': True, 'valign': 'vcenter', 'align': 'center'
    })
    year_fmt = workbook.add_format({
        'bold': True, 'bg_color': '#14B8A6', 'font_color': 'white', 
        'border': 1, 'text_wrap': True, 'valign': 'vcenter', 'align': 'center'
    })
    total_fmt = workbook.add_format({
        'bold': True, 'bg_color': '#EA580C', 'font_color': 'white', 
        'border': 1, 'text_wrap': True, 'valign': 'vcenter', 'align': 'center'
    })
    sub_fmt = workbook.add_format({
        'bold': True, 'bg_color': '#F1F5F9', 'font_color': '#0F172A', 
        'border': 1, 'valign': 'vcenter', 'align': 'center'
    })
    
    base_cols = [
        ("University Name", 40), ("ROR ID", 12), ("OpenAlex ID", 15), 
        ("Domain", 20), ("Country Code", 15)
    ]
    
    col_idx = 0
    for col_name, width in base_cols:
        worksheet.merge_range(0, col_idx, 1, col_idx, col_name, header_fmt)
        worksheet.set_column(col_idx, col_idx, width)
        col_idx += 1
        
    for yr in years:
        worksheet.merge_range(0, col_idx, 0, col_idx + 1, str(yr), year_fmt)
        worksheet.write(1, col_idx, "Pubs", sub_fmt)
        worksheet.write(1, col_idx + 1, "Cites", sub_fmt)
        worksheet.set_column(col_idx, col_idx + 1, 10)
        col_idx += 2
        
    worksheet.merge_range(0, col_idx, 0, col_idx + 1, "Total (2021-2025)", total_fmt)
    worksheet.write(1, col_idx, "Pubs", sub_fmt)
    worksheet.write(1, col_idx + 1, "Cites", sub_fmt)
    worksheet.set_column(col_idx, col_idx + 1, 12)
    
    row_idx = 2
    for record in json_data:
        c = 0
        worksheet.write(row_idx, c, record['University Name']); c+=1
        worksheet.write(row_idx, c, record['ROR ID']); c+=1
        worksheet.write(row_idx, c, record['OpenAlex ID']); c+=1
        worksheet.write(row_idx, c, record['Domain']); c+=1
        worksheet.write(row_idx, c, record['Country Code']); c+=1
        
        for yr in years:
            for key in (f"{yr} Publications", f"{yr} Citations"):
                if record[key] is None:
                    worksheet.write_blank(row_idx, c, None)
                else:
                    worksheet.write(row_idx, c, record[key])
                c += 1
            
        worksheet.write(row_idx, c, record["Total Publications (2021-2025)"]); c+=1
        worksheet.write(row_idx, c, record["Total Citations (2021-2025)"]); c+=1
        row_idx += 1
        
    worksheet.freeze_panes(2, 1)
    workbook.close()
    
    print(f"Generated {len(json_data)} rows for Publications Dataset")

# ---------------------------------------------------------------------------
# Qo'shimcha to'plamlar: CSV nusxalar, xom kirish qiymatlari, nashrlar ro'yxati,
# manzillar, ustunlar izohi va manifest (fayl hajmi, qatorlar, sha256)
# ---------------------------------------------------------------------------
import csv
import hashlib
import shutil
import tempfile
from datetime import date

CYCLE = 'cycle-0'
DB_PATH = os.path.join(ROOT_DIR, 'out', 'cycle.duckdb')
ADDR_CSV = os.path.join(ROOT_DIR, 'data', 'uni_addresses.csv')
RAW_ORDER = ['TA', 'PALL', 'P1', 'P2', 'P3', 'P4', 'P5', 'P6', 'C', 'P_top10', 'P_OA',
             'P_total', 'R', 'D', 'U', 'P_IND', 'A1', 'A2', 'A3', 'P_MO', 'P_XOR', 'P_TOP',
             'tls_grade', 'dnssec', 'security_headers', 'ipv6', 'email_security', 'open_repository',
             'eduroam', 'ror_completeness', 'orcid_share', 'doi_share', 'ror_in_affiliation']


def write_csv(name, rows, fields):
    path = os.path.join(PUBLIC_DATA_DIR, name)
    with open(path, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: ('' if r.get(k) is None else r.get(k)) for k in fields})


def write_simple_xlsx(name, sheet, rows, fields, widths=None):
    path = os.path.join(PUBLIC_DATA_DIR, name)
    wb = pd.ExcelWriter(path, engine='xlsxwriter').book
    ws = wb.add_worksheet(sheet)
    hf = wb.add_format({'bold': True, 'bg_color': '#1E293B', 'font_color': 'white', 'border': 1,
                        'text_wrap': True, 'valign': 'vcenter'})
    for c, k in enumerate(fields):
        ws.write(0, c, k, hf)
        ws.set_column(c, c, (widths or {}).get(k, 14))
    for r_i, r in enumerate(rows, start=1):
        for c, k in enumerate(fields):
            v = r.get(k)
            if v is None or v == '':
                ws.write_blank(r_i, c, None)
            else:
                ws.write(r_i, c, v)
    ws.freeze_panes(1, 0)
    wb.close()


def load_db_tables(universities):
    import duckdb
    ids = {u['id'] for u in universities}
    with tempfile.TemporaryDirectory() as tmp:
        db = os.path.join(tmp, 'cycle.duckdb')
        shutil.copy(DB_PATH, db)
        con = duckdb.connect(db, read_only=True)
        raw = con.execute(
            """SELECT ror_id, input_name, value FROM (
                 SELECT *, row_number() OVER (PARTITION BY ror_id, input_name
                        ORDER BY indicator_id, version DESC, recorded_at DESC) rn
                 FROM raw_values WHERE cycle_id = ? AND status = 'active') WHERE rn = 1""",
            [CYCLE]).fetchall()
        works = con.execute(
            """SELECT ror_id, work_id, COALESCE(doi, ''), publication_year, linkage_type
               FROM linked_works WHERE cycle_id = ? ORDER BY ror_id, publication_year, work_id""",
            [CYCLE]).fetchall()
        con.close()
    raw_by = {}
    for ror, name, val in raw:
        if ror in ids:
            raw_by.setdefault(ror, {})[name] = val
    return raw_by, [w for w in works if w[0] in ids]


def num(v):
    if v is None:
        return None
    return int(v) if float(v).is_integer() else round(float(v), 6)


def generate_extra(universities):
    unis = sorted(universities, key=lambda u: u['rank'])
    by_id = {u['id']: u for u in unis}
    raw_by, works = load_db_tables(unis)

    # 1) Xom kirish qiymatlari
    raw_fields = ['Rank', 'ROR ID', 'University Name', 'Country Code'] + RAW_ORDER
    raw_rows = []
    for u in unis:
        r = {'Rank': u['rank'], 'ROR ID': u['id'], 'University Name': u['name'],
             'Country Code': u.get('countryCode', '')}
        for k in RAW_ORDER:
            r[k] = num(raw_by.get(u['id'], {}).get(k))
        raw_rows.append(r)
    with open(os.path.join(PUBLIC_DATA_DIR, 'raw_inputs.json'), 'w', encoding='utf-8') as f:
        json.dump(raw_rows, f, ensure_ascii=False, indent=1)
    write_csv('raw_inputs.csv', raw_rows, raw_fields)
    write_simple_xlsx('raw_inputs.xlsx', 'Raw inputs', raw_rows, raw_fields, {'University Name': 40})

    # 2) Nashrlar ro'yxati (har bir OTMga bog'langan IT nashrlar)
    w_fields = ['ROR ID', 'University', 'Country Code', 'OpenAlex Work ID', 'DOI', 'Publication Year', 'Linkage']
    w_rows = [{'ROR ID': r, 'University': by_id[r]['short'], 'Country Code': by_id[r].get('countryCode', ''),
               'OpenAlex Work ID': wid, 'DOI': doi, 'Publication Year': y, 'Linkage': lt}
              for r, wid, doi, y, lt in works]
    cnt = {}
    for r in w_rows:
        cnt[r['ROR ID']] = cnt.get(r['ROR ID'], 0) + 1
    bad = [u['id'] for u in unis if cnt.get(u['id'], 0) != int(u['metrics']['PALL'])]
    if bad:
        raise SystemExit(f"linked_works PALL ga mos emas: {bad}")
    write_csv('linked_works.csv', w_rows, w_fields)
    write_simple_xlsx('linked_works.xlsx', 'Linked works', w_rows, w_fields,
                      {'DOI': 34, 'OpenAlex Work ID': 16})

    # 3) Manzillar
    a_fields = ['ROR ID', 'University Name', 'Country Code', 'City', 'Address (EN)', 'Address (local)',
                'Postal Code', 'Latitude', 'Longitude', 'Coordinates Approximate', 'Address Source',
                'Source Type', 'Checked']
    with open(ADDR_CSV, encoding='utf-8') as f:
        addr = {r['ror_id']: r for r in csv.DictReader(f)}
    a_rows = []
    for u in unis:
        a = addr.get(u['id'], {})
        a_rows.append({
            'ROR ID': u['id'], 'University Name': u['name'], 'Country Code': u.get('countryCode', ''),
            'City': u.get('city', ''), 'Address (EN)': a.get('address_en') or None,
            'Address (local)': a.get('address_local') or None, 'Postal Code': a.get('postal_code') or None,
            'Latitude': float(a['lat']) if a.get('lat') else None,
            'Longitude': float(a['lng']) if a.get('lng') else None,
            'Coordinates Approximate': (a.get('coord_approx') == 'True') if a.get('lat') else None,
            'Address Source': a.get('source_url') or None, 'Source Type': a.get('source_type') or None,
            'Checked': a.get('checked') or None,
        })
    with open(os.path.join(PUBLIC_DATA_DIR, 'addresses.json'), 'w', encoding='utf-8') as f:
        json.dump(a_rows, f, ensure_ascii=False, indent=1)
    write_csv('addresses.csv', a_rows, a_fields)
    write_simple_xlsx('addresses.xlsx', 'Addresses', a_rows, a_fields,
                      {'University Name': 40, 'Address (EN)': 50, 'Address (local)': 50, 'Address Source': 40})

    # 4) Mavjud to'plamlarning CSV nusxasi
    for base in ('rankings_dataset', 'publications_dataset'):
        with open(os.path.join(PUBLIC_DATA_DIR, base + '.json'), encoding='utf-8') as f:
            rows = json.load(f)
        write_csv(base + '.csv', rows, list(rows[0].keys()))

    print(f"raw_inputs: {len(raw_rows)}, linked_works: {len(w_rows)}, addresses: {len(a_rows)}")
    return {'rankings_dataset': len(unis), 'publications_dataset': len(unis), 'raw_inputs': len(raw_rows),
            'linked_works': len(w_rows), 'addresses': len(a_rows)}


DICT_ROWS = [
    # (to'plam, ustun, UZ, EN)
    ('rankings_dataset', 'Total Score', "Umumiy ball (0–100)", 'Total score (0–100)'),
    ('rankings_dataset', 'Country Rank', "Mamlakat ichidagi o'rin", 'Rank within the country'),
    ('rankings_dataset', 'CI Low / CI High (95%)', "Umumiy ball uchun 95% ishonch oralig'i", '95% confidence interval of the total score'),
    ('rankings_dataset', 'Pillar …', "Ustun bo'yicha ball (ustun maksimaligacha)", 'Pillar score (up to the pillar maximum)'),
    ('rankings_dataset', 'Ind N …', "Indikator balli (indikator maksimaligacha)", 'Indicator score (up to the indicator maximum)'),
    ('publications_dataset', 'YYYY Publications / Citations', "Yil bo'yicha IT nashrlar va ularga iqtiboslar; yig'indisi jami qiymatga teng", 'Yearly IT works and citations; they sum to the totals'),
    ('raw_inputs', '(bo\'sh katak)', "Qiymat o'lchanmagan yoki manbada mavjud emas (reytingda 0 deb olinadi)", 'Not measured or not available at the source (scored as 0)'),
    ('raw_inputs', 'TA', "Faol IT mualliflar (2021–2025 da kamida 2 ta IT nashr)", 'Active IT authors (at least 2 IT works in 2021–2025)'),
    ('raw_inputs', 'PALL', "IT nashrlar soni (qaytarib olinganlar chiqarilgan)", 'IT publications (retracted works excluded)'),
    ('raw_inputs', 'P1–P6', "Nashr manbasi sifati guruhlari bo'yicha IT nashrlar (P1 — eng yuqori)", 'IT works by venue quality band (P1 — highest)'),
    ('raw_inputs', 'C', "IT nashrlarga iqtiboslar (o'z-o'zini iqtibos ayrilgan)", 'Citations to IT works (self-citations excluded)'),
    ('raw_inputs', 'P_top10', "Sohasida eng ko'p iqtibos olgan 10% ga kiruvchi nashrlar", 'Works in the top 10% most cited of their field'),
    ('raw_inputs', 'P_OA', "Ochiq kirishdagi IT nashrlar", 'Open-access IT works'),
    ('raw_inputs', 'P_total, R, D, U', "Ilmiy halollik: barcha nashrlar, qaytarib olingan, indeksdan chiqarilgan manba, indekslanmagan manba", 'Integrity: all works, retracted, delisted venue, unindexed venue'),
    ('raw_inputs', 'P_IND', "Kompaniyalar bilan hammualliflikdagi nashrlar", 'Works co-authored with companies'),
    ('raw_inputs', 'A1–A3', "Xalqaro talabalar musobaqalaridagi natijalar (daraja bo'yicha)", 'International student competition results (by tier)'),
    ('raw_inputs', 'P_MO, P_XOR, P_TOP', "Mintaqaviy, xalqaro va jahondagi yetakchi 500 tashkilot bilan hamkorlikdagi nashrlar", 'Works with regional, international and global top-500 partners'),
    ('raw_inputs', 'tls_grade … eduroam', "Veb va tarmoq infratuzilmasi tekshiruvlari", 'Web and network infrastructure checks'),
    ('raw_inputs', 'ror_completeness … ror_in_affiliation', "Ochiq identifikatorlar: ROR yozuvi to'liqligi, ORCID, DOI va affiliatsiyada ROR ulushi", 'Open identifiers: ROR record completeness, ORCID, DOI and ROR-in-affiliation shares'),
    ('linked_works', 'Linkage', "Nashr OTMga qanday bog'langan: ror — ROR orqali, name — nom orqali", 'How the work is linked: ror — via ROR, name — via name'),
    ('addresses', 'Coordinates Approximate', "true — koordinata binoni emas, xarita yoki shahar markazini bildiradi", 'true — map or city centre rather than the building'),
    ('addresses', 'Source Type', "official — rasmiy sayt; other — ochiq katalog", 'official — university website; other — public directory'),
]


def write_dictionary():
    rows = [{'Dataset': d, 'Column': c, 'Description (UZ)': uz, 'Description (EN)': en} for d, c, uz, en in DICT_ROWS]
    fields = ['Dataset', 'Column', 'Description (UZ)', 'Description (EN)']
    write_csv('data_dictionary.csv', rows, fields)
    write_simple_xlsx('data_dictionary.xlsx', 'Dictionary', rows, fields,
                      {'Dataset': 20, 'Column': 32, 'Description (UZ)': 70, 'Description (EN)': 70})


def write_manifest(counts):
    files = {}
    for name in sorted(os.listdir(PUBLIC_DATA_DIR)):
        if name == 'manifest.json':
            continue
        with open(os.path.join(PUBLIC_DATA_DIR, name), 'rb') as f:
            data = f.read()
        files[name] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    previews = {}
    for base in ('rankings_dataset', 'publications_dataset', 'raw_inputs', 'addresses'):
        with open(os.path.join(PUBLIC_DATA_DIR, base + '.json'), encoding='utf-8') as f:
            previews[base] = json.load(f)[:5]
    with open(os.path.join(PUBLIC_DATA_DIR, 'linked_works.csv'), encoding='utf-8-sig') as f:
        rd = csv.DictReader(f)
        previews['linked_works'] = [next(rd) for _ in range(5)]
    manifest = {
        'cycle': CYCLE, 'publication_period': '2021-2025', 'generated': date.today().isoformat(),
        'license': 'CC BY 4.0', 'rows': counts, 'files': files, 'previews': previews,
    }
    with open(os.path.join(PUBLIC_DATA_DIR, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    unis, pillars, inds = load_rankdata()
    if unis:
        generate_rankings_dataset(unis, pillars, inds)
        generate_publications_dataset(unis)
        counts = generate_extra(unis)
        write_dictionary()
        write_manifest(counts)
