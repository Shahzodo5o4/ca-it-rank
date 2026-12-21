#!/usr/bin/env python3
"""Find institutions that are probably the same university — Nizom §21, §24.

    python scripts/find_duplicates.py --db out/cycle.duckdb

Central Asian universities publish under several names: the official English
form, the Uzbek or Kazakh form, a Russian form, an acronym, and often a former
name.  ROR sometimes holds separate records for these, and OpenAlex then splits
one university's output across them.

The consequence is not cosmetic.  TA and PALL are both split, so a university
appears smaller than it is; §15 may drop one fragment below the minimum
thresholds entirely; and the fragments compete with each other in the same
league.  §21 exists precisely to stop this, and §24 measures the damage as
linkage quality.

The check is deliberately conservative — it reports candidates for the
secretariat to judge, and never merges anything on its own.  A wrong merge is
far more damaging than a missed one: it would attribute one university's work
to another, which §50 treats as a violation.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from catrank.config import load_config                            # noqa: E402
from catrank.db import Store                                      # noqa: E402

# Words that carry no distinguishing information across the region's names.
STOPWORDS = {
    "university", "universiteti", "universitet", "universitesi", "institute",
    "instituti", "institut", "state", "davlat", "national", "milliy",
    "national'nyy", "academy", "akademiya", "akademiyasi", "named", "after",
    "nomidagi", "of", "the", "and", "va", "im", "imeni", "branch", "filiali",
    "research", "ilmiy", "higher", "school", "oliy", "republic", "respublikasi",
}

TRANSLIT = str.maketrans({
    "ʻ": "'", "ʼ": "'", "‘": "'", "’": "'", "`": "'",
    "х": "x", "қ": "q", "ғ": "g", "ў": "o", "ҳ": "h",
})


def tokens(name: str) -> set[str]:
    """Distinguishing words of a name, script- and spelling-normalised."""
    text = unicodedata.normalize("NFKD", (name or "").lower().translate(TRANSLIT))
    text = "".join(c for c in text if not unicodedata.combining(c))
    words = re.findall(r"[a-z0-9']+", text)
    return {w for w in words if w not in STOPWORDS and len(w) > 2}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", type=Path, default=ROOT / "out" / "cycle.duckdb")
    ap.add_argument("--outdir", type=Path, default=ROOT / "out")
    ap.add_argument("--threshold", type=float, default=0.45,
                    help="name-overlap score above which a pair is reported")
    args = ap.parse_args()

    if not args.db.exists():
        print(f"store not found: {args.db}", file=sys.stderr)
        return 2

    cfg = load_config()
    cycle_id = str(cfg.s("cycle", "id"))

    with Store(args.db, actor="duplicate-check") as store:
        rows = store.con.execute(
            """SELECT ror_id, name, country, domain, status, ta, pall, it_share_pct
               FROM institutions WHERE cycle_id = ? ORDER BY pall DESC NULLS LAST""",
            [cycle_id],
        ).fetchall()
        variants: dict[str, set[str]] = {}
        for ror_id, variant in store.con.execute(
            "SELECT ror_id, variant FROM affiliation_registry"
        ).fetchall():
            variants.setdefault(ror_id, set()).add(variant)

    print(f"{len(rows)} institutions in {cycle_id}")

    # Every known name of an institution, so a match on any one of them counts.
    profiles = []
    for ror_id, name, country, domain, status, ta, pall, it_share in rows:
        names = {name} | variants.get(ror_id, set())
        profiles.append({
            "ror_id": ror_id, "name": name, "country": country,
            "domain": domain or "", "status": status,
            "ta": ta or 0, "pall": pall or 0, "it_share": it_share,
            "tokens": set().union(*(tokens(n) for n in names)) if names else set(),
        })

    findings = []
    for a, b in combinations(profiles, 2):
        if a["country"] != b["country"]:
            continue                      # §6: a duplicate is within one country

        score = jaccard(a["tokens"], b["tokens"])
        same_domain = bool(a["domain"]) and a["domain"] == b["domain"]

        # A shared official domain is the strongest possible signal: §14 d)
        # requires it to be the institution's own.
        if not same_domain and score < args.threshold:
            continue

        big, small = (a, b) if a["pall"] >= b["pall"] else (b, a)
        findings.append({
            "score": round(score, 3),
            "same_domain": same_domain,
            "larger": {k: big[k] for k in
                       ("ror_id", "name", "domain", "status", "ta", "pall")},
            "smaller": {k: small[k] for k in
                        ("ror_id", "name", "domain", "status", "ta", "pall")},
            "shared_words": sorted(big["tokens"] & small["tokens"]),
        })

    findings.sort(key=lambda f: (-f["same_domain"], -f["score"]))

    if not findings:
        print("no candidate duplicates found")
        return 0

    print(f"\n{len(findings)} candidate pairs (secretariat decides — nothing merged):")
    print()
    for f in findings:
        flag = "SAME DOMAIN" if f["same_domain"] else f"score {f['score']}"
        print(f"[{flag}]")
        for role in ("larger", "smaller"):
            e = f[role]
            print(f"   {e['name'][:58]:<58} TA={e['ta']:>4} PALL={e['pall']:>5} "
                  f"{e['status'][:11]}")
            print(f"   {'ror.org/' + e['ror_id']:<58} {e['domain']}")
        print(f"   shared: {', '.join(f['shared_words'][:8])}")
        print()

    path = args.outdir / f"{cycle_id}_duplicate_candidates.json"
    path.write_text(json.dumps(findings, ensure_ascii=False, indent=2),
                    encoding="utf-8")
    print(f"written to {path.name}")
    print()
    print("What to do with these (§21, §22):")
    print("  1. Confirm with the university which ROR ID is the correct one.")
    print("  2. The wrong record should be merged or withdrawn in ROR itself —")
    print("     the index must not paper over a registry error (§2: ROR is the")
    print("     single basis of all linkage).")
    print("  3. Until ROR is corrected, record the pair in the affiliation")
    print("     registry so the split is visible in the published data (§43).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
