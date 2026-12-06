#!/usr/bin/env python3
"""
三层渐进式文档看护（Deslop & Three-Layer Gate）自动化检查脚本。
仅使用 Python 3 标准库，由 docs_gate.json 驱动，强制执行以下门禁：
1. [死链与锚点门禁]：检查本地相对路径、file://、#标题锚点是否真实存在；禁止本地 #L 行号锚点。
2. [分层行数上限门禁]：按 Layer 0 / Portal / Layer 1 / Layer 2 分层校验最大行数，Layer 3 与归档层豁免。
3. [防膨胀越级拓扑门禁]：禁止 Layer 0 门面文件直接链接下层明细目录（allow_layer0_prefixes 除外）。
4. [入口可达性与 Layer 2 入池门禁]：所有受护文档须从 Layer 0 可达；Layer 2 方案文档须在索引中注册。
5. [中英文双语配对规格门禁]：可选检查 *_zh.md 与 *_en.md 的行数、标题数与表格行数一致性。
6. [YAML 状态头门禁]：配置的文档集合必须具备统一 front matter，kind/status 枚举与取代关系必须有效。
7. [状态总表门禁]：docs/state/status.md 由 --write-status 生成，默认运行必须与重新生成结果一致。
8. [代码路径门禁]：反引号中的仓库路径必须存在；或有 code_ref 标签且该标签中存在同路径（可开关）。
9. [实验台账门禁]：台账中的 archive/paused 标签必须可解析，outputs 清单路径必须存在；空表放行。
10. [字节与单行字符上限门禁]：按层校验单文件字节数与单行字符数，byte_overrides 可按文件收紧。
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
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
    "allow_layer0_prefixes": ["docs/state"],
    "layer1_state_dir": "docs/state",
    "state_dir": "docs/state",
    "status_file": "docs/state/status.md",
    "experiments_ledger": "docs/state/experiments.md",
    "line_limits": {
        "LAYER0": 90,
        "INDEX_PORTAL": 180,
        "LAYER1_SPEC": 280,
        "LAYER2_POOL": 320,
    },
    # 体积门禁：字节上限与单行字符上限（None/缺省层表示豁免）；byte_overrides 按文件覆盖字节上限
    "byte_limits": {
        "LAYER0": 8192,
        "INDEX_PORTAL": 12288,
        "LAYER1_SPEC": 16384,
        "LAYER2_POOL": 24576,
    },
    "line_char_limits": {
        "LAYER0": 200,
        "INDEX_PORTAL": 300,
        "LAYER1_SPEC": 800,
        "LAYER2_POOL": 1200,
    },
    "byte_overrides": {"AGENTS.md": 3072, "docs/INDEX.md": 8192},
    # 规范目录（guides）按门户层计量
    "guides_dir": "docs/guides",
    # 归档层：front matter 的 kind/status 同时命中时豁免体积门禁（仍做链接与可达性检查）
    "archive_kinds": ["spec", "raw"],
    "archive_statuses": ["completed", "superseded"],
    # Layer 2 拆分后的细节层目录（scripts/split_doc.py 写入此处）
    "layer3_details_dir": "docs/raw/details",
    "enable_bilingual_pair_check": True,
    "forbid_line_anchors": True,
    # YAML front matter 门禁：命中以下 glob 的文档必须具备统一状态头
    "front_matter_globs": [
        "docs/ideas/*.md",
        "docs/raw/**/*.md",
        "docs/research/*.md",
        "docs/experiments/*.md",
        "docs/state/*.md",
        "draft.md",
    ],
    "front_matter_required_keys": [
        "id",
        "kind",
        "status",
        "supersedes",
        "superseded_by",
        "aliases",
        "evidence",
        "updated",
    ],
    "front_matter_kind_enum": ["spec", "research", "idea", "experiment", "raw"],
    "front_matter_status_enum": [
        "active",
        "running",
        "paused",
        "completed",
        "superseded",
        "rejected",
        "reference",
    ],
    # 反引号仓库路径门禁
    "enable_repo_path_gate": True,
    "repo_path_prefixes": ["docs", "src", "scripts", "tests"],
    "repo_path_extensions": [".md", ".py", ".yaml", ".json"],
    # 实验台账门禁
    "enable_experiments_ledger_gate": True,
    "ledger_tag_pattern": "(?:archive|paused)/[^`|\\s]+",
    "ledger_manifest_pattern": "archives/manifests/[^`|\\s]+\\.sha256",
}

LINK_PATTERN = re.compile(r"!?\[([^\]]*)\]\(([^)]+)\)")
HEADING_PATTERN = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
LINE_ANCHOR_PATTERN = re.compile(r"^L(\d+)(?:-L?(\d+))?$")
FRONT_MATTER_KEY_PATTERN = re.compile(r"^([A-Za-z_]+):\s*(.*)$")


def load_config(repo_root: Path, config_path: Path | None) -> dict[str, Any]:
    cfg = dict(DEFAULT_CONFIG)
    for dict_key in ("line_limits", "byte_limits", "line_char_limits", "byte_overrides"):
        cfg[dict_key] = dict(DEFAULT_CONFIG[dict_key])
    target = config_path or (repo_root / "docs_gate.json")
    if target.exists():
        loaded = json.loads(target.read_text(encoding="utf-8"))
        for key, value in loaded.items():
            if key in ("line_limits", "byte_limits", "line_char_limits", "byte_overrides") and isinstance(
                value, dict
            ):
                cfg[key].update(value)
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
    guides_dir = cfg.get("guides_dir")
    if resolved in portals or (guides_dir and resolved.parent == (repo_root / guides_dir).resolve()):
        return "INDEX_PORTAL", limits.get("INDEX_PORTAL")

    rel = resolved.relative_to(repo_root)
    raw_parts = _path_parts(cfg["layer3_raw_dir"])
    if rel.parts[: len(raw_parts)] == raw_parts:
        return "LAYER3_RAW", None
    if is_archived(resolved, cfg):
        return "ARCHIVE", None

    state_parts = _path_parts(cfg.get("layer1_state_dir", "")) if cfg.get("layer1_state_dir") else ()
    if state_parts and rel.parts[: len(state_parts)] == state_parts:
        return "LAYER1_SPEC", limits.get("LAYER1_SPEC")

    spec_parts = _path_parts(cfg["layer1_spec_dir"])
    spec_prefix = cfg["layer1_spec_prefix"]
    if rel.parts[: len(spec_parts)] == spec_parts and resolved.name.startswith(spec_prefix):
        return "LAYER1_SPEC", limits.get("LAYER1_SPEC")

    return "LAYER2_POOL", limits.get("LAYER2_POOL")


def is_archived(doc_path: Path, cfg: dict[str, Any]) -> bool:
    """front matter 中 kind ∈ archive_kinds 且 status ∈ archive_statuses 的文档属于归档层。"""
    try:
        meta, _ = extract_front_matter(doc_path)
    except (OSError, UnicodeDecodeError):
        return False
    return (
        bool(meta)
        and meta.get("kind") in set(cfg.get("archive_kinds", []))
        and meta.get("status") in set(cfg.get("archive_statuses", []))
    )


def size_violations(
    layer_name: str, rel_doc: str, text: str, cfg: dict[str, Any], byte_limit: int | None = None
) -> list[str]:
    """纯函数：按层检查单文件字节数与单行字符数，返回违规说明（行数由调用方检查）。"""
    errors: list[str] = []
    byte_cap = byte_limit if byte_limit is not None else cfg.get("byte_limits", {}).get(layer_name)
    n_bytes = len(text.encode("utf-8"))
    if byte_cap is not None and n_bytes > byte_cap:
        errors.append(
            f"[字节超限门禁 ({layer_name})] {rel_doc} -> 当前 {n_bytes} B，超过上限 {byte_cap} B。"
            f"请精简，或用 scripts/split_doc.py 把细节下沉至 {cfg.get('layer3_details_dir', 'docs/raw/details')}/。"
        )
    char_cap = cfg.get("line_char_limits", {}).get(layer_name)
    if char_cap is not None:
        in_fence = False
        for line_no, line in enumerate(text.splitlines(), start=1):
            if line.strip().startswith(("```", "~~~")):
                in_fence = not in_fence
                continue
            if not in_fence and len(line) > char_cap:
                errors.append(
                    f"[单行超长门禁 ({layer_name})] {rel_doc}:{line_no} -> 当前 {len(line)} 字符，"
                    f"超过该层单行上限 {char_cap} 字符。"
                )
    return errors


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


# ---------------------------------------------------------------------------
# YAML front matter（状态头）解析与校验
# ---------------------------------------------------------------------------


def state_layer_enabled(repo_root: Path, cfg: dict[str, Any]) -> bool:
    """状态层（docs/state/）是否存在；不存在时跳过状态类门禁。"""
    return (repo_root / cfg.get("state_dir", "docs/state")).is_dir()


def front_matter_required(path: Path, repo_root: Path, cfg: dict[str, Any]) -> bool:
    """按配置的 glob 集合判断文档是否必须具备 front matter。"""
    resolved = path.resolve()
    rel = resolved.relative_to(repo_root).as_posix()
    # Layer 0、门户索引与生成的状态总表不要求状态头
    excluded = set(cfg["layer0_docs"]) | set(cfg["portal_and_index_docs"])
    excluded.add(cfg.get("status_file", "docs/state/status.md"))
    if rel in excluded:
        return False
    for pattern in cfg.get("front_matter_globs", []):
        for match in repo_root.glob(pattern):
            if match.resolve() == resolved:
                return True
    return False


def collect_front_matter_docs(repo_root: Path, cfg: dict[str, Any]) -> list[Path]:
    docs: set[Path] = set()
    for pattern in cfg.get("front_matter_globs", []):
        for match in repo_root.glob(pattern):
            if match.is_file() and front_matter_required(match, repo_root, cfg):
                docs.add(match.resolve())
    return sorted(docs)


def parse_inline_list(value: str) -> list[str]:
    value = value.strip()
    if not (value.startswith("[") and value.endswith("]")):
        return []
    inner = value[1:-1].strip()
    if not inner:
        return []
    items: list[str] = []
    for part in inner.split(","):
        item = part.strip()
        if len(item) >= 2 and item[0] == item[-1] and item[0] in {'"', "'"}:
            item = item[1:-1]
        items.append(item)
    return items


def extract_front_matter(md_path: Path) -> tuple[dict[str, object] | None, str]:
    """返回 (front matter dict, 错误说明)。只解析单行 YAML 子集（标量与行内列表）。"""
    lines = md_path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        return None, "missing"
    end = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end = idx
            break
    if end is None:
        return None, "unclosed"
    meta: dict[str, object] = {}
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = FRONT_MATTER_KEY_PATTERN.match(line)
        if not m:
            return None, f"unsupported line: {line}"
        key, raw = m.group(1), m.group(2).strip()
        if raw.startswith("["):
            meta[key] = parse_inline_list(raw)
        else:
            if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in {'"', "'"}:
                raw = raw[1:-1]
            meta[key] = raw
    return meta, ""


def validate_front_matter(
    repo_root: Path, cfg: dict[str, Any]
) -> tuple[list[str], dict[Path, dict[str, object]]]:
    errors: list[str] = []
    metas: dict[Path, dict[str, object]] = {}
    required_keys = set(cfg.get("front_matter_required_keys", []))
    kind_enum = set(cfg.get("front_matter_kind_enum", []))
    status_enum = set(cfg.get("front_matter_status_enum", []))
    check_supersede = state_layer_enabled(repo_root, cfg)

    for doc in collect_front_matter_docs(repo_root, cfg):
        rel_doc = doc.relative_to(repo_root)
        meta, err = extract_front_matter(doc)
        if meta is None:
            errors.append(
                f"[YAML 状态头缺失] {rel_doc} -> 必须在文件顶部提供统一 front matter（{err}）。"
            )
            continue
        metas[doc] = meta
        missing = sorted(required_keys - set(meta))
        if missing:
            errors.append(
                f"[YAML 状态头缺键] {rel_doc} -> 缺少必需键: {', '.join(missing)}。"
            )
        kind = str(meta.get("kind", ""))
        status = str(meta.get("status", ""))
        if kind_enum and kind not in kind_enum:
            errors.append(
                f"[YAML kind 枚举错误] {rel_doc} -> kind='{kind}'，允许值: {sorted(kind_enum)}。"
            )
        if status_enum and status not in status_enum:
            errors.append(
                f"[YAML status 枚举错误] {rel_doc} -> status='{status}'，允许值: {sorted(status_enum)}。"
            )
        for key in ("supersedes", "superseded_by", "aliases", "evidence"):
            if key in meta and not isinstance(meta[key], list):
                errors.append(f"[YAML 类型错误] {rel_doc} -> {key} 必须是行内列表。")
        if check_supersede:
            superseded_by = meta.get("superseded_by", [])
            if isinstance(superseded_by, list) and (status == "superseded") != bool(superseded_by):
                errors.append(
                    f"[YAML 取代状态不一致] {rel_doc} -> status='superseded' 当且仅当 superseded_by 非空。"
                )

    if check_supersede:
        for doc, meta in metas.items():
            rel_doc = doc.relative_to(repo_root).as_posix()
            for key, inverse in (("supersedes", "superseded_by"), ("superseded_by", "supersedes")):
                values = meta.get(key, [])
                if not isinstance(values, list):
                    continue
                for target in values:
                    target_path = (repo_root / str(target)).resolve()
                    if not target_path.exists():
                        errors.append(
                            f"[YAML 取代目标不存在] {rel_doc} -> {key} 目标不存在: {target}。"
                        )
                        continue
                    target_meta = metas.get(target_path)
                    if target_meta is None:
                        errors.append(
                            f"[YAML 取代目标无状态头] {rel_doc} -> {key} 目标缺少 front matter: {target}。"
                        )
                        continue
                    inverse_values = target_meta.get(inverse, [])
                    if rel_doc not in inverse_values:
                        errors.append(
                            f"[YAML 取代关系不双向] {rel_doc} -> {key} 指向 {target}，但目标 {inverse} 未回指。"
                        )
    return errors, metas


# ---------------------------------------------------------------------------
# 状态总表生成与新鲜度校验
# ---------------------------------------------------------------------------


def render_status_table(
    metas: dict[Path, dict[str, object]], repo_root: Path, cfg: dict[str, Any]
) -> str:
    rows: list[tuple[str, str, str, str, str, str]] = []
    for doc, meta in metas.items():
        rel = doc.relative_to(repo_root).as_posix()
        superseded_by = ", ".join(f"`{x}`" for x in meta.get("superseded_by", [])) or "—"
        rows.append(
            (
                str(meta.get("status", "")),
                str(meta.get("id", "")),
                str(meta.get("kind", "")),
                rel,
                superseded_by,
                str(meta.get("updated", "")),
            )
        )
    out = [
        "<!-- GENERATED FILE: do not hand-edit; run python3 scripts/check_docs.py --write-status -->",
        "",
        "# 文档状态总表（Layer 1 · 自动生成）",
        "",
        "> 本文件由 `python3 scripts/check_docs.py --write-status` 从 YAML front matter 生成；禁止手工编辑。",
        "",
    ]
    status_order = list(cfg.get("front_matter_status_enum", []))
    for status in status_order:
        group = sorted([r for r in rows if r[0] == status], key=lambda r: r[3])
        if not group:
            continue
        out.extend(
            [
                f"## {status}",
                "",
                "| id | kind | status | 文件 | superseded_by | updated |",
                "|---|---|---|---|---|---|",
            ]
        )
        for st, doc_id, kind, rel, superseded_by, updated in group:
            out.append(f"| `{doc_id}` | `{kind}` | `{st}` | `{rel}` | {superseded_by} | `{updated}` |")
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def write_status(repo_root: Path, config_path: Path | None = None) -> int:
    repo_root = repo_root.resolve()
    cfg = load_config(repo_root, config_path)
    fm_errors, fm_metas = validate_front_matter(repo_root, cfg)
    if fm_errors:
        print("无法生成状态总表：YAML front matter 存在错误。", file=sys.stderr)
        for err in fm_errors:
            print(f"  ✗ {err}", file=sys.stderr)
        return 1
    status_file = repo_root / cfg.get("status_file", "docs/state/status.md")
    status_file.parent.mkdir(parents=True, exist_ok=True)
    status_file.write_text(render_status_table(fm_metas, repo_root, cfg), encoding="utf-8")
    print(f"✓ 已生成 {status_file.relative_to(repo_root)}（{len(fm_metas)} 份 YAML 状态文档）。")
    return 0


# ---------------------------------------------------------------------------
# 反引号仓库路径与实验台账门禁
# ---------------------------------------------------------------------------


def _repo_path_regex(cfg: dict[str, Any]) -> re.Pattern[str]:
    prefixes = "|".join(re.escape(p) for p in cfg.get("repo_path_prefixes", []))
    exts = "|".join(re.escape(e.lstrip(".")) for e in cfg.get("repo_path_extensions", []))
    return re.compile(rf"`((?:{prefixes})/[^\s`]+\.(?:{exts}))`")


def git_object_exists(repo_root: Path, spec: str) -> bool:
    return subprocess.run(
        ["git", "cat-file", "-e", spec],
        cwd=repo_root,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ).returncode == 0


def git_rev_exists(repo_root: Path, rev: str) -> bool:
    return subprocess.run(
        ["git", "rev-parse", "--verify", f"{rev}^{{commit}}"],
        cwd=repo_root,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ).returncode == 0


def validate_repo_code_paths(
    repo_root: Path, cfg: dict[str, Any], metas: dict[Path, dict[str, object]]
) -> list[str]:
    errors: list[str] = []
    pattern = _repo_path_regex(cfg)
    docs = collect_active_docs(repo_root, cfg)
    for exempt_rel in cfg["exempt_paths"]:
        p = (repo_root / exempt_rel).resolve()
        if p.exists() and p not in docs:
            docs.append(p)
    for doc in sorted(set(docs)):
        rel_doc = doc.relative_to(repo_root)
        meta = metas.get(doc)
        if meta is None:
            meta, _ = extract_front_matter(doc)
        code_ref = str(meta.get("code_ref", "")) if meta else ""
        for line_no, line in enumerate(doc.read_text(encoding="utf-8").splitlines(), start=1):
            for match in pattern.finditer(line):
                rel_path = match.group(1)
                if any(ch in rel_path for ch in "*{}<>~"):
                    continue
                if (repo_root / rel_path).exists():
                    continue
                if code_ref and git_object_exists(repo_root, f"{code_ref}:{rel_path}"):
                    continue
                errors.append(
                    f"[代码路径不存在] {rel_doc}:{line_no} -> `{rel_path}` 在工作树不存在，"
                    f"且无法通过 code_ref 标签解析。"
                )
    return errors


def validate_experiments_ledger(repo_root: Path, cfg: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    ledger = repo_root / cfg.get("experiments_ledger", "docs/state/experiments.md")
    if not ledger.exists():
        errors.append(
            f"[实验台账缺失] {cfg.get('experiments_ledger')} 不存在；请初始化状态层骨架。"
        )
        return errors
    text = ledger.read_text(encoding="utf-8")
    tags = sorted(set(re.findall(rf"`({cfg['ledger_tag_pattern']})`", text)))
    for tag in tags:
        if not git_rev_exists(repo_root, tag):
            errors.append(
                f"[实验台账标签不存在] {cfg.get('experiments_ledger')} -> `{tag}` 无法解析为提交。"
            )
    manifests = sorted(set(re.findall(rf"`({cfg['ledger_manifest_pattern']})`", text)))
    for manifest in manifests:
        if not (repo_root / manifest).exists():
            errors.append(
                f"[实验台账清单缺失] {cfg.get('experiments_ledger')} -> `{manifest}` 不存在。"
            )
    return errors


def run_all_gates(
    repo_root: Path, config_path: Path | None = None, check_status_freshness: bool = True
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
    allow_prefixes = [_path_parts(p) for p in cfg.get("allow_layer0_prefixes", [])]
    pool_parts = _path_parts(cfg["layer2_pool_dir"])
    forbid_line_anchors = cfg.get("forbid_line_anchors", True)

    def get_file_meta(p: Path) -> tuple[set[str], int]:
        if p not in heading_cache:
            heading_cache[p] = extract_headings_and_lines(p)
        return heading_cache[p]

    # Gate 6: YAML 状态头门禁
    fm_errors, fm_metas = validate_front_matter(repo_root, cfg)
    errors.extend(fm_errors)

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
        # Gate 2b: 分层字节与单行字符上限（与行数共用豁免规则）
        if max_lines is not None:
            override = cfg.get("byte_overrides", {}).get(rel_doc.as_posix())
            errors.extend(
                size_violations(layer_name, rel_doc.as_posix(), doc.read_text(encoding="utf-8"), cfg, override)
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

                # Gate 1c: 本地 #L 行号锚点禁止（行号随编辑漂移，属静默失效源）
                if forbid_line_anchors and anchor and LINE_ANCHOR_PATTERN.match(anchor):
                    errors.append(
                        f"[行号锚点禁用] {rel_doc}:{line_no} -> '{raw_target}'；请改用标题锚点或稳定文档位置。"
                    )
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
                            allowed = any(
                                target_rel.parts[: len(prefix)] == prefix
                                for prefix in allow_prefixes
                            )
                            if not allowed and any(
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
                        slugs, _ = get_file_meta(target_path)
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

    # Gate 8: 反引号仓库路径门禁（可通过 enable_repo_path_gate 关闭）
    if cfg.get("enable_repo_path_gate", True):
        errors.extend(validate_repo_code_paths(repo_root, cfg, fm_metas))

    # 以下状态类门禁仅在状态层（docs/state/）存在时启用
    if state_layer_enabled(repo_root, cfg):
        # Gate 9: 实验台账门禁（空表放行）
        if cfg.get("enable_experiments_ledger_gate", True):
            errors.extend(validate_experiments_ledger(repo_root, cfg))

        # Gate 7: 状态总表新鲜度门禁
        status_file = (repo_root / cfg.get("status_file", "docs/state/status.md")).resolve()
        if check_status_freshness and status_file.exists():
            regenerated = render_status_table(fm_metas, repo_root, cfg)
            current = status_file.read_text(encoding="utf-8")
            if current != regenerated:
                errors.append(
                    "[状态总表过期] docs/state/status.md 与 YAML front matter 重新生成结果不一致；"
                    "请运行 python3 scripts/check_docs.py --write-status。"
                )
        elif check_status_freshness:
            errors.append(
                "[状态总表缺失] docs/state/status.md 不存在；请运行 python3 scripts/check_docs.py --write-status。"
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
    parser.add_argument(
        "--write-status",
        action="store_true",
        help="从全部 YAML front matter 重新生成 docs/state/status.md 后退出",
    )
    args = parser.parse_args(argv)

    if args.write_status:
        return write_status(args.repo_root, args.config)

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
        f"死链/锚点、分层体积（行数/字节/单行）、防越级拓扑、Layer 2 入池、入口可达性、"
        f"YAML 状态头、代码路径与实验台账均正常）。"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
