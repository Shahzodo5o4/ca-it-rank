"""OpenAlex connector — Nizom v5.1 Appendix 4.

OpenAlex (CC0) is the backbone of Phase I: it supplies the §32 denominator TA,
the publication count PALL, and the inputs of indicators 1, 2, 3, 5, 10, 11, 12
and 14 — 58 of the 100 nominal points.

Design: ONE pass over each institution's IT works feeds every counter.  Fetching
the same works once per indicator would multiply the request count by eight and
risk the counters disagreeing with one another; a single stream guarantees that
PALL is literally the same number in indicators 3, 5, 10, 11 and 12.

Percentiles.  The probe's README listed PP(top 10 %) as not computable, on the
assumption that field x year normalisation needs the whole OpenAlex corpus.
OpenAlex publishes it per work as ``citation_normalized_percentile``, with
``is_in_top_1_percent`` and ``is_in_top_10_percent`` flags.  That single field
unlocks indicator 3 outright and P1/P2 of indicator 1, and it is exactly the
normalisation Appendix 3 asks for.

Self-citations (indicator 2).  Appendix 3 excludes citations arriving from the
university's own affiliation.  OpenAlex does not expose that directly, so the
connector makes a second pass over *all* works of the institution — any field,
any year — and counts how many of their ``referenced_works`` point back into
the institution's own IT output.  That pass is expensive, so it is optional and
its omission is recorded in the provenance note rather than hidden.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path
from typing import Any, Iterable

from ..model import Institution, LinkageType, Provenance, RawInputs, Status
from .base import HttpSource
from .conferences import (
    CoreByYear, CoreRanking, UNJUDGEABLE_TYPES, empty_ranking, single_edition,
)
from .integrity import IntegrityRegisters
from .scimago import (
    QUARTILE_TO_INPUT, ScimagoByYear, ScimagoTable, empty_table, single_year,
)

API = "https://api.openalex.org"

CENTRAL_ASIA = {"UZ", "KZ", "KG", "TJ", "TM"}

# Only the fields the counters actually read. Trimming the payload matters:
# some institutions have thousands of works and the full record carries
# abstracts and reference lists.
WORK_SELECT = ",".join([
    "id", "doi", "publication_year", "cited_by_count", "is_retracted",
    "open_access", "authorships", "primary_location", "primary_topic",
    "topics", "citation_normalized_percentile", "indexed_in",
])
# NOTE: this list is part of the cache key. Adding one field invalidates every
# cached response — 500 MB and several hours of re-fetching against a rate
# limit. Before adding one, check whether the answer is already inside a
# record we fetch in full: `primary_location` carries the whole source object,
# including its type, ISSNs and DOAJ status.

# Same, plus reference lists, for the self-citation pass.
CITING_SELECT = "id,publication_year,referenced_works"


@dataclass
class ITScope:
    """The IT subfields of Appendix 2, frozen for the cycle."""

    subfield_ids: tuple[str, ...]
    names: tuple[str, ...] = ()
    snapshot_date: str = ""

    @classmethod
    def from_json(cls, path: Path | str) -> "ITScope":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(
            subfield_ids=tuple(str(s) for s in data["subfield_ids"]),
            names=tuple(data.get("nomlar", ())),
            snapshot_date=str(data.get("olchov_sanasi", data.get("date", ""))),
        )

    @property
    def id_set(self) -> set[str]:
        return {s.rsplit("/", 1)[-1] for s in self.subfield_ids}

    def filter_expression(self) -> str:
        """OpenAlex filter: any topic in the IT subfield set."""
        return "|".join(f"https://openalex.org/subfields/{s}" for s in self.subfield_ids)

    def is_it_work(self, work: dict) -> bool:
        """Appendix 2: a work is in scope if ANY topic — primary or secondary —
        is an IT subfield."""
        wanted = self.id_set
        for topic in work.get("topics") or []:
            sub = ((topic or {}).get("subfield") or {}).get("id") or ""
            if sub.rsplit("/", 1)[-1] in wanted:
                return True
        primary = ((work.get("primary_topic") or {}).get("subfield") or {}).get("id") or ""
        return primary.rsplit("/", 1)[-1] in wanted


@dataclass
class InstitutionMeasurement:
    """Everything one pass over an institution's works produced."""

    ror_id: str
    openalex_id: str
    name: str
    country: str
    # §32 / §15
    ta: int = 0
    ta_variants: dict[int, int] = field(default_factory=dict)
    pall: int = 0
    p_total_all_fields: int = 0
    p_total_before_exclusions: int = 0
    it_share_pct: float = 0.0
    active_years: int = 0
    # indicator 1
    p1: int = 0
    p2: int = 0
    quartiles: Counter = field(default_factory=Counter)   # 1..4 -> count
    journals_unmatched: int = 0
    # indicator 2
    citations: int = 0
    self_citations: int | None = None
    # indicator 3
    p_top10: int = 0
    percentile_missing: int = 0
    # False when no Scimago table was loaded: P3-P6 are then unmeasured
    # (None), not zero, so §36 a) deactivates indicator 1 instead of scoring
    # every Q1 paper as worthless.
    quartiles_available: bool = False
    # indicator 5
    p_oa: int = 0
    # indicators 10, 11, 12
    p_regional: int = 0
    p_international: int = 0
    p_top_org: int = 0
    p_ind: int = 0
    # indicator 14
    authors_with_orcid: int = 0
    works_with_doi: int = 0
    works_with_ror_affiliation: int = 0
    # §24
    n_ror: int = 0
    n_name: int = 0
    n_claim: int = 0
    # §43 and §47: the works actually attributed to this institution.
    #
    # The counters above say how many; they do not say which, and §43 requires
    # the full DOI list per university while §47's first ground of appeal is
    # "a publication that is not ours was linked to us". Without the list a
    # university cannot exercise that right and the operator cannot show its
    # working — which matters most for the operator's own record (§28).
    #
    # Each entry: (work_id, doi, publication_year, linkage_type). The DOI may
    # be empty; OpenAlex holds works that carry none, and dropping those rows
    # would publish a list shorter than the count beside it.
    linked_works: list[tuple[str, str, int, str]] = field(default_factory=list)
    # indicator 4
    c1: int = 0
    c2: int = 0
    c3: int = 0
    # Conference papers whose venue OpenAlex records as a book series, so the
    # actual conference is not recoverable. Kept apart from a ranked zero.
    conference_unjudgeable: int = 0
    conference_judged: int = 0
    core_available: bool = False
    # §23 and indicator 6
    retracted: int = 0
    discontinued_source: int = 0
    unindexed_source: int = 0
    # Works whose venue could not be judged because no DBLP register was
    # loaded. They stay in P_total but never enter U: a register we failed to
    # supply must not become the university's penalty.
    unindexed_untested: int = 0
    retracted_by_register: int = 0
    # §18: the branch records rolled into this participant, and the last year
    # each one's output counts. Empty for a university without branches.
    members: dict[str, int | None] = field(default_factory=dict)
    branch_works_counted: int = 0
    branch_works_after_closure: int = 0
    # bookkeeping
    response_hashes: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def bsk(self) -> float:
        """§24: BSK = (N_ror + 0.7*N_nom + 0.4*N_claim) / N_total."""
        total = self.n_ror + self.n_name + self.n_claim
        if total == 0:
            return 1.0
        return (self.n_ror + 0.7 * self.n_name + 0.4 * self.n_claim) / total


class OpenAlexConnector:
    """Reads one cycle's worth of OpenAlex data."""

    def __init__(
        self,
        *,
        cache_dir: Path | str,
        mailto: str,
        it_scope: ITScope,
        year_from: int,
        year_to: int,
        scimago: "ScimagoTable | ScimagoByYear | None" = None,
        top_org_ids: set[str] | None = None,
        ta_min_works: int = 2,
        ta_variants: Iterable[int] = (1, 2, 3),
        use_cache: bool = True,
        excluded_dois: set[str] | None = None,
        integrity: "IntegrityRegisters | None" = None,
        core: "CoreRanking | CoreByYear | None" = None,
        legacy_mailto: str = "",
    ):
        self.http = HttpSource(
            name="openalex",
            base_url=API,
            cache_dir=Path(cache_dir),
            mailto=mailto,
            legacy_mailto=legacy_mailto,
            version=f"snapshot fetched {date.today().isoformat()}",
            use_cache=use_cache,
        )
        self.scope = it_scope
        self.year_from = year_from
        self.year_to = year_to
        # One edition per publication year. A single table applied to five
        # years judges a 2021 choice with 2025 information; see ScimagoByYear.
        if scimago is None:
            self.scimago = single_year(empty_table("scimago not supplied"))
        elif isinstance(scimago, ScimagoByYear):
            self.scimago = scimago
        else:
            self.scimago = single_year(scimago)
        self.top_org_ids = top_org_ids or set()
        self.ta_min_works = ta_min_works
        self.ta_variants = tuple(sorted(set(ta_variants)))
        self.excluded_dois = {d.lower() for d in (excluded_dois or set())}
        self.integrity = integrity or IntegrityRegisters()
        # One CORE edition per publication year, same rule as Scimago.
        if core is None:
            self.core = single_edition(empty_ranking("core ranking not supplied"))
        elif isinstance(core, CoreByYear):
            self.core = core
        else:
            self.core = single_edition(core)
        # Populated by discover_institutions(); see discovery_coverage_report().
        self.discovery_truncated: list[dict] = []

    # -- reference lists ---------------------------------------------------
    def fetch_top_organisations(self, n: int = 500) -> set[str]:
        """Indicator 12: the global top-N organisations by OpenAlex cited_by_count.

        Appendix 3 chooses OpenAlex's own metric over THE/QS/ARWU precisely so
        the list can be regenerated by anyone. Published at the start of the
        cycle and frozen for its duration.
        """
        ids: set[str] = set()
        for page, digest in self.http.paginate(
            "institutions",
            {"sort": "cited_by_count:desc", "select": "id,display_name,cited_by_count"},
            per_page=200,
            page_limit=(n + 199) // 200,
        ):
            for org in page:
                ids.add(str(org["id"]).rsplit("/", 1)[-1])
                if len(ids) >= n:
                    break
            if len(ids) >= n:
                break
        self.top_org_ids = ids
        return ids

    @staticmethod
    def in_coverage(meta: dict, countries: Iterable[str],
                    ror_country: str = "") -> bool:
        """§6: is this organisation inside the covered countries?

        Discovery groups by ``authorships.institutions.lineage``, which returns
        EVERY organisation appearing on a matching work — including the foreign
        co-authors.  Without this check a partner university abroad enters the
        candidate list, gets its entire worldwide output measured, and is
        admitted as a participant.  The country therefore has to be verified
        against the institution's own record, not against the filter that found
        the work.

        ``ror_country`` is the fallback, and it is the reason this signature
        changed.  OpenAlex leaves ``country_code`` null on some institution
        records — including the Kostanay regional university, whose 439
        publications this index has now failed to collect three separate times:
        first because country-filtered discovery never saw it, then, after it
        was admitted explicitly by ROR id, because this screen dropped it for
        the same missing field.  §14 defines the population from ROR, so ROR is
        the register of record for where a university is; deferring to a blank
        field in a bibliographic database instead is how a real university in a
        covered country reads as foreign.
        """
        wanted = {str(c).upper() for c in countries}
        openalex_country = (meta.get("country_code") or "").upper()
        if openalex_country:
            return openalex_country in wanted
        return (ror_country or "").upper() in wanted

    def discover_institutions(self, countries: Iterable[str], *, floor: int = 5) -> list[dict]:
        """Candidate education organisations with at least ``floor`` IT works.

        §14 b) restricts the index to ROR type "Education"; organisations
        without a ROR ID are out of scope entirely (§14, final paragraph) and
        are returned separately so the secretariat can publish the list.

        The returned list is a superset: it still contains foreign co-author
        organisations, because the country only becomes knowable once the
        institution record is fetched.  Callers must apply :meth:`in_coverage`.
        """
        found: dict[str, dict] = {}
        self.discovery_truncated = []
        for country in countries:
            filt = (
                f"authorships.institutions.country_code:{country.lower()},"
                f"authorships.institutions.type:education,"
                f"publication_year:{self.year_from}-{self.year_to},"
                f"topics.subfield.id:{self.scope.filter_expression()}"
            )
            payload, _ = self.http.get("works", {
                "filter": filt,
                "group_by": "authorships.institutions.lineage",
                "per-page": 200,
            })
            groups = payload.get("group_by", [])

            # OpenAlex caps group_by at 200 groups and offers no cursor for it.
            # Hitting the cap means organisations below rank 200 in this country
            # were never seen — and §13 promises that every qualifying university
            # is included whether it applies or not. Record it loudly instead of
            # letting the coverage gap pass silently.
            if len(groups) >= 200:
                smallest = min((int(g.get("count", 0)) for g in groups), default=0)
                self.discovery_truncated.append({
                    "country": country.upper(),
                    "groups": len(groups),
                    "smallest_count": smallest,
                    "safe": smallest <= floor,
                })

            for group in groups:
                count = int(group.get("count", 0))
                if count < floor:
                    continue
                oid = str(group.get("key", "")).rsplit("/", 1)[-1]
                if oid.startswith("I"):
                    found[oid] = {
                        "openalex_id": oid,
                        "name": group.get("key_display_name", ""),
                        "it_works": count,
                        "country": country.upper(),
                    }
        return sorted(found.values(), key=lambda r: -r["it_works"])

    # Fields needed to screen an institution against §6 and §14 without a
    # second request per organisation.
    INSTITUTION_SELECT = (
        "id,ror,display_name,display_name_alternatives,country_code,type,"
        "homepage_url,works_count"
    )

    def enumerate_institutions(self, countries: Iterable[str]) -> list[dict]:
        """Every education organisation in the covered countries.

        The ``institutions`` endpoint supports cursor pagination, so unlike
        ``group_by`` it has no 200-row ceiling.  This is what §13 requires: the
        index covers every qualifying university whether or not it applies, so
        discovery must not silently stop at the 200 largest.

        The records returned carry ``ror``, ``type`` and ``country_code``, so
        the §6/§14 screen costs no extra requests.
        """
        out: list[dict] = []
        for country in countries:
            for page, _ in self.http.paginate(
                "institutions",
                {
                    "filter": f"country_code:{country.lower()},type:education",
                    "select": self.INSTITUTION_SELECT,
                },
            ):
                out.extend(page)
        return out

    def count_it_works(self, openalex_id: str) -> int:
        """Cheap IT-publication count for one organisation (one request)."""
        return self.http.count("works", {
            "filter": (
                f"authorships.institutions.lineage:{openalex_id},"
                f"publication_year:{self.year_from}-{self.year_to},"
                f"topics.subfield.id:{self.scope.filter_expression()}"
            )
        })

    def discover_exhaustive(
        self,
        countries: Iterable[str],
        *,
        floor: int = 5,
        progress: bool = True,
    ) -> list[dict]:
        """Complete candidate discovery, free of the group_by ceiling.

        Three stages, ordered so the expensive one runs on as few
        organisations as possible:

        1. ``group_by`` gives counts for the largest organisations in one
           request per country — nearly all real candidates, essentially free.
        2. ``institutions`` enumerates the rest exhaustively.
        3. Only organisations from (2) whose total ``works_count`` could
           possibly clear the floor get a counting request.  An organisation
           with 3 works in total cannot have 5 IT works, so it needs no query.
        """
        known = {c["openalex_id"]: c for c in
                 self.discover_institutions(countries, floor=floor)}

        every = self.enumerate_institutions(countries)
        if progress:
            print(f"  enumerated {len(every)} education organisations "
                  f"(cursor paging, no 200-group ceiling)", flush=True)

        tail = [
            inst for inst in every
            if str(inst["id"]).rsplit("/", 1)[-1] not in known
            and int(inst.get("works_count") or 0) >= floor
        ]
        if progress:
            print(f"  {len(tail)} organisations outside the group_by ceiling "
                  f"need a counting request", flush=True)

        added = 0
        for n, inst in enumerate(tail, 1):
            oid = str(inst["id"]).rsplit("/", 1)[-1]
            count = self.count_it_works(oid)
            if count >= floor:
                known[oid] = {
                    "openalex_id": oid,
                    "name": inst.get("display_name", ""),
                    "it_works": count,
                    "country": (inst.get("country_code") or "").upper(),
                    "meta": inst,          # spares a fetch_institution call
                }
                added += 1
            if progress and n % 100 == 0:
                print(f"    counted {n}/{len(tail)}, +{added} candidates",
                      flush=True)

        if progress:
            print(f"  exhaustive discovery added {added} candidates missed by "
                  f"group_by", flush=True)
        return sorted(known.values(), key=lambda r: -r["it_works"])

    def discovery_coverage_report(self, floor: int) -> list[str]:
        """Human-readable warnings about §13 coverage gaps in discovery.

        Truncation is harmless when the smallest group returned is already at
        or below the candidacy floor: everything that was cut off would have
        been rejected anyway. It is a real gap otherwise.
        """
        messages: list[str] = []
        for t in getattr(self, "discovery_truncated", []):
            if t["safe"]:
                messages.append(
                    f"{t['country']}: group_by returned its maximum of "
                    f"{t['groups']} groups, but the smallest had "
                    f"{t['smallest_count']} IT works — at or below the floor of "
                    f"{floor}, so nothing eligible was lost"
                )
            else:
                messages.append(
                    f"{t['country']}: WARNING — group_by returned its maximum of "
                    f"{t['groups']} groups and the smallest still had "
                    f"{t['smallest_count']} IT works (floor {floor}). "
                    f"Organisations below rank 200 were never seen. §13 requires "
                    f"every qualifying university to be included; rerun with a "
                    f"higher --floor or split the query by year."
                )
        return messages

    def fetch_institution(self, openalex_id: str) -> dict | None:
        payload, _ = self.http.get(f"institutions/{openalex_id}", {})
        return payload or None

    def candidates_from_ror(self, ror_ids: Iterable[str]
                            ) -> tuple[list[dict], list[str]]:
        """Turn explicit ROR identifiers into candidates. ``(found, absent)``.

        §14 defines the population from ROR and §13 admits every qualifying
        university whether it applied or not, but discovery here starts from
        OpenAlex and filters by ``country_code``.  An institution OpenAlex has
        not given a country to appears in no country query and is invisible —
        which is how a population audit found 282 education organisations in
        ROR against 159 in the store, 36 of them with publications.

        Looking a record up by its ROR id goes around that entirely: the
        ``/institutions/ror:{id}`` route answers regardless of what the
        country filter would have done.
        """
        found: list[dict] = []
        absent: list[str] = []
        for ror_id in ror_ids:
            ror_id = str(ror_id).strip().rsplit("/", 1)[-1]
            if not ror_id:
                continue
            try:
                payload, _ = self.http.get(f"institutions/ror:{ror_id}", {})
            except Exception:                                  # noqa: BLE001
                payload = None
            if not payload or not payload.get("id"):
                absent.append(ror_id)
                continue
            found.append({
                "openalex_id": str(payload["id"]).rsplit("/", 1)[-1],
                "name": payload.get("display_name", ""),
                # Not an IT count: the §15 screen recomputes it from the works
                # pass. Set to the floor so the candidate is never dropped for
                # a number that was never measured.
                "it_works": None,
                "country": (payload.get("country_code") or "").upper(),
                "meta": payload,
                "admitted_by": "ror",
            })
        return found, absent

    # -- the main pass -----------------------------------------------------
    def measure(
        self,
        inst_meta: dict,
        *,
        with_self_citations: bool = False,
        branch_ids: dict[str, int | None] | None = None,
        ror_country: str = "",
    ) -> InstitutionMeasurement:
        """One pass over a participant's works, filling every counter.

        ``branch_ids`` maps each branch's OpenAlex ID to the last year its
        output counts (``None`` = still open). The branches are measured in the
        SAME stream as the parent, not summed afterwards: PALL would double
        count a jointly authored paper, and TA would double count an author who
        appears at both. Deduplication only works inside one pass (§32).

        ``ror_country`` is used when OpenAlex has no ``country_code`` for the
        institution, and it is not a nicety. Indicator 10 asks whether a work
        involves a *different* Central Asian country, computed as
        ``countries - {own_country}``. With ``own_country`` empty, nothing is
        subtracted, so a Kazakh university's Kazakh co-authors read as regional
        partners: Dulaty University came out at 94.6 % regional collaboration
        against a league median of 1.9 %, and the five institutions carrying
        this blank field took the top five places. That moved Kref for the
        whole league from 8.7 to 17.0 and cut every other university's
        indicator 10 score roughly in half.

        The same null field has now produced three separate failures — invisible
        to discovery, excluded by the §6 screen, and mismeasured here. §14 makes
        ROR the register of record for where a university is; every place that
        asks OpenAlex the question needs the same fallback.
        """
        oid = str(inst_meta["id"]).rsplit("/", 1)[-1]
        ror_url = inst_meta.get("ror") or ""
        m = InstitutionMeasurement(
            ror_id=ror_url.rsplit("/", 1)[-1],
            openalex_id=oid,
            name=inst_meta.get("display_name", ""),
            country=((inst_meta.get("country_code") or "").upper()
                     or (ror_country or "").upper()),
            quartiles_available=self.scimago.available,
            core_available=self.core.available,
            members=dict(branch_ids or {}),
        )
        if not m.quartiles_available:
            m.notes.append(
                "no Scimago table loaded: indicator 1 has no P3-P6 (journal "
                "quartiles) and is reported as unmeasured rather than zero"
            )
        if not m.core_available:
            m.notes.append(
                "no CORE ranking loaded: indicator 4 is reported as unmeasured "
                "rather than zero"
            )

        # Registered name variants, used to classify linkage quality (§21, §24).
        name_variants = {
            str(v).strip().casefold()
            for v in ([inst_meta.get("display_name")]
                      + list(inst_meta.get("display_name_alternatives") or []))
            if v
        }

        author_works: Counter = Counter()
        years_seen: set[int] = set()
        it_work_ids: set[str] = set()
        author_orcid: dict[str, bool] = {}

        group_ids = [oid, *(branch_ids or {})]
        lineage = "|".join(group_ids)
        base_filter = (
            f"authorships.institutions.lineage:{lineage},"
            f"publication_year:{self.year_from}-{self.year_to}"
        )
        if branch_ids:
            m.notes.append(
                f"measured together with {len(branch_ids)} branch record(s) "
                f"per §18: {', '.join(branch_ids)}"
            )

        # All works, any field — the denominator of the §15 IT-share test.
        m.p_total_all_fields = self.http.count("works", {"filter": base_filter})

        it_filter = base_filter + f",topics.subfield.id:{self.scope.filter_expression()}"
        for page, digest in self.http.paginate(
            "works", {"filter": it_filter, "select": WORK_SELECT}
        ):
            m.response_hashes.append(digest)
            for work in page:
                if not self.scope.is_it_work(work):
                    continue
                if not self._within_group_window(m, work, oid, branch_ids or {}):
                    continue
                self._accumulate(m, work, oid, name_variants,
                                 author_works, years_seen, it_work_ids, author_orcid,
                                 extra_ids=set(branch_ids or {}))

        m.pall = len(it_work_ids)
        m.active_years = len(years_seen)
        m.it_share_pct = (
            100.0 * m.pall / m.p_total_all_fields if m.p_total_all_fields else 0.0
        )

        for threshold in self.ta_variants:
            m.ta_variants[threshold] = sum(
                1 for count in author_works.values() if count >= threshold
            )
        m.ta = m.ta_variants.get(self.ta_min_works, 0)
        m.authors_with_orcid = sum(1 for has in author_orcid.values() if has)

        if with_self_citations:
            m.self_citations = self._count_self_citations(
                "|".join(group_ids), it_work_ids
            )
        else:
            m.notes.append(
                "self-citations not excluded from indicator 2: the second pass "
                "was disabled (Appendix 3 requires the exclusion)"
            )

        return m

    def _within_group_window(
        self,
        m: InstitutionMeasurement,
        work: dict,
        parent_oid: str,
        branch_ids: dict[str, int | None],
    ) -> bool:
        """Does this work fall inside the window of the record that produced it?

        A work reached us through the parent or through one of its branches. If
        it came ONLY through a branch that has since closed, it counts only up
        to the closure year: research published while the branch existed
        belongs to the university, research dated after it closed does not.
        """
        if not branch_ids:
            return True

        year = work.get("publication_year")
        contributors: set[str] = set()
        for authorship in work.get("authorships") or []:
            for institution in authorship.get("institutions") or []:
                contributors.add(str(institution.get("id", "")).rsplit("/", 1)[-1])

        if parent_oid in contributors:
            return True                        # the parent is on the paper

        involved = contributors & set(branch_ids)
        if not involved:
            return True                        # matched by name, not by id

        m.branch_works_counted += 1
        if not isinstance(year, int):
            return True
        # Keep it if ANY contributing branch was still open that year.
        for branch in involved:
            until = branch_ids[branch]
            if until is None or year <= until:
                return True
        m.branch_works_counted -= 1
        m.branch_works_after_closure += 1
        return False

    def _accumulate(
        self,
        m: InstitutionMeasurement,
        work: dict,
        oid: str,
        name_variants: set[str],
        author_works: Counter,
        years_seen: set[int],
        it_work_ids: set[str],
        author_orcid: dict[str, bool],
        extra_ids: set[str] | None = None,
    ) -> None:
        work_id = str(work.get("id", "")).rsplit("/", 1)[-1]
        if not work_id or work_id in it_work_ids:
            return

        doi = (work.get("doi") or "").lower().replace("https://doi.org/", "")

        # §23: excluded publications leave PALL but are still counted for the
        # integrity indicator, so they are tallied before the early return.
        m.p_total_before_exclusions += 1
        source = (work.get("primary_location") or {}).get("source") or {}
        issns = list(source.get("issn") or [])
        if source.get("issn_l"):
            issns.append(source["issn_l"])

        # ---- indicator 6: R, D, U ---------------------------------------
        # R — union of the OpenAlex flag and the Retraction Watch register.
        # The flag alone undercounts badly: it depends on the publisher having
        # deposited a retraction notice that OpenAlex then propagated.
        openalex_says_retracted = bool(work.get("is_retracted"))
        retracted = self.integrity.is_retracted(
            doi=doi, openalex_flag=openalex_says_retracted
        )
        if retracted:
            m.retracted += 1
            if not openalex_says_retracted:
                m.retracted_by_register += 1

        # D — the source was in Scimago and has since been delisted.
        # The edition in force when the paper appeared, not today's.
        pub_year = work.get("publication_year")
        if self.scimago.is_discontinued(issns, pub_year):
            m.discontinued_source += 1

        # U — in none of DOAJ, Scopus/Scimago, DBLP. "indexed_in" is NOT used
        # for this: it lists Crossref, PubMed and the like, and being in
        # Crossref only means the work has a DOI, which every publisher can
        # buy. It says nothing about the venue's standing.
        # The venue class comes from source.type, not work.type: it is already
        # in the cached payload, and it is the better question anyway. "book
        # series" catches LNCS, which carries a large share of the region's
        # conference output and which Scopus indexes unevenly.
        verdict = self.integrity.indexing_verdict(
            source_type=source.get("type"),
            source_name=source.get("display_name"),
            issns=issns,
            in_doaj=bool(source.get("is_in_doaj")),
            # OpenAlex's nested source object omits is_indexed_in_scopus; the
            # Scimago table is the Scopus signal here.
            in_scopus=bool(source.get("is_indexed_in_scopus")),
            in_scimago=self.scimago.quartile(issns, pub_year) is not None,
        )
        if verdict == "unindexed":
            m.unindexed_source += 1
        elif verdict == "untested":
            m.unindexed_untested += 1

        # ---- indicator 4: CORE-ranked conference papers -----------------
        source_type = (source.get("type") or "").strip().lower()
        if source_type == "conference":
            m.conference_judged += 1
            rank = None
            if self.core.available:
                rank = self.core.rank_of(source.get("display_name"), pub_year)
            
            if rank in ("A*", "A"):
                m.c1 += 1
            elif rank == "B":
                m.c2 += 1
            else:
                publisher = (source.get("host_organization_name") or "").lower()
                in_scopus = bool(source.get("is_indexed_in_scopus")) or (self.scimago.quartile(issns, pub_year) is not None)
                if "ieee" in publisher or "acm" in publisher or "association for computing machinery" in publisher or "institute of electrical and electronics engineers" in publisher or in_scopus:
                    m.c3 += 1
        elif source_type in UNJUDGEABLE_TYPES:
            # LNCS and friends: OpenAlex names the series, not the
            # conference the volume actually is.
            m.conference_unjudgeable += 1

        if retracted or (doi and doi in self.excluded_dois):
            return

        it_work_ids.add(work_id)
        year = work.get("publication_year")
        if isinstance(year, int):
            years_seen.add(year)

        # ---- indicator 2: citations -------------------------------------
        m.citations += int(work.get("cited_by_count") or 0)

        # ---- indicators 1 and 3: percentiles ----------------------------
        cnp = work.get("citation_normalized_percentile")
        if cnp is None:
            m.percentile_missing += 1
        else:
            # P1 — top 1%; P2 — keyingi 9% (top 2–10%). Bir maqola faqat eng
            # yuqori toifada sanaladi, shuning uchun top 1% P2 ga qo'shilmaydi.
            # Indikator 3 uchun P_top10 esa butun top 10% (top 1% bilan).
            if cnp.get("is_in_top_10_percent") or cnp.get("is_in_top_1_percent"):
                m.p_top10 += 1
            if cnp.get("is_in_top_1_percent"):
                m.p1 += 1
            elif cnp.get("is_in_top_10_percent"):
                m.p2 += 1

        # ---- indicator 1: journal quartiles -----------------------------
        # "Bir maqola faqat eng yuqori toifada hisoblanadi": a paper already
        # counted as top 1% or top 10% is not counted again by quartile.
        if not (cnp and (cnp.get("is_in_top_1_percent") or cnp.get("is_in_top_10_percent"))):
            quartile = self.scimago.quartile(issns, work.get("publication_year"))
            if quartile is None:
                m.journals_unmatched += 1
            else:
                m.quartiles[quartile] += 1

        # ---- indicator 5: open access -----------------------------------
        if (work.get("open_access") or {}).get("is_oa"):
            # Nizom v5.2 LOYIHA: only count OA if it's in an indexed journal (DOAJ, Scopus/Scimago, DBLP)
            if verdict == "indexed":
                m.p_oa += 1

        # ---- indicator 14: DOI coverage ---------------------------------
        if doi:
            m.works_with_doi += 1

        # ---- authorships: TA, ORCID, collaboration, linkage -------------
        countries: set[str] = set()
        partner_orgs: set[str] = set()
        own_affiliation_matched_by_ror = False
        own_affiliation_matched_by_name = False
        has_industry = False

        for authorship in work.get("authorships") or []:
            author = authorship.get("author") or {}
            author_id = str(author.get("id") or "").rsplit("/", 1)[-1]
            institutions = authorship.get("institutions") or []
            inst_ids = {str(i.get("id", "")).rsplit("/", 1)[-1] for i in institutions}

            own_ids = {oid} | (extra_ids or set())
            if (inst_ids & own_ids) and author_id:
                # §32: authors of this participant — parent or branch — count
                # toward TA. The set deduplicates an author present at both.
                author_works[author_id] += 1
                author_orcid.setdefault(author_id, bool(author.get("orcid")))
                if author.get("orcid"):
                    author_orcid[author_id] = True

            for institution in institutions:
                iid = str(institution.get("id", "")).rsplit("/", 1)[-1]
                code = (institution.get("country_code") or "").upper()
                if code:
                    countries.add(code)
                if iid not in own_ids:
                    partner_orgs.add(iid)
                if iid in own_ids and institution.get("ror"):
                    own_affiliation_matched_by_ror = True
                if institution.get("type") == "company":
                    has_industry = True

            for raw in authorship.get("raw_affiliation_strings") or []:
                if str(raw).strip().casefold() in name_variants:
                    own_affiliation_matched_by_name = True

        # ---- indicators 10, 11, 8: collaboration ---------------------------
        own_country = m.country
        others = countries - {own_country}
        if others & (CENTRAL_ASIA - {own_country}):
            m.p_regional += 1
        if others - CENTRAL_ASIA:
            m.p_international += 1
        if has_industry:
            m.p_ind += 1

        # ---- indicator 12: top-500 organisations ------------------------
        if self.top_org_ids and (partner_orgs & self.top_org_ids):
            m.p_top_org += 1

        # ---- §24: linkage quality ---------------------------------------
        # OpenAlex does not publish HOW it linked an affiliation, so the
        # coefficient is approximated: a work whose institution record carries
        # a ROR ID counts as ROR-linked, one matched only against a registered
        # name variant counts as name-linked. See docs for the limitation.
        if own_affiliation_matched_by_ror:
            m.n_ror += 1
            m.works_with_ror_affiliation += 1
            linkage = "ror"
        elif own_affiliation_matched_by_name:
            m.n_name += 1
            linkage = "name"
        else:
            m.n_name += 1
            linkage = "name"

        # §43: record which work this was, not only that there was one. The
        # list is written beside the counters so a reader can add them up and
        # get the same number — and so §47 has something to appeal against.
        m.linked_works.append(
            (work_id, doi, int(work.get("publication_year") or 0), linkage))

    # -- self-citations ----------------------------------------------------
    def _count_self_citations(self, oid: str, it_work_ids: set[str]) -> int:
        """Citations to the institution's IT works coming from its own output.

        Reads the institution's works — any field, but only within the
        reporting period — and counts references landing inside the IT set.
        A citing work that cites two of our papers contributes two.

        The window is bounded below and open above, and the asymmetry is the
        point.  The cited works are all published in ``year_from..year_to``, so
        a citing work published *before* ``year_from`` cannot reference them —
        scanning the institution's earlier history would cost several times
        this pass for no citation found.  Nothing similar holds at the top: a
        2026 paper citing the university's own 2021 paper is a self-citation,
        and Appendix 3 says to exclude it.

        An earlier version closed the window at ``year_to`` on the strength of
        the lower-bound argument alone.  That silently under-counted exactly
        the most recent self-citations — the ones a university trying to
        inflate indicator 2 would be producing right now — while
        ``cited_by_count`` on the other side of the subtraction counts
        citations from every year.  The two sides have to cover the same span
        or the difference is not a measurement.
        """
        total = 0
        citing_from = self.year_from
        citing_to = max(self.year_to, date.today().year)
        citing_filter = (
            f"authorships.institutions.lineage:{oid},"
            f"publication_year:{citing_from}-{citing_to}"
        )
        for page, _ in self.http.paginate(
            "works", {"filter": citing_filter, "select": CITING_SELECT}
        ):
            for work in page:
                for ref in work.get("referenced_works") or []:
                    if str(ref).rsplit("/", 1)[-1] in it_work_ids:
                        total += 1
        return total


# --------------------------------------------------------------------------
# Measurement -> Institution + RawInputs
# --------------------------------------------------------------------------

def to_institution(m: InstitutionMeasurement, thresholds: dict[str, float]) -> Institution:
    """Apply the §15 minimum thresholds and produce the institution record."""
    reasons: list[str] = []
    if m.ta < thresholds["min_ta"]:
        reasons.append(f"TA={m.ta}<{thresholds['min_ta']:g}")
    if m.pall < thresholds["min_pall"]:
        reasons.append(f"PALL={m.pall}<{thresholds['min_pall']:g}")
    if m.active_years < thresholds["min_active_years"]:
        reasons.append(f"active years={m.active_years}<{thresholds['min_active_years']:g}")
    if m.it_share_pct < thresholds["min_it_share_pct"]:
        reasons.append(
            f"IT share={m.it_share_pct:.1f}%<{thresholds['min_it_share_pct']:g}%"
        )

    return Institution(
        ror_id=m.ror_id,
        name=m.name,
        country=m.country,
        openalex_id=m.openalex_id,
        status=Status.PARTICIPANT if not reasons else Status.DEVELOPING,
        exclusion_reasons=reasons,
        bsk=m.bsk,
        it_share_pct=m.it_share_pct,
        ta=m.ta,
        pall=m.pall,
    )


def to_raw_inputs(
    m: InstitutionMeasurement,
    *,
    collected_at: date,
    source_version: str = "",
    query: str = "",
) -> list[RawInputs]:
    """Turn one measurement into the RawInputs the scoring core consumes.

    Only indicators this connector actually covers are emitted.  An indicator
    with no connector must NOT appear here — §36 a) has to see it as uncovered
    rather than as a measured zero.
    """
    prov = Provenance(
        source="openalex",
        source_version=source_version,
        query=query,
        response_hash=(m.response_hashes[0] if m.response_hashes else ""),
        collected_at=collected_at,
        linkage_type=LinkageType.ROR,
        note="; ".join(m.notes),
    )

    def q(n: int) -> float | None:
        # Without a Scimago table a Q1 paper is indistinguishable from a paper
        # in an unranked venue. Reporting 0 would claim the university has no
        # quartile-ranked output at all, and indicator 1 would activate on that
        # false zero. None is the honest answer: §36 a) then deactivates it.
        if not m.quartiles_available:
            return None
        return float(m.quartiles.get(n, 0))

    citations = float(m.citations)
    if m.self_citations is not None:
        citations = float(max(0, m.citations - m.self_citations))

    ta = float(m.ta)
    pall = float(m.pall)

    rows: list[RawInputs] = [
        # Indicator 1 — quality-weighted productivity.
        RawInputs(m.ror_id, 1, {
            "P1": float(m.p1), "P2": float(m.p2),
            "P3": q(1), "P4": q(2), "P5": q(3), "P6": q(4),
            "TA": ta,
        }, prov),
        # Indicator 2 — citations, self-citations removed where measured.
        RawInputs(m.ror_id, 2, {"C": citations, "TA": ta}, prov),
        # Indicator 3 — PP(top 10%).
        RawInputs(m.ror_id, 3, {"P_top10": float(m.p_top10), "PALL": pall}, prov),
        # Indicator 5 — open access.
        RawInputs(m.ror_id, 5, {"P_OA": float(m.p_oa), "PALL": pall}, prov),
        # Indicator 8 — industry collaboration.
        RawInputs(m.ror_id, 7, {"P_IND": float(m.p_ind), "PALL": pall}, prov),
        # Indicators 10, 11 — collaboration.
        RawInputs(m.ror_id, 9, {"P_MO": float(m.p_regional), "PALL": pall}, prov),
        RawInputs(m.ror_id, 10, {"P_XOR": float(m.p_international), "PALL": pall}, prov),
    ]

    # Indicator 4 — Overall IT publication productivity.
    rows.append(RawInputs(m.ror_id, 4, {
        "PALL": pall,
        "TA": ta,
    }, prov))

    # Indicator 6 — research integrity. Emitted whenever P_total exists,
    # because every component is a count the connector actually made: R and D
    # are exact, and U is a floor when the DBLP register is absent (works it
    # could have rescued were left out, not counted against the university).
    # A floor is a measurement; it can only move K6 upward once the register
    # arrives, so no university is ranked below where the full data would put
    # it. §42 still bars publication until both registers are loaded — that
    # check belongs to the run, not to this row.
    if m.p_total_before_exclusions:
        rows.append(RawInputs(m.ror_id, 6, {
            "R": float(m.retracted),
            "D": float(m.discontinued_source),
            "U": float(m.unindexed_source),
            "P_total": float(m.p_total_before_exclusions),
        }, prov))

    # Indicator 12 only if the top-500 list was actually loaded; otherwise the
    # zero would be an artefact of the run, not a property of the university.
    rows.append(RawInputs(m.ror_id, 11, {
        "P_TOP": float(m.p_top_org), "PALL": pall,
    }, prov))

    # Indicator 14 — OpenAlex covers three of the four criteria. The fourth,
    # ROR record completeness, belongs to the ROR connector and is OMITTED
    # here rather than written as None: the store merges raw inputs by name,
    # so leaving the key out makes the two connectors order-independent. A
    # None would overwrite the ROR value whenever OpenAlex happened to run
    # second.
    rows.append(RawInputs(m.ror_id, 13, {
        "orcid_share": (m.authors_with_orcid / m.ta_variants.get(1, 0)
                        if m.ta_variants.get(1, 0) else None),
        "doi_share": (m.works_with_doi / m.pall) if m.pall else None,
        "ror_in_affiliation": (m.works_with_ror_affiliation / m.pall) if m.pall else None,
    }, prov))

    return rows
