"""ROR connector — Nizom v5.1 §14, §21 and Appendix 3 indicator 13.

The Research Organization Registry is the backbone of the whole index: §14
makes a ROR ID the sole condition for entering it, and §2 calls it "the single
basis of all bibliometric linkage".  This connector supplies three things.

1. **Eligibility (§14).**  Registered in ROR, organisation type "Education",
   located in a covered country, and carrying an active official domain.

2. **Indicator 13, the ``ror_completeness`` criterion (25 of its 100 points).**
   Appendix 3 asks for completeness of the record across four elements — name
   variants, domain, organisation type and geographic data — awarded
   "proportionally to completeness".  So the criterion is a fraction, not a
   yes/no.

3. **The affiliation name registry (§21).**  Every name variant ROR knows:
   aliases, acronyms, labels in other languages, historical names.  §21 makes
   the secretariat maintain this list across cycles and publish it in full;
   ROR is where it starts.

Why the completeness criterion is worth its 25 points: it is the one place
where the index asks a university to improve something it fully controls, and
where doing so measurably improves its own result.  A complete ROR record
raises BSK, which narrows the confidence interval on every other indicator
(§24, §40).  That is the incentive Appendix 3 designed, and it is also the
technical precondition for Phase II (§61).

The connector reads ROR v2 and falls back to the v1 shape, because the public
API still serves both and mirrors in the region are not always current.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Iterable

from ..model import Institution, Provenance, RawInputs, Status
from .base import HttpSource, normalise_domain

API_V2 = "https://api.ror.org/v2"
API_V1 = "https://api.ror.org"

# Appendix 3, indicator 13: the four elements of a complete record. Each
# contributes an equal share of the 25 points.
COMPLETENESS_ELEMENTS = ("name_variants", "domain", "organisation_type", "geography")


@dataclass
class RorRecord:
    """A parsed ROR entry, normalised across the v1 and v2 shapes."""

    ror_id: str
    name: str = ""
    country_code: str = ""
    types: tuple[str, ...] = ()
    domains: tuple[str, ...] = ()
    name_variants: tuple[str, ...] = ()
    status: str = ""
    established: int | None = None
    has_geography: bool = False
    # ROR's own hierarchy: which records this one is a parent or child of.
    # This is what makes branch aggregation an open, reproducible fact rather
    # than a list the operator maintains by hand (§10).
    parents: tuple[str, ...] = ()
    children: tuple[str, ...] = ()
    # §14, §18: the record that replaced this one. ROR marks a renamed or
    # merged university "inactive" and points at its successor; the university
    # itself did not stop existing and its publications are still real.
    successors: tuple[str, ...] = ()
    predecessors: tuple[str, ...] = ()
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def is_branch(self) -> bool:
        return bool(self.parents)

    # -- §14 -------------------------------------------------------------
    @property
    def is_education(self) -> bool:
        return any(t.lower() == "education" for t in self.types)

    @property
    def is_active(self) -> bool:
        # ROR marks superseded entries "inactive" or "withdrawn".
        return self.status.lower() in ("", "active")

    @property
    def primary_domain(self) -> str:
        return self.domains[0] if self.domains else ""

    # -- Appendix 3, indicator 13 ----------------------------------------
    def completeness(self) -> tuple[float, dict[str, bool]]:
        """Fraction of the four required elements present, and the breakdown.

        The breakdown is published with the result so a university can see
        exactly which element to fix rather than being told only a number.
        """
        present = {
            # More than the display name itself: an alias, acronym or
            # translated label. This is what makes affiliation matching work
            # for a university that publishes under several names (§21).
            "name_variants": len(self.name_variants) > 0,
            "domain": bool(self.domains),
            "organisation_type": bool(self.types),
            "geography": self.has_geography,
        }
        fraction = sum(present.values()) / len(COMPLETENESS_ELEMENTS)
        return fraction, present


def _clean(value: Any) -> str:
    return str(value or "").strip()


def _domain_tuple(values: Any) -> tuple[str, ...]:
    """Bare hostnames, de-duplicated, order preserved."""
    out: list[str] = []
    for value in values or []:
        domain = normalise_domain(_clean(value))
        if domain and domain not in out:
            out.append(domain)
    return tuple(out)



def _relationships(payload: dict) -> dict[str, tuple[str, ...]]:
    """ROR relationships as bare IDs, grouped by kind, from either schema.

    ROR names the relationship from the perspective of the record you are
    reading: a branch carries type "parent" pointing at its university, and the
    university carries type "child" pointing back. Both directions are stored
    so a group can be assembled from whichever record is fetched first.

    "successor" and "predecessor" are kept for the same reason and matter more
    than they look. ROR marks a renamed or merged university *inactive* and
    points at the record that replaced it. Read literally, §14 then throws that
    university out of the index — but it did not close, it was renamed, and the
    2021-2025 publications it made under the old name are still its own. The
    zero cycle found eight such records among 168, including Ferghana
    Polytechnical Institute and Tashkent Medical Academy. Dropping them would
    breach §13, which guarantees every qualifying university a place.
    """
    out: dict[str, list[str]] = {
        "parent": [], "child": [], "successor": [], "predecessor": []}
    for rel in payload.get("relationships") or []:
        kind = str(rel.get("type", "")).strip().lower()
        ident = _clean(rel.get("id")).rsplit("/", 1)[-1]
        if not ident or kind not in out:
            continue
        if ident not in out[kind]:
            out[kind].append(ident)
    return {k: tuple(v) for k, v in out.items()}


def parse_record(payload: dict) -> RorRecord:
    """Parse a ROR organisation, accepting both the v2 and v1 shapes."""
    ror_url = _clean(payload.get("id"))
    ror_id = ror_url.rsplit("/", 1)[-1]

    if "names" in payload:                       # ---- v2 ----
        display = ""
        variants: set[str] = set()
        for entry in payload.get("names") or []:
            value = _clean(entry.get("value"))
            if not value:
                continue
            kinds = {str(t).lower() for t in (entry.get("types") or [])}
            if "ror_display" in kinds:
                display = value
            else:
                variants.add(value)
        variants.discard(display)

        locations = payload.get("locations") or []
        country = ""
        has_geo = False
        for loc in locations:
            details = loc.get("geonames_details") or {}
            country = country or _clean(details.get("country_code"))
            if details.get("lat") is not None and details.get("lng") is not None:
                has_geo = True
            if _clean(details.get("name")):
                has_geo = True

        domains = _domain_tuple(payload.get("domains") or [])
        if not domains:
            domains = _domain_tuple(
                link.get("value")
                for link in (payload.get("links") or [])
                if str(link.get("type", "")).lower() == "website"
            )

        return RorRecord(
            ror_id=ror_id,
            name=display,
            country_code=country.upper(),
            types=tuple(_clean(t) for t in (payload.get("types") or [])),
            domains=domains,
            name_variants=tuple(sorted(variants)),
            status=_clean(payload.get("status")),
            established=payload.get("established"),
            has_geography=has_geo and bool(country),
            parents=_relationships(payload)["parent"],
            children=_relationships(payload)["child"],
            successors=_relationships(payload)["successor"],
            predecessors=_relationships(payload)["predecessor"],
            raw=payload,
        )

    # ---- v1 ----
    display = _clean(payload.get("name"))
    variants = {
        _clean(v) for v in
        list(payload.get("aliases") or [])
        + list(payload.get("acronyms") or [])
        + [lbl.get("label") for lbl in (payload.get("labels") or [])]
    }
    variants = {v for v in variants if v and v != display}

    country = _clean((payload.get("country") or {}).get("country_code"))
    addresses = payload.get("addresses") or []
    has_geo = bool(country) and any(
        (a.get("lat") is not None and a.get("lng") is not None) or _clean(a.get("city"))
        for a in addresses
    )

    return RorRecord(
        ror_id=ror_id,
        name=display,
        country_code=country.upper(),
        types=tuple(_clean(t) for t in (payload.get("types") or [])),
        domains=_domain_tuple(payload.get("links") or []),
        name_variants=tuple(sorted(variants)),
        status=_clean(payload.get("status")),
        established=payload.get("established"),
        has_geography=has_geo,
        parents=_relationships(payload)["parent"],
        children=_relationships(payload)["child"],
        successors=_relationships(payload)["successor"],
        predecessors=_relationships(payload)["predecessor"],
        raw=payload,
    )


class RorConnector:
    """Reads the ROR registry."""

    def __init__(
        self,
        *,
        cache_dir: Path | str,
        mailto: str = "",
        use_cache: bool = True,
        use_v2: bool = True,
    ):
        self.use_v2 = use_v2
        self.http = HttpSource(
            name="ror",
            base_url=API_V2 if use_v2 else API_V1,
            cache_dir=Path(cache_dir),
            # ROR documents no mailto parameter and its list endpoint answers
            # an unrecognised one with an empty result set. Keep the address
            # where ROR does ask for it — the User-Agent — and out of the query.
            mailto=mailto,
            mailto_in_query=False,
            # ROR allows 2000 requests per 5 minutes; this stays well inside it.
            polite_delay=0.2,
            version=f"ROR {'v2' if use_v2 else 'v1'} fetched {date.today().isoformat()}",
            use_cache=use_cache,
        )
        self._mailto = mailto

    def fetch(self, ror_id: str) -> RorRecord | None:
        """Fetch one organisation. ``ror_id`` may be bare or a full URL."""
        ident = str(ror_id).strip().rsplit("/", 1)[-1]
        if not ident:
            return None
        payload, _ = self.http.get(f"organizations/{ident}", {})
        if not payload or not payload.get("id"):
            return None
        return parse_record(payload)


# ---------------------------------------------------------------------------
# Applying ROR to the index
# ---------------------------------------------------------------------------

def eligibility_failures(record: RorRecord, countries: Iterable[str]) -> list[str]:
    """§14 a)-d) as a list of reasons, empty when the organisation qualifies.

    §14 e) — military and paramilitary institutions — is not decidable from
    ROR metadata and stays a secretariat judgement.
    """
    wanted = {str(c).upper() for c in countries}
    reasons: list[str] = []
    if not record.is_active and not record.successors:
        # "Inactive" in ROR covers two very different things, and §14 reads
        # them the same way. One is an organisation that closed. The other is
        # one that was renamed or merged — ROR retires the old record and
        # points at the successor. Eight of the zero cycle's 168 records were
        # the second kind, including Ferghana Polytechnical Institute with 516
        # publications and Tashkent Medical Academy. All are open universities.
        #
        # Where the successor is itself in the index, §18's machinery rolls the
        # old record into it and this test never runs. Where it is not — the
        # successor has too little output to be a candidate, or none at all —
        # the retired record is the only representation the university has in
        # the data, and excluding it deletes a real university from a table
        # §13 promises will contain every qualifying one.
        reasons.append(f"ROR record is {record.status or 'not active'}")
    if not record.is_education:
        reasons.append(
            f"§14 b): ROR type is {', '.join(record.types) or 'unset'}, not Education"
        )
    if record.country_code not in wanted:
        reasons.append(f"§6: located in {record.country_code or 'unknown'}")
    if not record.domains:
        reasons.append("§14 d): no official domain in the ROR record")
    return reasons


def to_raw_inputs(
    record: RorRecord,
    *,
    collected_at: date,
    source_version: str = "",
) -> RawInputs:
    """Indicator 13 — the ``ror_completeness`` criterion only.

    The other three criteria (ORCID share, DOI share, ROR-in-affiliation) come
    from the OpenAlex connector.  Each connector writes only what it measures;
    the store merges them by input name, so the order the two run in does not
    matter.
    """
    fraction, present = record.completeness()
    missing = [name for name, ok in present.items() if not ok]
    note = f"ROR completeness {fraction:.0%}"
    if missing:
        note += "; missing: " + ", ".join(missing)

    return RawInputs(
        institution=record.ror_id,
        indicator_id=13,
        values={"ror_completeness": fraction},
        provenance=Provenance(
            source="ror",
            source_version=source_version,
            query=f"organizations/{record.ror_id}",
            collected_at=collected_at,
            note=note,
        ),
    )


def apply_to_institution(inst: Institution, record: RorRecord,
                         countries: Iterable[str]) -> Institution:
    """Fill the domain from ROR and re-apply the §14 screen.

    A §14 failure is decisive: such an organisation is not in the index at all,
    which is a stronger outcome than the §15 "developing participant" status.
    """
    inst.domain = record.primary_domain
    if not inst.name:
        inst.name = record.name
    if not inst.country:
        inst.country = record.country_code

    failures = eligibility_failures(record, countries)
    if failures:
        inst.status = Status.INELIGIBLE
        for reason in failures:
            if reason not in inst.exclusion_reasons:
                inst.exclusion_reasons.append(reason)
    return inst


def registry_rows(record: RorRecord) -> list[tuple[str, str, str]]:
    """§21 affiliation name registry rows: (ror_id, variant, origin)."""
    rows = [(record.ror_id, record.name, "ror")] if record.name else []
    rows += [(record.ror_id, variant, "ror") for variant in record.name_variants]
    return rows
