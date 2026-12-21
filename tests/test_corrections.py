"""Register corrections — §14 d), §18, §22, §28, §42.

The danger this file guards against is not that a correction is wrong. It is
that a correction is *generous*: the Rating Operator is itself ranked, and a
mechanism that lets the secretariat hand a competitor a domain could just as
easily hand it points. So the tests are mostly about what a correction is not
allowed to do.
"""

from __future__ import annotations

import pytest

from catrank.connectors.corrections import (
    Correction, apply_corrections, load_corrections,
)
from catrank.connectors.ror import RorRecord
from catrank.model import Institution, Status

CONFIRMED = ("ror_id,field,value,source,evidence_url,confirmed_on,note\n"
             "00megt644,domain,nammqi.uz,lex.uz,https://lex.uz/docs/-3280006,"
             "2026-08-11,renamed 2017\n")


def write(tmp_path, text):
    path = tmp_path / "corrections.csv"
    path.write_text(text, encoding="utf-8")
    return path


def record(**kw):
    base = dict(ror_id="00megt644", name="Namangan Engineering Pedagogical "
                "Institute", country_code="UZ", types=("education",),
                domains=(), name_variants=("NamMPI",), status="active",
                has_geography=True)
    base.update(kw)
    return RorRecord(**base)


def institution(**kw):
    base = dict(ror_id="00megt644", name="Namangan Engineering Pedagogical "
                "Institute", country="UZ", ta=64, pall=377)
    base.update(kw)
    return Institution(**base)


# ---------------------------------------------------------------------------
# §22: a claim is not a fact
# ---------------------------------------------------------------------------

def test_a_row_without_a_confirmation_date_does_nothing(tmp_path):
    path = write(tmp_path, "ror_id,field,value,source,evidence_url,"
                 "confirmed_on,note\n"
                 "00megt644,domain,nammqi.uz,lex.uz,https://lex.uz/x,,\n")
    c = load_corrections(path)
    assert c.available, "the row is read"
    assert c.domain_for("00megt644") is None, "but it is inert"
    assert len(c.unconfirmed) == 1


def test_a_row_without_an_evidence_url_does_nothing(tmp_path):
    """§42: an input nobody can check must not enter the index."""
    path = write(tmp_path, "ror_id,field,value,source,evidence_url,"
                 "confirmed_on,note\n"
                 "00megt644,domain,nammqi.uz,lex.uz,,2026-08-11,\n")
    assert load_corrections(path).domain_for("00megt644") is None


def test_no_file_at_all_is_not_an_error(tmp_path):
    assert not load_corrections(tmp_path / "absent.csv").available
    assert not load_corrections(None).available


# ---------------------------------------------------------------------------
# Reading
# ---------------------------------------------------------------------------

def test_the_domain_is_normalised(tmp_path):
    path = write(tmp_path, "ror_id,field,value,source,evidence_url,"
                 "confirmed_on,note\n"
                 "00megt644,domain,http://www.nammqi.uz/,lex.uz,"
                 "https://lex.uz/x,2026-08-11,\n")
    assert load_corrections(path).domain_for("00megt644").value == "nammqi.uz"


def test_an_unknown_field_is_refused_and_named(tmp_path):
    path = write(tmp_path, "ror_id,field,value,source,evidence_url,"
                 "confirmed_on,note\n"
                 "00megt644,score,99,x,https://x,2026-08-11,\n")
    c = load_corrections(path)
    assert not c.rows
    assert "unknown field" in c.problems[0]


def test_a_full_ror_url_is_accepted_for_both_ids(tmp_path):
    path = write(tmp_path, "ror_id,field,value,source,evidence_url,"
                 "confirmed_on,note\n"
                 "https://ror.org/05y74m987,successor,"
                 "https://ror.org/02z81jf86,ror,https://ror.org/05y74m987,"
                 "2026-08-11,\n")
    fix = load_corrections(path).successor_of("05y74m987")
    assert fix.value == "02z81jf86"


# ---------------------------------------------------------------------------
# What a correction may do
# ---------------------------------------------------------------------------

def test_a_missing_domain_is_supplied_and_eligibility_restored(tmp_path):
    c = load_corrections(write(tmp_path, CONFIRMED))
    inst = institution(status=Status.INELIGIBLE, exclusion_reasons=[
        "§14 d): no official domain in the ROR record"])
    notes = apply_corrections(inst, record(), c, ["UZ"])
    assert inst.domain == "nammqi.uz"
    assert inst.status is Status.PARTICIPANT
    assert inst.exclusion_reasons == []
    assert "nammqi.uz" in notes[0] and "lex.uz" in notes[0]


def test_the_developing_status_is_not_promoted(tmp_path):
    """§15 decides participant vs developing; §14 d) never overrules it."""
    c = load_corrections(write(tmp_path, CONFIRMED))
    inst = institution(status=Status.INELIGIBLE, ta=2, exclusion_reasons=[
        "§14 d): no official domain in the ROR record", "TA=2<5"])
    apply_corrections(inst, record(), c, ["UZ"])
    assert inst.status is Status.DEVELOPING
    assert inst.exclusion_reasons == ["TA=2<5"]


def test_a_second_run_does_not_re_apply_the_verdict_it_just_answered(tmp_path):
    """The bug this replaces: 'restore the previous status' restored ineligible.

    On the first run the §14 screen marks the institution ineligible. On the
    second, the stored status *is* ineligible, so restoring history hands back
    the exact verdict the correction exists to clear — and with the reason now
    removed, the institution is excluded for nothing at all.
    """
    c = load_corrections(write(tmp_path, CONFIRMED))
    inst = institution(status=Status.INELIGIBLE, ta=45, pall=114,
                       exclusion_reasons=[
                           "§14 d): no official domain in the ROR record"])
    apply_corrections(inst, record(), c, ["UZ"])
    assert inst.status is Status.PARTICIPANT
    assert inst.exclusion_reasons == []


def test_no_institution_is_ever_left_excluded_without_a_reason(tmp_path):
    """§42: an exclusion nobody can read is one nobody can appeal (§47)."""
    c = load_corrections(write(tmp_path, CONFIRMED))
    for reasons in ([], ["§14 d): no official domain in the ROR record"],
                    ["§14 d): no official domain in the ROR record", "TA=1<5"]):
        inst = institution(status=Status.INELIGIBLE,
                           exclusion_reasons=list(reasons))
        apply_corrections(inst, record(), c, ["UZ"])
        if inst.status is Status.INELIGIBLE:
            assert inst.exclusion_reasons, f"silent exclusion from {reasons}"


def test_a_stale_name_is_replaced_and_the_change_is_reported(tmp_path):
    path = write(tmp_path, "ror_id,field,value,source,evidence_url,"
                 "confirmed_on,note\n"
                 "04xc7z697,name,Navoiy davlat konchilik va texnologiyalar "
                 "universiteti,lex.uz,https://lex.uz/uz/docs/-5933941,"
                 "2026-08-11,PQ-186\n")
    c = load_corrections(path)
    inst = institution(ror_id="04xc7z697", name="Navoi State Mining Institute")
    notes = apply_corrections(inst, record(ror_id="04xc7z697"), c, ["UZ"])
    assert inst.name.startswith("Navoiy davlat konchilik")
    assert "Navoi State Mining Institute" in notes[0]


# ---------------------------------------------------------------------------
# What a correction may NOT do — the part that matters
# ---------------------------------------------------------------------------

def test_indicator_14_is_still_measured_on_the_uncorrected_record(tmp_path):
    """Otherwise the operator's clerical work becomes the university's score.

    Indicator 14 is the one criterion a university fully controls. If the
    secretariat could supply the missing domain and collect the 25 points for
    it, the incentive Appendix 3 built would point at the wrong party.
    """
    c = load_corrections(write(tmp_path, CONFIRMED))
    rec = record()
    before, _ = rec.completeness()
    inst = institution(status=Status.INELIGIBLE)
    apply_corrections(inst, rec, c, ["UZ"])
    after, present = rec.completeness()
    assert after == before == 0.75
    assert present["domain"] is False, (
        "the correction must not travel back into the ROR record"
    )


def test_a_correction_does_not_overrule_a_second_failure(tmp_path):
    """It answers one question. Everything else §14 asks still stands."""
    c = load_corrections(write(tmp_path, CONFIRMED))
    inst = institution(status=Status.INELIGIBLE, exclusion_reasons=[
        "§14 d): no official domain in the ROR record",
        "§14 b): ROR type is company, not education",
    ])
    apply_corrections(inst, record(types=("company",)), c, ["UZ"])
    assert inst.status is Status.INELIGIBLE
    assert any("§14 b)" in r for r in inst.exclusion_reasons)


def test_a_domain_correction_is_ignored_when_ror_already_has_one(tmp_path):
    """The register wins where the register has spoken (§10)."""
    c = load_corrections(write(tmp_path, CONFIRMED))
    inst = institution(domain="namdu.uz")
    apply_corrections(inst, record(domains=("namdu.uz",)), c, ["UZ"])
    assert inst.domain == "namdu.uz"


def test_a_subdomain_that_does_not_exist_may_be_replaced_by_its_parent(tmp_path):
    """ROR carried web.andmiedu.uz; only andmiedu.uz exists in DNS."""
    path = write(tmp_path, "ror_id,field,value,source,evidence_url,"
                 "confirmed_on,note\n"
                 "05eze5936,domain,andmiedu.uz,dns,https://dns.google/x,"
                 "2026-08-11,NXDOMAIN\n")
    c = load_corrections(path)
    inst = institution(ror_id="05eze5936", domain="web.andmiedu.uz")
    apply_corrections(inst, record(ror_id="05eze5936",
                                   domains=("web.andmiedu.uz",)), c, ["UZ"])
    assert inst.domain == "andmiedu.uz"


CLOSED = ("ror_id,field,value,source,evidence_url,confirmed_on,note\n"
          "034pj3s87,closed,2025,politico.kz,https://politico.kz/x,"
          "2026-08-11,ministry inspection\n")


def test_a_confirmed_closure_removes_the_institution_with_a_published_reason(
        tmp_path):
    """§23. The reason has to be in the table, not in the operator's head."""
    c = load_corrections(write(tmp_path, CLOSED))
    inst = institution(ror_id="034pj3s87", status=Status.DEVELOPING)
    notes = apply_corrections(inst, record(ror_id="034pj3s87"), c, ["KZ"])
    assert inst.status is Status.INELIGIBLE
    assert any("§23" in r and "politico.kz" in r for r in inst.exclusion_reasons)
    assert "CLOSED" in notes[0]


def test_an_unconfirmed_closure_removes_nobody(tmp_path):
    """The operator is in this league. Deleting a rival needs evidence."""
    path = write(tmp_path, "ror_id,field,value,source,evidence_url,"
                 "confirmed_on,note\n"
                 "034pj3s87,closed,2025,rumour,,,\n")
    c = load_corrections(path)
    inst = institution(ror_id="034pj3s87", status=Status.PARTICIPANT)
    apply_corrections(inst, record(ror_id="034pj3s87"), c, ["KZ"])
    assert inst.status is Status.PARTICIPANT
    assert inst.exclusion_reasons == []


def test_a_closed_institution_is_not_given_a_domain(tmp_path):
    """Supplying an address would put it back in the index."""
    c = load_corrections(write(tmp_path, CLOSED + (
        "034pj3s87,domain,somewhere.kz,dns,https://dns.google/x,2026-08-11,\n")))
    inst = institution(ror_id="034pj3s87", status=Status.DEVELOPING)
    apply_corrections(inst, record(ror_id="034pj3s87"), c, ["KZ"],
                      resolution=lambda d: "nxdomain")
    assert inst.domain == ""
    assert inst.status is Status.INELIGIBLE


def test_a_domain_that_no_longer_exists_may_be_replaced(tmp_path):
    """Four cycle-0 universities had moved; ROR kept the old address."""
    path = write(tmp_path, "ror_id,field,value,source,evidence_url,"
                 "confirmed_on,note\n"
                 "0033gxm08,domain,wku.edu.kz,dns,https://dns.google/x,"
                 "2026-08-11,NXDOMAIN\n")
    c = load_corrections(path)
    inst = institution(ror_id="0033gxm08", domain="wksu.kz")
    apply_corrections(inst, record(ror_id="0033gxm08", domains=("wksu.kz",)),
                      c, ["KZ"], resolution=lambda d: "nxdomain")
    assert inst.domain == "wku.edu.kz"


def test_a_broken_zone_is_not_routed_around(tmp_path):
    """krmu.kz is registered and its own nameservers refuse. Theirs to fix."""
    path = write(tmp_path, "ror_id,field,value,source,evidence_url,"
                 "confirmed_on,note\n"
                 "034pj3s87,domain,elsewhere.kz,dns,https://dns.google/x,"
                 "2026-08-11,\n")
    c = load_corrections(path)
    inst = institution(ror_id="034pj3s87", domain="krmu.kz")
    apply_corrections(inst, record(ror_id="034pj3s87", domains=("krmu.kz",)),
                      c, ["KZ"], resolution=lambda d: "refused")
    assert inst.domain == "krmu.kz"


def test_without_a_resolver_a_live_domain_is_never_replaced(tmp_path):
    """The offline default stays strict: no DNS, no substitution."""
    path = write(tmp_path, "ror_id,field,value,source,evidence_url,"
                 "confirmed_on,note\n"
                 "0033gxm08,domain,wku.edu.kz,dns,https://dns.google/x,"
                 "2026-08-11,\n")
    c = load_corrections(path)
    inst = institution(ror_id="0033gxm08", domain="wksu.kz")
    apply_corrections(inst, record(ror_id="0033gxm08", domains=("wksu.kz",)),
                      c, ["KZ"])
    assert inst.domain == "wksu.kz"


def test_one_working_domain_may_not_be_swapped_for_an_unrelated_one(tmp_path):
    """Otherwise §14 d) becomes a matter of the operator's opinion."""
    path = write(tmp_path, "ror_id,field,value,source,evidence_url,"
                 "confirmed_on,note\n"
                 "05eze5936,domain,better.uz,dns,https://dns.google/x,"
                 "2026-08-11,\n")
    c = load_corrections(path)
    inst = institution(ror_id="05eze5936", domain="andmiedu.uz")
    apply_corrections(inst, record(ror_id="05eze5936",
                                   domains=("andmiedu.uz",)), c, ["UZ"])
    assert inst.domain == "andmiedu.uz"


def test_a_successor_is_never_applied_as_a_merge(tmp_path):
    """Merging into an uncollected successor deletes rather than moves."""
    path = write(tmp_path, "ror_id,field,value,source,evidence_url,"
                 "confirmed_on,note\n"
                 "05y74m987,successor,02z81jf86,ror,https://ror.org/05y74m987,"
                 "2026-08-11,merge\n")
    c = load_corrections(path)
    inst = institution(ror_id="05y74m987", status=Status.PARTICIPANT)
    apply_corrections(inst, record(ror_id="05y74m987"), c, ["KZ"])
    assert inst.status is Status.PARTICIPANT
    assert inst.ror_id == "05y74m987"


# ---------------------------------------------------------------------------
# The shipped file itself
# ---------------------------------------------------------------------------

def test_the_shipped_file_is_readable_and_fully_evidenced():
    from pathlib import Path
    path = Path(__file__).resolve().parent.parent / "data" / "ror_corrections.csv"
    if not path.exists():
        pytest.skip("no corrections file in this checkout")
    c = load_corrections(path)
    assert not c.problems
    assert not c.unconfirmed, "every shipped row must carry §22 evidence"
    assert c.domain_for("00megt644").value == "nammqi.uz"
    assert c.domain_for("04xc7z697").value == "nsumt.uz"
    assert c.successor_of("05y74m987").value == "02z81jf86"
    assert c.domain_for("0033gxm08").value == "wku.edu.kz"
    assert c.domain_for("03h8f2y52").value == "wkatu.edu.kz"
    assert c.domain_for("01k1ffv36").value == "tgfeu.tj"
    assert c.domain_for("02szhdk88").value == "mtgu.edu.kz"
    assert c.domain_for("034pj3s87") is None, (
        "krmu.kz is registered with broken nameservers, not moved"
    )
    assert c.closed("034pj3s87").value == "2025"
    assert c.domain_for("05y74m987").value == "ksu.edu.kz", (
        "ROR holds the domain on the successor record, not the one we store"
    )
