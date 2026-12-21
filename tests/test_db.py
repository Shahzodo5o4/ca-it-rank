"""Store, versioning and freeze — Nizom v5.1 §25 and Appendix 4 §4."""

from datetime import date
from pathlib import Path

import pytest

from catrank.db import Store, canonical_hash
from catrank.model import Institution, Provenance, RawInputs, Status

CONFIG = Path(__file__).resolve().parent.parent / "config"
CONFIG_FILES = [CONFIG / "indicators.yaml", CONFIG / "settings.yaml"]


@pytest.fixture
def store():
    with Store(":memory:", actor="test") as s:
        yield s


def test_raw_values_are_versioned_never_overwritten(store):
    prov = Provenance(source="openalex", source_version="2026-07-28")
    store.put_raw("c0", RawInputs("ror1", 5, {"P_OA": 100.0, "PALL": 200.0}, prov))
    store.put_raw("c0", RawInputs("ror1", 5, {"P_OA": 110.0, "PALL": 200.0}, prov))

    history = store.con.execute(
        """SELECT version, value FROM raw_values
           WHERE ror_id = 'ror1' AND input_name = 'P_OA' ORDER BY version"""
    ).fetchall()
    assert history == [(1, 100.0), (2, 110.0)], "the first value must survive"

    latest = store.latest_raw("c0")
    assert len(latest) == 1
    assert latest[0].values["P_OA"] == 110.0


def test_null_is_stored_as_unmeasurable_not_as_zero(store):
    store.put_raw("c0", RawInputs("ror1", 9, {"A1": None, "A2": 0.0, "A3": None}))
    values = store.latest_raw("c0")[0].values
    assert values["A1"] is None
    assert values["A2"] == 0.0
    assert values["A3"] is None


def test_freeze_records_a_hash_over_data_config_and_code(store):
    store.put_raw("c0", RawInputs("ror1", 5, {"P_OA": 100.0, "PALL": 200.0}))
    snap = store.freeze("c0", config_paths=CONFIG_FILES, code_version="v0.1.0")
    assert len(snap.sha256) == 64
    assert snap.row_count == 2
    assert store.verify(snap.snapshot_id, config_paths=CONFIG_FILES,
                        code_version="v0.1.0")


def test_verify_fails_when_the_data_changed_after_freezing(store):
    store.put_raw("c0", RawInputs("ror1", 5, {"P_OA": 100.0, "PALL": 200.0}))
    snap = store.freeze("c0", config_paths=CONFIG_FILES, code_version="v0.1.0")
    store.put_raw("c0", RawInputs("ror1", 5, {"P_OA": 999.0, "PALL": 200.0}))
    assert not store.verify(snap.snapshot_id, config_paths=CONFIG_FILES,
                            code_version="v0.1.0")


def test_verify_fails_when_the_code_version_changed(store):
    store.put_raw("c0", RawInputs("ror1", 5, {"P_OA": 100.0, "PALL": 200.0}))
    snap = store.freeze("c0", config_paths=CONFIG_FILES, code_version="v0.1.0")
    assert not store.verify(snap.snapshot_id, config_paths=CONFIG_FILES,
                            code_version="v0.2.0")


def test_freeze_is_deterministic_for_identical_input():
    """§29: two independent runs over the same data must agree."""
    hashes = []
    for _ in range(2):
        with Store(":memory:") as s:
            s.put_raw("c0", RawInputs("ror2", 5, {"PALL": 200.0, "P_OA": 100.0}))
            s.put_raw("c0", RawInputs("ror1", 5, {"P_OA": 100.0, "PALL": 200.0}))
            hashes.append(
                s.freeze("c0", config_paths=CONFIG_FILES, code_version="v0.1.0").sha256
            )
    assert hashes[0] == hashes[1]


def test_canonical_hash_ignores_key_order():
    assert canonical_hash({"a": 1, "b": 2}) == canonical_hash({"b": 2, "a": 1})


def test_every_write_leaves_an_audit_entry(store):
    store.put_institutions("c0", [
        Institution("ror1", "TATU", "UZ", status=Status.PARTICIPANT)
    ])
    store.put_raw("c0", RawInputs("ror1", 5, {"P_OA": 1.0, "PALL": 2.0}))
    store.freeze("c0", config_paths=CONFIG_FILES, code_version="v0.1.0")
    actions = [
        r[0] for r in store.con.execute("SELECT action FROM audit_log ORDER BY event_id").fetchall()
    ]
    assert "put_institutions" in actions
    assert "freeze" in actions


def test_developing_participants_are_stored_with_their_reasons(store):
    inst = Institution(
        "ror9", "Kichik universitet", "TJ", status=Status.DEVELOPING,
        exclusion_reasons=["TA=3<5", "IT share=8.1%<10%"],
    )
    store.put_institutions("c0", [inst])
    row = store.con.execute(
        "SELECT status, exclusion_reasons FROM institutions WHERE ror_id='ror9'"
    ).fetchone()
    assert row[0] == "developing_participant"
    assert "TA=3<5" in row[1]


def test_affiliation_registry_holds_name_variants(store):
    """§21: the registry the secretariat carries from cycle to cycle."""
    from datetime import date

    from catrank.connectors.ror import parse_record, registry_rows

    record = parse_record({
        "id": "https://ror.org/0326hme20",
        "names": [
            {"value": "Tashkent University of Information Technologies",
             "types": ["ror_display"]},
            {"value": "TATU", "types": ["acronym"]},
        ],
        "locations": [{"geonames_details": {"country_code": "UZ", "name": "Tashkent"}}],
        "types": ["education"],
        "domains": ["tuit.uz"],
        "status": "active",
    })
    for ror_id, variant, origin in registry_rows(record):
        store.con.execute(
            "INSERT OR REPLACE INTO affiliation_registry VALUES (?, ?, ?, ?)",
            [ror_id, variant, origin, date(2026, 8, 8)],
        )
    variants = {
        r[0] for r in store.con.execute(
            "SELECT variant FROM affiliation_registry WHERE ror_id = '0326hme20'"
        ).fetchall()
    }
    assert "TATU" in variants
    assert len(variants) == 2


def test_two_connectors_merge_into_one_indicator_without_clobbering(store):
    """Indicator 14 is filled by OpenAlex and ROR; order must not matter."""
    from catrank.model import RawInputs

    # OpenAlex writes the three criteria it measures.
    store.put_raw("c0", RawInputs("ror1", 14, {
        "orcid_share": 0.53, "doi_share": 0.99, "ror_in_affiliation": 0.90,
    }))
    # ROR writes only its own, afterwards.
    store.put_raw("c0", RawInputs("ror1", 14, {"ror_completeness": 0.75}))

    values = {r.indicator_id: r.values for r in store.latest_raw("c0")}[14]
    assert values == {
        "orcid_share": 0.53, "doi_share": 0.99,
        "ror_in_affiliation": 0.90, "ror_completeness": 0.75,
    }


def test_the_merge_is_order_independent(store):
    from catrank.model import RawInputs

    store.put_raw("c0", RawInputs("ror2", 14, {"ror_completeness": 0.75}))
    store.put_raw("c0", RawInputs("ror2", 14, {
        "orcid_share": 0.53, "doi_share": 0.99, "ror_in_affiliation": 0.90,
    }))
    values = {
        r.institution: r.values for r in store.latest_raw("c0") if r.indicator_id == 14
    }["ror2"]
    assert values["ror_completeness"] == 0.75, "ROR value survived the later write"
    assert values["orcid_share"] == 0.53


# ---------------------------------------------------------------------------
# §18: a branch must not be scored twice
# ---------------------------------------------------------------------------

def test_a_branch_left_over_from_an_earlier_run_stops_being_a_participant(tmp_path):
    """The store is append-only, so skipping a branch does not remove it.

    A run made before branch grouping existed wrote the branch as an ordinary
    participant. Later runs measure its publications inside the parent and
    skip it — but the old row survives, and a per-domain connector then fills
    in indicator 13 for it. The branch appears in the table as a university
    whose only measured pillar is its website, and its papers are counted
    twice.
    """
    from catrank.model import Status

    with Store(tmp_path / "c.duckdb", actor="t") as store:
        store.put_institutions("c0", [
            Institution(ror_id="tatu", name="TATU", country="UZ"),
            Institution(ror_id="samtuit", name="TATU Samarqand filiali",
                        country="UZ"),
        ])
        changed = store.absorb_institution("c0", "samtuit", "tatu",
                                           parent_name="TATU")
        assert changed == 1

        status, reasons = store.con.execute(
            "SELECT status, exclusion_reasons FROM institutions "
            "WHERE cycle_id = 'c0' AND ror_id = 'samtuit'"
        ).fetchone()
        assert status == Status.ABSORBED.value
        assert "TATU" in reasons and "§18" in reasons

        # The row is kept, not deleted: §42 requires the secretariat to be able
        # to explain why a university's branch is not listed.
        assert store.con.execute(
            "SELECT count(*) FROM institutions WHERE cycle_id = 'c0'"
        ).fetchone()[0] == 2

        # Idempotent — a second collection run does not re-log it.
        assert store.absorb_institution("c0", "samtuit", "tatu") == 0
        # And a branch that was never stored is not invented.
        assert store.absorb_institution("c0", "never_seen", "tatu") == 0


def test_an_absorbed_branch_is_not_a_scored_participant():
    from catrank.model import Status
    inst = Institution(ror_id="samtuit", name="filial", country="UZ",
                       status=Status.ABSORBED)
    assert not inst.scored


# ---------------------------------------------------------------------------
# §38: a zero nobody escapes is a broken source, not a finding
# ---------------------------------------------------------------------------

def test_an_input_that_is_zero_for_everyone_is_reported(capsys):
    """§38 turns missing into zero. Applied population-wide it hides a defect.

    Indicator 1's journal-quartile inputs are the live case: with no Scimago
    table an older collector wrote them as 0, the store is append-only, and
    --resume never revisits the institution — so the indicator keeps 14 points
    of the index while measuring half of what Appendix 3 defines.
    """
    import importlib.util
    from catrank.model import Provenance, RawInputs

    spec = importlib.util.spec_from_file_location(
        "run_cycle", Path(__file__).resolve().parent.parent / "scripts" / "run_cycle.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    prov = Provenance(source="test", collected_at=date(2026, 1, 1))
    institutions = [Institution(ror_id="a", name="A", country="UZ"),
                    Institution(ror_id="b", name="B", country="UZ")]
    raw = [
        RawInputs(institution=r, indicator_id=1, provenance=prov,
                  values={"P1": 3.0, "P3": 0.0, "P4": 0.0, "TA": 10.0})
        for r in ("a", "b")
    ]
    mod.report_dead_inputs(raw, institutions)
    out = capsys.readouterr().out
    assert "P3" in out and "P4" in out
    assert "P1" not in out, "an input somebody has is not flagged"
    assert "TA" not in out, "denominators are not inputs in this sense"


def test_nothing_is_reported_when_every_input_has_a_nonzero_somewhere(capsys):
    import importlib.util
    from catrank.model import Provenance, RawInputs

    spec = importlib.util.spec_from_file_location(
        "run_cycle", Path(__file__).resolve().parent.parent / "scripts" / "run_cycle.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    prov = Provenance(source="test", collected_at=date(2026, 1, 1))
    institutions = [Institution(ror_id="a", name="A", country="UZ"),
                    Institution(ror_id="b", name="B", country="UZ")]
    raw = [
        RawInputs(institution="a", indicator_id=1, provenance=prov,
                  values={"P3": 0.0, "TA": 10.0}),
        RawInputs(institution="b", indicator_id=1, provenance=prov,
                  values={"P3": 2.0, "TA": 10.0}),
    ]
    mod.report_dead_inputs(raw, institutions)
    assert capsys.readouterr().out == ""


# ---------------------------------------------------------------------------
# No connector owns the whole institution row
# ---------------------------------------------------------------------------

def test_a_later_writer_does_not_blank_what_it_does_not_know(tmp_path):
    """Domains come from ROR; the OpenAlex collector passes an empty string.

    Whole-row replacement wiped the domain of 168 of 169 universities on the
    next collection. Nothing errored and no count changed — the next web scan
    would simply have found nothing to scan and recorded indicator 13 as
    unmeasured for the entire region.
    """
    with Store(tmp_path / "c.duckdb", actor="t") as store:
        store.put_institutions("c0", [
            Institution(ror_id="a", name="A", country="UZ", openalex_id="I1"),
        ])
        # ROR fills in the domain it knows.
        store.put_institutions("c0", [
            Institution(ror_id="a", name="A", country="UZ", domain="a.uz"),
        ])
        # OpenAlex runs again with fresh counts and no domain.
        store.put_institutions("c0", [
            Institution(ror_id="a", name="A", country="UZ", openalex_id="I1",
                        ta=10, pall=100),
        ])
        domain, openalex_id, ta = store.con.execute(
            "SELECT domain, openalex_id, ta FROM institutions "
            "WHERE cycle_id = 'c0' AND ror_id = 'a'"
        ).fetchone()
        assert domain == "a.uz", "the domain survives a collector that lacks it"
        assert openalex_id == "I1"
        assert ta == 10, "and the counts the collector does own are updated"


def test_a_new_value_still_wins_over_the_stored_one(tmp_path):
    """Merging must not freeze a field at its first value."""
    with Store(tmp_path / "c.duckdb", actor="t") as store:
        store.put_institutions("c0", [
            Institution(ror_id="a", name="A", country="UZ", domain="old.uz")])
        store.put_institutions("c0", [
            Institution(ror_id="a", name="A", country="UZ", domain="new.uz")])
        assert store.con.execute(
            "SELECT domain FROM institutions WHERE ror_id = 'a'"
        ).fetchone()[0] == "new.uz"


def test_merging_can_be_switched_off(tmp_path):
    """A deliberate correction has to be able to clear a field."""
    with Store(tmp_path / "c.duckdb", actor="t") as store:
        store.put_institutions("c0", [
            Institution(ror_id="a", name="A", country="UZ", domain="wrong.uz")])
        store.put_institutions("c0", [
            Institution(ror_id="a", name="A", country="UZ")], merge=False)
        assert store.con.execute(
            "SELECT domain FROM institutions WHERE ror_id = 'a'"
        ).fetchone()[0] == ""


def test_the_freeze_hash_covers_who_is_in_the_league(tmp_path):
    """Status decides who enters Kref, so it decides everyone's score.

    Hashing only raw_values let two genuinely different cycles carry the same
    SHA-256: enriching from ROR moved ten universities to ineligible, took the
    league from 112 to 102, and left the snapshot hash byte-identical. §25
    would have certified them as the same dataset and §29's verification would
    have passed.
    """
    from catrank.model import Status

    configs = [tmp_path / "c.yaml"]
    configs[0].write_text("x: 1", encoding="utf-8")

    with Store(tmp_path / "c.duckdb", actor="t") as store:
        store.put_institutions("c0", [
            Institution(ror_id="a", name="A", country="UZ", ta=10, pall=50),
            Institution(ror_id="b", name="B", country="UZ", ta=10, pall=50),
        ])
        before = store.freeze("c0", config_paths=configs, code_version="v1")

        # Same raw values; one university leaves the league.
        store.put_institutions("c0", [
            Institution(ror_id="b", name="B", country="UZ", ta=10, pall=50,
                        status=Status.INELIGIBLE),
        ])
        after = store.freeze("c0", config_paths=configs, code_version="v1")

    assert before.sha256 != after.sha256, (
        "a changed league must change the hash"
    )


def test_a_confirmed_zero_stops_being_a_warning(capsys, tmp_path):
    """A warning that repeats every cycle with a known cause trains the reader
    to skim the whole section, including the line that matters."""
    import importlib.util
    from catrank.model import Provenance, RawInputs

    spec = importlib.util.spec_from_file_location(
        "run_cycle2", Path(__file__).resolve().parent.parent / "scripts" / "run_cycle.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    register = tmp_path / "confirmed_zeros.csv"
    register.write_text(
        "indicator,input,finding,checked_on\n"
        "4,C1,no CORE A* papers in the region,2026-08-11\n",
        encoding="utf-8")
    mod.CONFIRMED_ZEROS = register

    prov = Provenance(source="test", collected_at=date(2026, 1, 1))
    institutions = [Institution(ror_id="a", name="A", country="UZ")]
    raw = [RawInputs(institution="a", indicator_id=4,
                     values={"C1": 0.0, "C2": 0.0, "TA": 10.0}, provenance=prov)]

    mod.report_dead_inputs(raw, institutions)
    out = capsys.readouterr().out
    assert "investigated and confirmed" in out
    assert "no CORE A* papers" in out
    # C2 was not recorded, so it is still an open question.
    assert "WARNING" in out and "C2" in out


def test_half_a_league_measured_differently_is_reported(capsys, tmp_path):
    """The self-citation pass can be cut short by the source's daily quota.

    The store then holds a mixture: some universities scored on citations net
    of their own, the rest on gross. Both are just numbers in the C column, so
    the arithmetic cannot see it — but the ones that were reached are the ones
    penalised, and indicator 2 carries 14.4 points.
    """
    import importlib.util
    from catrank.model import Provenance, RawInputs

    spec = importlib.util.spec_from_file_location(
        "run_cycle3", Path(__file__).resolve().parent.parent / "scripts" / "run_cycle.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    net = Provenance(source="openalex", collected_at=date(2026, 1, 1))
    gross = Provenance(source="openalex", collected_at=date(2026, 1, 1),
                       note="self-citations not excluded from indicator 2: "
                            "the second pass was disabled")
    institutions = [Institution(ror_id="a", name="A", country="UZ"),
                    Institution(ror_id="b", name="B", country="UZ")]
    raw = [
        RawInputs(institution="a", indicator_id=2,
                  values={"C": 100.0, "TA": 10.0}, provenance=net),
        RawInputs(institution="b", indicator_id=2,
                  values={"C": 100.0, "TA": 10.0}, provenance=gross),
    ]
    mod.report_mixed_treatment(raw, institutions)
    out = capsys.readouterr().out
    assert "measured two different ways" in out


def test_a_declared_publication_bar_is_actually_enforced(capsys, tmp_path):
    """The register already claimed one, and nothing acted on it.

    data/confirmed_zeros.csv carried the sentence "§42 bars publication until
    this register is filled" for indicator 7's S2. The cycle printed it under
    "investigated and confirmed" and went on to write its results. A rule
    stated in a data file and enforced nowhere is a note that reads like a
    rule, which is the more dangerous of the two.
    """
    import importlib.util
    from catrank.model import Institution, RawInputs

    spec = importlib.util.spec_from_file_location(
        "run_cycle5",
        Path(__file__).resolve().parent.parent / "scripts" / "run_cycle.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    reg = tmp_path / "zeros.csv"
    reg.write_text(
        "indicator,input,finding,checked_on,bars_publication\n"
        "7,S2,no declared accounts,2026-08-11,yes\n"
        "4,C1,no A* papers in the region,2026-08-11,no\n",
        encoding="utf-8")
    mod.CONFIRMED_ZEROS = reg

    league = [Institution(ror_id="a", name="A", country="UZ")]

    # Still uniformly zero: the bar holds.
    mod.report_publication_bars(
        [RawInputs("a", 7, {"S1": 1.0, "S2": 0.0, "TA": 10.0}),
         RawInputs("a", 4, {"C1": 0.0, "TA": 10.0})], league)
    out = capsys.readouterr().out
    assert "STOP" in out and "indicator 7 / S2" in out
    assert "C1" not in out, "a finding not marked as barring must not stop the run"

    # One university declares: the bar lifts by itself.
    mod.report_publication_bars(
        [RawInputs("a", 7, {"S1": 1.0, "S2": 2.0, "TA": 10.0})], league)
    assert "STOP" not in capsys.readouterr().out


def test_the_shipped_register_parses_and_its_bars_are_readable():
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "run_cycle6",
        Path(__file__).resolve().parent.parent / "scripts" / "run_cycle.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    found = mod.load_confirmed_zeros(mod.CONFIRMED_ZEROS)
    if not found:
        pytest.skip("no confirmed-findings register in this checkout")
    assert found[(7, "S2")].bars_publication is True
    assert found[(4, "C1")].bars_publication is False
    assert found[(13, "eduroam")].bars_publication is False


def test_the_note_survives_a_round_trip_through_the_store(tmp_path):
    """The test above passed for weeks while the guard was dead.

    It called the reporting function with hand-built objects and never went
    through ``latest_raw``, which selected four columns and returned rows with
    no provenance at all. Every row came back looking identically measured, the
    §42 bar never fired, and the store held 16 gross and 96 net values while
    the cycle reported itself fit to publish. So this one goes through the
    store, which is the only path the real run takes.
    """
    from catrank.model import Provenance, RawInputs

    with Store(tmp_path / "s.duckdb", actor="t") as store:
        store.put_raw("c", RawInputs(
            institution="a", indicator_id=2,
            values={"C": 100.0, "TA": 10.0},
            provenance=Provenance(source="openalex")))
        store.put_raw("c", RawInputs(
            institution="b", indicator_id=2,
            values={"C": 100.0, "TA": 10.0},
            provenance=Provenance(
                source="openalex",
                note="self-citations not excluded from indicator 2")))
        back = {r.institution: r for r in store.latest_raw("c")}

    assert back["a"].provenance is not None, "provenance must survive the store"
    assert "self-citations not excluded" in back["b"].provenance.note
    assert "self-citations not excluded" not in back["a"].provenance.note


def test_the_publication_bar_fires_on_data_read_back_from_the_store(capsys,
                                                                    tmp_path):
    """End to end: write a mixed league, read it back, expect the STOP."""
    import importlib.util
    from catrank.model import Institution, Provenance, RawInputs

    spec = importlib.util.spec_from_file_location(
        "run_cycle4",
        Path(__file__).resolve().parent.parent / "scripts" / "run_cycle.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    with Store(tmp_path / "s.duckdb", actor="t") as store:
        store.put_raw("c", RawInputs(
            institution="a", indicator_id=2,
            values={"C": 100.0, "TA": 10.0},
            provenance=Provenance(source="openalex")))
        store.put_raw("c", RawInputs(
            institution="b", indicator_id=2,
            values={"C": 100.0, "TA": 10.0},
            provenance=Provenance(
                source="openalex",
                note="self-citations not excluded from indicator 2")))
        raw = store.latest_raw("c")

    mod.report_mixed_treatment(raw, [
        Institution(ror_id="a", name="A", country="UZ"),
        Institution(ror_id="b", name="B", country="UZ"),
    ])
    out = capsys.readouterr().out
    assert "measured two different ways" in out
    assert "§42 bars publication" in out


def test_a_uniformly_measured_league_says_nothing(capsys, tmp_path):
    import importlib.util
    from catrank.model import Provenance, RawInputs

    spec = importlib.util.spec_from_file_location(
        "run_cycle4", Path(__file__).resolve().parent.parent / "scripts" / "run_cycle.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    prov = Provenance(source="openalex", collected_at=date(2026, 1, 1))
    institutions = [Institution(ror_id="a", name="A", country="UZ")]
    raw = [RawInputs(institution="a", indicator_id=2,
                     values={"C": 100.0, "TA": 10.0}, provenance=prov)]
    mod.report_mixed_treatment(raw, institutions)
    assert capsys.readouterr().out == ""


def test_a_merge_carries_the_domain_across(tmp_path):
    """§18 says these are one university, so the address moves with the works.

    Two renamed universities came out of a collection carrying 516 and 103
    publications and no domain: ROR had minted a fresh record for the new name
    without one, and the predecessor — which had a verified domain — was being
    retired in the same step. Left alone, both would have failed the §14 d)
    screen on the next enrichment and taken 619 publications out of the league.
    """
    from catrank.model import Institution, Status

    with Store(tmp_path / "m.duckdb", actor="t") as store:
        store.put_institutions("c", [
            Institution(ror_id="old", name="Old Institute", country="UZ",
                        domain="ferpi.uz", status=Status.PARTICIPANT),
            Institution(ror_id="new", name="New University", country="UZ",
                        domain="", status=Status.PARTICIPANT),
        ])
        store.absorb_institution("c", "old", "new", parent_name="New University")
        rows = dict(store.con.execute(
            "SELECT ror_id, domain FROM institutions WHERE cycle_id = 'c'"
        ).fetchall())

    assert rows["new"] == "ferpi.uz", "the successor must be scannable"
    assert rows["old"] == "ferpi.uz", "the retired row keeps its own history"


def test_a_live_domain_is_never_overwritten_by_a_retired_one(tmp_path):
    from catrank.model import Institution, Status

    with Store(tmp_path / "m2.duckdb", actor="t") as store:
        store.put_institutions("c", [
            Institution(ror_id="old", name="Old", country="UZ",
                        domain="old.uz", status=Status.PARTICIPANT),
            Institution(ror_id="new", name="New", country="UZ",
                        domain="new.uz", status=Status.PARTICIPANT),
        ])
        store.absorb_institution("c", "old", "new", parent_name="New")
        domain = store.con.execute(
            "SELECT domain FROM institutions WHERE cycle_id='c' AND ror_id='new'"
        ).fetchone()[0]
    assert domain == "new.uz"


def test_a_domain_is_repaired_even_when_the_merge_already_happened(tmp_path):
    """Absorbing is idempotent; the repair must not be skipped along with it."""
    from catrank.model import Institution, Status

    with Store(tmp_path / "m3.duckdb", actor="t") as store:
        store.put_institutions("c", [
            Institution(ror_id="old", name="Old", country="UZ",
                        domain="ferpi.uz", status=Status.ABSORBED),
            Institution(ror_id="new", name="New", country="UZ",
                        domain="", status=Status.PARTICIPANT),
        ])
        changed = store.absorb_institution("c", "old", "new", parent_name="New")
        domain = store.con.execute(
            "SELECT domain FROM institutions WHERE cycle_id='c' AND ror_id='new'"
        ).fetchone()[0]
    assert changed == 0, "already absorbed, so no status change"
    assert domain == "ferpi.uz", "but the domain still had to move"


def test_a_branch_scored_beside_its_parent_is_named(capsys):
    """§18's grouping works from ROR relationships. When ROR has none, a
    branch enters the league on its own and its publications may be counted
    twice — once under the branch, once under the parent."""
    import importlib.util
    from catrank.model import Institution, Status

    spec = importlib.util.spec_from_file_location(
        "run_cycle_br",
        Path(__file__).resolve().parent.parent / "scripts" / "run_cycle.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    mod.report_branch_like_participants([
        Institution(ror_id="01mk88r89",
                    name="Jizzakh branch of the National University of Uzbekistan",
                    country="UZ", status=Status.PARTICIPANT, pall=41),
        Institution(ror_id="ok", name="National University of Uzbekistan",
                    country="UZ", status=Status.PARTICIPANT, pall=1720),
        # Absorbed already: correctly handled, must not be reported again.
        Institution(ror_id="gone", name="Samarqand filiali", country="UZ",
                    status=Status.ABSORBED, pall=22),
    ])
    out = capsys.readouterr().out
    assert "01mk88r89" in out
    assert "National University of Uzbekistan\n" not in out.replace(
        "Jizzakh branch of the National University of Uzbekistan", "")
    assert "gone" not in out


def test_nothing_is_said_when_no_branch_is_scored(capsys):
    import importlib.util
    from catrank.model import Institution, Status

    spec = importlib.util.spec_from_file_location(
        "run_cycle_br2",
        Path(__file__).resolve().parent.parent / "scripts" / "run_cycle.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    mod.report_branch_like_participants([
        Institution(ror_id="a", name="Tashkent State Technical University",
                    country="UZ", status=Status.PARTICIPANT, pall=1026),
    ])
    assert capsys.readouterr().out == ""
