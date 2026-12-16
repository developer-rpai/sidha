"""Tests for the searchable research registry (sidha.catalog)."""

from sidha.catalog import all_entries, get, kinds, search
from sidha.clinical.phenotypes import PHENOTYPE_VERSION
from sidha.datasets.catalog import SOURCES


def test_registry_covers_all_kinds():
    assert kinds() == ["case-definition", "dataset", "instrument"]
    entries = all_entries()
    assert len(entries) >= 4 + 3 + len(SOURCES)


def test_every_entry_is_citable():
    for entry in all_entries():
        assert entry.slug
        assert entry.name
        assert entry.version
        assert entry.description
        assert entry.citation
        assert entry.tags
        as_dict = entry.as_dict()
        assert as_dict["slug"] == entry.slug
        assert as_dict["tags"] == list(entry.tags)


def test_slugs_are_unique():
    slugs = [e.slug for e in all_entries()]
    assert len(slugs) == len(set(slugs))


def test_case_definitions_carry_phenotype_version():
    for entry in search(kind="case-definition"):
        assert entry.version == PHENOTYPE_VERSION


def test_search_by_keyword():
    hits = search("hurley")
    assert "hurley-staging" in [e.slug for e in hits]
    assert [e.slug for e in search("likert")] == ["likert-scale-scorer"]


def test_search_terms_must_all_match():
    hits = search("hs strict")
    assert "hs-case-strict" in [e.slug for e in hits]
    assert search("hs nonexistentterm") == []


def test_search_by_tag_and_kind():
    datasets = search(tag="dataset")
    assert datasets
    assert all(e.kind == "dataset" for e in datasets)
    instruments = search(kind="instrument")
    assert {e.slug for e in instruments} >= {
        "hurley-staging",
        "likert-scale-scorer",
        "early-detection-screener",
    }


def test_dataset_entries_mirror_dataset_catalog():
    dataset_entries = search(kind="dataset")
    assert len(dataset_entries) == len(SOURCES)
    names = {e.name for e in dataset_entries}
    assert names == {s["name"] for s in SOURCES}


def test_get_by_slug():
    entry = get("hs-case-standard")
    assert entry is not None
    assert entry.kind == "case-definition"
    assert get("no-such-entry") is None
