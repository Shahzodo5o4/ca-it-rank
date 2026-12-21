"""Adapter for the Phase I measurement output (``openalex_probe``).

``ca_it_probe.py`` produced ``results/natijalar.csv`` on 2026-07-28 — the
measurement that calibrated Nizom v5.1 (Appendix 6).  It covers a subset of
the fourteen indicators, which makes it the right dataset for the zero cycle:
it exercises the whole pipeline end to end and it forces the §36 activation
logic to deactivate the indicators that have no connector yet, rather than
letting them silently score zero.

Columns available in that CSV, mapped to indicator inputs:

    OA_ulushi_%              -> indicator 5   (P_OA / PALL, already a share)
    mintaqaviy_hamkorlik_%   -> indicator 9  (P_MO / PALL)
    xalqaro_hamkorlik_%      -> indicator 10  (P_XOR / PALL)
    ORCID_ulushi_%           -> indicator 13, orcid_share criterion
    DOI_ulushi_%             -> indicator 13, doi_share criterion
    o'rtacha_iqtibos x PALL  -> indicator 2   (C, total citations)
    TA, PALL, IT_ulushi_%    -> §15 eligibility and the §32 denominator

Indicator 2 is reconstructed rather than measured directly: the probe stored
the MEAN citation count per IT work, so C = mean x PALL.  Two caveats travel
with it in the provenance note — the mean was rounded to two decimals, and
Appendix 3 requires self-citations from the institution's own affiliation to be
removed, which the probe did not do.  The OpenAlex connector measures both
properly; this reconstruction exists so the zero cycle can test what happens
when pillar I comes online.

Indicators 1, 3, 4, 6, 7, 8, 9, 12 and 13 have no connector yet.  They are
returned with ``None`` inputs, which is *not* the same as zero: §36 a) counts
them as uncovered and deactivates them, and §37 redistributes their weight.
That is the correct behaviour for a zero cycle and is what makes the run
honest rather than optimistic.
"""

from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from ..model import Institution, LinkageType, Provenance, RawInputs, Status

# Indicators with no connector as of the zero cycle.
# Indicator 7 was removed; others are placeholders until their connectors are written.
UNCONNECTED = (1, 3, 4, 6, 7, 8, 11, 12)
# Inputs each unconnected indicator would need, so coverage is reported honestly.
UNCONNECTED_INPUTS: dict[int, tuple[str, ...]] = {
    1: ("P1", "P2", "P3", "P4", "P5", "P6", "TA"),
    3: ("P_top10", "PALL"),
    4: ("C1", "C2", "C3", "TA"),
    6: ("R", "D", "U", "P_total"),
    7: ("Pt1", "Pt2", "TA"),
    8: ("A1", "A2", "A3"),
    11: ("P_TOP", "PALL"),
    12: ("eduroam", "ipv6", "tls_grade", "dnssec", "security_headers", "open_repository"),
}


def _num(row: dict[str, str], key: str) -> float | None:
    raw = (row.get(key) or "").strip()
    if not raw:
        return None
    try:
        return float(raw.replace(",", "."))
    except ValueError:
        return None


def _ror_id(row: dict[str, str]) -> str:
    url = (row.get("ror") or "").strip()
    return url.rsplit("/", 1)[-1] if url else ""


def load_probe(
    csv_path: Path | str,
    *,
    measured_on: date = date(2026, 7, 28),
    include_unconnected: bool = True,
) -> tuple[list[Institution], list[RawInputs]]:
    """Read ``natijalar.csv`` into institutions and raw indicator inputs."""
    path = Path(csv_path)
    institutions: list[Institution] = []
    raw_inputs: list[RawInputs] = []

    prov = Provenance(
        source="openalex",
        source_version="probe 2026-07-28",
        query="ca_it_probe.py --countries UZ KZ KG TJ TM --floor 5",
        collected_at=measured_on,
        linkage_type=LinkageType.ROR,
        note="Phase I calibration measurement, Nizom Appendix 6",
    )

    with path.open(encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            ror = _ror_id(row)
            if not ror:
                continue

            eligible = (row.get("layoqatli") or "").strip().upper()
            reason = (row.get("sabab") or "").strip()
            status = Status.PARTICIPANT if eligible == "HA" else Status.DEVELOPING

            ta = _num(row, "TA")
            pall = _num(row, "PALL")

            institutions.append(
                Institution(
                    ror_id=ror,
                    name=(row.get("nomi") or "").strip(),
                    country=(row.get("mamlakat") or "").strip(),
                    openalex_id=(row.get("openalex_id") or "").strip(),
                    status=status,
                    exclusion_reasons=[r.strip() for r in reason.split(";") if r.strip()],
                    # BSK is not measured by the probe; 1.0 means "assume full ROR
                    # linkage". The real connector must replace this (§24).
                    bsk=1.0,
                    it_share_pct=_num(row, "IT_ulushi_%"),
                    ta=int(ta) if ta is not None else None,
                    pall=int(pall) if pall is not None else None,
                )
            )

            if status is not Status.PARTICIPANT:
                continue        # §33 d): non-scored institutions carry no inputs

            oa = _num(row, "OA_ulushi_%")
            reg = _num(row, "mintaqaviy_hamkorlik_%")
            intl = _num(row, "xalqaro_hamkorlik_%")
            orcid = _num(row, "ORCID_ulushi_%")
            doi = _num(row, "DOI_ulushi_%")
            mean_citations = _num(row, "o'rtacha_iqtibos")

            # The probe reports shares directly; reconstruct the numerator so
            # the stored inputs stay in the counts the formulas expect.
            def numerator(share: float | None) -> float | None:
                if share is None or pall is None:
                    return None
                return share * pall / 100.0

            citations_prov = Provenance(
                source="openalex",
                source_version=prov.source_version,
                query=prov.query,
                collected_at=measured_on,
                linkage_type=LinkageType.ROR,
                note=("C reconstructed as mean citations x PALL; the mean was "
                      "rounded to 2 decimals, and self-citations from the "
                      "institution's own affiliation were NOT excluded as "
                      "Appendix 3 requires"),
            )

            raw_inputs.append(RawInputs(ror, 2, {
                "C": None if (mean_citations is None or pall is None)
                     else round(mean_citations * pall),
                "TA": ta,
            }, citations_prov))

            raw_inputs.extend([
                RawInputs(ror, 5, {"P_OA": numerator(oa), "PALL": pall}, prov),
                RawInputs(ror, 9, {"P_MO": numerator(reg), "PALL": pall}, prov),
                RawInputs(ror, 10, {"P_XOR": numerator(intl), "PALL": pall}, prov),
                RawInputs(ror, 13, {
                    # ROR completeness and ROR-in-affiliation are not measured
                    # by the probe; left unmeasured rather than assumed.
                    "ror_completeness": None,
                    "orcid_share": None if orcid is None else orcid / 100.0,
                    "doi_share": None if doi is None else doi / 100.0,
                    "ror_in_affiliation": None,
                }, prov),
            ])

            if include_unconnected:
                for ind_id in UNCONNECTED:
                    inputs = {name: None for name in UNCONNECTED_INPUTS[ind_id]}
                    raw_inputs.append(
                        RawInputs(
                            ror,
                            ind_id,
                            inputs,
                            Provenance(
                                source="none",
                                note="no connector implemented for the zero cycle",
                            ),
                        )
                    )

    return institutions, raw_inputs
