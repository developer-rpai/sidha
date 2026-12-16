"""EHR ingestion layer: load clinical records into SIDHA's event model."""

from .csv_loader import load_csv, write_csv
from .events import ClinicalEvent, PatientTimeline, build_timelines
from .fhir import load_bundle
from .omop import load_omop
from .vocabulary import canonical_code_system, looks_like_icd10
from .vocabulary import normalize_code as normalize_vocabulary_code

__all__ = [
    "ClinicalEvent",
    "PatientTimeline",
    "build_timelines",
    "load_csv",
    "write_csv",
    "load_bundle",
    "load_omop",
    "canonical_code_system",
    "looks_like_icd10",
    "normalize_vocabulary_code",
]
