"""The attributed-works list — Nizom v5.1 §43, §47, §24.

§43 publishes the full DOI list per university beside the counts, and §47's
first ground of appeal is that a work the university does not own was linked
to it. Neither is possible from a counter, and until this table existed the
index could report that a university had 412 publications without being able
to say which — including for the Rating Operator's own record, which §28
requires to be auditable to the same standard.
"""

from __future__ import annotations

from catrank.db import Store

WORKS = [
    ("W1", "10.1000/a", 2021, "ror"),
    ("W2", "10.1000/b", 2022, "name"),
    ("W3", "", 2023, "ror"),          # OpenAlex holds works with no DOI
]


def test_works_survive_a_round_trip_including_the_one_without_a_doi():
    """A row dropped for having no DOI would publish a list shorter than the
    count printed next to it, and the university would be unable to appeal
    against the work it cannot see."""
    with Store() as store:
        store.put_linked_works("c1", "r1", WORKS)
        rows = store.linked_works("c1", "r1")
    assert [(w, d, y, t) for _, w, d, y, t in rows] == [
        ("W1", "10.1000/a", 2021, "ror"),
        ("W2", "10.1000/b", 2022, "name"),
        ("W3", "", 2023, "ror"),
    ]


def test_a_second_collection_replaces_rather_than_accumulates():
    """The counts are recomputed from scratch each run, so the evidence must
    be too. An appended row would show a university a publication the current
    cycle no longer attributes to it — the opposite of what §47 is for."""
    with Store() as store:
        store.put_linked_works("c1", "r1", WORKS)
        store.put_linked_works("c1", "r1", [("W9", "10.1000/z", 2024, "name")])
        rows = store.linked_works("c1", "r1")
    assert [r[1] for r in rows] == ["W9"]


def test_one_institution_is_replaced_without_touching_another():
    with Store() as store:
        store.put_linked_works("c1", "r1", WORKS)
        store.put_linked_works("c1", "r2", [("W7", "10.1000/y", 2021, "ror")])
        store.put_linked_works("c1", "r1", [])
        assert store.linked_works("c1", "r1") == []
        assert len(store.linked_works("c1", "r2")) == 1


def test_the_list_length_is_the_linkage_denominator():
    """§24's BSK divides by n_ror + n_name + n_claim. If the published list
    and that denominator disagree, one of the two published numbers is wrong
    and a reader checking the package will find it."""
    with Store() as store:
        store.put_linked_works("c1", "r1", WORKS)
        rows = store.linked_works("c1", "r1")
    n_ror = sum(1 for r in rows if r[4] == "ror")
    n_name = sum(1 for r in rows if r[4] == "name")
    assert n_ror + n_name == len(rows) == 3


def test_the_whole_cycle_can_be_read_at_once_for_the_package():
    with Store() as store:
        store.put_linked_works("c1", "r1", WORKS)
        store.put_linked_works("c1", "r2", [("W7", "10.1000/y", 2021, "ror")])
        assert len(store.linked_works("c1")) == 4
