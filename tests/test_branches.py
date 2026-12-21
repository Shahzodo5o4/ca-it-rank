"""Branch aggregation — Nizom v5.1 §14, §18, §21, §28.

This rule affects the Rating Operator's own result: TATU has branches, so
aggregating them raises its TA and PALL. §28 therefore demands that the rule be
mechanical, sourced from ROR rather than from the operator, and applied
identically to every university. These tests pin exactly that.
"""

from __future__ import annotations

import pytest

from catrank.connectors.branches import BranchGroup, build_groups, load_closure_years
from catrank.connectors.ror import RorRecord


def rec(ror_id, name, *, parents=(), children=(), country="UZ", status="active"):
    return RorRecord(ror_id=ror_id, name=name, country_code=country,
                     types=("education",), domains=(f"{ror_id}.uz",),
                     status=status, parents=tuple(parents), children=tuple(children))


# ---------------------------------------------------------------------------
# Grouping comes from ROR, in either direction
# ---------------------------------------------------------------------------

def test_a_branch_is_rolled_into_its_parent():
    groups, absorbed = build_groups([
        rec("tatu", "TATU"),
        rec("samtuit", "TATU Samarqand filiali", parents=["tatu"]),
    ])
    assert len(groups) == 1
    g = groups[0]
    assert g.parent_ror == "tatu"
    assert set(g.branches) == {"samtuit"}
    assert absorbed == {"samtuit": "tatu"}


def test_the_link_is_honoured_from_the_parent_side_too():
    """ROR sometimes fills in only one direction of the relationship."""
    groups, absorbed = build_groups([
        rec("tatu", "TATU", children=["samtuit"]),
        rec("samtuit", "Samarqand filiali"),
    ])
    assert absorbed == {"samtuit": "tatu"}
    assert groups[0].members == ["tatu", "samtuit"]


def test_a_branch_of_a_branch_lands_on_the_top_university():
    groups, absorbed = build_groups([
        rec("tatu", "TATU"),
        rec("b1", "Filial", parents=["tatu"]),
        rec("b2", "Filialning bo'limi", parents=["b1"]),
    ])
    assert len(groups) == 1
    assert set(groups[0].branches) == {"b1", "b2"}
    assert absorbed["b2"] == "tatu"


def test_universities_without_branches_stay_separate():
    groups, absorbed = build_groups([
        rec("a", "Andijan"), rec("b", "Namangan"), rec("c", "Bukhara"),
    ])
    assert len(groups) == 3
    assert absorbed == {}
    assert all(not g.has_branches for g in groups)


def test_a_cycle_in_the_relationships_does_not_hang():
    groups, _ = build_groups([
        rec("x", "X", parents=["y"]),
        rec("y", "Y", parents=["x"]),
    ])
    assert len(groups) >= 1


# ---------------------------------------------------------------------------
# Scope: a branch of a university we do not measure must not vanish
# ---------------------------------------------------------------------------

def test_a_branch_of_a_foreign_parent_remains_an_independent_participant():
    """Rolling it into an organisation outside §6 would delete it entirely."""
    groups, absorbed = build_groups(
        [rec("msu", "Moscow State University", country="RU"),
         rec("msu_tj", "MSU Dushanbe branch", country="TJ", parents=["msu"])],
        countries=["UZ", "KZ", "KG", "TJ"],
    )
    assert [g.parent_ror for g in groups] == ["msu_tj"]
    assert absorbed == {}, "the branch stands alone, it is not absorbed"


def test_a_parent_outside_the_index_does_not_absorb():
    groups, absorbed = build_groups(
        [rec("uz1", "Filial", parents=["unknown_parent"])],
        countries=["UZ"],
    )
    assert [g.parent_ror for g in groups] == ["uz1"]
    assert absorbed == {}


# ---------------------------------------------------------------------------
# Closure years
# ---------------------------------------------------------------------------

def test_a_declared_closure_year_is_attached_to_the_branch():
    groups, _ = build_groups(
        [rec("tatu", "TATU"), rec("old", "Yopilgan filial", parents=["tatu"])],
        closure_years={"old": 2023},
    )
    assert groups[0].cutoff("old") == 2023


def test_an_open_branch_has_no_cutoff():
    groups, _ = build_groups([
        rec("tatu", "TATU"), rec("live", "Filial", parents=["tatu"]),
    ])
    assert groups[0].cutoff("live") is None


def test_an_inactive_record_without_a_declared_year_is_flagged_not_guessed():
    """Guessing a year downward would silently delete real publications."""
    groups, _ = build_groups([
        rec("tatu", "TATU"),
        rec("gone", "Yopilgan filial", parents=["tatu"], status="inactive"),
    ])
    assert groups[0].cutoff("gone") is None, "no cut-off invented"
    assert any("no closure year is declared" in n for n in groups[0].notes)


def test_closure_file_parsing(tmp_path):
    path = tmp_path / "branch_closures.csv"
    path.write_text(
        "ror_id,until_year,source\n"
        "https://ror.org/abc123,2022,Vazirlik buyrug'i 2022-114\n"
        "def456,2019,universitet ma'lumoti\n"
        "bad,notayear,\n",
        encoding="utf-8",
    )
    years = load_closure_years(path)
    assert years == {"abc123": 2022, "def456": 2019}


def test_a_missing_closure_file_is_not_an_error():
    assert load_closure_years(None) == {}
    assert load_closure_years("does/not/exist.csv") == {}


# ---------------------------------------------------------------------------
# The measurement window
# ---------------------------------------------------------------------------

def make_connector(tmp_path):
    from catrank.connectors.openalex import ITScope, OpenAlexConnector
    return OpenAlexConnector(cache_dir=tmp_path, mailto="t@e.uz",
                             it_scope=ITScope(subfield_ids=("1702",)),
                             year_from=2021, year_to=2025)


def work_from(institution_ids, year):
    return {
        "publication_year": year,
        "authorships": [{
            "author": {"id": "https://openalex.org/A1"},
            "institutions": [{"id": f"https://openalex.org/{i}"} for i in institution_ids],
        }],
    }


def test_work_from_a_closed_branch_counts_up_to_the_closure_year(tmp_path):
    from catrank.connectors.openalex import InstitutionMeasurement
    c = make_connector(tmp_path)
    m = InstitutionMeasurement(ror_id="r", openalex_id="IPARENT", name="", country="UZ")
    branches = {"IOLD": 2023}

    assert c._within_group_window(m, work_from(["IOLD"], 2022), "IPARENT", branches)
    assert c._within_group_window(m, work_from(["IOLD"], 2023), "IPARENT", branches)
    assert not c._within_group_window(m, work_from(["IOLD"], 2024), "IPARENT", branches)
    assert m.branch_works_after_closure == 1


def test_a_paper_the_parent_is_also_on_always_counts(tmp_path):
    from catrank.connectors.openalex import InstitutionMeasurement
    c = make_connector(tmp_path)
    m = InstitutionMeasurement(ror_id="r", openalex_id="IPARENT", name="", country="UZ")
    assert c._within_group_window(
        m, work_from(["IPARENT", "IOLD"], 2025), "IPARENT", {"IOLD": 2023}
    )


def test_an_open_branch_has_no_window(tmp_path):
    from catrank.connectors.openalex import InstitutionMeasurement
    c = make_connector(tmp_path)
    m = InstitutionMeasurement(ror_id="r", openalex_id="IPARENT", name="", country="UZ")
    assert c._within_group_window(m, work_from(["ILIVE"], 2025), "IPARENT",
                                  {"ILIVE": None})


def test_a_university_without_branches_is_unaffected(tmp_path):
    from catrank.connectors.openalex import InstitutionMeasurement
    c = make_connector(tmp_path)
    m = InstitutionMeasurement(ror_id="r", openalex_id="IPARENT", name="", country="UZ")
    assert c._within_group_window(m, work_from(["IPARENT"], 2025), "IPARENT", {})


# ---------------------------------------------------------------------------
# Why one pass, not a sum
# ---------------------------------------------------------------------------

def test_an_author_at_both_parent_and_branch_is_counted_once(tmp_path):
    """Summing two separate measurements would double this author in TA.

    TA is the single per-capita denominator (§32), so double counting it
    understates every TA-denominated indicator — 40 of the 100 points.
    """
    from collections import Counter

    from catrank.connectors.openalex import InstitutionMeasurement
    c = make_connector(tmp_path)
    m = InstitutionMeasurement(ror_id="r", openalex_id="IPARENT", name="", country="UZ")
    author_works: Counter = Counter()
    ids: set[str] = set()

    def paper(wid, institution_id):
        return {
            "id": f"https://openalex.org/{wid}",
            "doi": None, "publication_year": 2023, "cited_by_count": 0,
            "is_retracted": False, "open_access": {"is_oa": False},
            "primary_location": {"source": None},
            "primary_topic": {"subfield": {"id": "https://openalex.org/subfields/1702"}},
            "topics": [{"subfield": {"id": "https://openalex.org/subfields/1702"}}],
            "citation_normalized_percentile": None, "indexed_in": [],
            "authorships": [{
                "author": {"id": "https://openalex.org/A_SHARED", "orcid": None},
                "institutions": [{"id": f"https://openalex.org/{institution_id}",
                                  "ror": "https://ror.org/x", "country_code": "UZ"}],
                "raw_affiliation_strings": [],
            }],
        }

    for wid, inst in (("W1", "IPARENT"), ("W2", "IBRANCH")):
        c._accumulate(m, paper(wid, inst), "IPARENT", set(), author_works,
                      set(), ids, {}, extra_ids={"IBRANCH"})

    assert len(ids) == 2, "two distinct papers"
    assert len(author_works) == 1, "one author, seen at both records"
    assert author_works["A_SHARED"] == 2


def test_a_branch_is_not_treated_as_an_external_collaborator(tmp_path):
    """Otherwise a branch co-authorship would inflate indicator 12."""
    from collections import Counter

    from catrank.connectors.openalex import InstitutionMeasurement
    c = make_connector(tmp_path)
    c.top_org_ids = {"IBRANCH"}
    m = InstitutionMeasurement(ror_id="r", openalex_id="IPARENT", name="", country="UZ")

    paper = {
        "id": "https://openalex.org/W1", "doi": None, "publication_year": 2023,
        "cited_by_count": 0, "is_retracted": False, "open_access": {"is_oa": False},
        "primary_location": {"source": None},
        "primary_topic": {"subfield": {"id": "https://openalex.org/subfields/1702"}},
        "topics": [{"subfield": {"id": "https://openalex.org/subfields/1702"}}],
        "citation_normalized_percentile": None, "indexed_in": [],
        "authorships": [
            {"author": {"id": "https://openalex.org/A1", "orcid": None},
             "institutions": [{"id": "https://openalex.org/IPARENT",
                               "ror": "https://ror.org/x", "country_code": "UZ"}],
             "raw_affiliation_strings": []},
            {"author": {"id": "https://openalex.org/A2", "orcid": None},
             "institutions": [{"id": "https://openalex.org/IBRANCH",
                               "ror": "https://ror.org/y", "country_code": "UZ"}],
             "raw_affiliation_strings": []},
        ],
    }
    c._accumulate(m, paper, "IPARENT", set(), Counter(), set(), set(), {},
                  extra_ids={"IBRANCH"})
    assert m.p_top_org == 0, "a branch of oneself is not a partner organisation"


# ---------------------------------------------------------------------------
# Transparency (§42)
# ---------------------------------------------------------------------------

def test_the_group_describes_itself_for_publication():
    g = BranchGroup(parent_ror="tatu", parent_name="TATU",
                    branches={"a": 2023, "b": None},
                    branch_names={"a": "Samarqand filiali", "b": "Nukus filiali"})
    text = g.describe()
    assert "Samarqand filiali (yopilgan 2023)" in text
    assert "Nukus filiali" in text


# ---------------------------------------------------------------------------
# ROR's hierarchy is broader than this index
# ---------------------------------------------------------------------------

def gov(ror_id, name, **kw):
    r = rec(ror_id, name, **kw)
    return RorRecord(**{**r.__dict__, "types": ("government",)})


def test_a_ministry_does_not_become_the_parent_of_universities():
    """ROR links ministries to the universities they oversee.

    Following that link made a ministry a participant and rolled several
    universities' output into it — an organisation §14 b) does not admit.
    """
    groups, absorbed = build_groups([
        gov("ministry", "Ministry of Science and Higher Education"),
        rec("uni1", "Universitet 1", parents=["ministry"]),
        rec("uni2", "Universitet 2", parents=["ministry"]),
    ])
    parents = {g.parent_ror for g in groups}
    assert "ministry" not in parents or not groups[0].has_branches
    assert absorbed == {}, "no university is absorbed into a ministry"
    assert {"uni1", "uni2"} <= parents


def test_an_academy_of_sciences_does_not_absorb_its_institutes():
    groups, absorbed = build_groups([
        gov("academy", "Academy of Sciences"),
        gov("inst1", "Institute of Nuclear Physics", parents=["academy"]),
        gov("inst2", "Institute of Geography", parents=["academy"]),
    ])
    assert absorbed == {}


def test_a_genuine_university_branch_is_still_grouped():
    groups, absorbed = build_groups([
        rec("tatu", "TATU"),
        rec("samtuit", "TATU Samarqand filiali", parents=["tatu"]),
    ])
    assert absorbed == {"samtuit": "tatu"}


def test_a_non_education_branch_of_a_university_stays_out():
    """Conservative on purpose: a wrong merge is worse than a missed one."""
    groups, absorbed = build_groups([
        rec("uni", "Universitet"),
        gov("lab", "Ilmiy laboratoriya", parents=["uni"]),
    ])
    assert absorbed == {}


def test_ignored_relationships_are_recorded_not_silently_dropped():
    groups, _ = build_groups([
        gov("ministry", "Vazirlik"),
        rec("uni", "Universitet", parents=["ministry"]),
    ])
    assert any("relationship(s) ignored" in n for g in groups for n in g.notes)


# ---------------------------------------------------------------------------
# §14 vs §13: a renamed university is not a closed one
# ---------------------------------------------------------------------------

def rec_s(ror_id, name, *, successors=(), predecessors=(), status="active",
          country="UZ"):
    return RorRecord(ror_id=ror_id, name=name, country_code=country,
                     types=("education",), domains=(f"{ror_id}.uz",),
                     status=status, successors=tuple(successors),
                     predecessors=tuple(predecessors))


def test_a_superseded_record_is_rolled_into_its_successor():
    """ROR marks a renamed university inactive; §14 would then delete it.

    The zero cycle found eight such records among 168 — Ferghana Polytechnical
    Institute, Tashkent Medical Academy and others. All eight are operating
    universities that were renamed, and all their 2021-2025 output would have
    vanished from the index.
    """
    groups, absorbed = build_groups([
        rec_s("old", "Ferghana Polytechnical Institute", status="inactive",
              successors=["new"]),
        rec_s("new", "Fergana State Technical University"),
    ])
    assert absorbed == {"old": "new"}
    assert groups[0].parent_ror == "new"
    assert groups[0].kinds["old"] == "avvalgi nom"


def test_the_successor_link_is_honoured_from_either_side():
    groups, absorbed = build_groups([
        rec_s("old", "Eski nom", status="inactive"),
        rec_s("new", "Yangi nom", predecessors=["old"]),
    ])
    assert absorbed == {"old": "new"}


def test_a_former_name_carries_no_cut_off_year():
    """A branch that closed in 2023 stopped producing. A university that
    changed its name in 2023 did not."""
    groups, _ = build_groups([
        rec_s("old", "Eski nom", status="inactive", successors=["new"]),
        rec_s("new", "Yangi nom"),
    ])
    assert groups[0].cutoff("old") is None
    assert not any("no closure year" in n for n in groups[0].notes), (
        "an inactive predecessor is not an undeclared closure"
    )


def test_two_universities_merged_into_one_both_land_there():
    """Taraz State Pedagogical and M. Kh Dulati Taraz State both point at
    Dulaty University."""
    groups, absorbed = build_groups([
        rec_s("a", "Taraz State Pedagogical", status="inactive", successors=["d"]),
        rec_s("b", "M. Kh Dulati Taraz State", status="inactive", successors=["d"]),
        rec_s("d", "Dulaty University"),
    ])
    assert len(groups) == 1
    assert absorbed == {"a": "d", "b": "d"}
    assert set(groups[0].branches) == {"a", "b"}


def test_a_successor_outside_the_index_leaves_the_record_standing():
    """Rolling it into an organisation we do not measure would delete it."""
    groups, absorbed = build_groups(
        [rec_s("old", "Eski", status="inactive", successors=["foreign"])],
        countries=["UZ"],
    )
    assert absorbed == {}
    assert [g.parent_ror for g in groups] == ["old"]


def test_branches_and_former_names_are_reported_apart():
    """A university needs to know whether we merged its branch or its history."""
    groups, _ = build_groups([
        rec("uni", "Universitet"),
        rec("br", "Filial", parents=["uni"]),
        rec_s("old", "Eski nom", status="inactive", successors=["uni"]),
    ])
    described = groups[0].describe()
    assert "filial" in described and "avvalgi nom" in described
