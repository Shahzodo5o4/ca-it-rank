"""HTTP layer — caching, provenance hashing and rate-limit handling."""

from __future__ import annotations

import json
import urllib.error

import pytest

from catrank.connectors.base import HttpSource, SourceError, _parse_retry_after


def http_error(code: int, headers: dict[str, str] | None = None):
    import email.message
    msg = email.message.Message()
    for k, v in (headers or {}).items():
        msg[k] = v
    return urllib.error.HTTPError("http://x", code, "err", msg, None)


@pytest.fixture
def source(tmp_path):
    return HttpSource(name="test", base_url="http://example.invalid",
                      cache_dir=tmp_path, mailto="t@e.uz", polite_delay=0.0,
                      backoff_start=0.0, max_attempts=2)


# --- Retry-After ------------------------------------------------------------

def test_retry_after_in_seconds_is_honoured():
    assert _parse_retry_after(http_error(429, {"Retry-After": "120"})) == 120.0


def test_retry_after_as_http_date_is_converted():
    err = http_error(429, {"Retry-After": "Wed, 21 Oct 2099 07:28:00 GMT"})
    assert _parse_retry_after(err) > 0


def test_missing_retry_after_returns_none():
    assert _parse_retry_after(http_error(429)) is None
    assert _parse_retry_after(http_error(429, {"Retry-After": "soon"})) is None


# --- throttling -------------------------------------------------------------

def test_being_rate_limited_permanently_slows_the_pace(source):
    source.polite_delay = 0.2
    source._throttle()
    assert source.polite_delay == pytest.approx(0.3)
    source._throttle()
    assert source.polite_delay == pytest.approx(0.45)


def test_throttling_is_capped(source):
    source.polite_delay = 2.9
    for _ in range(10):
        source._throttle()
    assert source.polite_delay == pytest.approx(source.max_polite_delay)


def test_backoff_starts_high_enough_to_matter():
    """A 429 answered with a 1s wait just earns another 429."""
    s = HttpSource(name="t", base_url="http://x", cache_dir="/tmp/catrank-test")
    assert s.backoff_start >= 5.0
    assert s.max_attempts >= 8
    total = sum(min(s.backoff_start * 2 ** i, s.backoff_max)
                for i in range(s.max_attempts))
    assert total > 300, "total retry window should span minutes, not seconds"


# --- cache ------------------------------------------------------------------

def test_cache_hit_avoids_the_network_entirely(source, tmp_path):
    payload = {"results": [{"id": "W1"}], "meta": {"count": 1}}
    cache_file = source._cache_path("http://example.invalid/works",
                                    {"filter": "x", "mailto": "t@e.uz"})
    cache_file.write_text(json.dumps(payload), encoding="utf-8")

    got, digest = source.get("works", {"filter": "x"})
    assert got == payload
    assert source.stats.cache_hits == 1
    assert source.stats.requests == 0
    assert len(digest) == 64


def test_same_query_hashes_to_the_same_cache_key(source):
    a = source._cache_path("http://x/works", {"b": 2, "a": 1})
    b = source._cache_path("http://x/works", {"a": 1, "b": 2})
    assert a == b


def test_unreachable_host_raises_source_error_not_a_bare_exception(source):
    with pytest.raises(SourceError):
        source.get("works", {"filter": "x"})


# --- quota exhaustion -------------------------------------------------------

def test_a_retry_after_of_hours_is_refused_rather_than_slept_through(source):
    from catrank.connectors.base import QuotaExhausted
    source.max_wait = 900.0
    err = http_error(429, {"Retry-After": "55696"})
    assert _parse_retry_after(err) == 55696.0
    exc = QuotaExhausted("openalex", 55696.0)
    assert exc.seconds == 55696.0
    assert "15.5 h" in str(exc)


def test_quota_exhausted_is_a_source_error_so_callers_can_catch_either():
    from catrank.connectors.base import QuotaExhausted
    assert issubclass(QuotaExhausted, SourceError)


def test_max_wait_default_is_minutes_not_hours():
    s = HttpSource(name="t", base_url="http://x", cache_dir="/tmp/catrank-test")
    assert 60 <= s.max_wait <= 3600


def test_a_source_that_explains_its_refusal_is_not_read_as_an_empty_result():
    """ROR answers a bad query with HTTP 200 and says what is wrong.

        {"errors": ["query parameter '_pass' is illegal"]}

    The reader looked for ``items``, found none, and reported the country as
    having no universities at all. That happened twice — once for a ``mailto``
    parameter ROR does not take, once for a cache-busting key — and both times
    the server had already said precisely what to fix.
    """
    import pytest as _pt

    from catrank.connectors.base import SourceError, _raise_for_payload_errors

    with _pt.raises(SourceError) as caught:
        _raise_for_payload_errors("ror", "https://api.ror.org/v2/organizations",
                                  {"errors": ["query parameter '_pass' is illegal"]})
    assert "_pass" in str(caught.value), "the source's own words must survive"

    with _pt.raises(SourceError):
        _raise_for_payload_errors("x", "u", {"error": "bad filter"})


def test_a_genuinely_empty_result_still_passes_through():
    """A country with no matching records is a fact, not a fault."""
    from catrank.connectors.base import _raise_for_payload_errors

    _raise_for_payload_errors("ror", "u", {"number_of_results": 0, "items": []})
    # 'message' is an ordinary field when the payload carries content too.
    _raise_for_payload_errors("oa", "u", {"message": "ok", "results": [1]})
