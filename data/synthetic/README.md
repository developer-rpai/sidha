# Synthetic fixtures

Committed fixtures for tests and demos. Synthetic data only — no real
patient data. The loaders below turn these files into `ClinicalEvent`
objects (`patient_id`, `event_date`, `event_type`, `code`, `code_system`,
`display`, `value`); this page lists what each file actually fills.

## `ehr_sample.csv`

Flat CSV read by `load_csv`
([`sidha/ehr/csv_loader.py`](../../sidha/ehr/csv_loader.py)).

Header:

```text
patient_id,event_date,event_type,code,code_system,display,value
```

Each row fills every `ClinicalEvent` field from the column of the same
name: `patient_id`, `event_date`, `event_type`, `code`, `code_system`,
`display`, and `value`. The committed rows use the `condition`,
`medication`, and `observation` event types; `value` is only populated on
the observation row.

## `fhir_bundle_sample.json`

FHIR R4 `Bundle` (`type: collection`) read by `load_bundle`
([`sidha/ehr/fhir.py`](../../sidha/ehr/fhir.py)). Its `entry[].resource`
items use these `resourceType` values: `Condition`, `MedicationStatement`,
and `Observation`.

For each loaded resource:

- `subject.reference` (for example `Patient/P001`) fills `patient_id`
  (the part after `Patient/`).
- `resourceType` fills `event_type`: `Condition` → `condition`,
  `MedicationStatement` → `medication`, `Observation` → `observation`.
- `onsetDateTime` (`Condition`) or `effectiveDateTime`
  (`MedicationStatement`, `Observation`) fills `event_date`.
- `code.coding[0].code`, `code.coding[0].system`, and
  `code.coding[0].display` fill `code`, `code_system`, and `display`.
- `valueString` on the `Observation` fills `value`; the other resources
  leave `value` empty.

One committed `Condition` has no `onsetDateTime` or `recordedDate`, so
`load_bundle` skips it and counts it under `skipped` in its report. The
`MedicationStatement` also carries an empty `medicationCodeableConcept`,
which the loader does not read; its code comes from `code.coding` as above.

## `omop_sample/`

OMOP CDM table extracts read by `load_omop`
([`sidha/ehr/omop.py`](../../sidha/ehr/omop.py)), which takes the
directory. Only two tables are committed; the other supported tables
(`PROCEDURE_OCCURRENCE`, `OBSERVATION`, `MEASUREMENT`) are absent and are
reported under `tables_absent`. Neither file fills `value`.

### `omop_sample/CONDITION_OCCURRENCE.csv`

Header:

```text
person_id,condition_concept_id,condition_start_date,condition_source_value
```

- `person_id` fills `patient_id`; `condition_start_date` fills
  `event_date`; the table name fills `event_type` (`condition`).
- `condition_source_value` holds ICD-10 codes in this fixture, so it fills
  `code` with `code_system` set to `ICD10`.
- `condition_concept_id` and `condition_source_value` are preserved in
  `display` as a source note.

### `omop_sample/DRUG_EXPOSURE.csv`

Header:

```text
person_id,drug_concept_id,drug_exposure_start_date,drug_source_value
```

- `person_id` fills `patient_id`; `drug_exposure_start_date` fills
  `event_date`; the table name fills `event_type` (`medication`).
- `drug_concept_id` fills `code` with `code_system` set to `OMOP`.
- `drug_source_value` fills `display`, with the concept ID and source
  value also preserved there as a source note.

## `hs_cases.json`

Top-level `note` plus a `cases` list; each case has `id`,
`patient_language`, and `expected_codes`. None of `load_csv`, `load_omop`,
or `load_bundle` reads this file, so it fills no `ClinicalEvent` fields.
