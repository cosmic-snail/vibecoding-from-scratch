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


def fm_header(
    doc_id: str,
    kind: str = "idea",
    status: str = "active",
    supersedes: str = "[]",
    superseded_by: str = "[]",
) -> str:
    return (
        "---\n"
        f"id: {doc_id}\n"
        f"kind: {kind}\n"
        f"status: {status}\n"
        f"supersedes: {supersedes}\n"
        f"superseded_by: {superseded_by}\n"
        "aliases: []\n"
        "evidence: []\n"
        "updated: 2026-01-01\n"
        "---\n"
    )


def write_idea(root: Path, name: str, header: str) -> Path:
    """新增一篇带状态头的 Idea 文档并挂入 INDEX，保证可达性与入池性。"""
    doc = root / "docs" / "ideas" / name
    doc.write_text(header + f"\n# {name}\n", encoding="utf-8")
    idx = root / "docs" / "INDEX.md"
    idx.write_text(
        idx.read_text(encoding="utf-8") + f"\n- [新增](ideas/{name})\n",
        encoding="utf-8",
    )
    return doc


def regen_status(root: Path) -> None:
    rc = check_docs.write_status(root)
    assert rc == 0, "write_status 失败"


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
                + "\n[行号锚点](01_sample_survey.md#L1-L99)"
                + "\n[坏锚点](01_sample_survey.md#不存在的标题)\n",
                encoding="utf-8",
            )
            errors, _ = check_docs.run_all_gates(root)
            joined = "\n".join(errors)
            self.assertIn("[死链错误]", joined)
            self.assertIn("[行号锚点禁用]", joined)
            self.assertIn("[标题锚点失效]", joined)
            self.assertNotIn("[行号锚点越界]", joined)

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

    def test_gate3a_layer0_state_link_allowed(self) -> None:
        """Layer 0 直连 docs/state/* 属于 allow_layer0_prefixes 白名单，不应报越级。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            errors, _ = check_docs.run_all_gates(root)
            self.assertEqual(errors, [], errors)
            agents = (root / "AGENTS.md").read_text(encoding="utf-8")
            self.assertIn("docs/state/decisions.md", agents)

    def test_gate3b_and_gate4_unregistered_and_orphan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            new_survey = root / "docs" / "research" / "02_unregistered.md"
            new_survey.write_text(
                fm_header("02_unregistered", kind="research", status="reference") + "\n# 未注册调研\n",
                encoding="utf-8",
            )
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

            # 关闭开关后应放行（补齐状态头与状态总表后无其他错误）
            cfg_path = root / "docs_gate.json"
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            cfg["enable_bilingual_pair_check"] = False
            cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
            for doc, doc_id in ((zh, "00_demo_zh"), (en, "00_demo_en")):
                doc.write_text(
                    fm_header(doc_id, kind="spec", status="reference") + "\n" + doc.read_text(encoding="utf-8"),
                    encoding="utf-8",
                )
            regen_status(root)
            errors_after, _ = check_docs.run_all_gates(root)
            self.assertEqual(errors_after, [], errors_after)

    # ------------------------------------------------------------------
    # Gate 6: YAML 状态头门禁
    # ------------------------------------------------------------------

    def test_gate6_front_matter_missing_and_bad_enum(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            idea = root / "docs" / "ideas" / "sample_idea_card.md"
            idea.write_text("# 无状态头\n", encoding="utf-8")
            errors, _ = check_docs.run_all_gates(root)
            self.assertIn("[YAML 状态头缺失]", "\n".join(errors))

            idea.write_text(
                fm_header("bad_enum", kind="bogus", status="active") + "\n# x\n",
                encoding="utf-8",
            )
            errors2, _ = check_docs.run_all_gates(root)
            joined = "\n".join(errors2)
            self.assertIn("[YAML kind 枚举错误]", joined)

            idea.write_text(
                fm_header("bad_status", kind="idea", status="bogus") + "\n# x\n",
                encoding="utf-8",
            )
            errors3, _ = check_docs.run_all_gates(root)
            self.assertIn("[YAML status 枚举错误]", "\n".join(errors3))

    def test_gate6_front_matter_missing_keys(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            idea = root / "docs" / "ideas" / "sample_idea_card.md"
            idea.write_text(
                "---\nid: x\nkind: idea\nstatus: active\n---\n\n# 缺键\n",
                encoding="utf-8",
            )
            errors, _ = check_docs.run_all_gates(root)
            self.assertIn("[YAML 状态头缺键]", "\n".join(errors))

    def test_gate6_supersedes_must_be_bidirectional(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            # 负例：A 声明 supersedes B，但 B 未回指
            write_idea(
                root,
                "a_new.md",
                fm_header("a_new", supersedes='["docs/ideas/b_old.md"]'),
            )
            write_idea(
                root,
                "b_old.md",
                fm_header("b_old", status="superseded", superseded_by='["docs/ideas/a_new.md"]'),
            )
            regen_status(root)
            errors, _ = check_docs.run_all_gates(root)
            self.assertEqual(errors, [], f"双向互指正例应通过: {errors}")

            # 打破双向：B 去掉回指（负例下 write-status 拒绝生成，直接检查门禁报错即可）
            (root / "docs" / "ideas" / "b_old.md").write_text(
                fm_header("b_old", status="active") + "\n# b_old.md\n",
                encoding="utf-8",
            )
            errors2, _ = check_docs.run_all_gates(root)
            self.assertIn("[YAML 取代关系不双向]", "\n".join(errors2))

    def test_gate6_superseded_status_consistency(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            write_idea(
                root,
                "c_old.md",
                fm_header("c_old", status="superseded", superseded_by="[]"),
            )
            errors, _ = check_docs.run_all_gates(root)
            self.assertIn("[YAML 取代状态不一致]", "\n".join(errors))

    # ------------------------------------------------------------------
    # Gate 7: 状态总表新鲜度门禁
    # ------------------------------------------------------------------

    def test_gate7_status_file_stale_and_regen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            write_idea(root, "fresh_idea.md", fm_header("fresh_idea"))
            # 不重新生成 status.md，应报过期
            errors, _ = check_docs.run_all_gates(root)
            self.assertIn("[状态总表过期]", "\n".join(errors))
            # 重新生成后全部通过
            regen_status(root)
            errors2, _ = check_docs.run_all_gates(root)
            self.assertEqual(errors2, [], errors2)

    def test_state_gates_skipped_without_state_dir(self) -> None:
        """未启用状态层（docs/state/ 不存在）的项目应跳过状态类门禁。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            shutil.rmtree(root / "docs" / "state")
            errors, _ = check_docs.run_all_gates(root)
            joined = "\n".join(errors)
            self.assertNotIn("[状态总表过期]", joined)
            self.assertNotIn("[状态总表缺失]", joined)
            self.assertNotIn("[实验台账", joined)
            self.assertNotIn("[YAML 取代关系不双向]", joined)

    # ------------------------------------------------------------------
    # Gate 8: 反引号仓库路径门禁
    # ------------------------------------------------------------------

    def test_gate8_repo_path_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            idx = root / "docs" / "INDEX.md"
            idx.write_text(
                idx.read_text(encoding="utf-8")
                + "\n正例 `docs/INDEX.md` 与负例 `docs/no_such_file.md`\n",
                encoding="utf-8",
            )
            errors, _ = check_docs.run_all_gates(root)
            joined = "\n".join(errors)
            self.assertIn("[代码路径不存在]", joined)
            self.assertIn("docs/no_such_file.md", joined)
            self.assertNotIn("`docs/INDEX.md` 在工作树不存在", joined)

            # 关闭开关后放行
            cfg_path = root / "docs_gate.json"
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            cfg["enable_repo_path_gate"] = False
            cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
            errors2, _ = check_docs.run_all_gates(root)
            self.assertNotIn("[代码路径不存在]", "\n".join(errors2))

    def test_gate8_repo_path_code_ref_fallback(self) -> None:
        """带 code_ref 且标签中存在同路径时放行；无 git 仓/无标签时仍报错。"""
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            # 副本无 .git，code_ref 无法解析 -> 仍报错
            idea = root / "docs" / "ideas" / "sample_idea_card.md"
            idea.write_text(
                idea.read_text(encoding="utf-8") + "\n引用 `docs/deleted_old.md`。\n",
                encoding="utf-8",
            )
            errors, _ = check_docs.run_all_gates(root)
            self.assertIn("[代码路径不存在]", "\n".join(errors))

    # ------------------------------------------------------------------
    # Gate 9: 实验台账门禁
    # ------------------------------------------------------------------

    def test_gate9_ledger_empty_passes_and_bad_tag_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            # 空表（模板初始状态）必须通过
            errors, _ = check_docs.run_all_gates(root)
            self.assertNotIn("[实验台账", "\n".join(errors))

            ledger = root / "docs" / "state" / "experiments.md"
            ledger.write_text(
                ledger.read_text(encoding="utf-8")
                + "| `2026-01-01-demo` | — | completed | `exp/demo` | `archive/2026-01-01-demo` | `abc1234` | — | — | — | 结论 |\n",
                encoding="utf-8",
            )
            errors2, _ = check_docs.run_all_gates(root)
            self.assertIn("[实验台账标签不存在]", "\n".join(errors2))

    def test_gate9_ledger_missing_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            ledger = root / "docs" / "state" / "experiments.md"
            ledger.write_text(
                ledger.read_text(encoding="utf-8")
                + "| `2026-01-01-demo` | — | completed | `exp/demo` | — | — | — | 清单 `archives/manifests/2026-01-01-demo.sha256` | — | 结论 |\n",
                encoding="utf-8",
            )
            errors, _ = check_docs.run_all_gates(root)
            self.assertIn("[实验台账清单缺失]", "\n".join(errors))

    # ------------------------------------------------------------------
    # 冷启动初始化
    # ------------------------------------------------------------------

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
                    # 初始化后状态层骨架齐全且状态总表已重新生成
                    for rel in (
                        "docs/state/decisions.md",
                        "docs/state/experiments.md",
                        "docs/state/status.md",
                        "docs/raw/decisions_archive.md",
                    ):
                        self.assertTrue((root / rel).exists(), rel)
                    errors, _ = check_docs.run_all_gates(root)
                    self.assertEqual(errors, [], errors)

    def test_init_project_restores_missing_state_skeleton(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = copy_template_repo(Path(tmp) / "repo")
            shutil.rmtree(root / "docs" / "state")
            (root / "docs" / "raw" / "decisions_archive.md").unlink()
            rc = init_project.main(
                [
                    "--repo-root",
                    str(root),
                    "--name",
                    "DemoLab",
                    "--summary",
                    "用于端到端验收的示例项目",
                    "--profile",
                    "research",
                ]
            )
            self.assertEqual(rc, 0)
            self.assertTrue((root / "docs" / "state" / "decisions.md").exists())
            self.assertTrue((root / "docs" / "raw" / "decisions_archive.md").exists())
            errors, _ = check_docs.run_all_gates(root)
            self.assertEqual(errors, [], errors)


if __name__ == "__main__":
    unittest.main()
