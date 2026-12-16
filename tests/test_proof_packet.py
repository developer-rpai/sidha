"""Tests for proof packet export (sidha.reporting.proof_packet)."""

import hashlib
import json
from datetime import date

from sidha import __version__
from sidha.datasets import generate_cohort
from sidha.ehr import build_timelines
from sidha.reporting.proof_packet import (
    build_packet,
    sha256_bytes,
    sha256_file,
    verify_packet,
)


def _timelines(n=25, seed=3):
    return list(
        build_timelines(generate_cohort(n_patients=n, seed=seed)).values()
    )


def test_packet_writes_all_artifacts(tmp_path):
    manifest = build_packet(
        _timelines(),
        tmp_path / "packet",
        seed=3,
        parameters={"n_patients": 25},
        run_date=date(2026, 12, 14),
    )
    packet = tmp_path / "packet"
    for name in ("summary.json", "summary.md", "summary.txt",
                 "dashboard.html", "manifest.json"):
        assert (packet / name).exists(), name
    assert manifest["package_version"] == __version__
    assert manifest["seed"] == 3
    assert manifest["run_date"] == "2026-12-14"
    assert manifest["cohort"]["n_patients"] == 25
    assert "Rakesh Pai" in manifest["citation"]


def test_manifest_hashes_match_files(tmp_path):
    manifest = build_packet(_timelines(), tmp_path / "packet", seed=3)
    for name, record in manifest["artifacts"].items():
        data = (tmp_path / "packet" / name).read_bytes()
        assert record["sha256"] == hashlib.sha256(data).hexdigest()
        assert record["bytes"] == len(data)


def test_verify_packet_ok_then_detects_tampering(tmp_path):
    packet = tmp_path / "packet"
    build_packet(_timelines(), packet, seed=3)
    result = verify_packet(packet)
    assert result["ok"] is True
    assert result["problems"] == []
    assert set(result["checked"]) == {
        "summary.json", "summary.md", "summary.txt", "dashboard.html",
    }
    (packet / "summary.txt").write_text("tampered", encoding="utf-8")
    result = verify_packet(packet)
    assert result["ok"] is False
    assert any("summary.txt" in p for p in result["problems"])


def test_verify_packet_missing_manifest(tmp_path):
    result = verify_packet(tmp_path / "nothing-here")
    assert result["ok"] is False
    assert result["problems"]


def test_packet_is_deterministic_for_same_seed(tmp_path):
    first = build_packet(_timelines(), tmp_path / "a", seed=3,
                         run_date=date(2026, 12, 14))
    second = build_packet(_timelines(), tmp_path / "b", seed=3,
                          run_date=date(2026, 12, 14))
    assert first["artifacts"] == second["artifacts"]


def test_summary_json_round_trip(tmp_path):
    build_packet(_timelines(), tmp_path / "packet", seed=3)
    summary = json.loads(
        (tmp_path / "packet" / "summary.json").read_text(encoding="utf-8")
    )
    assert summary["seed"] == 3
    assert summary["cohort"]["n_hs_cases"] == 25


def test_sha256_helpers(tmp_path):
    assert sha256_bytes(b"sidha") == hashlib.sha256(b"sidha").hexdigest()
    path = tmp_path / "x.txt"
    path.write_bytes(b"sidha")
    assert sha256_file(path) == sha256_bytes(b"sidha")
