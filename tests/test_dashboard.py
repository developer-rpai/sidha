"""Tests for the Mission Control dashboard (sidha.reporting.dashboard)."""

from sidha.datasets import generate_cohort
from sidha.ehr import build_timelines
from sidha.reporting.dashboard import render_dashboard, write_dashboard
from sidha.reporting.summary import build_run_summary, data_quality


def _timelines(n=30, seed=11):
    return list(
        build_timelines(generate_cohort(n_patients=n, seed=seed)).values()
    )


def test_dashboard_is_self_contained_html():
    summary = build_run_summary(_timelines(), seed=11)
    page = render_dashboard(summary)
    assert page.startswith("<!DOCTYPE html>")
    assert "<style>" in page
    # No external assets: nothing to fetch when the file is opened alone.
    assert "src=" not in page
    assert "href=" not in page
    assert "http://" not in page
    assert "https://" not in page


def test_dashboard_sections_present():
    page = render_dashboard(build_run_summary(_timelines(), seed=11))
    for heading in (
        "Mission Control dashboard",
        "Cohort reconciliation",
        "Diagnostic delay distribution",
        "Misdiagnosis patterns",
        "Screener score summary",
        "Data-quality checks",
        "Differential sample",
    ):
        assert heading in page


def test_dashboard_reconciles_counts():
    timelines = _timelines(n=30)
    summary = build_run_summary(timelines, seed=11)
    page = render_dashboard(summary)
    assert summary["cohort"]["n_patients"] == 30
    assert summary["misdiagnosis"]["n_cases"] == 30
    assert "30" in page


def test_write_dashboard_creates_file(tmp_path):
    out = write_dashboard(
        _timelines(), tmp_path / "nested" / "dash.html", seed=11
    )
    assert out.exists()
    assert "SIDHA" in out.read_text(encoding="utf-8")


def test_data_quality_checks():
    timelines = _timelines(n=20)
    quality = data_quality(timelines)
    assert quality["n_patients"] == 20
    assert quality["n_events"] == sum(len(t.events) for t in timelines)
    assert quality["patients_with_no_events"] == 0
    assert quality["missing_code"] == 0
    assert quality["date_min"] <= quality["date_max"]
    assert 0.0 <= quality["icd10_code_coverage"] <= 1.0
    assert quality["event_types"]["condition"] > 0
    assert quality["code_systems"]["ICD10"] > 0


def test_empty_cohort_dashboard_still_renders():
    page = render_dashboard(build_run_summary([], seed=1))
    assert "Mission Control" in page
    assert "n/a" in page
