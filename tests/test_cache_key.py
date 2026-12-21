"""What the response cache is keyed on — Nizom v5.1 §29, §43.

The cache is not an optimisation. §43 ships it with the open data package so
that a third party can recompute the cycle offline, which is how §29's
reproducibility promise is actually kept and how §28's conflict of interest is
answered — the Rating Operator is ranked in its own index, so its working has
to be checkable by anyone.

``mailto`` identifies who is asking. OpenAlex uses it to route the request to
its polite pool and returns the same bytes either way. Keying the cache on it
meant keying the cache on the caller, and that had two consequences:

  * an 833 MB cache became a complete miss when the operator's address
    changed — 1 479 live requests and an exhausted daily quota, for nothing;
  * a reader of the published package supplies their own address, so every
    request would have missed. The cache we were about to publish could not
    have been used by the people it exists for.
"""

from __future__ import annotations

import hashlib
import json

import pytest

from catrank.connectors.base import HttpSource


def source(tmp_path, mailto="a@example.uz", **kw):
    return HttpSource(name="t", base_url="https://example.test/",
                      cache_dir=tmp_path, mailto=mailto, **kw)


def legacy_file(tmp_path, mailto, payload):
    """A response cached under the old, mailto-keyed name."""
    url = "https://example.test/works"
    key = url + "?" + json.dumps({"filter": "f", "mailto": mailto},
                                 sort_keys=True, ensure_ascii=False)
    path = tmp_path / (hashlib.sha256(key.encode()).hexdigest()[:32] + ".json")
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_two_addresses_share_one_cache_entry(tmp_path):
    """The whole point: the key is what was asked, not who asked."""
    a = source(tmp_path, "operator@tuit.uz")
    b = source(tmp_path, "reader@example.org")
    url = "https://example.test/works"
    assert a._cache_path(url, {"filter": "f", "mailto": a.mailto}) == \
        b._cache_path(url, {"filter": "f", "mailto": b.mailto})


def test_a_different_query_still_gets_a_different_entry(tmp_path):
    """Dropping mailto must not collapse genuinely different requests."""
    s = source(tmp_path)
    url = "https://example.test/works"
    assert s._cache_path(url, {"filter": "a"}) != s._cache_path(url, {"filter": "b"})
    assert s._cache_path(url, {"filter": "a"}) != \
        s._cache_path("https://example.test/authors", {"filter": "a"})


def test_a_reader_of_the_package_hits_the_cache_with_their_own_address(tmp_path):
    """§43 and §29. Without this the published cache is decoration."""
    written = source(tmp_path, "operator@tuit.uz")
    path = written._cache_path("https://example.test/works", {"filter": "f"})
    path.write_text(json.dumps({"results": [1, 2]}), encoding="utf-8")

    reader = source(tmp_path, "someone.else@university.kz")
    payload, _ = reader.get("works", {"filter": "f"})
    assert payload == {"results": [1, 2]}
    assert reader.stats.cache_hits == 1
    assert reader.stats.requests == 0


def test_an_existing_cache_is_re_keyed_rather_than_re_fetched(tmp_path):
    legacy_file(tmp_path, "old@tuit.uz", {"results": [7]})
    s = source(tmp_path, "new@tuit.uz", legacy_mailto="old@tuit.uz")
    payload, _ = s.get("works", {"filter": "f"})
    assert payload == {"results": [7]}
    assert s.stats.cache_hits == 1
    assert s.stats.cache_migrated == 1
    assert s.stats.requests == 0

    # Migrated once: a later reader needs no legacy address at all.
    later = source(tmp_path, "third@party.org")
    payload, _ = later.get("works", {"filter": "f"})
    assert payload == {"results": [7]}
    assert later.stats.cache_migrated == 0


def test_without_the_old_address_the_legacy_file_is_not_found(tmp_path):
    """Nothing in the cache records which address wrote it, so it has to be
    supplied. Better to say so than to guess and silently miss."""
    legacy_file(tmp_path, "old@tuit.uz", {"results": [7]})
    s = source(tmp_path, "new@tuit.uz")
    assert s._legacy_cache_path("https://example.test/works", {"filter": "f"}) is None


def test_a_source_that_takes_no_mailto_is_unaffected(tmp_path):
    """ROR does not accept the parameter, so nothing changes for it."""
    s = source(tmp_path, "a@b.uz", mailto_in_query=False,
               legacy_mailto="old@tuit.uz")
    assert s._legacy_cache_path("https://example.test/x", {"q": "1"}) is None


@pytest.mark.parametrize("payload", [{"results": []}, {"meta": {"count": 0}}])
def test_an_empty_but_real_response_is_still_served_from_cache(tmp_path, payload):
    """An empty result is a measurement. Re-fetching it because it looked
    like a miss would spend quota to learn the same nothing."""
    s = source(tmp_path)
    s._cache_path("https://example.test/works", {"filter": "f"}).write_text(
        json.dumps(payload), encoding="utf-8")
    got, _ = s.get("works", {"filter": "f"})
    assert got == payload
    assert s.stats.requests == 0
