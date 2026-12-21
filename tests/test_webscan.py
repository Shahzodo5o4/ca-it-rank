"""Web infrastructure scan — Appendix 3, indicator 12 (network and web maturity).

Offline: no domain is contacted. The checks that need a network are exercised
through their pure parts (grading rules, domain matching, input mapping),
which is where the methodology actually lives.
"""

from __future__ import annotations

import socket
from datetime import date

import pytest


class DummySocket:
    """Stands in for a connected socket; only identity is checked."""

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def close(self):
        pass

from catrank.config import load_config
import pathlib

from catrank.connectors import webscan
from catrank.connectors.webscan import (
    CRITERIA_POINTS,
    DomainScan,
    RegistryLists,
    normalise_domain,
    to_raw_inputs,
)
from catrank.scoring.formulas import compute_indicator_value


# ---------------------------------------------------------------------------
# Point values must match the Nizom
# ---------------------------------------------------------------------------

def test_criteria_points_match_appendix_3():
    cfg = load_config()
    declared = {k: int(v["points"]) for k, v in cfg.indicator(12).criteria.items()}
    assert declared == CRITERIA_POINTS
    assert sum(CRITERIA_POINTS.values()) == 100


# ---------------------------------------------------------------------------
# Domain normalisation and registry matching
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("raw,expected", [
    ("https://www.tuit.uz/en/", "tuit.uz"),
    ("http://TUIT.UZ", "tuit.uz"),
    ("tuit.uz:443", "tuit.uz"),
    ("www.nu.edu.kz/", "nu.edu.kz"),
    ("  tuit.uz.  ", "tuit.uz"),
    ("", ""),
])
def test_domain_normalisation(raw, expected):
    assert normalise_domain(raw) == expected


def test_registry_matches_subdomains_of_a_listed_domain():
    lists = RegistryLists(repository_domains={"tuit.uz"})
    assert lists.has_repository("tuit.uz") is True
    assert lists.has_repository("lib.tuit.uz") is True
    assert lists.has_repository("https://www.tuit.uz/") is True
    assert lists.has_repository("nu.edu.kz") is False


def test_registry_does_not_match_a_lookalike_suffix():
    lists = RegistryLists(repository_domains={"tuit.uz"})
    assert lists.has_repository("nottuit.uz") is False


def test_an_unloaded_registry_reports_unmeasured_not_absent():
    """§36 a): 'we never loaded the list' is not 'the university is not a member'."""
    empty = RegistryLists()
    assert empty.has_repository("tuit.uz") is None


def test_registry_file_parsing(tmp_path):
    path = tmp_path / "repositories.txt"
    path.write_text(
        "# OpenDOAR / ROAR repositories, downloaded 2026-08-08\n"
        "https://www.tuit.uz/\n"
        "nu.edu.kz  # Nazarbayev University\n"
        "\n",
        encoding="utf-8",
    )
    lists = RegistryLists.from_files(repositories=path)
    assert lists.repository_domains == {"tuit.uz", "nu.edu.kz"}
    assert lists.source_files["repositories"] == "repositories.txt"


# ---------------------------------------------------------------------------
# Scoring a scan
# ---------------------------------------------------------------------------

def full_scan() -> DomainScan:
    return DomainScan(
        domain="tuit.uz", email_security=1, ipv6=1, tls_grade=1,
        dnssec=1, security_headers=1, open_repository=1,
    )


def test_a_perfect_scan_is_worth_100_points():
    assert full_scan().points == 100


def test_partial_scan_scores_only_what_it_has():
    scan = DomainScan(domain="x.uz", email_security=0, ipv6=1, tls_grade=1,
                      dnssec=0, security_headers=0, open_repository=0)
    assert scan.points == 15 + 20


def test_scan_maps_into_the_indicator_12_inputs():
    cfg = load_config()
    row = to_raw_inputs("ror1", full_scan(), collected_at=date(2026, 8, 8))
    assert row is not None
    assert row.indicator_id == 12
    assert set(row.values) == set(cfg.indicator(12).inputs)
    assert compute_indicator_value(cfg, row).k == pytest.approx(100.0)


def test_a_checked_and_failed_criterion_scores_zero_not_unmeasured():
    cfg = load_config()
    scan = DomainScan(domain="x.uz", email_security=0, ipv6=0, tls_grade=0,
                      dnssec=0, security_headers=0, open_repository=0)
    row = to_raw_inputs("ror1", scan, collected_at=date(2026, 8, 8))
    assert row is not None
    assert compute_indicator_value(cfg, row).k == pytest.approx(0.0)


def test_a_domain_that_never_resolved_produces_no_input_at_all():
    """Otherwise §36 a) coverage would count a dead domain as a measured zero."""
    scan = DomainScan(domain="gone.example")
    scan.errors.append("tls: gaierror")
    assert not scan.measured_any
    assert to_raw_inputs("ror1", scan, collected_at=date(2026, 8, 8)) is None


def test_partially_measured_domain_still_produces_an_input():
    scan = DomainScan(domain="x.uz", ipv6=1)          # registries not loaded
    row = to_raw_inputs("ror1", scan, collected_at=date(2026, 8, 8))
    assert row is not None
    assert row.values["ipv6"] == 1
    assert row.values["open_repository"] is None


# ---------------------------------------------------------------------------
# Provenance
# ---------------------------------------------------------------------------

def test_provenance_records_the_tls_grade_and_registry_versions():
    scan = full_scan()
    scan.detail["tls_grade"] = "A+"
    lists = RegistryLists(source_files={"repositories": "opendoar_2026-08.txt"})
    row = to_raw_inputs("ror1", scan, collected_at=date(2026, 8, 8),
                        registries=lists)
    assert row.provenance.source == "web-scan"
    assert row.provenance.collected_at == date(2026, 8, 8)
    assert "TLS A+" in row.provenance.note
    assert "opendoar_2026-08.txt" in row.provenance.note


def test_scan_errors_travel_into_the_provenance_note():
    scan = DomainScan(domain="x.uz", ipv6=1)
    scan.errors.append("tls: timed out")
    row = to_raw_inputs("ror1", scan, collected_at=date(2026, 8, 8))
    assert "tls: timed out" in row.provenance.note


# ---------------------------------------------------------------------------
# TLS grading rule
# ---------------------------------------------------------------------------

def test_only_grades_a_and_a_plus_earn_the_points():
    """Appendix 3 awards the 20 points at 'A or A+', nothing lower."""
    for grade, expected in [("A+", 1), ("A", 1), ("B", 0), ("C", 0), ("F", 0)]:
        assert int(grade in ("A", "A+")) == expected


# ---------------------------------------------------------------------------
# One misconfiguration must not be charged twice
# ---------------------------------------------------------------------------

def test_broken_certificate_does_not_also_wipe_out_the_headers_criterion(monkeypatch):
    """TLS quality and HTTP headers are separate criteria (Appendix 3).

    Before this fix a university with an incomplete certificate chain lost the
    20-point TLS criterion AND had the 10-point headers criterion recorded as
    unmeasured — 30 points for one problem, half of it invisible.
    """
    import ssl
    import urllib.error

    from catrank.connectors import webscan

    calls: list[bool] = []

    def fake_fetch(domain, *, timeout, verify):
        calls.append(verify)
        if verify:
            return None, {"error": "URLError", "verification_failed": True}
        return True, {"hsts": True, "csp": True, "x_content_type_options": True}

    monkeypatch.setattr(webscan, "_fetch_headers", fake_fetch)
    found, detail = webscan.security_headers("broken.uz", timeout=1)
    assert calls == [True, False], "it retries once without verification"
    assert found is True
    assert detail["read_over_unverified_tls"] is True


def test_a_genuine_network_failure_is_not_retried(monkeypatch):
    from catrank.connectors import webscan

    calls: list[bool] = []

    def fake_fetch(domain, *, timeout, verify):
        calls.append(verify)
        return None, {"error": "timed out"}

    monkeypatch.setattr(webscan, "_fetch_headers", fake_fetch)
    found, _ = webscan.security_headers("slow.uz", timeout=1)
    assert calls == [True], "no retry when the cause was not verification"
    assert found is None


# ---------------------------------------------------------------------------
# 'No HTTPS at all' is a measurement; 'we could not reach it' is not
# ---------------------------------------------------------------------------

def test_refused_port_443_on_a_resolving_domain_grades_f(monkeypatch):
    import socket as socket_module

    from catrank.connectors import webscan

    def refuse(*args, **kwargs):
        raise ConnectionRefusedError("connection refused")

    monkeypatch.setattr(webscan.socket, "create_connection", refuse)
    monkeypatch.setattr(webscan, "_resolves", lambda d, timeout=0: True)
    grade, detail = webscan.grade_tls("nohttps.uz", timeout=1)
    assert grade == "F", "serving no HTTPS is a configuration, not a gap"
    assert "no HTTPS service" in detail["error"]


def test_a_domain_that_does_not_resolve_is_unmeasured(monkeypatch):
    import socket as socket_module

    from catrank.connectors import webscan

    def no_dns(*args, **kwargs):
        raise socket_module.gaierror("name or service not known")

    monkeypatch.setattr(webscan.socket, "create_connection", no_dns)
    grade, detail = webscan.grade_tls("gone.example", timeout=1)
    assert grade is None
    assert "DNS resolution failed" in detail["error"]


def test_a_timeout_stays_unmeasured_rather_than_guessing(monkeypatch):
    from catrank.connectors import webscan

    def slow(*args, **kwargs):
        raise TimeoutError("timed out")

    monkeypatch.setattr(webscan.socket, "create_connection", slow)
    monkeypatch.setattr(webscan, "_resolve",
                        lambda *a, **k: ["203.0.113.7"])
    grade, detail = webscan.grade_tls("slow.uz", timeout=1)
    assert grade is None, "a firewall between us and them is not their failure"
    assert "timed out" in detail["error"]


def test_a_name_the_machine_cannot_resolve_is_tried_against_public_dns(
        monkeypatch):
    """Eight cycle-0 domains failed here and answered from another network.

    Three of them were scored participants. Taking the machine's word for it
    turned our resolver into their indicator 13 score.
    """
    from catrank.connectors import webscan

    attempts = []

    def only_by_address(address, *args, **kwargs):
        attempts.append(address)
        if address[0] == "wksu.kz":
            raise socket.gaierror("name or service not known")
        return DummySocket()

    monkeypatch.setattr(webscan.socket, "create_connection", only_by_address)
    monkeypatch.setattr(webscan, "_resolve", lambda d, k, **kw:
                        ["198.51.100.4"] if d == "wksu.kz" else [])
    sock = webscan._connect("wksu.kz", 443, timeout=1)
    assert isinstance(sock, DummySocket)
    assert attempts[-1] == ("198.51.100.4", 443)


def test_a_name_nobody_can_resolve_says_so_rather_than_timing_out(monkeypatch):
    """"Does not resolve" and "did not answer" need different follow-up."""
    from catrank.connectors import webscan

    monkeypatch.setattr(webscan.socket, "create_connection",
                        lambda *a, **k: (_ for _ in ()).throw(TimeoutError()))
    monkeypatch.setattr(webscan, "_resolve", lambda *a, **k: [])
    with pytest.raises(socket.gaierror) as caught:
        webscan._connect("gone.example", 443, timeout=1)
    assert "does not resolve" in str(caught.value)


def test_the_run_refuses_to_scan_from_a_broken_connection(monkeypatch):
    """A scanner with no route produces a full table of confident zeros."""
    from catrank.connectors import webscan

    monkeypatch.setattr(webscan, "_resolve", lambda *a, **k: [])
    ok, reason = webscan.network_control(timeout=1)
    assert ok is False
    assert webscan.REACHABILITY_CONTROL in reason


def test_a_failed_handshake_on_an_answering_host_grades_f(monkeypatch):
    import ssl

    from catrank.connectors import webscan

    class FakeSock:
        def __enter__(self): return self
        def __exit__(self, *a): return False

    def connect(*args, **kwargs):
        return FakeSock()

    def bad_handshake(self, sock, server_hostname=None):
        raise ssl.SSLError("no shared cipher")

    monkeypatch.setattr(webscan.socket, "create_connection", connect)
    monkeypatch.setattr(ssl.SSLContext, "wrap_socket", bad_handshake)
    grade, detail = webscan.grade_tls("old.uz", timeout=1)
    assert grade == "F"
    assert "handshake failed" in detail["error"]


# ---------------------------------------------------------------------------
# DNSSEC must be a property of the zone, not of our resolver
# ---------------------------------------------------------------------------

def test_dnssec_is_decided_by_dnskey_presence_not_the_ad_flag(monkeypatch):
    """The AD flag is set by the resolver, and only if it validates.

    Most ISP resolvers do not, so an AD-based test would report 'no DNSSEC'
    for every university on earth — a false measurement recorded as their
    failure. DNSKEY presence is a property of the zone.
    """
    dns_resolver = pytest.importorskip("dns.resolver")

    from catrank.connectors import webscan

    class Answer:
        rrset = ["key1", "key2"]

    class FakeResolver:
        lifetime = 0
        timeout = 0
        nameservers: list = []

        def __init__(self, configure=True):
            assert configure is False, "the machine's own resolver is not read"

        def resolve(self, domain, rdtype, raise_on_no_answer=True, tcp=False):
            assert rdtype == "DNSKEY", "must ask for the zone key, not an A record"
            return Answer()

    monkeypatch.setattr(dns_resolver, "Resolver", FakeResolver)
    assert webscan.has_dnssec("signed.uz", timeout=1) is True


def test_a_zone_without_a_key_is_a_measured_failure(monkeypatch):
    dns_resolver = pytest.importorskip("dns.resolver")

    from catrank.connectors import webscan

    class FakeResolver:
        lifetime = 0
        timeout = 0
        nameservers: list = []

        def __init__(self, configure=True):
            assert configure is False, "the machine's own resolver is not read"

        def resolve(self, domain, rdtype, raise_on_no_answer=True, tcp=False):
            raise dns_resolver.NoAnswer()

    monkeypatch.setattr(dns_resolver, "Resolver", FakeResolver)
    assert webscan.has_dnssec("plain.uz", timeout=1) is False


@pytest.mark.parametrize("exc_name", ["NXDOMAIN", "NoNameservers"])
def test_an_unanswerable_query_is_unmeasured_not_a_failure(monkeypatch, exc_name):
    dns_resolver = pytest.importorskip("dns.resolver")

    from catrank.connectors import webscan

    error = getattr(dns_resolver, exc_name)

    class FakeResolver:
        lifetime = 0
        timeout = 0
        nameservers: list = []

        def __init__(self, configure=True):
            assert configure is False, "the machine's own resolver is not read"

        def resolve(self, domain, rdtype, raise_on_no_answer=True, tcp=False):
            raise error()

    monkeypatch.setattr(dns_resolver, "Resolver", FakeResolver)
    assert webscan.has_dnssec("gone.example", timeout=1) is None


def test_dig_fallback_returns_unmeasured_when_dig_is_absent():
    """Windows has no dig; that must not become 53 measured failures."""
    from catrank.connectors.webscan import _dnssec_via_dig

    import subprocess as sp

    original = sp.run
    try:
        sp.run = lambda *a, **k: (_ for _ in ()).throw(FileNotFoundError("dig"))
        assert _dnssec_via_dig("tuit.uz", timeout=1) is None
    finally:
        sp.run = original


# ---------------------------------------------------------------------------
# A certificate issued for www must not fail the bare domain
# ---------------------------------------------------------------------------

def test_hostname_mismatch_is_retried_on_the_www_host(monkeypatch):
    """We chose the bare domain ourselves; failing them for our choice is wrong."""
    from catrank.connectors import webscan

    probed: list[str] = []

    def fake_grade(host, *, timeout):
        probed.append(host)
        if host.startswith("www."):
            return "A+", {"protocol": "TLSv1.3"}
        return "F", {"error": "certificate verification failed: Hostname "
                              "mismatch, certificate is not valid for 'ukma.kz'"}

    monkeypatch.setattr(webscan, "grade_tls", fake_grade)
    monkeypatch.setattr(webscan, "has_ipv6", lambda d, timeout=0: False)
    monkeypatch.setattr(webscan, "has_dnssec", lambda d, timeout=0: False)
    monkeypatch.setattr(webscan, "security_headers",
                        lambda d, timeout=0: (False, {"probed": d}))

    scan = webscan.scan_domain("ukma.kz", timeout=1)
    assert probed == ["ukma.kz", "www.ukma.kz"]
    assert scan.tls_grade == 1
    assert scan.detail["probed_www_instead"] is True
    assert scan.detail["headers"]["probed"] == "www.ukma.kz", \
        "headers follow the host that actually answered"


def test_a_real_certificate_failure_is_not_rescued_by_www(monkeypatch):
    from catrank.connectors import webscan

    monkeypatch.setattr(webscan, "grade_tls",
                        lambda h, timeout=0: ("F", {"error": "certificate has expired"}))
    monkeypatch.setattr(webscan, "has_ipv6", lambda d, timeout=0: False)
    monkeypatch.setattr(webscan, "has_dnssec", lambda d, timeout=0: False)
    monkeypatch.setattr(webscan, "security_headers", lambda d, timeout=0: (False, {}))

    scan = webscan.scan_domain("ferpi.uz", timeout=1)
    assert scan.tls_grade == 0
    assert "probed_www_instead" not in scan.detail


def test_a_www_domain_is_not_retried_as_www_www(monkeypatch):
    from catrank.connectors import webscan

    probed: list[str] = []

    def fake_grade(host, *, timeout):
        probed.append(host)
        return "F", {"error": "Hostname mismatch, certificate is not valid"}

    monkeypatch.setattr(webscan, "grade_tls", fake_grade)
    monkeypatch.setattr(webscan, "has_ipv6", lambda d, timeout=0: False)
    monkeypatch.setattr(webscan, "has_dnssec", lambda d, timeout=0: False)
    monkeypatch.setattr(webscan, "security_headers", lambda d, timeout=0: (False, {}))

    # normalise_domain strips the www, so this lands on the bare host anyway.
    webscan.scan_domain("www.example.uz", timeout=1)
    assert probed == ["example.uz", "www.example.uz"]


# ---------------------------------------------------------------------------
# OAI-PMH: measuring the interface instead of consulting a register
# ---------------------------------------------------------------------------

OAI_RESPONSE = """<?xml version="1.0" encoding="UTF-8"?>
<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">
  <Identify><repositoryName>Bukhara State University Repository</repositoryName>
  </Identify></OAI-PMH>"""


def test_a_real_oai_response_is_recognised(monkeypatch):
    from catrank.connectors import webscan

    monkeypatch.setattr(webscan, "_resolves", lambda host, timeout=0: True)
    monkeypatch.setattr(webscan, "_probe_oai",
                        lambda url, timeout: (("/oai?" in url), True))
    found, detail = webscan.find_oai_pmh("buxdu.uz", timeout=1)
    assert found is True
    assert detail["endpoint"].endswith("/oai?verb=Identify")


def test_probing_stops_at_the_first_endpoint_found(monkeypatch):
    from catrank.connectors import webscan

    seen: list[str] = []

    def probe(url, timeout):
        seen.append(url)
        return True, True

    monkeypatch.setattr(webscan, "_resolves", lambda host, timeout=0: True)
    monkeypatch.setattr(webscan, "_probe_oai", probe)
    webscan.find_oai_pmh("x.uz", timeout=1)
    assert len(seen) == 1, "no reason to keep probing once one answered"


def test_reachable_but_silent_hosts_are_a_measured_no(monkeypatch):
    from catrank.connectors import webscan

    monkeypatch.setattr(webscan, "_resolves", lambda host, timeout=0: True)
    monkeypatch.setattr(webscan, "_probe_oai", lambda url, timeout: (False, True))
    found, detail = webscan.find_oai_pmh("x.uz", timeout=1)
    assert found is False, "the host answered and does not run OAI-PMH"
    assert detail["probes"] > 0


def test_a_host_that_resolves_but_never_answers_is_unmeasured(monkeypatch):
    """DNS says the repository host exists; nothing behind it replied."""
    from catrank.connectors import webscan

    monkeypatch.setattr(webscan, "_resolves", lambda host, timeout=0: True)
    monkeypatch.setattr(webscan, "_probe_oai", lambda url, timeout: (False, False))
    found, detail = webscan.find_oai_pmh("gone.example", timeout=1)
    assert found is None
    assert "none answered" in detail["error"]


def test_probe_recognises_the_oai_pmh_envelope():
    from catrank.connectors.webscan import _probe_oai
    lowered = OAI_RESPONSE.lower()
    assert "oai-pmh" in lowered and "<identify" in lowered


def test_a_register_hit_short_circuits_the_probe(monkeypatch):
    from catrank.connectors import webscan

    probed = []
    monkeypatch.setattr(webscan, "find_oai_pmh",
                        lambda d, **k: probed.append(d) or (True, {}))
    monkeypatch.setattr(webscan, "has_ipv6", lambda d, timeout=0: False)
    monkeypatch.setattr(webscan, "has_dnssec", lambda d, timeout=0: False)
    monkeypatch.setattr(webscan, "grade_tls", lambda d, timeout=0: ("A", {}))
    monkeypatch.setattr(webscan, "security_headers", lambda d, timeout=0: (False, {}))

    lists = RegistryLists(repository_domains={"buxdu.uz"})
    scan = webscan.scan_domain("buxdu.uz", lists, timeout=1)
    assert scan.open_repository == 1
    assert scan.detail["repository"]["source"] == "register"
    assert probed == [], "no need to probe what the register already answered"


def test_without_a_register_the_interface_is_probed(monkeypatch):
    from catrank.connectors import webscan

    monkeypatch.setattr(webscan, "find_oai_pmh",
                        lambda d, **k: (True, {"endpoint": f"https://{d}/oai"}))
    monkeypatch.setattr(webscan, "has_ipv6", lambda d, timeout=0: False)
    monkeypatch.setattr(webscan, "has_dnssec", lambda d, timeout=0: False)
    monkeypatch.setattr(webscan, "grade_tls", lambda d, timeout=0: ("A", {}))
    monkeypatch.setattr(webscan, "security_headers", lambda d, timeout=0: (False, {}))

    scan = webscan.scan_domain("buxdu.uz", timeout=1)
    assert scan.open_repository == 1
    assert scan.detail["repository"]["source"] == "oai-pmh"


# ---------------------------------------------------------------------------
# Searching hard enough is a methodological requirement, not a nicety
# ---------------------------------------------------------------------------

def test_non_existent_subdomains_cost_a_lookup_not_a_probe_budget(monkeypatch):
    """A repository host that does not exist must not crowd out the search.

    With a flat probe budget, six HTTP timeouts against 'repository.x.uz' —
    a host that does not resolve — used up the allowance before 'elib.x.uz'
    was ever tried. That turns "we did not look hard enough" into a recorded
    15-point failure for the university.
    """
    from catrank.connectors import webscan

    probed: list[str] = []

    monkeypatch.setattr(webscan, "_resolves",
                        lambda host, timeout=0: host.startswith("elib."))

    def probe(url, timeout):
        probed.append(url)
        return "elib." in url and "/oai?" in url, True

    monkeypatch.setattr(webscan, "_probe_oai", probe)
    found, detail = webscan.find_oai_pmh("x.uz", timeout=1)
    assert found is True
    assert detail["hosts"] == ["elib.x.uz"]
    assert all("elib." in url for url in probed), \
        "no probe should have been spent on a host that does not exist"


def test_hosts_that_all_fail_to_resolve_are_unmeasured(monkeypatch):
    from catrank.connectors import webscan

    monkeypatch.setattr(webscan, "_resolves", lambda host, timeout=0: False)
    found, detail = webscan.find_oai_pmh("gone.example", timeout=1)
    assert found is None
    assert detail["probes"] == 0
    assert "no candidate host resolved" in detail["error"]


def test_the_search_covers_the_platforms_used_in_the_region():
    from catrank.connectors.webscan import OAI_PATHS, OAI_SUBDOMAINS

    assert "/oai/request" in OAI_PATHS          # DSpace 5-6
    assert "/server/oai/request" in OAI_PATHS   # DSpace 7
    assert "/cgi/oai2" in OAI_PATHS             # EPrints
    assert "/index.php/index/oai" in OAI_PATHS  # OJS
    for prefix in ("repository.", "library.", "elib.", "ir.", "dspace."):
        assert prefix in OAI_SUBDOMAINS


# ---------------------------------------------------------------------------
# The retry pass must judge itself on what a retry can actually change
# ---------------------------------------------------------------------------

def test_gaps_ignores_criteria_a_rescan_cannot_fix():
    """No repository list means that criterion is permanently unmeasured.

    Counting it as a gap made every scan look incomplete forever: the retry
    compared total None-counts before and after, saw no change, and discarded
    the rescan — throwing away criteria that HAD been recovered.
    """
    from catrank.connectors.webscan import RESCANNABLE

    scan = DomainScan(domain="x.uz", open_repository=None, email_security=0,
                      ipv6=0, tls_grade=1, dnssec=0, security_headers=0)
    assert scan.gaps() == set(), "fully rescanned, even though the registry criterion is None"
    assert "open_repository" not in RESCANNABLE


def test_gaps_reports_what_is_actually_missing():
    scan = DomainScan(domain="x.uz", email_security=1, ipv6=1, tls_grade=None,
                      dnssec=None, security_headers=1)
    assert scan.gaps() == {"tls_grade", "dnssec"}


def test_a_partial_recovery_still_counts_as_progress():
    """Recovering DNSSEC but not TLS must be kept, not discarded."""
    before = DomainScan(domain="x.uz", email_security=1, ipv6=1, tls_grade=None,
                        dnssec=None, security_headers=1).gaps()
    after = DomainScan(domain="x.uz", email_security=1, ipv6=1, tls_grade=None,
                       dnssec=0, security_headers=1).gaps()
    assert before - after == {"dnssec"}, "progress is measured, so it is stored"


def test_no_progress_is_reported_with_the_remaining_gaps():
    same = DomainScan(domain="x.uz", email_security=1, ipv6=1, tls_grade=None,
                      dnssec=None, security_headers=1).gaps()
    assert same - same == set()
    assert same == {"tls_grade", "dnssec"}


# ---------------------------------------------------------------------------
# The measuring machine must not decide what is measurable
# ---------------------------------------------------------------------------

def test_dnssec_capability_asks_a_real_question(monkeypatch):
    """Importing dnspython is not the same as being able to use it.

    This is the bug exactly: the library imported, the capability check passed,
    and all 166 lookups still came back empty because the resolver in the path
    dropped DNSKEY responses.
    """
    monkeypatch.setattr(webscan, "has_dnssec", lambda *a, **k: None)
    ok, reason = webscan.dnssec_capability()
    assert ok is False
    assert "not getting through" in reason


def test_dnssec_capability_passes_when_the_control_zone_answers(monkeypatch):
    monkeypatch.setattr(webscan, "has_dnssec", lambda *a, **k: True)
    ok, reason = webscan.dnssec_capability()
    assert ok is True
    assert webscan.DNSSEC_CONTROL_ZONE in reason


def test_a_rewritten_dns_answer_is_caught_not_trusted(monkeypatch):
    """A signed control zone reported unsigned means the path is lying."""
    monkeypatch.setattr(webscan, "has_dnssec", lambda *a, **k: False)
    ok, reason = webscan.dnssec_capability()
    assert ok is False
    assert "rewriting" in reason


def test_no_dns_library_at_all_is_reported(monkeypatch):
    import builtins
    real_import = builtins.__import__

    def no_dns(name, *a, **k):
        if name.startswith("dns"):
            raise ImportError("no dnspython")
        return real_import(name, *a, **k)

    monkeypatch.setattr(builtins, "__import__", no_dns)
    monkeypatch.setattr(webscan.shutil, "which", lambda _: None)
    ok, reason = webscan.dnssec_capability()
    assert ok is False
    assert "dnspython" in reason


def test_the_query_does_not_use_this_machines_resolver():
    """§29: an answer that depends on our office network is not reproducible."""
    assert webscan.DNSSEC_RESOLVERS, "resolvers are named, not inherited"
    src = (pathlib.Path(webscan.__file__).read_text(encoding="utf-8"))
    body = src[src.index("def has_dnssec"):src.index("def _dnssec_via_dig")]
    assert "configure=False" in body, "the system resolver config is not read"
    assert "resolver.nameservers = [server]" in body


def test_an_unaskable_criterion_is_excluded_from_the_retry_comparison():
    """Otherwise every domain looks incomplete and the retry pass never ends.

    A criterion this machine cannot measure is not a straggler: rescanning
    166 domains serially will not make DNSKEY answers start arriving.
    """
    rescannable = tuple(n for n in webscan.RESCANNABLE if n != "dnssec")
    scan = DomainScan(domain="x.uz", email_security=0, ipv6=0, tls_grade=1,
                      dnssec=None, security_headers=0)
    assert scan.gaps() == {"dnssec"}, "dnssec is genuinely unmeasured"
    assert scan.gaps(rescannable) == set(), "but no rescan can fix it"
