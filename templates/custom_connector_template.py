"""Starter template for a custom data connector.

SIDHA reads clinical events from a flat CSV with these columns:

    patient_id, event_date, event_type, code, code_system, display, value

Real exports rarely use those names. A connector maps whatever columns a
source uses onto this schema, writes the result, and lets the existing
loaders and cohort functions do the rest.

Run from the repository root after ``pip install -e .``:

    python templates/custom_connector_template.py

To add a connector for a new source:

1. Copy this file to a new name, for example ``registry_csv_connector.py``.
2. Update ``COLUMN_MAP`` so each source column points at a SIDHA column.
3. Update ``EVENT_TYPE_MAP`` and ``parse_date`` for the source's values.
4. Add a small synthetic fixture under ``data/synthetic/`` and a test under
   ``tests/``. Use synthetic or public data only, never real patient data.
5. Open a pull request. See CONTRIBUTING.md.

The example source below is synthetic.
"""

from __future__ import annotations

import csv
import io
import tempfile
from datetime import datetime
from pathlib import Path

from sidha.clinical import summarize_cohort
from sidha.ehr import build_timelines, load_csv, write_csv

# A synthetic export with different column names, day-first dates, and its
# own words for event types.
SOURCE_CSV = """\
SubjectID,EventDate,Category,Code,Vocabulary,Description
S001,14/03/2019,Diagnosis,L02.9,ICD-10-CM,Cutaneous abscess
S001,02/07/2020,Diagnosis,L70.0,ICD-10-CM,Acne vulgaris
S001,20/01/2023,Diagnosis,L73.2,ICD-10-CM,Hidradenitis suppurativa
S001,15/02/2023,Medication,RXNORM:1014673,RxNorm,adalimumab
S002,05/06/2018,Diagnosis,L05.91,ICD-10-CM,Pilonidal cyst without abscess
S002,11/11/2022,Diagnosis,L73.2,ICD-10-CM,Hidradenitis suppurativa
"""

# Source column name -> SIDHA column name.
COLUMN_MAP = {
    "SubjectID": "patient_id",
    "EventDate": "event_date",
    "Category": "event_type",
    "Code": "code",
    "Vocabulary": "code_system",
    "Description": "display",
}

# Source event type -> SIDHA event type.
EVENT_TYPE_MAP = {
    "diagnosis": "condition",
    "medication": "medication",
    "procedure": "procedure",
    "lab": "observation",
    "visit": "encounter",
}

SIDHA_COLUMNS = ["patient_id", "event_date", "event_type", "code", "code_system", "display", "value"]


def parse_date(raw: str) -> str:
    """Convert the source date (day/month/year here) to ISO YYYY-MM-DD."""

    return datetime.strptime(raw.strip(), "%d/%m/%Y").date().isoformat()


def convert_row(row: dict[str, str]) -> dict[str, str]:
    """Map one source row onto the SIDHA CSV schema."""

    out = {col: "" for col in SIDHA_COLUMNS}
    for source_col, sidha_col in COLUMN_MAP.items():
        out[sidha_col] = (row.get(source_col) or "").strip()
    out["event_date"] = parse_date(out["event_date"])
    kind = out["event_type"].lower()
    if kind not in EVENT_TYPE_MAP:
        raise ValueError(f"unknown source event type {out['event_type']!r}")
    out["event_type"] = EVENT_TYPE_MAP[kind]
    return out


def convert(source: io.TextIOBase, target: Path) -> int:
    """Convert a source CSV stream into a SIDHA CSV file. Returns the row count."""

    rows = [convert_row(row) for row in csv.DictReader(source)]
    with target.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=SIDHA_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        converted = Path(tmp) / "converted.csv"
        n = convert(io.StringIO(SOURCE_CSV), converted)
        print(f"Converted {n} source rows to the SIDHA CSV schema:")
        print(converted.read_text(encoding="utf-8").rstrip())
        events = load_csv(converted)
        timelines = list(build_timelines(events).values())
        print()
        print("Cohort summary:")
        for key, value in summarize_cohort(timelines).items():
            print(f"  {key}: {value}")
        # write_csv round-trips events in the documented schema.
        write_csv(events, Path(tmp) / "roundtrip.csv")


if __name__ == "__main__":
    main()
