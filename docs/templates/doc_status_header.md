# 文档状态头（YAML front matter）字段说明模板

> **用途**：所有被 `docs_gate.json` 的 `front_matter_globs` 命中的文档（`docs/ideas/`、`docs/raw/`、`docs/research/`、`docs/experiments/`、`docs/state/` 与 `draft.md`）必须在文件顶部携带统一 YAML 状态头。本模板说明各字段含义与枚举取值，由 [scripts/check_docs.py](../../scripts/check_docs.py) 强制校验。

## 标准状态头骨架

```yaml
---
id: 文档唯一标识（建议与文件名一致）
kind: idea            # 见 kind 枚举
status: active        # 见 status 枚举
supersedes: []        # 本文档取代的仓库相对路径列表
superseded_by: []     # 取代本文档的仓库相对路径列表
aliases: []           # 历史别名/曾用编号
evidence: []          # 支撑证据入口（仓库相对路径列表）
code_ref: archive/2026-01-01-example   # 可选：冻结代码的 git 标签（实验报告必填）
updated: 2026-01-01   # 最近更新日期
---
```

## 字段与枚举约束

| 字段 | 必填 | 取值约束 |
| :--- | :---: | :--- |
| `id` | 是 | 全仓唯一标识，供 `docs/state/status.md` 总表索引 |
| `kind` | 是 | `spec`（规格/台账）· `research`（调研报告）· `idea`（Idea 卡片）· `experiment`（实验报告）· `raw`（原始记录） |
| `status` | 是 | `active` · `running` · `paused` · `completed` · `superseded` · `rejected` · `reference` |
| `supersedes` | 是 | 行内列表；与目标文档的 `superseded_by` **必须双向互指** |
| `superseded_by` | 是 | 行内列表；`status: superseded` 当且仅当本字段非空 |
| `aliases` | 是 | 行内列表，无则 `[]` |
| `evidence` | 是 | 行内列表，无则 `[]` |
| `code_ref` | 否 | 冻结代码标签；反引号代码路径门禁会回退到该标签中解析已删除路径 |
| `updated` | 是 | `YYYY-MM-DD` |

## 维护要点

- 状态头变更后必须运行 `python3 scripts/check_docs.py --write-status` 重新生成 `docs/state/status.md`，否则【状态总表过期】门禁报错。
- 只支持单行 YAML 子集：标量与行内列表（`["a", "b"]`），不支持多行块语法。
