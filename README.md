# SIDHA: Open Data Infrastructure for Inflammatory Disease Research

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/developer-rpai/sidha/blob/main/notebooks/quickstart.ipynb)

Open data infrastructure for inflammatory disease research. SIDHA turns
**episodic clinical records** and **public social-listening data** into
continuous, research-ready intelligence.

> "Your work is quite impressive and the sidha ehr package is particularly good."
> Mike Hogarth, MD, FACP, FACMI, Professor, Division of Biomedical Informatics and Genomic Medicine (BIGM), Department of Medicine, University of California San Diego

Try it in 30 seconds, synthetic data only, no setup beyond install:

```bash
pip install sidha
sidha demo --patients 200 --seed 99
```

Expected output, seed 99, 200 synthetic patients:

```text
SIDHA research run summary

Package: sidha 0.2.1
Source: synthetic
Seed: 99
Patients: 200
Cases (standard): 200
Cases (strict): 154
Phenotype version: 2026.09.1
Mean diagnostic delay (days): 1428.3
Median diagnostic delay (days): 1378
Events: 2646
```

Strict cases are lower than standard cases by design: the strict rule needs
two diagnosis events at least 30 days apart, and the synthetic generator
emits a confirmatory diagnosis event for about 75 percent of patients.


![SIDHA demo: a synthetic cohort run with sidha demo, the research catalog, the dashboard, and a hashed proof packet](assets/demo.gif)

The demo runs the CLI on a synthetic cohort: `sidha demo`, `sidha catalog`, `sidha dashboard`, and `sidha packet`. Try the Python quickstart in the browser with the [quickstart notebook](notebooks/quickstart.ipynb).

## Build your own connector

Have data in a different column layout? Start from [templates/custom_connector_template.py](templates/custom_connector_template.py). It maps a synthetic export onto the SIDHA CSV schema, then loads and summarizes it. [CONTRIBUTING.md](CONTRIBUTING.md) walks through a fork, the tests, and a pull request in under 15 minutes.

## Why this exists

Many inflammatory conditions carry long diagnostic delays, patients
routinely wait years between first symptoms and a correct diagnosis,
cycling through symptom and related-condition codes along the way. Meanwhile, rich signals about early
symptoms, flare patterns, and treatment experience sit scattered across
clinical records, registries, and public patient discussions, in formats no
researcher can query together.

SIDHA is a data architecture for closing that gap: ingest heterogeneous
data from CSV, FHIR R4, and OMOP CDM extracts, normalize coding system
identity so phenotypes match across formats, quantify diagnostic delay,
score early-detection risk from EHR patterns, and evaluate analytic
approaches reproducibly. Patient-language taxonomy mapping and OMOP and
FHIR exporters are roadmap items, not shipped yet.

There is currently **no actively maintained open-source project focused on inflammatory disease data infrastructure**.
SIDHA aims to be that shared foundation.

## What you can do with it today

- **Load records** from flat CSVs, FHIR R4 Bundles, or OMOP CDM extracts
  (`sidha.ehr`).
- **Phenotype cohorts** with versioned, citable inflammatory disease case
  definitions, comorbidity profiles, staging helpers, and generic Likert
  instrument scoring arithmetic (`sidha.clinical`). Instrument item
  definitions must be verified against the published instruments.
- **Measure diagnostic delay** from first suggestive code to confirmed
  diagnosis, and generate cohort-level **misdiagnosis-pattern reports**
  (`sidha.clinical`, `sidha.diagnostics`).
- **Screen for pre-diagnosis risk** with `EarlyDetectionScreener`, a
  transparent logistic-style scorer over documented EHR features, with
  reference weights for exploration and a `fit()` method to calibrate on
  your own labeled cohort (`sidha.diagnostics`).
- **Rank differential diagnoses** with an evidence-accumulating, fully
  explainable baseline (`sidha.diagnostics`).
- **Work on synthetic data**, a seeded synthetic inflammatory disease cohort generator means
  every tutorial, test, and demo runs with zero PHI (`sidha.datasets`).
- **Roadmap, not shipped yet:** OMOP CDM and FHIR R4 exporters
  (`sidha.normalize`), patient-language taxonomy mapper (`sidha.taxonomy`),
  LLM-as-judge harness (`sidha.judge`), and golden-set evaluation
  (`sidha.eval`) are documented placeholders, not implemented features.
- **Run everything from the command line** with the `sidha` console script:
  `demo`, `dashboard`, `packet`, `catalog`, and `cite` (`sidha.cli`).
- **Search the research registry** of inflammatory disease case definitions, instruments, and
  datasets, each with a version and a copy-paste citation (`sidha.catalog`).
- **Cite correctly in one step**: BibTeX and plain-text citations for the
  package and for every registry entry (`sidha.citations`).
- **Publish a Mission Control dashboard**: one self-contained HTML report
  reconciling cohort counts, diagnostic-delay distribution, misdiagnosis
  patterns, screener scores, and data-quality checks (`sidha.reporting`).
- **Export a proof packet**: a dated run directory with JSON, Markdown, and
  plain-text summaries, the dashboard, and a SHA-256 manifest, so a run is
  reproducible and citable (`sidha.reporting`).

## Quickstart

```bash
pip install sidha
sidha demo               # end-to-end synthetic run, printed summary
sidha cite               # copy-paste citation, plain text and BibTeX
sidha catalog hurley     # search the research registry
sidha dashboard          # writes sidha-dashboard.html
sidha packet             # writes a dated proof packet with hashes
python -c "import sidha; print(sidha.__version__)"
```

Every command accepts `--patients` and `--seed` where a cohort is
generated, for example `sidha demo --patients 500 --seed 42`. The same
seed always regenerates the same synthetic cohort, so demo numbers are
reproducible.

End-to-end on synthetic data, no PHI, no setup:

```python
from sidha.datasets import generate_cohort
from sidha.ehr import build_timelines
from sidha.clinical import summarize_cohort
from sidha.diagnostics import (
    EarlyDetectionScreener, evaluate, misdiagnosis_report, rank_differentials,
)

# 1. Synthetic cohort (deterministic) -> patient timelines
events = generate_cohort(n_patients=200, seed=99)
timelines = list(build_timelines(events).values())

# 2. Cohort summary: case counts + mean diagnostic delay
print(summarize_cohort(timelines))

# 3. What gets misdiagnosed, and how long does it take?
print(misdiagnosis_report(timelines)["median_delay_days_overall"])

# 4. Early-detection screening on one patient
screener = EarlyDetectionScreener()          # reference weights
print(f"risk score: {screener.score(timelines[0]):.3f}")
print(screener.feature_contributions(timelines[0])[:3])  # why

# 5. Differential ranking with evidence reasons
for cand in rank_differentials(timelines[0])[:3]:
    print(f"{cand.name}: {cand.score:.1f}, {cand.supporting[0] if cand.supporting else 'no evidence'}")
```

Bring your own records:

```python
from sidha.ehr import load_csv, load_bundle, load_omop

events = load_csv("records.csv")             # documented schema, see module docs
events, report = load_bundle("bundle.json")  # FHIR R4
events, report = load_omop("omop_tables/")   # OMOP CDM v5.x CSVs
```

Calibrate the screener on your own labeled cohort:

```python
screener = EarlyDetectionScreener().fit(timelines, labels)  # 1 = case
print(evaluate(screener, timelines, labels))
```

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌───────────────────┐
│   ingest    │────▶│   clinical   │────▶│    diagnostics    │
│ public      │     │ ICD-10/11,   │     │ screener,         │
│ social +    │     │ SNOMED,      │     │ differential      │
│ episodic    │     │ phenotypes,  │     │ ranking,          │
│ records     │     │ instruments  │     │ misdiagnosis      │
└─────────────┘     └──────────────┘     └────────┬──────────┘
                                                  │
                                                  ▼
┌─────────────┐     ┌──────────────┐     ┌───────────────────┐
│    eval     │◀────│    judge     │◀────│    normalize      │
│ metrics +   │     │ LLM-as-judge │     │ OMOP CDM +        │
│ synthetic   │     │ differential-│     │ FHIR R4 output    │
│ golden sets │     │ dx harness   │     │                   │
└─────────────┘     └──────────────┘     └───────────────────┘
```

Roadmap layers marked with an asterisk in the diagram are documented
placeholders, not shipped code. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full design and
[docs/BIG-PACKAGE-PLAN.md](docs/BIG-PACKAGE-PLAN.md) for the v1.0 build plan.

## Repository layout

```
sidha/
├── sidha/               # Python package (stdlib-only core)
│   ├── ingest/          # public social-listening collectors + record loaders
│   ├── ehr/             # EHR loaders: flat CSV, FHIR R4 bundles, OMOP CDM
│   ├── clinical/        # ICD-10/ICD-11/SNOMED crosswalks, computable
│   │                    # phenotypes, diagnostic-delay analytics, instruments
│   ├── diagnostics/     # early-detection screener, differential ranking,
│   │                    # misdiagnosis reports
│   ├── datasets/        # dataset catalog + synthetic cohort generator
│   ├── catalog.py       # searchable registry: case definitions,
│   │                    # instruments, datasets, with citations
│   ├── citations.py     # BibTeX + plain-text citations
│   ├── reporting/       # run summaries, Mission Control dashboard,
│   │                    # hashed proof packets
│   ├── cli.py           # `sidha` console script
│   ├── taxonomy/        # roadmap: patient-language taxonomy mapper
│   ├── normalize/       # roadmap: OMOP CDM + FHIR R4 exporters
│   ├── judge/           # roadmap: LLM-as-judge eval harness
│   └── eval/            # roadmap: metrics + synthetic golden test sets
├── notebooks/           # exploratory analyses
├── data/                # synthetic/sample data ONLY (never real data)
├── docs/                # architecture + roadmap + big-package plan
└── tests/               # 101 tests, all on synthetic data
```

## Roadmap

- **Phase 1 (done):** `ehr` + `clinical` core, timelines, loaders, crosswalks,
  versioned phenotypes, diagnostic-delay analytics, instruments, synthetic
  cohort generator.
- **Phase 2 (done):** `diagnostics`, early-detection screener, differential
  ranking, misdiagnosis reports.
- **Phase 3:** public dataset loaders (GEO transcriptomics), dataset catalog
  expansion.
- **Phase 4:** `sensors` + `nlp` + `viz` + `privacy`, full sensor-to-insight
  pipeline.
- **Phase 5 (in progress):** PyPI release (0.1.0 published; 0.2.0 adds the
  CLI, registry catalog, citations, dashboard, and proof packets), docs
  site, v1.0 tag, Zenodo DOI.

The detailed checklist lives in [docs/ROADMAP.md](docs/ROADMAP.md).
`good-first-issue` labels mark bite-size entry points for outside contributors.

## Contributing

Contributions are welcome, code, documentation, dataset ideas, and evaluation
design. See [CONTRIBUTING.md](CONTRIBUTING.md). Ground rules: public/synthetic
data only, no medical-advice framing, standards (OMOP/FHIR) first.

## Citation

If you use SIDHA in research, please cite it (see [CITATION.cff](CITATION.cff)).
Run `sidha cite` for copy-paste plain-text and BibTeX citations, or
`sidha cite <slug>` to cite a specific registry entry such as a case
definition or instrument.

## License

Apache-2.0, see [LICENSE](LICENSE).

## Disclaimer

SIDHA is a **research reference implementation**, not a medical device and not
medical advice. The early-detection screener's reference weights are
illustrative defaults, not fitted on real patient data, calibrate on your own
labeled cohort before any research use. This repository contains **no real
patient data**, only synthetic or sample data. Any clinical application
requires appropriate validation, oversight, and data-use agreements.
