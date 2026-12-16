"""Tests for the sidha command-line interface (sidha.cli)."""

import pytest

from sidha import __version__
from sidha.cli import build_parser, main


def test_version_flag(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_no_command_prints_help(capsys):
    assert main([]) == 0
    out = capsys.readouterr().out
    for command in ("demo", "dashboard", "packet", "catalog", "cite"):
        assert command in out


def test_demo(capsys):
    assert main(["demo", "--patients", "40", "--seed", "99"]) == 0
    out = capsys.readouterr().out
    assert "SIDHA research run summary" in out
    assert "Patients: 40" in out
    assert "HS cases (standard): 40" in out
    assert "Median diagnostic delay" in out
    assert "Screener" in out
    assert "Differential sample" in out


def test_dashboard_command(tmp_path, capsys):
    out_path = tmp_path / "dash.html"
    assert main([
        "dashboard", "--patients", "20", "--seed", "1",
        "--out", str(out_path),
    ]) == 0
    assert out_path.exists()
    assert "Mission Control" in out_path.read_text(encoding="utf-8")
    assert "Dashboard written" in capsys.readouterr().out


def test_packet_command(tmp_path, capsys):
    out_dir = tmp_path / "packet"
    assert main([
        "packet", "--patients", "20", "--seed", "1",
        "--out", str(out_dir),
    ]) == 0
    assert (out_dir / "manifest.json").exists()
    out = capsys.readouterr().out
    assert "Proof packet written" in out
    assert "Manifest verification: ok" in out


def test_catalog_command(capsys):
    assert main(["catalog"]) == 0
    out = capsys.readouterr().out
    assert "hs-case-standard" in out
    assert "entries listed" in out


def test_catalog_search_and_filters(capsys):
    assert main(["catalog", "likert"]) == 0
    out = capsys.readouterr().out
    assert "likert-scale-scorer" in out
    assert "1 entry listed" in out
    assert main(["catalog", "--kind", "dataset"]) == 0
    out = capsys.readouterr().out
    assert "dataset-" in out
    assert main(["catalog", "zzz-no-match"]) == 0
    assert "No registry entries match" in capsys.readouterr().out


def test_cite_package(capsys):
    assert main(["cite"]) == 0
    out = capsys.readouterr().out
    assert "Rakesh Pai" in out
    assert "@software{pai_sidha," in out


def test_cite_entry_and_formats(capsys):
    assert main(["cite", "hs-case-strict", "--format", "bibtex"]) == 0
    out = capsys.readouterr().out
    assert "@misc{sidha_hs_case_strict," in out
    assert main(["cite", "--format", "text"]) == 0
    out = capsys.readouterr().out
    assert "@software" not in out


def test_cite_unknown_slug(capsys):
    assert main(["cite", "no-such-entry"]) == 2
    assert "No registry entry" in capsys.readouterr().err


def test_parser_has_all_subcommands():
    parser = build_parser()
    subparsers = [
        action for action in parser._actions
        if getattr(action, "choices", None)
    ]
    assert subparsers
    commands = set(subparsers[0].choices)
    assert commands == {"demo", "dashboard", "packet", "catalog", "cite"}
