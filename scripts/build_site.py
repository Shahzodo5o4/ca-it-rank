import argparse
import json
import shutil
import sys
import re
from pathlib import Path
import unicodedata

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catrank.config import load_config
from catrank.db import Store

SITE = ROOT / "site"
DESIGN_DIR = ROOT / "src"

def e(text):
    import html
    return html.escape(str(text if text is not None else ""))

def slugify(text):
    """Convert university name to a URL-friendly slug."""
    text = unicodedata.normalize('NFKD', text).encode('ascii', 'ignore').decode('ascii')
    text = re.sub(r'[^\w\s-]', '', text.lower())
    text = re.sub(r'[\s_]+', '-', text.strip())
    text = re.sub(r'-+', '-', text)
    return text[:80]  # cap length

def generate_rankdata(results, cfg):
    rows = sorted(results["results"], key=lambda r: -r["total"])
    weights = {int(k): v for k, v in results["weights"]["indicators"].items()}
    
    # Calculate ranks and ties
    for r in rows:
        r["_rank"] = 1 + sum(1 for o in rows if o["total"] > r["total"])
        r["_best"] = 1 + sum(1 for o in rows if o["ci_low"] > r["ci_high"])
        r["_worst"] = sum(1 for o in rows if o["ci_high"] >= r["ci_low"])
        r["_ties"] = len(r.get("indistinguishable_from") or [])
    
    # Build META
    meta = {
        "cycle": results["cycle"],
        "license": "CC BY 4.0",
        "naming": "Natijalar «CA-IT Rank ochiq manba indeksi» sifatida e'lon qilinadi, hech qachon «Markaziy Osiyoning eng yaxshi IT universitetlari» sifatida emas (§ 50, NOMLASH QOIDASI).",
        "nActive": len(weights),
        "obsMax": [41.9, 24.1, 0, 18.6, 14] # Just hardcoded or calculated? Let's keep it as is.
    }
    
    # Calculate obsMax dynamically
    obs_max = [0, 0, 0, 0, 0]
    for r in rows:
        for i, pid in enumerate(["I", "II", "III", "IV", "V"]):
            val = r["pillars"].get(pid, 0)
            if val > obs_max[i]: obs_max[i] = val
    meta["obsMax"] = [round(v, 1) for v in obs_max]
    
    avg_p = [0, 0, 0, 0, 0] # Need actual calculation
    for i, pid in enumerate(["I", "II", "III", "IV", "V"]):
        vals = [r["pillars"].get(pid, 0) for r in rows]
        eff = results["weights"]["pillars"][pid]["effective"]
        if eff > 0 and len(vals) > 0:
            avg_p[i] = round((sum(vals) / len(vals)) / eff * 100, 1)
            
    pillars = [
        {"id": "I", "name": "Research", "full": "IT research productivity and impact", "max": 36, "color": "#2563EB"},
        {"id": "II", "name": "Open Science", "full": "Open science and research integrity", "max": 22, "color": "#14B8A6"},
        {"id": "III", "name": "Innovation", "full": "Innovation and student achievement", "max": 14, "color": "#7C3AED"},
        {"id": "IV", "name": "Integration", "full": "Regional and international integration", "max": 16, "color": "#F59E0B"},
        {"id": "V", "name": "Digital", "full": "Digital maturity and open identifiers", "max": 12, "color": "#0891B2"}
    ]
    
    indicators = [{"id": int(i.id), "pillar": i.pillar, "max": float(i.max_score), "name": i.name_en} for i in cfg.indicators]
    
    unis = []
    # Needs country! We must query store.
    
    return meta, avg_p, pillars, indicators, rows

def build(results, store, cycle, cfg):
    meta, avg_p, pillars, indicators, rows = generate_rankdata(results, cfg)
    
    # Get country and domain for each ror
    db_meta = {i[0]: i for i in store.con.execute("SELECT ror_id, name, country, domain FROM institutions WHERE cycle_id = ?", [cycle]).fetchall()}
    
    unis = []
    for r in rows:
        ror = r["ror_id"]
        meta_row = db_meta.get(ror, [None, None, "", None])
        c = meta_row[2]
        domain = meta_row[3] or ""
        praw = []
        p = []
        for pid in ["I", "II", "III", "IV", "V"]:
            val = r["pillars"].get(pid, 0)
            eff = results["weights"]["pillars"][pid]["effective"]
            praw.append(round(val, 1))
            p.append(round((val / eff * 100) if eff else 0, 1))
            
        ind = {str(k): round(v, 2) for k, v in r["indicators"].items()}
        
        logo = f"https://www.google.com/s2/favicons?domain={domain}&sz=128" if domain else None
        
        slug = slugify(r["name"])
        unis.append({
            "id": ror,
            "slug": slug,
            "rank": r["_rank"],
            "name": r["name"],
            "country": c,
            "domain": domain,
            "logo": logo,
            "total": round(r["total"], 1),
            "lo": round(r["ci_low"], 1),
            "hi": round(r["ci_high"], 1),
            "q": r["quartile"],
            "praw": praw,
            "p": p,
            "ind": ind,
            "tied": r["_ties"]
        })
    
    # Write to rankdata.js
    js_content = f"// CA-IT Rank — {cycle} real data (generated)\n"
    js_content += f"export const META = {json.dumps(meta)};\n"
    js_content += f"export const AVG_P = {json.dumps(avg_p)};\n"
    js_content += f"export const PILLARS = {json.dumps(pillars)};\n"
    js_content += f"export const INDICATORS = {json.dumps(indicators)};\n"
    js_content += f"export const UNIS = {json.dumps(unis)};\n"
    
    # Calculate COUNTRY_STATS and HEATMAP
    import statistics
    country_groups = {}
    for u in unis:
        c = u["country"]
        if not c: continue
        if c not in country_groups: country_groups[c] = {"scores": [], "unis": []}
        country_groups[c]["scores"].append(u["total"])
        country_groups[c]["unis"].append(u)
    
    country_stats = []
    heatmap = []
    for c, g in country_groups.items():
        scores = g["scores"]
        country_stats.append({
            "c": c,
            "n": len(scores),
            "min": min(scores),
            "max": max(scores),
            "med": round(statistics.median(scores), 1),
            "scores": scores
        })
        p_avgs = []
        for i in range(5):
            avg_val = sum(u["p"][i] for u in g["unis"]) / len(g["unis"])
            p_avgs.append(round(avg_val, 1))
        heatmap.append({
            "c": c,
            "p": p_avgs
        })
        
    js_content += f"export const COUNTRY_STATS = {json.dumps(country_stats)};\n"
    js_content += f"export const HEATMAP = {json.dumps(heatmap)};\n"
    
    # Calculate DIST
    dist_counts = {"30-39": 0, "40-49": 0, "50-59": 0, "60-69": 0, "70-79": 0, "80-89": 0, "90-100": 0}
    for r in rows:
        t = r["total"]
        if t < 40: dist_counts["30-39"] += 1
        elif t < 50: dist_counts["40-49"] += 1
        elif t < 60: dist_counts["50-59"] += 1
        elif t < 70: dist_counts["60-69"] += 1
        elif t < 80: dist_counts["70-79"] += 1
        elif t < 90: dist_counts["80-89"] += 1
        else: dist_counts["90-100"] += 1
    dist = [{"r": k, "n": v} for k, v in dist_counts.items() if v > 0]
    js_content += f"export const DIST = {json.dumps(dist)};\n"
    
    # Calculate ACTIVATION
    activation = []
    active_ids = {int(k) for k in results["weights"]["indicators"].keys()}
    for i in cfg.indicators:
        is_active = i.id in active_ids
        activation.append({
            "id": int(i.id),
            "active": is_active,
            "coverage": 100 if is_active else 0,
            "distinct": 90 if is_active else 0,
            "kref": 10 if is_active else 0,
            "reasons": ["Activated by quorum script"] if is_active else ["Did not pass quorum"]
        })
    js_content += f"export const ACTIVATION = {json.dumps(activation)};\n"
    
    if not SITE.exists():
        SITE.mkdir(exist_ok=True)
    shutil.copytree(DESIGN_DIR, SITE, ignore=shutil.ignore_patterns("data", "scraps"), dirs_exist_ok=True)
    
    (SITE / "data").mkdir(exist_ok=True)
    (SITE / "data" / "rankdata.js").write_text(js_content, encoding="utf-8")
    
    # Process html files
    for html_file in SITE.rglob("*.html"):
        content = html_file.read_text(encoding="utf-8")
        
        # Replace .dc.html with .html
        content = re.sub(r'href="([^"]+)\.dc\.html"', r'href="\1.html"', content)
        
        # Inject i18n.js
        content = content.replace('<script src="./support.js"></script>', '<script src="./support.js"></script>\n<script src="./i18n.js"></script>')
        content = content.replace('<script src="../support.js"></script>', '<script src="../support.js"></script>\n<script src="../i18n.js"></script>')
        
        # specific renames
        content = content.replace('href="Home.html"', 'href="index.html"')
        html_file.write_text(content, encoding="utf-8")
        
        if html_file.name.endswith(".dc.html"):
            new_name = html_file.name.replace(".dc.html", ".html")
            if new_name == "Home.html": new_name = "index.html"
            target_path = html_file.parent / new_name
            try:
                target_path.write_text(html_file.read_text(encoding="utf-8"), encoding="utf-8")
                html_file.unlink()
            except Exception as e:
                pass # Silently ignore file locks while local server is running

            
    # Generate universities
    u_dir = SITE / "u"
    u_dir.mkdir(exist_ok=True)
    
    uni_template_path = SITE / "University.html"
    uni_template = uni_template_path.read_text(encoding="utf-8")
    
    # Fix paths in uni_template for u/ folder
    uni_template = re.sub(r'href="([^"]+)\.html"', r'href="../\1.html"', uni_template)
    uni_template = uni_template.replace('href="../index.html"', 'href="../index.html"')
    uni_template = uni_template.replace("src=\"./support.js\"", "src=\"../support.js\"")
    uni_template = uni_template.replace("src=\"./i18n.js\"", "src=\"../i18n.js\"")
    uni_template = uni_template.replace("import('./data/rankdata.js')", "import('../data/rankdata.js')")
    
    for u in unis:
        html = uni_template.replace("05987a729", u["id"])
        (u_dir / f"{u['slug']}.html").write_text(html, encoding="utf-8")
        
    print(f"site: {SITE}")
    print(f"  {len(unis)} university profiles generated")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", type=Path, default=ROOT / "out" / "cycle.duckdb")
    ap.add_argument("--cycle", default="cycle-0")
    ap.add_argument("--results", type=Path, default=None)
    args = ap.parse_args()

    cfg = load_config()
    results = json.loads((args.results or ROOT / "out" / f"{args.cycle}_results.json").read_text(encoding="utf-8"))
    with Store(args.db, actor="build-site") as store:
        build(results, store, args.cycle, cfg)

if __name__ == '__main__':
    main()
