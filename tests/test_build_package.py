"""The open data package — Nizom v5.1 §43.

§43 exists because the Rating Operator is ranked in its own index (§28). Its
answer to that conflict of interest is not a promise but a package: anyone can
recompute the result from nothing. A package missing one of the ten items
still looks complete — the reader discovers the gap only when the
recomputation fails — so the build refuses rather than shipping the omission
quietly.
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from catrank.db import Store
from catrank.model import (
    Institution, LinkageType, Provenance, RawInputs, Status,
)

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "build_package.py"
CONFIG = [ROOT / "config" / "indicators.yaml", ROOT / "config" / "settings.yaml"]


def make_store(path: Path, *, with_registry: bool = True,
               extra: list[Institution] | None = None) -> None:
    with Store(path, actor="test") as store:
        store.put_institutions("cycle-0", [Institution(
            ror_id="r1", name="Test U", country="UZ", openalex_id="I1",
            domain="test.uz", status=Status.PARTICIPANT, ta=10, pall=20)])
        store.put_raw("cycle-0", RawInputs(
            institution="r1", indicator_id=1, values={"P1": 1.0, "TA": 10.0},
            provenance=Provenance(source="openalex", collected_at=date.today(),
                                  linkage_type=LinkageType.ROR)))
        store.put_linked_works("cycle-0", "r1", [("W1", "10.1/a", 2021, "ror")])
        if with_registry:
            store.con.execute(
                "INSERT INTO affiliation_registry VALUES (?, ?, ?, ?)",
                ["r1", "Test University", "ror", date.today()])
        if extra:
            store.put_institutions("cycle-0", extra)
        # Freeze last: the snapshot hash covers the row count, so adding an
        # institution afterwards makes §29 verification fail and the package
        # would be refused for the wrong reason.
        store.freeze("cycle-0", config_paths=CONFIG,
                     code_version="catrank 0.1.0")


def run(db: Path, dest: Path, outdir: Path, *extra: str):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--db", str(db), "--dest", str(dest),
         "--outdir", str(outdir), *extra],
        capture_output=True, text=True)


def full_outdir(tmp_path: Path) -> Path:
    """The four JSON outputs run_cycle and the analyses leave in out/."""
    outdir = tmp_path / "out"
    outdir.mkdir()
    for name in ("cycle-0_activation.json", "cycle-0_results.json",
                 "cycle-0_sensitivity.json", "cycle-0_redistribution.json"):
        (outdir / name).write_text("{}", encoding="utf-8")
    return outdir


def test_a_complete_package_is_written_and_manifests_every_clause(tmp_path):
    db, dest = tmp_path / "c.duckdb", tmp_path / "pkg"
    make_store(db)
    result = run(db, dest, full_outdir(tmp_path))
    assert result.returncode == 0, result.stderr

    manifest = json.loads((dest / "MANIFEST.json").read_text(encoding="utf-8"))
    assert manifest["missing"] == []
    assert manifest["licence"] == "CC BY 4.0"
    # Every clause item §43 lists must be answered by at least one file.
    covered = {c for it in manifest["clause_43_items"]
               for c in it["clause_item"].split(",")}
    assert {"a", "b", "c", "d", "e", "f", "g", "h", "i", "j"} <= covered
    assert (dest / "LICENCE.txt").exists()


def test_every_file_carries_a_hash_that_matches_its_bytes(tmp_path):
    """§25 publishes a hash so a reader can check they have our bytes. A
    manifest whose hashes are not the files' own hashes is worse than none."""
    import hashlib
    db, dest = tmp_path / "c.duckdb", tmp_path / "pkg"
    make_store(db)
    assert run(db, dest, full_outdir(tmp_path)).returncode == 0
    manifest = json.loads((dest / "MANIFEST.json").read_text(encoding="utf-8"))
    assert manifest["files"]
    for entry in manifest["files"]:
        blob = (dest / entry["path"]).read_bytes()
        assert hashlib.sha256(blob).hexdigest() == entry["sha256"], entry["path"]


def test_a_missing_clause_item_stops_the_build(tmp_path):
    db, dest = tmp_path / "c.duckdb", tmp_path / "pkg"
    make_store(db, with_registry=False)
    result = run(db, dest, full_outdir(tmp_path))
    assert result.returncode == 2
    assert "affiliation_registry.csv is empty" in result.stderr


def test_the_omission_can_be_published_but_only_when_it_is_stated(tmp_path):
    db, dest = tmp_path / "c.duckdb", tmp_path / "pkg"
    make_store(db, with_registry=False)
    result = run(db, dest, full_outdir(tmp_path), "--allow-incomplete")
    assert result.returncode == 0
    manifest = json.loads((dest / "MANIFEST.json").read_text(encoding="utf-8"))
    assert any("affiliation_registry" in m for m in manifest["missing"])
    readme = (dest / "README.md").read_text(encoding="utf-8")
    assert "TO'LIQ EMAS" in readme


def test_a_participant_with_no_doi_list_is_a_gap_even_when_the_file_is_full(tmp_path):
    """The check that "the file has rows" would have passed.

    §43 (b) is the DOI list of *each* university. The first real build passed
    on 25 858 rows while 23 of 115 participants had none — including the four
    largest in the region. Those universities could not have appealed under
    §47, and nothing in the package would have said so.
    """
    db, dest = tmp_path / "c.duckdb", tmp_path / "pkg"
    make_store(db, extra=[Institution(
        ror_id="r2", name="Uncovered U", country="KZ", openalex_id="I2",
        status=Status.PARTICIPANT, ta=40, pall=900)])
    result = run(db, dest, full_outdir(tmp_path))
    assert result.returncode == 2
    assert "no DOI list" in result.stderr and "Uncovered U" in result.stderr


def test_a_participant_with_no_publications_is_not_a_gap(tmp_path):
    """PALL = 0 is an answer, not a hole. Demanding a list from a university
    that published nothing would block the package on our own arithmetic."""
    db, dest = tmp_path / "c.duckdb", tmp_path / "pkg"
    make_store(db, extra=[Institution(
        ror_id="r3", name="Silent U", country="KG", openalex_id="I3",
        status=Status.PARTICIPANT, ta=5, pall=0)])
    assert run(db, dest, full_outdir(tmp_path)).returncode == 0


def test_the_doi_list_is_published_not_only_the_counts(tmp_path):
    """§43 (b) and §47. Without this file a university cannot see which works
    were attributed to it, so it cannot appeal against one that is not its
    own — and the operator cannot show its working on its own record."""
    db, dest = tmp_path / "c.duckdb", tmp_path / "pkg"
    make_store(db)
    assert run(db, dest, full_outdir(tmp_path)).returncode == 0
    rows = (dest / "linked_works.csv").read_text(encoding="utf-8").splitlines()
    assert rows[0].startswith("ror_id,work_id,doi")
    assert "10.1/a" in rows[1] and rows[1].endswith("ror")


def test_the_recomputation_check_is_recorded_with_its_outcome(tmp_path):
    db, dest = tmp_path / "c.duckdb", tmp_path / "pkg"
    make_store(db)
    assert run(db, dest, full_outdir(tmp_path)).returncode == 0
    repro = json.loads((dest / "reproducibility.json").read_text(encoding="utf-8"))
    assert repro["verified"] is True
    assert repro["sha256"] and repro["code_version"]


@pytest.mark.parametrize("name", [
    "raw_indicators.csv", "raw_indicators.json", "institutions.csv",
    "linked_works.csv", "affiliation_registry.csv", "exclusions.csv",
    "snapshots.csv", "audit_log.csv", "code.json", "reproducibility.json",
    "MANIFEST.json", "README.md", "LICENCE.txt",
])
def test_the_named_files_are_all_present(tmp_path, name):
    db, dest = tmp_path / "c.duckdb", tmp_path / "pkg"
    make_store(db)
    assert run(db, dest, full_outdir(tmp_path)).returncode == 0
    assert (dest / name).exists()
