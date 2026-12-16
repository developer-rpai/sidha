"""Mission Control dashboard: one self-contained HTML report.

Renders a cohort run as a single HTML file with inline CSS and no
external assets, so it can be emailed, archived, or attached to a
manuscript supplement and still open anywhere. Sections reconcile the
headline cohort counts, diagnostic-delay distribution, misdiagnosis
patterns, screener score summary, and data-quality checks, all computed
from the timelines through :mod:`sidha.reporting.summary`.
"""

from __future__ import annotations

import html
from pathlib import Path

from ..ehr.events import PatientTimeline
from .summary import build_run_summary

_CSS = """
body { font-family: -apple-system, "Segoe UI", Roboto, Helvetica, Arial,
  sans-serif; margin: 2rem auto; max-width: 880px; padding: 0 1rem;
  color: #1a1a2e; background: #fafafa; }
h1 { font-size: 1.5rem; margin-bottom: 0.25rem; }
h2 { font-size: 1.1rem; margin-top: 2rem; border-bottom: 2px solid #2b6cb0;
  padding-bottom: 0.3rem; }
.sub { color: #555; margin-top: 0; }
.cards { display: flex; flex-wrap: wrap; gap: 0.75rem; margin: 1rem 0; }
.card { background: #fff; border: 1px solid #ddd; border-radius: 8px;
  padding: 0.75rem 1rem; min-width: 140px; flex: 1; }
.card .value { font-size: 1.4rem; font-weight: 700; color: #2b6cb0; }
.card .label { font-size: 0.8rem; color: #555; }
table { border-collapse: collapse; width: 100%; background: #fff; }
th, td { border: 1px solid #ddd; padding: 0.4rem 0.6rem; text-align: left;
  font-size: 0.92rem; }
th { background: #ebf4fa; }
.bar-row { display: flex; align-items: center; gap: 0.5rem; margin: 0.3rem 0;
  font-size: 0.92rem; }
.bar-label { width: 170px; }
.bar-track { flex: 1; background: #e2e8f0; border-radius: 4px; height: 14px; }
.bar-fill { background: #2b6cb0; border-radius: 4px; height: 14px; }
.note { color: #555; font-size: 0.85rem; margin-top: 2rem; }
"""


def _fmt(value) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, float):
        return f"{value:g}"
    return str(value)


def _esc(value) -> str:
    return html.escape(_fmt(value))


def _cards(summary: dict) -> str:
    cohort = summary["cohort"]
    delay = summary["diagnostic_delay_days"]
    screener = summary["screener"]
    cards = [
        ("Patients", cohort["n_patients"]),
        ("HS cases (standard)", cohort["n_hs_cases"]),
        ("HS cases (strict)", cohort["n_hs_cases_strict"]),
        ("Median delay (years)", delay["median_years"]),
        ("Screener at or above 0.5",
         screener["n_at_or_above_threshold"]),
        ("Events", summary["data_quality"]["n_events"]),
    ]
    inner = "\n".join(
        f'<div class="card"><div class="value">{_esc(value)}</div>'
        f'<div class="label">{html.escape(label)}</div></div>'
        for label, value in cards
    )
    return f'<div class="cards">\n{inner}\n</div>'


def _table(rows: list[tuple[str, object]]) -> str:
    inner = "\n".join(
        f"<tr><th>{html.escape(label)}</th><td>{_esc(value)}</td></tr>"
        for label, value in rows
    )
    return f"<table>\n{inner}\n</table>"


def _bars(buckets: dict, labels: dict[str, str]) -> str:
    total = sum(buckets.values()) or 1
    rows = []
    for key, label in labels.items():
        count = buckets.get(key, 0)
        pct = round(100.0 * count / total, 1)
        rows.append(
            f'<div class="bar-row"><div class="bar-label">'
            f"{html.escape(label)}</div>"
            f'<div class="bar-track"><div class="bar-fill" '
            f'style="width:{pct}%"></div></div>'
            f"<div>{count} ({pct}%)</div></div>"
        )
    return "\n".join(rows)


def render_dashboard(summary: dict) -> str:
    """Render a run summary dict as a complete HTML document."""
    cohort = summary["cohort"]
    delay = summary["diagnostic_delay_days"]
    mis = summary["misdiagnosis"]
    screener = summary["screener"]
    quality = summary["data_quality"]

    mis_rows = "\n".join(
        f"<tr><td>{html.escape(code)}</td><td>{row['patients']}</td>"
        f"<td>{row['share']}</td>"
        f"<td>{_esc(row['median_delay_days'])}</td></tr>"
        for code, row in list(mis["codes"].items())[:10]
    ) or '<tr><td colspan="4">No pre-diagnosis codes recorded.</td></tr>'

    diff_rows = "\n".join(
        f"<tr><td>{html.escape(cand['name'])}</td>"
        f"<td>{cand['score']:.1f}</td>"
        f"<td>{html.escape(cand['supporting'][0] if cand['supporting'] else 'no evidence')}</td></tr>"
        for cand in summary["differential_sample"]
    ) or '<tr><td colspan="3">No timelines to rank.</td></tr>'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SIDHA Mission Control dashboard</title>
<style>{_CSS}</style>
</head>
<body>
<h1>SIDHA Mission Control dashboard</h1>
<p class="sub">sidha {_esc(summary["package_version"])}; source
{_esc(summary["source"])}; seed {_esc(summary["seed"])}; phenotype version
{_esc(cohort["phenotype_version"])}</p>
{_cards(summary)}

<h2>Cohort reconciliation</h2>
{_table([
    ("Patients", cohort["n_patients"]),
    ("HS cases (standard)", cohort["n_hs_cases"]),
    ("HS cases (strict)", cohort["n_hs_cases_strict"]),
    ("Cases with prior suggestive codes",
     cohort["n_with_prior_suggestive_codes"]),
    ("Excluded non-cases (misdiagnosis report)", mis["n_excluded"]),
    ("Mean diagnostic delay (days)",
     cohort["mean_diagnostic_delay_days"]),
])}

<h2>Diagnostic delay distribution</h2>
{_table([
    ("Cases measured", delay["n"]),
    ("Min (days)", delay["min"]),
    ("25th percentile (days)", delay["p25"]),
    ("Median (days)", delay["median"]),
    ("Median (years)", delay["median_years"]),
    ("Mean (days)", delay["mean"]),
    ("75th percentile (days)", delay["p75"]),
    ("Max (days)", delay["max"]),
])}
{_bars(delay["buckets"], {
    "under_1_year": "Under 1 year",
    "1_to_3_years": "1 to 3 years",
    "3_to_5_years": "3 to 5 years",
    "5_plus_years": "5 or more years",
})}

<h2>Misdiagnosis patterns</h2>
<p>Median delay overall: {_esc(mis["median_delay_days_overall"])} days
across {_esc(mis["n_cases"])} cases.</p>
<table>
<tr><th>Pre-diagnosis code</th><th>Patients</th><th>Share of cases</th>
<th>Median delay (days)</th></tr>
{mis_rows}
</table>

<h2>Screener score summary</h2>
{_table([
    ("Patients scored", screener["n_scored"]),
    ("Threshold", screener["threshold"]),
    ("At or above threshold", screener["n_at_or_above_threshold"]),
    ("Share at or above threshold",
     screener["share_at_or_above_threshold"]),
    ("Median score", screener["distribution"]["median"]),
    ("Mean score", screener["distribution"]["mean"]),
    ("Min score", screener["distribution"]["min"]),
    ("Max score", screener["distribution"]["max"]),
])}
<p class="note">{html.escape(screener["note"])}</p>

<h2>Data-quality checks</h2>
{_table([
    ("Events", quality["n_events"]),
    ("Events per patient", quality["events_per_patient"]),
    ("Patients with no events", quality["patients_with_no_events"]),
    ("Patients with no conditions",
     quality["patients_with_no_conditions"]),
    ("Events missing display text", quality["missing_display"]),
    ("Events missing value", quality["missing_value"]),
    ("Events missing code", quality["missing_code"]),
    ("Date range", f"{_fmt(quality['date_min'])} to "
     f"{_fmt(quality['date_max'])}"),
    ("ICD-10 condition events", quality["icd10_condition_events"]),
    ("ICD-10 code coverage", quality["icd10_code_coverage"]),
    ("Event types", ", ".join(
        f"{k}: {v}" for k, v in quality["event_types"].items())),
    ("Code systems", ", ".join(
        f"{k}: {v}" for k, v in quality["code_systems"].items())),
])}

<h2>Differential sample (first patient)</h2>
<table>
<tr><th>Candidate</th><th>Score</th><th>Leading evidence</th></tr>
{diff_rows}
</table>

<p class="note">SIDHA is a research reference implementation, not a
medical device and not medical advice. Synthetic runs contain no real
patient data.</p>
</body>
</html>
"""


def write_dashboard(
    timelines: list[PatientTimeline],
    path: str | Path,
    *,
    seed: int | None = None,
    parameters: dict | None = None,
    source: str = "synthetic",
) -> Path:
    """Compute a run summary and write the dashboard HTML to ``path``."""
    summary = build_run_summary(
        timelines, seed=seed, parameters=parameters, source=source
    )
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_dashboard(summary), encoding="utf-8")
    return out


__all__ = ["render_dashboard", "write_dashboard"]
