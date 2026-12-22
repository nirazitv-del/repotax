"""Unit tests for RepoTax scanner, PR delta, badge SVG, and ignore-file respect."""

from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from repotax.badge import format_token_count, render_badge_svg  # noqa: E402
from repotax.reporter import format_ignore_patch, format_report_markdown  # noqa: E402
from repotax.scanner import diff_reports, scan_repo  # noqa: E402


class TestRepoTax(unittest.TestCase):
    def test_scan_classifies_rules_bloat_source_and_ignores(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            (root / "AGENTS.md").write_text("Rule " * 100, encoding="utf-8")
            (root / "package-lock.json").write_text('{"a":1}\n' * 500, encoding="utf-8")
            (root / "big.json").write_text('{"k":"value"}\n' * 800, encoding="utf-8")
            (root / "app.py").write_text("def hi():\n    return 1\n", encoding="utf-8")
            (root / "ignored.log").write_text("noise " * 1000, encoding="utf-8")
            (root / ".aiignore").write_text("*.log\n", encoding="utf-8")
            (root / "logo.png").write_bytes(b"\x89PNG\x00\x00\x00\x0d")

            rep = scan_repo(root)
            paths = {f.path for f in rep.all_files}
            self.assertIn("AGENTS.md", paths)
            self.assertIn("package-lock.json", paths)
            self.assertIn("big.json", paths)
            self.assertIn("app.py", paths)
            self.assertNotIn("ignored.log", paths)
            self.assertNotIn("logo.png", paths)
            self.assertGreater(rep.rules_tokens_est, 0)
            self.assertGreater(rep.bloat_tokens_est, 0)
            self.assertIn("package-lock.json", rep.ignore_suggestions)
            self.assertIn("big.json", rep.ignore_suggestions)
            self.assertIn("package-lock.json", format_ignore_patch(rep))
            self.assertIn("Grade", format_report_markdown(rep))

    def test_diff_reports_detects_token_increase(self) -> None:
        with tempfile.TemporaryDirectory() as t1, tempfile.TemporaryDirectory() as t2:
            p1, p2 = pathlib.Path(t1), pathlib.Path(t2)
            (p1 / "a.py").write_text("x = 1\n", encoding="utf-8")
            (p2 / "a.py").write_text("x = 1\n", encoding="utf-8")
            (p2 / "dump.json").write_text('{"a": 1}\n' * 1000, encoding="utf-8")
            d = diff_reports(scan_repo(p1), scan_repo(p2))
            self.assertGreater(d["delta_tokens_est"], 1500)
            self.assertEqual(d["top_changes"][0]["path"], "dump.json")

    def test_badge_svg_and_formatting(self) -> None:
        self.assertEqual(format_token_count(950), "950 tok")
        self.assertEqual(format_token_count(12_400), "12.4k tok")
        svg = render_badge_svg(12_400)
        self.assertIn("<svg", svg)
        self.assertIn("12.4k tok", svg)
        self.assertIn("AI context tax", svg)


if __name__ == "__main__":
    unittest.main()
