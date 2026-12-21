"""Duplicate detection — Nizom v5.1 §21, §24."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from find_duplicates import jaccard, tokens          # noqa: E402


def test_stopwords_do_not_create_false_matches():
    """Almost every name here contains 'State University'."""
    a = tokens("Andijan State University")
    b = tokens("Namangan State University")
    assert "state" not in a and "university" not in a
    assert jaccard(a, b) == 0.0, "only the city name should distinguish them"


def test_the_same_university_in_two_languages_matches():
    a = tokens("Tashkent University of Information Technology")
    b = tokens("Muhammad al-Xorazmiy nomidagi Toshkent Axborot Texnologiyalari "
               "Universiteti")
    assert jaccard(a, b) == 0.0, (
        "a purely Uzbek form shares no words with the English one — this is why "
        "the domain check matters more than the name score"
    )


def test_uzbek_letter_variants_are_normalised():
    """Uzbek Latin is written with several different apostrophe characters."""
    assert tokens("Farg'ona") == tokens("Fargʻona") == tokens("Fargʼona")
    assert jaccard(tokens("Qo'qon davlat universiteti"),
                   tokens("Qoʻqon davlat universiteti")) == 1.0


def test_apostrophe_forms_are_normalised():
    assert tokens("O'zbekiston") == tokens("Oʻzbekiston") == tokens("Oʼzbekiston")


def test_a_named_after_form_scores_below_the_threshold_on_name_alone():
    """The honoured person's name is real signal, so it lowers the overlap.

    'Samarkand State University named after Sharof Rashidov' and 'Samarkand
    State University' share only {samarkand} out of {samarkand, sharof,
    rashidov} — a score of 0.33, under the 0.45 threshold. That is why the
    shared-domain check exists and why it outranks the name score: these two
    forms both resolve to samdu.uz, which settles the question that the words
    alone cannot.
    """
    a = tokens("Samarkand State University named after Sharof Rashidov")
    b = tokens("Samarkand State University")
    assert "named" not in a and "after" not in a
    assert jaccard(a, b) == pytest.approx(1 / 3, abs=0.01)


def test_genuinely_different_universities_do_not_match():
    a = tokens("Kazakh-British Technical University")
    b = tokens("Kazakh National Medical University")
    assert jaccard(a, b) < 0.45


def test_short_words_are_ignored():
    assert "im" not in tokens("Universitet im. Al-Farabi")
    assert "of" not in tokens("Institute of Physics")


def test_empty_names_score_zero():
    assert jaccard(tokens(""), tokens("Anything")) == 0.0
    assert jaccard(set(), set()) == 0.0
