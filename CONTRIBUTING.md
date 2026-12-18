# Contributing to SIDHA

Thank you for your interest in contributing. SIDHA is an open research reference implementation, and community contributions such as code, documentation, dataset curation ideas, and evaluation design are all welcome.

## Your first connector change in under 15 minutes

1. **Fork and clone** (about 2 minutes):

   ```bash
   git clone https://github.com/<your-username>/sidha.git
   cd sidha
   git remote add upstream https://github.com/developer-rpai/sidha.git
   ```

2. **Set up and run the tests** (about 3 minutes). Python 3.10 or newer.

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -e ".[dev]"
   pytest -q
   sidha demo --patients 200 --seed 99
   ```

3. **Start from the template** (about 5 minutes). Copy [templates/custom_connector_template.py](templates/custom_connector_template.py) and run it:

   ```bash
   python templates/custom_connector_template.py
   cp templates/custom_connector_template.py my_connector.py
   ```

   The template maps a synthetic export with different column names, day-first dates, and its own event-type words onto the SIDHA CSV schema (`patient_id, event_date, event_type, code, code_system, display, value`), then loads it with `load_csv` and summarizes the cohort. Change `COLUMN_MAP`, `EVENT_TYPE_MAP`, and `parse_date` for your source.

4. **Add a test and open a pull request** (about 5 minutes):

   ```bash
   git checkout -b my-connector
   pytest -q
   git commit -am "Add connector for <source>"
   git push origin my-connector
   ```

   Then open a pull request against `main` on GitHub.

Good first issues are listed under the [`good first issue`](https://github.com/developer-rpai/sidha/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) label. Comment on one to say you are working on it.

## Ground rules

- **Public data only.** Never submit real patient data, credentials, API keys, or anything covered by a data-use agreement. The `data/` directory accepts synthetic or sample data only.
- **No medical advice.** This is a research architecture, not a diagnostic tool. Frame contributions accordingly.
- **Standards first.** Prefer OMOP CDM and FHIR R4 representations; document any deviation in an Architecture Decision Record under `docs/`.

## Pull requests

- Open a pull request with a clear description of what changed and why. Small, focused PRs get reviewed fastest.
- CI must pass (install check + syntax compile + tests). Add tests where behavior is non-trivial.

## Code style

- Python 3.10+, type hints on public functions, docstrings on modules.
- Keep modules dependency-light; heavy ML dependencies belong behind optional extras.

## Questions?

Open a GitHub issue. Design discussions are welcome before code.
