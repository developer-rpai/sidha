"""Proof packet export: a dated, hashed, reproducible run record.

Given a cohort run, writes a packet directory containing:

- ``summary.json``: package version, seed, parameters, cohort counts,
  and key results (the full run summary dict).
- ``summary.md``: the same run branched into Markdown.
- ``summary.txt``: the same run branched into plain text.
- ``dashboard.html``: the Mission Control dashboard for the run.
- ``manifest.json``: SHA-256 hash and byte size of every artifact above,
  plus the packet metadata, so anyone can verify the packet contents
  have not changed since the run.

The packet makes a run reproducible and citable: same package version,
same seed, and same parameters regenerate the same numbers, and the
manifest proves which files the run produced.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

from ..citations import package_citation_text
from ..ehr.events import PatientTimeline
from .dashboard import render_dashboard
from .summary import branch_summary, build_run_summary

PACKET_FORMAT_VERSION = "1"


def sha256_bytes(data: bytes) -> str:
    """SHA-256 hex digest of ``data``."""
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    """SHA-256 hex digest of a file's contents."""
    return sha256_bytes(Path(path).read_bytes())


def build_packet(
    timelines: list[PatientTimeline],
    out_dir: str | Path,
    *,
    seed: int | None = None,
    parameters: dict | None = None,
    source: str = "synthetic",
    run_date: date | None = None,
) -> dict:
    """Write a proof packet for a cohort run; return the manifest dict.

    ``out_dir`` is created if needed. The manifest records the packet
    format version, run date, package version, seed, parameters, cohort
    counts, the package citation, and a SHA-256 hash plus byte size for
    each generated artifact.
    """
    run_date = run_date or date.today()
    summary = build_run_summary(
        timelines, seed=seed, parameters=parameters, source=source
    )
    branched = branch_summary(summary)

    artifacts: dict[str, bytes] = {
        "summary.json": (
            json.dumps(summary, indent=2, sort_keys=True) + "\n"
        ).encode("utf-8"),
        "summary.md": branched["markdown"].encode("utf-8"),
        "summary.txt": branched["text"].encode("utf-8"),
        "dashboard.html": render_dashboard(summary).encode("utf-8"),
    }

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, data in artifacts.items():
        (out / name).write_bytes(data)

    manifest = {
        "packet_format_version": PACKET_FORMAT_VERSION,
        "run_date": run_date.isoformat(),
        "package": "sidha",
        "package_version": summary["package_version"],
        "source": source,
        "seed": seed,
        "parameters": dict(parameters or {}),
        "cohort": summary["cohort"],
        "citation": package_citation_text(summary["package_version"]),
        "artifacts": {
            name: {
                "sha256": sha256_bytes(data),
                "bytes": len(data),
            }
            for name, data in sorted(artifacts.items())
        },
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return manifest


def verify_packet(packet_dir: str | Path) -> dict:
    """Verify a proof packet against its manifest.

    Returns ``{"ok": bool, "checked": [...], "problems": [...]}`` where
    each problem names a missing or hash-mismatched artifact.
    """
    packet = Path(packet_dir)
    manifest_path = packet / "manifest.json"
    if not manifest_path.exists():
        return {
            "ok": False,
            "checked": [],
            "problems": ["manifest.json is missing"],
        }
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    checked: list[str] = []
    problems: list[str] = []
    for name, record in sorted(manifest.get("artifacts", {}).items()):
        artifact = packet / name
        checked.append(name)
        if not artifact.exists():
            problems.append(f"{name} is missing")
        elif sha256_file(artifact) != record.get("sha256"):
            problems.append(f"{name} hash does not match the manifest")
    return {"ok": not problems, "checked": checked, "problems": problems}


__all__ = [
    "PACKET_FORMAT_VERSION",
    "build_packet",
    "sha256_bytes",
    "sha256_file",
    "verify_packet",
]
