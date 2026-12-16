"""Tests for vocabulary normalization across loaders and phenotypes."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from sidha.clinical import phenotypes
from sidha.datasets import generate_cohort
from sidha.ehr import (
    ClinicalEvent,
    PatientTimeline,
    build_timelines,
    canonical_code_system,
    load_bundle,
    load_csv,
    load_omop,
    looks_like_icd10,
    normalize_vocabulary_code as normalize_code,
)

DATA = Path(__file__).resolve().parents[1] / "data" / "synthetic"


def test_canonical_code_system_locators_and_names():
    assert canonical_code_system("http://hl7.org/fhir/sid/icd-10") == "ICD10"
    assert canonical_code_system("https://hl7.org/fhir/sid/icd-10-cm/") == "ICD10"
    assert canonical_code_system("ICD-10-CM") == "ICD10"
    assert canonical_code_system("urn:oid:2.16.840.1.113883.6.90") == "ICD10"
    assert canonical_code_system("http://id.who.int/icd/release/11/mms") == "ICD11"
    assert canonical_code_system("http://snomed.info/sct") == "SNOMED"
    assert canonical_code_system("SNOMED CT") == "SNOMED"
    assert canonical_code_system(
        "http://www.nlm.nih.gov/research/umls/rxnorm") == "RXNORM"
    assert canonical_code_system("http://loinc.org") == "LOINC"
    assert canonical_code_system("omop cdm") == "OMOP"
    assert canonical_code_system("") == "UNKNOWN"
    assert canonical_code_system("http://example.org/local") == \
        "HTTP://EXAMPLE.ORG/LOCAL"


def test_normalize_code_and_icd10_shape():
    assert normalize_code("l732", "http://hl7.org/fhir/sid/icd-10") == "L73.2"
    assert normalize_code(" L02.9 ", "ICD10") == "L02.9"
    assert normalize_code("ed92.0", "ICD11") == "ED92.0"
    assert normalize_code("3723001", "SNOMED") == "3723001"
    assert looks_like_icd10("L73.2") is True
    assert looks_like_icd10("adalimumab") is False
    assert looks_like_icd10("137810") is False


def test_event_canonicalizes_on_construction():
    event = ClinicalEvent(
        "P1", date(2023, 1, 20), "condition", "l732",
        "http://hl7.org/fhir/sid/icd-10",
    )
    assert event.code == "L73.2"
    assert event.code_system == "ICD10"
    timeline = PatientTimeline("P1")
    timeline.add(event)
    assert phenotypes.hs_case(timeline) is True


def test_fhir_sample_phenotypes_after_mapping():
    events, report = load_bundle(DATA / "fhir_bundle_sample.json")
    assert report == {"loaded": 4, "skipped": 1, "unsupported": 0}
    systems = {e.code_system for e in events}
    assert "ICD10" in systems and "RXNORM" in systems
    hs = [e for e in events if e.code == "L73.2"]
    assert len(hs) == 1 and hs[0].code_system == "ICD10"
    assert "source_system=http://hl7.org/fhir/sid/icd-10" in hs[0].display
    summary = phenotypes.summarize_cohort(list(build_timelines(events).values()))
    assert summary["n_hs_cases"] == 1
    assert summary["mean_diagnostic_delay_days"] == 1408.0


def test_fhir_prefers_known_vocabulary_coding(tmp_path):
    bundle = {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [{
            "resource": {
                "resourceType": "Condition",
                "subject": {"reference": "Patient/A"},
                "onsetDateTime": "2023-01-20",
                "code": {"coding": [
                    {"code": "LOCAL1", "system": "http://example.org/local"},
                    {"code": "L73.2",
                     "system": "http://hl7.org/fhir/sid/icd-10",
                     "display": "Hidradenitis suppurativa"},
                ]},
            }
        }],
    }
    path = tmp_path / "bundle.json"
    path.write_text(json.dumps(bundle), encoding="utf-8")
    events, report = load_bundle(path)
    assert report["loaded"] == 1
    assert events[0].code == "L73.2" and events[0].code_system == "ICD10"


def test_omop_sample_maps_icd10_source_values():
    events, report = load_omop(DATA / "omop_sample")
    assert report["CONDITION_OCCURRENCE"] == 3
    assert report["DRUG_EXPOSURE"] == 1
    assert report["loaded"] == 4
    assert report["skipped"] == 0
    assert report["mapped_icd10"] == 3
    assert report["unmapped"] == 1
    assert "OBSERVATION" in report["tables_absent"]
    by_patient = build_timelines(events)
    assert by_patient["P001"].first_date("L73.2") == date(2023, 1, 20)
    hs = [e for e in events if e.code == "L73.2"][0]
    assert hs.code_system == "ICD10"
    assert "source_code=137810" in hs.display
    assert "source_value=L73.2" in hs.display
    meds = by_patient["P001"].of_type("medication")
    assert meds[0].code_system == "OMOP"
    assert meds[0].display.startswith("adalimumab")
    summary = phenotypes.summarize_cohort(list(by_patient.values()))
    assert summary["n_hs_cases"] == 1


def test_omop_skips_and_unmapped_are_reported(tmp_path):
    (tmp_path / "CONDITION_OCCURRENCE.csv").write_text(
        "person_id,condition_concept_id,condition_start_date,condition_source_value\n"
        "A,137809,2020-01-01,L02.9\n"
        "A,0,2020-02-01,L70.0\n"
        "B,137810,not-a-date,L73.2\n"
        "B,999999,2021-01-01,\n"
        ",137810,2021-02-01,L73.2\n"
        "C,,2021-03-01,L73.2\n",
        encoding="utf-8",
    )
    events, report = load_omop(tmp_path)
    assert len(events) == 2
    assert report["loaded"] == 2
    assert report["skipped"] == 4
    assert report["skipped_reasons"] == {
        "bad_or_missing_date": 1,
        "missing_concept_id": 1,
        "missing_patient_id": 1,
        "zero_concept_id": 1,
    }
    assert report["mapped_icd10"] == 1
    assert report["unmapped"] == 1
    unmapped = [e for e in events if e.code_system == "OMOP"]
    assert len(unmapped) == 1 and unmapped[0].code == "999999"


def test_csv_loader_canonicalizes_system_locator(tmp_path):
    path = tmp_path / "records.csv"
    path.write_text(
        "patient_id,event_date,event_type,code,code_system,display,value\n"
        "P1,2023-01-20,condition,l732,http://hl7.org/fhir/sid/icd-10,HS,\n",
        encoding="utf-8",
    )
    events = load_csv(path)
    assert events[0].code == "L73.2"
    assert events[0].code_system == "ICD10"
    assert "source_system=http://hl7.org/fhir/sid/icd-10" in events[0].display


def test_cross_format_identity(tmp_path):
    """Same patient in CSV, FHIR, and OMOP forms, same phenotype result."""
    csv_path = tmp_path / "records.csv"
    csv_path.write_text(
        "patient_id,event_date,event_type,code,code_system,display,value\n"
        "P1,2019-03-14,condition,L02.9,ICD10,Abscess,\n"
        "P1,2023-01-20,condition,L73.2,ICD10,HS,\n",
        encoding="utf-8",
    )
    fhir_path = tmp_path / "bundle.json"
    fhir_path.write_text(json.dumps({
        "resourceType": "Bundle", "type": "collection", "entry": [
            {"resource": {"resourceType": "Condition",
                          "subject": {"reference": "Patient/P1"},
                          "onsetDateTime": "2019-03-14",
                          "code": {"coding": [{
                              "code": "L02.9",
                              "system": "http://hl7.org/fhir/sid/icd-10"}]}}},
            {"resource": {"resourceType": "Condition",
                          "subject": {"reference": "Patient/P1"},
                          "onsetDateTime": "2023-01-20",
                          "code": {"coding": [{
                              "code": "L73.2",
                              "system": "http://hl7.org/fhir/sid/icd-10"}]}}},
        ]}), encoding="utf-8")
    omop_dir = tmp_path / "omop"
    omop_dir.mkdir()
    (omop_dir / "CONDITION_OCCURRENCE.csv").write_text(
        "person_id,condition_concept_id,condition_start_date,condition_source_value\n"
        "P1,137809,2019-03-14,L02.9\n"
        "P1,137810,2023-01-20,L73.2\n",
        encoding="utf-8",
    )
    summaries = []
    for events in (load_csv(csv_path), load_bundle(fhir_path)[0],
                   load_omop(omop_dir)[0]):
        summaries.append(
            phenotypes.summarize_cohort(list(build_timelines(events).values())))
    assert summaries[0] == summaries[1] == summaries[2]
    assert summaries[0]["n_hs_cases"] == 1
    assert summaries[0]["mean_diagnostic_delay_days"] == 1408.0


def test_synthetic_strict_cases_nonzero_majority():
    events = generate_cohort(n_patients=200, seed=99)
    timelines = list(build_timelines(events).values())
    summary = phenotypes.summarize_cohort(timelines)
    assert summary["n_hs_cases"] == 200
    assert 100 < summary["n_hs_cases_strict"] < 200
