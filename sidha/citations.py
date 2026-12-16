"""Copy-paste citations for SIDHA and its registry entries.

Generates BibTeX and plain-text citations for the package itself and for
any entry in :mod:`sidha.catalog`, so a researcher can drop a correct
citation into a manuscript, a poster, or a methods section without
hand-writing it. The package citation mirrors ``CITATION.cff`` in the
repository root.
"""

from __future__ import annotations

from . import __version__
from .catalog import RegistryEntry

PACKAGE_TITLE = (
    "SIDHA: Sensor-to-Insight Data for Hidradenitis Suppurativa Architecture"
)
PACKAGE_AUTHOR = "Rakesh Pai"
PACKAGE_URL = "https://github.com/developer-rpai/sidha"
PACKAGE_DOI = "10.5281/zenodo.23327684"


def package_citation_text(version: str | None = None) -> str:
    """Plain-text citation for the SIDHA package."""
    version = version or __version__
    return (
        f"{PACKAGE_AUTHOR}. {PACKAGE_TITLE}. Version {version}. "
        f"Software. {PACKAGE_URL}. DOI: {PACKAGE_DOI}."
    )


def package_citation_bibtex(version: str | None = None) -> str:
    """BibTeX citation for the SIDHA package."""
    version = version or __version__
    return "\n".join(
        [
            "@software{pai_sidha,",
            f"  author  = {{{PACKAGE_AUTHOR}}},",
            f"  title   = {{{PACKAGE_TITLE}}},",
            f"  version = {{{version}}},",
            f"  url     = {{{PACKAGE_URL}}},",
            f"  doi     = {{{PACKAGE_DOI}}},",
            "  license = {Apache-2.0}",
            "}",
        ]
    )


def entry_citation_text(entry: RegistryEntry) -> str:
    """Plain-text citation for one registry entry."""
    return entry.citation


def entry_citation_bibtex(entry: RegistryEntry) -> str:
    """BibTeX citation for one registry entry."""
    key = "sidha_" + entry.slug.replace("-", "_")
    lines = [
        f"@misc{{{key},",
        f"  author       = {{{PACKAGE_AUTHOR}}},",
        f"  title        = {{{entry.name} (SIDHA {entry.kind})}},",
        f"  howpublished = {{SIDHA registry entry {entry.slug}, "
        f"version {entry.version}}},",
    ]
    if entry.module:
        lines.append(f"  note         = {{Implemented in {entry.module}}},")
    lines.append(f"  url          = {{{PACKAGE_URL}}}")
    lines.append("}")
    return "\n".join(lines)


def citation_bundle(entry: RegistryEntry | None = None,
                    version: str | None = None) -> dict[str, str]:
    """Return plain-text and BibTeX citations together.

    With no ``entry``, cites the package; with an entry, cites that
    registry entry and appends the package citation in plain text.
    """
    if entry is None:
        return {
            "text": package_citation_text(version),
            "bibtex": package_citation_bibtex(version),
        }
    return {
        "text": (
            entry_citation_text(entry)
            + "\n"
            + package_citation_text(version)
        ),
        "bibtex": entry_citation_bibtex(entry),
    }


__all__ = [
    "PACKAGE_AUTHOR",
    "PACKAGE_DOI",
    "PACKAGE_TITLE",
    "PACKAGE_URL",
    "citation_bundle",
    "entry_citation_bibtex",
    "entry_citation_text",
    "package_citation_bibtex",
    "package_citation_text",
]
