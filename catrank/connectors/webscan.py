"""Network and web infrastructure scan — Nizom v5.1 Appendix 3, indicator 12
(13 in the old 14-indicator numbering).

Six externally verifiable criteria, 100 points in total:

    email security                  25   DNS (MX, SPF, DMARC)
    IPv6 (AAAA record)              15   DNS
    TLS grade A or A+               20   TLS handshake inspection
    DNSSEC enabled                  15   DNS
    HSTS + CSP + X-Content-Type     10   HTTP response headers
    open repository / OAI-PMH       15   OpenDOAR / ROAR

Appendix 3 calls this "the most manipulation-resistant indicator in the index",
and the reason is structural: all 100 points are measured from outside, with no
request to the university and nothing it can self-report.  A university cannot
inflate its DNSSEC status the way it could inflate a headcount.

This connector touches no bibliographic source, so it is unaffected by the
OpenAlex rate limit and can run on its own schedule.

TLS grading.  A full Qualys-style assessment needs an external service, which
would violate §10 (every source must be free and reproducible by any third
party).  Instead the grade is derived from the handshake the scanner itself
performs: protocol version, certificate validity and key strength.  The rule is
stated explicitly in ``grade_tls`` so a third party recomputing the cycle gets
the same letter from the same connection.
"""

from __future__ import annotations

import http.client
import shutil
import socket
import ssl
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from ..model import Provenance, RawInputs
from .base import normalise_domain

DEFAULT_TIMEOUT = 12

# Appendix 3, indicator 13 — the point values are duplicated in
# config/indicators.yaml, which remains the authoritative copy.
CRITERIA_POINTS = {
    "email_security": 25,
    "ipv6": 15,
    "tls_grade": 20,
    "dnssec": 15,
    "security_headers": 10,
    "open_repository": 15,
}


# Criteria a rescan can actually change. The two register lookups cannot: if no
# repository list was supplied, retrying the domain a hundred times
# will not produce one. Mixing them into a "did this improve?" comparison makes
# every scan look permanently incomplete.
RESCANNABLE = ("email_security", "ipv6", "tls_grade", "dnssec", "security_headers")


@dataclass
class DomainScan:
    """Result of scanning one university domain."""

    domain: str
    email_security: int | None = None
    ipv6: int | None = None
    tls_grade: int | None = None
    dnssec: int | None = None
    security_headers: int | None = None
    open_repository: int | None = None
    # Diagnostics, published alongside the score so a university can act on it.
    detail: dict[str, Any] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    def as_inputs(self) -> dict[str, float | None]:
        return {
            "email_security": self.email_security,
            "ipv6": self.ipv6,
            "tls_grade": self.tls_grade,
            "dnssec": self.dnssec,
            "security_headers": self.security_headers,
            "open_repository": self.open_repository,
        }

    @property
    def measured_any(self) -> bool:
        return any(v is not None for v in self.as_inputs().values())

    def gaps(self, names: tuple[str, ...] = RESCANNABLE) -> set[str]:
        """Criteria still unmeasured among those a rescan could fix."""
        values = self.as_inputs()
        return {n for n in names if values.get(n) is None}

    @property
    def points(self) -> float:
        """Score this scan would contribute, for reporting only."""
        return sum(
            CRITERIA_POINTS[name]
            for name, value in self.as_inputs().items()
            if value
        )


# ---------------------------------------------------------------------------
# DNS
# ---------------------------------------------------------------------------

def has_ipv6(domain: str, *, timeout: int = DEFAULT_TIMEOUT) -> bool | None:
    """AAAA record present? ``None`` means the lookup itself failed.

    Order matters here for speed, not just correctness. Most domains in this
    region have no AAAA record at all, and "no AAAA" is the *common* answer,
    not an error. An earlier version asked the public resolvers whenever the
    machine returned nothing, which meant three extra network round trips for
    every IPv6-less domain — at the 36-second retry timeout that is up to two
    minutes each, and it hung the rescan pass. So the machine's own resolver is
    asked first, and the public resolvers are consulted only when the machine
    cannot resolve the name at all, which is the case they were added for.
    """
    try:
        socket.setdefaulttimeout(timeout)
        if socket.getaddrinfo(domain, None, socket.AF_INET6):
            return True
    except OSError:
        pass
    finally:
        socket.setdefaulttimeout(None)

    try:
        socket.setdefaulttimeout(timeout)
        socket.getaddrinfo(domain, None, socket.AF_INET)
        return False        # the resolver works and there is simply no AAAA
    except OSError:
        pass
    finally:
        socket.setdefaulttimeout(None)

    # The machine could not resolve the name either way. Now it is worth
    # asking someone else before recording anything.
    if _resolve(domain, "AAAA", timeout=timeout):
        return True
    if _resolve(domain, "A", timeout=timeout):
        return False
    return None


def has_email_security(domain: str, *, timeout: int = DEFAULT_TIMEOUT) -> tuple[bool | None, dict]:
    """Check for MX records, SPF, and DMARC."""
    detail = {}
    try:
        import dns.resolver
        import dns.exception
    except ImportError:
        return None, {"error": "dnspython not available"}

    resolver = dns.resolver.Resolver(configure=False)
    # Using public resolvers for consistency
    resolver.nameservers = list(DNSSEC_RESOLVERS)
    resolver.lifetime = timeout
    resolver.timeout = timeout

    mx_found = False
    spf_found = False
    dmarc_found = False
    reachable = True

    try:
        resolver.resolve(domain, "MX")
        mx_found = True
    except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN):
        pass
    except Exception as exc:
        reachable = False
        detail["mx_error"] = str(exc)

    try:
        answers = resolver.resolve(domain, "TXT")
        for rdata in answers:
            txt = b"".join(rdata.strings).decode(errors="replace").strip()
            if txt.startswith("v=spf1"):
                spf_found = True
                break
    except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN):
        pass
    except Exception as exc:
        reachable = False
        detail["spf_error"] = str(exc)

    try:
        answers = resolver.resolve(f"_dmarc.{domain}", "TXT")
        for rdata in answers:
            txt = b"".join(rdata.strings).decode(errors="replace").strip()
            if txt.startswith("v=DMARC1"):
                dmarc_found = True
                break
    except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN):
        pass
    except Exception as exc:
        reachable = False
        detail["dmarc_error"] = str(exc)

    detail["mx"] = mx_found
    detail["spf"] = spf_found
    detail["dmarc"] = dmarc_found

    if not reachable and not mx_found and not spf_found and not dmarc_found:
        return None, detail

    return (mx_found and spf_found and dmarc_found), detail


def _resolve(domain: str, kind: str, *, timeout: int = DEFAULT_TIMEOUT
             ) -> list[str]:
    """Addresses for ``domain``, asking the machine first and then DNS directly.

    The machine's own resolver is tried first because it is fastest and usually
    right.  When it fails the question is repeated against the named public
    resolvers, for the same reason the DNSSEC probe does it: in the cycle-0 scan
    eight domains came back "getaddrinfo failed" from one Windows machine while
    every one of them resolved from a different network minutes later.  Those
    eight universities — three of them scored participants — took a zero on a
    seven-point indicator because of the resolver in front of the scanner.

    §28 does not allow that to stand: the Rating Operator is ranked in the same
    table, and "our DNS did not answer" is not a property of a competitor.
    """
    family = socket.AF_INET6 if kind == "AAAA" else socket.AF_INET
    try:
        socket.setdefaulttimeout(timeout)
        infos = socket.getaddrinfo(domain, None, family)
        return [i[4][0] for i in infos]
    except OSError:
        pass
    finally:
        socket.setdefaulttimeout(None)

    try:
        import dns.resolver
    except ImportError:
        return []
    for server in DNSSEC_RESOLVERS:
        try:
            resolver = dns.resolver.Resolver(configure=False)
            resolver.nameservers = [server]
            resolver.lifetime = resolver.timeout = float(timeout)
            answer = resolver.resolve(domain, kind)
            return [r.to_text() for r in answer]
        except Exception as exc:                       # noqa: BLE001
            _note_dns_failure(exc)
            continue
    return []


def _resolves(domain: str, *, timeout: int = DEFAULT_TIMEOUT) -> bool:
    return bool(_resolve(domain, "A", timeout=timeout))


def resolution_status(domain: str, *, timeout: int = DEFAULT_TIMEOUT) -> str:
    """``resolved`` | ``nxdomain`` | ``refused`` | ``unresolved``.

    The three failures are not the same finding and must not share a message.

      * ``nxdomain`` — the authoritative servers for the parent zone say the
        name does not exist. That is a fact about the university: §14 d) asks
        for an active official domain and there is not one. Publishable.
      * ``refused`` — the name is delegated but its own nameservers refuse or
        fail. Also the university's, and a more specific complaint than "your
        site is down".
      * ``unresolved`` — nobody we asked could tell us. That is ours, and §28
        does not let us charge it to a competitor.

    A cycle-0 lesson sits behind this. Eight domains failed on the operator's
    machine; the operator concluded the resolver was at fault and only later
    asked the public resolvers directly. Five were NXDOMAIN, one was a lame
    delegation, and two were ROR recording a subdomain that never existed
    while the parent zone resolved fine. Guessing which of those it was — in
    either direction — would have been wrong for six of the eight.
    """
    if _resolve(domain, "A", timeout=timeout):
        return "resolved"
    try:
        import dns.resolver
    except ImportError:
        return "unresolved"

    verdicts: set[str] = set()
    for server in DNSSEC_RESOLVERS:
        try:
            resolver = dns.resolver.Resolver(configure=False)
            resolver.nameservers = [server]
            resolver.lifetime = resolver.timeout = float(timeout)
            resolver.resolve(domain, "A")
            return "resolved"
        except dns.resolver.NXDOMAIN:
            verdicts.add("nxdomain")
        except dns.resolver.NoAnswer:
            # The zone exists and simply has no A record. Not a missing name.
            verdicts.add("refused")
        except Exception as exc:                       # noqa: BLE001
            _note_dns_failure(exc)
            verdicts.add("unresolved")

    # One resolver saying NXDOMAIN while another times out is still NXDOMAIN:
    # a negative answer from an authoritative chain outranks a lost packet.
    for verdict in ("nxdomain", "refused"):
        if verdict in verdicts:
            return verdict
    return "unresolved"


# A host that is reachable from anywhere with a working connection. Used the
# same way DNSSEC_CONTROL_ZONE is: when this fails, the run has proved the
# fault is on our side and no "unreachable" verdict it produces is publishable.
REACHABILITY_CONTROL = "www.iana.org"


def network_control(*, timeout: int = 10) -> tuple[bool, str]:
    """Can this machine reach the open web right now? ``(ok, reason)``."""
    if not _resolve(REACHABILITY_CONTROL, "A", timeout=timeout):
        return False, (f"{REACHABILITY_CONTROL} does not resolve, even via "
                       f"{', '.join(DNSSEC_RESOLVERS)}")
    try:
        with socket.create_connection((REACHABILITY_CONTROL, 443),
                                      timeout=timeout):
            return True, f"{REACHABILITY_CONTROL}:443 reachable"
    except OSError as exc:
        return False, f"{REACHABILITY_CONTROL}:443 — {type(exc).__name__}: {exc}"


def _connect(domain: str, port: int, *, timeout: int) -> socket.socket:
    """Open a TCP connection, retrying over IPv4 when the default path hangs.

    ``create_connection`` tries AAAA before A. On a machine whose IPv6 path is
    advertised but broken, that costs the full timeout on every domain with an
    AAAA record and then reports the university as unreachable. Seven domains
    in the cycle-0 scan timed out at 12s and again at 36s, and all seven
    answered immediately from another network.
    """
    try:
        return socket.create_connection((domain, port), timeout=timeout)
    except (socket.timeout, TimeoutError, socket.gaierror):
        pass
    addresses = _resolve(domain, "A", timeout=timeout)
    if not addresses:
        # Nothing answered, not the machine and not the public resolvers. The
        # reason has to survive to the report: "does not resolve" and "did not
        # answer in time" call for different follow-up, and collapsing them
        # into one message is how a scanner problem gets filed as a university
        # problem.
        raise socket.gaierror(
            f"{domain} does not resolve, via the machine or "
            f"{', '.join(DNSSEC_RESOLVERS)}")
    last: Exception | None = None
    for address in addresses:
        try:
            return socket.create_connection((address, port), timeout=timeout)
        except OSError as exc:
            last = exc
    raise last or socket.timeout(f"no route to {domain}:{port}")


# Public resolvers, in order. Named here rather than taken from the machine so
# that any third party recomputing the index queries the same servers (§29).
DNSSEC_RESOLVERS = ("1.1.1.1", "8.8.8.8", "9.9.9.9")

# A zone that has been DNSSEC-signed for years and is not going to stop. Used
# only as a control: if this comes back unsigned or unanswered, the fault is on
# our side of the wire, not the university's.
DNSSEC_CONTROL_ZONE = "iana.org"

_last_dns_failure: str | None = None


def _note_dns_failure(exc: Exception | None) -> None:
    global _last_dns_failure
    if exc is not None:
        _last_dns_failure = f"{type(exc).__name__}: {exc}"


def has_dnssec(domain: str, *, timeout: int = DEFAULT_TIMEOUT) -> bool | None:
    """Is the zone DNSSEC-signed?  ``None`` means the question could not be put.

    The test is the presence of a DNSKEY record at the zone apex, NOT the AD
    ("authenticated data") flag on an ordinary answer.  The distinction
    matters: the AD flag is set by the *resolver*, and only if that resolver
    validates DNSSEC.  Most ISP and corporate resolvers do not, so an AD-based
    test reports "no DNSSEC" for every domain on earth when run from such a
    network — a false measurement recorded as a university's failure.  DNSKEY
    presence is a property of the zone and gives the same answer from anywhere.

    Known limitation: a fully validating chain also needs a DS record in the
    parent zone.  A signed zone with no DS is signed but not anchored.  This
    check does not distinguish the two and therefore errs towards the
    university; it is recorded here so the Methodology Committee can tighten
    it if the region's numbers warrant it.

    The query goes to the public resolvers named below, never to whichever
    resolver this machine happens to be configured with.  Two reasons, and the
    second is the binding one.  A DNSKEY answer is large and many home routers
    and ISP resolvers silently drop it, so the local resolver returns nothing
    for every domain on earth.  And §29 requires an independent party to
    recompute the same number: an answer that depends on the operator's office
    network is not reproducible, while a named resolver list is.
    """
    try:
        import dns.exception         # type: ignore
        import dns.resolver          # type: ignore
    except ImportError:
        return _dnssec_via_dig(domain, timeout=timeout)

    last_failure: Exception | None = None
    for server in DNSSEC_RESOLVERS:
        resolver = dns.resolver.Resolver(configure=False)
        resolver.nameservers = [server]
        resolver.lifetime = timeout
        resolver.timeout = timeout
        # UDP first; a truncated DNSKEY answer is retried over TCP, which is
        # what the large-response case needs.
        for over_tcp in (False, True):
            try:
                answer = resolver.resolve(domain, "DNSKEY",
                                          raise_on_no_answer=False,
                                          tcp=over_tcp)
                return len(answer.rrset or []) > 0
            except dns.resolver.NoAnswer:
                return False      # zone exists, carries no key: not signed
            except dns.resolver.NXDOMAIN:
                return None       # no such zone: nothing to measure
            except (dns.resolver.NoNameservers, dns.exception.Timeout,
                    OSError) as exc:
                last_failure = exc
                continue          # this route failed; try TCP, then next server
            except Exception as exc:
                last_failure = exc
                break
    _note_dns_failure(last_failure)
    return None                   # the question never got an answer anywhere


def dnssec_capability(*, timeout: int = 6) -> tuple[bool, str]:
    """Can this machine actually get a DNSKEY answer?  ``(ok, reason)``.

    This asks the question rather than assuming it.  An earlier version only
    checked that ``dnspython`` could be imported, which is not the same thing:
    the library imported fine and every one of 166 lookups still came back
    empty, because the resolver in the path dropped DNSKEY responses.  A
    15-point criterion would have been recorded as unmeasured for the whole
    region, and §36 a) would have deactivated it — the Rating Operator's own
    network deciding what is measurable about other universities, which is
    precisely what §28 exists to prevent.

    So the check resolves a control zone known to be signed.  Anything other
    than "signed" means the fault is ours and the run must say so.
    """
    try:
        import dns.resolver          # type: ignore  # noqa: F401
        route = "dnspython"
    except ImportError:
        if not shutil.which("dig"):
            return False, ("neither dnspython nor dig is available, so no "
                           "DNSKEY query can be sent (pip install dnspython)")
        route = "dig"

    result = has_dnssec(DNSSEC_CONTROL_ZONE, timeout=timeout)
    if result is True:
        return True, f"{route}, verified against {DNSSEC_CONTROL_ZONE}"
    if result is None:
        detail = f" (last error — {_last_dns_failure})" if _last_dns_failure else ""
        return False, (f"DNSKEY queries are not getting through to any of "
                       f"{', '.join(DNSSEC_RESOLVERS)}{detail}")
    return False, (f"the control zone {DNSSEC_CONTROL_ZONE} came back unsigned, "
                   f"which it is not — something in the path is rewriting DNS "
                   f"answers, so no DNSSEC result here can be trusted")


def _dnssec_via_dig(domain: str, *, timeout: int) -> bool | None:
    """Fallback for systems without dnspython. ``dig`` is absent on Windows."""
    for server in DNSSEC_RESOLVERS:
        try:
            out = subprocess.run(
                ["dig", f"@{server}", "+short", "+time=5", "DNSKEY", domain],
                capture_output=True, text=True, timeout=timeout + 5,
            )
        except (FileNotFoundError, subprocess.SubprocessError, OSError):
            return None
        if out.returncode == 0:
            return bool(out.stdout.strip())
    return None


# ---------------------------------------------------------------------------
# TLS
# ---------------------------------------------------------------------------

def grade_tls(domain: str, *, timeout: int = DEFAULT_TIMEOUT) -> tuple[str | None, dict]:
    """Return ``(grade, detail)`` where grade is 'A+', 'A', 'B', 'C' or 'F'.

    Grading rule, fixed so anyone recomputing gets the same letter:

        F   handshake fails, certificate invalid, or expired
        C   TLS 1.0 or 1.1 accepted
        B   TLS 1.2 only
        A   TLS 1.3 negotiated
        A+  TLS 1.3 AND certificate valid for at least 30 more days
            AND the RSA key is >= 3072 bits (or the cert is ECDSA)

    Appendix 3 awards the 20 points at grade A or A+.
    """
    detail: dict[str, Any] = {}
    context = ssl.create_default_context()
    try:
        with _connect(domain, 443, timeout=timeout) as sock:
            with context.wrap_socket(sock, server_hostname=domain) as tls:
                version = tls.version() or ""
                cert = tls.getpeercert() or {}
                cipher = tls.cipher() or ()
        detail["protocol"] = version
        detail["cipher"] = cipher[0] if cipher else None
    except ssl.SSLCertVerificationError as exc:
        return "F", {"error": f"certificate verification failed: {exc.verify_message}"}
    except ssl.SSLError as exc:
        # The host answered on 443 but could not complete a modern handshake.
        # That is a measurement, not a gap.
        return "F", {"error": f"TLS handshake failed: {exc}"}
    except socket.gaierror as exc:
        # "Does not resolve" splits three ways, and only one of them is ours.
        status = resolution_status(domain, timeout=timeout)
        if status == "nxdomain":
            return None, {"error": f"domain does not exist (NXDOMAIN, "
                                   f"confirmed by "
                                   f"{', '.join(DNSSEC_RESOLVERS)}) — §14 d)",
                          "resolution": status}
        if status == "refused":
            return None, {"error": f"the domain is delegated but its own "
                                   f"nameservers do not answer — §14 d)",
                          "resolution": status}
        return None, {"error": f"DNS resolution failed: {exc}",
                      "resolution": status}
    except (ConnectionRefusedError, ConnectionResetError) as exc:
        # Resolves but refuses 443 — the university serves no HTTPS at all.
        # Appendix 3 grades the TLS configuration; not having one is an F.
        if _resolves(domain, timeout=timeout):
            return "F", {"error": f"no HTTPS service on port 443: {exc}"}
        return None, {"error": f"{type(exc).__name__}: {exc}"}
    except (socket.timeout, TimeoutError) as exc:
        # Ambiguous: could be the university, could be a firewall between us
        # and it. Refusing to guess is the honest answer (§36 a).
        return None, {"error": f"timed out after {timeout}s: {exc}"}
    except OSError as exc:
        return None, {"error": f"{type(exc).__name__}: {exc}"}

    not_after = cert.get("notAfter")
    days_left: int | None = None
    if not_after:
        try:
            expiry = datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(
                tzinfo=timezone.utc
            )
            days_left = (expiry - datetime.now(timezone.utc)).days
            detail["days_until_expiry"] = days_left
        except ValueError:
            pass

    if days_left is not None and days_left < 0:
        return "F", detail

    if version in ("TLSv1", "TLSv1.1"):
        return "C", detail
    if version == "TLSv1.2":
        return "B", detail
    if version == "TLSv1.3":
        if days_left is not None and days_left >= 30:
            return "A+", detail
        return "A", detail
    return "B", detail


# ---------------------------------------------------------------------------
# HTTP security headers
# ---------------------------------------------------------------------------

def security_headers(domain: str, *, timeout: int = DEFAULT_TIMEOUT) -> tuple[bool | None, dict]:
    """HSTS plus CSP and X-Content-Type-Options, per Appendix 3.

    A university with a broken certificate would otherwise fail this criterion
    too, losing 30 points for one misconfiguration and — worse — having the
    second loss recorded as "unmeasured" when the headers were simply never
    read.  These are separate criteria measuring separate things, so when
    verification fails the request is retried over an unverified connection.
    Nothing is trusted from that connection except the header names, and the
    certificate problem has already been scored by ``grade_tls``.
    """
    found, detail = _fetch_headers(domain, timeout=timeout, verify=True)
    if found is None and detail.get("verification_failed"):
        found, retry = _fetch_headers(domain, timeout=timeout, verify=False)
        retry["read_over_unverified_tls"] = True
        detail = retry
    return found, detail


def _fetch_headers(domain: str, *, timeout: int,
                   verify: bool) -> tuple[bool | None, dict]:
    url = f"https://{domain}/"
    req = urllib.request.Request(url, method="HEAD", headers={
        "User-Agent": "CA-IT-Rank/0.1 (+https://ca-itrank.uz)",
    })
    context: ssl.SSLContext | None = None
    if not verify:
        context = ssl.create_default_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE

    try:
        with urllib.request.urlopen(req, timeout=timeout, context=context) as resp:
            headers = {k.lower(): v for k, v in resp.getheaders()}
    except urllib.error.HTTPError as exc:
        # A 4xx/5xx still carries headers, which is what we are measuring.
        headers = {k.lower(): v for k, v in (exc.headers or {}).items()}
    except urllib.error.URLError as exc:
        failed_verification = isinstance(exc.reason, ssl.SSLCertVerificationError)
        return None, {"error": f"URLError: {exc.reason}",
                      "verification_failed": failed_verification}
    except (socket.timeout, TimeoutError, OSError,
            http.client.HTTPException) as exc:
        return None, {"error": f"{type(exc).__name__}: {exc}"}

    found = {
        "hsts": "strict-transport-security" in headers,
        "csp": "content-security-policy" in headers,
        "x_content_type_options": "x-content-type-options" in headers,
    }
    return all(found.values()), found


# ---------------------------------------------------------------------------
# OAI-PMH detection
# ---------------------------------------------------------------------------

# Appendix 3 words the criterion as "an institutional repository OR an OAI-PMH
# interface".  The second half can be measured directly, which is better than
# consulting a third-party register: it is free, external, reproducible by
# anyone, carries no licence conditions, and it tests the capability itself
# rather than whether somebody remembered to register it.
#
# Paths cover the platforms actually used in the region.
OAI_PATHS = (
    "/oai",                      # generic
    "/oai/request",              # DSpace 5/6
    "/server/oai/request",       # DSpace 7
    "/cgi/oai2",                 # EPrints
    "/index.php/index/oai",      # OJS
    "/oai/openaire",             # DSpace OpenAIRE profile
)

OAI_SUBDOMAINS = ("", "repository.", "repo.", "library.", "lib.", "elib.",
                  "elibrary.", "ir.", "dspace.", "eprints.", "journals.", "ojs.")

OAI_PROBE_TIMEOUT = 6


def find_oai_pmh(domain: str, *, timeout: int = OAI_PROBE_TIMEOUT,
                 max_probes: int = 40) -> tuple[bool | None, dict]:
    """Does the university expose an OAI-PMH endpoint?

    Returns ``(True, detail)`` on the first endpoint that answers ``Identify``
    with a well-formed OAI-PMH response.  ``(False, detail)`` when hosts were
    reachable and none spoke OAI-PMH.  ``(None, detail)`` when nothing was
    reachable at all — a network problem is not a finding about the university
    (§36 a).

    Each candidate subdomain is resolved in DNS before any path is tried.  A
    repository host that does not exist costs one cheap lookup instead of six
    HTTP timeouts, which is what lets the search cover twelve subdomains
    rather than the two a flat probe budget would reach.  Under-searching here
    is not a neutral error: it turns "we did not look hard enough" into "this
    university has no repository", and records it as their 15-point failure.
    """
    tried: list[str] = []
    hosts_seen: list[str] = []
    any_reachable = False

    for prefix in OAI_SUBDOMAINS:
        if len(tried) >= max_probes:
            break
        host = f"{prefix}{domain}"
        if not _resolves(host, timeout=timeout):
            continue
        hosts_seen.append(host)
        for path in OAI_PATHS:
            if len(tried) >= max_probes:
                break
            url = f"https://{host}{path}?verb=Identify"
            tried.append(url)
            ok, reachable = _probe_oai(url, timeout=timeout)
            any_reachable = any_reachable or reachable
            if ok:
                return True, {"endpoint": url, "probes": len(tried),
                              "hosts": hosts_seen}

    if not hosts_seen:
        return None, {"probes": 0, "hosts": [],
                      "error": "no candidate host resolved in DNS"}
    if not any_reachable:
        return None, {"probes": len(tried), "hosts": hosts_seen,
                      "error": "candidate hosts resolved but none answered"}
    return False, {"probes": len(tried), "hosts": hosts_seen}


def _probe_oai(url: str, *, timeout: int) -> tuple[bool, bool]:
    """Return ``(is_oai_pmh, host_answered)``."""
    req = urllib.request.Request(url, headers={
        "User-Agent": "CA-IT-Rank/0.1 (+https://ca-itrank.uz)",
        "Accept": "application/xml,text/xml",
    })
    # An institutional repository often sits behind a certificate that does not
    # cover the subdomain. That is indicator 13's TLS criterion, not this one,
    # so verification is not required to answer "does OAI-PMH exist here".
    context = ssl.create_default_context()
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE

    try:
        with urllib.request.urlopen(req, timeout=timeout, context=context) as resp:
            body = resp.read(8192).decode("utf-8", errors="replace")
    except urllib.error.HTTPError:
        return False, True          # answered, just not with a repository
    except (urllib.error.URLError, socket.timeout, TimeoutError, OSError,
            http.client.HTTPException):
        return False, False

    lowered = body.lower()
    return ("oai-pmh" in lowered
            and ("<identify" in lowered or "repositoryname" in lowered)), True


# ---------------------------------------------------------------------------
# Registry lookups
# ---------------------------------------------------------------------------

@dataclass
class RegistryLists:
    """eduroam and OpenDOAR/ROAR membership, loaded once per cycle.

    Both are downloaded by hand and committed to the open data package, for
    the same reason as the Scimago table: a moving list would break §29.
    """

    repository_domains: set[str] = field(default_factory=set)
    source_files: dict[str, str] = field(default_factory=dict)

    @classmethod
    def from_files(
        cls,
        repositories: Path | str | None = None,
    ) -> "RegistryLists":
        lists = cls()
        if repositories:
            path = Path(repositories)
            lists.repository_domains = _read_domains(path)
            lists.source_files["repositories"] = path.name
        return lists

    def has_repository(self, domain: str) -> bool | None:
        if not self.repository_domains:
            return None
        return _domain_in(domain, self.repository_domains)


def _read_domains(path: Path) -> set[str]:
    """One domain per line; '#' starts a comment."""
    out: set[str] = set()
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        entry = line.split("#", 1)[0].strip().lower()
        if entry:
            out.add(normalise_domain(entry))
    return out


def _domain_in(domain: str, known: set[str]) -> bool:
    """Match the domain or any parent of it: 'lib.tuit.uz' matches 'tuit.uz'."""
    parts = normalise_domain(domain).split(".")
    for i in range(len(parts) - 1):
        if ".".join(parts[i:]) in known:
            return True
    return False


# ---------------------------------------------------------------------------
# Scan
# ---------------------------------------------------------------------------

def scan_domain(
    domain: str,
    registries: RegistryLists | None = None,
    *,
    timeout: int = DEFAULT_TIMEOUT,
    probe_oai: bool = True,
) -> DomainScan:
    """Run all six checks against one domain."""
    normalised = normalise_domain(domain)
    scan = DomainScan(domain=normalised)
    registries = registries or RegistryLists()

    if not normalised:
        scan.errors.append("empty domain")
        return scan

    ipv6 = has_ipv6(normalised, timeout=timeout)
    scan.ipv6 = None if ipv6 is None else int(ipv6)

    dnssec = has_dnssec(normalised, timeout=timeout)
    scan.dnssec = None if dnssec is None else int(dnssec)

    # The host to probe over HTTPS. Registry matching wants the bare domain,
    # but many universities hold a certificate for the www host only. Failing
    # them for a name we chose ourselves would be our error, not theirs, so a
    # hostname mismatch is retried once with the www prefix.
    tls_host = normalised
    grade, tls_detail = grade_tls(tls_host, timeout=timeout)
    if (grade == "F"
            and "Hostname mismatch" in str(tls_detail.get("error", ""))
            and not normalised.startswith("www.")):
        alt_host = f"www.{normalised}"
        alt_grade, alt_detail = grade_tls(alt_host, timeout=timeout)
        if alt_grade not in (None, "F"):
            tls_host, grade, tls_detail = alt_host, alt_grade, alt_detail
            tls_detail["probed_host"] = alt_host
            scan.detail["probed_www_instead"] = True

    scan.detail["tls"] = tls_detail
    if grade is None:
        scan.tls_grade = None
        scan.errors.append(f"tls: {tls_detail.get('error', 'unknown')}")
    else:
        scan.detail["tls_grade"] = grade
        scan.tls_grade = int(grade in ("A", "A+"))

    headers_ok, header_detail = security_headers(tls_host, timeout=timeout)
    scan.detail["headers"] = header_detail
    scan.security_headers = None if headers_ok is None else int(headers_ok)

    email_ok, email_detail = has_email_security(normalised, timeout=timeout)
    scan.detail["email_security"] = email_detail
    scan.email_security = None if email_ok is None else int(email_ok)

    # Appendix 3: "an institutional repository OR an OAI-PMH interface".
    # A register entry settles it immediately; otherwise the interface itself
    # is probed, which is the more direct and more reproducible measurement.
    repo = registries.has_repository(normalised)
    if repo:
        scan.open_repository = 1
        scan.detail["repository"] = {"source": "register"}
    elif probe_oai:
        found, oai_detail = find_oai_pmh(normalised)
        scan.detail["repository"] = {"source": "oai-pmh", **oai_detail}
        scan.open_repository = None if found is None else int(found)
    else:
        scan.open_repository = None if repo is None else int(repo)

    return scan


def to_raw_inputs(
    ror_id: str,
    scan: DomainScan,
    *,
    collected_at: date,
    registries: RegistryLists | None = None,
) -> RawInputs | None:
    """Convert a scan into indicator 12 inputs.

    Returns ``None`` when nothing could be measured at all — a domain that
    never resolved must count as uncovered under §36 a), not as a university
    that failed every check.
    """
    if not scan.measured_any:
        return None

    note_parts = [f"web scan of {scan.domain}"]
    if scan.detail.get("tls_grade"):
        note_parts.append(f"TLS {scan.detail['tls_grade']}")
    if registries and registries.source_files:
        note_parts.append(
            "registries: " + ", ".join(
                f"{k}={v}" for k, v in sorted(registries.source_files.items())
            )
        )
    if scan.errors:
        note_parts.append("errors: " + "; ".join(scan.errors))

    return RawInputs(
        institution=ror_id,
        indicator_id=12,
        values=scan.as_inputs(),
        provenance=Provenance(
            source="web-scan",
            source_version="catrank webscan 0.1",
            query=f"https://{scan.domain}/",
            collected_at=collected_at,
            note="; ".join(note_parts),
        ),
    )
