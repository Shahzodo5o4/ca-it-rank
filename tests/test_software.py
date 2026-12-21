"""Research software — Nizom v5.1 Appendix 3, indicator 7.

The risk here is different from every other indicator. Zenodo is used in this
region overwhelmingly as a place to deposit *copies of articles*: the OpenAlex
cache holds 1808 Zenodo records for these universities. Counting deposits
without checking what they are would turn a software indicator into a second,
worse open access indicator — and one that rewards exactly the behaviour
indicator 6 penalises.
"""

from __future__ import annotations

from catrank.connectors.software import (
    SoftwareCounts, VerifiedAccounts, attribution, is_software,
    linked_publication, load_verified_accounts, within_window,
)


def record(*, kind="software", relations=None, creators=None, year=2024):
    return {
        "metadata": {
            "resource_type": {"type": kind},
            "publication_date": f"{year}-06-01",
            "related_identifiers": relations or [],
            "creators": creators or [],
        }
    }


# ---------------------------------------------------------------------------
# What counts as software
# ---------------------------------------------------------------------------

def test_an_article_deposited_in_zenodo_is_not_software():
    """The dominant use of Zenodo here is green open access."""
    assert not is_software(record(kind="publication"))
    assert not is_software(record(kind="dataset"))
    assert is_software(record(kind="software"))


def test_the_invenio_shape_is_read_too():
    assert is_software({"metadata": {"resource_type": {"id": "software"}}})


def test_a_record_with_no_type_is_not_counted():
    assert not is_software({"metadata": {}})
    assert not is_software({})


# ---------------------------------------------------------------------------
# Publication linkage — the anti-gaming condition
# ---------------------------------------------------------------------------

def test_software_must_name_a_publication_it_belongs_to():
    """A DOI can be minted for an empty repository in a minute."""
    assert linked_publication(record(
        relations=[{"relation": "isSupplementTo", "identifier": "10.1/x"}]))
    assert not linked_publication(record(relations=[]))


def test_an_unrelated_relation_does_not_qualify():
    assert not linked_publication(record(
        relations=[{"relation": "isNewVersionOf", "identifier": "10.5281/1"}]))


def test_the_nested_relation_shape_is_read():
    assert linked_publication(record(
        relations=[{"relation_type": {"id": "issupplementto"}}]))


# ---------------------------------------------------------------------------
# Attribution — §24's ladder, not a new one
# ---------------------------------------------------------------------------

def test_a_ror_id_on_the_affiliation_is_an_exact_match():
    rec = record(creators=[{"name": "A", "affiliations": [
        {"id": "https://ror.org/05987a729", "name": "TUIT"}]}])
    assert attribution(rec, ror_id="05987a729", name_variants=[]) == "ror"


def test_a_name_only_affiliation_is_a_weaker_match_and_is_labelled():
    rec = record(creators=[{"affiliation":
                            "Tashkent University of Information Technology"}])
    assert attribution(
        rec, ror_id="05987a729",
        name_variants=["Tashkent University of Information Technology"],
    ) == "name"


def test_an_unknown_affiliation_is_not_a_match():
    rec = record(creators=[{"affiliation": "Some Other University"}])
    assert attribution(rec, ror_id="05987a729",
                       name_variants=["TUIT"]) is None


def test_a_ror_match_wins_over_a_name_match():
    """Otherwise the reported name-matched share would overstate the risk."""
    rec = record(creators=[
        {"affiliation": "TUIT"},
        {"affiliations": [{"id": "https://ror.org/05987a729"}]},
    ])
    assert attribution(rec, ror_id="05987a729", name_variants=["TUIT"]) == "ror"


def test_name_matching_ignores_punctuation_and_case():
    rec = record(creators=[{"affiliation": "tashkent  university-of it"}])
    assert attribution(rec, ror_id="x",
                       name_variants=["Tashkent University of IT"]) == "name"


# ---------------------------------------------------------------------------
# The three-year window
# ---------------------------------------------------------------------------

def test_software_counts_over_three_years_not_five():
    """Appendix 3, note 8."""
    assert within_window(record(year=2024), 2023, 2025)
    assert not within_window(record(year=2021), 2023, 2025)
    assert not within_window(record(year=2026), 2023, 2025)


def test_a_record_without_a_date_is_not_assumed_to_be_in_window():
    assert not within_window({"metadata": {}}, 2023, 2025)


# ---------------------------------------------------------------------------
# S2: a claim is not a fact
# ---------------------------------------------------------------------------

def test_only_confirmed_accounts_count(tmp_path):
    """§22: the university claims, the secretariat confirms."""
    path = tmp_path / "accounts.csv"
    path.write_text(
        "ror_id,platform,account,confirmed_on,evidence_url\n"
        "05987a729,github,tuit-uz,2026-08-11,https://tuit.uz/github\n"
        "011647w73,github,unverified-org,,\n",
        encoding="utf-8")
    accounts = load_verified_accounts(path)
    assert accounts.accounts_for("05987a729") == ["tuit-uz"]
    assert accounts.accounts_for("011647w73") == [], (
        "an unconfirmed row is a claim, not a fact"
    )


def test_no_file_means_unmeasured_not_empty():
    """S2 = 0 would say the region has no open-source presence."""
    accounts = load_verified_accounts(None)
    assert not accounts.available
    assert load_verified_accounts("does/not/exist.csv").available is False


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------

def test_the_name_matched_share_is_reported():
    """§24 asks how much of a number rests on a name rather than an id."""
    counts = SoftwareCounts(ror_id="x", s1_ror_linked=3, s1_name_matched=1)
    assert counts.s1 == 4
    assert counts.name_matched_share == 0.25


def test_a_university_with_no_software_has_a_defined_share():
    counts = SoftwareCounts(ror_id="x")
    assert counts.s1 == 0
    assert counts.name_matched_share == 0.0


# ---------------------------------------------------------------------------
# The query, and what happens when Zenodo does not answer
# ---------------------------------------------------------------------------

class FakeHttp:
    def __init__(self, hits=None, error=None):
        self.hits = hits or []
        self.error = error
        self.calls = []

    def get(self, path, params=None):
        self.calls.append((path, dict(params or {})))
        if self.error:
            raise self.error
        page = int((params or {}).get("page", 1))
        size = int((params or {}).get("size", 25))
        start = (page - 1) * size
        return ({"hits": {"hits": self.hits[start:start + size],
                          "total": len(self.hits)}}, "hash")


def connector(tmp_path, **kw):
    from catrank.connectors.software import ZenodoConnector
    return ZenodoConnector(tmp_path, http=FakeHttp(**kw))


def test_the_query_asks_by_ror_id_and_by_registered_names(tmp_path):
    """Built from the §21 registry, so a third party rebuilds the same string."""
    c = connector(tmp_path)
    c.measure("05987a729", ["TUIT", "Tashkent University of Information Technology"])
    _, params = c.http.calls[0]
    assert "05987a729" in params["q"]
    assert "TUIT" in params["q"]
    assert params["type"] == "software", "the resource type is filtered server-side"


def test_an_article_deposit_that_slips_past_the_filter_is_still_rejected(tmp_path):
    """A server-side filter that quietly stopped working would turn this into
    a count of article deposits — the region has 1808 of those."""
    c = connector(tmp_path, hits=[
        record(kind="publication",
               relations=[{"relation": "isSupplementTo"}],
               creators=[{"affiliations": [{"id": "https://ror.org/x"}]}]),
    ])
    counts = c.measure("x", [])
    assert counts.s1 == 0
    assert counts.records_seen == 1


def test_software_without_a_publication_is_counted_apart(tmp_path):
    c = connector(tmp_path, hits=[
        record(creators=[{"affiliations": [{"id": "https://ror.org/x"}]}]),
    ])
    counts = c.measure("x", [])
    assert counts.s1 == 0
    assert counts.software_without_publication == 1


def test_a_qualifying_deposit_is_counted_by_its_linkage_type(tmp_path):
    c = connector(tmp_path, hits=[
        record(relations=[{"relation": "isSupplementTo"}],
               creators=[{"affiliations": [{"id": "https://ror.org/x"}]}]),
        record(relations=[{"relation": "isSupplementTo"}],
               creators=[{"affiliation": "Test University"}]),
    ])
    counts = c.measure("x", ["Test University"])
    assert (counts.s1_ror_linked, counts.s1_name_matched) == (1, 1)


def test_a_failed_query_leaves_s1_unmeasured_not_zero(tmp_path):
    from catrank.connectors.base import SourceError
    c = connector(tmp_path, error=SourceError("zenodo down"))
    counts = c.measure("x", [])
    assert not counts.queried
    assert any("not measured" in n for n in counts.notes)


def test_zenodo_being_down_stops_the_sweep(tmp_path):
    """110 doomed queries tell us nothing the first five did not."""
    from catrank.connectors.base import SourceError
    c = connector(tmp_path, error=SourceError("down"))
    for i in range(40):
        c.measure(f"ror{i}", [])
    assert c.unreachable
    assert len(c.http.calls) == c.give_up_after


# ---------------------------------------------------------------------------
# What the collector writes
# ---------------------------------------------------------------------------

def load_collector():
    import importlib.util
    from pathlib import Path as P
    path = P(__file__).resolve().parent.parent / "scripts" / "collect_software.py"
    spec = importlib.util.spec_from_file_location("collect_software", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_absent_register_is_recorded_on_every_row():
    """The reader has to be able to tell a floor from a measurement."""
    from datetime import date
    mod = load_collector()
    counts = SoftwareCounts(ror_id="x", s1_ror_linked=2, queried=True)
    row = mod.to_raw_inputs(counts, 10.0, collected_at=date(2026, 1, 1), s2=None)
    assert row.values == {"S1": 2.0, "S2": 0.0, "TA": 10.0}
    assert "no verified organisation accounts declared" in row.provenance.note


def test_a_declared_account_is_written_as_a_number():
    from datetime import date
    mod = load_collector()
    counts = SoftwareCounts(ror_id="x", s1_ror_linked=1, queried=True)
    row = mod.to_raw_inputs(counts, 10.0, collected_at=date(2026, 1, 1), s2=1.0)
    assert row.values["S2"] == 1.0
    assert "S2 unmeasured" not in row.provenance.note


def test_nothing_is_written_when_zenodo_could_not_be_asked():
    """A row of zeros would claim we looked."""
    from datetime import date
    mod = load_collector()
    counts = SoftwareCounts(ror_id="x")          # queried is False
    assert mod.to_raw_inputs(counts, 10.0, collected_at=date(2026, 1, 1),
                             s2=None) is None


def test_the_linkage_split_is_recorded_for_the_appeal_file():
    """§24: how much of the number rests on a name is part of the record."""
    from datetime import date
    mod = load_collector()
    counts = SoftwareCounts(ror_id="x", s1_ror_linked=3, s1_name_matched=2,
                            software_without_publication=7, queried=True)
    note = mod.to_raw_inputs(counts, 10.0, collected_at=date(2026, 1, 1),
                             s2=None).provenance.note
    assert "by ROR id: 3" in note and "by name: 2" in note
    assert "without a linked publication: 7" in note


def test_a_failure_is_not_reported_as_a_measured_zero(tmp_path, capsys):
    """The two conclusions are not interchangeable.

    "Nobody in the region has software" is a finding about Central Asia.
    "We could not ask" is a fact about us. An earlier version of the collector
    printed both, in that order, from the same empty result.
    """
    from catrank.connectors.base import SourceError
    c = connector(tmp_path, error=SourceError("HTTP 400 for /api/records"))
    counts = c.measure("x", [])
    assert not counts.queried
    assert "HTTP 400" in " ".join(counts.notes), (
        "the error message survives; a swallowed error becomes a zero"
    )
    assert "HTTP 400" in c.last_error


def test_the_page_size_stays_within_zenodo_s_anonymous_cap(tmp_path):
    """Asking for more than 25 is a 400, not a truncated answer.

    The first version asked for 100 and every one of 166 queries failed — and
    the collector then reported the empty result as "the region has no
    software".
    """
    from catrank.connectors.software import ZenodoConnector
    c = ZenodoConnector(tmp_path, http=FakeHttp(), page_size=100)
    assert c.page_size == 25
    c.measure("x", [])
    assert c.http.calls[0][1]["size"] == 25


def test_results_beyond_the_first_page_are_read(tmp_path):
    """A university with 30 deposits must not be counted as having 25."""
    hits = [record(relations=[{"relation": "isSupplementTo"}],
                   creators=[{"affiliations": [{"id": "https://ror.org/x"}]}])
            for _ in range(30)]
    c = connector(tmp_path, hits=hits)
    counts = c.measure("x", [])
    assert counts.s1 == 30
    assert len(c.http.calls) == 2


def test_paging_stops_once_the_total_is_covered(tmp_path):
    c = connector(tmp_path, hits=[
        record(relations=[{"relation": "isSupplementTo"}],
               creators=[{"affiliations": [{"id": "https://ror.org/x"}]}])])
    c.measure("x", [])
    assert len(c.http.calls) == 1, "no request for a page that cannot exist"


def test_an_absent_account_register_does_not_hide_the_zenodo_measurement():
    """S2 = None made the whole indicator unmeasured.

    A run that queried 166 universities and found three software deposits was
    then reported as "cov 0.0%" — the form that means no connector was built.
    That inverts what happened: we looked, and this is what the region has.
    """
    from datetime import date
    mod = load_collector()
    counts = SoftwareCounts(ror_id="x", s1_name_matched=2, queried=True)
    row = mod.to_raw_inputs(counts, 10.0, collected_at=date(2026, 1, 1), s2=None)
    assert row.values["S1"] == 2.0
    assert row.values["S2"] == 0.0, "a floor, so K7 is computable and visible"
    assert "floor" in row.provenance.note
    assert "§42" in row.provenance.note, "publication stays barred"


def test_software_counts_no_longer_feed_an_indicator():
    """The 13-indicator revision dropped the software indicator: indicator 7 is
    now industry co-authorship (P_IND / PALL). S1/S2 rows written by this
    collector are therefore not scored, and nothing in the config reads them."""
    from catrank.config import load_config
    cfg = load_config()
    assert cfg.indicator(7).inputs == ("P_IND", "PALL")
    for ind in cfg.indicators:
        assert not {"S1", "S2"} & set(ind.inputs)


def test_only_participants_get_a_row(tmp_path):
    """§33 d): the league is the scored participants, and §15 guarantees them
    TA >= 5 — the divisor indicator 7 needs.

    A developing participant can have TA = 0. Writing it a row made the whole
    cycle raise FormulaError rather than skip one institution: 110 scored
    universities lost their result because of a university that was never
    going to be scored.
    """
    import re as _re
    from pathlib import Path as P
    source = (P(__file__).resolve().parent.parent
              / "scripts" / "collect_software.py").read_text(encoding="utf-8")
    assert "status = 'participant'" in source
    assert _re.search(r"if not ta:", source), "a zero divisor never reaches the formula"
