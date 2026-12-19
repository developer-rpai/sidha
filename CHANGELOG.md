# Changelog

All notable changes to SIDHA are recorded here. Versions follow semantic
versioning; phenotype definitions carry their own version
(`PHENOTYPE_VERSION`) so published analyses stay reproducible.

## 0.2.1 (2026-12-19)

Metadata release. Generic inflammatory disease framing in the README,
package description, keywords, citation file, notebook, and CLI help.
No API changes.

## 0.2.0 (2026-12-14)

Research tooling release. No breaking API changes; no new runtime
dependencies (standard library only).

- Command-line interface: new `sidha` console script with `demo`,
  `dashboard`, `packet`, `catalog`, and `cite` subcommands
  (`sidha.cli`, argparse only).
- Proof packet export (`sidha.reporting.proof_packet`): a dated run
  directory with `summary.json`, `summary.md`, `summary.txt`,
  `dashboard.html`, and a `manifest.json` carrying package version,
  seed, parameters, cohort counts, the package citation, and SHA-256
  hashes of every artifact; `verify_packet` checks a packet against
  its manifest.
- Mission Control dashboard (`sidha.reporting.dashboard`): one
  self-contained HTML report (inline CSS, no external assets)
  reconciling cohort counts, diagnostic-delay distribution,
  misdiagnosis patterns, screener score summary, and data-quality
  checks computed from the timelines.
- Registry catalog (`sidha.catalog`): searchable in-code registry of HS
  case definitions, instruments, and datasets already in the package,
  each with name, version, description, citation text, and tags;
  search by keyword, tag, or kind.
- Citations and summary branching (`sidha.citations`,
  `sidha.reporting.summary`): BibTeX and plain-text citations for the
  package and for registry entries, plus one run summary dict branched
  into Markdown, HTML snippet, and plain text so every format agrees.
- Tests: 39 new tests covering the CLI, catalog, citations, dashboard,
  and proof packet (91 total, all on synthetic data).

## 0.1.0 (2026-09-12)

First PyPI release.

- EHR ingestion: flat CSV, FHIR R4 Bundle, and OMOP CDM loaders into a
  common clinical event model (`sidha.ehr`).
- Clinical layer: ICD-10/ICD-11/SNOMED crosswalks, versioned HS case
  definitions, diagnostic-delay analytics, comorbidity profiles, Hurley
  staging, and Likert instrument scoring (`sidha.clinical`).
- Diagnostics: transparent early-detection screener with reference
  weights and `fit()` calibration, evidence-accumulating differential
  ranking, and cohort misdiagnosis-pattern reports
  (`sidha.diagnostics`).
- Datasets: seeded synthetic HS cohort generator and a catalog of known
  HS data sources (`sidha.datasets`).
