"""The NERC parser — Nizom §10, §36, Appendix 3 (indicator 9).

Every fixture below is a reduced copy of the real markup's *shape*: a rank
cell, a team cell written "PREFIX: name (members)", the per-problem cells, and
an award code in the qualification column. The award codes and the ranks are
the ones actually published for the years named.
"""

from __future__ import annotations

import pytest

from catrank.connectors.nerc import (
    SourceChanged, Team, award_of, parse_finalists, parse_standings, prefix_of,
)

# The twelve medals every NEF year awards, in the packed one-cell form used
# from 2021 to 2024.
MEDALS = ["GI"] * 4 + ["SI"] * 4 + ["BI"] * 4


def standings_html(rows, extra=0, split=False):
    """A standings table with ``rows`` = (rank, team cell, award).

    ``split=True`` writes the award the way 2025 does — one column for the
    World Finals qualification mark, one for the medal letter, one for the
    diploma numeral — instead of packing it into a single cell.
    """
    body = []
    for rank, team, award in rows:
        problems = "".join("<td>+</td>" for _ in range(12))
        if split:
            q = "Q" if award.startswith("Q") else ""
            rest = award[1:] if award.startswith("Q") else award
            letter = rest[0] if rest[:1] in ("G", "S", "B") else ""
            numeral = rest[1:] if letter else rest
            tail = f"<td>{q}</td><td>{letter}</td><td>{numeral}</td>"
        else:
            tail = f"<td>{award}</td>"
        body.append(f"<tr><td>{rank}</td><td>{team}</td>{problems}"
                    f"<td>12</td><td>1266</td>{tail}</tr>")
    for n in range(extra):
        problems = "".join("<td>.</td>" for _ in range(12))
        body.append(f"<tr><td>{100 + n}</td><td>Filler U: t{n} (A, B, C)</td>"
                    f"{problems}<td>0</td><td>0</td><td></td></tr>")
    head = "<tr><th>Rank</th><th>Team</th><th>=</th><th>Time</th><th>Qual</th></tr>"
    return f"<table>{head}{''.join(body)}</table>"


def full_year(*, split=False, rank14="AITU: jaujurek (B, O, K)"):
    """A complete, well-formed year: twelve medals and enough filler rows."""
    rows = [(n + 1, f"Winner {n}: t (a, b, c)", MEDALS[n]) for n in range(12)]
    rows.append((14, rank14, "I"))
    return standings_html(rows, extra=200, split=split)


# --- the prefix rule -------------------------------------------------------

@pytest.mark.parametrize("cell, expected", [
    ("AITU: jaujurek 3 bala (Biakhmet, Oralkhanov, Kamzabek)", "AITU"),
    ("Belarusian SU: 1: Last hope (Koshchanka, Kharasau, Kastsiany)",
     "Belarusian SU"),
    ("TUIT Urgench Branch: 1 (Bekjanov, Shermetov, Allayarov)",
     "TUIT Urgench Branch"),
    ("\\* KazNU: something (A, B, C)", "KazNU"),
    ("Innopolis University (A, B, C)", "Innopolis University"),
])
def test_prefix_is_the_institution_not_the_team(cell, expected):
    assert prefix_of(cell) == expected


# --- what counts as A2 -----------------------------------------------------

@pytest.mark.parametrize("award, is_medal", [
    ("G", True), ("S", True), ("B", True),          # 2021, 2022
    ("GI", True), ("SI", True), ("BI", True),       # 2023
    ("QGI", True), ("QSI", True), ("QBI", True),    # 2024
    ("I", False), ("II", False), ("QII", False),    # diplomas, not medals
    ("Q", False), ("", False),
])
def test_every_published_award_code_is_classified(award, is_medal):
    """All five years use a different spelling of the same thing.

    2021-2022 print the bare letter, 2023 adds the World Finals qualification
    mark, 2024 prefixes it with Q, 2025 splits it across three columns. A set
    of literal codes covered three of the five.
    """
    assert Team(1, "X", "X: t (a, b, c)", award).medal is is_medal


def test_medals_stop_at_rank_twelve():
    """AITU finished 14th at NEF 2023 with a diploma of the first degree —
    that is not a medal, even though the award column is not empty."""
    assert Team(12, "MIPT", "MIPT: x (a, b, c)", "BI").medal
    assert not Team(14, "AITU", "AITU: x (a, b, c)", "I").medal


def test_every_nef_finalist_qualifies_for_a2():
    """Appendix 3 (13-indicator revision): A2 counts teams that competed in the
    ICPC Regional Finals (NEF), regardless of place or medal."""
    assert Team(14, "AITU", "AITU: x (a, b, c)", "I").qualifies_a2
    assert Team(10, "Yerevan SU", "Yerevan SU: x (a, b, c)", "").qualifies_a2
    assert Team(11, "Yerevan SU", "Yerevan SU: x (a, b, c)", "").qualifies_a2


# --- parsing ---------------------------------------------------------------

def test_parses_rank_prefix_and_award():
    html = standings_html([
        (1, "MIPT: Yolki-palki (Nagibin, Evteev, Mustafin)", "GI"),
        (14, "AITU: jaujurek 3 bala (Biakhmet, Oralkhanov, Kamzabek)", "I"),
    ])
    teams = parse_standings(html)
    assert [(t.rank, t.prefix, t.award) for t in teams] == [
        (1, "MIPT", "GI"), (14, "AITU", "I")]


def test_header_and_non_team_rows_are_ignored():
    html = standings_html([(1, "MIPT: a (x, y, z)", "GI")])
    html = html.replace("<table>", "<table><tr><td>5</td><td>not a team</td></tr>")
    assert [t.prefix for t in parse_standings(html)] == ["MIPT"]


def test_an_award_split_across_columns_is_rejoined():
    """2025's shape. Reading only the last column returns the diploma numeral.

    Measured on the live page: every one of the 317 teams came back with "I",
    the year reported zero medals, and nothing said so. A2 is "a medal or a
    top-10 finish", so a year whose medals cannot be read denies them to
    whoever won one.
    """
    assert award_of(["1", "HSE: t (a, b, c)", "10", "1143", "Q", "G", "I"]) == "QGI"
    assert award_of(["2", "HSE: t (a, b, c)", "10", "1376", "", "G", "I"]) == "GI"
    assert award_of(["13", "MIPT: t (a, b, c)", "8", "1654", "", "", "I"]) == "I"
    assert award_of(["1", "HSE: t (a, b, c)", "10", "1143", "QGI"]) == "QGI"


def test_split_and_packed_years_parse_to_the_same_medals():
    packed = parse_standings(full_year(split=False), year=2023)
    split = parse_standings(full_year(split=True), year=2023)
    assert sum(t.medal for t in packed) == 12
    assert sum(t.medal for t in split) == 12


def test_a_truncated_table_is_an_error_not_a_small_region():
    """The failure that must never be silent.

    A parser that returns two rows because the markup moved would report that
    no Central Asian team placed — the same shape of bug that once had ROR
    reporting Uzbekistan as having no universities. It has to raise.
    """
    html = standings_html([(1, "MIPT: a (x, y, z)", "GI")])
    with pytest.raises(SourceChanged, match="at least"):
        parse_standings(html, year=2023)


def test_a_year_with_no_readable_medals_is_an_error():
    rows = [(n + 1, f"Winner {n}: t (a, b, c)", "I") for n in range(12)]
    rows.append((14, "AITU: jaujurek (B, O, K)", "I"))
    with pytest.raises(SourceChanged, match="medals parsed"):
        parse_standings(standings_html(rows, extra=200), year=2023)


def test_the_published_anchor_must_still_hold():
    with pytest.raises(SourceChanged, match="AITU"):
        parse_standings(full_year(rank14="Someone Else: a (x, y, z)"),
                        year=2023)


def test_anchor_passes_when_the_page_is_unchanged():
    teams = parse_standings(full_year(), year=2023)
    assert any(t.rank == 14 and t.prefix == "AITU" for t in teams)


# --- finalists -------------------------------------------------------------

FINALISTS = """
<table>
<tbody class="head"><tr><td class="fyear" colspan="4">2023-2024</td></tr>
<tr><th class="fin">Team</th><th class="fin">Participants</th></tr></tbody>
<tbody class="gold"><tr>
  <td rowspan="3" class="funiversity">Nazarbayev University</td>
  <td class="ffirst">A</td><td rowspan="3" class="fsolved">7</td>
  <td rowspan="3" class="frank">52</td></tr>
  <tr><td class="fsecond">B</td></tr><tr><td class="fthird">C</td></tr></tbody>
<tbody class=""><tr>
  <td rowspan="3" class="funiversity">Kazakh-British Technical University</td>
  <td class="ffirst">D</td><td rowspan="3" class="fsolved">7</td>
  <td rowspan="3" class="frank">55</td></tr>
  <tr><td class="fsecond">E</td></tr></tbody>
<tbody class="head"><tr><td class="fyear" colspan="4">2024-2025</td></tr></tbody>
<tbody class=""><tr>
  <td rowspan="3" class="funiversity">Astana IT University</td>
  <td class="ffirst">F</td><td rowspan="3" class="fsolved">6</td>
  <td rowspan="3" class="frank">57</td></tr>
  <tr><td class="fsecond">G</td></tr></tbody>
</table>
"""


def parse(html):
    return parse_finalists(html, check=False)


def test_participants_are_not_read_as_universities():
    """The bug that cost a university its World Finals record.

    A team occupies three rows; only the first carries the institution, the
    other two carry a person. Reading by column position turned every
    participant into a university — 174 "universities", about ninety of them
    people — and, worse, the real name on this page ("International IT
    University") never matched the standings code ("IITU"), so a university
    with four World Finals appearances scored none.
    """
    names = {r.university for r in parse(FINALISTS)}
    assert names == {"Nazarbayev University",
                     "Kazakh-British Technical University",
                     "Astana IT University"}


def test_a_half_parsed_page_is_an_error():
    with pytest.raises(SourceChanged, match="at least"):
        parse_finalists(FINALISTS)


def test_finalists_are_grouped_by_season():
    rows = parse(FINALISTS)
    assert [(r.season, r.university, r.rank) for r in rows] == [
        ("2023-2024", "Nazarbayev University", "52"),
        ("2023-2024", "Kazakh-British Technical University", "55"),
        ("2024-2025", "Astana IT University", "57"),
    ]


def test_season_maps_to_the_year_the_slot_was_earned():
    """World Finals are held one to two years late, and not by a fixed gap.

    Keying on the season's opening year is what keeps 2021-2022 inside a
    2021-2025 window; keying on the year the final was actually held would
    push two seasons out of the window and delete real results.
    """
    rows = parse(FINALISTS)
    assert [r.year for r in rows] == [2023, 2023, 2024]
