"""Searchable registry of SIDHA research assets.

One in-code registry for the case definitions, instruments, and datasets
that ship with the package, so a researcher can discover what exists,
which version it is, and how to cite it, without reading source files.
Use :func:`search` by keyword or tag, :func:`get` by slug, or the
``sidha catalog`` command from the shell.

Every entry carries a plain-text ``citation`` that can be copied into a
manuscript or a methods section as-is. Dataset entries mirror
:mod:`sidha.datasets.catalog`; case definitions mirror
:mod:`sidha.clinical.phenotypes`; instruments mirror
:mod:`sidha.clinical.instruments`.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .clinical.phenotypes import PHENOTYPE_VERSION
from .datasets.catalog import SOURCES as _DATASET_SOURCES


@dataclass(frozen=True)
class RegistryEntry:
    """One citable research asset in the registry."""

    slug: str
    name: str
    kind: str  # case-definition | instrument | dataset
    version: str
    description: str
    citation: str
    tags: tuple[str, ...] = field(default_factory=tuple)
    module: str = ""

    def as_dict(self) -> dict:
        """Return the entry as a plain dict (JSON friendly)."""
        return {
            "slug": self.slug,
            "name": self.name,
            "kind": self.kind,
            "version": self.version,
            "description": self.description,
            "citation": self.citation,
            "tags": list(self.tags),
            "module": self.module,
        }


def _slugify(name: str) -> str:
    slug = "".join(c if c.isalnum() else "-" for c in name.lower())
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug.strip("-")


_CASE_DEFINITIONS: list[RegistryEntry] = [
    RegistryEntry(
        slug="hs-case-standard",
        name="HS case definition (standard)",
        kind="case-definition",
        version=PHENOTYPE_VERSION,
        description=(
            "At least one ICD-10 L73.2 (hidradenitis suppurativa) "
            "condition event in the patient timeline."
        ),
        citation=(
            "SIDHA HS case definition (standard), phenotype version "
            f"{PHENOTYPE_VERSION}. Rakesh Pai, SIDHA: Sensor-to-Insight "
            "Data for Hidradenitis Suppurativa Architecture. "
            "https://github.com/developer-rpai/sidha"
        ),
        tags=("hs", "phenotype", "case-definition", "icd-10", "l73.2"),
        module="sidha.clinical.phenotypes.hs_case",
    ),
    RegistryEntry(
        slug="hs-case-strict",
        name="HS case definition (strict)",
        kind="case-definition",
        version=PHENOTYPE_VERSION,
        description=(
            "At least two ICD-10 L73.2 events on distinct dates 30 or "
            "more days apart, reducing rule-out and single-mention "
            "false positives."
        ),
        citation=(
            "SIDHA HS case definition (strict), phenotype version "
            f"{PHENOTYPE_VERSION}. Rakesh Pai, SIDHA: Sensor-to-Insight "
            "Data for Hidradenitis Suppurativa Architecture. "
            "https://github.com/developer-rpai/sidha"
        ),
        tags=("hs", "phenotype", "case-definition", "icd-10", "l73.2", "strict"),
        module="sidha.clinical.phenotypes.hs_case",
    ),
    RegistryEntry(
        slug="diagnostic-delay",
        name="Diagnostic delay measure",
        kind="case-definition",
        version=PHENOTYPE_VERSION,
        description=(
            "Days from the first HS-suggestive code (abscess, acne "
            "vulgaris, pilonidal disease, or other L73 family codes) to "
            "the first confirmed L73.2 diagnosis."
        ),
        citation=(
            "SIDHA diagnostic delay measure, phenotype version "
            f"{PHENOTYPE_VERSION}. Rakesh Pai, SIDHA: Sensor-to-Insight "
            "Data for Hidradenitis Suppurativa Architecture. "
            "https://github.com/developer-rpai/sidha"
        ),
        tags=("hs", "diagnostic-delay", "misdiagnosis", "phenotype"),
        module="sidha.clinical.phenotypes.diagnostic_delay_days",
    ),
    RegistryEntry(
        slug="comorbidity-profile",
        name="HS comorbidity profile",
        kind="case-definition",
        version=PHENOTYPE_VERSION,
        description=(
            "Presence or absence of nine tracked comorbidity groups "
            "(obesity, type 2 diabetes, metabolic syndrome, depression, "
            "anxiety, nicotine use, Crohn disease, ankylosing "
            "spondylitis, PCOS) from ICD-10 condition codes."
        ),
        citation=(
            "SIDHA HS comorbidity profile, phenotype version "
            f"{PHENOTYPE_VERSION}. Rakesh Pai, SIDHA: Sensor-to-Insight "
            "Data for Hidradenitis Suppurativa Architecture. "
            "https://github.com/developer-rpai/sidha"
        ),
        tags=("hs", "comorbidity", "phenotype", "icd-10"),
        module="sidha.clinical.phenotypes.comorbidity_profile",
    ),
]

_INSTRUMENTS: list[RegistryEntry] = [
    RegistryEntry(
        slug="hurley-staging",
        name="Hurley staging helper",
        kind="instrument",
        version=PHENOTYPE_VERSION,
        description=(
            "Assigns Hurley stage I, II, or III from structured features "
            "(abscesses, sinus tracts, scarring, diffuse involvement); "
            "returns indeterminate when features do not describe active "
            "HS disease."
        ),
        citation=(
            "Hurley staging as implemented in SIDHA "
            f"(sidha.clinical.instruments.hurley_stage), version "
            f"{PHENOTYPE_VERSION}. Verify staging criteria against the "
            "primary Hurley staging literature before study use."
        ),
        tags=("hs", "hurley", "staging", "severity", "instrument"),
        module="sidha.clinical.instruments.hurley_stage",
    ),
    RegistryEntry(
        slug="likert-scale-scorer",
        name="Likert instrument scorer (HiSQOL, HSSD, DLQI style)",
        kind="instrument",
        version=PHENOTYPE_VERSION,
        description=(
            "Generic prorated scorer for Likert-style patient-reported "
            "instruments such as HiSQOL, HSSD, and DLQI. Handles the "
            "arithmetic and missing-item rules; item lists must be "
            "verified against the published instrument before study use."
        ),
        citation=(
            "Likert instrument scoring as implemented in SIDHA "
            "(sidha.clinical.instruments.score_likert_scale), version "
            f"{PHENOTYPE_VERSION}. Cite the original instrument "
            "(for example HiSQOL or HSSD) alongside this implementation."
        ),
        tags=("hs", "hisqol", "hssd", "dlqi", "pro", "instrument", "likert"),
        module="sidha.clinical.instruments.score_likert_scale",
    ),
    RegistryEntry(
        slug="early-detection-screener",
        name="Early-detection screener (reference weights)",
        kind="instrument",
        version=PHENOTYPE_VERSION,
        description=(
            "Transparent logistic-style scorer for pre-diagnosis HS risk "
            "from EHR patterns, with illustrative reference weights and a "
            "fit() method to calibrate on a labeled cohort. Research "
            "reference implementation, not a diagnostic device."
        ),
        citation=(
            "SIDHA early-detection screener, reference weights version "
            f"{PHENOTYPE_VERSION}. Rakesh Pai, SIDHA: Sensor-to-Insight "
            "Data for Hidradenitis Suppurativa Architecture. "
            "https://github.com/developer-rpai/sidha"
        ),
        tags=("hs", "screening", "early-detection", "ehr", "risk-score"),
        module="sidha.diagnostics.screener.EarlyDetectionScreener",
    ),
]


def _dataset_entries() -> list[RegistryEntry]:
    entries = []
    for source in _DATASET_SOURCES:
        entries.append(
            RegistryEntry(
                slug="dataset-" + _slugify(source["name"]),
                name=source["name"],
                kind="dataset",
                version="catalog",
                description=(
                    f"{source['notes']} Modality: {source['modality']}; "
                    f"access: {source['access']}; SIDHA loader: "
                    f"{source['loader']}."
                ),
                citation=(
                    f"{source['name']}, as catalogued in SIDHA "
                    "(sidha.datasets.catalog). Cite the original data "
                    "source alongside this catalog entry."
                ),
                tags=(
                    "dataset",
                    source["modality"],
                    source["access"],
                    source["loader"],
                ),
                module="sidha.datasets.catalog",
            )
        )
    return entries


REGISTRY: tuple[RegistryEntry, ...] = tuple(
    _CASE_DEFINITIONS + _INSTRUMENTS + _dataset_entries()
)


def all_entries() -> list[RegistryEntry]:
    """Return every registry entry, in registry order."""
    return list(REGISTRY)


def kinds() -> list[str]:
    """Return the distinct entry kinds present in the registry."""
    return sorted({e.kind for e in REGISTRY})


def get(slug: str) -> RegistryEntry | None:
    """Return the entry with ``slug``, or None when not found."""
    wanted = slug.strip().lower()
    for entry in REGISTRY:
        if entry.slug == wanted:
            return entry
    return None


def search(query: str = "", *, tag: str | None = None,
           kind: str | None = None) -> list[RegistryEntry]:
    """Search the registry by keyword, tag, and kind.

    ``query`` matches case-insensitively against name, slug, description,
    and tags; every whitespace-separated term must match somewhere.
    ``tag`` and ``kind`` filter exactly (case-insensitive).
    """
    terms = [t for t in query.lower().split() if t]
    results = []
    for entry in REGISTRY:
        if kind and entry.kind.lower() != kind.strip().lower():
            continue
        if tag and tag.strip().lower() not in entry.tags:
            continue
        haystack = " ".join(
            [entry.slug, entry.name, entry.description, entry.kind,
             " ".join(entry.tags)]
        ).lower()
        if all(term in haystack for term in terms):
            results.append(entry)
    return results


__all__ = [
    "REGISTRY",
    "RegistryEntry",
    "all_entries",
    "get",
    "kinds",
    "search",
]
