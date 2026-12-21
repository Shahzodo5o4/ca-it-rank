"""Student competition results — Nizom v5.1 Appendix 3, indicator 9.

    K9 = ln(1 + 10*A1 + 6*A2 + 3*A3)      five-year window

        A1  teams that competed in the ICPC World Finals
        A2  teams with a medal or a top-10 finish in an ICPC Asia regional
        A3  teams in the global top 500 of the CTFtime annual rating

This is the only ABSOLUTE indicator in the index — team slots are capped, so a
large university cannot field proportionally more teams than a small one, and
Appendix 3 deliberately does not divide by TA.

Why the results are declared rather than scraped
------------------------------------------------
Both sources name *teams*, not universities.  CTFtime's team record has a
country and a name and no affiliation field at all: Uzbekistan's two ranked
teams in 2025 are "ChiLL Chain" and "shaptoli", and nothing in the data says
which university either belongs to.  ICPC pairs a team with an institution
name, but only as free text.

So the mapping from a result to a university cannot be derived from the source.
Deriving it anyway — by guessing which team belongs to which competitor — is
the discretion §28 exists to prevent, and the Rating Operator is itself ranked
here.  §22 already governs this situation: the university claims, the
secretariat confirms, and the evidence URL is published so anyone can check.

What the connector does is therefore narrower and more useful than scraping:
it takes each declared result and *verifies the claim against the source*.  A
declared CTFtime placing is checked against CTFtime's own rating; a claim that
does not hold is rejected and the rejection is recorded.  A declaration nobody
checks is not evidence.
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Iterable

CTFTIME_API = "https://ctftime.org"

# Appendix 3's three tiers and their weights.
TIER_INPUT = {"icpc_world_finals": "A1", "icpc_regional": "A2", "ctftime": "A3"}
TIER_WEIGHT = {"A1": 10, "A2": 5, "A3": 3}

# A3 counts a team inside the global top 500 of the annual rating.
CTFTIME_RANK_LIMIT = 500


@dataclass
class DeclaredResult:
    """One line of the declared results file, before verification."""

    ror_id: str
    tier: str                      # icpc_world_finals | icpc_regional | ctftime
    year: int
    team: str
    evidence_url: str = ""
    confirmed_on: str = ""
    ctftime_team_id: str = ""
    note: str = ""

    @property
    def input_name(self) -> str:
        return TIER_INPUT.get(self.tier, "")

    @property
    def confirmed(self) -> bool:
        """§22: an unconfirmed row is a claim, not a fact."""
        return bool(self.confirmed_on.strip())


@dataclass
class Verification:
    accepted: list[DeclaredResult] = field(default_factory=list)
    unconfirmed: list[DeclaredResult] = field(default_factory=list)
    rejected: list[tuple[DeclaredResult, str]] = field(default_factory=list)
    unverifiable: list[tuple[DeclaredResult, str]] = field(default_factory=list)

    def counts_for(self, ror_id: str) -> dict[str, float]:
        out = {"A1": 0.0, "A2": 0.0, "A3": 0.0}
        for result in self.accepted:
            if result.ror_id == ror_id and result.input_name:
                out[result.input_name] += 1.0
        return out

    @property
    def universities_with_icpc(self) -> set[str]:
        """§36's extra condition: at least five universities with A1 + A2 > 0."""
        return {r.ror_id for r in self.accepted
                if r.input_name in ("A1", "A2")}


def load_declared_results(path: Path | str | None,
                          *, year_from: int, year_to: int
                          ) -> tuple[list[DeclaredResult], list[str]]:
    """Read ``ror_id,tier,year,team,evidence_url,confirmed_on,ctftime_team_id``."""
    problems: list[str] = []
    if not path:
        return [], problems
    path = Path(path)
    if not path.exists():
        return [], problems

    out: list[DeclaredResult] = []
    with path.open(encoding="utf-8-sig", newline="") as fh:
        for n, row in enumerate(csv.DictReader(fh), 2):
            ror = (row.get("ror_id") or "").strip().rsplit("/", 1)[-1]
            tier = (row.get("tier") or "").strip().lower()
            raw_year = (row.get("year") or "").strip()
            if not ror or not tier:
                continue
            if tier not in TIER_INPUT:
                problems.append(f"line {n}: unknown tier {tier!r}")
                continue
            if not raw_year.isdigit():
                problems.append(f"line {n}: year {raw_year!r} is not a year")
                continue
            year = int(raw_year)
            if not (year_from <= year <= year_to):
                problems.append(
                    f"line {n}: {year} is outside the reporting period "
                    f"{year_from}-{year_to}")
                continue
            out.append(DeclaredResult(
                ror_id=ror, tier=tier, year=year,
                team=(row.get("team") or "").strip(),
                evidence_url=(row.get("evidence_url") or "").strip(),
                confirmed_on=(row.get("confirmed_on") or "").strip(),
                ctftime_team_id=(row.get("ctftime_team_id") or "").strip(),
                note=(row.get("note") or "").strip(),
            ))
    return out, problems


class CtftimeConnector:
    """Checks a declared CTFtime placing against CTFtime's own rating."""

    def __init__(self, cache_dir: Path | str, *, mailto: str = "",
                 http=None, use_cache: bool = True):
        from .base import HttpSource
        self.http = http or HttpSource(
            name="ctftime", base_url=CTFTIME_API,
            cache_dir=Path(cache_dir), mailto=mailto,
            polite_delay=1.0, max_attempts=3, backoff_start=10.0,
            max_wait=90.0, use_cache=use_cache,
        )
        self._teams: dict[str, dict] = {}
        self.unreachable = False
        self.last_error = ""

    def team(self, team_id: str) -> dict | None:
        """One team's own record, or None if it cannot be read.

        This is where the yearly placing lives — ``rating["2025"]["rating_place"]``
        — and reading it here rather than from the global list is not a style
        choice.  ``/api/v1/top/{year}/`` ignores its ``limit`` parameter and
        returns 100 rows no matter what is asked for.  Verifying membership
        against that list silently enforces a top-100 rule while Appendix 3
        defines a top-500 one, and rejects everything in between as a false
        claim.  Measured on the region's own teams: of the five qualifying
        team-years in 2021-2025, four sat between 115 and 405 and would have
        been thrown out — ChiLL Chain (UZ, 2025, 162), FR13NDS TEAM (KZ, 2024,
        115 and 2025, 143), mimicats (KZ, 2024, 405), NoENV (KZ, 2025, 369).
        A parameter the server ignores is worse than one it refuses, because
        nothing in the response says so.
        """
        if team_id in self._teams:
            return self._teams[team_id]
        if self.unreachable:
            return None
        try:
            payload, _ = self.http.get(f"/api/v1/teams/{team_id}/")
        except Exception as exc:
            self.last_error = f"{type(exc).__name__}: {exc}"
            self.unreachable = True
            return None
        self._teams[team_id] = payload or {}
        return self._teams[team_id]

    def place(self, team_id: str, year: int) -> int | None:
        """Global rating place for that year, or None if there is not one."""
        record = self.team(team_id)
        if record is None:
            return None
        entry = (record.get("rating") or {}).get(str(year)) or {}
        place = entry.get("rating_place")
        return int(place) if place else None

    def declared_university(self, team_id: str) -> str:
        """What CTFtime says the team's university is — free text, may be "".

        Only academic teams carry it, and not all of them: of the region's six
        academic teams one has the flag and no name.  It is a *candidate* for
        the §21 registry to match, never an attribution on its own.  Indicator
        9 rewards, and a loose match here pays one university out of the scale
        everyone else is measured on.
        """
        record = self.team(team_id) or {}
        return str(record.get("university") or "").strip()

    def teams_by_country(self, country: str) -> list[dict]:
        """Ranked teams for one country — the discovery list for §22."""
        try:
            payload, _ = self.http.get(f"/api/v1/top-by-country/{country}/")
        except Exception as exc:
            self.last_error = f"{type(exc).__name__}: {exc}"
            return []
        if isinstance(payload, list):
            return payload
        return (payload or {}).get(country) or []


def verify(declared: Iterable[DeclaredResult],
           ctftime: "CtftimeConnector | None" = None,
           icpc: "set[tuple[str, str, int]] | None" = None) -> Verification:
    """Check each declared result against its source.

    A declaration nobody checks is not evidence.

    This function used to accept an ICPC row on the secretariat's signature
    alone, and said so: "ICPC has no open interface to test them against".
    That premise no longer holds. NERC publishes the World Finalists list and
    every regional final's standings as static HTML, so an ICPC row can be
    tested exactly the way a CTFtime row is — and a row that can be tested
    should be, because §22 exists to govern *claims*, and reading a public
    register is not a claim. A confirmation date is still honoured as a second
    route for a result no open source carries.

    ``icpc`` is the set of ``(ror_id, tier, year)`` triples the NERC collector
    actually found. Passing ``None`` disables the check rather than failing
    every row, so an offline run degrades to the old behaviour instead of
    silently emptying the indicator.
    """
    out = Verification()
    for result in declared:
        testable = (ctftime is not None) if result.tier == "ctftime" \
            else (icpc is not None)

        # A confirmation date is the route for a result no open source
        # carries. Where a source does carry it, the source decides — asking
        # for a signature as well would let an unsigned but true result score
        # nothing, and indicator 9 rewards.
        if not testable and not result.confirmed:
            out.unconfirmed.append(result)
            continue
        if not result.evidence_url:
            out.rejected.append((result, "no evidence URL published (§42)"))
            continue

        if result.tier != "ctftime":
            if icpc is None:
                out.accepted.append(result)          # confirmed, untestable
            elif (result.ror_id, result.tier, result.year) in icpc:
                out.accepted.append(result)
            else:
                out.rejected.append(
                    (result, f"NERC does not show {result.ror_id} at "
                             f"{result.tier} in {result.year}"))
            continue

        if ctftime is None:
            out.unverifiable.append((result, "CTFtime not queried"))
            continue
        if not result.ctftime_team_id:
            out.rejected.append(
                (result, "no ctftime_team_id, so the placing cannot be checked"))
            continue
        record = ctftime.team(result.ctftime_team_id)
        if record is None:
            out.unverifiable.append(
                (result, f"CTFtime record for team {result.ctftime_team_id} "
                         f"unavailable"))
            continue
        rank = ctftime.place(result.ctftime_team_id, result.year)
        if rank is None:
            out.rejected.append(
                (result, f"team {result.ctftime_team_id} has no global rating "
                         f"place for {result.year}"))
            continue
        if rank > CTFTIME_RANK_LIMIT:
            out.rejected.append(
                (result, f"team {result.ctftime_team_id} placed {rank} in "
                         f"{result.year}, outside the top {CTFTIME_RANK_LIMIT}"))
            continue
        out.accepted.append(result)
    return out
