"""CLI for RepoTax — AI Context Tax analyzer, PR delta reporter, and SVG badge builder."""

from __future__ import annotations

import argparse
import json
import pathlib
from typing import List, Optional

from . import __version__
from .badge import render_badge_svg
from .reporter import (
    format_diff_markdown,
    format_ignore_patch,
    format_report_json,
    format_report_markdown,
    format_report_text,
)
from .scanner import diff_reports, scan_repo


def _cmd_scan(args: argparse.Namespace) -> int:
    rep = scan_repo(args.path, top_n=args.top)
    if args.format == "json":
        print(format_report_json(rep))
    elif args.format == "markdown":
        print(format_report_markdown(rep))
    else:
        print(format_report_text(rep))
    if args.max_tokens > 0 and rep.total_tokens_est > args.max_tokens:
        return 1
    return 0


def _cmd_diff(args: argparse.Namespace) -> int:
    base = scan_repo(args.base)
    head = scan_repo(args.head)
    delta = diff_reports(base, head)
    if args.format == "json":
        print(json.dumps(delta, indent=2))
    else:
        print(format_diff_markdown(delta))
    return 0


def _cmd_badge(args: argparse.Namespace) -> int:
    rep = scan_repo(args.path)
    svg = render_badge_svg(rep.total_tokens_est, label=args.label)
    if args.out:
        out_path = pathlib.Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(svg, encoding="utf-8")
        print(f"Wrote {out_path} ({rep.total_tokens_est:,} est. tokens, grade {rep.grade})")
    else:
        print(svg, end="")
    return 0


def _cmd_fix(args: argparse.Namespace) -> int:
    rep = scan_repo(args.path)
    patch = format_ignore_patch(rep)
    if args.out:
        pathlib.Path(args.out).write_text(patch, encoding="utf-8")
        print(f"Wrote {args.out} ({len(rep.ignore_suggestions)} ignore pattern(s))")
    else:
        print(patch, end="")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="repotax",
        description="Measure any repository's AI Context Tax in 0 LLM tokens — badge, PR delta, and .aiignore generator.",
    )
    p.add_argument("--version", action="version", version=f"repotax {__version__}")
    sub = p.add_subparsers(dest="cmd")

    p_scan = sub.add_parser("scan", help="Scan a directory and report AI context tokens.")
    p_scan.add_argument("path", nargs="?", default=".")
    p_scan.add_argument("--top", type=int, default=10)
    p_scan.add_argument("--format", choices=["text", "json", "markdown"], default="text")
    p_scan.add_argument("--max-tokens", type=int, default=0)
    p_scan.set_defaults(func=_cmd_scan)

    p_diff = sub.add_parser("diff", help="Compare token tax between two directories.")
    p_diff.add_argument("base")
    p_diff.add_argument("head")
    p_diff.add_argument("--format", choices=["markdown", "json"], default="markdown")
    p_diff.set_defaults(func=_cmd_diff)

    p_badge = sub.add_parser("badge", help="Generate a standalone shields-style SVG README badge.")
    p_badge.add_argument("path", nargs="?", default=".")
    p_badge.add_argument("-o", "--out")
    p_badge.add_argument("--label", default="AI context tax")
    p_badge.set_defaults(func=_cmd_badge)

    p_fix = sub.add_parser("fix", help="Generate suggested .aiignore / .cursorignore entries.")
    p_fix.add_argument("path", nargs="?", default=".")
    p_fix.add_argument("-o", "--out")
    p_fix.set_defaults(func=_cmd_fix)

    p_ver = sub.add_parser("version", help="Print RepoTax version.")
    p_ver.set_defaults(func=lambda _a: (print(f"repotax {__version__}"), 0)[1])
    return p


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "func"):
        parser.print_help()
        return 0
    return int(args.func(args))
