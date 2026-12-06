#!/usr/bin/env python3
"""把超限的 Layer 2 文档拆成"摘要 + 细节层"（纯 Python 标准库）。

用法：
    python3 scripts/split_doc.py docs/research/01_xxx.md [--stub] [--dry-run]

行为：
1. 原文正文（front matter 之后）原样迁移到 <layer3_details_dir>/<id>_details.md，
   只重算相对链接；细节层 front matter 为 kind: raw / status: reference，evidence 指回摘要。
2. 原路径的 front matter 中 evidence 追加细节层路径，updated 改为今天。
3. 加 --stub 时，原路径正文改写为摘要骨架：保留 H1 与全部 H2/H3 标题（入站锚点不失效），
   并追加"适用边界与局限"一节，供人工或 Agent 填写；不加时原路径正文保持不变，需自行改写。
拆分后运行 python3 scripts/check_docs.py --write-status && python3 scripts/check_docs.py。
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_docs  # noqa: E402

LINK = re.compile(r"(!?\[[^\]]*\]\()([^)\s]+)(\))")
EXTERNAL = re.compile(r"^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|#)")


def split_front_matter(text: str) -> tuple[str, str]:
    if not text.startswith("---\n"):
        return "", text
    end = text.index("\n---\n", 4)
    return text[: end + 5], text[end + 5 :]


def relink(body: str, src_dir: Path, dst_dir: Path) -> str:
    def _sub(match: re.Match[str]) -> str:
        url = match.group(2)
        if EXTERNAL.match(url):
            return match.group(0)
        path, sep, anchor = url.partition("#")
        new = os.path.relpath((src_dir / path).resolve(), dst_dir)
        return f"{match.group(1)}{new}{sep}{anchor}{match.group(3)}"

    return LINK.sub(_sub, body)


def update_source_front_matter(fm: str, details_rel: str, today: str) -> str:
    if not fm:
        return fm

    def _evidence(match: re.Match[str]) -> str:
        items = check_docs.parse_inline_list(match.group(1))
        if details_rel not in items:
            items.append(details_rel)
        return "evidence: [" + ", ".join(f'"{i}"' for i in items) + "]"

    fm = re.sub(r"^evidence:\s*(.*)$", _evidence, fm, count=1, flags=re.M)
    return re.sub(r"^updated:.*$", f"updated: {today}", fm, count=1, flags=re.M)


def build_stub(body: str, details_link: str) -> str:
    out: list[str] = []
    in_fence = False
    for line in body.splitlines():
        if line.strip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if line.startswith("# "):
            out += [line, "", f"Layer 2 摘要。推导、原始表格与逐项证据见 **[细节层]({details_link})**；本页数字均出自细节层同名小节。", ""]
        elif line.startswith(("## ", "### ")):
            out += [line, "", "<!-- 用 3–8 行写结论、关键数字与取舍；保留本标题以免入站锚点失效 -->", ""]
    out += ["## 适用边界与局限", "", "<!-- 列出待验证项、外推边界与已知缺口 -->", ""]
    return "\n".join(out)


def split_doc(repo_root: Path, src: Path, stub: bool, dry_run: bool) -> Path:
    repo_root, src = repo_root.resolve(), src.resolve()
    cfg = check_docs.load_config(repo_root, None)
    details_dir = repo_root / cfg.get("layer3_details_dir", "docs/raw/details")
    dst = details_dir / f"{src.stem}_details.md"
    if dst.exists():
        raise FileExistsError(f"细节层已存在: {dst.relative_to(repo_root)}")
    today = dt.date.today().isoformat()
    src_fm, body = split_front_matter(src.read_text(encoding="utf-8"))
    rel_src = src.relative_to(repo_root).as_posix()
    rel_dst = dst.relative_to(repo_root).as_posix()

    detail_body = relink(body, src.parent, dst.parent)
    note = (
        f"\n> **细节层（Layer 3）**：[{src.name}]({os.path.relpath(src, dst.parent)}) 拆分前的完整正文"
        f"（{today} 原样迁移，仅重算相对链接）。结论以摘要为入口，推导与逐项证据以本文件为准。\n"
    )
    lines = detail_body.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if line.startswith("# "):
            lines.insert(i + 1, note)
            break
    detail_fm = (
        f"---\nid: {src.stem}_details\nkind: raw\nstatus: reference\nsupersedes: []\nsuperseded_by: []\n"
        f'aliases: []\nevidence: ["{rel_src}"]\nupdated: {today}\n---\n'
    )
    new_src = update_source_front_matter(src_fm, rel_dst, today)
    new_src += build_stub(body, os.path.relpath(dst, src.parent)) if stub else body

    if not dry_run:
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(detail_fm + "".join(lines), encoding="utf-8")
        src.write_text(new_src, encoding="utf-8")
    return dst


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("doc", help="待拆分文档（相对仓库根目录）")
    parser.add_argument("--repo-root", default=str(Path(__file__).resolve().parent.parent))
    parser.add_argument("--stub", action="store_true", help="把原路径正文改写为摘要骨架")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    repo_root = Path(args.repo_root).resolve()
    src = (repo_root / args.doc).resolve()
    dst = split_doc(repo_root, src, args.stub, args.dry_run)
    print(f"细节层: {dst.relative_to(repo_root)}；下一步：在两级索引登记细节层并运行 check_docs.py --write-status")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
