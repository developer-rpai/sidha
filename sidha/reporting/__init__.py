"""reporting: run summaries, dashboard, and proof packets.

Turns one cohort run into citable research outputs: a single source
summary dict branched into Markdown, HTML, and plain text; a
self-contained Mission Control dashboard; and a dated proof packet
with SHA-256 hashes for reproducibility.
"""

from .dashboard import render_dashboard, write_dashboard
from .proof_packet import build_packet, verify_packet
from .summary import (
    branch_summary,
    build_run_summary,
    data_quality,
    delay_distribution,
    screener_summary,
    summary_to_html_snippet,
    summary_to_markdown,
    summary_to_text,
)

__all__ = [
    "branch_summary",
    "build_packet",
    "build_run_summary",
    "data_quality",
    "delay_distribution",
    "render_dashboard",
    "screener_summary",
    "summary_to_html_snippet",
    "summary_to_markdown",
    "summary_to_text",
    "verify_packet",
    "write_dashboard",
]
