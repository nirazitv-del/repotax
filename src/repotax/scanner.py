"""Zero-dependency repository AI Context Tax scanner."""

from __future__ import annotations

from dataclasses import dataclass, field
import fnmatch
import os
import pathlib
from typing import Dict, List, Set

DEFAULT_SKIP_DIRS = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        "__pycache__",
        "node_modules",
        ".venv",
        "venv",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
    }
)

BINARY_EXTS = frozenset(
    {
        ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".bmp", ".tiff",
        ".pdf", ".zip", ".tar", ".gz", ".bz2", ".xz", ".7z", ".rar",
        ".woff", ".woff2", ".ttf", ".otf", ".eot",
        ".mp3", ".mp4", ".wav", ".mov", ".avi", ".mkv", ".webm",
        ".exe", ".dll", ".so", ".dylib", ".bin", ".apk", ".jar", ".class",
        ".pyc", ".pyo", ".pyd", ".wasm", ".sqlite", ".db", ".parquet",
    }
)

AGENT_RULE_NAMES = frozenset(
    {
        "agents.md",
        "claude.md",
        "gemini.md",
        "codex.md",
        ".cursorrules",
        ".windsurfrules",
        ".clinerules",
        "copilot-instructions.md",
    }
)

LOCKFILE_NAMES = frozenset(
    {
        "package-lock.json",
        "yarn.lock",
        "pnpm-lock.yaml",
        "bun.lockb",
        "poetry.lock",
        "uv.lock",
        "pipfile.lock",
        "cargo.lock",
        "composer.lock",
        "gemfile.lock",
        "go.sum",
    }
)

BLOAT_DATA_EXTS = frozenset({".json", ".csv", ".tsv", ".sql", ".svg", ".xml", ".map", ".snap", ".log"})
IGNORE_FILES = (".gitignore", ".aiignore", ".cursorignore", ".claudeignore")
MAX_READ_BYTES = 10_000_000  # 10MB cap per text file


@dataclass
class FileTax:
    path: str
    bytes_size: int
    tokens_est: int
    category: str  # "rules" | "bloat" | "source" | "docs"
    reason: str = ""


@dataclass
class RepoTaxReport:
    root: str
    files_scanned: int
    total_tokens_est: int
    rules_tokens_est: int
    bloat_tokens_est: int
    source_tokens_est: int
    docs_tokens_est: int
    top_burners: List[FileTax] = field(default_factory=list)
    ignore_suggestions: List[str] = field(default_factory=list)
    all_files: List[FileTax] = field(default_factory=list)

    @property
    def grade(self) -> str:
        t = self.total_tokens_est
        if t <= 15_000:
            return "A"
        if t <= 50_000:
            return "B"
        if t <= 120_000:
            return "C"
        if t <= 250_000:
            return "D"
        return "F"

    def to_dict(self) -> Dict[str, object]:
        return {
            "tool": "repotax",
            "llm_tokens_used": 0,
            "root": self.root,
            "grade": self.grade,
            "files_scanned": self.files_scanned,
            "total_tokens_est": self.total_tokens_est,
            "rules_tokens_est": self.rules_tokens_est,
            "bloat_tokens_est": self.bloat_tokens_est,
            "source_tokens_est": self.source_tokens_est,
            "docs_tokens_est": self.docs_tokens_est,
            "top_burners": [
                {
                    "path": f.path,
                    "bytes": f.bytes_size,
                    "tokens_est": f.tokens_est,
                    "category": f.category,
                    "reason": f.reason,
                }
                for f in self.top_burners
            ],
            "ignore_suggestions": self.ignore_suggestions,
        }


def _load_ignore_patterns(root: pathlib.Path) -> List[str]:
    patterns: List[str] = []
    for name in IGNORE_FILES:
        fp = root / name
        if not fp.is_file():
            continue
        try:
            for line in fp.read_text(encoding="utf-8", errors="ignore").splitlines():
                st = line.strip()
                if not st or st.startswith("#") or st.startswith("!"):
                    continue
                patterns.append(st)
        except OSError:
            pass
    return patterns


def _is_ignored(rel_posix: str, is_dir: bool, patterns: List[str]) -> bool:
    name = rel_posix.rsplit("/", 1)[-1]
    for raw_pat in patterns:
        pat = raw_pat.rstrip("/")
        if raw_pat.endswith("/") and not is_dir:
            # Skip directory prefix matches
            if fnmatch.fnmatch(rel_posix, pat) or rel_posix.startswith(pat + "/"):
                return True
            if any(part == pat for part in rel_posix.split("/")):
                return True
            continue
        if "/" in pat.lstrip("/"):
            p_clean = pat.lstrip("/")
            if fnmatch.fnmatch(rel_posix, p_clean) or fnmatch.fnmatch(rel_posix, f"*/{p_clean}"):
                return True
        else:
            if fnmatch.fnmatch(name, pat) or fnmatch.fnmatch(rel_posix, pat):
                return True
    return False


def _classify(rel_posix: str, tokens: int) -> tuple[str, str]:
    low = rel_posix.lower()
    name = low.rsplit("/", 1)[-1]
    ext = pathlib.Path(name).suffix

    if (
        name in AGENT_RULE_NAMES
        or ".cursor/rules/" in low
        or low.endswith(".mdc")
        or ".github/instructions/" in low
    ):
        return "rules", "Always-loaded agent instruction file"

    if name in LOCKFILE_NAMES:
        return "bloat", "Lockfile (low semantic value for LLMs)"

    if name.endswith((".min.js", ".min.css", ".bundle.js", ".map")):
        return "bloat", "Minified/generated bundle or source map"

    if any(seg in low.split("/") for seg in ("dist", "build", "coverage", "storybook-static")):
        return "bloat", "Build/generated artifact directory"

    if ext in BLOAT_DATA_EXTS and tokens >= 1_500:
        return "bloat", f"Oversized {ext} fixture/data file (~{tokens:,} tok)"

    if ext in (".md", ".rst", ".txt", ".adoc"):
        return "docs", ""

    return "source", ""


def _estimate_file_tokens(path: pathlib.Path, size: int) -> int:
    if size == 0:
        return 0
    if size > MAX_READ_BYTES:
        return round(size / 4)
    try:
        sample = path.read_bytes()
    except OSError:
        return 0
    if b"\x00" in sample[:4096]:
        return 0
    text = sample.decode("utf-8", errors="replace")
    return max(1, round(len(text) / 4))


def scan_repo(root_path: str | pathlib.Path = ".", top_n: int = 10) -> RepoTaxReport:
    """Scan a repository and quantify its estimated AI context token footprint."""
    root = pathlib.Path(root_path).resolve()
    patterns = _load_ignore_patterns(root)
    files: List[FileTax] = []
    seen_ignore: Set[str] = set()
    suggestions: List[str] = []

    for dirpath, dirnames, filenames in os.walk(root):
        dpath = pathlib.Path(dirpath)
        rel_dir = dpath.relative_to(root).as_posix()
        rel_dir = "" if rel_dir == "." else rel_dir

        kept_dirs: List[str] = []
        for dn in sorted(dirnames):
            if dn in DEFAULT_SKIP_DIRS:
                continue
            rdir = f"{rel_dir}/{dn}" if rel_dir else dn
            if _is_ignored(rdir, True, patterns):
                continue
            kept_dirs.append(dn)
        dirnames[:] = kept_dirs

        for fn in sorted(filenames):
            fpath = dpath / fn
            rfile = f"{rel_dir}/{fn}" if rel_dir else fn
            if pathlib.Path(fn).suffix.lower() in BINARY_EXTS:
                continue
            if _is_ignored(rfile, False, patterns):
                continue
            try:
                size = fpath.stat().st_size
            except OSError:
                continue
            tokens = _estimate_file_tokens(fpath, size)
            if tokens == 0:
                continue
            cat, reason = _classify(rfile, tokens)
            ft = FileTax(path=rfile, bytes_size=size, tokens_est=tokens, category=cat, reason=reason)
            files.append(ft)
            if cat == "bloat" and rfile not in seen_ignore:
                seen_ignore.add(rfile)
                suggestions.append(rfile)

    files.sort(key=lambda f: f.tokens_est, reverse=True)
    rules_t = sum(f.tokens_est for f in files if f.category == "rules")
    bloat_t = sum(f.tokens_est for f in files if f.category == "bloat")
    src_t = sum(f.tokens_est for f in files if f.category == "source")
    docs_t = sum(f.tokens_est for f in files if f.category == "docs")
    total_t = rules_t + bloat_t + src_t + docs_t

    return RepoTaxReport(
        root=str(root),
        files_scanned=len(files),
        total_tokens_est=total_t,
        rules_tokens_est=rules_t,
        bloat_tokens_est=bloat_t,
        source_tokens_est=src_t,
        docs_tokens_est=docs_t,
        top_burners=files[:top_n],
        ignore_suggestions=suggestions[:20],
        all_files=files,
    )


def diff_reports(base: RepoTaxReport, head: RepoTaxReport) -> Dict[str, object]:
    """Compute token-tax delta between a base and head RepoTaxReport."""
    b_map = {f.path: f.tokens_est for f in base.all_files}
    h_map = {f.path: f.tokens_est for f in head.all_files}
    deltas = []
    for p in sorted(set(b_map) | set(h_map)):
        d = h_map.get(p, 0) - b_map.get(p, 0)
        if d != 0:
            deltas.append({"path": p, "base_tokens": b_map.get(p, 0), "head_tokens": h_map.get(p, 0), "delta_tokens": d})
    deltas.sort(key=lambda x: abs(x["delta_tokens"]), reverse=True)
    return {
        "base_total_tokens_est": base.total_tokens_est,
        "head_total_tokens_est": head.total_tokens_est,
        "delta_tokens_est": head.total_tokens_est - base.total_tokens_est,
        "rules_delta_tokens_est": head.rules_tokens_est - base.rules_tokens_est,
        "bloat_delta_tokens_est": head.bloat_tokens_est - base.bloat_tokens_est,
        "top_changes": deltas[:10],
    }
