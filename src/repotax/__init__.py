"""RepoTax — measure your repository's AI Context Tax in 0 LLM tokens."""

from .badge import format_token_count, render_badge_svg
from .scanner import FileTax, RepoTaxReport, diff_reports, scan_repo

__version__ = "0.1.0"
__all__ = [
    "__version__",
    "FileTax",
    "RepoTaxReport",
    "diff_reports",
    "format_token_count",
    "render_badge_svg",
    "scan_repo",
]
