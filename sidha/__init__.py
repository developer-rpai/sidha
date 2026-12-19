"""SIDHA: Sensor-to-Insight Data for Hidradenitis Suppurativa Architecture.

Open reference implementation: ingest heterogeneous HS data, map patient
language to clinical taxonomies, normalize to OMOP CDM / FHIR R4, and
evaluate analytic approaches reproducibly. Version 0.2.0 adds a command
line interface (``sidha demo``, ``sidha dashboard``, ``sidha packet``,
``sidha catalog``, ``sidha cite``), a searchable research registry,
copy-paste citations, a Mission Control HTML dashboard, and hashed
proof packets for reproducible runs.
"""

__version__ = "0.2.1"
__all__ = [
    "ingest",
    "ehr",
    "clinical",
    "diagnostics",
    "datasets",
    "taxonomy",
    "normalize",
    "judge",
    "eval",
    "catalog",
    "citations",
    "reporting",
    "cli",
]
