"""Vocabulary normalization for clinical code systems.

Loaders receive the same vocabulary under many names: a FHIR coding system
locator such as ``http://hl7.org/fhir/sid/icd-10``, a display name such as
``ICD-10-CM``, or a canonical label such as ``ICD10``. Phenotype and
diagnostics rules match canonical labels, so every loader passes the source
system through :func:`canonical_code_system` and the source code through
:func:`normalize_code`. The original system string and code are preserved by
callers in the event display field when they differ from the canonical form,
so no source information is lost.

Only known vocabularies are mapped. Unknown systems are returned uppercased
and otherwise unchanged, never guessed.
"""

from __future__ import annotations

import re

# Canonical label -> accepted source names and locators, compared after
# lowercasing and stripping a trailing slash.
_SYSTEM_ALIASES: dict[str, frozenset[str]] = {
    "ICD10": frozenset(
        {
            "icd10",
            "icd-10",
            "icd10cm",
            "icd-10-cm",
            "icd-10 cm",
            "international classification of diseases, tenth revision",
            "http://hl7.org/fhir/sid/icd-10",
            "https://hl7.org/fhir/sid/icd-10",
            "http://hl7.org/fhir/sid/icd-10-cm",
            "https://hl7.org/fhir/sid/icd-10-cm",
            "urn:oid:2.16.840.1.113883.6.90",
            "2.16.840.1.113883.6.90",
        }
    ),
    "ICD11": frozenset(
        {
            "icd11",
            "icd-11",
            "icd-11 mms",
            "international classification of diseases, eleventh revision",
            "http://id.who.int/icd/release/11/mms",
            "https://id.who.int/icd/release/11/mms",
            "http://id.who.int/icd/entity",
            "https://id.who.int/icd/entity",
        }
    ),
    "SNOMED": frozenset(
        {
            "snomed",
            "snomedct",
            "snomed ct",
            "snomed-ct",
            "http://snomed.info/sct",
            "https://snomed.info/sct",
            "urn:oid:2.16.840.1.113883.6.96",
            "2.16.840.1.113883.6.96",
        }
    ),
    "RXNORM": frozenset(
        {
            "rxnorm",
            "rx norm",
            "http://www.nlm.nih.gov/research/umls/rxnorm",
            "https://www.nlm.nih.gov/research/umls/rxnorm",
            "urn:oid:2.16.840.1.113883.6.88",
            "2.16.840.1.113883.6.88",
        }
    ),
    "LOINC": frozenset(
        {
            "loinc",
            "http://loinc.org",
            "https://loinc.org",
            "urn:oid:2.16.840.1.113883.6.1",
            "2.16.840.1.113883.6.1",
        }
    ),
    "OMOP": frozenset({"omop", "omop cdm", "athena", "ohdsi"}),
}

_ALIAS_TO_CANONICAL: dict[str, str] = {
    alias: canonical
    for canonical, aliases in _SYSTEM_ALIASES.items()
    for alias in aliases
}

_ICD10_PATTERN = re.compile(r"^[A-Za-z][0-9]{2}(?:\.?[0-9A-Za-z]{1,4})?$")


def canonical_code_system(system: str | None) -> str:
    """Return the canonical label for a source code system name or locator.

    Known FHIR coding system locators, OID forms, and display names map to
    ICD10, ICD11, SNOMED, RXNORM, LOINC, or OMOP. Unknown systems return
    uppercased and unchanged. Empty input returns ``UNKNOWN``.
    """
    raw = (system or "").strip()
    if not raw:
        return "UNKNOWN"
    key = raw.lower().rstrip("/")
    canonical = _ALIAS_TO_CANONICAL.get(key)
    if canonical is not None:
        return canonical
    return raw.upper()


def normalize_code(code: str, system: str | None) -> str:
    """Return the canonical form of ``code`` within its code system.

    ICD10 codes are uppercased with canonical dot placement, so ``l732``
    and ``L73.2`` converge. Other systems are stripped and, for ICD11,
    uppercased. Numeric identifiers such as SNOMED, RxNorm, LOINC, and OMOP
    concept IDs are preserved as written.
    """
    value = (code or "").strip()
    canonical = canonical_code_system(system)
    if canonical == "ICD10":
        compact = value.upper().replace(".", "")
        if len(compact) > 3:
            return compact[:3] + "." + compact[3:]
        return compact
    if canonical == "ICD11":
        return value.upper()
    return value


def looks_like_icd10(code: str | None) -> bool:
    """True when a source value has the shape of an ICD10 code.

    Used only for OMOP condition source values, where the source column
    carries the original ICD10 code beside the standard concept ID. Shape
    alone never creates a mapping for other tables or vocabularies.
    """
    return bool(_ICD10_PATTERN.match((code or "").strip()))


def source_note(original_system: str | None, original_code: str | None) -> str:
    """Provenance note preserving the source system and code as received."""
    system = (original_system or "").strip()
    code = (original_code or "").strip()
    if system and code:
        return f"source_system={system}; source_code={code}"
    if system:
        return f"source_system={system}"
    if code:
        return f"source_code={code}"
    return ""
