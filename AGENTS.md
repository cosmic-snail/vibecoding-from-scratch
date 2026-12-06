# AGENTS.md

Layer 0 执行红线（≤3 KB，门禁强制）。细则外置，经 [docs/INDEX.md](docs/INDEX.md) 索引；
改文档前读 [doc_maintenance.md](docs/doc_maintenance.md)，改后跑 `python3 scripts/check_docs.py`。规则归属不明时问人类。

## 1. 沟通
- 中文；表格与列表优先。提到编号（任务、实验、`D-`）附含义；引用文件给可点击路径。
- 零假设沟通：给背景、证据与备选方案对比，让人类无需翻历史即可决策。

## 2. 先任务卡，后执行
- 跨文件修改、架构调整、新实验或需求有歧义时，先按[任务卡模板](docs/templates/task_card.md)输出并获批；单点问答可直接答。
- 里程碑按[阶段汇报卡](docs/templates/stage_report_card.md)汇报：做了什么 / 属于哪部分 / 怎么实现 / 怎么验证（附复核命令）。

## 3. 工程红线
- 探索与并行开发用 `git worktree` + `PYTHONPATH=src`；禁止在主工作区切分支、`stash` 或 `pip install -e .` 覆盖共享 `.venv`。
- 禁止硬编码路径、参数与环境变量（由 `tests/test_static_contracts.py` 与 ruff 强制）；只在会静默出错处加断言；不过度设计；细则见 [engineering_principles](docs/guides/engineering_principles.md)。
- 调研与科研构思分别遵守 [research_principles](docs/guides/research_principles.md) 与 [idea_principles](docs/guides/idea_principles.md)。

## 4. 入口
| 文件 | 用途 |
| :--- | :--- |
| [README.md](README.md) | 仓库结构与常用命令 |
| [docs/INDEX.md](docs/INDEX.md) | 三层文档唯一检索入口 |
| [docs/state/status.md](docs/state/status.md) | 文档状态总表（脚本生成） |
| [docs/state/decisions.md](docs/state/decisions.md) | 只追加决策日志 |
| [docs/state/experiments.md](docs/state/experiments.md) | 实验台账 |
| [ROADMAP.md](ROADMAP.md) | 分阶段目标 |

## 5. 跨会话交接
- 开工先读 `docs/state/` 三件与 `git log`，再读任务卡。
- 交接稿只写目标、输出格式、边界、工具与来源、基准提交号；引用 `D-` 编号不复述。
- 新拍板追加 `decisions.md`；实验先在 main 台账占短名行再开 worktree，先提交代码再跑，运行中记 `running`。
