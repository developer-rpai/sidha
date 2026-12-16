"""One research run summary, branched into every format.

:func:`build_run_summary` computes a single source dict for a cohort run:
cohort counts, diagnostic-delay distribution, misdiagnosis patterns,
screener score summary, differential sample, and data-quality checks.
The renderers branch that one dict into Markdown, an HTML snippet, and
plain text, so every format always agrees with the others. The
dashboard and proof packet modules consume the same dict.
"""

from __future__ import annotations

import html
from collections import Counter
from statistics import mean, median

from .. import __version__
from ..clinical import codes as code_groups
from ..clinical.icd10 import describe as describe_icd10
from ..clinical.phenotypes import diagnostic_delay_days, summarize_cohort
from ..diagnostics.differential import rank_differentials
from ..diagnostics.misdiagnosis import misdiagnosis_report
from ..diagnostics.screener import EarlyDetectionScreener
from ..ehr.events import PatientTimeline


def _percentile(sorted_values: list[float], pct: float) -> float | None:
    if not sorted_values:
        return None
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    rank = pct / 100.0 * (len(sorted_values) - 1)
    low = int(rank)
    high = min(low + 1, len(sorted_values) - 1)
    frac = rank - low
    return round(
        sorted_values[low] * (1 - frac) + sorted_values[high] * frac, 1
    )


def _distribution(values: list[float]) -> dict:
    ordered = sorted(values)
    return {
        "n": len(ordered),
        "min": ordered[0] if ordered else None,
        "p25": _percentile(ordered, 25),
        "median": round(median(ordered), 1) if ordered else None,
        "mean": round(mean(ordered), 1) if ordered else None,
        "p75": _percentile(ordered, 75),
        "max": ordered[-1] if ordered else None,
    }


def delay_distribution(timelines: list[PatientTimeline]) -> dict:
    """Diagnostic-delay distribution across cases with prior codes."""
    delays = [
        d
        for t in timelines
        if (d := diagnostic_delay_days(t)) is not None and d > 0
    ]
    buckets = {
        "under_1_year": sum(1 for d in delays if d < 365),
        "1_to_3_years": sum(1 for d in delays if 365 <= d < 365 * 3),
        "3_to_5_years": sum(1 for d in delays if 365 * 3 <= d < 365 * 5),
        "5_plus_years": sum(1 for d in delays if d >= 365 * 5),
    }
    summary = _distribution([float(d) for d in delays])
    summary["buckets"] = buckets
    summary["median_years"] = (
        round(summary["median"] / 365.25, 2)
        if summary["median"] is not None
        else None
    )
    return summary


def screener_summary(timelines: list[PatientTimeline]) -> dict:
    """Early-detection screener score summary over the cohort."""
    if not timelines:
        return {
            "n_scored": 0,
            "threshold": 0.5,
            "n_at_or_above_threshold": 0,
            "share_at_or_above_threshold": None,
            "distribution": _distribution([]),
            "note": "Reference weights; not fitted on real patient data.",
        }
    screener = EarlyDetectionScreener()
    scores = screener.score_batch(timelines)
    above = sum(1 for s in scores if s >= screener.threshold)
    return {
        "n_scored": len(scores),
        "threshold": screener.threshold,
        "n_at_or_above_threshold": above,
        "share_at_or_above_threshold": round(above / len(scores), 3),
        "distribution": _distribution([round(s, 4) for s in scores]),
        "note": "Reference weights; not fitted on real patient data.",
    }


def data_quality(timelines: list[PatientTimeline]) -> dict:
    """Data-quality checks computed from the timelines themselves.

    Counts missing fields, event-type and code-system mix, patients with
    no condition events, the observed date range, and code coverage: the
    share of ICD-10 condition events whose code SIDHA can describe or
    place in a tracked condition group.
    """
    events = [e for t in timelines for e in t.events]
    tracked: set[str] = set()
    for group in code_groups.CONDITION_GROUPS.values():
        tracked |= group
    icd10_conditions = [
        e for e in events
        if e.event_type == "condition" and e.code_system == "ICD10"
    ]
    covered = sum(
        1 for e in icd10_conditions
        if e.code in tracked or describe_icd10(e.code) is not None
    )
    dates = [e.event_date for e in events]
    return {
        "n_patients": len(timelines),
        "n_events": len(events),
        "events_per_patient": (
            round(len(events) / len(timelines), 2) if timelines else None
        ),
        "patients_with_no_events": sum(1 for t in timelines if not t.events),
        "patients_with_no_conditions": sum(
            1 for t in timelines if not t.of_type("condition")
        ),
        "missing_display": sum(1 for e in events if not e.display),
        "missing_value": sum(1 for e in events if not e.value),
        "missing_code": sum(1 for e in events if not e.code),
        "event_types": dict(sorted(Counter(
            e.event_type for e in events).items())),
        "code_systems": dict(sorted(Counter(
            e.code_system for e in events).items())),
        "date_min": min(dates).isoformat() if dates else None,
        "date_max": max(dates).isoformat() if dates else None,
        "icd10_condition_events": len(icd10_conditions),
        "icd10_code_coverage": (
            round(covered / len(icd10_conditions), 3)
            if icd10_conditions
            else None
        ),
    }


def differential_sample(timelines: list[PatientTimeline],
                        limit: int = 3) -> list[dict]:
    """Top differentials for the first timeline, as plain dicts."""
    if not timelines:
        return []
    return [
        {
            "name": cand.name,
            "code": cand.code,
            "code_system": cand.code_system,
            "score": cand.score,
            "supporting": list(cand.supporting),
            "refuting": list(cand.refuting),
        }
        for cand in rank_differentials(timelines[0])[:limit]
    ]


def build_run_summary(
    timelines: list[PatientTimeline],
    *,
    seed: int | None = None,
    parameters: dict | None = None,
    source: str = "synthetic",
) -> dict:
    """Compute the single source dict for one research run."""
    return {
        "package": "sidha",
        "package_version": __version__,
        "source": source,
        "seed": seed,
        "parameters": dict(parameters or {}),
        "cohort": summarize_cohort(timelines),
        "diagnostic_delay_days": delay_distribution(timelines),
        "misdiagnosis": misdiagnosis_report(timelines),
        "screener": screener_summary(timelines),
        "data_quality": data_quality(timelines),
        "differential_sample": differential_sample(timelines),
    }


def _fmt(value) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, float):
        return f"{value:g}"
    return str(value)


def _headline_rows(summary: dict) -> list[tuple[str, str]]:
    cohort = summary["cohort"]
    delay = summary["diagnostic_delay_days"]
    screener = summary["screener"]
    quality = summary["data_quality"]
    return [
        ("Package", f"sidha {summary['package_version']}"),
        ("Source", str(summary["source"])),
        ("Seed", _fmt(summary["seed"])),
        ("Patients", _fmt(cohort["n_patients"])),
        ("HS cases (standard)", _fmt(cohort["n_hs_cases"])),
        ("HS cases (strict)", _fmt(cohort["n_hs_cases_strict"])),
        ("Phenotype version", str(cohort["phenotype_version"])),
        ("Mean diagnostic delay (days)",
         _fmt(cohort["mean_diagnostic_delay_days"])),
        ("Median diagnostic delay (days)", _fmt(delay["median"])),
        ("Median diagnostic delay (years)", _fmt(delay["median_years"])),
        ("Screener scored", _fmt(screener["n_scored"])),
        ("Screener at or above threshold",
         _fmt(screener["n_at_or_above_threshold"])),
        ("Events", _fmt(quality["n_events"])),
        ("ICD-10 code coverage", _fmt(quality["icd10_code_coverage"])),
    ]


def summary_to_text(summary: dict) -> str:
    """Branch the run summary into plain text."""
    lines = ["SIDHA research run summary", ""]
    for label, value in _headline_rows(summary):
        lines.append(f"{label}: {value}")
    codes = summary["misdiagnosis"]["codes"]
    if codes:
        lines += ["", "Most common pre-diagnosis codes:"]
        for code, row in list(codes.items())[:5]:
            lines.append(
                f"  {code}: {row['patients']} patients "
                f"(share {row['share']}), median delay "
                f"{_fmt(row['median_delay_days'])} days"
            )
    if summary["differential_sample"]:
        lines += ["", "Differential sample (first patient):"]
        for cand in summary["differential_sample"]:
            reason = cand["supporting"][0] if cand["supporting"] else "no evidence"
            lines.append(f"  {cand['name']}: {cand['score']:.1f}, {reason}")
    lines += [
        "",
        "Research reference implementation; not medical advice. "
        "Screener reference weights are illustrative defaults.",
    ]
    return "\n".join(lines) + "\n"


def summary_to_markdown(summary: dict) -> str:
    """Branch the run summary into Markdown."""
    lines = ["# SIDHA research run summary", ""]
    lines += ["| Measure | Value |", "| --- | --- |"]
    for label, value in _headline_rows(summary):
        lines.append(f"| {label} | {value} |")
    codes = summary["misdiagnosis"]["codes"]
    if codes:
        lines += [
            "",
            "## Most common pre-diagnosis codes",
            "",
            "| Code | Patients | Share | Median delay (days) |",
            "| --- | --- | --- | --- |",
        ]
        for code, row in list(codes.items())[:10]:
            lines.append(
                f"| {code} | {row['patients']} | {row['share']} | "
                f"{_fmt(row['median_delay_days'])} |"
            )
    if summary["differential_sample"]:
        lines += ["", "## Differential sample (first patient)", ""]
        for cand in summary["differential_sample"]:
            reason = cand["supporting"][0] if cand["supporting"] else "no evidence"
            lines.append(
                f"- **{cand['name']}**: {cand['score']:.1f}, {reason}"
            )
    lines += [
        "",
        "Research reference implementation; not medical advice. "
        "Screener reference weights are illustrative defaults.",
        "",
    ]
    return "\n".join(lines)


def summary_to_html_snippet(summary: dict) -> str:
    """Branch the run summary into a self-contained HTML snippet."""
    rows = "\n".join(
        f"<tr><th>{html.escape(label)}</th>"
        f"<td>{html.escape(value)}</td></tr>"
        for label, value in _headline_rows(summary)
    )
    return (
        '<section class="sidha-run-summary">\n'
        "<h2>SIDHA research run summary</h2>\n"
        f"<table>\n{rows}\n</table>\n"
        "<p>Research reference implementation; not medical advice.</p>\n"
        "</section>\n"
    )


def branch_summary(summary: dict) -> dict[str, str]:
    """Return Markdown, HTML snippet, and plain text from one dict."""
    return {
        "markdown": summary_to_markdown(summary),
        "html": summary_to_html_snippet(summary),
        "text": summary_to_text(summary),
    }


__all__ = [
    "branch_summary",
    "build_run_summary",
    "data_quality",
    "delay_distribution",
    "differential_sample",
    "screener_summary",
    "summary_to_html_snippet",
    "summary_to_markdown",
    "summary_to_text",
]
