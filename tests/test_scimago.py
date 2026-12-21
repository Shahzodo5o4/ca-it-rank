"""Scimago journal table — Nizom v5.1 Appendix 3, indicators 1 and 6."""

from __future__ import annotations

from catrank.connectors.scimago import load_scimago

def test_a_discontinued_title_is_recognised(tmp_path):
    """Scimago appends "(discontinued)" to the TITLE, not to a status column.

    Reading only the status columns produced D = 0 for every university in the
    region — one of indicator 6's three inputs silently dead, and
    indistinguishable from a region whose journals had never been delisted.
    """
    path = tmp_path / "scimagojr_2025.csv"
    path.write_text(
        'Rank;Sourceid;Title;Type;Issn;SJR Best Quartile;Coverage\n'
        '1;1;"Live Journal";journal;"1111-1111";Q1;"2000-2025"\n'
        '2;2;"Dead Journal (discontinued)";journal;"2222-2222";Q3;"1998-2020"\n',
        encoding="utf-8")
    table = load_scimago(path)
    assert table.is_discontinued(["2222-2222"])
    assert not table.is_discontinued(["1111-1111"])
    assert table.quartile(["2222-2222"]) == 3, (
        "a delisted journal keeps its quartile: indicator 1 still counts the "
        "article, indicator 6 records the delisting separately"
    )


# ---------------------------------------------------------------------------
# One edition per publication year
# ---------------------------------------------------------------------------

def edition(tmp_path, year, rows):
    """rows: list of (title, issn, quartile-or-None-for-discontinued)."""
    lines = ["Rank;Sourceid;Title;Type;Issn;SJR Best Quartile;Coverage"]
    for n, (title, issn, quartile) in enumerate(rows, 1):
        q = quartile or "-"
        lines.append(f'{n};{n};"{title}";journal;"{issn}";{q};"2000-{year}"')
    path = tmp_path / f"scimagojr_{year}.csv"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def test_a_paper_is_judged_by_the_edition_in_force_when_it_appeared(tmp_path):
    """A journal that fell from Q1 to Q3 must not retroactively demote a 2021
    paper. The author could not have known, and the error runs one way: they
    are charged for the venue's later decline."""
    from catrank.connectors.scimago import load_scimago_by_year

    paths = {
        2021: edition(tmp_path, 2021, [("Rising Journal", "1111-1111", "Q1")]),
        2025: edition(tmp_path, 2025, [("Rising Journal", "1111-1111", "Q3")]),
    }
    table = load_scimago_by_year(paths)
    assert table.quartile(["1111-1111"], 2021) == 1
    assert table.quartile(["1111-1111"], 2025) == 3


def test_a_later_delisting_does_not_reach_back(tmp_path):
    """§23 b) with a coefficient of 2, applied to a choice that was sound."""
    from catrank.connectors.scimago import load_scimago_by_year

    paths = {
        2021: edition(tmp_path, 2021, [("Fine Journal", "2222-2222", "Q2")]),
        2025: edition(tmp_path, 2025,
                      [("Fine Journal (discontinued)", "2222-2222", "Q2")]),
    }
    table = load_scimago_by_year(paths)
    assert not table.is_discontinued(["2222-2222"], 2021)
    assert table.is_discontinued(["2222-2222"], 2025)


def test_a_missing_year_falls_back_to_the_nearest_and_says_so(tmp_path):
    from catrank.connectors.scimago import load_scimago_by_year

    paths = {2025: edition(tmp_path, 2025, [("Only Journal", "3333-3333", "Q1")])}
    table = load_scimago_by_year(paths)
    assert table.quartile(["3333-3333"], 2021) == 1
    assert table.substitutions == {2021: 2025}
    assert any("2021: no edition, used 2025" in n for n in table.notes())


def test_a_single_edition_still_works(tmp_path):
    """The one-file case must keep working; per-year is an improvement, not a
    precondition."""
    from catrank.connectors.scimago import load_scimago, single_year

    path = edition(tmp_path, 2025, [("Journal", "4444-4444", "Q2")])
    table = single_year(load_scimago(path))
    assert table.available
    assert table.quartile(["4444-4444"], 2023) == 2


def test_no_edition_at_all_resolves_nothing(tmp_path):
    from catrank.connectors.scimago import load_scimago_by_year

    table = load_scimago_by_year({2025: tmp_path / "absent.csv"})
    assert not table.available
    assert table.quartile(["1111-1111"], 2021) is None
