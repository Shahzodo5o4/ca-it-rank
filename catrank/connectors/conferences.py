"""CORE conference ranking — Nizom v5.1 Appendix 3, indicator 4.

    K4 = (8*C1 + 5*C2 + 2*C3) / TA

        C1  papers in CORE A* proceedings
        C2  CORE A
        C3  CORE B

What the zero cycle found before this was written
--------------------------------------------------
The region's whole five-year IT output contains **five** papers in CORE A*/A
venues: two at AAAI, two at IROS, one at INFOCOM, across 107 universities.  The
largest single conference source is ICISCT, a local Tashkent conference, with
388 papers.

So this connector was built knowing it would return zero for almost everyone.
That is deliberate and it is the point.  §36 b) will deactivate the indicator
because Kref comes out at zero, and §42 requires the secretariat to publish why
— "we measured the region's conference output against the CORE ranking and
found five qualifying papers" is a finding about Central Asian IT research.
"no connector was built" is an admission about us.  The distinction between a
measured zero and an unmeasured gap is the invariant this whole system is
organised around, and it does not stop applying when the answer is unwelcome.

Why matching is conservative
----------------------------
Indicator 4 is a *reward*, so a false match hands a university points it did
not earn, at the expense of every other university in the league.  An acronym
alone is not enough — acronyms collide across fields — so a match on acronym
also requires the CORE title's own words to appear in the venue name.

Papers published through a book series cannot be judged at all.  OpenAlex
records their source as "Lecture notes in computer science", not as the
conference that LNCS volume actually is, and that covers 680 of the region's
1303 conference-type papers.  They are counted as untested rather than as
zero, and the share is reported: an indicator that cannot see half its subject
should not be published as though it could.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

# CORE ranks that score, and which input each feeds.
RANK_TO_INPUT = {"A*": "C1", "A": "C2", "B": "C3"}

# Source types whose venue is not recoverable from the OpenAlex record.
UNJUDGEABLE_TYPES = frozenset({"book series", "ebook platform"})

# Leading noise in a venue name: "2021", "5th", "21st", "Proceedings of the".
_LEADING = re.compile(
    r"^\s*(?:(?:19|20)\d{2}\s*)?(?:\d+\s*(?:st|nd|rd|th)\s*)?"
    r"(?:proceedings\s+of\s+(?:the\s+)?)?",
    re.I,
)
# Edition markers anywhere in the title, not only at the front. OpenAlex writes
# "2022 IEEE 96th Vehicular Technology Conference", and the ordinal sits in the
# middle where the leading-noise rule never reached it — so the venue did not
# match CORE's "IEEE Vehicular Technology Conference" and a B-ranked
# conference read as unranked. A year or an ordinal never distinguishes two
# conferences from each other, so removing them cannot create a false match.
_EDITION = re.compile(r"\b(?:19|20)\d{2}\b|\b\d{1,3}\s*(?:st|nd|rd|th)\b", re.I)
_PARENTHESISED = re.compile(r"\(([^)]{2,30})\)\s*$")
_WORD = re.compile(r"[a-z0-9]+")


def normalise_title(name: str | None) -> str:
    """Fold a venue title to a comparable key."""
    if not name:
        return ""
    text = str(name)
    text = _PARENTHESISED.sub("", text).strip()
    text = _LEADING.sub("", text)
    text = _EDITION.sub(" ", text)
    return re.sub(r"[^a-z0-9]+", "", text.lower())


def acronyms_of(name: str | None) -> list[str]:
    """Candidate acronyms from a trailing parenthesis, longest form first.

    OpenAlex decorates the acronym with the edition — ``(VTC2022-Fall)`` — so
    the literal reading matches nothing in CORE, which lists ``VTC``. The
    alphabetic prefix is offered as a second candidate.

    Stripping digits is the riskier of the two changes made here, because a
    shortened acronym collides more easily. It stays safe only because the
    caller still requires two shared significant words before accepting an
    acronym match; without that guard this would start awarding points on a
    three-letter coincidence.
    """
    if not name:
        return []
    match = _PARENTHESISED.search(str(name))
    if not match:
        return []
    raw = re.sub(r"[^A-Z0-9]+", "", match.group(1).upper())
    out = [raw] if raw else []
    letters = re.match(r"^[A-Z]+", raw or "")
    if letters and len(letters.group(0)) >= 2 and letters.group(0) != raw:
        out.append(letters.group(0))
    return out


def acronym_of(name: str | None) -> str:
    """First acronym candidate — kept for callers that want a single value."""
    found = acronyms_of(name)
    return found[0] if found else ""


def significant_words(name: str | None) -> set[str]:
    """Words long enough to carry meaning, for the acronym cross-check."""
    stop = {"the", "and", "for", "international", "conference", "ieee", "acm",
            "proceedings", "symposium", "workshop", "annual"}
    return {w for w in _WORD.findall(str(name or "").lower())
            if len(w) > 3 and w not in stop}


@dataclass
class CoreRanking:
    """CORE/ICORE conference ranks, by normalised title and by acronym."""

    by_title: dict[str, str] = field(default_factory=dict)
    by_acronym: dict[str, tuple[str, str]] = field(default_factory=dict)
    source: str = "not loaded"
    edition: str = ""

    @property
    def available(self) -> bool:
        return bool(self.by_title or self.by_acronym)

    def __len__(self) -> int:
        return len(self.by_title)

    def rank_of(self, venue: str | None) -> str | None:
        """CORE rank for this venue name, or ``None`` if it is not ranked.

        ``None`` here means "not in the ranking", which for a scored indicator
        is a measurement: CORE lists the venues worth points, so absence is
        informative. It is distinct from a venue we cannot see at all, which
        the caller handles separately.
        """
        key = normalise_title(venue)
        if key and key in self.by_title:
            return self.by_title[key]

        for acronym in acronyms_of(venue):
            if acronym not in self.by_acronym:
                continue
            rank, core_title = self.by_acronym[acronym]
            # An acronym on its own is not proof: they collide across fields,
            # and a wrong match awards a university points taken from everyone
            # else. ICRA is both Robotics and Automation and Regional
            # Anaesthesia.
            shared = significant_words(core_title) & significant_words(venue)
            if len(shared) >= 2:
                return rank
        return None


def load_core_ranking(path: Path | str | None) -> CoreRanking:
    """Read a CORE portal export.  A missing file is not an error.

    The export has no header row: id, title, acronym, source, rank, then
    field-of-research codes.  Both the headerless form and a headed CSV are
    accepted, because the portal has shipped both.
    """
    if not path:
        return CoreRanking()
    path = Path(path)
    if not path.exists():
        return CoreRanking(source=f"{path} not found")

    by_title: dict[str, str] = {}
    by_acronym: dict[str, tuple[str, str]] = {}
    editions: set[str] = set()

    text = path.read_text(encoding="utf-8-sig")
    rows = [r for r in csv.reader(text.splitlines()) if len(r) >= 4]
    if not rows:
        return CoreRanking(source=f"{path.name}: empty")

    # A header row would put non-numeric text in the id column.
    start = 1 if rows[0] and not rows[0][0].strip().isdigit() else 0
    body = rows[start:]
    if not body:
        return CoreRanking(source=f"{path.name}: no data rows")

    rank_col, edition_col = _locate_columns(body)
    if rank_col is None:
        # Better to say the file was not understood than to return an empty
        # ranking, which reads as "the region has no ranked conferences".
        return CoreRanking(
            source=f"{path.name}: no column holds CORE ranks (A*/A/B/C)")

    for row in body:
        if len(row) <= rank_col:
            continue
        rank = row[rank_col].strip().upper()
        if rank not in RANK_TO_INPUT:
            continue
        edition = row[edition_col].strip() if edition_col is not None and len(row) > edition_col else ""
        title = row[1].strip() if len(row) > 1 else ""
        acronym = row[2].strip() if len(row) > 2 else ""
        editions.add(edition)
        key = normalise_title(title)
        if key:
            by_title[key] = rank
        acr = re.sub(r"[^A-Z0-9]+", "", acronym.upper())
        if acr:
            by_acronym.setdefault(acr, (rank, title))

    return CoreRanking(by_title=by_title, by_acronym=by_acronym,
                       source=path.name,
                       edition=", ".join(sorted(editions)))


def _locate_columns(rows: list[list[str]]) -> tuple[int | None, int | None]:
    """Find the rank and edition columns by what they contain, not by position.

    The portal's export has changed shape between editions, and a fixed index
    that silently lands on the wrong column produces an empty ranking — which
    reads as "the region has no ranked conferences" rather than "we could not
    parse the file". The rank column is the one whose values are CORE ranks;
    the edition column is the one holding CORE20xx.
    """
    sample = rows[:200]
    # Everything the portal has put in the rank column, not only the ranks
    # that score. Detection is a separate question from scoring: the column is
    # identified by what it holds, then RANK_TO_INPUT decides what counts.
    ranks = set(RANK_TO_INPUT) | {
        "C", "UNRANKED", "TBR", "AUSTRALASIAN B", "AUSTRALASIAN C",
        "NATIONAL", "JOURNAL PUBLISHED", "NATIONAL: USA",
    }
    rank_col = edition_col = None
    best_rank = best_edition = 0

    for column in range(max(len(r) for r in sample)):
        values = [r[column].strip().upper() for r in sample if len(r) > column]
        if not values:
            continue
        hits = sum(1 for v in values
                   if v in ranks or v.startswith(("NATIONAL", "AUSTRALASIAN")))
        if hits > best_rank:
            best_rank, rank_col = hits, column
        editions = sum(1 for v in values if re.fullmatch(r"(?:I)?CORE\d{4}|ERA\d{4}", v))
        if editions > best_edition:
            best_edition, edition_col = editions, column

    # A column that is mostly ranks, not one that happens to hold a stray "C".
    if best_rank < max(1, len(sample) // 2):
        rank_col = None
    return rank_col, edition_col


def empty_ranking(reason: str = "not loaded") -> CoreRanking:
    return CoreRanking(source=reason)


@dataclass
class CoreByYear:
    """One CORE edition per publication year — the §31 time-matching rule.

    Applied to CORE the rule bites less hard than it does to Scimago, and the
    reason is worth writing down.  Scimago *removes* journals from later
    editions, so a single recent table silently lost a third of the region's
    quartile-matched papers.  CORE keeps its venues and revises their rank, so
    the exposure here is a handful of papers changing between A and B.

    The rule is applied anyway because it has to be the same rule.  "The
    edition in force when the paper appeared" cannot hold for one register and
    not the other without an argument for the difference, and there is none.

    CORE does not publish annually — the editions covering 2021-2025 are
    CORE2021 and CORE2023 — so an edition governs every year from its own up
    to the next edition.  A paper predating every loaded edition falls back to
    the earliest, which is recorded.
    """

    editions: dict[int, CoreRanking] = field(default_factory=dict)
    substitutions: dict[int, int] = field(default_factory=dict)

    @property
    def available(self) -> bool:
        return any(e.available for e in self.editions.values())

    @property
    def years(self) -> list[int]:
        return sorted(y for y, e in self.editions.items() if e.available)

    @property
    def edition(self) -> str:
        return ", ".join(f"CORE{y}" for y in self.years)

    def __len__(self) -> int:
        keys: set[str] = set()
        for ranking in self.editions.values():
            keys |= set(ranking.by_title)
        return len(keys)

    def edition_for(self, year: int | None) -> CoreRanking:
        usable = self.years
        if not usable:
            return empty_ranking("no CORE edition loaded")
        if year is None:
            year = max(usable)
        # The latest edition published on or before the paper. Judging a 2021
        # paper by CORE2023 uses information that did not exist yet.
        eligible = [y for y in usable if y <= year]
        chosen = max(eligible) if eligible else min(usable)
        if chosen != year:
            self.substitutions[year] = chosen
        return self.editions[chosen]

    def rank_of(self, venue: str | None, year: int | None = None) -> str | None:
        return self.edition_for(year).rank_of(venue)

    def notes(self) -> list[str]:
        out = [f"CORE editions loaded: {self.edition or 'none'}"]
        for wanted, used in sorted(self.substitutions.items()):
            out.append(f"  {wanted}: governed by CORE{used}")
        return out


def load_core_by_year(paths) -> CoreByYear:
    """Load several CORE exports, keyed by the edition each file declares.

    The edition comes from the file's own contents, not its name: the portal
    writes "CORE2023" in every row, so a mis-named file cannot silently be
    treated as the wrong year.
    """
    editions: dict[int, CoreRanking] = {}
    for path in paths:
        path = Path(path)
        if not path.exists():
            continue
        ranking = load_core_ranking(path)
        if not ranking.available:
            continue
        years = re.findall(r"(?:I)?CORE(\d{4})", ranking.edition or "")
        year = int(years[0]) if years else 0
        existing = editions.get(year)
        if existing is None or len(ranking) > len(existing):
            editions[year] = ranking
    return CoreByYear(editions=editions)


def single_edition(ranking: CoreRanking) -> CoreByYear:
    """Wrap one edition so the connector sees one interface."""
    years = re.findall(r"(?:I)?CORE(\d{4})", ranking.edition or "")
    return CoreByYear(editions={int(years[0]) if years else 0: ranking})
