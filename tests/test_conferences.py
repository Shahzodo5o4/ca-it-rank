"""CORE conference ranking — Nizom v5.1 Appendix 3, indicator 4.

Indicator 4 is a reward, which reverses the direction of caution used
everywhere else in this codebase. A missing register must not penalise a
university — but a loose match must not *pay* one either, because the points
come out of the same fixed scale everyone else is measured on.
"""

from __future__ import annotations

from catrank.connectors.conferences import (
    CoreRanking, acronym_of, load_core_ranking, normalise_title,
    significant_words,
)


def write(tmp_path, text, name="core.csv"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# Normalisation
# ---------------------------------------------------------------------------

def test_a_year_and_ordinal_do_not_change_the_venue():
    """OpenAlex names an instance; CORE ranks the series."""
    core = normalise_title("International Conference on Software Engineering")
    assert normalise_title(
        "2021 43rd International Conference on Software Engineering") == core
    assert normalise_title(
        "Proceedings of the International Conference on Software Engineering"
    ) == core


def test_a_trailing_acronym_is_not_part_of_the_title():
    assert normalise_title(
        "International Conference on Software Engineering (ICSE)"
    ) == normalise_title("International Conference on Software Engineering")


def test_the_acronym_is_read_from_the_trailing_parentheses():
    assert acronym_of("2021 Something Conference (ICISCT)") == "ICISCT"
    assert acronym_of("Conference without one") == ""


def test_generic_conference_words_do_not_count_as_evidence():
    """Otherwise "International Conference" alone would confirm any match."""
    words = significant_words("2021 IEEE International Conference on Robotics")
    assert "robotics" in words
    assert "international" not in words and "conference" not in words


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------

def test_a_headerless_export_is_read(tmp_path):
    path = write(tmp_path,
                 "1,International Conference on Software Engineering,ICSE,CORE2023,A*,4612\n"
                 "2,Very Small Workshop,VSW,CORE2023,C,4612\n")
    core = load_core_ranking(path)
    assert core.available
    assert len(core) == 1, "only ranked venues are kept"
    assert core.rank_of("International Conference on Software Engineering") == "A*"
    assert core.rank_of("Very Small Workshop") is None


def test_a_headed_export_is_read_too(tmp_path):
    path = write(tmp_path,
                 "id,title,acronym,source,rank,for\n"
                 "1,Neural Information Processing Systems,NeurIPS,CORE2023,A*,4611\n")
    assert load_core_ranking(path).rank_of(
        "Neural Information Processing Systems") == "A*"


def test_a_missing_file_is_not_an_error():
    assert not load_core_ranking(None).available
    assert not load_core_ranking("does/not/exist.csv").available


# ---------------------------------------------------------------------------
# Matching: a wrong match pays a university out of everyone else's scale
# ---------------------------------------------------------------------------

def ranking():
    return CoreRanking(
        by_title={normalise_title("International Conference on Robotics and Automation"): "A*"},
        by_acronym={"ICRA": ("A*", "International Conference on Robotics and Automation")},
        source="test",
    )


def test_an_instance_of_a_ranked_series_matches():
    assert ranking().rank_of(
        "2022 IEEE International Conference on Robotics and Automation (ICRA)"
    ) == "A*"


def test_an_acronym_alone_is_not_enough():
    """Acronyms collide across fields.

    "ICRA" is also the International Conference on Regional Anaesthesia. A
    match on the letters alone would award a medical school 8x weighted points
    for a paper that has nothing to do with the ranked venue.
    """
    assert ranking().rank_of(
        "2022 International Conference on Regional Anaesthesia (ICRA)"
    ) is None


def test_an_unranked_venue_is_not_a_match():
    assert ranking().rank_of(
        "2021 International Conference on Information Science and "
        "Communications Technologies (ICISCT)"
    ) is None


def test_an_empty_ranking_matches_nothing():
    empty = CoreRanking()
    assert not empty.available
    assert empty.rank_of("International Conference on Robotics and Automation") is None


# ---------------------------------------------------------------------------
# What the connector writes
# ---------------------------------------------------------------------------

def measurement(**kw):
    from catrank.connectors.openalex import InstitutionMeasurement
    m = InstitutionMeasurement(ror_id="r", openalex_id="I1", name="U", country="UZ")
    m.ta = 10
    m.pall = 100
    m.p_total_before_exclusions = 100
    for key, value in kw.items():
        setattr(m, key, value)
    return m


def rows_for(m):
    from datetime import date
    from catrank.connectors.openalex import to_raw_inputs
    return {r.indicator_id: r for r in to_raw_inputs(m, collected_at=date(2026, 1, 1))}


# Since the 13-indicator revision, indicator 4 is overall productivity
# (PALL / TA). CORE conference counts no longer feed any indicator, so the
# ranking being loaded or not must not change what is written.

def test_indicator_4_is_pall_over_ta_when_a_ranking_was_loaded():
    row = rows_for(measurement(core_available=True, c1=1, c2=2, c3=3))[4]
    assert row.values == {"PALL": 100.0, "TA": 10.0}


def test_indicator_4_is_written_without_a_ranking_too():
    row = rows_for(measurement(core_available=False))[4]
    assert row.values == {"PALL": 100.0, "TA": 10.0}


def test_conference_counts_do_not_leak_into_any_indicator():
    rows = rows_for(measurement(core_available=True, c1=1, c2=2, c3=3))
    for row in rows.values():
        assert not {"C1", "C2", "C3"} & set(row.values)


# ---------------------------------------------------------------------------
# The export's shape is not a contract
# ---------------------------------------------------------------------------

def test_columns_are_found_by_content_not_position(tmp_path):
    """The portal has shipped more than one column order.

    A fixed index landing on the wrong column yields an empty ranking, which
    reads as "the region has no ranked conferences" — a claim about Central
    Asia — rather than "we could not parse the file", a claim about us.
    """
    # rank and edition swapped relative to the usual order
    path = write(tmp_path,
                 "1,International Conference on Software Engineering,ICSE,A*,CORE2023\n"
                 "2,Some Other Conference,SOC,B,CORE2023\n"
                 "3,Third Conference,TC,C,CORE2023\n"
                 "4,Fourth Conference,FC,A,CORE2023\n")
    core = load_core_ranking(path)
    assert core.rank_of("International Conference on Software Engineering") == "A*"
    assert core.edition == "CORE2023"


def test_a_file_with_no_rank_column_is_reported_not_silently_empty(tmp_path):
    path = write(tmp_path, "1,Some Conference,SC,2023,notes\n"
                           "2,Another Conference,AC,2024,notes\n")
    core = load_core_ranking(path)
    assert not core.available
    assert "no column holds CORE ranks" in core.source


def test_the_lower_tiers_are_not_treated_as_ranked(tmp_path):
    """Australasian B and C carry no points under Appendix 3."""
    path = write(tmp_path,
                 "1,Alpha Conference,AC,CORE2023,A*\n"
                 "2,Beta Conference,BC,CORE2023,Australasian B\n"
                 "3,Gamma Conference,GC,CORE2023,C\n"
                 "4,Delta Conference,DC,CORE2023,Unranked\n")
    core = load_core_ranking(path)
    assert len(core) == 1
    assert core.rank_of("Beta Conference") is None
    assert core.rank_of("Gamma Conference") is None


# ---------------------------------------------------------------------------
# One edition per publication year, same rule as Scimago
# ---------------------------------------------------------------------------

def core_file(tmp_path, edition_year, rows):
    lines = [f"{n},{title},{acr},CORE{edition_year},{rank},4612"
             for n, (title, acr, rank) in enumerate(rows, 1)]
    path = tmp_path / f"core_ranking_{edition_year}.csv"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def test_a_paper_is_judged_by_the_edition_in_force_when_it_appeared(tmp_path):
    """Judging a 2021 paper by CORE2023 uses information that did not exist."""
    from catrank.connectors.conferences import load_core_by_year

    paths = [
        core_file(tmp_path, 2021, [("Promising Conference", "PC", "B"),
                                   ("Other Conference", "OC", "C"),
                                   ("Third Conference", "TC", "A")]),
        core_file(tmp_path, 2023, [("Promising Conference", "PC", "A*"),
                                   ("Other Conference", "OC", "C"),
                                   ("Third Conference", "TC", "A")]),
    ]
    core = load_core_by_year(paths)
    assert core.rank_of("Promising Conference", 2021) == "B"
    assert core.rank_of("Promising Conference", 2024) == "A*"


def test_an_edition_governs_until_the_next_one(tmp_path):
    """CORE does not publish annually: 2021 and 2023 cover 2021-2025."""
    from catrank.connectors.conferences import load_core_by_year

    paths = [
        core_file(tmp_path, 2021, [("Alpha", "A", "A*"), ("Beta", "B", "B"),
                                   ("Gamma", "G", "C")]),
        core_file(tmp_path, 2023, [("Alpha", "A", "B"), ("Beta", "B", "B"),
                                   ("Gamma", "G", "C")]),
    ]
    core = load_core_by_year(paths)
    assert core.rank_of("Alpha", 2021) == "A*"
    assert core.rank_of("Alpha", 2022) == "A*", "still governed by CORE2021"
    assert core.rank_of("Alpha", 2023) == "B"
    assert core.rank_of("Alpha", 2025) == "B", "still governed by CORE2023"


def test_a_paper_older_than_every_edition_uses_the_earliest(tmp_path):
    from catrank.connectors.conferences import load_core_by_year

    paths = [core_file(tmp_path, 2023, [("Alpha", "A", "A*"),
                                        ("Beta", "B", "B"),
                                        ("Gamma", "G", "C")])]
    core = load_core_by_year(paths)
    assert core.rank_of("Alpha", 2021) == "A*"
    assert core.substitutions == {2021: 2023}
    assert any("2021: governed by CORE2023" in n for n in core.notes())


def test_the_edition_year_comes_from_the_file_not_its_name(tmp_path):
    """A mis-named file must not be read as the wrong year."""
    from catrank.connectors.conferences import load_core_by_year

    path = tmp_path / "core_ranking_1999.csv"
    path.write_text("1,Alpha,A,CORE2023,A*,1\n2,Beta,B,CORE2023,B,1\n"
                    "3,Gamma,G,CORE2023,C,1\n", encoding="utf-8")
    core = load_core_by_year([path])
    assert core.years == [2023]


def test_an_edition_published_after_the_period_never_governs(tmp_path):
    """CORE2026 came out after every paper in a 2021-2025 window.

    Using it would be the mistake this whole time-matching rule exists to
    prevent: judging a past decision by information that did not exist when it
    was made.
    """
    from catrank.connectors.conferences import load_core_by_year

    paths = [
        core_file(tmp_path, 2023, [("Alpha", "A", "B"), ("Beta", "B", "B"),
                                   ("Gamma", "G", "C")]),
        core_file(tmp_path, 2026, [("Alpha", "A", "A*"), ("Beta", "B", "B"),
                                   ("Gamma", "G", "C")]),
    ]
    core = load_core_by_year(paths)
    assert core.years == [2023, 2026]
    for year in range(2021, 2026):
        assert core.rank_of("Alpha", year) == "B", (
            f"{year} must not be judged by CORE2026")
    # It is the right edition once the reporting year catches up.
    assert core.rank_of("Alpha", 2026) == "A*"


# ---------------------------------------------------------------------------
# The names OpenAlex actually supplies, not the names CORE publishes
# ---------------------------------------------------------------------------

def core_table():
    from pathlib import Path

    from catrank.connectors.conferences import load_core_ranking

    path = Path(__file__).resolve().parent.parent / "data" / "core_ranking_2023.csv"
    if not path.exists():
        import pytest as _pt
        _pt.skip("no CORE table in this checkout")
    return load_core_ranking(path)


def test_an_edition_number_in_the_middle_no_longer_hides_the_conference():
    """CORE lists 'IEEE Vehicular Technology Conference'. OpenAlex writes
    '2022 IEEE 96th Vehicular Technology Conference (VTC2022-Fall)'.

    The leading-noise rule only reached a year or ordinal at the very front, so
    the '96th' survived normalisation and a B-ranked conference read as
    unranked. Six of the region's conference papers sat behind that one word.
    """
    core = core_table()
    canonical = "IEEE Vehicular Technology Conference"
    as_openalex = "2022 IEEE 96th Vehicular Technology Conference (VTC2022-Fall)"
    assert core.rank_of(canonical) == "B"
    assert core.rank_of(as_openalex) == core.rank_of(canonical)


def test_a_decorated_acronym_falls_back_to_its_letters():
    from catrank.connectors.conferences import acronyms_of

    assert acronyms_of("... (VTC2022-Fall)") == ["VTC2022FALL", "VTC"]
    assert acronyms_of("... (CVPR)") == ["CVPR"]
    assert acronyms_of("no parenthesis here") == []


def test_the_region_s_own_conferences_still_do_not_match():
    """The point of the fix is to find real venues, not to manufacture them.

    These four carry 269 of the region's 525 conference papers and none is a
    CORE-assessed conference: a university's own event, a proceedings series
    that publishes any subject, a regional meeting, and an energy conference.
    """
    core = core_table()
    for venue in [
        "2021 International Conference on Information Science and "
        "Communications Technologies",
        "IOP Conference Series Earth and Environmental Science",
        "2021 IEEE International Conference on Smart Information Systems "
        "and Technologies",
        "2022 IEEE 7th International Energy Conference (ENERGYCON)",
    ]:
        assert core.rank_of(venue) is None, f"false positive on {venue!r}"


def test_the_two_shared_word_guard_survives_the_acronym_fallback():
    """Shortening an acronym makes collisions easier, so the cross-check has
    to hold. ICRA is Robotics and Automation, and also Regional Anaesthesia."""
    from catrank.connectors.conferences import CoreRanking

    table = CoreRanking(
        by_title={},
        by_acronym={"ICRA": ("A*", "IEEE International Conference on Robotics "
                             "and Automation")},
    )
    assert table.rank_of("Congress on Regional Anaesthesia (ICRA2024)") is None
    assert table.rank_of(
        "2024 IEEE International Conference on Robotics and Automation "
        "(ICRA2024)") == "A*"
