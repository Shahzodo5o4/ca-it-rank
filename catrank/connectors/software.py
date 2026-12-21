"""Research software — Nizom v5.1 Appendix 3, indicator 7.

    K7 = (3*S1 + S2) / TA        three-year window (Appendix 3, note 8)

        S1  DOI-bearing, publication-linked open-source software archived in
            Zenodo or Software Heritage
        S2  OSI-licensed repositories, active in the reporting year, at least
            10 stars, under a §18-verified organisation account

Appendix 3 gives S1 three times the weight of S2 and says why: "DOI +
publication linkage resists gaming; stars can be bought."  The two inputs are
therefore not interchangeable, and they are not measured the same way here.

S1 — Zenodo
-----------
Zenodo is queried through its REST API, which is free, documented and needs no
key (§10).  Two things have to be true for a record to count, and both are
checked rather than assumed:

  * the record is *software*, not an article deposited in Zenodo.  Green open
    access is the dominant use of Zenodo in this region — the OpenAlex cache
    holds 1808 Zenodo records for these universities, almost all of them
    article copies — so counting Zenodo deposits without checking the resource
    type would turn indicator 7 into a second, badly-measured open access
    indicator.

  * the record names a related publication.  Appendix 3 says
    "publication-linked", and that is the property that makes the deposit hard
    to game: an empty repository can be given a DOI in a minute.

Attribution follows §24 rather than inventing a new rule.  A record whose
creator affiliation carries the university's ROR ID is an exact match.  A
record that only carries a name string is matched against the §21 affiliation
registry and counted separately, so the secretariat can see how much of the
number rests on name matching.

S2 — organisation accounts
--------------------------
There is no open register linking a university to its GitHub organisation, and
guessing one from a name would be exactly the discretion §28 forbids: the
Rating Operator would be deciding which account belongs to which competitor.
So S2 is measured only from a declared file of verified accounts, and is
reported as **unmeasured** when that file is absent — not as zero.  A zero
would say the universities have no open-source presence; unmeasured says we
have no admissible way to look.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

ZENODO_API = "https://zenodo.org"

# Zenodo's own vocabulary for what a record is.
SOFTWARE_TYPES = frozenset({"software"})

# Relations that mean "this deposit belongs to a publication". Zenodo records
# many relation types; these are the ones Appendix 3's "publication-linked"
# actually describes.
PUBLICATION_RELATIONS = frozenset({
    "isSupplementTo", "isCitedBy", "isDocumentedBy", "isDescribedBy",
    "isPartOf", "isReferencedBy", "cites", "isSupplementedBy",
})


def normalise_name(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"[^a-z0-9]+", "", str(value).lower())


@dataclass
class SoftwareCounts:
    """What one university's Zenodo query produced."""

    ror_id: str
    s1_ror_linked: int = 0
    s1_name_matched: int = 0
    # Software deposits with no related publication. Counted for reporting so
    # the secretariat can see how much the linkage condition removes.
    software_without_publication: int = 0
    records_seen: int = 0
    queried: bool = False
    notes: list[str] = field(default_factory=list)

    @property
    def s1(self) -> int:
        return self.s1_ror_linked + self.s1_name_matched

    @property
    def name_matched_share(self) -> float:
        """§24 in miniature: how much of S1 rests on a name, not an identifier."""
        return self.s1_name_matched / self.s1 if self.s1 else 0.0


@dataclass
class VerifiedAccounts:
    """University-declared organisation accounts, confirmed by the secretariat.

    §22 governs a university's own claims about its output, and this is one:
    only the university can say which GitHub organisation is its own, and only
    the secretariat can confirm it. Neither can be derived from an open source,
    which is why the file exists and why S2 is unmeasured without it.
    """

    by_ror: dict[str, list[str]] = field(default_factory=dict)
    source: str = "not loaded"

    @property
    def available(self) -> bool:
        return bool(self.by_ror)

    def accounts_for(self, ror_id: str) -> list[str]:
        return self.by_ror.get(ror_id, [])

    def __len__(self) -> int:
        return sum(len(v) for v in self.by_ror.values())


def load_verified_accounts(path: Path | str | None) -> VerifiedAccounts:
    """Read ``ror_id,platform,account,confirmed_on,evidence_url``."""
    if not path:
        return VerifiedAccounts()
    path = Path(path)
    if not path.exists():
        return VerifiedAccounts(source=f"{path} not found")

    by_ror: dict[str, list[str]] = {}
    with path.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            ror = (row.get("ror_id") or "").strip().rsplit("/", 1)[-1]
            account = (row.get("account") or "").strip()
            # An unconfirmed row is a claim, not a fact (§22).
            if ror and account and (row.get("confirmed_on") or "").strip():
                by_ror.setdefault(ror, []).append(account)
    return VerifiedAccounts(by_ror=by_ror, source=path.name)


def is_software(record: dict) -> bool:
    """Zenodo resource type is 'software' — not an article deposited there."""
    metadata = record.get("metadata") or {}
    resource = metadata.get("resource_type") or {}
    kind = (resource.get("type") or resource.get("id") or "").strip().lower()
    return kind in SOFTWARE_TYPES


def linked_publication(record: dict) -> bool:
    """Does the deposit name a publication it belongs to?

    Appendix 3's "publication-linked" is what makes S1 resistant to gaming: a
    DOI can be minted for an empty repository in a minute, but a relation to a
    published paper cannot be manufactured as cheaply.
    """
    metadata = record.get("metadata") or {}
    for group in ("related_identifiers", "related_works"):
        for related in metadata.get(group) or []:
            relation = str((related or {}).get("relation") or "").strip()
            if relation in PUBLICATION_RELATIONS:
                return True
            # InvenioRDM nests the relation under an id/title pair.
            nested = (related or {}).get("relation_type") or {}
            if str(nested.get("id") or "").strip() in {
                r.lower() for r in PUBLICATION_RELATIONS
            }:
                return True
    return False


def affiliations(record: dict) -> list[dict]:
    metadata = record.get("metadata") or {}
    out: list[dict] = []
    for creator in metadata.get("creators") or []:
        affiliation = (creator or {}).get("affiliation")
        if isinstance(affiliation, str) and affiliation:
            out.append({"name": affiliation})
        for item in (creator or {}).get("affiliations") or []:
            if isinstance(item, dict):
                out.append(item)
            elif isinstance(item, str):
                out.append({"name": item})
    return out


def attribution(record: dict, *, ror_id: str,
                name_variants: Iterable[str]) -> str | None:
    """``'ror'``, ``'name'`` or ``None`` — §24's linkage types, reused.

    A new attribution rule for software would be a second standard nobody
    could audit against the publication one. The same ladder applies: an
    identifier is proof, a name is evidence, anything else is not a match.
    """
    wanted = {normalise_name(v) for v in name_variants if v}
    bare = ror_id.rsplit("/", 1)[-1].lower()

    matched_by_name = False
    for affiliation in affiliations(record):
        identifier = str(affiliation.get("id") or "").strip().lower()
        if identifier.rsplit("/", 1)[-1] == bare and bare:
            return "ror"
        if normalise_name(affiliation.get("name")) in wanted:
            matched_by_name = True
    return "name" if matched_by_name else None


class ZenodoConnector:
    """Counts S1 for one university at a time.

    One query per university rather than one sweep of the region: Zenodo's
    search cannot express "any of these 110 affiliations", and a sweep by
    country would return every deposit from every organisation, most of them
    irrelevant. The per-university form is also what makes the cache useful —
    a re-run touches the network only for universities not seen before.
    """

    def __init__(self, cache_dir: Path | str, *, mailto: str = "",
                 year_from: int = 2023, year_to: int = 2025,
                 http=None, use_cache: bool = True, page_size: int = 25,
                 max_pages: int = 8):
        from .base import HttpSource
        self.http = http or HttpSource(
            name="zenodo", base_url=ZENODO_API,
            cache_dir=Path(cache_dir), mailto=mailto,
            # Zenodo asks for 60 requests a minute for anonymous callers.
            polite_delay=1.1, max_attempts=4, backoff_start=10.0,
            max_wait=120.0, use_cache=use_cache,
        )
        self.year_from = year_from
        self.year_to = year_to
        # Zenodo caps an anonymous request at 25 records per page; asking for
        # more is a 400, not a truncated answer. The first version asked for
        # 100 and every one of 166 queries failed.
        self.page_size = min(page_size, 25)
        self.max_pages = max_pages
        self.unreachable = False
        self.consecutive_failures = 0
        self.give_up_after = 5
        self.last_error = ""

    def _query(self, ror_id: str, name_variants: list[str]) -> str:
        """Affiliation by ROR id or by any registered name variant.

        The names come from the §21 registry, so the query is reproducible
        from the published package: a third party rebuilds the same string.
        """
        terms = [f'metadata.creators.affiliations.id:"{ror_id}"']
        for variant in sorted({v.strip() for v in name_variants if v.strip()}):
            escaped = variant.replace('"', "")
            terms.append(f'metadata.creators.affiliation:"{escaped}"')
        return "(" + " OR ".join(terms) + ")"

    def measure(self, ror_id: str, name_variants: Iterable[str]) -> SoftwareCounts:
        counts = SoftwareCounts(ror_id=ror_id)
        if self.unreachable:
            counts.notes.append("zenodo unreachable; S1 not measured")
            return counts

        variants = list(name_variants)
        for page in range(1, self.max_pages + 1):
            hits, total = self._page(counts, ror_id, variants, page)
            if hits is None:
                return counts
            counts.queried = True
            self._tally(counts, hits, ror_id, variants)
            if page * self.page_size >= total:
                break
        else:
            counts.notes.append(
                f"more than {self.max_pages * self.page_size} records matched; "
                f"only the first pages were read")
        return counts

    def _page(self, counts: "SoftwareCounts", ror_id: str,
              variants: list[str], page: int):
        params = {
            "q": self._query(ror_id, variants),
            "type": "software",          # Zenodo's own resource-type filter
            "size": self.page_size,
            "page": page,
            "sort": "mostrecent",
        }
        try:
            payload, _ = self.http.get("/api/records", params)
        except Exception as exc:
            # Keep the message. A swallowed error becomes a zero, and a zero
            # here is indistinguishable from "this university writes no
            # software" — the one confusion this whole system exists to
            # prevent.
            self.consecutive_failures += 1
            self.last_error = f"{type(exc).__name__}: {exc}"
            if self.consecutive_failures >= self.give_up_after:
                self.unreachable = True
            counts.notes.append(f"zenodo query failed ({self.last_error[:120]}); "
                                f"S1 not measured")
            return None, 0

        self.consecutive_failures = 0
        block = (payload or {}).get("hits") or {}
        total = block.get("total")
        if isinstance(total, dict):          # InvenioRDM nests it
            total = total.get("value", 0)
        return block.get("hits") or [], int(total or 0)

    def _tally(self, counts: "SoftwareCounts", hits: list,
               ror_id: str, variants: list[str]) -> None:
        for record in hits:
            counts.records_seen += 1
            if not is_software(record):
                # The type filter should have excluded these; belt and braces,
                # because a filter that silently stops working would turn this
                # indicator into a count of article deposits.
                continue
            if not within_window(record, self.year_from, self.year_to):
                continue
            if not linked_publication(record):
                counts.software_without_publication += 1
                continue
            match = attribution(record, ror_id=ror_id, name_variants=variants)
            if match == "ror":
                counts.s1_ror_linked += 1
            elif match == "name":
                counts.s1_name_matched += 1


def within_window(record: dict, year_from: int, year_to: int) -> bool:
    """Appendix 3, note 8: software counts over three years, not five."""
    metadata = record.get("metadata") or {}
    for key in ("publication_date", "created"):
        value = str(metadata.get(key) or record.get(key) or "")
        match = re.match(r"(\d{4})", value)
        if match:
            return year_from <= int(match.group(1)) <= year_to
    return False
