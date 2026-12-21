"""Indicator 6 registers — Nizom v5.1 Appendix 3, "Ilmiy halollik indeksi".

    K6 = 100 - min(100, 100 * (3R + 2D + U) / P_total)

Every test here is about the direction of error.  R, D and U are penalties, so
an input we get wrong in the upward direction takes points away from a
university for a register the Rating Operator failed to load.  §28 puts the
operator's own result in this table too, which is why the rule has to be that
a missing register never becomes somebody else's penalty.
"""

from __future__ import annotations

from catrank.connectors.integrity import (
    DblpVenues, IntegrityRegisters, RetractionRegister, load_dblp_venues,
    load_retractions, normalise_doi, normalise_venue,
)
from catrank.scoring.formulas import compute_raw
from catrank.config import load_config


# ---------------------------------------------------------------------------
# DOI normalisation
# ---------------------------------------------------------------------------

def test_dois_match_however_they_are_written():
    forms = [
        "10.1234/ABC",
        "https://doi.org/10.1234/abc",
        "http://dx.doi.org/10.1234/AbC",
        "doi:10.1234/abc",
        "  10.1234/abc  ",
    ]
    assert {normalise_doi(f) for f in forms} == {"10.1234/abc"}


def test_a_missing_doi_is_empty_not_a_match():
    assert normalise_doi(None) == ""
    assert normalise_doi("") == ""
    assert "" not in RetractionRegister(dois=frozenset({"10.1/a"}))


# ---------------------------------------------------------------------------
# Retraction Watch
# ---------------------------------------------------------------------------

def write(tmp_path, name, text):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_a_retraction_export_is_read_by_doi(tmp_path):
    path = write(tmp_path, "rw.csv",
                 "Record ID,OriginalPaperDOI,RetractionNature\n"
                 "1,10.1234/one,Retraction\n"
                 "2,https://doi.org/10.5678/TWO,Retraction\n"
                 "3,,Retraction\n")
    reg = load_retractions(path)
    assert reg.available
    assert len(reg) == 2
    assert "10.1234/one" in reg
    assert "https://doi.org/10.5678/two" in reg
    assert "10.9999/absent" not in reg


def test_an_unrecognised_export_says_so_instead_of_reading_as_clean(tmp_path):
    """An empty register and 'nothing was retracted' must not look alike.

    A silently empty register would set R = 0 for every university, and K6
    would then reward the whole region for a file we failed to parse.
    """
    path = write(tmp_path, "wrong.csv", "title,year\nSomething,2024\n")
    reg = load_retractions(path)
    assert not reg.available
    assert "no DOI column" in reg.source


def test_a_missing_register_is_not_an_error():
    assert not load_retractions(None).available
    assert not load_retractions("does/not/exist.csv").available


# ---------------------------------------------------------------------------
# DBLP venue register
# ---------------------------------------------------------------------------

def test_a_plain_venue_list_is_read(tmp_path):
    path = write(tmp_path, "dblp.txt",
                 "# DBLP conference series\n"
                 "IEEE Transactions on Software Engineering\n"
                 "\n"
                 "International Conference on Software Engineering\n")
    venues = load_dblp_venues(path)
    assert venues.available
    assert venues.covers(name="ieee transactions on software engineering")
    assert not venues.covers(name="Journal of Nothing")


def test_a_csv_register_is_read_by_name_and_issn(tmp_path):
    path = write(tmp_path, "dblp.csv",
                 "name,issn\n"
                 "ACM Computing Surveys,0360-0300\n"
                 "Some Conference,\n")
    venues = load_dblp_venues(path)
    assert venues.covers(issns=["0360-0300"])
    assert venues.covers(issns=["03600300"])
    assert venues.covers(name="Some Conference")


def test_venue_keys_ignore_punctuation_and_case():
    assert normalise_venue("ACM Computing Surveys") == normalise_venue(
        "acm  computing-surveys!")


# ---------------------------------------------------------------------------
# R: the two signals are a union
# ---------------------------------------------------------------------------

def test_the_openalex_flag_alone_is_enough():
    regs = IntegrityRegisters()
    assert regs.is_retracted(doi="10.1/a", openalex_flag=True)


def test_the_register_catches_what_openalex_missed():
    """OpenAlex's flag depends on the publisher depositing a notice."""
    regs = IntegrityRegisters(
        retractions=RetractionRegister(dois=frozenset({"10.1/a"})))
    assert regs.is_retracted(doi="https://doi.org/10.1/A", openalex_flag=False)
    assert not regs.is_retracted(doi="10.1/clean", openalex_flag=False)


def test_a_work_without_a_doi_is_judged_on_the_flag_only():
    regs = IntegrityRegisters(
        retractions=RetractionRegister(dois=frozenset({"10.1/a"})))
    assert not regs.is_retracted(doi="", openalex_flag=False)


# ---------------------------------------------------------------------------
# U: the direction of error is the whole point
# ---------------------------------------------------------------------------

def verdict(regs, **kw):
    base = dict(source_type="journal", source_name="Some Journal",
                issns=["1234-5678"], in_doaj=False, in_scopus=False,
                in_scimago=False)
    base.update(kw)
    return regs.indexing_verdict(**base)


def test_any_one_register_is_enough_to_clear_a_source():
    regs = IntegrityRegisters()
    for kw in ({"in_doaj": True}, {"in_scopus": True}, {"in_scimago": True}):
        assert verdict(regs, **kw) == "indexed"


def test_crossref_membership_is_not_an_indexing_signal():
    """Being in Crossref only means the work has a DOI, which anyone can buy.

    The earlier implementation used OpenAlex's ``indexed_in`` list, which
    contains Crossref for essentially every work with a DOI. That made U
    almost always zero and the indicator meaningless.
    """
    regs = IntegrityRegisters()
    assert verdict(regs) == "unindexed", (
        "a journal in none of the three registers is unindexed, whatever "
        "Crossref says"
    )


def test_dblp_rescues_a_venue_the_other_registers_miss():
    regs = IntegrityRegisters(
        dblp=DblpVenues(names=frozenset({normalise_venue("Cool Workshop")})))
    assert verdict(regs, source_name="Cool Workshop",
                   source_type="conference") == "indexed"
    assert verdict(regs, source_name="Other Workshop",
                   source_type="conference") == "unindexed"


def test_without_dblp_conference_output_is_untested_not_penalised():
    """DBLP indexes conferences; Scopus and DOAJ often do not.

    Counting those as unindexed would charge the university for a register we
    did not load — the same failure as scoring a university zero for a domain
    our scanner could not reach.
    """
    regs = IntegrityRegisters()
    assert verdict(regs, source_type="conference") == "untested"
    assert verdict(regs, source_type="repository") == "untested"
    assert verdict(regs, source_type="book series") == "untested", (
        "OpenAlex files LNCS as a book series")
    assert verdict(regs, source_type="journal") == "unindexed"


def test_with_dblp_loaded_nothing_is_left_untested():
    regs = IntegrityRegisters(dblp=DblpVenues(names=frozenset({"x"})))
    for source_type in ("conference", "repository", "book series", "journal"):
        assert verdict(regs, source_type=source_type) in ("indexed", "unindexed")


def test_completeness_is_reported_for_the_publication_gate():
    assert not IntegrityRegisters().complete
    assert IntegrityRegisters(
        retractions=RetractionRegister(dois=frozenset({"10.1/a"})),
        dblp=DblpVenues(names=frozenset({"x"})),
    ).complete


def test_the_notes_say_which_registers_were_missing():
    notes = " ".join(IntegrityRegisters().notes())
    assert "floor" in notes and "DBLP" in notes


# ---------------------------------------------------------------------------
# The formula itself
# ---------------------------------------------------------------------------

def k6(values):
    cfg = load_config()
    return compute_raw(cfg.indicator(6), values)


def test_a_clean_record_scores_one_hundred():
    assert k6({"R": 0.0, "D": 0.0, "U": 0.0, "P_total": 100.0}) == 100.0


def test_the_weights_are_three_two_one():
    """One retraction costs as much as three unindexed papers."""
    p = {"P_total": 300.0}
    assert k6({"R": 1.0, "D": 0.0, "U": 0.0, **p}) == k6(
        {"R": 0.0, "D": 0.0, "U": 3.0, **p})
    assert k6({"R": 0.0, "D": 1.0, "U": 0.0, **p}) == k6(
        {"R": 0.0, "D": 0.0, "U": 2.0, **p})


def test_the_penalty_is_capped_so_the_score_never_goes_negative():
    assert k6({"R": 100.0, "D": 0.0, "U": 0.0, "P_total": 100.0}) == 0.0


def test_a_missing_input_leaves_the_indicator_unmeasured():
    assert k6({"R": None, "D": 0.0, "U": 0.0, "P_total": 100.0}) is None
    assert k6({"R": 0.0, "D": 0.0, "U": 0.0, "P_total": None}) is None


def test_an_undercounted_u_can_only_move_the_score_upward():
    """Why a floor is publishable as a measurement and a guess is not.

    Leaving conference works out of U understates the penalty, so K6 comes out
    at or above its true value. No university is ranked below where the full
    register would put it; the error is bounded and in their favour.
    """
    full = k6({"R": 0.0, "D": 0.0, "U": 10.0, "P_total": 100.0})
    floor = k6({"R": 0.0, "D": 0.0, "U": 4.0, "P_total": 100.0})
    assert floor > full


# ---------------------------------------------------------------------------
# End to end: what the connector actually writes
# ---------------------------------------------------------------------------

def measurement(**kw):
    from catrank.connectors.openalex import InstitutionMeasurement
    m = InstitutionMeasurement(ror_id="r", openalex_id="I1", name="U", country="UZ")
    m.pall = 100
    m.ta = 10
    for key, value in kw.items():
        setattr(m, key, value)
    return m


def rows_for(m):
    from datetime import date
    from catrank.connectors.openalex import to_raw_inputs
    return {r.indicator_id: r for r in to_raw_inputs(m, collected_at=date(2026, 1, 1))}


def test_indicator_6_is_written_with_its_four_inputs():
    m = measurement(p_total_before_exclusions=200, retracted=2,
                    discontinued_source=5, unindexed_source=9)
    row = rows_for(m)[6]
    assert row.values == {"R": 2.0, "D": 5.0, "U": 9.0, "P_total": 200.0}


def test_untested_works_never_reach_the_u_input():
    """They stay in P_total, so they dilute the penalty rather than add to it."""
    m = measurement(p_total_before_exclusions=200, unindexed_source=9,
                    unindexed_untested=40)
    row = rows_for(m)[6]
    assert row.values["U"] == 9.0
    assert row.values["P_total"] == 200.0


def test_no_publications_means_no_indicator_6_row():
    """Dividing by P_total = 0 is not a score of zero, it is no measurement."""
    assert 6 not in rows_for(measurement(p_total_before_exclusions=0))


# ---------------------------------------------------------------------------
# The DBLP index parser
# ---------------------------------------------------------------------------

def load_fetch_registers():
    import importlib.util
    from pathlib import Path as P
    path = P(__file__).resolve().parent.parent / "scripts" / "fetch_registers.py"
    spec = importlib.util.spec_from_file_location("fetch_registers", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_venue_parser_takes_venues_and_leaves_navigation():
    """A parser that swallowed the page furniture would fill the register with
    words like 'FAQ', and every venue named 'FAQ' would then be spared."""
    fr = load_fetch_registers()
    html = ('<nav><a href="/faq/">FAQ</a><a href="/search">Search</a></nav>'
            '<a href="/db/journals/tse/">IEEE Trans. Software Eng.</a>'
            '<a href="/db/conf/icse/">ICSE</a>')
    found = [m.group(1) for m in fr._VENUE_LINK.finditer(html)]
    assert found == ["IEEE Trans. Software Eng.", "ICSE"]


def test_an_unverified_download_is_recorded_not_hidden(monkeypatch, tmp_path):
    """§29 rests on the register being checkable, not on our TLS luck.

    dblp.org serves a chain a stock Windows Python will not resolve. Falling
    back to an unverified fetch is defensible only because the hash goes in the
    manifest and the register is republished with the cycle (§43) — so the flag
    has to travel with it.
    """
    fr = load_fetch_registers()
    fr._verified = False
    record = fr.write_with_provenance(tmp_path / "x.txt", b"hello",
                                      url="https://example.org", licence="ODC-BY")
    assert record["certificate_verified"] is False
    assert record["sha256"]

    fr._verified = True
    ok = fr.write_with_provenance(tmp_path / "y.txt", b"hello",
                                  url="https://example.org", licence="CC0")
    assert ok["certificate_verified"] is True


# ---------------------------------------------------------------------------
# DblpLookup: ask about one venue, remember the answer
# ---------------------------------------------------------------------------

class FakeHttp:
    """Stands in for HttpSource. Records what was asked."""

    def __init__(self, hits=None, error=None):
        self.hits = hits or []
        self.error = error
        self.calls = []

    def get(self, path, params=None):
        self.calls.append((path, dict(params or {})))
        if self.error:
            raise self.error
        return ({"result": {"hits": {"hit": self.hits}}}, "hash")


def hit(venue=None, acronym=None):
    info = {}
    if venue:
        info["venue"] = venue
    if acronym:
        info["acronym"] = acronym
    return {"info": info}


def lookup(tmp_path, **kw):
    from catrank.connectors.integrity import DblpLookup
    return DblpLookup(tmp_path, http=FakeHttp(**kw))


def test_a_venue_dblp_knows_is_covered(tmp_path):
    lk = lookup(tmp_path, hits=[hit(venue="ACM Computing Surveys")])
    assert lk.covers(name="ACM Computing Surveys") is True


def test_a_near_miss_is_not_a_match(tmp_path):
    """DBLP's search is fuzzy; the verdict is not.

    Accepting any hit would mark every venue as covered and U would collapse
    to zero for the whole region.
    """
    lk = lookup(tmp_path, hits=[hit(venue="ACM Computing Surveys")])
    assert lk.covers(name="Journal of Computing Surveys Studies") is False


def test_an_acronym_also_matches(tmp_path):
    lk = lookup(tmp_path, hits=[hit(venue="Intl Conf on Software Eng", acronym="ICSE")])
    assert lk.covers(name="ICSE") is True


def test_a_failed_lookup_is_unknown_not_absent(tmp_path):
    """A network problem on our side must not become a penalty."""
    from catrank.connectors.base import SourceError
    lk = lookup(tmp_path, error=SourceError("dblp down"))
    assert lk.covers(name="Some Venue") is None
    assert lk.failures == 1


def test_each_venue_is_asked_about_once(tmp_path):
    lk = lookup(tmp_path, hits=[hit(venue="X")])
    for _ in range(5):
        lk.covers(name="X")
    assert len(lk.http.calls) == 1, "the verdict is remembered, not re-asked"


def test_verdicts_survive_to_the_next_run(tmp_path):
    from catrank.connectors.integrity import DblpLookup
    first = lookup(tmp_path, hits=[hit(venue="X")])
    first.covers(name="X")
    first.covers(name="Y")
    first.save()

    second = DblpLookup(tmp_path, http=FakeHttp(error=AssertionError("no requests")))
    assert second.covers(name="X") is True
    assert second.covers(name="Y") is False, "a negative verdict is cached too"


def test_an_unanswered_venue_is_untested_not_unindexed(tmp_path):
    """The register exists but could not answer — different from 'not in DBLP'."""
    from catrank.connectors.base import SourceError
    regs = IntegrityRegisters(dblp=lookup(tmp_path, error=SourceError("down")))
    assert verdict(regs, source_type="journal") == "untested"


def test_an_unreachable_dblp_is_asked_a_few_times_then_left_alone(tmp_path):
    """Several hundred doomed requests tell us nothing the first three did not.

    A certificate this machine will not verify fails identically for every
    venue. The verdict is "untested" either way, so the only thing repeated
    attempts buy is a run that takes hours to reach the same answer.
    """
    from catrank.connectors.base import SourceError
    lk = lookup(tmp_path, error=SourceError("TLS certificate could not be verified"))
    for i in range(50):
        assert lk.covers(name=f"Venue {i}") is None
    assert lk.unreachable
    assert len(lk.http.calls) == lk.give_up_after


def test_an_occasional_failure_does_not_condemn_the_rest(tmp_path):
    """One blip is not an outage; only an unbroken run of them is.

    A source that answers every other request is slow, not down, and giving up
    on it would silently turn measured verdicts into "untested".
    """
    lk = lookup(tmp_path, hits=[hit(venue="X")])
    for i in range(10):
        lk.http.error = RuntimeError("blip") if i % 2 else None
        lk.covers(name=f"Venue {i}")
    assert not lk.unreachable
    assert lk.failures == 5


def test_a_certificate_error_is_not_retried():
    """It will not verify on the eighth attempt either."""
    import ssl
    import urllib.error
    from catrank.connectors.base import HttpSource, SourceError
    import pytest as _pytest

    source = HttpSource(name="t", base_url="https://example.org",
                        cache_dir="/tmp/catrank-tls-test", use_cache=False,
                        backoff_start=0.01)
    calls = []

    def boom(*a, **k):
        calls.append(1)
        raise urllib.error.URLError(
            ssl.SSLCertVerificationError("unable to get local issuer certificate"))

    import urllib.request
    real = urllib.request.urlopen
    urllib.request.urlopen = boom
    try:
        with _pytest.raises(SourceError, match="certificate"):
            source.get("/x")
    finally:
        urllib.request.urlopen = real
    assert len(calls) == 1, "one attempt, not eight"
