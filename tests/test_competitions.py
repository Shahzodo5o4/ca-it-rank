"""Student competitions — Nizom v5.1 Appendix 3, indicator 9.

CTFtime turned out to say more than the v5.1 text assumed and less than would
settle the question. A probe of every field it returns (scripts/probe_ctftime.py)
found an ``academic`` boolean and, on academic teams only, a free-text
``university``. Of the region's eighteen ranked teams, six are flagged academic
and five carry a university string; of the four teams that reach the global top
500, exactly one does.

So the source can attribute a minority of the teams and no more, and the string
it gives — "КазНУ им. аль Фараби" — still has to be matched against the §21
registry rather than trusted. The declaration route stays, and these tests are
about a declaration not being evidence until something checks it.
"""

from __future__ import annotations

from catrank.connectors.competitions import (
    CTFTIME_RANK_LIMIT, DeclaredResult, load_declared_results, verify,
)


def row(**kw):
    base = dict(ror_id="u1", tier="ctftime", year=2024, team="Team",
                evidence_url="https://ctftime.org/team/1",
                confirmed_on="2026-08-11", ctftime_team_id="1")
    base.update(kw)
    return DeclaredResult(**base)


class FakeCtftime:
    """Answers from a team record, the way CTFtime actually does."""

    def __init__(self, places=None, fail=False, university=""):
        # {team_id: {year: rating_place}}
        self._places = places or {}
        self.fail = fail
        self._university = university
        self.unreachable = False
        self.last_error = ""

    def team(self, team_id):
        if self.fail:
            self.unreachable = True
            return None
        if team_id not in self._places:
            return {}
        return {
            "id": team_id,
            "academic": bool(self._university),
            "university": self._university,
            "rating": {str(y): {"rating_place": p}
                       for y, p in self._places[team_id].items()},
        }

    def place(self, team_id, year):
        record = self.team(team_id)
        if record is None:
            return None
        entry = (record.get("rating") or {}).get(str(year)) or {}
        return entry.get("rating_place")

    def declared_university(self, team_id):
        return self._university


# ---------------------------------------------------------------------------
# §22: a claim is not a fact — but a result read from a register is not a claim
# ---------------------------------------------------------------------------

def test_an_unconfirmed_declaration_does_not_count_when_nothing_can_test_it():
    """No verifier supplied, no confirmation: it stays a claim."""
    result = verify([row(confirmed_on="")], None)
    assert result.accepted == []
    assert len(result.unconfirmed) == 1


def test_a_source_that_can_be_tested_decides_instead_of_a_signature():
    """The rule this replaced, and why.

    §22 governs claims: a university asserts something and the secretariat
    confirms it. Reading a public register is not an assertion by anyone, so
    requiring a signature on top of it only means a true, checkable result
    scores nothing until somebody signs. Indicator 9 rewards, so that error
    runs against the university.

    The signature stays as the route for results no open source carries.
    """
    result = verify([row(confirmed_on="")], FakeCtftime({"1": {2024: 5}}))
    assert len(result.accepted) == 1
    assert result.unconfirmed == []


def test_a_testable_source_still_rejects_a_placing_that_is_not_there():
    """Dropping the signature must not mean dropping the check."""
    result = verify([row(confirmed_on="")], FakeCtftime({"1": {2023: 5}}))
    assert result.accepted == []
    assert "no global rating place for 2024" in result.rejected[0][1]


def test_icpc_rows_are_checked_against_nerc_not_against_a_signature():
    icpc = {("u1", "icpc_world_finals", 2024)}
    good = row(tier="icpc_world_finals", ctftime_team_id="", confirmed_on="")
    bad = row(ror_id="u2", tier="icpc_world_finals", ctftime_team_id="",
              confirmed_on="")
    result = verify([good, bad], None, icpc=icpc)
    assert result.accepted == [good]
    assert "NERC does not show u2" in result.rejected[0][1]


def test_a_declaration_without_evidence_is_rejected():
    """§42: the reader has to be able to check it."""
    result = verify([row(evidence_url="")], FakeCtftime({"1": {2024: 5}}))
    assert result.accepted == []
    assert "no evidence URL" in result.rejected[0][1]


# ---------------------------------------------------------------------------
# The claim is checked against the source
# ---------------------------------------------------------------------------

def test_a_ctftime_placing_is_checked_against_ctftime():
    result = verify([row()], FakeCtftime({"1": {2024: 162}}))
    assert len(result.accepted) == 1


def test_a_place_between_101_and_500_is_accepted():
    """The bug this replaces threw these away.

    ``/api/v1/top/{year}/`` ignores ``limit`` and returns 100 rows, so checking
    membership in that list enforced a top-100 rule. Four of the region's five
    qualifying team-years sat in exactly this range.
    """
    for place in (101, 143, 405, 500):
        result = verify([row()], FakeCtftime({"1": {2024: place}}))
        assert len(result.accepted) == 1, f"place {place} was rejected"


def test_a_placing_outside_the_top_500_is_rejected():
    """Appendix 3 counts the global top 500 and nothing below it."""
    result = verify([row()], FakeCtftime({"1": {2024: 501}}))
    assert result.accepted == []
    assert f"top {CTFTIME_RANK_LIMIT}" in result.rejected[0][1]


def test_a_team_with_no_place_that_year_is_rejected():
    """A team ranked in 2023 did not thereby place in 2024."""
    result = verify([row(year=2024)], FakeCtftime({"1": {2023: 99}}))
    assert result.accepted == []
    assert "no global rating place for 2024" in result.rejected[0][1]


def test_a_claim_with_no_team_id_cannot_be_checked_so_is_rejected():
    result = verify([row(ctftime_team_id="")], FakeCtftime({"1": {2024: 5}}))
    assert result.accepted == []
    assert "cannot be checked" in result.rejected[0][1]


def test_the_university_string_is_offered_but_never_attributed_by_itself():
    """CTFtime's free text is a candidate for §21, not an attribution.

    Indicator 9 rewards. A loose match pays one university out of the scale
    every other university is measured on, which is why §24 puts a name match
    below an identifier and §22 puts a claim below both.
    """
    source = FakeCtftime({"1": {2024: 405}},
                         university="КазНУ им. аль Фараби")
    assert source.declared_university("1") == "КазНУ им. аль Фараби"
    result = verify([row(ror_id="")], source)
    assert result.accepted[0].ror_id == "", (
        "verification must not fill in a university the declaration omitted"
    )


def test_an_unreachable_ctftime_leaves_the_claim_unverified_not_rejected():
    """Our outage is not the university's fault, and it is not a pass either."""
    result = verify([row()], FakeCtftime(fail=True))
    assert result.accepted == []
    assert result.rejected == []
    assert len(result.unverifiable) == 1


def test_an_icpc_placing_rests_on_the_evidence_url():
    """ICPC has no open interface to test against, so §22's confirmation plus
    a published URL is the whole check — and that is stated, not implied."""
    result = verify([row(tier="icpc_world_finals", ctftime_team_id="")], None)
    assert len(result.accepted) == 1
    assert result.accepted[0].input_name == "A1"


# ---------------------------------------------------------------------------
# Reading the file
# ---------------------------------------------------------------------------

def write(tmp_path, body):
    path = tmp_path / "competitions.csv"
    path.write_text(
        "ror_id,tier,year,team,evidence_url,confirmed_on,ctftime_team_id\n" + body,
        encoding="utf-8")
    return path


def test_a_result_outside_the_period_is_reported_not_silently_dropped(tmp_path):
    path = write(tmp_path, "u1,ctftime,2018,Old,https://x,2026-08-11,1\n")
    rows, problems = load_declared_results(path, year_from=2021, year_to=2025)
    assert rows == []
    assert "outside the reporting period" in problems[0]


def test_an_unknown_tier_is_reported(tmp_path):
    path = write(tmp_path, "u1,kaggle,2024,T,https://x,2026-08-11,1\n")
    rows, problems = load_declared_results(path, year_from=2021, year_to=2025)
    assert rows == []
    assert "unknown tier" in problems[0]


def test_the_icpc_quorum_counts_universities_not_teams():
    """§36's extra condition: at least five universities with A1 + A2 > 0.

    Five teams from one university is one university, and the condition exists
    to stop the indicator activating on a single institution's results.
    """
    declared = [row(ror_id="u1", tier="icpc_regional", ctftime_team_id="")
                for _ in range(5)]
    result = verify(declared, None)
    assert len(result.accepted) == 5
    assert result.universities_with_icpc == {"u1"}


def test_counts_are_grouped_by_university_and_tier():
    declared = [
        row(ror_id="u1", tier="icpc_world_finals", ctftime_team_id=""),
        row(ror_id="u1", tier="icpc_regional", ctftime_team_id=""),
        row(ror_id="u1", tier="ctftime"),
        row(ror_id="u2", tier="icpc_regional", ctftime_team_id=""),
    ]
    result = verify(declared, FakeCtftime({"1": {2024: 100}}))
    assert result.counts_for("u1") == {"A1": 1.0, "A2": 1.0, "A3": 1.0}
    assert result.counts_for("u2") == {"A1": 0.0, "A2": 1.0, "A3": 0.0}
