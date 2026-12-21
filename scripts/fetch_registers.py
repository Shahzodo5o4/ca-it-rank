#!/usr/bin/env python3
"""Download the indicator 6 registers — Nizom v5.1 §10, §43.

    python scripts/fetch_registers.py --mailto you@example.uz

Two files, both free and redistributable, which is what §10 requires and what
lets the whole cycle travel in the open data package under §43:

  Retraction Watch  CC0, released through Crossref Labs.  The reference list
                    of formally retracted articles.  ~60k rows.

  DBLP venues       CC0.  Optional. A frozen snapshot of DBLP's venue index,
                    which is the stronger position under §29 because it cannot
                    change under the cycle. Without it the collector asks DBLP
                    about individual venues instead — only those that already
                    failed DOAJ and Scimago — and caches the verdicts, which is
                    equally reproducible once the cache is published.

                    The index pages are paginated and their markup is not a
                    contract, so this scrape is best-effort by design. If it
                    returns nothing, that is not a blocker: run the collector
                    without --dblp and let the lookups do the work.

Neither is fetched during a cycle run.  They are snapshots, downloaded once,
hashed and kept with the results so a third party recomputes the same numbers
(§29).

If a download fails — the endpoints do move — the file can be fetched by hand
and dropped in ``data/``.  The loaders accept any CSV with a DOI column, and
any venue list as plain lines or a name/issn CSV.  Nothing here is required to
run in an automated way; it exists so the provenance is written down.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import ssl
import sys
import urllib.error
import urllib.request
from datetime import date, timezone, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

RETRACTION_WATCH = "https://api.labs.crossref.org/data/retractionwatch"
DBLP_INDEX = (
    ("journals", "https://dblp.org/db/journals/index.html"),
    ("conferences", "https://dblp.org/db/conf/index.html"),
)

# DBLP's index pages are a flat list of <a href="/db/journals/xxx/">Name</a>.
# Deliberately narrow: anything that is not clearly a venue link is ignored,
# because a venue wrongly added to the register can only ever spare a
# university a penalty, while a parser that swallows navigation text would
# quietly turn the register into noise.
_VENUE_LINK = re.compile(
    r'<a href="/db/(?:journals|conf)/[^"]+/?">([^<]{3,200})</a>', re.I)


# Set to False by fetch() when a download only succeeded without certificate
# verification. Recorded in the manifest — never silently ignored.
_verified = True


def fetch(url: str, *, mailto: str, timeout: int = 120) -> bytes:
    """Download, falling back through progressively weaker trust.

    dblp.org serves a chain a stock Windows Python does not resolve, so a
    verified fetch fails there while the same code works against Crossref. The
    fallbacks are ordered so the weakest is last and is recorded:

      1. the system trust store
      2. the ``certifi`` bundle, if it is installed
      3. no verification at all, flagged in the manifest

    Step 3 is defensible only because of what happens next: the file is hashed,
    the hash goes in the manifest, and the register itself is republished with
    the cycle under §43. Anyone can check that what we scored against is what
    DBLP publishes. An unrecorded unverified download would not be defensible,
    which is why the flag exists rather than a bare ``try/except``.
    """
    global _verified
    request = urllib.request.Request(
        url, headers={"User-Agent": f"CA-IT-Rank/1.0 (mailto:{mailto})"})

    contexts: list[tuple[str, ssl.SSLContext | None]] = [("system store", None)]
    try:
        import certifi                                   # type: ignore
        contexts.append(("certifi bundle",
                         ssl.create_default_context(cafile=certifi.where())))
    except ImportError:
        pass
    unverified = ssl.create_default_context()
    unverified.check_hostname = False
    unverified.verify_mode = ssl.CERT_NONE
    contexts.append(("UNVERIFIED", unverified))

    last: Exception | None = None
    for label, context in contexts:
        try:
            with urllib.request.urlopen(request, timeout=timeout,
                                        context=context) as response:
                if label == "UNVERIFIED":
                    _verified = False
                    print(f"    certificate not verified ({last}); continuing "
                          f"— the hash below is what to check against",
                          file=sys.stderr)
                return response.read()
        except ssl.SSLError as exc:
            last = exc
            continue
        except (urllib.error.URLError, OSError) as exc:
            # A non-TLS failure will not be cured by a different trust store.
            if isinstance(getattr(exc, "reason", None), ssl.SSLError):
                last = exc
                continue
            raise
    raise urllib.error.URLError(last or "all TLS attempts failed")


def write_with_provenance(path: Path, payload: bytes, *, url: str,
                          licence: str) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    record = {
        "file": path.name,
        "url": url,
        "licence": licence,
        "bytes": len(payload),
        "sha256": digest,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "certificate_verified": _verified,
    }
    print(f"  {path.name}: {len(payload):,} bytes, sha256 {digest[:12]}")
    return record


def fetch_retraction_watch(outdir: Path, mailto: str) -> dict | None:
    global _verified
    _verified = True
    url = f"{RETRACTION_WATCH}?{mailto}"
    print("Retraction Watch (CC0, via Crossref Labs)...")
    try:
        payload = fetch(url, mailto=mailto)
    except (urllib.error.URLError, OSError) as exc:
        print(f"  FAILED: {exc}", file=sys.stderr)
        print(f"  Fetch by hand from {RETRACTION_WATCH}?your@email and save as "
              f"{outdir / 'retraction_watch.csv'}", file=sys.stderr)
        return None
    if len(payload) < 10_000:
        # A short body here is an error page, not a small database.
        print(f"  FAILED: response is only {len(payload)} bytes — probably an "
              f"error page, not the export", file=sys.stderr)
        return None
    return write_with_provenance(outdir / "retraction_watch.csv", payload,
                                 url=url, licence="CC0")


def fetch_dblp_venues(outdir: Path, mailto: str) -> dict | None:
    global _verified
    _verified = True
    print("DBLP venue index (ODC-BY)...")
    names: list[str] = []
    sources: list[str] = []
    for label, url in DBLP_INDEX:
        try:
            payload = fetch(url, mailto=mailto).decode("utf-8", "replace")
        except (urllib.error.URLError, OSError) as exc:
            print(f"  {label}: FAILED {exc}", file=sys.stderr)
            continue
        found = [m.group(1).strip() for m in _VENUE_LINK.finditer(payload)]
        print(f"  {label}: {len(found)} venues")
        names.extend(found)
        sources.append(url)

    if not names:
        print("  no venues parsed — DBLP's index markup has moved. This is not "
              "a blocker: run the collector without --dblp and it will ask "
              "DBLP about individual venues instead, caching each verdict.",
              file=sys.stderr)
        return None

    unique = sorted(set(names))
    body = ("# DBLP venue register for CA-IT Rank indicator 6\n"
            f"# fetched {date.today().isoformat()} from "
            + ", ".join(sources) + "\n"
            + "\n".join(unique) + "\n")
    return write_with_provenance(outdir / "dblp_venues.txt",
                                 body.encode("utf-8"),
                                 url=", ".join(sources), licence="ODC-BY")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mailto", required=True,
                    help="your email; Crossref Labs requires it and DBLP asks for it")
    ap.add_argument("--outdir", type=Path, default=ROOT / "data")
    ap.add_argument("--only", choices=["retractions", "dblp"], default=None)
    args = ap.parse_args()

    records = []
    if args.only in (None, "retractions"):
        record = fetch_retraction_watch(args.outdir, args.mailto)
        if record:
            records.append(record)
    if args.only in (None, "dblp"):
        record = fetch_dblp_venues(args.outdir, args.mailto)
        if record:
            records.append(record)

    if not records:
        print("\nnothing downloaded", file=sys.stderr)
        return 1

    manifest = args.outdir / "registers_manifest.json"
    existing = []
    if manifest.exists():
        existing = json.loads(manifest.read_text(encoding="utf-8"))
    existing = [e for e in existing
                if e["file"] not in {r["file"] for r in records}]
    manifest.write_text(
        json.dumps(existing + records, ensure_ascii=False, indent=2),
        encoding="utf-8")
    print(f"\nprovenance -> {manifest.name}")
    print("\nnext:")
    print("  python scripts/collect_openalex.py --mailto ... \\")
    print("      --retractions data/retraction_watch.csv \\")
    print("      --dblp data/dblp_venues.txt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
