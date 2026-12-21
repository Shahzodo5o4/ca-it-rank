"""ROR connector — Nizom v5.1 §14, §21 and Appendix 3 indicator 14.

Offline: the parser and the rules are exercised against the exact payload
shapes the ROR API returns, in both the v2 and v1 forms.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest as _pytest

import pytest

from catrank.config import load_config
from catrank.connectors.ror import (
    COMPLETENESS_ELEMENTS,
    RorRecord,
    apply_to_institution,
    eligibility_failures,
    parse_record,
    registry_rows,
    to_raw_inputs,
)
from catrank.model import Institution, Status

COUNTRIES = ["UZ", "KZ", "KG", "TJ"]


def v2_payload(
    *,
    variants: bool = True,
    domain: bool = True,
    types: bool = True,
    geography: bool = True,
    status: str = "active",
    country: str = "UZ",
) -> dict:
    names = [{"value": "Tashkent University of Information Technologies",
              "types": ["ror_display", "label"]}]
    if variants:
        names += [
            {"value": "TATU", "types": ["acronym"]},
            {"value": "Toshkent axborot texnologiyalari universiteti",
             "types": ["label"]},
        ]
    location = {"geonames_details": {"country_code": country,
                                     "country_name": "Uzbekistan"}}
    if geography:
        location["geonames_details"].update({"lat": 41.31, "lng": 69.28,
                                             "name": "Tashkent"})
    return {
        "id": "https://ror.org/0326hme20",
        "names": names,
        "locations": [location],
        "types": ["education"] if types else [],
        "domains": ["tuit.uz"] if domain else [],
        "status": status,
        "established": 1955,
    }


def v1_payload() -> dict:
    return {
        "id": "https://ror.org/0326hme20",
        "name": "Tashkent University of Information Technologies",
        "aliases": ["Toshkent axborot texnologiyalari universiteti"],
        "acronyms": ["TATU"],
        "labels": [{"label": "Ташкентский университет информационных технологий",
                    "iso639": "ru"}],
        "types": ["Education"],
        "links": ["https://tuit.uz"],
        "country": {"country_code": "UZ", "country_name": "Uzbekistan"},
        "addresses": [{"city": "Tashkent", "lat": 41.31, "lng": 69.28}],
        "status": "active",
    }


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------

def test_v2_record_is_parsed():
    r = parse_record(v2_payload())
    assert r.ror_id == "0326hme20"
    assert r.name == "Tashkent University of Information Technologies"
    assert r.country_code == "UZ"
    assert r.is_education
    assert r.primary_domain == "tuit.uz"
    assert "TATU" in r.name_variants


def test_v1_record_is_parsed_the_same_way():
    r = parse_record(v1_payload())
    assert r.ror_id == "0326hme20"
    assert r.country_code == "UZ"
    assert r.is_education
    assert "TATU" in r.name_variants
    assert r.has_geography


def test_display_name_is_not_repeated_among_the_variants():
    r = parse_record(v2_payload())
    assert r.name not in r.name_variants


def test_website_link_is_used_when_domains_is_empty():
    payload = v2_payload(domain=False)
    payload["links"] = [{"type": "website", "value": "tuit.uz"}]
    assert parse_record(payload).primary_domain == "tuit.uz"


# ---------------------------------------------------------------------------
# Indicator 14 completeness
# ---------------------------------------------------------------------------

def test_a_complete_record_scores_the_full_criterion():
    fraction, present = parse_record(v2_payload()).completeness()
    assert fraction == 1.0
    assert all(present.values())
    assert set(present) == set(COMPLETENESS_ELEMENTS)


@pytest.mark.parametrize("missing,kwargs", [
    ("name_variants", {"variants": False}),
    ("domain", {"domain": False}),
    ("organisation_type", {"types": False}),
])
def test_each_missing_element_costs_a_quarter(missing, kwargs):
    fraction, present = parse_record(v2_payload(**kwargs)).completeness()
    assert fraction == pytest.approx(0.75)
    assert present[missing] is False


def test_completeness_is_proportional_not_pass_fail():
    """Appendix 3: 25 points 'to'liqlik ulushiga mutanosib'."""
    fraction, _ = parse_record(
        v2_payload(variants=False, domain=False)
    ).completeness()
    assert fraction == pytest.approx(0.5)


def test_completeness_feeds_indicator_13_as_a_fraction():
    cfg = load_config()
    row = to_raw_inputs(parse_record(v2_payload(variants=False)),
                        collected_at=date(2026, 8, 8))
    assert row.indicator_id == 13
    assert row.values["ror_completeness"] == pytest.approx(0.75)
    # The criterion is worth 25 points; three quarters of it is 18.75.
    assert cfg.indicator(13).criteria["ror_completeness"]["points"] == 25
    assert cfg.indicator(13).criteria["ror_completeness"]["proportional"] is True


def test_provenance_names_the_missing_elements():
    row = to_raw_inputs(parse_record(v2_payload(domain=False)),
                        collected_at=date(2026, 8, 8))
    assert "missing: domain" in row.provenance.note
    assert row.provenance.source == "ror"


def test_ror_writes_only_its_own_criterion():
    """The other three criteria belong to OpenAlex; writing None would
    overwrite them depending on which connector ran last."""
    row = to_raw_inputs(parse_record(v2_payload()), collected_at=date(2026, 8, 8))
    assert set(row.values) == {"ror_completeness"}


def test_openalex_omits_the_criterion_ror_owns():
    from catrank.connectors.openalex import InstitutionMeasurement
    from catrank.connectors.openalex import to_raw_inputs as oa_inputs

    m = InstitutionMeasurement(ror_id="r", openalex_id="I1", name="", country="UZ",
                               ta=10, pall=100, works_with_doi=99,
                               works_with_ror_affiliation=90, authors_with_orcid=5)
    m.ta_variants = {1: 20, 2: 10, 3: 5}
    rows = {r.indicator_id: r for r in oa_inputs(m, collected_at=date(2026, 8, 8))}
    assert "ror_completeness" not in rows[13].values
    assert set(rows[13].values) == {"orcid_share", "doi_share", "ror_in_affiliation"}


# ---------------------------------------------------------------------------
# §14 eligibility
# ---------------------------------------------------------------------------

def test_a_qualifying_organisation_has_no_failures():
    assert eligibility_failures(parse_record(v2_payload()), COUNTRIES) == []


def test_non_education_type_is_rejected():
    payload = v2_payload()
    payload["types"] = ["healthcare"]
    failures = eligibility_failures(parse_record(payload), COUNTRIES)
    assert any("§14 b)" in f for f in failures)


def test_missing_domain_is_rejected():
    failures = eligibility_failures(parse_record(v2_payload(domain=False)), COUNTRIES)
    assert any("§14 d)" in f for f in failures)


def test_organisation_outside_the_covered_countries_is_rejected():
    failures = eligibility_failures(parse_record(v2_payload(country="RU")), COUNTRIES)
    assert any("§6" in f for f in failures)


def test_a_withdrawn_ror_record_is_rejected():
    failures = eligibility_failures(parse_record(v2_payload(status="withdrawn")),
                                    COUNTRIES)
    assert any("withdrawn" in f for f in failures)


def test_failing_section_14_makes_an_institution_ineligible_not_developing():
    """§14 is decisive: such an organisation is not in the index at all,
    unlike the §15 'developing participant' who is listed without a score."""
    inst = Institution(ror_id="0326hme20", name="X", country="UZ",
                       status=Status.PARTICIPANT)
    apply_to_institution(inst, parse_record(v2_payload(domain=False)), COUNTRIES)
    assert inst.status is Status.INELIGIBLE
    assert not inst.scored


def test_applying_ror_fills_the_domain_for_the_web_scanner():
    inst = Institution(ror_id="0326hme20", name="", country="",
                       status=Status.PARTICIPANT)
    apply_to_institution(inst, parse_record(v2_payload()), COUNTRIES)
    assert inst.domain == "tuit.uz"
    assert inst.name == "Tashkent University of Information Technologies"
    assert inst.country == "UZ"
    assert inst.status is Status.PARTICIPANT


# ---------------------------------------------------------------------------
# §21 affiliation registry
# ---------------------------------------------------------------------------

def test_registry_rows_carry_every_name_variant():
    rows = registry_rows(parse_record(v2_payload()))
    variants = {v for _, v, _ in rows}
    assert "TATU" in variants
    assert "Toshkent axborot texnologiyalari universiteti" in variants
    assert "Tashkent University of Information Technologies" in variants
    assert all(origin == "ror" for _, _, origin in rows)


def test_a_record_without_variants_still_registers_its_display_name():
    rows = registry_rows(parse_record(v2_payload(variants=False)))
    assert len(rows) == 1


# ---------------------------------------------------------------------------
# Domains reach the store as hostnames, not URLs
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("stored,expected", [
    ("https://www.adu.uz/", "adu.uz"),
    ("http://ayu.edu.kz/index.php/en", "ayu.edu.kz"),
    ("https://polito.uz/index.php?lang=en", "polito.uz"),
    ("satbayev.university", "satbayev.university"),
])
def test_v1_links_are_reduced_to_bare_hostnames(stored, expected):
    """ROR v1 stores full URLs; a DNS or TLS probe needs the host alone."""
    payload = v1_payload()
    payload["links"] = [stored]
    assert parse_record(payload).primary_domain == expected


def test_v2_domains_are_normalised_too():
    payload = v2_payload()
    payload["domains"] = ["https://www.tuit.uz/"]
    assert parse_record(payload).primary_domain == "tuit.uz"


def test_duplicate_domains_collapse():
    payload = v1_payload()
    payload["links"] = ["https://tuit.uz/", "http://www.tuit.uz", "lib.tuit.uz"]
    assert parse_record(payload).domains == ("tuit.uz", "lib.tuit.uz")


# ---------------------------------------------------------------------------
# §14 vs §13: "inactive" covers two different things
# ---------------------------------------------------------------------------

def test_a_renamed_university_is_not_excluded_for_being_inactive():
    """ROR retires the old record and points at the successor.

    Eight of the zero cycle's 168 records were of this kind, including
    Ferghana Polytechnical Institute with 516 publications. Reading "inactive"
    as "closed" deleted them from a table §13 promises will hold every
    qualifying university.
    """
    record = RorRecord(
        ror_id="old", name="Ferghana Polytechnical Institute",
        country_code="UZ", types=("education",), domains=("ferpi.uz",),
        status="inactive", successors=("new",),
    )
    assert eligibility_failures(record, ["UZ"]) == []


def test_a_genuinely_closed_record_is_still_excluded():
    """No successor means no continuing institution to stand in for."""
    record = RorRecord(
        ror_id="gone", name="Yopilgan institut", country_code="UZ",
        types=("education",), domains=("gone.uz",), status="inactive",
    )
    reasons = eligibility_failures(record, ["UZ"])
    assert any("inactive" in r for r in reasons)


def test_the_other_eligibility_tests_still_apply_to_a_renamed_record():
    """Continuity excuses the status test and nothing else."""
    record = RorRecord(
        ror_id="old", name="Eski", country_code="UZ", types=("education",),
        domains=(), status="inactive", successors=("new",),
    )
    reasons = eligibility_failures(record, ["UZ"])
    assert reasons == ["§14 d): no official domain in the ROR record"]


def test_a_short_enumeration_is_a_fault_not_a_finding(tmp_path):
    """The floor comes from data we already hold, not from the server.

    The first version compared what came back against ROR's own
    ``number_of_results``. Both were zero, so the check agreed with itself and
    the script reported the league complete. The store already contains N
    organisations from the country, every one with a ROR id of type Education,
    so ROR cannot honestly return fewer than N.
    """
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "audit_pop",
        Path(__file__).resolve().parent.parent / "scripts" / "audit_population.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    class Empty:
        def get(self, path, params=None):
            return {"number_of_results": 0, "items": []}, "h"

    with _pytest.raises(mod.EnumerationFailed) as caught:
        mod.ror_education(Empty(), "UZ", floor=126)
    assert "not the region" in str(caught.value)

    # A genuine answer at or above the floor passes.
    class Full:
        def get(self, path, params=None):
            return ({"number_of_results": 2,
                     "items": [{"id": "https://ror.org/a"},
                               {"id": "https://ror.org/b"}]}, "h")

    items, note = mod.ror_education(Full(), "UZ", floor=2)
    assert len(items) == 2 and not note


def test_the_contact_address_never_reaches_a_ror_query(tmp_path):
    """ROR's list endpoint answers an unknown parameter with an empty result.

    That is the worst possible failure shape: no error, no warning, and a
    population audit that concluded no university was missing from a query
    that had matched nothing. The address belongs in the User-Agent, which is
    where ROR asks for it.
    """
    from catrank.connectors.ror import RorConnector

    sent: list[dict] = []

    connector = RorConnector(cache_dir=tmp_path, mailto="x@y.uz")
    original = connector.http.get

    def spy(path, params=None):
        merged = dict(params or {})
        if connector.http.mailto and connector.http.mailto_in_query:
            merged["mailto"] = connector.http.mailto
        sent.append(merged)
        raise RuntimeError("stop before the network")

    connector.http.get = spy
    with _pytest.raises(RuntimeError):
        connector.fetch("00megt644")

    assert sent, "the request was never built"
    assert "mailto" not in sent[0], (
        "ROR must not receive a mailto query parameter"
    )
    assert connector.http.mailto == "x@y.uz", (
        "but the address must survive for the User-Agent"
    )


def test_repeated_passes_recover_records_ror_drops_from_a_page(tmp_path):
    """One pass over every page is not one pass over every record.

    ROR's ordering shifts during an enumeration: a record appears on two pages
    and another appears on none. Uzbekistan's 126 education organisations came
    back as 126 rows containing 113 distinct ones — thirteen universities
    absent, with no error and no gap in the page sequence.
    """
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "audit_pop2",
        Path(__file__).resolve().parent.parent / "scripts" / "audit_population.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    class Shuffling:
        """Pass 1 hides 'c'; pass 2 hides 'a'. Neither pass alone is complete."""

        def __init__(self):
            self.calls = 0

        def get(self, path, params=None):
            self.calls += 1
            page = (params or {}).get("page", 1)
            order = ["a", "b", "b"] if self.calls <= 2 else ["c", "a", "a"]
            if page > 1:
                return {"number_of_results": 3, "items": []}, "h"
            return ({"number_of_results": 3,
                     "items": [{"id": f"https://ror.org/{k}"} for k in order]}, "h")

    items, note = mod.ror_education(Shuffling(), "UZ", floor=0)
    assert {str(i["id"]).rsplit("/", 1)[-1] for i in items} == {"a", "b", "c"}
    assert not note, "all three were recovered, so nothing to warn about"


def test_a_shortfall_that_survives_every_pass_is_declared(tmp_path):
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "audit_pop3",
        Path(__file__).resolve().parent.parent / "scripts" / "audit_population.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    class Stuck:
        def get(self, path, params=None):
            if (params or {}).get("page", 1) > 1:
                return {"number_of_results": 5, "items": []}, "h"
            return ({"number_of_results": 5,
                     "items": [{"id": "https://ror.org/a"}]}, "h")

    items, note = mod.ror_education(Stuck(), "UZ", floor=0)
    assert len(items) == 1
    assert "lower bound" in note


def test_the_enumeration_sends_only_parameters_ror_documents():
    """An unknown parameter is answered with an empty list, not an error.

    Two separate attempts to be clever here — a contact address, then a
    cache-busting counter — each turned a working query into one that reported
    the country as having no universities at all.
    """
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "audit_pop4",
        Path(__file__).resolve().parent.parent / "scripts" / "audit_population.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    sent = []

    class Recorder:
        def get(self, path, params=None):
            sent.append(dict(params or {}))
            return {"number_of_results": 1,
                    "items": [{"id": "https://ror.org/a"}]}, "h"

    mod.ror_education(Recorder(), "UZ", floor=0)
    assert sent, "no request was made"
    assert set(sent[0]) == {"filter", "page"}, (
        f"only ROR's own parameters may be sent, got {sorted(sent[0])}"
    )


def test_the_dump_is_read_by_country_and_type(tmp_path):
    """The census source. The API cannot do this and says nothing about it."""
    import importlib.util, json as _json

    spec = importlib.util.spec_from_file_location(
        "audit_pop5",
        Path(__file__).resolve().parent.parent / "scripts" / "audit_population.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    def rec(rid, country, types):
        return {"id": f"https://ror.org/{rid}", "types": types,
                "locations": [{"geonames_details": {"country_code": country}}]}

    path = tmp_path / "dump.json"
    path.write_text(_json.dumps([
        rec("a", "UZ", ["education"]),
        rec("b", "UZ", ["healthcare"]),          # not education
        rec("c", "KZ", ["education", "funder"]),  # education among others
        rec("d", "RU", ["education"]),           # outside coverage
    ]), encoding="utf-8")

    by_country, version = mod.load_ror_dump(path, ["UZ", "KZ", "KG", "TJ"])
    assert [r["id"] for r in by_country["UZ"]] == ["https://ror.org/a"]
    assert [r["id"] for r in by_country["KZ"]] == ["https://ror.org/c"]
    assert by_country["KG"] == [] and by_country["TJ"] == []
    assert version == "dump.json"
