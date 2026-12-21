"""ICPC results for Central Asia — Nizom v5.1 Appendix 3, indicator 9 (A1, A2).

Why this source and not icpc.global
-----------------------------------
``icpc.global`` and ``cphof.org`` build their standings tables in the browser.
A fetch returns the page shell and no rows, so neither can be read by a third
party without running a headless browser — which §10 does not allow, because
the result would not be independently reproducible from the published bytes.

``nerc.itmo.ru`` publishes the same contests as static HTML: one standings
table per year at ``/archive/{year}/standings.html`` and the full list of World
Finals qualifiers at ``/archive/finalists.html``.  Static, versioned by year,
free, no key, no terms of use to accept.  That is what §10 asks for.

Which contest this is
---------------------
Appendix 3 defines A2 as "a medal or a top-10 finish in an ICPC **Asia**
regional".  No university in the four covered countries competes in an Asia
regional.  ICPC places Kazakhstan, Kyrgyzstan, Tajikistan, Turkmenistan and
Uzbekistan in the **Northern Eurasia** region, whose regional final is the
Northern Eurasia Finals (NEF, formerly NEERC) and whose national qualifiers
ICPC itself calls Regional Contests.  So Appendix 3's wording does not describe
the region it is applied to, and the Committee has to say which contest it
meant before A2 can be counted at all.  This module measures the reading that
is closest to the text — the regional final, NEF — and publishes the full
medal table so the other reading can be checked against the same bytes.

Medals at NEF are awarded to ranks 1-12, four of each colour, marked in the
qualification column as ``GI``/``SI``/``BI``; ranks below that carry ``I`` or
``II``, which are diplomas and not medals.  Reading the diploma as a medal
would hand the region an A2 count it did not earn, and indicator 9 rewards.
"""

from __future__ import annotations

import hashlib
import re
import ssl
import urllib.request
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

BASE = "https://nerc.itmo.ru"
STANDINGS_URL = BASE + "/archive/{year}/standings.html"
FINALISTS_URL = BASE + "/archive/finalists.html"

USER_AGENT = "CA-IT-Rank/0.1 (+https://ca-itrank.uz)"

# NEF awards four gold, four silver and four bronze — ranks 1-12.
#
# The award is written as an optional "Q" (the team also qualified for the
# World Finals), an optional medal letter G/S/B, and an optional diploma
# numeral I or II: QGI, GI, G, QSI, BI, I, QII. The medal is the letter; the
# numeral is a diploma and is not one. AITU finished 14th in 2023 with "I" and
# 23rd in 2024 with "QII" — reading either as a medal would pay Kazakhstan an
# A2 count it did not earn, and indicator 9 rewards.
MEDAL = re.compile(r"^Q?[GSB]I{0,2}$")
TOP_N = 10                      # Appendix 3's other half of the A2 test

# How many award cells may be joined back together. 2025 splits the award over
# three columns where earlier years use one; four is one more than the widest
# form seen and stops the scan running back into the per-problem cells.
AWARD_CELLS = 4

# Every NEF year hands out twelve medals. Finding none is not a finding about
# the contest, it is a broken parse — which is exactly what happened when the
# award was read from the rightmost column and 2025's diploma numeral came
# back for all 317 teams.
MIN_MEDALS = 8

# Facts a reader can see on the published page. If the parser stops agreeing
# with them the markup has changed and every count below is wrong, so it fails
# loudly instead of reporting a smaller region. This is the same failure mode
# that once made ROR report Uzbekistan as having no universities.
ANCHORS: dict[int, tuple[int, str]] = {
    2021: (10, "Yerevan SU"),
    2022: (14, "Kazakh-British TU"),
    2023: (14, "AITU"),
    2024: (10, "Belarusian SU"),
    2025: (17, "Nazarbayev U"),
}
MIN_ROWS = 150                  # every year 2021-2025 has 219-279 teams


class SourceChanged(RuntimeError):
    """The page no longer parses the way the published finding assumed."""


# --------------------------------------------------------------------------
# fetching


def fetch(url: str, cache_dir: Path | str) -> tuple[str, str]:
    """Return ``(html, sha256)``, caching the exact bytes the source returned.

    §25 freezes the dataset and publishes its hash and §29 requires a third
    party to recompute from it, so the bytes are kept, not just the numbers
    read out of them.
    """
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    path = cache_dir / f"nerc-{key}.html"

    if path.exists():
        raw = path.read_bytes()
    else:
        request = urllib.request.Request(url, headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html",
        })
        context = ssl.create_default_context()
        with urllib.request.urlopen(request, timeout=60,
                                    context=context) as response:
            raw = response.read()
        path.write_bytes(raw)

    return raw.decode("utf-8", "replace"), hashlib.sha256(raw).hexdigest()


# --------------------------------------------------------------------------
# parsing


class _Rows(HTMLParser):
    """Every table row as a list of cell texts. Tolerant of nested markup."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[list[str]] = []
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "tr":
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self._cell is not None and self._row is not None:
            self._row.append(re.sub(r"\s+", " ", "".join(self._cell)).strip())
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if self._row:
                self.rows.append(self._row)
            self._row = None

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)


class _ClassedCells(HTMLParser):
    """Cell texts keyed by the class the page puts on them.

    The finalists page labels every field — ``fyear``, ``funiversity``,
    ``frank`` — and a team occupies three rows, with the university and rank
    carrying ``rowspan="3"`` and the two continuation rows holding only a
    participant's name. Reading by column position instead of by class makes
    every participant look like a university: the first pass over this page
    produced 174 "universities", about ninety of which were people.
    """

    WANTED = ("fyear", "funiversity", "frank")

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.cells: list[tuple[str, str]] = []
        self._class: str | None = None
        self._buffer: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag not in ("td", "th"):
            return
        classes = (dict(attrs).get("class") or "").split()
        self._class = next((c for c in classes if c in self.WANTED), None)
        self._buffer = []

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self._class:
            text = re.sub(r"\s+", " ", "".join(self._buffer)).strip()
            self.cells.append((self._class, text))
        self._class = None
        self._buffer = []

    def handle_data(self, data: str) -> None:
        if self._class:
            self._buffer.append(data)


def _cells(html: str) -> list[list[str]]:
    parser = _Rows()
    parser.feed(html)
    return parser.rows


@dataclass(frozen=True)
class Team:
    """One team's line in a Northern Eurasia Finals standings table."""

    rank: int
    prefix: str                 # the university as the contest names it
    team: str                   # the full cell, kept verbatim for the audit
    award: str                  # GI / SI / BI / I / II / "" — as published

    @property
    def medal(self) -> bool:
        return bool(MEDAL.match(self.award.upper()))

    @property
    def qualifies_a2(self) -> bool:
        """Appendix 3: participation in the ICPC Regional Finals (NEF)."""
        return True


def prefix_of(cell: str) -> str:
    """``"AITU: jaujurek 3 bala (Biakhmet, ...)"`` -> ``"AITU"``.

    NEF writes the institution before the colon and the team name after it.
    Some entries carry a second colon for the team number — "Belarusian SU: 1:
    Last hope" — so only the first segment is taken.
    """
    head = cell.split(":", 1)[0] if ":" in cell else cell.split("(", 1)[0]
    # A leading asterisk marks a team competing outside the official ranking.
    # It belongs to the team, not to the institution's name, so it is stripped
    # before the crosswalk is consulted — otherwise "* KazNU" and "KazNU" are
    # two different universities.
    return head.strip().lstrip("\\*").strip()


def award_of(row: list[str]) -> str:
    """Rejoin the award, however many columns the year chose to split it over.

    2021-2024 write one cell — ``QGI``, ``GI``, ``I``, ``QII``. 2025 writes
    three — ``Q`` | ``G`` | ``I`` — with the earlier ones blank when they do
    not apply. Reading only the rightmost cell returns the diploma numeral and
    silently reports a year with no medals at all.

    The scan walks back from the end over blank and short alphabetic cells and
    stops at the first cell that is neither, which is the solved/time column.
    """
    picked: list[str] = []
    for cell in reversed(row[2:]):
        candidate = cell.strip()
        if candidate and not (len(candidate) <= 3 and candidate.isalpha()):
            break
        if candidate:
            picked.append(candidate.upper())
        if len(picked) >= AWARD_CELLS:
            break
    return "".join(reversed(picked))


def parse_standings(html: str, *, year: int | None = None) -> list[Team]:
    """Every team in one NEF standings table, in published order."""
    teams: list[Team] = []
    for row in _cells(html):
        if len(row) < 3:
            continue
        rank_cell = row[0].strip()
        if not rank_cell.isdigit():
            continue
        name = row[1].strip()
        if "(" not in name:                     # not a team line
            continue
        teams.append(Team(rank=int(rank_cell), prefix=prefix_of(name),
                          team=name, award=award_of(row)))

    if year is not None:
        _check(teams, year)
    return teams


def _check(teams: list[Team], year: int) -> None:
    if len(teams) < MIN_ROWS:
        raise SourceChanged(
            f"NEF {year}: parsed {len(teams)} teams, expected at least "
            f"{MIN_ROWS}. The standings markup has changed; every count "
            f"derived from it would understate the region.")
    medals = sum(1 for t in teams if t.medal)
    if medals < MIN_MEDALS:
        raise SourceChanged(
            f"NEF {year}: {medals} medals parsed, expected at least "
            f"{MIN_MEDALS}. Medals indicate valid parsing, so a year "
            f"whose medals cannot be read indicates a broken parse.")
    anchor = ANCHORS.get(year)
    if anchor is None:
        return
    rank, prefix = anchor
    found = [t.prefix for t in teams if t.rank == rank]
    if prefix not in found:
        raise SourceChanged(
            f"NEF {year}: rank {rank} reads {found!r}, but the published "
            f"finding was checked against {prefix!r}.")


@dataclass(frozen=True)
class Finalist:
    """One team at the ICPC World Finals, as NERC lists its own qualifiers."""

    season: str                 # "2023-2024" — ICPC's own season label
    university: str             # full name, as printed
    rank: str                   # final placing, may be blank for a live season

    @property
    def year(self) -> int:
        """The year the season opened — the year the regional was contested.

        World Finals are held one to two years after the regional that
        qualified the team, and the gap is not constant: the 2020-2021 and
        2021-2022 finals were both delayed. Keying on the season's opening
        year is the only mapping that stays stable across the window, and it
        is the year the university actually earned the slot.
        """
        return int(self.season.split("-")[0])


_SEASON = re.compile(r"^(19|20)\d{2}(-(19|20)\d{2})?$")

MIN_FINALIST_TEAMS = 300        # the page carries 386 across all seasons


def parse_finalists(html: str, *, check: bool = True) -> list[Finalist]:
    """World Finals participants from Northern Eurasia, by season.

    Read by CSS class, not by column position. ``fyear`` opens a season,
    ``funiversity`` names a team's institution, and the ``frank`` that follows
    it is that team's final placing — blank while a season is still running.
    """
    parser = _ClassedCells()
    parser.feed(html)

    out: list[Finalist] = []
    season = ""
    pending: str | None = None
    for kind, text in parser.cells:
        if kind == "fyear":
            if _SEASON.match(text):
                season = text
            pending = None
        elif kind == "funiversity":
            if pending is not None and season:
                out.append(Finalist(season=season, university=pending, rank=""))
            pending = text
        elif kind == "frank" and pending is not None:
            if season:
                out.append(Finalist(season=season, university=pending, rank=text))
            pending = None
    if pending is not None and season:
        out.append(Finalist(season=season, university=pending, rank=""))

    if check and len(out) < MIN_FINALIST_TEAMS:
        raise SourceChanged(
            f"finalists page parsed to {len(out)} teams, expected at least "
            f"{MIN_FINALIST_TEAMS}. A1 decides §36's quorum, so a page that "
            f"half-parses reports a region with fewer World Finalists than it "
            f"has.")
    return out
