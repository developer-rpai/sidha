"""Command-line interface for SIDHA.

Installed as the ``sidha`` console script. Subcommands:

- ``sidha demo``: end-to-end synthetic run; prints the cohort summary,
  diagnostic delay, screener summary, and a differential sample.
- ``sidha dashboard``: writes the Mission Control HTML report.
- ``sidha packet``: writes a dated proof packet directory with hashes.
- ``sidha catalog``: lists or searches the research registry.
- ``sidha cite``: prints copy-paste citations (plain text and BibTeX).

Standard library only; no extra runtime dependencies. All demo data is
synthetic; no real patient data is involved.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from . import __version__


def _synthetic_timelines(n_patients: int, seed: int):
    from .datasets import generate_cohort
    from .ehr import build_timelines

    events = generate_cohort(n_patients=n_patients, seed=seed)
    return list(build_timelines(events).values())


def _cmd_demo(args: argparse.Namespace) -> int:
    from .reporting.summary import build_run_summary, summary_to_text

    timelines = _synthetic_timelines(args.patients, args.seed)
    summary = build_run_summary(
        timelines,
        seed=args.seed,
        parameters={"n_patients": args.patients},
        source="synthetic",
    )
    sys.stdout.write(summary_to_text(summary))
    return 0


def _cmd_dashboard(args: argparse.Namespace) -> int:
    from .reporting.dashboard import write_dashboard

    timelines = _synthetic_timelines(args.patients, args.seed)
    out = write_dashboard(
        timelines,
        args.out,
        seed=args.seed,
        parameters={"n_patients": args.patients},
        source="synthetic",
    )
    print(f"Dashboard written to {out}")
    return 0


def _cmd_packet(args: argparse.Namespace) -> int:
    from .reporting.proof_packet import build_packet, verify_packet

    timelines = _synthetic_timelines(args.patients, args.seed)
    out_dir = Path(args.out) if args.out else Path(
        f"sidha-packet-{date.today().isoformat()}-seed{args.seed}"
    )
    manifest = build_packet(
        timelines,
        out_dir,
        seed=args.seed,
        parameters={"n_patients": args.patients},
        source="synthetic",
    )
    check = verify_packet(out_dir)
    print(f"Proof packet written to {out_dir}")
    print(
        f"sidha {manifest['package_version']}, seed {manifest['seed']}, "
        f"{manifest['cohort']['n_patients']} patients, "
        f"{manifest['cohort']['n_hs_cases']} HS cases"
    )
    for name, record in manifest["artifacts"].items():
        print(f"  {name}: sha256 {record['sha256'][:16]}... "
              f"({record['bytes']} bytes)")
    print("Manifest verification: " + ("ok" if check["ok"] else
                                       "; ".join(check["problems"])))
    return 0 if check["ok"] else 1


def _cmd_catalog(args: argparse.Namespace) -> int:
    from .catalog import search

    entries = search(args.query or "", tag=args.tag, kind=args.kind)
    if not entries:
        print("No registry entries match.")
        return 0
    for entry in entries:
        print(f"{entry.slug} [{entry.kind}, v{entry.version}] {entry.name}")
        print(f"  {entry.description}")
        print(f"  tags: {', '.join(entry.tags)}")
        if entry.module:
            print(f"  module: {entry.module}")
    print(f"{len(entries)} entr{'y' if len(entries) == 1 else 'ies'} listed.")
    return 0


def _cmd_cite(args: argparse.Namespace) -> int:
    from .catalog import get
    from .citations import citation_bundle

    entry = None
    if args.slug:
        entry = get(args.slug)
        if entry is None:
            print(f"No registry entry with slug {args.slug!r}. "
                  "Run `sidha catalog` to list entries.", file=sys.stderr)
            return 2
    bundle = citation_bundle(entry)
    if args.format in ("text", "both"):
        print(bundle["text"])
    if args.format == "both":
        print()
    if args.format in ("bibtex", "both"):
        print(bundle["bibtex"])
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the ``sidha`` argument parser."""
    parser = argparse.ArgumentParser(
        prog="sidha",
        description=(
            "SIDHA: Sensor-to-Insight Data for Hidradenitis Suppurativa "
            "Architecture. Research reference implementation; synthetic "
            "demo data only, not medical advice."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"sidha {__version__}"
    )
    sub = parser.add_subparsers(dest="command")

    def add_cohort_args(p: argparse.ArgumentParser) -> None:
        p.add_argument("--patients", type=int, default=200,
                       help="synthetic patients to generate (default 200)")
        p.add_argument("--seed", type=int, default=99,
                       help="synthetic cohort seed (default 99)")

    demo = sub.add_parser(
        "demo", help="end-to-end synthetic run with printed summary")
    add_cohort_args(demo)
    demo.set_defaults(func=_cmd_demo)

    dashboard = sub.add_parser(
        "dashboard", help="write the Mission Control HTML report")
    add_cohort_args(dashboard)
    dashboard.add_argument(
        "--out", default="sidha-dashboard.html",
        help="output HTML path (default sidha-dashboard.html)")
    dashboard.set_defaults(func=_cmd_dashboard)

    packet = sub.add_parser(
        "packet", help="write a dated proof packet with SHA-256 hashes")
    add_cohort_args(packet)
    packet.add_argument(
        "--out", default=None,
        help="output directory (default sidha-packet-<date>-seed<seed>)")
    packet.set_defaults(func=_cmd_packet)

    catalog = sub.add_parser(
        "catalog", help="list or search the research registry")
    catalog.add_argument("query", nargs="?", default="",
                         help="keyword search terms")
    catalog.add_argument("--tag", default=None, help="filter by exact tag")
    catalog.add_argument(
        "--kind", default=None,
        choices=["case-definition", "instrument", "dataset"],
        help="filter by entry kind")
    catalog.set_defaults(func=_cmd_catalog)

    cite = sub.add_parser(
        "cite", help="print copy-paste citations for the package or an entry")
    cite.add_argument("slug", nargs="?", default=None,
                      help="registry entry slug; omit for the package")
    cite.add_argument("--format", choices=["text", "bibtex", "both"],
                      default="both", help="citation format (default both)")
    cite.set_defaults(func=_cmd_cite)

    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the ``sidha`` console script."""
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "func"):
        parser.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
