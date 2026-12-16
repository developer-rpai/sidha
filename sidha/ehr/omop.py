"""OMOP CDM extract loader.

Reads a directory of OMOP CDM v5.x table extracts as CSV files and converts
the supported tables into :class:`ClinicalEvent` objects:

- CONDITION_OCCURRENCE -> condition (condition_concept_id, condition_start_date)
- DRUG_EXPOSURE -> medication (drug_concept_id, drug_exposure_start_date)
- PROCEDURE_OCCURRENCE -> procedure (procedure_concept_id, procedure_date)
- OBSERVATION -> observation (observation_concept_id, observation_date)
- MEASUREMENT -> observation (measurement_concept_id, measurement_date)

Vocabulary handling: a CONDITION_OCCURRENCE row whose
``condition_source_value`` carries an ICD10 code loads as that ICD10 code, so
phenotype rules match it directly, with the OMOP concept ID and source value
preserved in the display field. Every other row keeps its concept ID as the
code with ``code_system="OMOP"`` and its source value in the display field.
Concept IDs are never mapped by guessing: rows with no usable source code
are counted as ``unmapped`` in the report, and rows skipped for a missing
patient, a bad or missing date, or a missing or zero concept ID are counted
under ``skipped`` with per reason counts. Tables that are missing are listed
under ``tables_absent``.
"""

from __future__ import annotations

import csv
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

from .events import ClinicalEvent
from .vocabulary import looks_like_icd10, normalize_code

# table file -> (event_type, person_id_col, concept_id_col, date_col, source_value_col)
_TABLES: dict[str, tuple[str, str, str, str, str]] = {
    "CONDITION_OCCURRENCE": (
        "condition",
        "person_id",
        "condition_concept_id",
        "condition_start_date",
        "condition_source_value",
    ),
    "DRUG_EXPOSURE": (
        "medication",
        "person_id",
        "drug_concept_id",
        "drug_exposure_start_date",
        "drug_source_value",
    ),
    "PROCEDURE_OCCURRENCE": (
        "procedure",
        "person_id",
        "procedure_concept_id",
        "procedure_date",
        "procedure_source_value",
    ),
    "OBSERVATION": (
        "observation",
        "person_id",
        "observation_concept_id",
        "observation_date",
        "observation_source_value",
    ),
    "MEASUREMENT": (
        "observation",
        "person_id",
        "measurement_concept_id",
        "measurement_date",
        "measurement_source_value",
    ),
}


def _parse_date(raw: str) -> date | None:
    raw = (raw or "").strip()
    if len(raw) < 10:
        return None
    try:
        return date.fromisoformat(raw[:10])
    except ValueError:
        return None


def load_omop(directory: str | Path) -> tuple[list[ClinicalEvent], dict[str, Any]]:
    """Load OMOP CDM table CSVs from a directory into clinical events.

    Returns ``(events, report)``. The report maps each table name found to
    the number of events loaded from it, and adds ``loaded`` and ``skipped``
    totals, ``skipped_reasons`` counts, ``unmapped`` for loaded events that
    carry an OMOP concept ID with no source code mapping, ``mapped_icd10``
    for condition events mapped from an ICD10 source value, and
    ``tables_absent``. No row is dropped silently.
    """
    directory = Path(directory)
    events: list[ClinicalEvent] = []
    report: dict[str, Any] = {}
    skipped_reasons: Counter[str] = Counter()
    tables_absent: list[str] = []
    mapped_icd10 = 0
    unmapped = 0
    for table, (event_type, pid_col, concept_col, date_col, src_col) in _TABLES.items():
        path = directory / f"{table}.csv"
        if not path.exists():
            tables_absent.append(table)
            continue
        count = 0
        with path.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                patient_id = (row.get(pid_col) or "").strip()
                concept_id = (row.get(concept_col) or "").strip()
                source_value = (row.get(src_col) or "").strip()
                edate = _parse_date(row.get(date_col, ""))
                if not patient_id:
                    skipped_reasons["missing_patient_id"] += 1
                    continue
                if edate is None:
                    skipped_reasons["bad_or_missing_date"] += 1
                    continue
                if not concept_id:
                    skipped_reasons["missing_concept_id"] += 1
                    continue
                if concept_id == "0":
                    skipped_reasons["zero_concept_id"] += 1
                    continue
                if table == "CONDITION_OCCURRENCE" and looks_like_icd10(source_value):
                    code = normalize_code(source_value, "ICD10")
                    display = (
                        f"[source_system=OMOP; source_code={concept_id}; "
                        f"source_value={source_value}]"
                    )
                    events.append(
                        ClinicalEvent(
                            patient_id=patient_id,
                            event_date=edate,
                            event_type=event_type,
                            code=code,
                            code_system="ICD10",
                            display=display,
                        )
                    )
                    mapped_icd10 += 1
                else:
                    display = source_value
                    note = f"source_system=OMOP; source_code={concept_id}"
                    if source_value:
                        note += f"; source_value={source_value}"
                    display = f"{display} [{note}]" if display else f"[{note}]"
                    events.append(
                        ClinicalEvent(
                            patient_id=patient_id,
                            event_date=edate,
                            event_type=event_type,
                            code=concept_id,
                            code_system="OMOP",
                            display=display,
                        )
                    )
                    unmapped += 1
                count += 1
        report[table] = count
    report["loaded"] = len(events)
    report["skipped"] = sum(skipped_reasons.values())
    report["skipped_reasons"] = dict(sorted(skipped_reasons.items()))
    report["mapped_icd10"] = mapped_icd10
    report["unmapped"] = unmapped
    report["tables_absent"] = tables_absent
    return events, report
