"""Tests for copy-paste citations and summary branching."""

from sidha import __version__
from sidha.catalog import get
from sidha.citations import (
    citation_bundle,
    entry_citation_bibtex,
    entry_citation_text,
    package_citation_bibtex,
    package_citation_text,
)
from sidha.datasets import generate_cohort
from sidha.ehr import build_timelines
from sidha.reporting.summary import (
    branch_summary,
    build_run_summary,
    summary_to_html_snippet,
    summary_to_markdown,
    summary_to_text,
)


def _summary():
    timelines = list(
        build_timelines(generate_cohort(n_patients=25, seed=5)).values()
    )
    return build_run_summary(
        timelines, seed=5, parameters={"n_patients": 25}
    )


def test_package_citation_text():
    text = package_citation_text()
    assert "Rakesh Pai" in text
    assert "SIDHA" in text
    assert __version__ in text
    assert "10.5281/zenodo.23327684" in text


def test_package_citation_bibtex():
    bibtex = package_citation_bibtex()
    assert bibtex.startswith("@software{pai_sidha,")
    assert f"version = {{{__version__}}}" in bibtex
    assert bibtex.rstrip().endswith("}")


def test_entry_citations():
    entry = get("hs-case-standard")
    assert entry is not None
    assert entry_citation_text(entry) == entry.citation
    bibtex = entry_citation_bibtex(entry)
    assert bibtex.startswith("@misc{sidha_hs_case_standard,")
    assert entry.name in bibtex


def test_citation_bundle_package_and_entry():
    bundle = citation_bundle()
    assert set(bundle) == {"text", "bibtex"}
    entry = get("hurley-staging")
    entry_bundle = citation_bundle(entry)
    assert entry.citation in entry_bundle["text"]
    assert package_citation_text() in entry_bundle["text"]


def test_run_summary_shape():
    summary = _summary()
    assert summary["package_version"] == __version__
    assert summary["seed"] == 5
    assert summary["cohort"]["n_patients"] == 25
    assert summary["cohort"]["n_hs_cases"] == 25
    assert summary["diagnostic_delay_days"]["n"] > 0
    assert summary["screener"]["n_scored"] == 25
    assert summary["data_quality"]["n_events"] > 0
    assert summary["differential_sample"]


def test_summary_branches_agree():
    summary = _summary()
    branched = branch_summary(summary)
    assert set(branched) == {"markdown", "html", "text"}
    for rendered in branched.values():
        assert "25" in rendered
        assert __version__ in rendered
    assert branched["markdown"] == summary_to_markdown(summary)
    assert branched["html"] == summary_to_html_snippet(summary)
    assert branched["text"] == summary_to_text(summary)
    assert branched["markdown"].startswith("# SIDHA research run summary")
    assert "<table>" in branched["html"]
