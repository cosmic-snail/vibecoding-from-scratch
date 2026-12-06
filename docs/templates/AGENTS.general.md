# AGENTS.md

Layer 0 执行红线（≤3 KB，门禁强制）。细则外置，经 [docs/INDEX.md](../../docs/INDEX.md) 索引；
改文档前读 [doc_maintenance.md](../../docs/doc_maintenance.md)，改后跑 `python3 scripts/check_docs.py`。规则归属不明时问人类。

## 1. 沟通
- 中文；表格与列表优先。提到编号（任务、Issue/PR、`D-`）附含义；引用文件给可点击路径。
- 零假设沟通：给背景、证据与备选方案对比，让人类无需翻历史即可决策。

## 2. 先任务卡，后执行
- 跨文件修改、架构调整、新功能或需求有歧义时，先按[任务卡模板](../../docs/templates/task_card.md)输出并获批；单点问答可直接答。
- 里程碑按[阶段汇报卡](../../docs/templates/stage_report_card.md)汇报：做了什么 / 属于哪部分 / 怎么实现 / 怎么验证（附复核命令）。

## 3. 工程红线
- 模块职责清晰、易测易改；复用成熟依赖，不过度设计。
- 禁止硬编码路径、密钥与可配置阈值（由 `tests/test_static_contracts.py` 与 ruff 强制）；关键边界保留校验与日志，改动附可复现验证；细则见 [engineering_principles](../../docs/guides/engineering_principles.md)。
- 技术选型遵守 [research_principles](../../docs/guides/research_principles.md)。

## 4. 入口
| 文件 | 用途 |
| :--- | :--- |
| [README.md](../../README.md) | 仓库结构与常用命令 |
| [docs/INDEX.md](../../docs/INDEX.md) | 三层文档唯一检索入口 |
| [ROADMAP.md](../../ROADMAP.md) | 分阶段目标 |

## 5. 跨会话交接
- 交接稿只写目标、输出格式、边界、工具与来源、基准提交号；已拍板结论引用编号不复述。
- 若启用 `docs/state/`：开工先读状态三件与 `git log`，新拍板追加决策日志，实验状态变化更新台账；未启用则门禁自动豁免。
