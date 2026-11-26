#!/usr/bin/env python3
"""三层文档门禁脚本与冷启动初始化脚本的自动化单元测试（纯 Python 标准库）。"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import check_docs  # noqa: E402
import init_project  # noqa: E402


def copy_template_repo(dst: Path) -> Path:
    shutil.copytree(
        REPO_ROOT,
        dst,
        ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", ".DS_Store"),
    )
    return dst


class TestDocsGateAndInit(unittest.TestCase):
    def test_template_repo_passes_all_gates(self) -> None:
        errors, checked = check_docs.run_all_gates(REPO_ROOT)
        self.assertEqual(errors, [], f"模板仓自身门禁失败: {errors}")
        self.assertGreaterEqual(checked, 10)

    def test_gate1_dead_link_and_bad_anchors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            spec = root / "docs" / "research" / "00_stage1_spec.md"
            spec.write_text(
                spec.read_text(encoding="utf-8")
                + "\n[死链](not_exists.md)"
                + "\n[越界行号](01_sample_survey.md#L1-L9999)"
                + "\n[坏锚点](01_sample_survey.md#不存在的标题)\n",
                encoding="utf-8",
            )
            errors, _ = check_docs.run_all_gates(root)
            joined = "\n".join(errors)
            self.assertIn("[死链错误]", joined)
            self.assertIn("[行号锚点越界]", joined)
            self.assertIn("[标题锚点失效]", joined)

    def test_gate2_line_limit_and_layer3_exempt(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            readme = root / "README.md"
            readme.write_text(
                readme.read_text(encoding="utf-8") + "\n" + ("extra\n" * 100),
                encoding="utf-8",
            )
            raw_log = root / "docs" / "raw" / "sample_probe_log.md"
            raw_log.write_text(
                raw_log.read_text(encoding="utf-8") + "\n" + ("log line\n" * 500),
                encoding="utf-8",
            )
            errors, _ = check_docs.run_all_gates(root)
            joined = "\n".join(errors)
            self.assertIn("[行数超限门禁 (LAYER0)]", joined)
            self.assertNotIn("sample_probe_log.md", joined)

    def test_gate3a_layer0_cross_layer_link_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            readme = root / "README.md"
            readme.write_text(
                readme.read_text(encoding="utf-8")
                + "\n[越级直连](docs/research/01_sample_survey.md)\n",
                encoding="utf-8",
            )
            errors, _ = check_docs.run_all_gates(root)
            self.assertTrue(any("[越级引用门禁]" in e for e in errors), errors)

    def test_gate3b_and_gate4_unregistered_and_orphan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            new_survey = root / "docs" / "research" / "02_unregistered.md"
            new_survey.write_text("# 未注册调研\n", encoding="utf-8")
            errors, _ = check_docs.run_all_gates(root)
            joined = "\n".join(errors)
            self.assertIn("[未入池方案文档]", joined)
            self.assertIn("[孤儿文档/入口不可达]", joined)

    def test_gate5_bilingual_pair_drift_and_toggle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            zh = root / "docs" / "research" / "00_demo_zh.md"
            en = root / "docs" / "research" / "00_demo_en.md"
            zh.write_text("# 标题\n内容\n", encoding="utf-8")
            en.write_text("# Title\nLine 1\nLine 2\n", encoding="utf-8")
            idx = root / "docs" / "INDEX.md"
            idx.write_text(
                idx.read_text(encoding="utf-8")
                + "\n- [zh](research/00_demo_zh.md) / [en](research/00_demo_en.md)\n",
                encoding="utf-8",
            )
            errors, _ = check_docs.run_all_gates(root)
            self.assertTrue(any("[中英文规格漂移门禁]" in e for e in errors), errors)

            # 关闭开关后应放行
            cfg_path = root / "docs_gate.json"
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            cfg["enable_bilingual_pair_check"] = False
            cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
            errors_after, _ = check_docs.run_all_gates(root)
            self.assertEqual(errors_after, [])

    def test_init_project_both_profiles_pass_gate(self) -> None:
        for profile in ("research", "general"):
            with self.subTest(profile=profile):
                with tempfile.TemporaryDirectory() as tmp:
                    root = copy_template_repo(Path(tmp) / f"proj_{profile}")
                    rc = init_project.main(
                        [
                            "--repo-root",
                            str(root),
                            "--name",
                            "DemoLab",
                            "--summary",
                            "用于端到端验收的示例项目",
                            "--profile",
                            profile,
                        ]
                    )
                    self.assertEqual(rc, 0)
                    readme_text = (root / "README.md").read_text(encoding="utf-8")
                    self.assertIn("# DemoLab", readme_text)
                    self.assertNotIn("agent-doc-kit", readme_text)
                    agents_text = (root / "AGENTS.md").read_text(encoding="utf-8")
                    if profile == "general":
                        self.assertNotIn("科研构思", agents_text)
                        self.assertNotIn("](../../", agents_text)
                    else:
                        self.assertIn("科研构思", agents_text)


if __name__ == "__main__":
    unittest.main()
