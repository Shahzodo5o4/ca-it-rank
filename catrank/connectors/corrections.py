"""Register corrections — Nizom v5.1 §14 d), §18, §22, §28, §42.

ROR is authoritative for who is in the index, but it is not always current.
Three participants reached the cycle-0 store with no domain at all, and the
reason in every case was the same: the register still describes an institution
that has since been renamed, and nobody has told ROR.

  * ``00megt644`` — "Namangan Engineering Pedagogical Institute", ROR active,
    no relationships, no domain.  Renamed to Namangan muhandislik-qurilish
    instituti by PQ-2909 of 20.04.2017 (nammqi.uz).  ROR has no record of the
    new name and no successor link.
  * ``04xc7z697`` — "Navoi State Mining Institute", ROR active, no domain.
    Reorganised into Navoiy davlat konchilik va texnologiyalar universiteti by
    PQ-186 of 31.03.2022 (nsumt.uz).  Same in-place rename, same silence.
  * ``05y74m987`` — "Kostanay State University A Baitursynov", ROR *inactive*
    with a successor link to ``02z81jf86``.  This one is not a missing domain
    at all; it is a merge, and it is handled as one.

Why this file exists rather than a hard-coded patch
---------------------------------------------------
§10 requires every input to be independently reproducible.  A domain that
appears in the store but in no published source is exactly the kind of private
knowledge §28 forbids the Rating Operator from holding about its competitors.
So a correction is only usable when it carries the two things §22 asks for — a
confirmation date and a published evidence URL — and the whole file ships in
the §43 open data package.  An unconfirmed row is a claim, and claims are
inert here.

The one thing a correction must never do
----------------------------------------
It must never improve indicator 14.  That indicator scores the completeness of
the ROR record itself, and it is the only place in the index where a university
is paid for maintaining its own identifier.  If the secretariat could supply
the missing domain *and* collect the 25 points for it, the indicator would be
measuring the operator's clerical work instead of the university's.  So
``completeness()`` is computed from ROR untouched, and these corrections only
unlock the indicator 13 web scan and the §14 d) eligibility screen.

The asymmetry is deliberate and worth stating plainly in §42's publication: a
corrected university is measurable but still scores 75% on indicator 14 until
it fixes its own ROR record.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path

from .base import normalise_domain

FIELDS = ("domain", "name", "successor", "closed")


@dataclass(frozen=True)
class Correction:
    ror_id: str
    field: str
    value: str
    source: str = ""
    evidence_url: str = ""
    confirmed_on: str = ""
    note: str = ""

    @property
    def usable(self) -> bool:
        """§22: confirmed by the secretariat and publishable under §42."""
        return bool(self.confirmed_on.strip() and self.evidence_url.strip())


@dataclass
class Corrections:
    rows: list[Correction] = field(default_factory=list)
    source: str = ""
    problems: list[str] = field(default_factory=list)

    @property
    def available(self) -> bool:
        return bool(self.rows)

    def _one(self, ror_id: str, name: str) -> Correction | None:
        for row in self.rows:
            if row.ror_id == ror_id and row.field == name and row.usable:
                return row
        return None

    def domain_for(self, ror_id: str) -> Correction | None:
        return self._one(ror_id, "domain")

    def name_for(self, ror_id: str) -> Correction | None:
        return self._one(ror_id, "name")

    def successor_of(self, ror_id: str) -> Correction | None:
        return self._one(ror_id, "successor")

    def closed(self, ror_id: str) -> Correction | None:
        return self._one(ror_id, "closed")

    @property
    def unconfirmed(self) -> list[Correction]:
        return [r for r in self.rows if not r.usable]


DOMAIN_FAILURE = "§14 d)"


def _domain_correctable(record, value: str, resolution=None) -> bool:
    """May a ``domain`` correction replace what ROR holds?

    Three cases, each one checkable by a third party holding the published
    file and a DNS client — which is what §10 means by reproducible:

      * ROR has no domain at all;
      * ROR has a *subdomain* of the corrected value — the register carried a
        label that does not exist while the parent zone does. ``web.andmiedu.uz``
        and ``samvmi.ssuv.uz`` are both NXDOMAIN, ``andmiedu.uz`` and
        ``ssuv.uz`` both resolve;
      * the domain ROR holds does not exist in DNS at all. Four cycle-0
        universities had simply moved: ``wksu.kz`` -> ``wku.edu.kz``,
        ``wkau.edu.kz`` -> ``wkatu.edu.kz``, ``feit.tj`` -> ``tgfeu.tj``, and
        ``kups.edu.kz`` -> ``mtgu.edu.kz`` after a 2023 renaming.

    A name that resolves is never replaced, and neither is one whose zone is
    delegated but broken — ``krmu.kz`` is registered and its own nameservers
    refuse, which is the university's to fix and not ours to route around.
    Letting the secretariat swap a live domain for another would make the
    §14 d) screen a matter of opinion, and the Rating Operator is a competitor
    in this table.
    """
    if not record.domains:
        return True
    if all(d == value or d.endswith("." + value) for d in record.domains):
        return True
    if resolution is None:
        return False
    return all(resolution(d) == "nxdomain" for d in record.domains)


def apply_corrections(inst, record, corrections: Corrections,
                      countries, *, resolution=None) -> list[str]:
    """Supply what ROR is missing, and say what was supplied.

    Returns the human-readable notes for the run's report; the institution is
    modified in place.  Nothing here touches ``record``, which is what keeps
    indicator 14 honest — see this module's docstring.
    """
    from .ror import eligibility_failures

    notes: list[str] = []
    if not corrections.available:
        return notes

    fix = corrections.name_for(inst.ror_id)
    if fix and fix.value != inst.name:
        notes.append(f"{inst.ror_id}: name {inst.name!r} -> {fix.value!r} "
                     f"({fix.evidence_url})")
        inst.name = fix.value

    # A closure is decided before anything else, because supplying a domain to
    # an institution that no longer exists would put it back in the index.
    #
    # This is the one correction that *removes* a competitor, so it is held to
    # the strictest form of §22: a confirmation date, a published evidence URL,
    # and a reason that goes into the table for anyone to dispute under §47.
    # An unconfirmed row does nothing at all — a rating operator must not be
    # able to quietly delete a rival, and §28 puts this operator in the same
    # league table.
    fix = corrections.closed(inst.ror_id)
    if fix:
        from ..model import Status
        reason = (f"§23: ceased operations {fix.value} — {fix.note or fix.source} "
                  f"({fix.evidence_url})")
        if reason not in inst.exclusion_reasons:
            inst.exclusion_reasons.append(reason)
        inst.status = Status.INELIGIBLE
        notes.append(f"{inst.ror_id}: CLOSED {fix.value}, excluded under §23 "
                     f"({fix.evidence_url})")
        return notes

    fix = corrections.domain_for(inst.ror_id)
    if fix and _domain_correctable(record, fix.value, resolution):
        inst.domain = fix.value
        notes.append(f"{inst.ror_id}: domain {fix.value} supplied from "
                     f"{fix.source} ({fix.evidence_url})")
        # Re-run §14 without the one failure the correction answers. If that
        # was the only failure the organisation is eligible again; if it was
        # not, it stays out and the correction changes nothing. A correction
        # answers a question, it does not overrule the screen.
        remaining = [r for r in eligibility_failures(record, countries)
                     if not r.startswith(DOMAIN_FAILURE)]
        inst.exclusion_reasons = [r for r in inst.exclusion_reasons
                                  if not r.startswith(DOMAIN_FAILURE)]
        if not remaining:
            # Read §15 back off the reasons the institution is still carrying,
            # rather than off whatever status it happened to hold before.
            #
            # The earlier version restored ``previous_status``, and that was
            # wrong in a way only a second run exposes: once the §14 screen has
            # marked an institution ineligible, the *stored* status is
            # ineligible, so "restore what it was" restores the very verdict
            # the correction just answered. Kostanay came back from a run with
            # a working domain, no reasons at all, and still ineligible —
            # excluded for nothing, which §42 cannot publish.
            #
            # The reasons list already holds both screens: §14 entries name
            # their clause, §15 entries are the threshold failures. What is
            # left after the §14 entry is removed is exactly §15's answer.
            from ..model import Status
            inst.status = (Status.DEVELOPING if inst.exclusion_reasons
                           else Status.PARTICIPANT)
    return notes


def load_corrections(path: Path | str | None) -> Corrections:
    """Read ``ror_id,field,value,source,evidence_url,confirmed_on,note``."""
    out = Corrections()
    if not path:
        return out
    path = Path(path)
    if not path.exists():
        return out
    out.source = str(path)

    with path.open(encoding="utf-8-sig", newline="") as fh:
        for n, row in enumerate(csv.DictReader(fh), 2):
            ror = (row.get("ror_id") or "").strip().rsplit("/", 1)[-1]
            name = (row.get("field") or "").strip().lower()
            value = (row.get("value") or "").strip()
            if not ror or not name:
                continue
            if name not in FIELDS:
                out.problems.append(f"line {n}: unknown field {name!r}")
                continue
            if not value:
                out.problems.append(f"line {n}: empty value for {name}")
                continue
            if name == "domain":
                value = normalise_domain(value)
                if not value:
                    out.problems.append(f"line {n}: not a domain")
                    continue
            if name == "successor":
                value = value.rsplit("/", 1)[-1]
            out.rows.append(Correction(
                ror_id=ror, field=name, value=value,
                source=(row.get("source") or "").strip(),
                evidence_url=(row.get("evidence_url") or "").strip(),
                confirmed_on=(row.get("confirmed_on") or "").strip(),
                note=(row.get("note") or "").strip(),
            ))
    return out
