"""Data store and audit trail — Nizom v5.1 Appendix 4 §4 and §25.

Two rules drive the schema.

  * "Qiymatlar hech qachon ustiga yozilmaydi — har bir o'zgarish yangi versiya
    sifatida qayd etiladi."  Values are never overwritten.  Every change is a
    new row with an incremented version, so any published number can be traced
    back to the source response that produced it.  This is the sole basis on
    which appeals are examined (§47).

  * "Ma'lumotlar to'plami ... muzlatiladi, snapshotning SHA-256 xeshi rasmiy
    veb-saytda e'lon qilinadi."  A frozen snapshot is content-addressed: the
    hash covers the raw values, the configuration and the code version, so a
    third party can verify they are recomputing from the same inputs (§25, §29).

DuckDB is used rather than PostgreSQL because Phase I stores no personal data
and needs no role-based access (Appendix 4 §5 explicitly says a full platform
is NOT required).  A single file can be published alongside the results, which
makes independent recomputation a download rather than a deployment.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import duckdb

from .model import Institution, Provenance, RawInputs, Status

SCHEMA = """
-- Institutions considered in a cycle, with their §14/§15 outcome.
CREATE TABLE IF NOT EXISTS institutions (
    cycle_id        VARCHAR NOT NULL,
    ror_id          VARCHAR NOT NULL,
    name            VARCHAR NOT NULL,
    country         VARCHAR NOT NULL,
    openalex_id     VARCHAR,
    domain          VARCHAR,
    status          VARCHAR NOT NULL,
    exclusion_reasons VARCHAR,
    bsk             DOUBLE  NOT NULL DEFAULT 1.0,
    it_share_pct    DOUBLE,
    ta              BIGINT,
    pall            BIGINT,
    PRIMARY KEY (cycle_id, ror_id)
);

-- Raw counts per institution per indicator. Append-only, versioned.
CREATE TABLE IF NOT EXISTS raw_values (
    cycle_id        VARCHAR NOT NULL,
    ror_id          VARCHAR NOT NULL,
    indicator_id    INTEGER NOT NULL,
    input_name      VARCHAR NOT NULL,
    value           DOUBLE,              -- NULL = not measurable (distinct from 0)
    version         INTEGER NOT NULL,
    source          VARCHAR NOT NULL,
    source_version  VARCHAR,
    query           VARCHAR,
    response_hash   VARCHAR,
    collected_at    DATE,
    linkage_type    VARCHAR,             -- ror | name | claim  (§24)
    status          VARCHAR DEFAULT 'active',
    note            VARCHAR,
    recorded_at     TIMESTAMP NOT NULL,
    PRIMARY KEY (cycle_id, ror_id, indicator_id, input_name, version)
);

-- The works attributed to each institution (§43, §47).
--
-- §43 publishes the full DOI list per university with its linkage type, and
-- §47 lets a university appeal on the ground that a work it does not own was
-- linked to it. Both need the works themselves, not the counts. Held apart
-- from raw_values because this is evidence for a number rather than a number:
-- it is rewritten wholesale each collection instead of versioned per value.
CREATE TABLE IF NOT EXISTS linked_works (
    cycle_id        VARCHAR NOT NULL,
    ror_id          VARCHAR NOT NULL,
    work_id         VARCHAR NOT NULL,   -- OpenAlex id, stable when the DOI is absent
    doi             VARCHAR,            -- may be empty: not every work carries one
    publication_year INTEGER,
    linkage_type    VARCHAR NOT NULL,   -- ror | name | claim (§24)
    collected_at    TIMESTAMP,
    PRIMARY KEY (cycle_id, ror_id, work_id)
);

-- Registry of affiliation name variants (§21) and manual overrides (§22).
CREATE TABLE IF NOT EXISTS affiliation_registry (
    ror_id          VARCHAR NOT NULL,
    variant         VARCHAR NOT NULL,
    origin          VARCHAR NOT NULL,    -- ror | openalex | university_confirmed
    confirmed_at    DATE,
    PRIMARY KEY (ror_id, variant)
);

CREATE TABLE IF NOT EXISTS affiliation_overrides (
    cycle_id        VARCHAR NOT NULL,
    doi             VARCHAR NOT NULL,
    ror_id          VARCHAR NOT NULL,
    decision        VARCHAR NOT NULL,    -- confirmed | rejected
    evidence_url    VARCHAR,
    reason          VARCHAR,
    decided_at      DATE,
    PRIMARY KEY (cycle_id, doi, ror_id)
);

-- Publications removed from all research indicators (§23).
CREATE TABLE IF NOT EXISTS exclusions (
    cycle_id        VARCHAR NOT NULL,
    doi             VARCHAR NOT NULL,
    reason          VARCHAR NOT NULL,    -- retracted | delisted | doaj_removed | committee
    source          VARCHAR NOT NULL,
    PRIMARY KEY (cycle_id, doi)
);

-- Frozen snapshots (§25). The hash covers data + config + code version.
CREATE TABLE IF NOT EXISTS snapshots (
    snapshot_id     VARCHAR PRIMARY KEY,
    cycle_id        VARCHAR NOT NULL,
    frozen_at       TIMESTAMP NOT NULL,
    sha256          VARCHAR NOT NULL,
    config_sha256   VARCHAR NOT NULL,
    code_version    VARCHAR NOT NULL,
    row_count       BIGINT NOT NULL,
    note            VARCHAR
);

-- Every mutation, for the published audit trail (§25, §49, Appendix 4 §4).
CREATE TABLE IF NOT EXISTS audit_log (
    event_id        BIGINT NOT NULL,
    cycle_id        VARCHAR,
    occurred_at     TIMESTAMP NOT NULL,   -- "at" is reserved in DuckDB
    actor           VARCHAR NOT NULL,
    action          VARCHAR NOT NULL,
    subject         VARCHAR,
    detail          VARCHAR,
    PRIMARY KEY (event_id)
);

-- Activation decisions, published with the results (§42).
CREATE TABLE IF NOT EXISTS activation_decisions (
    cycle_id        VARCHAR NOT NULL,
    indicator_id    INTEGER NOT NULL,
    active          BOOLEAN NOT NULL,
    coverage_share  DOUBLE,
    distinct_share  DOUBLE,
    league_size     INTEGER,
    kref            DOUBLE,
    kref_min        DOUBLE,
    kref_method     VARCHAR,
    reasons         VARCHAR,
    PRIMARY KEY (cycle_id, indicator_id)
);

-- Final scores per institution.
CREATE TABLE IF NOT EXISTS scores (
    cycle_id        VARCHAR NOT NULL,
    ror_id          VARCHAR NOT NULL,
    total           DOUBLE NOT NULL,
    ci_low          DOUBLE,
    ci_high         DOUBLE,
    quartile        INTEGER,
    pillar_scores   VARCHAR,
    indicator_scores VARCHAR,
    flags           VARCHAR,
    snapshot_id     VARCHAR,
    PRIMARY KEY (cycle_id, ror_id)
);
"""


def canonical_hash(obj: Any) -> str:
    """SHA-256 of a canonical JSON encoding — stable across runs and platforms."""
    blob = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass
class Snapshot:
    snapshot_id: str
    cycle_id: str
    frozen_at: datetime
    sha256: str
    config_sha256: str
    code_version: str
    row_count: int


class Store:
    """Append-only store for one or more cycles."""

    def __init__(self, path: Path | str = ":memory:", *, actor: str = "secretariat"):
        self.path = str(path)
        self.actor = actor
        self.con = duckdb.connect(self.path)
        self.con.execute(SCHEMA)

    # -- lifecycle --------------------------------------------------------
    def close(self) -> None:
        self.con.close()

    def __enter__(self) -> "Store":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # -- audit ------------------------------------------------------------
    def log(self, action: str, *, cycle_id: str | None = None,
            subject: str = "", detail: str = "") -> None:
        next_id = self.con.execute(
            "SELECT COALESCE(MAX(event_id), 0) + 1 FROM audit_log"
        ).fetchone()[0]
        self.con.execute(
            "INSERT INTO audit_log VALUES (?, ?, ?, ?, ?, ?, ?)",
            [next_id, cycle_id, datetime.now(timezone.utc), self.actor,
             action, subject, detail],
        )

    # -- institutions -----------------------------------------------------
    #
    # Fields no single connector owns. Each is filled by whichever source knows
    # it — the domain by ROR, the counts by OpenAlex — so a writer that has
    # nothing to say about a field must leave it alone rather than blank it.
    _MERGEABLE = ("openalex_id", "domain")

    def put_institutions(self, cycle_id: str, institutions: Iterable[Institution],
                         *, merge: bool = True) -> int:
        """Write institution rows, keeping what other connectors filled in.

        ``INSERT OR REPLACE`` on the whole row was the original implementation
        and it quietly destroyed data.  Domains come from ROR; the OpenAlex
        collector does not know them and passes an empty string.  So every
        re-collection wiped the domain of every university — 168 of 169 in the
        cycle-0 store — and the next web scan would have found nothing to scan
        and recorded indicator 12 as unmeasured for the whole region.

        Nothing errored and no count changed, which is exactly why this needs
        a rule rather than care: the raw_values table is append-only and merges
        by input name for precisely this reason, and the institutions table
        must behave the same way.  A writer overwrites only what it knows.
        """
        rows = 0
        for inst in institutions:
            values = {
                "name": inst.name, "country": inst.country,
                "openalex_id": inst.openalex_id, "domain": inst.domain,
                "status": inst.status.value,
                "exclusion_reasons": json.dumps(inst.exclusion_reasons,
                                                ensure_ascii=False),
                "bsk": inst.bsk, "it_share_pct": inst.it_share_pct,
                "ta": inst.ta, "pall": inst.pall,
            }
            existing = self.con.execute(
                f"""SELECT {', '.join(self._MERGEABLE)} FROM institutions
                    WHERE cycle_id = ? AND ror_id = ?""",
                [cycle_id, inst.ror_id],
            ).fetchone()
            if merge and existing:
                for column, stored in zip(self._MERGEABLE, existing):
                    if not values[column] and stored:
                        values[column] = stored

            self.con.execute(
                """INSERT OR REPLACE INTO institutions VALUES
                   (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                [cycle_id, inst.ror_id, values["name"], values["country"],
                 values["openalex_id"], values["domain"], values["status"],
                 values["exclusion_reasons"], values["bsk"],
                 values["it_share_pct"], values["ta"], values["pall"]],
            )
            rows += 1
        self.log("put_institutions", cycle_id=cycle_id, detail=f"{rows} rows")
        return rows

    def absorb_institution(self, cycle_id: str, branch_ror: str,
                           parent_ror: str, *, parent_name: str = "") -> int:
        """Mark a branch as measured inside its parent (§18).  Returns 1 if a
        row changed.

        The store is append-only by design, so a row written before branch
        grouping existed does not disappear when a later run stops measuring
        it — it stays behind as an ordinary participant and gets scored a
        second time on whatever a per-domain connector fills in.  The row is
        kept rather than deleted: §42 requires the secretariat to be able to
        explain to a university why its branch is not listed, and a deleted
        row explains nothing.
        """
        current = self.con.execute(
            "SELECT status, domain FROM institutions "
            "WHERE cycle_id = ? AND ror_id = ?",
            [cycle_id, branch_ror],
        ).fetchone()
        if not current:
            return 0

        # A merge that moves the publications and leaves the address behind
        # produces a participant nobody can scan. Two renamed universities came
        # out of one collection carrying 516 and 103 publications and no
        # domain at all, because ROR had created a fresh record for the new
        # name without one — while the predecessor, still in the store, had a
        # working domain the secretariat had already verified.
        #
        # Inheriting it is not a guess: §18 says these are one university, and
        # the predecessor's domain is exactly what that university publishes
        # under. It is only taken when the successor has none of its own, so a
        # live address is never overwritten by a retired one.
        if current[1]:
            parent = self.con.execute(
                "SELECT domain FROM institutions WHERE cycle_id = ? AND ror_id = ?",
                [cycle_id, parent_ror],
            ).fetchone()
            if parent is not None and not parent[0]:
                self.con.execute(
                    "UPDATE institutions SET domain = ? "
                    "WHERE cycle_id = ? AND ror_id = ?",
                    [current[1], cycle_id, parent_ror])
                self.log("inherit_domain", cycle_id=cycle_id,
                         detail=f"{parent_ror} took {current[1]} from the "
                                f"record it absorbed ({branch_ror}); §18")

        # The status change itself is idempotent, but the domain repair above
        # is not reached at all if this returns first — and the two merges that
        # exposed the problem were already absorbed by the time it was found.
        # Re-running the collector has to be able to fix them.
        if current[0] == Status.ABSORBED.value:
            return 0
        reason = (f"§18: measured inside {parent_name or parent_ror} "
                  f"({parent_ror}); not scored separately")
        self.con.execute(
            """UPDATE institutions
                  SET status = ?,
                      exclusion_reasons = ?
                WHERE cycle_id = ? AND ror_id = ?""",
            [Status.ABSORBED.value, json.dumps([reason], ensure_ascii=False),
             cycle_id, branch_ror],
        )
        self.log("absorb_institution", cycle_id=cycle_id, subject=branch_ror,
                 detail=reason)
        return 1

    # -- linked works (§43, §47) ------------------------------------------
    def put_linked_works(self, cycle_id: str, ror_id: str,
                         works: Iterable[tuple[str, str, int, str]]) -> int:
        """Replace one institution's attributed works.

        Replace rather than append: this is the evidence behind a count, and
        a stale row would show a university a publication the current cycle no
        longer attributes to it — the opposite of what §47 is for. The audit
        trail for *values* lives in ``raw_values``, which is versioned.
        """
        self.con.execute(
            "DELETE FROM linked_works WHERE cycle_id = ? AND ror_id = ?",
            [cycle_id, ror_id])
        now = datetime.now(timezone.utc)
        rows = [(cycle_id, ror_id, work_id, doi or None, year or None,
                 linkage, now) for work_id, doi, year, linkage in works]
        if rows:
            self.con.executemany(
                "INSERT INTO linked_works VALUES (?, ?, ?, ?, ?, ?, ?)", rows)
        self.log("put_linked_works", cycle_id=cycle_id, subject=ror_id,
                 detail=f"{len(rows)} works")
        return len(rows)

    def linked_works(self, cycle_id: str, ror_id: str = ""
                     ) -> list[tuple[str, str, str, int, str]]:
        """``(ror_id, work_id, doi, year, linkage_type)`` for §43 and §46."""
        sql = ("SELECT ror_id, work_id, COALESCE(doi, ''), "
               "COALESCE(publication_year, 0), linkage_type "
               "FROM linked_works WHERE cycle_id = ?")
        params: list = [cycle_id]
        if ror_id:
            sql += " AND ror_id = ?"
            params.append(ror_id)
        return self.con.execute(sql + " ORDER BY ror_id, work_id",
                                params).fetchall()

    # -- raw values -------------------------------------------------------
    def put_raw(self, cycle_id: str, raw: RawInputs) -> int:
        """Append a new version of every input of one indicator.

        Existing rows are never modified; the version counter advances so the
        full history stays readable (Appendix 4 §4).
        """
        prov = raw.provenance or Provenance(source="unknown")
        written = 0
        for name, value in raw.values.items():
            current = self.con.execute(
                """SELECT COALESCE(MAX(version), 0) FROM raw_values
                   WHERE cycle_id = ? AND ror_id = ? AND indicator_id = ?
                     AND input_name = ?""",
                [cycle_id, raw.institution, raw.indicator_id, name],
            ).fetchone()[0]
            self.con.execute(
                """INSERT INTO raw_values VALUES
                   (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                [cycle_id, raw.institution, raw.indicator_id, name, value,
                 current + 1, prov.source, prov.source_version, prov.query,
                 prov.response_hash, prov.collected_at,
                 prov.linkage_type.value if prov.linkage_type else None,
                 "active", prov.note, datetime.now(timezone.utc)],
            )
            written += 1
        return written

    def latest_raw(self, cycle_id: str) -> list[RawInputs]:
        """Read back the current version of every raw input, with its note.

        The note is not decoration.  ``run_cycle`` refuses to publish a cycle
        in which indicator 2 was measured two different ways, and it tells the
        two apart by reading "self-citations not excluded" out of the note.
        This method used to select four columns and build ``RawInputs`` with no
        provenance at all, so every row read back as if it were measured the
        same way and the §42 bar never once fired — while its own unit test
        passed, because the test called the reporting function directly and
        never went through the store.  A guard that cannot see the thing it
        guards against is worse than no guard: it is a false assurance.
        """
        rows = self.con.execute(
            """SELECT r.ror_id, r.indicator_id, r.input_name, r.value,
                      r.source, r.note, r.collected_at, r.linkage_type
               FROM raw_values r
               JOIN (SELECT cycle_id, ror_id, indicator_id, input_name,
                            MAX(version) AS v
                     FROM raw_values WHERE cycle_id = ?
                     GROUP BY 1, 2, 3, 4) m
                 ON r.cycle_id = m.cycle_id AND r.ror_id = m.ror_id
                AND r.indicator_id = m.indicator_id
                AND r.input_name = m.input_name AND r.version = m.v
               WHERE r.cycle_id = ? AND r.status = 'active'
               ORDER BY r.ror_id, r.indicator_id, r.input_name""",
            [cycle_id, cycle_id],
        ).fetchall()

        grouped: dict[tuple[str, int], dict[str, float | None]] = {}
        prov: dict[tuple[str, int], dict[str, Any]] = {}
        for ror_id, ind_id, name, value, source, note, collected, linkage in rows:
            key = (ror_id, int(ind_id))
            grouped.setdefault(key, {})[name] = value
            # One indicator's inputs normally share a note, but nothing
            # guarantees it, so keep every distinct one rather than the last.
            entry = prov.setdefault(key, {"source": source or "",
                                          "notes": [], "collected": collected,
                                          "linkage": linkage})
            if note and note not in entry["notes"]:
                entry["notes"].append(note)

        out = []
        for key, values in grouped.items():
            ror, ind = key
            entry = prov.get(key, {})
            out.append(RawInputs(
                institution=ror, indicator_id=ind, values=values,
                provenance=Provenance(
                    source=entry.get("source", ""),
                    collected_at=entry.get("collected"),
                    linkage_type=entry.get("linkage") or None,
                    note="; ".join(entry.get("notes", [])),
                ),
            ))
        return out

    # -- freeze -----------------------------------------------------------
    _EFFECTIVE_ROWS = """
        SELECT r.ror_id, r.indicator_id, r.input_name, r.value
        FROM raw_values r
        JOIN (SELECT cycle_id, ror_id, indicator_id, input_name,
                     MAX(version) AS v
              FROM raw_values WHERE cycle_id = ? AND status = 'active'
              GROUP BY 1, 2, 3, 4) m
          ON r.cycle_id = m.cycle_id AND r.ror_id = m.ror_id
         AND r.indicator_id = m.indicator_id
         AND r.input_name = m.input_name AND r.version = m.v
        WHERE r.cycle_id = ? AND r.status = 'active'
        ORDER BY 1, 2, 3
    """

    def _effective_rows(self, cycle_id: str) -> list[tuple]:
        """The values the computation actually reads: latest version of each input.

        The snapshot hashes these rather than the full history, so a re-import
        of identical data yields an identical hash even though the version
        counter advanced.  History remains in the table for the audit trail.
        """
        return self.con.execute(self._EFFECTIVE_ROWS, [cycle_id, cycle_id]).fetchall()

    def _data_hash(self, cycle_id: str, rows: list | None = None) -> str:
        """Hash of everything about this cycle that changes a score.

        Used by both freeze and verify, deliberately: when the two computed
        the hash separately, adding a table to one and not the other silently
        broke §29's check rather than tightening it.

        The institution rows belong here as much as the raw values do. They
        carry status, and status decides who is a participant, who enters Kref
        (§33 d) and therefore what every other university scores. Leaving them
        out was not a theoretical gap — enriching from ROR moved ten
        universities to ineligible, took the league from 112 to 102, and
        produced a snapshot hash identical to the one before. §25 would have
        certified two different cycles as the same dataset.
        """
        if rows is None:
            rows = self._effective_rows(cycle_id)
        league = self.con.execute(
            """SELECT ror_id, name, country, openalex_id, domain, status,
                      exclusion_reasons, bsk, it_share_pct, ta, pall
               FROM institutions WHERE cycle_id = ? ORDER BY ror_id""",
            [cycle_id],
        ).fetchall()
        return canonical_hash({
            "raw_values": [list(map(_jsonable, r)) for r in rows],
            "institutions": [list(map(_jsonable, r)) for r in league],
        })

    def freeze(self, cycle_id: str, *, config_paths: list[Path],
               code_version: str, note: str = "") -> Snapshot:
        """Freeze the dataset and record its SHA-256 (§25).

        The hash covers the raw values *and* the configuration *and* the code
        version, because the Nizom's reproducibility promise (§29) is about the
        full computation, not the inputs alone.
        """
        rows = self._effective_rows(cycle_id)
        data_hash = self._data_hash(cycle_id, rows)
        config_hash = canonical_hash(
            {p.name: file_hash(p) for p in sorted(config_paths, key=lambda x: x.name)}
        )
        combined = canonical_hash({
            "data": data_hash,
            "config": config_hash,
            "code": code_version,
        })
        frozen_at = datetime.now(timezone.utc)
        snapshot_id = f"{cycle_id}-{frozen_at:%Y%m%dT%H%M%SZ}-{combined[:12]}"

        self.con.execute(
            "INSERT INTO snapshots VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [snapshot_id, cycle_id, frozen_at, combined, config_hash,
             code_version, len(rows), note],
        )
        self.log("freeze", cycle_id=cycle_id, subject=snapshot_id,
                 detail=f"sha256={combined} rows={len(rows)}")
        return Snapshot(snapshot_id, cycle_id, frozen_at, combined,
                        config_hash, code_version, len(rows))

    def verify(self, snapshot_id: str, *, config_paths: list[Path],
               code_version: str) -> bool:
        """Recompute the hash and compare — the §29 reproducibility check."""
        row = self.con.execute(
            "SELECT cycle_id, sha256 FROM snapshots WHERE snapshot_id = ?",
            [snapshot_id],
        ).fetchone()
        if row is None:
            raise KeyError(f"unknown snapshot: {snapshot_id}")
        cycle_id, recorded = row
        recomputed = canonical_hash({
            "data": self._data_hash(cycle_id),
            "config": canonical_hash(
                {p.name: file_hash(p) for p in sorted(config_paths, key=lambda x: x.name)}
            ),
            "code": code_version,
        })
        ok = recomputed == recorded
        self.log("verify", cycle_id=cycle_id, subject=snapshot_id,
                 detail="match" if ok else f"MISMATCH recomputed={recomputed}")
        return ok


def _jsonable(v: Any) -> Any:
    if isinstance(v, (int, float, str, type(None))):
        return v
    return str(v)
