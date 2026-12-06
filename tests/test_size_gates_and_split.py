#!/usr/bin/env python3
"""字节/单行体积门禁、归档层豁免与 split_doc.py 拆分流程的单元测试（纯 Python 标准库）。"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_docs  # noqa: E402
import split_doc  # noqa: E402
from test_check_docs import copy_template_repo, fm_header, write_idea  # noqa: E402


class TestSizeViolations(unittest.TestCase):
    def setUp(self) -> None:
        self.cfg = check_docs.load_config(REPO_ROOT, None)

    def test_byte_limit_and_override(self) -> None:
        text = "\n".join(["x" * 100] * 90)  # 9090 B，单行长度在各层限内
        self.assertTrue(any("[字节超限门禁" in e for e in check_docs.size_violations("LAYER0", "a.md", text, self.cfg)))
        self.assertEqual(check_docs.size_violations("LAYER2_POOL", "a.md", text, self.cfg), [])
        self.assertTrue(check_docs.size_violations("LAYER2_POOL", "a.md", text, self.cfg, byte_limit=100))

    def test_chinese_counts_three_bytes(self) -> None:
        text = "\n".join(["中" * 100] * 30)  # 3000 字 ≈ 9000 B，行数与单行长度都在 Layer 0 限内
        errors = check_docs.size_violations("LAYER0", "a.md", text, self.cfg)
        self.assertTrue(any("[字节超限门禁" in e for e in errors), errors)

    def test_line_char_limit_skips_code_fences(self) -> None:
        long_line = "y" * 250
        self.assertTrue(check_docs.size_violations("LAYER0", "a.md", long_line, self.cfg))
        fenced = f"```text\n{long_line}\n```\n"
        self.assertEqual(check_docs.size_violations("LAYER0", "a.md", fenced, self.cfg), [])

    def test_exempt_layers_have_no_caps(self) -> None:
        self.assertEqual(check_docs.size_violations("LAYER3_RAW", "a.md", "z" * 99999, self.cfg), [])


class TestSizeGateIntegration(unittest.TestCase):
    def test_agents_override_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            agents = root / "AGENTS.md"
            agents.write_text(agents.read_text(encoding="utf-8") + "\n" + "补充说明。" * 300 + "\n", encoding="utf-8")
            errors, _ = check_docs.run_all_gates(root)
            self.assertTrue(any("[字节超限门禁 (LAYER0)] AGENTS.md" in e for e in errors), errors)

    def test_archived_spec_is_exempt_and_active_idea_is_not(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            big = "\n".join(["长内容行" * 20] * 400)
            spec = root / "docs" / "research" / "00_stage1_spec.md"
            text = spec.read_text(encoding="utf-8")
            body = text[text.index("\n---\n", 4) + 5 :]
            spec.write_text(fm_header("00_stage1_spec", kind="spec", status="completed") + body + big, encoding="utf-8")
            check_docs.write_status(root)
            errors, _ = check_docs.run_all_gates(root)
            self.assertFalse([e for e in errors if "00_stage1_spec" in e], errors)
            layer, _ = check_docs.classify_doc_layer(spec, root.resolve(), check_docs.load_config(root, None))
            self.assertEqual(layer, "ARCHIVE")

            write_idea(root, "huge_idea.md", fm_header("huge_idea") + big)
            check_docs.write_status(root)
            errors, _ = check_docs.run_all_gates(root)
            self.assertTrue(any("huge_idea.md" in e and "超" in e for e in errors), errors)

    def test_guides_are_portal_layer(self) -> None:
        cfg = check_docs.load_config(REPO_ROOT, None)
        guide = REPO_ROOT / "docs" / "guides" / "research_principles.md"
        self.assertEqual(check_docs.classify_doc_layer(guide, REPO_ROOT, cfg)[0], "INDEX_PORTAL")


class TestSplitDoc(unittest.TestCase):
    def test_split_stub_relinks_and_passes_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            rel = "docs/research/01_sample_survey.md"
            src = root / rel
            original = src.read_text(encoding="utf-8")
            headings = [ln for ln in original.splitlines() if ln.startswith(("## ", "### "))]

            dst = split_doc.split_doc(root, src, stub=True, dry_run=False)

            detail = dst.read_text(encoding="utf-8")
            self.assertIn("kind: raw", detail)
            self.assertIn(f'evidence: ["{rel}"]', detail)
            summary = src.read_text(encoding="utf-8")
            self.assertIn("docs/raw/details/01_sample_survey_details.md", summary.split("\n---\n", 1)[0])
            for heading in headings:
                self.assertIn(heading, summary)
            self.assertIn("## 适用边界与局限", summary)
            with self.assertRaises(FileExistsError):
                split_doc.split_doc(root, src, stub=True, dry_run=False)

            # 登记细节层后门禁应全绿（死链、锚点、可达性、状态表）
            idx = root / "docs" / "INDEX.md"
            idx.write_text(
                idx.read_text(encoding="utf-8") + "\n- [细节](raw/details/01_sample_survey_details.md)\n",
                encoding="utf-8",
            )
            check_docs.write_status(root)
            errors, _ = check_docs.run_all_gates(root)
            self.assertEqual(errors, [], errors)

    def test_relink_keeps_external_and_anchors(self) -> None:
        base = Path("/repo/docs/research")
        dst = Path("/repo/docs/raw/details")
        body = "[a](02_x.md#sec) [b](https://e.org/p) [c](#local) [d](../../README.md)"
        out = split_doc.relink(body, base, dst)
        self.assertIn("[a](../../research/02_x.md#sec)", out)
        self.assertIn("[b](https://e.org/p)", out)
        self.assertIn("[c](#local)", out)
        self.assertIn("[d](../../../README.md)", out)


if __name__ == "__main__":
    unittest.main()
