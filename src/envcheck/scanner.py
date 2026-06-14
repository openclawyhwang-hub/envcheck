"""Core scanning logic for envcheck.

Walks a project tree, parses env var references and declarations, and
classifies them so callers can detect drift.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

# ── File-type dispatch ────────────────────────────────────────────
SOURCE_EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".rb"}
TEMPLATE_EXTS = {".yml", ".yaml", ".env", ".env.example", ".env.sample", ".envrc"}
ALL_SCAN_EXTS = SOURCE_EXTS | {".yml", ".yaml"}

ENV_DECL_FILES = {".env", ".env.example", ".env.sample", ".envrc"}

# Skip noisy directories
SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "__pycache__", ".venv", "venv",
    "env", ".tox", "dist", "build", ".mypy_cache", ".pytest_cache",
    ".next", ".nuxt", "target", "vendor", ".idea", ".vscode",
}

# ── Regex patterns ────────────────────────────────────────────────
# Python: os.environ["X"], os.environ.get("X"), os.getenv("X")
PY_PATTERNS = [
    re.compile(r"""os\.environ(?:\.get)?\s*\(\s*['"]([A-Z_][A-Z0-9_]*)['"]"""),
    re.compile(r"""os\.environ\s*\[\s*['"]([A-Z_][A-Z0-9_]*)['"]"""),
    re.compile(r"""os\.getenv\s*\(\s*['"]([A-Z_][A-Z0-9_]*)['"]"""),
]

# JS/TS: process.env.X, process.env["X"]
JS_PATTERNS = [
    re.compile(r"""process\.env\.([A-Za-z_][A-Za-z0-9_]*)"""),
    re.compile(r"""process\.env\s*\[\s*['"]([A-Za-z_][A-Za-z0-9_]*)['"]\s*\]"""),
]

# Ruby: ENV["X"], ENV.fetch("X")
RB_PATTERNS = [
    re.compile(r"""ENV(?:\.fetch)?\s*\[\s*['"]([A-Za-z_][A-Za-z0-9_]*)['"]\s*\]"""),
    re.compile(r"""ENV\.fetch\s*\(\s*['"]([A-Za-z_][A-Za-z0-9_]*)['"]"""),
]

# YAML / shell: ${VAR} or $VAR (uppercase, snakey)
YAML_TEMPLATE = re.compile(r"""\$\{([A-Z_][A-Z0-9_]*)\}|\$([A-Z_][A-Z0-9_]*)""")

# .env file: KEY=value (KEY is uppercase snake by convention)
ENV_DECL = re.compile(r"""^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=""", re.MULTILINE)


@dataclass
class ScanResult:
    """Result of scanning a project for env var drift."""
    used: set[str] = field(default_factory=set)
    declared: set[str] = field(default_factory=set)
    used_locations: dict[str, list[str]] = field(default_factory=dict)
    declared_locations: dict[str, list[str]] = field(default_factory=dict)

    @property
    def undeclared(self) -> set[str]:
        """Used in code but not declared in any .env / .env.example."""
        return self.used - self.declared

    @property
    def unused(self) -> set[str]:
        """Declared in .env but never referenced in code."""
        return self.declared - self.used

    @property
    def ok(self) -> set[str]:
        """Declared AND used."""
        return self.used & self.declared


def _rel(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def _iter_files(root: Path) -> Iterable[Path]:
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        # Skip any path component in SKIP_DIRS
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.suffix in ALL_SCAN_EXTS or p.name in ENV_DECL_FILES:
            yield p


def _scan_file(path: Path, root: Path) -> tuple[set[str], set[str]]:
    """Return (used, declared) var names found in this file."""
    used: set[str] = set()
    declared: set[str] = set()
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return used, declared

    # Declarations
    if path.name in ENV_DECL_FILES:
        for m in ENV_DECL.finditer(text):
            declared.add(m.group(1))

    # Usages
    if path.suffix == ".py":
        for pat in PY_PATTERNS:
            for m in pat.finditer(text):
                used.add(m.group(1))
    elif path.suffix in {".js", ".jsx", ".ts", ".tsx"}:
        for pat in JS_PATTERNS:
            for m in pat.finditer(text):
                used.add(m.group(1))
    elif path.suffix == ".rb":
        for pat in RB_PATTERNS:
            for m in pat.finditer(text):
                used.add(m.group(1))
    elif path.suffix in {".yml", ".yaml"}:
        for m in YAML_TEMPLATE.finditer(text):
            used.add(m.group(1) or m.group(2))

    return used, declared


def scan(root: Path | str) -> ScanResult:
    """Scan a project directory and return drift classification."""
    root = Path(root).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Path does not exist: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {root}")

    result = ScanResult()
    for path in _iter_files(root):
        used, declared = _scan_file(path, root)
        rel = _rel(path, root)
        for v in used:
            result.used.add(v)
            result.used_locations.setdefault(v, []).append(rel)
        for v in declared:
            result.declared.add(v)
            result.declared_locations.setdefault(v, []).append(rel)

    return result
