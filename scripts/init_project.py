#!/usr/bin/env python3
"""
agent-doc-kit 零依赖冷启动初始化脚本。
一键将模板仓定制为你的新项目：
1. 替换文档与 CI 中的模板项目名（agent-doc-kit）与简介占位符；
2. 按需选择规范模式：research（科研增强版，默认）或 general（通用软件工程版）；
3. 可选安装本地 Git pre-commit 门禁钩子；
4. 自动执行一次 check_docs.py 门禁自检，确保冷启动即通过。
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

TEMPLATE_PROJECT_TOKEN = "agent-doc-kit"
TEMPLATE_SUMMARY_TOKEN = "面向 AI Agent 协作的三层渐进式文档管理与人机对齐冷启动模板仓"

TEXT_TARGET_PATHS = [
    "README.md",
    "ROADMAP.md",
    "AGENTS.md",
    "docs/INDEX.md",
    "docs/doc_maintenance.md",
    "docs/research/INDEX.md",
    ".github/workflows/docs_check.yml",
]


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="初始化新项目文档框架与人机交互规范")
    parser.add_argument("--name", type=str, default=None, help="新项目名称（例如 MyAwesomeLab）")
    parser.add_argument("--summary", type=str, default=None, help="一句话项目简介")
    parser.add_argument(
        "--profile",
        choices=["research", "general"],
        default=None,
        help="规范模式：research（科研增强版）或 general（通用工程版）",
    )
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="目标仓库根目录（默认为脚本上级目录）",
    )
    parser.add_argument(
        "--install-hooks",
        action="store_true",
        help="初始化后自动安装本地 Git pre-commit 钩子",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="仅预览变更，不写入文件",
    )
    return parser.parse_args(argv)


def prompt_if_missing(args: argparse.Namespace) -> tuple[str, str, str]:
    name = args.name
    if not name:
        name = input("请输入新项目名称（例如 MyProject）: ").strip()
    if not name:
        raise ValueError("项目名称不能为空。")

    summary = args.summary
    if summary is None:
        raw = input(f"请输入 {name} 的一句话简介（直接回车使用默认描述）: ").strip()
        summary = raw or f"{name} 项目代码仓（采用三层渐进式文档管理与人机对齐协作规范）"

    profile = args.profile
    if not profile:
        raw_profile = input("请选择 AGENTS.md 规范模式 [research/general]（默认 research）: ").strip().lower()
        profile = raw_profile if raw_profile in {"research", "general"} else "research"

    return name, summary, profile


def initialize_project(
    repo_root: Path,
    name: str,
    summary: str,
    profile: str,
    install_hooks: bool = False,
    dry_run: bool = False,
) -> list[str]:
    repo_root = repo_root.resolve()
    changed_files: list[str] = []

    if profile == "general":
        general_src = repo_root / "docs" / "templates" / "AGENTS.general.md"
        agents_dst = repo_root / "AGENTS.md"
        if not general_src.exists():
            raise FileNotFoundError(f"未找到通用版模板: {general_src}")
        changed_files.append("AGENTS.md (切换为 general 通用工程版)")
        if not dry_run:
            general_text = general_src.read_text(encoding="utf-8").replace("](../../", "](")
            agents_dst.write_text(general_text, encoding="utf-8")

    for rel in TEXT_TARGET_PATHS:
        target = repo_root / rel
        if not target.exists():
            continue
        original = target.read_text(encoding="utf-8")
        updated = original.replace(TEMPLATE_SUMMARY_TOKEN, summary).replace(
            TEMPLATE_PROJECT_TOKEN, name
        )
        if updated != original:
            changed_files.append(rel)
            if not dry_run:
                target.write_text(updated, encoding="utf-8")

    if install_hooks and not dry_run:
        hook_script = repo_root / "scripts" / "install_hooks.sh"
        if (repo_root / ".git").exists() and hook_script.exists():
            subprocess.run(["bash", str(hook_script)], check=True)
        else:
            print("⚠ 未检测到 .git 目录，跳过 pre-commit 钩子安装（请先执行 git init 后运行 bash scripts/install_hooks.sh）。")

    return changed_files


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        name, summary, profile = prompt_if_missing(args)
    except (ValueError, EOFError) as exc:
        print(f"✗ 初始化中止: {exc}", file=sys.stderr)
        return 1

    changed = initialize_project(
        repo_root=args.repo_root,
        name=name,
        summary=summary,
        profile=profile,
        install_hooks=args.install_hooks,
        dry_run=args.dry_run,
    )

    mode_tag = "[DRY-RUN] " if args.dry_run else ""
    print(f"✓ {mode_tag}项目初始化完成: name={name}, profile={profile}")
    for item in changed:
        print(f"  - 已更新: {item}")

    if not args.dry_run:
        check_script = args.repo_root / "scripts" / "check_docs.py"
        if check_script.exists():
            res = subprocess.run(
                [sys.executable, str(check_script), "--repo-root", str(args.repo_root)],
                check=False,
            )
            return res.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
