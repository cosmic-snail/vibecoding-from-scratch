---
id: experiments_ledger
kind: spec
status: active
supersedes: []
superseded_by: []
aliases: []
evidence: []
updated: 2026-01-01
---
# 实验台账（Layer 1 · 单一事实源）

> **短名规则**：`首次唯一提交日期-机制短名`（如 `2026-01-01-baseline-smoke`），开工前先在下方台账占一行再开 worktree。
> **收尾规则**：完成后给实验分支打 archive/短名（完成）或 paused/短名（暂停）标签冻结；报告改名"日期-短名"入 `docs/experiments/`，逐件日志入 `docs/raw/`，outputs 打包上传云盘并记录 sha256 与 manifest 清单路径。运行中的实验只登记 `running`，不触碰。
> 详细流程见 [实验收尾流程模板](../templates/experiment_closeout.md)。

| 短名 | 别名 | 状态 | 分支 | 标签 | 提交 | 报告 | outputs 包 | sha256 | 一句话结论 |
|---|---|---|---|---|---|---|---|---|---|
