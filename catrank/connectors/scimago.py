"""Scimago journal quartiles — Nizom v5.1 Appendix 3, indicator 1 (P3-P6).

Indicator 1 weights a paper by the quartile of the journal it appeared in:
Q1 counts 8, Q2 counts 6, Q3 counts 4, Q4 counts 1.  Scimago publishes the
quartile table as a free CSV, which satisfies the §10 source policy: no
subscription, machine-readable, reproducible by anyone.

    https://www.scimagojr.com/journalrank.php?out=xls&year=2025

The file is downloaded once per cycle and committed to the open data package,
because Scimago revises past years and a moving target would break the §29
reproducibility guarantee.  The parser therefore reads a *local file* and never
fetches — the download is an explicit, logged step.

Matching is by ISSN.  OpenAlex gives ``issn_l`` plus every ``issn`` variant on
a source; Scimago lists ISSNs without the hyphen.  Both sides are normalised to
eight digits before comparison, and every ISSN of a journal maps to the same
quartile, so a work matches if any of its ISSNs is known.

Scimago also publishes the "discontinued" and "delisted" status used by
indicator 6 (§23 b), which this module exposes as well.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

QUARTILE_RE = re.compile(r"\bQ([1-4])\b")
ISSN_RE = re.compile(r"[0-9]{7}[0-9Xx]")

# Appendix 3, indicator 1: coefficients P3..P6 correspond to Q1..Q4.
QUARTILE_TO_INPUT = {1: "P3", 2: "P4", 3: "P5", 4: "P6"}


def normalise_issn(value: str) -> str:
    """Strip punctuation and upper-case the check digit: '2076-2607' -> '20762607'."""
    cleaned = re.sub(r"[^0-9Xx]", "", value or "").upper()
    return cleaned if len(cleaned) == 8 else ""


@dataclass
class ScimagoTable:
    """ISSN -> best quartile, for one Scimago edition."""

    year: int
    by_issn: dict[str, int] = field(default_factory=dict)
    discontinued: set[str] = field(default_factory=set)
    source_file: str = ""
    rows_read: int = 0

    def quartile(self, issns: list[str] | None) -> int | None:
        """Best (lowest-numbered) quartile among the given ISSNs, or None."""
        best: int | None = None
        for issn in issns or []:
            q = self.by_issn.get(normalise_issn(issn))
            if q is not None and (best is None or q < best):
                best = q
        return best

    def is_discontinued(self, issns: list[str] | None) -> bool:
        return any(normalise_issn(i) in self.discontinued for i in (issns or []))

    def __len__(self) -> int:
        return len(self.by_issn)


def _best_quartile(cell: str) -> int | None:
    """A journal sits in several subject categories, each with its own quartile.

    Appendix 3 says "a paper is counted only in its highest category", so the
    best quartile across categories is taken.  Scimago's SJR Best Quartile
    column already does this when present; the categories column is the
    fallback.
    """
    matches = QUARTILE_RE.findall(cell or "")
    return min(int(m) for m in matches) if matches else None


def load_scimago(path: Path | str, *, year: int | None = None) -> ScimagoTable:
    """Parse a Scimago journal rank export (semicolon-separated CSV)."""
    path = Path(path)
    text = path.read_text(encoding="utf-8-sig", errors="replace")

    # Scimago ships semicolon-separated files; be tolerant of comma exports.
    dialect_delim = ";" if text.count(";") > text.count(",") else ","
    reader = csv.DictReader(text.splitlines(), delimiter=dialect_delim)

    if year is None:
        m = re.search(r"(20\d{2})", path.name)
        year = int(m.group(1)) if m else 0

    table = ScimagoTable(year=year, source_file=path.name)

    for row in reader:
        table.rows_read += 1
        lower = {(k or "").strip().lower(): (v or "") for k, v in row.items()}

        raw_issn = lower.get("issn", "")
        issns = ISSN_RE.findall(raw_issn.replace("-", ""))
        if not issns:
            continue

        quartile = _best_quartile(lower.get("sjr best quartile", ""))
        if quartile is None:
            quartile = _best_quartile(lower.get("categories", ""))

        # Scimago marks a withdrawn title by appending "(discontinued)" to the
        # TITLE — not in a status column, which is where this code first looked.
        # The consequence was silent and total: D was zero for every university
        # in the region, one of indicator 6's three inputs was dead, and the
        # arithmetic could not tell that apart from a region whose journals had
        # simply never been delisted. Read every column that has ever carried
        # the marker rather than betting on one.
        blob = " ".join([lower.get("title", ""), lower.get("type", ""),
                         lower.get("coverage", "")]).lower()
        gone = "discontinued" in blob or "delisted" in blob

        for issn in issns:
            key = normalise_issn(issn)
            if not key:
                continue
            if gone:
                table.discontinued.add(key)
            if quartile is None:
                continue
            existing = table.by_issn.get(key)
            if existing is None or quartile < existing:
                table.by_issn[key] = quartile

    return table


def empty_table(reason: str = "not loaded") -> ScimagoTable:
    """A table that resolves nothing.

    Used when the cycle runs without Scimago: indicator 1 then has no P3-P6,
    which §36 a) records as reduced coverage rather than silently scoring the
    journals as unranked.
    """
    return ScimagoTable(year=0, source_file=f"<{reason}>")


@dataclass
class ScimagoByYear:
    """One Scimago edition per publication year — Nizom §31, Appendix 3.

    A journal's quartile moves.  A paper published in 2021 in what was then a
    Q1 journal, in a journal that has since fallen to Q3, was scored Q3 by the
    first implementation because a single 2025 table was applied to all five
    years of the reporting period.  That judges a 2021 decision by 2025
    information the author could not have had, and it does so in one direction
    only: the author is charged for the venue's later decline and credited for
    its later rise.

    The same applies more sharply to indicator 6's D input.  A journal delisted
    in 2024 made its 2021 articles retroactively "articles in a delisted
    source" — a penalty with a coefficient of 2, applied to a choice that was
    sound when it was made.

    So each year is matched against its own edition.  Where an edition is
    missing, the nearest available year is used and the substitution is
    recorded rather than hidden: §29 requires a third party to reproduce the
    result, which means knowing which table produced each number.
    """

    tables: dict[int, ScimagoTable] = field(default_factory=dict)
    substitutions: dict[int, int] = field(default_factory=dict)

    @property
    def available(self) -> bool:
        return any(len(t) for t in self.tables.values())

    @property
    def years(self) -> list[int]:
        return sorted(y for y, t in self.tables.items() if len(t))

    def __len__(self) -> int:
        """Distinct ISSNs across every edition."""
        seen: set[str] = set()
        for table in self.tables.values():
            seen.update(table.by_issn)
        return len(seen)

    @property
    def discontinued(self) -> set[str]:
        """Union across editions — for reporting only, not for scoring."""
        out: set[str] = set()
        for table in self.tables.values():
            out |= table.discontinued
        return out

    def table_for(self, year: int | None) -> ScimagoTable:
        """The edition that governs a paper published in ``year``."""
        usable = self.years
        if not usable:
            return empty_table("no Scimago edition loaded")
        if year is None:
            year = max(usable)
        if year in self.tables and len(self.tables[year]):
            return self.tables[year]
        nearest = min(usable, key=lambda y: (abs(y - year), y))
        self.substitutions[year] = nearest
        return self.tables[nearest]

    def quartile(self, issns: list[str] | None, year: int | None = None) -> int | None:
        return self.table_for(year).quartile(issns)

    def is_discontinued(self, issns: list[str] | None,
                        year: int | None = None) -> bool:
        """Was the source already delisted when the paper appeared?

        Deliberately not a union over editions. A journal delisted in 2024 was
        a legitimate venue in 2021, and charging its 2021 papers under §23 b)
        punishes a decision that was correct at the time.
        """
        return self.table_for(year).is_discontinued(issns)

    def notes(self) -> list[str]:
        out = [f"Scimago editions loaded: {', '.join(map(str, self.years)) or 'none'}"]
        for wanted, used in sorted(self.substitutions.items()):
            out.append(f"  {wanted}: no edition, used {used}")
        return out


def load_scimago_by_year(paths: dict[int, Path | str]) -> ScimagoByYear:
    """Load one edition per year.  Missing files are skipped, not fatal."""
    tables: dict[int, ScimagoTable] = {}
    for year, path in sorted(paths.items()):
        path = Path(path)
        if path.exists():
            tables[year] = load_scimago(path, year=year)
    return ScimagoByYear(tables=tables)


def single_year(table: ScimagoTable) -> ScimagoByYear:
    """Wrap one table so the rest of the code sees one interface."""
    return ScimagoByYear(tables={table.year or 0: table})
