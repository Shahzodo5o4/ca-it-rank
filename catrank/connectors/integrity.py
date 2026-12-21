"""Registers for indicator 6 — Nizom v5.1 Appendix 3, "Ilmiy halollik indeksi".

    K6 = 100 - min(100, 100 * (3R + 2D + U) / P_total)

        R  formally retracted articles
        D  articles in delisted / discontinued sources
        U  articles in sources indexed by none of DOAJ, Scimago, DBLP

The indicator is worth 8 points, but its real weight in the index is larger
than that number suggests.  Pillar II holds indicators 5, 6 and 7; with 6 and 7
inactive, §37 hands the whole pillar to indicator 5, which then carries 25.6
points — 3.2x its nominal value — while being the least discriminating
indicator in the cycle.  Activating 6 is therefore not only about measuring
integrity: it is the shortest route to making pillar II mean something again.

Why the inputs live here rather than in the OpenAlex connector
--------------------------------------------------------------
R and U both need registers that OpenAlex does not carry reliably.

*Retractions.*  OpenAlex has an ``is_retracted`` flag, but it is sparse — it
depends on the publisher having deposited a retraction notice that OpenAlex
then propagated.  The Retraction Watch database, released under CC0 through
Crossref, is the reference list, and matching it by DOI is exact.  The two
signals are combined by union: a work is retracted if either source says so.
Neither is treated as authoritative enough to overrule the other.

*Indexing.*  A source counts toward U only when it is in **none** of the three
registers.  DOAJ status comes free with the OpenAlex source record, Scimago is
already loaded for indicator 1 and stands in for Scopus, and DBLP has to be
supplied separately.  The order of error matters here.  Counting a source as
unindexed when it is in fact in DBLP inflates U, lowers K6 and penalises the
university for a register *we* failed to load — the same failure mode as
scoring a university zero for a domain our scanner could not reach.  So when no
DBLP register is supplied, venues DBLP would plausibly rescue — conferences,
repositories and book series, which is where the region's IT conference output
actually appears and which Scopus indexes unevenly — are left out of the U
count entirely and recorded as untested.  The count that remains is a floor,
never an overstatement: K6 can only rise once the register arrives, so no
university is ranked below where the full data would put it.  Publication still
requires the register (§10, §42).
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

# OpenAlex source types that DBLP indexes and Scopus frequently does not.
# Used only to decide what must NOT be judged when the DBLP register is
# missing. "book series" is in the list because it is how OpenAlex classifies
# LNCS, which carries a large share of this region's conference output.
DBLP_SENSITIVE_TYPES = frozenset({
    "conference", "repository", "book series", "ebook platform",
})

# Column names seen in Retraction Watch exports. The Crossref Labs release and
# the older RW spreadsheets do not agree, so several are accepted.
_RW_DOI_COLUMNS = (
    "OriginalPaperDOI", "originalpaperdoi", "original_paper_doi",
    "RetractedDOI", "DOI", "doi",
)


def normalise_doi(value: str | None) -> str:
    """Bare lowercase DOI: ``10.1234/abc``.  Empty string when there is none."""
    if not value:
        return ""
    doi = str(value).strip().lower()
    for prefix in ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/",
                   "http://dx.doi.org/", "doi:"):
        if doi.startswith(prefix):
            doi = doi[len(prefix):]
            break
    return doi.strip()


def normalise_venue(name: str | None) -> str:
    """Fold a venue name to a comparable key.

    Deliberately blunt: lowercase, drop everything that is not a letter or a
    digit.  "Proc. of the 5th Int'l Conf. on Software Engineering" and
    "Proceedings of the 5th International Conference on Software Engineering"
    still will not match, and no amount of punctuation stripping would make
    them.  This is a containment test used to *spare* a university a penalty,
    so a missed match costs nothing and a false match costs nothing either —
    both directions land on "do not count it against them".
    """
    if not name:
        return ""
    return re.sub(r"[^a-z0-9]+", "", str(name).lower())


@dataclass
class RetractionRegister:
    """DOIs of formally retracted articles (Retraction Watch, CC0)."""

    dois: frozenset[str] = frozenset()
    source: str = "not loaded"

    def __contains__(self, doi: str) -> bool:
        return normalise_doi(doi) in self.dois

    @property
    def available(self) -> bool:
        return bool(self.dois)

    def __len__(self) -> int:
        return len(self.dois)


def load_retractions(path: Path | str | None) -> RetractionRegister:
    """Read a Retraction Watch export.  A missing file is not an error.

    Only the DOI column is used.  The database carries a reason taxonomy and
    dates, which a later cycle may want for the appeals process (§47), but
    indicator 6 counts articles and nothing else.
    """
    if not path:
        return RetractionRegister()
    path = Path(path)
    if not path.exists():
        return RetractionRegister(source=f"{path} not found")

    dois: set[str] = set()
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        columns = [c for c in (reader.fieldnames or []) if c in _RW_DOI_COLUMNS]
        if not columns:
            # Not a recognised export. Say so rather than silently returning
            # an empty register that would read as "nothing was retracted".
            return RetractionRegister(
                source=f"{path.name}: no DOI column among {reader.fieldnames}"
            )
        for row in reader:
            for column in columns:
                doi = normalise_doi(row.get(column))
                if doi:
                    dois.add(doi)
    return RetractionRegister(dois=frozenset(dois), source=path.name)


@dataclass
class DblpVenues:
    """Venue names and ISSNs known to DBLP.

    Accepts either a plain list of venue names, one per line, or a CSV with a
    ``name`` and/or ``issn`` column — whichever form the secretariat can
    produce and republish under §43.
    """

    names: frozenset[str] = frozenset()
    issns: frozenset[str] = frozenset()
    source: str = "not loaded"

    @property
    def available(self) -> bool:
        return bool(self.names or self.issns)

    def covers(self, *, name: str | None = None,
               issns: Iterable[str] | None = None) -> bool:
        for issn in issns or ():
            if _issn_key(issn) in self.issns:
                return True
        return normalise_venue(name) in self.names if name else False

    def __len__(self) -> int:
        return len(self.names) + len(self.issns)


def _issn_key(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"[^0-9x]+", "", str(value).lower())


def load_dblp_venues(path: Path | str | None) -> DblpVenues:
    """Read a DBLP venue register.  A missing file is not an error."""
    if not path:
        return DblpVenues()
    path = Path(path)
    if not path.exists():
        return DblpVenues(source=f"{path} not found")

    names: set[str] = set()
    issns: set[str] = set()
    text = path.read_text(encoding="utf-8-sig")
    first = text.splitlines()[0] if text.splitlines() else ""

    if "," in first and ("name" in first.lower() or "issn" in first.lower()):
        for row in csv.DictReader(text.splitlines()):
            lowered = {(k or "").strip().lower(): v for k, v in row.items()}
            key = normalise_venue(lowered.get("name"))
            if key:
                names.add(key)
            for column in ("issn", "issn_l", "eissn"):
                issn = _issn_key(lowered.get(column))
                if issn:
                    issns.add(issn)
    else:
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            key = normalise_venue(line)
            if key:
                names.add(key)

    return DblpVenues(names=frozenset(names), issns=frozenset(issns),
                      source=path.name)


DBLP_API = "https://dblp.org"


class DblpLookup:
    """Ask DBLP about one venue at a time, and remember the answer.

    Downloading DBLP's whole venue index was the first attempt and it was the
    wrong shape.  The index pages are paginated a hundred entries at a time and
    their markup is not a contract, so the scrape produced zero venues the
    moment DBLP changed a tag — silently, which is the worst way for a register
    to fail.

    The question we actually need answered is much smaller.  A venue only
    reaches this code when it has already failed DOAJ *and* Scimago, and across
    a whole region that is a few hundred distinct names, not tens of thousands.
    So each one is looked up through DBLP's documented venue search API and the
    verdict is cached to disk.  A second run makes no requests at all, which is
    what §29 needs: the cache travels with the open data package and anyone
    recomputing the cycle gets the same answers without touching the network.

    A lookup that fails returns ``None`` — "we could not ask" — never ``False``.
    A network problem on our side must not become a university's penalty.
    """

    def __init__(self, cache_dir: Path | str, *, mailto: str = "",
                 http=None, use_cache: bool = True):
        from .base import HttpSource            # local: avoids a cycle
        self.cache_path = Path(cache_dir) / "dblp_venue_verdicts.json"
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self._verdicts: dict[str, bool] = {}
        if use_cache and self.cache_path.exists():
            try:
                self._verdicts = json.loads(
                    self.cache_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                self._verdicts = {}
        self.http = http or HttpSource(
            name="dblp", base_url=DBLP_API,
            cache_dir=Path(cache_dir) / "responses",
            mailto=mailto,
            # DBLP asks for at most one request a second and answers 429
            # immediately if you go faster. It is a small academic service, not
            # a CDN — 0.5s got us throttled on the very first venue.
            polite_delay=1.2,
            # And when it does throttle, give up quickly rather than climbing
            # the backoff. Eight attempts from 5s is ten minutes of sleeping
            # per venue to reach a verdict of "untested" anyway.
            max_attempts=3, backoff_start=10.0, max_wait=60.0,
            use_cache=use_cache,
        )
        self.lookups = 0
        self.failures = 0
        self.source = "dblp.org venue search API"
        # If DBLP is simply unreachable — a certificate this machine will not
        # verify, a firewall, an outage — every venue fails the same way. Ask a
        # few times, then stop: several hundred doomed requests tell us nothing
        # the first three did not, and the verdict is "untested" either way.
        self.give_up_after = 5
        self.consecutive_failures = 0
        self.unreachable = False

    @property
    def available(self) -> bool:
        return True

    def __len__(self) -> int:
        return len(self._verdicts)

    def covers(self, *, name: str | None = None,
               issns: Iterable[str] | None = None) -> bool | None:
        key = normalise_venue(name)
        if not key:
            return None
        if key in self._verdicts:
            return self._verdicts[key]
        if self.unreachable:
            return None

        try:
            payload, _ = self.http.get("/search/venue/api",
                                       {"q": name, "format": "json", "h": 30})
        except Exception:
            # Includes SourceError, quota exhaustion and malformed JSON. All of
            # them mean the same thing here: we did not get an answer.
            self.failures += 1
            self.consecutive_failures += 1
            if self.consecutive_failures >= self.give_up_after:
                self.unreachable = True
            return None

        self.lookups += 1
        self.consecutive_failures = 0
        found = False
        hits = (((payload or {}).get("result") or {}).get("hits") or {})
        for hit in hits.get("hit") or []:
            info = (hit or {}).get("info") or {}
            for candidate in (info.get("venue"), info.get("acronym")):
                if candidate and normalise_venue(candidate) == key:
                    found = True
                    break
            if found:
                break

        self._verdicts[key] = found
        return found

    def save(self) -> None:
        """Persist the verdicts so the next run is offline (§29, §43)."""
        self.cache_path.write_text(
            json.dumps(self._verdicts, ensure_ascii=False, indent=0,
                       sort_keys=True),
            encoding="utf-8")


@dataclass
class IntegrityRegisters:
    """Everything indicator 6 needs beyond the OpenAlex work record."""

    retractions: RetractionRegister = field(default_factory=RetractionRegister)
    dblp: DblpVenues = field(default_factory=DblpVenues)

    @classmethod
    def from_files(cls, *, retractions: Path | str | None = None,
                   dblp: Path | str | None = None,
                   dblp_cache: Path | str | None = None,
                   mailto: str = "", use_cache: bool = True
                   ) -> "IntegrityRegisters":
        """Build the registers.

        A supplied ``dblp`` file wins: it is a frozen snapshot, which is the
        stronger position under §29. Without one, ``dblp_cache`` enables live
        lookups through DBLP's search API, cached to that directory. With
        neither, U is a floor and the run says so.
        """
        venues: DblpVenues | DblpLookup = load_dblp_venues(dblp)
        if not venues.available and dblp_cache is not None:
            venues = DblpLookup(dblp_cache, mailto=mailto, use_cache=use_cache)
        return cls(retractions=load_retractions(retractions), dblp=venues)

    def save(self) -> None:
        save = getattr(self.dblp, "save", None)
        if callable(save):
            save()

    # -- the two questions the connector asks -----------------------------

    def is_retracted(self, *, doi: str | None, openalex_flag: bool) -> bool:
        """Union of the two signals; neither overrules the other."""
        if openalex_flag:
            return True
        return bool(doi) and doi in self.retractions

    def indexing_verdict(
        self, *, source_type: str | None, source_name: str | None,
        issns: Iterable[str] | None, in_doaj: bool, in_scopus: bool,
        in_scimago: bool,
    ) -> str:
        """``'indexed'``, ``'unindexed'`` or ``'untested'``.

        ``'untested'`` is returned only when no DBLP register is loaded and the
        venue is of a kind DBLP would plausibly cover.  Counting those as
        unindexed would charge the university for a register we did not supply.
        """
        if in_doaj or in_scopus or in_scimago:
            return "indexed"
        if self.dblp.available:
            covered = self.dblp.covers(name=source_name, issns=issns)
            if covered is not None:
                return "indexed" if covered else "unindexed"
            # The register exists but could not answer for this venue — a
            # lookup that failed, not a venue DBLP does not know.
            return "untested"
        if (source_type or "").strip().lower() in DBLP_SENSITIVE_TYPES:
            return "untested"
        return "unindexed"

    def notes(self) -> list[str]:
        """Provenance lines published with the cycle (§42, §43)."""
        out = []
        if self.retractions.available:
            out.append(f"retractions: {len(self.retractions)} DOIs from "
                       f"{self.retractions.source}")
        else:
            out.append(f"retractions: register not loaded "
                       f"({self.retractions.source}); R rests on the OpenAlex "
                       f"is_retracted flag alone and is a floor, not a count")
        if isinstance(self.dblp, DblpLookup):
            if self.dblp.unreachable:
                out.append(f"DBLP: unreachable after {self.dblp.failures} "
                           f"attempts; every venue left untested, so U is a "
                           f"floor and indicator 6 must not be published (§42)")
            else:
                out.append(f"DBLP: live lookups via {self.dblp.source}, "
                           f"{len(self.dblp)} verdicts cached, "
                           f"{self.dblp.failures} unanswered")
        elif self.dblp.available:
            out.append(f"DBLP: {len(self.dblp)} venue keys from {self.dblp.source}")
        else:
            out.append("DBLP: register not loaded; conference and preprint "
                       "output is excluded from U rather than counted against "
                       "the university")
        return out

    @property
    def complete(self) -> bool:
        """Both registers present — the state §42 requires for publication."""
        return self.retractions.available and self.dblp.available
