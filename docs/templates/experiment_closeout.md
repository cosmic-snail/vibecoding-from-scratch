# 实验收尾流程模板（Experiment Closeout）

> **用途**：每个实验从开工到归档的标准操作流程，保证可审计、可恢复、主仓零污染。台账单一事实源为 `docs/state/experiments.md`，实验报告归入 `docs/experiments/`（文件名为"日期-短名"），逐件日志归入 `docs/raw/`。

## 一、开工：先占台账，再开 worktree

1. **先占短名行**：在 main 的 `docs/state/experiments.md` 台账中追加一行，短名规则为 `首次唯一提交日期-机制短名`（如 `2026-01-01-baseline-smoke`），状态填 `running`，并随文档提交到 main。
2. **再开 worktree**：`git worktree add` 建立独立实验目录与分支，用 `PYTHONPATH=src` 复用环境；严禁在主工作区原地切分支或 `git stash`。
3. **先提交再跑**：实验启动前必须把实验代码完整提交到实验分支，保证任何运行结果都可回溯到确切提交号。

## 二、运行中

- 台账状态保持 `running`，**运行中的实验不触碰**（不合入、不打标签、不清理 outputs）。
- 逐件运行日志实时落入 `docs/raw/<日期-短名>_per_part_logs.md`（或按件拆分）。

## 三、收尾：标签冻结 + 报告归档 + outputs 打包

| 步骤 | 动作 | 落点 |
| :--- | :--- | :--- |
| 1. 打标签 | 完成打 `archive/<日期-短名>`，暂停打 `paused/<日期-短名>`，冻结实验分支代码 | git 标签（默认不合入 main） |
| 2. 写报告 | 实验封版报告改名"日期-短名"，携带 front matter（`kind: experiment`，`code_ref` 指向冻结标签） | `docs/experiments/<日期-短名>.md` |
| 3. 日志归位 | 逐件日志定稿 | `docs/raw/` |
| 4. outputs 打包 | 打包上传云盘，生成 manifest 清单（`.sha256`），台账记录包路径、清单路径与 sha256 | 云盘 + 台账行 |
| 5. 更新台账 | 状态改 `completed`/`paused`，补齐标签、提交号、报告链接、包与校验值、一句话结论 | `docs/state/experiments.md` |
| 6. 状态头同步 | 报告与日志文档补齐/更新 YAML front matter | 各文档头部 |

## 四、收尾自检清单

- [ ] 台账行十列（短名/别名/状态/分支/标签/提交/报告/outputs 包/sha256/一句话结论）填写完整。
- [ ] 标签可 `git rev-parse` 解析，manifest 清单路径真实存在（门禁自动校验）。
- [ ] `python3 scripts/check_docs.py --write-status` 已重新生成状态总表，全量门禁通过。
