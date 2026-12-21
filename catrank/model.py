"""Core domain objects for CA-IT Rank Phase I.

These mirror the data model mandated by Nizom v5.1 Appendix 4 §4: every value
carries its provenance (source, query, response hash, collection date, linkage
type) and is versioned rather than overwritten.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from datetime import date
from typing import Any


class Status(str, enum.Enum):
    """Participation status, Nizom §15 and Appendix 2 §2."""

    PARTICIPANT = "participant"
    # §15: meets §14 but fails at least one minimum threshold.
    # Raw values published, no score, no rank, excluded from Kref.
    DEVELOPING = "developing_participant"
    # §18: a branch measured inside its parent university. It keeps its row so
    # the secretariat can answer "why is our branch not listed", but it is not
    # a participant and must not be scored — otherwise its work is counted
    # once in the parent and again on its own, and the branch appears in the
    # table holding only the criteria that happen to be measurable per-domain.
    ABSORBED = "absorbed_into_parent"
    # §19: withdrew from the table.
    OPT_OUT = "opt_out"
    # §14: no ROR ID — not in the index at all.
    INELIGIBLE = "ineligible"


class LinkageType(str, enum.Enum):
    """Basis on which a publication was attributed, Nizom §24."""

    ROR = "ror"       # weight 1.0
    NAME = "name"     # weight 0.7
    CLAIM = "claim"   # weight 0.4 (§22 manual claim)


@dataclass
class Provenance:
    """Mandatory audit fields for every stored value (Appendix 4 §4)."""

    source: str
    source_version: str = ""
    query: str = ""
    response_hash: str = ""
    collected_at: date | None = None
    linkage_type: LinkageType | None = None
    note: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "source_version": self.source_version,
            "query": self.query,
            "response_hash": self.response_hash,
            "collected_at": self.collected_at.isoformat() if self.collected_at else None,
            "linkage_type": self.linkage_type.value if self.linkage_type else None,
            "note": self.note,
        }


@dataclass
class Institution:
    """A candidate or participating higher education organisation."""

    ror_id: str
    name: str
    country: str
    openalex_id: str = ""
    domain: str = ""
    status: Status = Status.PARTICIPANT
    # Reasons the institution failed §15, for transparent publication.
    exclusion_reasons: list[str] = field(default_factory=list)
    # §24 linkage quality coefficient; 1.0 means fully ROR-linked.
    bsk: float = 1.0
    # Descriptive only in Phase I — does not affect scoring (§16).
    it_share_pct: float | None = None
    ta: int | None = None
    pall: int | None = None

    @property
    def scored(self) -> bool:
        """Whether the institution receives points and enters Kref (§33 d)."""
        return self.status is Status.PARTICIPANT


@dataclass
class RawInputs:
    """The raw counts feeding one indicator for one institution.

    Keys are the ``inputs`` names declared in indicators.yaml, e.g.
    ``{"P_OA": 812, "PALL": 1447}``.  A value of ``None`` means the open
    sources returned nothing measurable; that is distinct from a measured zero
    and is what indicator coverage (§36 a) is computed from.
    """

    institution: str            # ROR ID
    indicator_id: int
    values: dict[str, float | None]
    provenance: Provenance | None = None

    def missing(self) -> list[str]:
        return [k for k, v in self.values.items() if v is None]

    def is_complete(self) -> bool:
        return not self.missing()


@dataclass
class IndicatorValue:
    """A computed K for one institution and one indicator (Nizom §31 step 1-2)."""

    institution: str
    indicator_id: int
    raw: float | None           # pre-log-transform quantity
    k: float | None             # K after §35 transform; None = not measurable
    provenance: Provenance | None = None
    note: str = ""

    @property
    def measured(self) -> bool:
        return self.k is not None


@dataclass
class ActivationDecision:
    """Outcome of the four §36 tests for one indicator in one league."""

    indicator_id: int
    active: bool
    coverage_share: float
    distinct_share: float
    league_size: int
    kref: float | None
    kref_min: float | None
    kref_method: str = ""
    reasons: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "indicator_id": self.indicator_id,
            "active": self.active,
            "coverage_share": round(self.coverage_share, 4),
            "distinct_share": round(self.distinct_share, 4),
            "league_size": self.league_size,
            "kref": self.kref,
            "kref_min": self.kref_min,
            "kref_method": self.kref_method,
            "reasons": list(self.reasons),
        }


@dataclass
class Score:
    """Final score for one institution (Nizom §31 steps 5-8, §40)."""

    institution: str
    indicator_scores: dict[int, float]      # I_t per indicator
    effective_weights: dict[int, float]     # Bm after §37 redistribution
    pillar_scores: dict[str, float]
    total: float
    ci_low: float | None = None
    ci_high: float | None = None
    quartile: int | None = None       # faqat guruhlash rejimida (§40 eski variant)
    rank: int | None = None           # aniq o'rin (ranking.assign_exact_ranks: true)
    indistinguishable_from: list[str] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
