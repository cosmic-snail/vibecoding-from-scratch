#!/usr/bin/env python3
"""
三层渐进式文档看护（Deslop & Three-Layer Gate）自动化检查脚本。
仅使用 Python 3 标准库，由 docs_gate.json 驱动，强制执行 5 大门禁：
1. [死链与锚点门禁]：检查本地相对路径、file://、#L行号范围、#标题锚点是否真实存在。
2. [分层行数上限门禁]：按 Layer 0 / Portal / Layer 1 / Layer 2 分层校验最大行数，Layer 3 豁免。
3. [防膨胀越级拓扑门禁]：禁止 Layer 0 门面文件直接链接下层明细目录，必须经 docs/INDEX.md 路由。
4. [入口可达性与 Layer 2 入池门禁]：所有受护文档须从 Layer 0 可达；Layer 2 方案文档须在索引中注册。
5. [中英文双语配对规格门禁]：可选检查 *_zh.md 与 *_en.md 的行数、标题数与表格行数一致性。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.parse
from collections import deque
from pathlib import Path
from typing import Any

DEFAULT_CONFIG: dict[str, Any] = {
    "layer0_docs": ["README.md", "AGENTS.md", "ROADMAP.md", "CLAUDE.md"],
    "layer0_facade_docs": ["README.md", "AGENTS.md"],
    "portal_and_index_docs": [
        "docs/INDEX.md",
        "docs/doc_maintenance.md",
        "docs/research/INDEX.md",
    ],
    "research_pool_index": "docs/research/INDEX.md",
    "exempt_paths": ["draft.md"],
    "layer1_spec_prefix": "00_",
    "layer1_spec_dir": "docs/research",
    "layer2_pool_dir": "docs/research",
    "layer3_raw_dir": "docs/raw",
    "forbid_layer0_prefixes": ["docs/research", "docs/raw"],
    "line_limits": {
        "LAYER0": 90,
        "INDEX_PORTAL": 180,
        "LAYER1_SPEC": 280,
        "LAYER2_POOL": 320,
    },
    "enable_bilingual_pair_check": True,
}

LINK_PATTERN = re.compile(r"!?\[([^\]]*)\]\(([^)]+)\)")
HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
LINE_ANCHOR_PATTERN = re.compile(r"^L(\d+)(?:-L?(\d+))?$")


def load_config(repo_root: Path, config_path: Path | None) -> dict[str, Any]:
    cfg = dict(DEFAULT_CONFIG)
    cfg["line_limits"] = dict(DEFAULT_CONFIG["line_limits"])
    target = config_path or (repo_root / "docs_gate.json")
    if target.exists():
        loaded = json.loads(target.read_text(encoding="utf-8"))
        for key, value in loaded.items():
            if key == "line_limits" and isinstance(value, dict):
                cfg["line_limits"].update(value)
            else:
                cfg[key] = value
    return cfg


def github_slugify(heading_text: str) -> str:
    text = heading_text.strip().lower()
    text = re.sub(r"[^\w\u4e00-\u9fff\s-]", "", text)
    text = re.sub(r"\s+", "-", text)
    return text


def _path_parts(rel_str: str) -> tuple[str, ...]:
    return Path(rel_str).parts


def classify_doc_layer(
    doc_path: Path, repo_root: Path, cfg: dict[str, Any]
) -> tuple[str, int | None]:
    resolved = doc_path.resolve()
    exempt = {(repo_root / p).resolve() for p in cfg["exempt_paths"]}
    layer0 = {(repo_root / p).resolve() for p in cfg["layer0_docs"]}
    portals = {(repo_root / p).resolve() for p in cfg["portal_and_index_docs"]}
    limits = cfg["line_limits"]

    if resolved in exempt:
        return "LAYER3_DRAFT", None
    if resolved in layer0:
        return "LAYER0", limits.get("LAYER0")
    if resolved in portals:
        return "INDEX_PORTAL", limits.get("INDEX_PORTAL")

    rel = resolved.relative_to(repo_root)
    raw_parts = _path_parts(cfg["layer3_raw_dir"])
    if rel.parts[: len(raw_parts)] == raw_parts:
        return "LAYER3_RAW", None

    spec_parts = _path_parts(cfg["layer1_spec_dir"])
    spec_prefix = cfg["layer1_spec_prefix"]
    if rel.parts[: len(spec_parts)] == spec_parts and resolved.name.startswith(spec_prefix):
        return "LAYER1_SPEC", limits.get("LAYER1_SPEC")

    return "LAYER2_POOL", limits.get("LAYER2_POOL")


def extract_headings_and_lines(md_path: Path) -> tuple[set[str], int]:
    lines = md_path.read_text(encoding="utf-8").splitlines()
    slugs: set[str] = set()
    in_fence = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = HEADING_PATTERN.match(line)
        if match:
            slugs.add(github_slugify(match.group(2)))
    return slugs, len(lines)


def collect_active_docs(repo_root: Path, cfg: dict[str, Any]) -> list[Path]:
    exempt = {(repo_root / p).resolve() for p in cfg["exempt_paths"]}
    docs: list[Path] = []
    seen: set[Path] = set()
    for rel in cfg["layer0_docs"]:
        p = (repo_root / rel).resolve()
        if p.exists() and p not in exempt and p not in seen:
            docs.append(p)
            seen.add(p)
    docs_dir = repo_root / "docs"
    if docs_dir.exists():
        for md in sorted(docs_dir.rglob("*.md")):
            resolved = md.resolve()
            if resolved not in exempt and resolved not in seen:
                docs.append(resolved)
                seen.add(resolved)
    return docs


def resolve_local_target(
    source_doc: Path, raw_url: str, repo_root: Path
) -> tuple[Path | None, str | None]:
    url = raw_url.strip()
    if url.startswith("<") and url.endswith(">"):
        url = url[1:-1].strip()
    if " " in url and not url.startswith("file://"):
        url = url.split(" ", 1)[0]
    if url.startswith(("http://", "https://", "mailto:", "conversation://")):
        return None, None

    anchor: str | None = None
    if "#" in url:
        path_part, anchor = url.split("#", 1)
        anchor = urllib.parse.unquote(anchor)
    else:
        path_part = url

    path_part = urllib.parse.unquote(path_part)
    if not path_part:
        return source_doc, anchor

    if path_part.startswith("file://"):
        parsed = urllib.parse.urlparse(path_part)
        target_path = Path(urllib.parse.unquote(parsed.path)).resolve()
    elif path_part.startswith("/"):
        target_path = (repo_root / path_part.lstrip("/")).resolve()
    else:
        target_path = (source_doc.parent / path_part).resolve()

    return target_path, anchor


def run_all_gates(
    repo_root: Path, config_path: Path | None = None
) -> tuple[list[str], int]:
    repo_root = repo_root.resolve()
    cfg = load_config(repo_root, config_path)
    active_docs = collect_active_docs(repo_root, cfg)
    errors: list[str] = []
    adjacency: dict[Path, set[Path]] = {doc: set() for doc in active_docs}
    heading_cache: dict[Path, tuple[set[str], int]] = {}

    layer0_docs = [(repo_root / p).resolve() for p in cfg["layer0_docs"]]
    layer0_facade = {(repo_root / p).resolve() for p in cfg["layer0_facade_docs"]}
    research_pool_index = (repo_root / cfg["research_pool_index"]).resolve()
    forbid_prefixes = [_path_parts(p) for p in cfg["forbid_layer0_prefixes"]]
    pool_parts = _path_parts(cfg["layer2_pool_dir"])

    def get_file_meta(p: Path) -> tuple[set[str], int]:
        if p not in heading_cache:
            heading_cache[p] = extract_headings_and_lines(p)
        return heading_cache[p]

    for doc in active_docs:
        rel_doc = doc.relative_to(repo_root)
        layer_name, max_lines = classify_doc_layer(doc, repo_root, cfg)
        _, total_lines = get_file_meta(doc)

        # Gate 2: 分层行数上限检查
        if max_lines is not None and total_lines > max_lines:
            errors.append(
                f"[行数超限门禁 ({layer_name})] {rel_doc} -> 当前 {total_lines} 行，超过该层上限 {max_lines} 行。"
                f"请按渐进式披露原则精简或将原始细节下沉至 Layer 3 ({cfg['layer3_raw_dir']}/)。"
            )

        lines = doc.read_text(encoding="utf-8").splitlines()
        in_fence = False

        for line_no, line in enumerate(lines, start=1):
            stripped = line.strip()
            if stripped.startswith("```") or stripped.startswith("~~~"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue

            for match in LINK_PATTERN.finditer(line):
                raw_target = match.group(2)
                target_path, anchor = resolve_local_target(doc, raw_target, repo_root)
                if target_path is None:
                    continue

                # Gate 1: 死链与锚点检查
                if not target_path.exists():
                    errors.append(
                        f"[死链错误] {rel_doc}:{line_no} -> 链接目标不存在: '{raw_target}' "
                        f"(解析路径: {target_path})"
                    )
                    continue

                if target_path.is_file() and target_path.suffix.lower() == ".md":
                    adjacency.setdefault(doc, set()).add(target_path)

                    # Gate 3a: 防膨胀越级引用检查
                    if doc in layer0_facade:
                        try:
                            target_rel = target_path.relative_to(repo_root)
                            if any(
                                target_rel.parts[: len(prefix)] == prefix
                                for prefix in forbid_prefixes
                            ):
                                errors.append(
                                    f"[越级引用门禁] {rel_doc}:{line_no} -> Layer 0 入口文件禁止直接链接下层明细 '{raw_target}'，"
                                    f"请改为引用全局门户 'docs/INDEX.md' 以防入口膨胀。"
                                )
                        except ValueError:
                            pass

                    if anchor:
                        line_match = LINE_ANCHOR_PATTERN.match(anchor)
                        slugs, tgt_lines = get_file_meta(target_path)
                        if line_match:
                            start_l = int(line_match.group(1))
                            end_l = int(line_match.group(2) or start_l)
                            if start_l < 1 or end_l > tgt_lines or start_l > end_l:
                                errors.append(
                                    f"[行号锚点越界] {rel_doc}:{line_no} -> '{raw_target}' "
                                    f"(目标文件共 {tgt_lines} 行)"
                                )
                        else:
                            target_slug = github_slugify(anchor)
                            if target_slug not in slugs:
                                errors.append(
                                    f"[标题锚点失效] {rel_doc}:{line_no} -> '{raw_target}' "
                                    f"(在 {target_path.name} 中未找到对应标题 '#{anchor}')"
                                )

    # Gate 3b: Layer 2 方案池注册检查
    if research_pool_index.exists():
        pool_linked = adjacency.get(research_pool_index, set())
        for doc in active_docs:
            layer_name, _ = classify_doc_layer(doc, repo_root, cfg)
            rel_doc = doc.relative_to(repo_root)
            if layer_name == "LAYER2_POOL" and rel_doc.parts[: len(pool_parts)] == pool_parts:
                if doc not in pool_linked:
                    errors.append(
                        f"[未入池方案文档] {rel_doc} -> Layer 2 方案文档必须在 '{cfg['research_pool_index']}' 中注册索引。"
                    )

    # Gate 4: 全局入口可达性检查 (BFS from Layer 0)
    visited: set[Path] = set()
    queue: deque[Path] = deque()
    for entry in layer0_docs:
        if entry.exists():
            visited.add(entry)
            queue.append(entry)

    while queue:
        curr = queue.popleft()
        for nxt in adjacency.get(curr, set()):
            if nxt not in visited:
                visited.add(nxt)
                queue.append(nxt)

    for doc in active_docs:
        if doc not in visited:
            rel_orphan = doc.relative_to(repo_root)
            errors.append(
                f"[孤儿文档/入口不可达] {rel_orphan} -> 无法从 Layer 0 根入口通过 docs/INDEX.md 导航到达。"
            )

    # Gate 5: 中英文双语配对规格文档 (*_zh.md vs *_en.md) 结构一致性门禁
    if cfg.get("enable_bilingual_pair_check", True):
        for doc in active_docs:
            if doc.name.endswith("_zh.md"):
                en_doc = doc.with_name(doc.name[:-6] + "_en.md")
                if en_doc.exists():
                    zh_lines = doc.read_text(encoding="utf-8").splitlines()
                    en_lines = en_doc.read_text(encoding="utf-8").splitlines()
                    zh_headings = sum(1 for l in zh_lines if l.startswith("#"))
                    en_headings = sum(1 for l in en_lines if l.startswith("#"))
                    zh_tables = sum(1 for l in zh_lines if l.strip().startswith("|"))
                    en_tables = sum(1 for l in en_lines if l.strip().startswith("|"))
                    if (
                        len(zh_lines) != len(en_lines)
                        or zh_headings != en_headings
                        or zh_tables != en_tables
                    ):
                        errors.append(
                            f"[中英文规格漂移门禁] {doc.name} ({len(zh_lines)}行/{zh_headings}标题/{zh_tables}表行) "
                            f"与 {en_doc.name} ({len(en_lines)}行/{en_headings}标题/{en_tables}表行) 结构不一致！"
                        )

    return errors, len(active_docs)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="三层渐进式文档看护（Deslop & Gate）检查工具")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="仓库根目录（默认自动定位为脚本上级目录）",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="门禁配置文件路径（默认读取 <repo-root>/docs_gate.json）",
    )
    args = parser.parse_args(argv)

    errors, checked_count = run_all_gates(args.repo_root, args.config)
    if errors:
        print("=" * 72, file=sys.stderr)
        print(
            f"文档看护门禁检查失败（共发现 {len(errors)} 处问题，已扫描 {checked_count} 个受护文档）：",
            file=sys.stderr,
        )
        print("=" * 72, file=sys.stderr)
        for err in errors:
            print(f"  ✗ {err}", file=sys.stderr)
        print("-" * 72, file=sys.stderr)
        print("复现命令: python3 scripts/check_docs.py", file=sys.stderr)
        print("看护规范: docs/doc_maintenance.md", file=sys.stderr)
        return 1

    print(
        f"✓ 三层文档看护门禁全部通过（已扫描 {checked_count} 个受护文档："
        f"死链/锚点、分层行数上限、防越级拓扑、Layer 2 入池与入口可达性均正常）。"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
