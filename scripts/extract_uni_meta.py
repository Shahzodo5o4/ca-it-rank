#!/usr/bin/env python3
"""Extract metadata (city, founded, students, faculty, logo) using ROR and Wikidata.
This script parses the local ROR cache to get Wikidata IDs and queries the Wikidata SPARQL API.
Outputs to web/src/data/uni_meta.json.
"""

import json
import sys
import requests
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catrank.connectors.ror import RorConnector

def main():
    results_path = ROOT / "out" / "cycle-0_results.json"
    if not results_path.exists():
        print(f"Results file not found at {results_path}")
        return 1
        
    results = json.loads(results_path.read_text(encoding="utf-8"))
    
    # We use RorConnector to read from cache.
    connector = RorConnector(cache_dir=ROOT / "cache" / "ror", use_cache=True, use_v2=False)
    
    ror_ids = [r["ror_id"] for r in results["results"]]
    
    wd_ids = []
    meta = {}
    
    print(f"Extracting ROR metadata for {len(ror_ids)} institutions...")
    for ror_id in ror_ids:
        try:
            record = connector.fetch(ror_id)
        except Exception as e:
            print(f"Error fetching ROR {ror_id}: {e}")
            record = None
            
        city = ""
        lat = None
        lng = None
        est = None
        wd = ""
        domain = ""
        
        if record:
            # Extract domain from links
            links = record.raw.get("links", [])
            for link in links:
                if link.get("type") == "website":
                    val = link.get("value", "")
                    if "://" in val:
                        domain = val.split("://")[1].split("/")[0]
                    else:
                        domain = val.split("/")[0]
                    domain = domain.replace("www.", "")
                    break

            # Extract Wikidata ID from external_ids
            ext = record.raw.get("external_ids", {})
            if "Wikidata" in ext:
                wd = ext["Wikidata"].get("preferred")
                if not wd and ext["Wikidata"].get("all"):
                    wd = ext["Wikidata"]["all"][0]
            
            # For V2 schema
            if not wd and "external_ids" in record.raw:
                for ext_obj in record.raw.get("external_ids", []):
                    if ext_obj.get("type") == "wikidata":
                        wd = ext_obj.get("all", [""])[0]
                        break

            # Extract city, lat, lng
            addresses = record.raw.get("addresses", [])
            if addresses:
                city = addresses[0].get("city", "")
                lat = addresses[0].get("lat")
                lng = addresses[0].get("lng")
                
            # For V2 schema locations
            if "locations" in record.raw:
                locs = record.raw.get("locations", [])
                if locs:
                    details = locs[0].get("geonames_details", {})
                    if not city:
                        city = details.get("name", "")
                    if lat is None:
                        lat = details.get("lat")
                    if lng is None:
                        lng = details.get("lng")
                
            est = record.established
            
        meta[ror_id] = {
            "city": city,
            "lat": lat,
            "lng": lng,
            "founded": est,
            "wikidata_id": wd,
            "domain": domain
        }
        if wd:
            wd_ids.append(wd)
            
    print(f"Found {len(wd_ids)} Wikidata IDs. Querying Wikidata API...")
    
    # Batch query Wikidata
    if wd_ids:
        # Split into batches of 50 to avoid URI too long
        batch_size = 50
        for i in range(0, len(wd_ids), batch_size):
            batch = wd_ids[i:i+batch_size]
            wd_values = " ".join([f"wd:{w}" for w in batch])
            
            query = f"""
            SELECT ?item ?logo ?students ?faculty WHERE {{
              VALUES ?item {{ {wd_values} }}
              OPTIONAL {{ ?item wdt:P154 ?logo. }}
              OPTIONAL {{ ?item wdt:P2196 ?students. }}
              OPTIONAL {{ ?item wdt:P1128 ?faculty. }}
            }}
            """
            
            url = "https://query.wikidata.org/sparql"
            headers = {"Accept": "application/json", "User-Agent": "CA-IT-Rank-Bot/1.0 (https://caitrank.org)"}
            try:
                r = requests.get(url, params={"query": query}, headers=headers, timeout=30)
                if r.status_code == 200:
                    data = r.json()
                    for row in data["results"]["bindings"]:
                        item_url = row["item"]["value"]
                        wd_id = item_url.split("/")[-1]
                        
                        logo = row.get("logo", {}).get("value")
                        students = row.get("students", {}).get("value")
                        faculty = row.get("faculty", {}).get("value")
                        
                        # Match back to ror_id
                        for ror_id, m in meta.items():
                            if m["wikidata_id"] == wd_id:
                                if logo: m["logo"] = logo
                                if students:
                                    try: m["students"] = int(float(students))
                                    except: pass
                                if faculty:
                                    try: m["faculty"] = int(float(faculty))
                                    except: pass
                else:
                    print(f"Wikidata query failed: {r.status_code}")
            except Exception as e:
                print(f"Error querying Wikidata: {e}")
                
    # Fallback to legacy robust_wiki_logos or Google Favicon based on domain
    legacy_logos = {}
    legacy_path = ROOT / "web" / "src" / "data" / "robust_wiki_logos.json"
    if legacy_path.exists():
        legacy_logos = json.loads(legacy_path.read_text(encoding="utf-8"))
        
    for ror_id, m in meta.items():
        if not m.get("logo"):
            if ror_id in legacy_logos:
                m["logo"] = legacy_logos[ror_id]
            elif m.get("domain"):
                m["logo"] = f"https://www.google.com/s2/favicons?domain={m['domain']}&sz=128"
            
    out_path = ROOT / "web" / "src" / "data" / "uni_meta.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    
    print(f"Saved metadata to {out_path}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
