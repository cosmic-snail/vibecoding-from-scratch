#!/usr/bin/env python3
"""静态契约：把 AGENTS.md §3 的"禁止硬编码绝对路径"变成可执行检查（纯 Python 标准库）。"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCAN_DIRS = ("src", "configs", "scripts", "tests")
SCAN_SUFFIXES = {".py", ".yaml", ".yml", ".json", ".toml", ".md", ".sh", ".txt"}
SKIP_PARTS = {"__pycache__", ".pytest_cache", ".ruff_cache"}

# 用户目录绝对路径、Windows 用户目录，或作为路径起点的 "~/"。
HARDCODED_PATH = re.compile(
    r"""(/Users/[A-Za-z0-9._-]+|/home/[A-Za-z0-9._-]+|[A-Za-z]:\\\\?Users|(?:^|[\s"'`=(,])~/)"""
)


def find_hardcoded_paths(text: str) -> list[tuple[int, str]]:
    """返回 text 中每处硬编码绝对路径的 (行号, 命中串)。"""
    hits: list[tuple[int, str]] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        for match in HARDCODED_PATH.finditer(line):
            hits.append((line_no, match.group(0).strip()))
    return hits


def scanned_files(repo_root: Path = REPO_ROOT) -> list[Path]:
    files: list[Path] = []
    for rel in SCAN_DIRS:
        base = repo_root / rel
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_file() and path.suffix in SCAN_SUFFIXES and not SKIP_PARTS & set(path.parts):
                files.append(path)
    return files


class HardcodedPathScannerTest(unittest.TestCase):
    def test_scanner_catches_violations(self) -> None:
        for text in (
            'ROOT = "/Users/alice/project"',
            "data_dir: /home/bob/data",
            'p = Path("~/cache")',
            r'w = "C:\\Users\\carol"',
        ):
            with self.subTest(text=text):
                self.assertTrue(find_hardcoded_paths(text), text)

    def test_scanner_ignores_relative_and_urls(self) -> None:
        for text in (
            "ROOT = Path(__file__).resolve().parent",
            'url = "https://example.org/a~/b"',
            'p = "outputs/run"',
        ):
            with self.subTest(text=text):
                self.assertFalse(find_hardcoded_paths(text), text)

    def test_repo_has_no_hardcoded_absolute_paths(self) -> None:
        this_file = Path(__file__).resolve()
        offenders = [
            f"{path.relative_to(REPO_ROOT)}:{line_no}: {hit}"
            for path in scanned_files()
            if path.resolve() != this_file
            for line_no, hit in find_hardcoded_paths(path.read_text(encoding="utf-8", errors="replace"))
        ]
        self.assertFalse(offenders, "硬编码绝对路径（请改用配置、环境变量或相对路径）:\n" + "\n".join(offenders))


if __name__ == "__main__":
    unittest.main()
