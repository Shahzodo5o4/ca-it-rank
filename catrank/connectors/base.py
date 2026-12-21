"""Shared plumbing for open-source connectors — Nizom v5.1 Appendix 4.

Appendix 4 §4 makes provenance mandatory for every stored value: source name
and version, query parameters, a hash of the source response, the collection
date and the linkage type.  This module makes that automatic — a connector
cannot fetch without producing the audit record.

Caching is not an optimisation here, it is a methodology requirement.  §25
freezes the dataset and publishes its SHA-256; §29 requires a third party to
recompute the same numbers.  Both need the exact bytes the source returned, so
every response is written to disk and the cache is part of the open data
package.
"""

from __future__ import annotations

import hashlib
import json
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterator

USER_AGENT = "CA-IT-Rank/0.1 (+https://ca-itrank.uz; mailto:{mailto})"

# Keys under which a source returns "your request was wrong" inside a 200.
ERROR_KEYS = ("errors", "error", "message")


def _raise_for_payload_errors(source: str, url: str, payload: Any) -> None:
    """Turn a source's own complaint into an exception instead of an empty list.

    ROR answers a malformed query with HTTP 200 and a body that says exactly
    what is wrong — ``{"errors": ["query parameter '_pass' is illegal"]}``. The
    reader here looked for ``items``, found none, and reported the country as
    having no universities. So a precise, actionable message from the server
    became a silent claim about Central Asia, twice: once for a ``mailto``
    parameter ROR does not take, and once for a cache-busting key invented to
    work around a caching problem that should have been solved elsewhere.

    A source that explains its refusal is doing us a favour. Discarding the
    explanation and keeping the empty result is the worst of both.
    """
    if not isinstance(payload, dict):
        return
    for key in ERROR_KEYS:
        value = payload.get(key)
        if not value:
            continue
        # "message" is a normal field in some payloads; only treat it as an
        # error when the response carries nothing else useful.
        if key == "message" and len(payload) > 1:
            continue
        detail = "; ".join(value) if isinstance(value, list) else str(value)
        raise SourceError(f"{source}: {detail} — {url}")

RETRY_STATUS = {429, 500, 502, 503, 504}


def _tls_context() -> ssl.SSLContext | None:
    """Prefer certifi's bundle over whatever this machine happens to trust.

    Not cosmetic. A stock Windows Python could not verify dblp.org at all —
    every venue lookup raised, and because a certificate error looks like any
    other URLError it went round the retry loop eight times with escalating
    waits before giving up. Hours of sleeping over a problem that no amount of
    retrying can fix.

    certifi ships the same CA set on every platform, which also makes the run
    reproducible in the sense §29 wants: whether a source is reachable should
    not depend on the operator's laptop.
    """
    try:
        import certifi                                    # type: ignore
    except ImportError:
        return None
    try:
        return ssl.create_default_context(cafile=certifi.where())
    except OSError:
        return None


_TLS_CONTEXT = _tls_context()


class SourceError(RuntimeError):
    """A source could not be read after the configured retries."""


class QuotaExhausted(SourceError):
    """The source asked us to come back later than we are willing to wait.

    OpenAlex answers a daily-quota rejection with a Retry-After measured in
    hours.  Sleeping through that inside a foreground process helps nobody:
    the run should stop, keep what it has, and say when to come back.
    """

    def __init__(self, source: str, seconds: float):
        self.seconds = seconds
        hours = seconds / 3600.0
        super().__init__(
            f"{source}: rate limit asks for {seconds:.0f}s "
            f"({hours:.1f} h) — daily quota is most likely exhausted"
        )


@dataclass
class FetchStats:
    requests: int = 0
    cache_hits: int = 0
    retries: int = 0
    rate_limited: int = 0
    bytes_read: int = 0
    # Responses found under the old mailto-keyed name and re-filed.
    cache_migrated: int = 0

    def __str__(self) -> str:
        base = (f"{self.requests} requests, {self.cache_hits} from cache, "
                f"{self.retries} retries, {self.bytes_read / 1e6:.1f} MB")
        if self.cache_migrated:
            base += f", {self.cache_migrated} re-keyed"
        if self.rate_limited:
            base += f", {self.rate_limited} rate-limited"
        return base


@dataclass
class HttpSource:
    """Cached, polite JSON client for one open source.

    ``polite_delay`` implements the source's rate expectations.  OpenAlex asks
    for a mailto in exchange for a faster, more stable pool; sending it is the
    difference between a cycle that finishes overnight and one that does not.
    """

    name: str
    base_url: str
    cache_dir: Path
    mailto: str = ""
    # OpenAlex and Zenodo read the contact address from the query string; ROR
    # does not document such a parameter, and its list endpoint answers an
    # unrecognised one with an empty result set rather than an error. That is
    # how a population audit came back reporting no missing universities from
    # a query that had matched nothing at all. Sources that do not want it in
    # the query still get it in the User-Agent, which is what ROR asks for.
    mailto_in_query: bool = True
    # The address a pre-existing cache was written under, so the fix to
    # the cache key does not discard it. Nothing in the cache records
    # this, so it has to be supplied by whoever ran the earlier cycle.
    legacy_mailto: str = ""
    polite_delay: float = 0.15
    timeout: int = 90
    max_attempts: int = 8
    use_cache: bool = True
    version: str = ""
    stats: FetchStats = field(default_factory=FetchStats)
    # A 429 means the source is asking us to slow down for a while, not for the
    # 15 seconds an exponential backoff from 1 s produces. Start high.
    backoff_start: float = 5.0
    backoff_max: float = 600.0
    # After a 429 the polite delay is raised permanently for the rest of the
    # run. Getting throttled once means the chosen pace was too fast for the
    # payload sizes involved; going straight back to it invites the next 429.
    throttle_factor: float = 1.5
    max_polite_delay: float = 3.0
    # Longest we are willing to sit and wait for one request. Beyond this the
    # source is not throttling us, it is closing the door until tomorrow.
    max_wait: float = 900.0

    def __post_init__(self) -> None:
        self.cache_dir = Path(self.cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    # -- cache ------------------------------------------------------------
    def _cache_path(self, url: str, params: dict[str, Any]) -> Path:
        """Where one response is cached.

        ``mailto`` is deliberately absent from the key. It identifies *who is
        asking*, not *what is asked*: OpenAlex uses it to route the request to
        its polite pool and returns the same bytes either way. Keying on it
        meant the cache was keyed on the caller.

        That had two consequences, one expensive and one disqualifying. An
        833 MB cache became a complete miss the moment the address changed —
        1 479 live requests and an exhausted daily quota, for nothing. And
        §43 ships this cache so a third party can recompute offline (§29);
        that reader supplies their own address, so every single request would
        have missed. The cache we were going to publish could not have been
        used by the people it exists for.
        """
        key_params = {k: v for k, v in params.items() if k != "mailto"}
        key = url + "?" + json.dumps(key_params, sort_keys=True, ensure_ascii=False)
        return self.cache_dir / (hashlib.sha256(key.encode()).hexdigest()[:32] + ".json")

    def _legacy_cache_path(self, url: str, params: dict[str, Any]) -> Path | None:
        """Where a response cached under the old, mailto-keyed scheme sits.

        Kept so an existing cache is not thrown away by the fix. The address
        that wrote it has to be supplied — nothing in the cache records it,
        the file holds the response body and nothing else.
        """
        if not self.legacy_mailto or not self.mailto_in_query:
            return None
        key = url + "?" + json.dumps({**params, "mailto": self.legacy_mailto},
                                     sort_keys=True, ensure_ascii=False)
        return self.cache_dir / (hashlib.sha256(key.encode()).hexdigest()[:32] + ".json")

    # -- fetch ------------------------------------------------------------
    def get(self, path: str, params: dict[str, Any] | None = None) -> tuple[dict, str]:
        """Return ``(payload, response_hash)``.

        The hash is over the canonical JSON of the payload, so it is stable
        across platforms and can go straight into the audit trail.
        """
        params = dict(params or {})
        if self.mailto and self.mailto_in_query:
            params.setdefault("mailto", self.mailto)
        url = self.base_url.rstrip("/") + "/" + path.lstrip("/")
        cache_path = self._cache_path(url, params)

        if self.use_cache and not cache_path.exists():
            # Migrate on read: a hit under the old mailto-keyed name is copied
            # to the new one, so an existing cache keeps working and converts
            # itself once rather than being re-fetched.
            legacy = self._legacy_cache_path(url, params)
            if legacy is not None and legacy.exists():
                cache_path.write_bytes(legacy.read_bytes())
                self.stats.cache_migrated += 1

        if self.use_cache and cache_path.exists():
            payload = json.loads(cache_path.read_text(encoding="utf-8"))
            self.stats.cache_hits += 1
            return payload, _hash_payload(payload)

        query = urllib.parse.urlencode(params, doseq=True, safe=":|,/*")
        full = f"{url}?{query}" if query else url
        headers = {
            "User-Agent": USER_AGENT.format(mailto=self.mailto or "unknown"),
            "Accept": "application/json",
        }

        delay = self.backoff_start
        last_error: str = ""
        for attempt in range(self.max_attempts):
            time.sleep(self.polite_delay)
            try:
                req = urllib.request.Request(full, headers=headers)
                with urllib.request.urlopen(req, timeout=self.timeout,
                                            context=_TLS_CONTEXT) as resp:
                    body = resp.read()
                self.stats.requests += 1
                self.stats.bytes_read += len(body)
                payload = json.loads(body.decode("utf-8"))
                _raise_for_payload_errors(self.name, full, payload)
                cache_path.write_text(
                    json.dumps(payload, ensure_ascii=False), encoding="utf-8"
                )
                return payload, _hash_payload(payload)
            except urllib.error.HTTPError as exc:
                if exc.code not in RETRY_STATUS:
                    raise SourceError(f"{self.name}: HTTP {exc.code} for {full}") from exc

                last_error = f"HTTP {exc.code}"
                self.stats.retries += 1
                wait = delay

                if exc.code == 429:
                    self.stats.rate_limited += 1
                    # Prefer the server's own instruction over our guess.
                    retry_after = _parse_retry_after(exc)
                    if retry_after is not None:
                        if retry_after > self.max_wait:
                            raise QuotaExhausted(self.name, retry_after) from exc
                        wait = max(wait, retry_after)
                    self._throttle()

                if wait > self.max_wait:
                    raise QuotaExhausted(self.name, wait) from exc

                self._on_wait(wait, last_error, attempt + 1, self.max_attempts)
                time.sleep(wait)
                delay = min(delay * 2, self.backoff_max)
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                # A certificate that does not verify will not verify on the
                # eighth attempt either. Retrying it burns the escalating
                # backoff — minutes per venue — on a problem only a trust store
                # can fix, and buries the one line that says what to do.
                if isinstance(getattr(exc, "reason", exc), ssl.SSLCertVerificationError):
                    raise SourceError(
                        f"{self.name}: TLS certificate could not be verified "
                        f"for {full}. This is a trust store problem on this "
                        f"machine, not a fault of the source; retrying cannot "
                        f"fix it. Try `pip install --upgrade certifi`."
                    ) from exc
                last_error = str(exc)
                self.stats.retries += 1
                self._on_wait(delay, last_error, attempt + 1, self.max_attempts)
                time.sleep(delay)
                delay = min(delay * 2, self.backoff_max)

        raise SourceError(f"{self.name}: {last_error} after {self.max_attempts} attempts: {full}")

    # -- rate limiting ----------------------------------------------------
    def _throttle(self) -> None:
        """Permanently slow down after being rate-limited."""
        new_delay = min(self.polite_delay * self.throttle_factor, self.max_polite_delay)
        if new_delay > self.polite_delay:
            self.polite_delay = new_delay

    def _on_wait(self, seconds: float, reason: str, attempt: int, total: int) -> None:
        """Report a retry so a long run does not look frozen."""
        print(
            f"    {self.name}: {reason}, waiting {seconds:.0f}s "
            f"(attempt {attempt}/{total}, pace now {self.polite_delay:.2f}s)",
            flush=True,
        )

    # -- pagination -------------------------------------------------------
    def paginate(
        self,
        path: str,
        params: dict[str, Any],
        *,
        per_page: int = 200,
        page_limit: int | None = None,
    ) -> Iterator[tuple[list[dict], str]]:
        """Cursor pagination. Yields ``(results, response_hash)`` per page.

        Cursor paging rather than page numbers: OpenAlex caps offset paging at
        10 000 records, and several institutions in the region exceed that.
        """
        params = dict(params)
        params["per-page"] = per_page
        cursor = "*"
        pages = 0
        while cursor:
            params["cursor"] = cursor
            payload, digest = self.get(path, params)
            results = payload.get("results", [])
            if results:
                yield results, digest
            cursor = (payload.get("meta") or {}).get("next_cursor")
            pages += 1
            if page_limit is not None and pages >= page_limit:
                break
            if not results:
                break

    def count(self, path: str, params: dict[str, Any]) -> int:
        payload, _ = self.get(path, {**params, "per-page": 1})
        return int((payload.get("meta") or {}).get("count", 0))


def _parse_retry_after(exc: urllib.error.HTTPError) -> float | None:
    """Read a Retry-After header, in seconds or as an HTTP date."""
    raw = ""
    try:
        raw = (exc.headers.get("Retry-After") or "").strip()
    except AttributeError:
        return None
    if not raw:
        return None
    try:
        return float(raw)
    except ValueError:
        pass
    try:
        from email.utils import parsedate_to_datetime
        target = parsedate_to_datetime(raw)
        if target.tzinfo is None:
            target = target.replace(tzinfo=timezone.utc)
        return max(0.0, (target - datetime.now(timezone.utc)).total_seconds())
    except Exception:
        return None


def _hash_payload(payload: Any) -> str:
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def today() -> date:
    return date.today()


def normalise_domain(value: str) -> str:
    """Reduce anything domain-shaped to a bare hostname.

    ROR stores official web presence in several forms — bare domains in v2,
    full URLs with paths and query strings in v1 ('http://ayu.edu.kz/index.php/en',
    'https://polito.uz/index.php?lang=en').  A DNS or TLS probe needs the host
    alone, and §14 d) speaks of a domain, not a landing page.

        'https://www.tuit.uz/en/'  -> 'tuit.uz'
        'polito.uz/index.php?lang=en' -> 'polito.uz'
    """
    text = (value or "").strip().lower()
    for prefix in ("https://", "http://"):
        if text.startswith(prefix):
            text = text[len(prefix):]
    text = text.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0].split(":", 1)[0]
    if text.startswith("www."):
        text = text[4:]
    return text.strip(".")
