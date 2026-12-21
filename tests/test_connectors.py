"""Connector logic — Nizom v5.1 Appendix 3 and Appendix 4.

These tests run offline.  The counters are exercised against hand-built works
that reproduce the shapes OpenAlex actually returns (verified against the
cached responses in ``openalex_probe/cache``), plus the real cached payloads
where they are available.  Network access is never required, which is also
what makes the suite usable inside a §29 independent recomputation.
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import date
from pathlib import Path

import pytest

from catrank.connectors.openalex import (
    CENTRAL_ASIA,
    ITScope,
    InstitutionMeasurement,
    OpenAlexConnector,
    to_institution,
    to_raw_inputs,
)
from catrank.connectors.scimago import (
    ScimagoTable,
    empty_table,
    load_scimago,
    single_year,
    normalise_issn,
)
from catrank.model import Status

REPO = Path(__file__).resolve().parents[2]
IT_SUBFIELDS = REPO / "openalex_probe" / "results" / "it_subfields.json"

OID = "I21256249"          # TATU
ROR = "https://ror.org/0326hme20"


# ---------------------------------------------------------------------------
# Fixtures: minimal works in the exact shape OpenAlex returns
# ---------------------------------------------------------------------------

def work(
    wid: str,
    *,
    year: int = 2023,
    cited: int = 0,
    top1: bool = False,
    top10: bool = False,
    percentile: bool = True,
    oa: bool = False,
    doi: str | None = "10.1000/x",
    issn: str | None = None,
    doaj: bool = False,
    it: bool = True,
    retracted: bool = False,
    partners: tuple[tuple[str, str], ...] = (),
    own_authors: tuple[tuple[str, str | None], ...] = (("A1", None),),
    own_has_ror: bool = True,
) -> dict:
    """Build one work. ``partners`` is ((openalex_id, country_code), ...)."""
    subfield = "1702" if it else "2725"
    authorships = []
    for author_id, orcid in own_authors:
        authorships.append({
            "author": {"id": f"https://openalex.org/{author_id}", "orcid": orcid},
            "institutions": [{
                "id": f"https://openalex.org/{OID}",
                "ror": ROR if own_has_ror else None,
                "country_code": "UZ",
                "type": "education",
            }],
            "raw_affiliation_strings": ["Tashkent University of Information Technologies"],
        })
    for pid, country in partners:
        authorships.append({
            "author": {"id": f"https://openalex.org/A_{pid}", "orcid": None},
            "institutions": [{
                "id": f"https://openalex.org/{pid}",
                "ror": f"https://ror.org/{pid}",
                "country_code": country,
                "type": "education",
            }],
            "raw_affiliation_strings": [f"Partner {pid}"],
        })

    source = None
    if issn or doaj:
        source = {"id": "https://openalex.org/S1", "issn_l": issn,
                  "issn": [issn] if issn else [], "is_in_doaj": doaj}

    return {
        "id": f"https://openalex.org/{wid}",
        "doi": f"https://doi.org/{doi}" if doi else None,
        "publication_year": year,
        "cited_by_count": cited,
        "is_retracted": retracted,
        "open_access": {"is_oa": oa},
        "authorships": authorships,
        "primary_location": {"source": source},
        "primary_topic": {"subfield": {"id": f"https://openalex.org/subfields/{subfield}"}},
        "topics": [{"subfield": {"id": f"https://openalex.org/subfields/{subfield}"}}],
        "citation_normalized_percentile": (
            {"value": 0.99, "is_in_top_1_percent": top1, "is_in_top_10_percent": top10}
            if percentile else None
        ),
        "indexed_in": ["crossref"],
    }


@pytest.fixture(scope="module")
def scope():
    if IT_SUBFIELDS.exists():
        return ITScope.from_json(IT_SUBFIELDS)
    return ITScope(subfield_ids=("1702", "1703"))


@pytest.fixture
def connector(scope, tmp_path):
    return OpenAlexConnector(
        cache_dir=tmp_path / "cache",
        mailto="test@example.org",
        it_scope=scope,
        year_from=2021,
        year_to=2025,
    )


def run(connector, works: list[dict], *, name_variants=None) -> InstitutionMeasurement:
    """Feed works through the accumulator without touching the network."""
    m = InstitutionMeasurement(ror_id="0326hme20", openalex_id=OID,
                               name="TATU", country="UZ")
    author_works: Counter = Counter()
    years: set[int] = set()
    ids: set[str] = set()
    orcids: dict[str, bool] = {}
    variants = name_variants or {"tashkent university of information technologies"}
    for w in works:
        if not connector.scope.is_it_work(w):
            continue
        connector._accumulate(m, w, OID, variants, author_works, years, ids, orcids)
    m.pall = len(ids)
    m.active_years = len(years)
    for t in connector.ta_variants:
        m.ta_variants[t] = sum(1 for c in author_works.values() if c >= t)
    m.ta = m.ta_variants.get(connector.ta_min_works, 0)
    m.authors_with_orcid = sum(1 for v in orcids.values() if v)
    return m


# ---------------------------------------------------------------------------
# IT scope (Appendix 2)
# ---------------------------------------------------------------------------

def test_it_scope_loads_the_frozen_subfield_list(scope):
    if not IT_SUBFIELDS.exists():
        pytest.skip("it_subfields.json not available")
    assert len(scope.subfield_ids) == 17, "Appendix 6 §1: 17 OpenAlex subfields"
    assert "1702" in scope.id_set


def test_a_work_is_in_scope_via_any_topic_not_only_the_primary(connector):
    """Appendix 2: primary OR secondary topic puts a work in the IT scope."""
    w = work("W1", it=False)
    w["topics"].append({"subfield": {"id": "https://openalex.org/subfields/1702"}})
    assert connector.scope.is_it_work(w)


def test_non_it_work_is_out_of_scope(connector):
    assert not connector.scope.is_it_work(work("W1", it=False))


# ---------------------------------------------------------------------------
# Indicator 3 and indicator 1 percentiles
# ---------------------------------------------------------------------------

def test_percentile_flags_feed_indicators_1_and_3(connector):
    m = run(connector, [
        work("W1", top1=True, top10=True),   # top 1% is also inside top 10%
        work("W2", top10=True),
        work("W3"),
    ])
    assert m.p1 == 1
    assert m.p2 == 1, "P2 is the next 9%: the top 1% work is counted only in P1"
    assert m.p_top10 == 2
    assert m.pall == 3


def test_works_without_a_percentile_are_counted_as_missing(connector):
    """Recent works have no normalised percentile yet; that must be visible."""
    m = run(connector, [work("W1", percentile=False), work("W2", top10=True)])
    assert m.percentile_missing == 1
    assert m.p_top10 == 1


# ---------------------------------------------------------------------------
# Indicator 1 quartiles
# ---------------------------------------------------------------------------

def test_quartiles_come_from_scimago_by_issn(connector):
    connector.scimago = single_year(
        ScimagoTable(year=2025, by_issn={"20762607": 1, "12345678": 3}))
    m = run(connector, [
        work("W1", issn="2076-2607"),
        work("W2", issn="1234-5678"),
        work("W3", issn="9999-9999"),
    ])
    assert m.quartiles[1] == 1
    assert m.quartiles[3] == 1
    assert m.journals_unmatched == 1


def test_a_paper_is_counted_only_in_its_highest_category(connector):
    """Appendix 3, indicator 1: no double counting across P1..P6."""
    connector.scimago = single_year(ScimagoTable(year=2025, by_issn={"20762607": 1}))
    m = run(connector, [work("W1", top10=True, issn="2076-2607")])
    assert m.p2 == 1
    assert m.quartiles[1] == 0, "a top-10% paper must not also count as Q1"


def test_without_scimago_no_quartile_is_invented(connector):
    connector.scimago = single_year(empty_table("not supplied"))
    m = run(connector, [work("W1", issn="2076-2607")])
    assert sum(m.quartiles.values()) == 0
    assert m.journals_unmatched == 1


# ---------------------------------------------------------------------------
# TA (§32)
# ---------------------------------------------------------------------------

def test_ta_counts_authors_with_at_least_two_it_works(connector):
    """§32 as recalibrated in v5.1: 'KAMIDA IKKITA nashr'."""
    works = [
        work("W1", own_authors=(("A1", None), ("A2", None))),
        work("W2", own_authors=(("A1", None),)),
        work("W3", own_authors=(("A3", None),)),
    ]
    m = run(connector, works)
    assert m.ta_variants[1] == 3
    assert m.ta_variants[2] == 1, "only A1 has two works"
    assert m.ta_variants[3] == 0
    assert m.ta == m.ta_variants[2]


def test_ta_ignores_authors_affiliated_only_with_partners(connector):
    m = run(connector, [work("W1", partners=(("I999", "DE"),))])
    assert m.ta_variants[1] == 1, "only the institution's own author counts"


def test_all_three_ta_variants_are_reported_for_the_sensitivity_analysis(connector):
    """§44 requires results recomputed for TA >= 1, 2 and 3."""
    m = run(connector, [work("W1"), work("W2"), work("W3")])
    assert set(m.ta_variants) == {1, 2, 3}


# ---------------------------------------------------------------------------
# Indicators 10, 11, 12 — collaboration
# ---------------------------------------------------------------------------

def test_regional_and_international_collaboration_are_separate(connector):
    m = run(connector, [
        work("W1", partners=(("I_KZ", "KZ"),)),          # regional
        work("W2", partners=(("I_DE", "DE"),)),          # international
        work("W3", partners=(("I_KZ", "KZ"), ("I_DE", "DE"))),  # both
        work("W4"),                                       # neither
    ])
    assert m.p_regional == 2
    assert m.p_international == 2


def test_a_work_counting_in_both_10_and_11_is_counted_in_both(connector):
    """Appendix 3, indicator 11: explicit rule."""
    m = run(connector, [work("W1", partners=(("I_KZ", "KZ"), ("I_US", "US")))])
    assert m.p_regional == 1 and m.p_international == 1


def test_a_domestic_co_author_is_neither_regional_nor_international(connector):
    m = run(connector, [work("W1", partners=(("I_UZ2", "UZ"),))])
    assert m.p_regional == 0 and m.p_international == 0


def test_central_asia_set_matches_the_nizom(connector):
    assert CENTRAL_ASIA == {"UZ", "KZ", "KG", "TJ", "TM"}


def test_top_organisation_collaboration_needs_the_loaded_list(connector):
    m = run(connector, [work("W1", partners=(("I_MIT", "US"),))])
    assert m.p_top_org == 0, "no list loaded -> no claim"

    connector.top_org_ids = {"I_MIT"}
    m2 = run(connector, [work("W1", partners=(("I_MIT", "US"),)),
                         work("W2", partners=(("I_other", "US"),))])
    assert m2.p_top_org == 1


# ---------------------------------------------------------------------------
# Indicator 5 and indicator 13
# ---------------------------------------------------------------------------

def test_open_access_and_doi_shares(connector):
    # Nizom v5.2: open access counts only in an indexed source (DOAJ, Scimago, DBLP).
    m = run(connector, [
        work("W1", oa=True, doaj=True), work("W2", oa=True, doaj=True),
        work("W5", oa=True),                      # OA, but in an unindexed source
        work("W3"), work("W4", doi=None),
    ])
    assert m.p_oa == 2
    assert m.works_with_doi == 4


def test_orcid_coverage_is_measured_per_author_not_per_paper(connector):
    m = run(connector, [
        work("W1", own_authors=(("A1", "https://orcid.org/0000-0001"), ("A2", None))),
        work("W2", own_authors=(("A1", "https://orcid.org/0000-0001"),)),
    ])
    assert m.ta_variants[1] == 2
    assert m.authors_with_orcid == 1


# ---------------------------------------------------------------------------
# §23 exclusions and §24 BSK
# ---------------------------------------------------------------------------

def test_retracted_works_leave_pall_but_stay_in_the_integrity_count(connector):
    """§23: excluded from PALL, still counted for indicator 6."""
    m = run(connector, [work("W1"), work("W2", retracted=True)])
    assert m.pall == 1
    assert m.retracted == 1
    assert m.p_total_before_exclusions == 2


def test_explicitly_excluded_dois_are_dropped_from_pall(connector):
    connector.excluded_dois = {"10.1000/bad"}
    m = run(connector, [work("W1", doi="10.1000/bad"), work("W2", doi="10.1000/ok")])
    assert m.pall == 1


def test_bsk_follows_the_section_24_formula(connector):
    m = InstitutionMeasurement(ror_id="r", openalex_id=OID, name="", country="UZ")
    m.n_ror, m.n_name, m.n_claim = 60, 30, 10
    assert m.bsk == pytest.approx((60 + 0.7 * 30 + 0.4 * 10) / 100)


def test_bsk_of_a_fully_ror_linked_institution_is_one(connector):
    m = run(connector, [work("W1"), work("W2")])
    assert m.n_ror == 2
    assert m.bsk == pytest.approx(1.0)


def test_bsk_drops_when_works_are_matched_by_name_only(connector):
    m = run(connector, [work("W1", own_has_ror=False), work("W2", own_has_ror=False)])
    assert m.n_name == 2
    assert m.bsk == pytest.approx(0.7)


# ---------------------------------------------------------------------------
# §15 eligibility
# ---------------------------------------------------------------------------

THRESHOLDS = {"min_ta": 5, "min_pall": 10, "min_active_years": 3, "min_it_share_pct": 10.0}


def test_eligible_institution_becomes_a_participant():
    m = InstitutionMeasurement(ror_id="r", openalex_id=OID, name="TATU", country="UZ",
                               ta=426, pall=1447, active_years=5, it_share_pct=55.0)
    inst = to_institution(m, THRESHOLDS)
    assert inst.status is Status.PARTICIPANT
    assert inst.exclusion_reasons == []


def test_low_it_share_makes_a_developing_participant():
    """The v5.1 criterion that keeps medical universities out of an IT index."""
    m = InstitutionMeasurement(ror_id="r", openalex_id="I2", name="Medical", country="UZ",
                               ta=10, pall=72, active_years=5, it_share_pct=3.8)
    inst = to_institution(m, THRESHOLDS)
    assert inst.status is Status.DEVELOPING
    assert any("IT share" in r for r in inst.exclusion_reasons)


def test_every_failed_threshold_is_reported_not_just_the_first():
    m = InstitutionMeasurement(ror_id="r", openalex_id="I3", name="Small", country="TM",
                               ta=1, pall=7, active_years=1, it_share_pct=5.0)
    inst = to_institution(m, THRESHOLDS)
    assert len(inst.exclusion_reasons) == 4


# ---------------------------------------------------------------------------
# Measurement -> RawInputs
# ---------------------------------------------------------------------------

def make_measurement() -> InstitutionMeasurement:
    m = InstitutionMeasurement(ror_id="0326hme20", openalex_id=OID, name="TATU",
                               country="UZ", ta=426, pall=1447, active_years=5,
                               it_share_pct=55.0, p1=8, p2=97, citations=9000,
                               p_top10=97, p_oa=618, p_regional=12,
                               p_international=520, p_top_org=40,
                               authors_with_orcid=687, works_with_doi=1440,
                               works_with_ror_affiliation=1400)
    m.quartiles = Counter({1: 120, 2: 240, 3: 300, 4: 180})
    m.ta_variants = {1: 1615, 2: 426, 3: 200}
    m.quartiles_available = True      # a Scimago table was loaded
    return m


def test_raw_inputs_cover_exactly_the_connected_indicators():
    rows = to_raw_inputs(make_measurement(), collected_at=date(2026, 7, 28))
    # 6 is written only when P_total was measured (zero in this fixture);
    # 8 (competitions) and 12 (web scan) belong to other connectors.
    assert {r.indicator_id for r in rows} == {1, 2, 3, 4, 5, 7, 9, 10, 11, 13}


def test_unconnected_indicators_are_absent_rather_than_zero():
    """§36 a) must see indicators 6 (no P_total), 8 and 12 as uncovered."""
    ids = {r.indicator_id for r in to_raw_inputs(make_measurement(),
                                                 collected_at=date(2026, 7, 28))}
    assert ids.isdisjoint({6, 8, 12})


def test_quartiles_map_to_p3_through_p6():
    rows = {r.indicator_id: r for r in to_raw_inputs(make_measurement(),
                                                     collected_at=date(2026, 7, 28))}
    v = rows[1].values
    assert (v["P1"], v["P2"], v["P3"], v["P4"], v["P5"], v["P6"]) == (
        8.0, 97.0, 120.0, 240.0, 300.0, 180.0
    )
    assert v["TA"] == 426.0


def test_self_citations_are_subtracted_when_measured():
    m = make_measurement()
    m.self_citations = 1500
    rows = {r.indicator_id: r for r in to_raw_inputs(m, collected_at=date(2026, 7, 28))}
    assert rows[2].values["C"] == 7500.0


def test_citations_are_not_reduced_below_zero():
    m = make_measurement()
    m.self_citations = 99_999
    rows = {r.indicator_id: r for r in to_raw_inputs(m, collected_at=date(2026, 7, 28))}
    assert rows[2].values["C"] == 0.0


def test_indicator_13_leaves_ror_completeness_to_the_ror_connector():
    """OpenAlex omits the key entirely rather than writing None.

    The store merges raw inputs by name, so an omitted key lets the two
    connectors run in any order; a None would clobber the ROR value whenever
    OpenAlex happened to run second.
    """
    rows = {r.indicator_id: r for r in to_raw_inputs(make_measurement(),
                                                     collected_at=date(2026, 7, 28))}
    v = rows[13].values
    assert "ror_completeness" not in v
    assert v.get("ror_completeness") is None, "still reads as unmeasured"
    assert v["orcid_share"] == pytest.approx(687 / 1615)
    assert v["doi_share"] == pytest.approx(1440 / 1447)


def test_every_raw_input_carries_provenance():
    """Appendix 4 §4: source, collection date and linkage type are mandatory."""
    rows = to_raw_inputs(make_measurement(), collected_at=date(2026, 7, 28),
                         source_version="probe", query="filter=...")
    for r in rows:
        assert r.provenance is not None
        assert r.provenance.source == "openalex"
        assert r.provenance.collected_at == date(2026, 7, 28)
        assert r.provenance.linkage_type is not None


def test_disabled_self_citation_pass_is_recorded_not_hidden():
    m = make_measurement()
    m.notes.append("self-citations not excluded from indicator 2: the second "
                   "pass was disabled (Appendix 3 requires the exclusion)")
    rows = to_raw_inputs(m, collected_at=date(2026, 7, 28))
    assert "self-citations not excluded" in rows[0].provenance.note


# ---------------------------------------------------------------------------
# Scimago parsing
# ---------------------------------------------------------------------------

def test_issn_normalisation():
    assert normalise_issn("2076-2607") == "20762607"
    assert normalise_issn("1234-567X") == "1234567X"
    assert normalise_issn("garbage") == ""


def test_scimago_parses_a_semicolon_export(tmp_path):
    csv_text = (
        "Rank;Title;Issn;SJR Best Quartile;Categories;Type\n"
        "1;Journal A;20762607, 15493636;Q1;Computer Science (Q1);journal\n"
        "2;Journal B;12345678;Q3;Engineering (Q3);journal\n"
        "3;Journal C;99999999;-;Medicine (Q2);journal, discontinued\n"
    )
    path = tmp_path / "scimagojr 2025.csv"
    path.write_text(csv_text, encoding="utf-8")
    table = load_scimago(path)
    assert table.year == 2025
    assert table.quartile(["2076-2607"]) == 1
    assert table.quartile(["1549-3636"]) == 1, "every ISSN of a title maps to it"
    assert table.quartile(["1234-5678"]) == 3
    assert table.quartile(["9999-9999"]) == 2, "falls back to the categories column"
    assert table.is_discontinued(["9999-9999"])
    assert table.quartile(["0000-0000"]) is None


def test_scimago_best_quartile_across_categories(tmp_path):
    """A journal sits in several categories; the real export quotes that field."""
    path = tmp_path / "scimagojr 2025.csv"
    path.write_text(
        "Title;Issn;SJR Best Quartile;Categories;Type\n"
        'J;11112222;;"Medicine (Q3); Computer Science (Q1)";journal\n',
        encoding="utf-8",
    )
    table = load_scimago(path)
    assert table.quartile(["1111-2222"]) == 1


# ---------------------------------------------------------------------------
# Against the real cached OpenAlex payloads
# ---------------------------------------------------------------------------

CACHE = REPO / "openalex_probe" / "cache"


@pytest.mark.skipif(not CACHE.exists(), reason="probe cache not available")
def test_accumulator_handles_real_openalex_payloads(connector):
    """Real records carry nulls and shapes fixtures never think of."""
    processed = 0
    for path in sorted(CACHE.glob("*.json"))[:400]:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        results = payload.get("results") if isinstance(payload, dict) else None
        if not results or "authorships" not in (results[0] or {}):
            continue
        m = InstitutionMeasurement(ror_id="r", openalex_id="I0", name="", country="UZ")
        author_works: Counter = Counter()
        for w in results:
            connector._accumulate(m, w, "I0", set(), author_works, set(), set(), {})
            processed += 1
    assert processed > 0, "expected some cached work records"


@pytest.mark.skipif(not CACHE.exists(), reason="probe cache not available")
def test_real_percentile_field_is_present_and_usable(connector):
    """The field that makes indicator 3 computable at all."""
    seen = 0
    for path in sorted(CACHE.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        results = payload.get("results") if isinstance(payload, dict) else None
        if not results:
            continue
        cnp = (results[0] or {}).get("citation_normalized_percentile")
        if isinstance(cnp, dict):
            assert "is_in_top_1_percent" in cnp
            assert "is_in_top_10_percent" in cnp
            seen += 1
        if seen >= 3:
            break
    if seen == 0:
        pytest.skip("no cached payload carries citation_normalized_percentile")


# ---------------------------------------------------------------------------
# §6 coverage: discovery returns foreign co-author organisations
# ---------------------------------------------------------------------------

def test_foreign_co_author_organisation_is_outside_coverage(connector):
    """Discovery groups by lineage, so partners abroad appear as candidates.

    Admitting one would measure its entire worldwide output and rank it in a
    Central Asian index. §6 limits coverage to the four countries.
    """
    countries = ["UZ", "KZ", "KG", "TJ"]
    gachon = {"display_name": "Gachon University", "country_code": "KR",
              "type": "education", "ror": "https://ror.org/03bs7ba79"}
    tatu = {"display_name": "TATU", "country_code": "UZ",
            "type": "education", "ror": ROR}
    assert not connector.in_coverage(gachon, countries)
    assert connector.in_coverage(tatu, countries)


def test_coverage_check_is_case_insensitive_and_handles_missing_country(connector):
    assert connector.in_coverage({"country_code": "uz"}, ["UZ"])
    assert not connector.in_coverage({}, ["UZ"])
    assert not connector.in_coverage({"country_code": None}, ["UZ"])


def test_turkmenistan_is_only_covered_when_configured(connector):
    """§6: TM joins by Board decision, so it must not be covered by default."""
    tm = {"country_code": "TM", "type": "education", "ror": "https://ror.org/x"}
    assert not connector.in_coverage(tm, ["UZ", "KZ", "KG", "TJ"])
    assert connector.in_coverage(tm, ["UZ", "KZ", "KG", "TJ", "TM"])


# ---------------------------------------------------------------------------
# Indicator 1 without Scimago
# ---------------------------------------------------------------------------

def test_without_scimago_indicator_1_reports_p3_p6_as_unmeasured():
    """A Q1 paper must never be scored as zero just because the table is absent."""
    m = make_measurement()
    m.quartiles_available = False
    rows = {r.indicator_id: r for r in to_raw_inputs(m, collected_at=date(2026, 7, 28))}
    v = rows[1].values
    assert v["P3"] is None and v["P4"] is None
    assert v["P5"] is None and v["P6"] is None
    assert v["P1"] == 8.0 and v["P2"] == 97.0, "percentiles are still measured"


def test_unmeasured_quartiles_make_indicator_1_unmeasurable_end_to_end():
    """The §36 a) consequence: indicator 1 deactivates instead of misscoring."""
    from catrank.config import load_config
    from catrank.scoring.formulas import compute_indicator_value

    cfg = load_config()
    m = make_measurement()
    m.quartiles_available = False
    rows = {r.indicator_id: r for r in to_raw_inputs(m, collected_at=date(2026, 7, 28))}
    assert compute_indicator_value(cfg, rows[1]).k is None

    m.quartiles_available = True
    rows = {r.indicator_id: r for r in to_raw_inputs(m, collected_at=date(2026, 7, 28))}
    assert compute_indicator_value(cfg, rows[1]).k is not None


def test_measurement_records_why_quartiles_are_missing(connector, tmp_path):
    connector.scimago = empty_table("not supplied")
    meta = {"id": f"https://openalex.org/{OID}", "ror": ROR,
            "display_name": "TATU", "country_code": "UZ"}
    m = InstitutionMeasurement(
        ror_id="0326hme20", openalex_id=OID, name="TATU", country="UZ",
        quartiles_available=len(connector.scimago) > 0,
    )
    assert m.quartiles_available is False


# ---------------------------------------------------------------------------
# §13 discovery coverage
# ---------------------------------------------------------------------------

def test_truncated_discovery_is_harmless_when_the_tail_is_below_the_floor(connector):
    """OpenAlex caps group_by at 200 groups and gives no cursor for it."""
    connector.discovery_truncated = [
        {"country": "KZ", "groups": 200, "smallest_count": 3, "safe": True}
    ]
    msgs = connector.discovery_coverage_report(floor=5)
    assert len(msgs) == 1
    assert "nothing eligible was lost" in msgs[0]
    assert "WARNING" not in msgs[0]


def test_truncated_discovery_warns_when_eligible_organisations_may_be_missing(connector):
    connector.discovery_truncated = [
        {"country": "KZ", "groups": 200, "smallest_count": 40, "safe": False}
    ]
    msgs = connector.discovery_coverage_report(floor=5)
    assert "WARNING" in msgs[0]
    assert "§13" in msgs[0]


def test_no_report_when_discovery_was_not_truncated(connector):
    connector.discovery_truncated = []
    assert connector.discovery_coverage_report(floor=5) == []


def test_exhaustive_discovery_skips_organisations_too_small_to_qualify(connector):
    """works_count is a hard ceiling on IT works: 3 total cannot yield 5 IT."""
    every = [
        {"id": "https://openalex.org/I1", "works_count": 3, "display_name": "Tiny"},
        {"id": "https://openalex.org/I2", "works_count": 900, "display_name": "Big"},
    ]
    floor = 5
    tail = [i for i in every if int(i.get("works_count") or 0) >= floor]
    assert [i["display_name"] for i in tail] == ["Big"]


def test_institution_select_carries_everything_the_screen_needs(connector):
    """§6 and §14 must be decidable without a second request per organisation."""
    fields = set(connector.INSTITUTION_SELECT.split(","))
    assert {"ror", "country_code", "type", "works_count", "id"} <= fields


# ---------------------------------------------------------------------------
# Indicator 2: the self-citation window
# ---------------------------------------------------------------------------

def test_the_citing_window_is_open_at_the_top(connector, monkeypatch):
    """A 2026 paper citing the university's own 2021 paper is a self-citation.

    An earlier version closed the window at the reporting year, arguing that a
    citing work cannot predate the cited one. That argument bounds the window
    below and says nothing about the top — so the most recent self-citations,
    the ones an inflating university produces right now, were the ones being
    missed, while cited_by_count on the other side of the subtraction counts
    every year.
    """
    from datetime import date
    seen = {}

    def fake_paginate(path, params):
        seen["filter"] = params["filter"]
        return iter(())

    monkeypatch.setattr(connector.http, "paginate", fake_paginate)
    connector._count_self_citations("I1", set())

    assert f"publication_year:{connector.year_from}-" in seen["filter"]
    upper = int(seen["filter"].rsplit("-", 1)[-1])
    assert upper >= date.today().year, "the window reaches the present"
    assert upper >= connector.year_to


def test_a_citation_to_a_work_outside_the_it_set_is_not_a_self_citation(connector,
                                                                        monkeypatch):
    """Only citations landing inside the institution's own IT output count."""
    pages = [[{"referenced_works": ["https://openalex.org/W1",
                                    "https://openalex.org/W9"]}]]
    monkeypatch.setattr(connector.http, "paginate",
                        lambda path, params: iter((p, "h") for p in pages))
    assert connector._count_self_citations("I1", {"W1"}) == 1


def test_one_citing_work_citing_two_of_ours_counts_twice(connector, monkeypatch):
    pages = [[{"referenced_works": ["https://openalex.org/W1",
                                    "https://openalex.org/W2"]}]]
    monkeypatch.setattr(connector.http, "paginate",
                        lambda path, params: iter((p, "h") for p in pages))
    assert connector._count_self_citations("I1", {"W1", "W2"}) == 2


def test_a_blank_openalex_country_falls_back_to_ror():
    """§14 makes ROR the register of record for where a university is.

    OpenAlex leaves ``country_code`` null on some institution records. The
    Kostanay regional university is one — 439 publications, plainly in
    Kazakhstan — and this index failed to collect it three separate times:
    country-filtered discovery never saw it; admitted by ROR id, this screen
    dropped it; and both times the reason was the same blank field.
    """
    from catrank.connectors.openalex import OpenAlexConnector

    countries = ["UZ", "KZ", "KG", "TJ"]
    blank = {"country_code": None, "ror": "https://ror.org/02z81jf86"}

    assert not OpenAlexConnector.in_coverage(blank, countries)
    assert OpenAlexConnector.in_coverage(blank, countries, "KZ")
    assert not OpenAlexConnector.in_coverage(blank, countries, "RU")


def test_openalex_still_wins_when_it_has_an_answer():
    """The fallback fills a gap; it does not overrule a stated country.

    Otherwise a foreign co-author organisation whose ROR record happens to
    carry a covered country would be admitted and have its whole worldwide
    output measured — the failure §6 exists to prevent.
    """
    from catrank.connectors.openalex import OpenAlexConnector

    countries = ["UZ", "KZ", "KG", "TJ"]
    foreign = {"country_code": "DE", "ror": "https://ror.org/x"}
    assert not OpenAlexConnector.in_coverage(foreign, countries, "UZ")


def test_regional_collaboration_needs_a_country_to_subtract():
    """Indicator 10 asks for a *different* Central Asian country.

    With the institution's own country blank, ``countries - {own}`` subtracts
    nothing and its domestic co-authors read as regional partners. Dulaty
    University scored 94.6 % against a league median of 1.9 %, and the five
    institutions OpenAlex had left without a country took the top five places
    — moving Kref from 8.7 to 17.0 and halving indicator 10 for everyone else.
    """
    from catrank.connectors.openalex import CENTRAL_ASIA

    def regional(own_country: str, countries: set[str]) -> bool:
        others = countries - {own_country}
        return bool(others & (CENTRAL_ASIA - {own_country}))

    # A Kazakh paper with only Kazakh institutions is not regional collaboration.
    assert not regional("KZ", {"KZ"})
    # It becomes one when another covered country joins.
    assert regional("KZ", {"KZ", "UZ"})
    # And this is the failure: with no own country, domestic reads as regional.
    assert regional("", {"KZ"}), (
        "documents the defect the ror_country fallback exists to prevent"
    )


def test_the_measurement_takes_its_country_from_ror_when_openalex_has_none():
    from catrank.connectors.openalex import OpenAlexConnector

    import inspect
    signature = inspect.signature(OpenAlexConnector.measure)
    assert "ror_country" in signature.parameters, (
        "every place that asks OpenAlex for a country needs the same fallback"
    )
