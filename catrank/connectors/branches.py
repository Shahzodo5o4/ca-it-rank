"""Branch aggregation — Nizom v5.1 §14, §18, §21.

A university and its branches are one participant.  §18 already treats branch
names as affiliation variants of the parent, which only makes sense if the
branch's output belongs to the parent.  But §14 makes a ROR ID the sole
condition for entering the index, and branches hold their own ROR IDs — so read
literally, each branch competes as a separate university.  The zero cycle
showed what that produces: a branch with 22 publications and 2 active authors
fell under the §15 thresholds and its work vanished from the index entirely,
while the parent was measured without it.

Two rules follow, and the order matters.

**The hierarchy comes from ROR, not from us.**  ROR records carry explicit
parent/child relationships.  Using them keeps branch aggregation an open,
reproducible fact that any third party recomputes identically (§10, §29).  A
list the Rating Operator maintained by hand would be exactly the discretion
§28 exists to prevent — the operator is itself ranked, and "which branches
count" is precisely the kind of question it must not answer alone.

**A closed branch counts up to the year it closed.**  Work published while the
branch was part of the university belongs to that university; work published
after it closed does not exist.  ROR marks a superseded record inactive but
does not reliably carry the closure year, so those years come from a small
declared file — published with the results, with a source for each entry
(§43).  An undeclared closure year means no cut-off is applied, which favours
the university; that bias is deliberate and recorded, because guessing a year
downward would silently delete real publications.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from .ror import RorRecord


@dataclass
class BranchGroup:
    """One participant: a parent university and the branches rolled into it."""

    parent_ror: str
    parent_name: str = ""
    # branch ROR ID -> last year its output counts, or None for "still open"
    branches: dict[str, int | None] = field(default_factory=dict)
    branch_names: dict[str, str] = field(default_factory=dict)
    # Which members are branches (§18) and which are former names of the same
    # university (§14). They are rolled in identically but reported apart: a
    # university needs to know whether we merged its branch or its own history.
    kinds: dict[str, str] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)

    @property
    def members(self) -> list[str]:
        return [self.parent_ror, *self.branches]

    @property
    def has_branches(self) -> bool:
        return bool(self.branches)

    def cutoff(self, ror_id: str) -> int | None:
        return self.branches.get(ror_id)

    def describe(self) -> str:
        if not self.branches:
            return self.parent_name
        groups: dict[str, list[str]] = {}
        for ror_id, until in self.branches.items():
            label = self.branch_names.get(ror_id, ror_id)
            if until:
                label += f" (yopilgan {until})"
            groups.setdefault(self.kinds.get(ror_id, "filial"), []).append(label)
        parts = [f"{len(v)} {k}: " + "; ".join(v) for k, v in groups.items()]
        return f"{self.parent_name} + " + " | ".join(parts)


def load_closure_years(path: Path | str | None) -> dict[str, int]:
    """Read declared closure years: ``ror_id,until_year,source``.

    Kept deliberately small and explicit.  Every row ends up in the published
    package, so each one needs a source a reader can check.
    """
    out: dict[str, int] = {}
    if not path:
        return out
    path = Path(path)
    if not path.exists():
        return out
    with path.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            ror = (row.get("ror_id") or "").strip().rsplit("/", 1)[-1]
            year = (row.get("until_year") or "").strip()
            if ror and year.isdigit():
                out[ror] = int(year)
    return out


def build_groups(
    records: Iterable[RorRecord],
    *,
    closure_years: dict[str, int] | None = None,
    countries: Iterable[str] | None = None,
) -> tuple[list[BranchGroup], dict[str, str]]:
    """Group ROR records into participants.

    Returns ``(groups, absorbed)`` where ``absorbed`` maps each branch ROR ID
    to the parent it was rolled into — the record the secretariat publishes so
    a university can see why its branch is not listed separately (§42).

    A branch whose parent is not itself in the index (a foreign parent, or one
    outside §6 coverage) stays an independent participant: rolling it into an
    organisation the index does not measure would simply delete it.
    """
    closure_years = closure_years or {}
    by_id = {r.ror_id: r for r in records}
    wanted = {str(c).upper() for c in countries} if countries else None

    def in_scope(record: RorRecord) -> bool:
        if wanted is None:
            return True
        return record.country_code in wanted

    def groupable(ror_id: str) -> bool:
        """Only universities join a branch group, on either side of the link.

        ROR's hierarchy is broader than this index. It connects ministries to
        the universities they oversee, and academies of sciences to their
        research institutes. Following those links blindly makes a ministry the
        "parent" of several universities and rolls their output into it — an
        organisation §14 b) does not admit at all. Requiring ROR type
        "Education" on BOTH sides keeps the rule to what §18 is about: a
        university and its own branches.

        A university institute that is not registered as Education therefore
        stays outside. That is the conservative direction: missing a handful of
        publications is recoverable, attributing an academy's entire output to
        one institute is not.
        """
        record = by_id.get(ror_id)
        return bool(record and record.is_education and in_scope(record))

    # A record is a branch when it names a parent that is also in the index.
    parent_of: dict[str, str] = {}
    rejected: list[str] = []

    def link(child: str, parent: str) -> None:
        if child == parent or child in parent_of:
            return
        if not (groupable(child) and groupable(parent)):
            rejected.append(f"{child} -> {parent}")
            return
        parent_of[child] = parent

    kinds: dict[str, str] = {}

    for record in by_id.values():
        for parent in record.parents:
            if parent in by_id:
                link(record.ror_id, parent)
                kinds.setdefault(record.ror_id, "filial")
                break

    # ROR states the link from both sides; honour a parent's child list too,
    # in case only one direction is filled in.
    for record in by_id.values():
        for child in record.children:
            if child in by_id:
                link(child, record.ror_id)
                kinds.setdefault(child, "filial")

    # §14 read literally throws a renamed university out of the index: ROR
    # marks the old record inactive, and "inactive" fails the eligibility
    # test. But a renamed university did not close. Its 2021-2025 output is
    # its own, and §13 promises every qualifying university a place. So a
    # superseded record is rolled into its successor, exactly as a branch is
    # rolled into its parent — mechanically, from ROR, with no discretion.
    #
    # No cut-off year applies here, and that is the difference from a closed
    # branch. A branch that shut in 2023 stopped producing; a university that
    # changed its name in 2023 did not, and work still filed under the old
    # name belongs to it.
    for record in by_id.values():
        for successor in record.successors:
            if successor in by_id:
                link(record.ror_id, successor)
                kinds.setdefault(record.ror_id, "avvalgi nom")
                break
    for record in by_id.values():
        for predecessor in record.predecessors:
            if predecessor in by_id:
                link(predecessor, record.ror_id)
                kinds.setdefault(predecessor, "avvalgi nom")

    # Follow chains so a branch of a branch lands on the top-level university.
    def root(ror_id: str, seen: set[str] | None = None) -> str:
        seen = seen or set()
        parent = parent_of.get(ror_id)
        if parent is None or parent in seen:
            return ror_id
        seen.add(ror_id)
        return root(parent, seen)

    groups: dict[str, BranchGroup] = {}
    absorbed: dict[str, str] = {}

    for ror_id, record in by_id.items():
        if not in_scope(record):
            continue
        top = root(ror_id)
        if top not in by_id or not in_scope(by_id[top]):
            top = ror_id                       # parent not measured: stand alone
        group = groups.setdefault(
            top, BranchGroup(parent_ror=top, parent_name=by_id[top].name)
        )
        if ror_id == top:
            continue
        group.branches[ror_id] = closure_years.get(ror_id)
        group.branch_names[ror_id] = record.name
        group.kinds[ror_id] = kinds.get(ror_id, "filial")
        absorbed[ror_id] = top
        if (not record.is_active and ror_id not in closure_years
                and group.kinds[ror_id] != "avvalgi nom"):
            group.notes.append(
                f"{record.name}: ROR marks the record '{record.status}' but no "
                f"closure year is declared, so its whole output is counted "
                f"(data/branch_closures.csv)"
            )

    if rejected:
        for group in groups.values():
            pass
        # Surface the skipped links once, on whichever group exists, so the
        # secretariat can see the hierarchy was read and deliberately not used.
        note = (f"{len(rejected)} ROR relationship(s) ignored: one side is not "
                f"a university in scope (ministries, academies of sciences and "
                f"their institutes are not branches under §18)")
        if groups:
            next(iter(groups.values())).notes.append(note)

    return list(groups.values()), absorbed
