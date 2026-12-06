# agent-doc-kit 全局文档导航门户（Three-Layer Knowledge Portal）

本文件是连接 **Layer 0（根入口）** 与下属三层知识库的唯一枢纽。为防止入口文件膨胀，所有新增规格、调研方案、交互模板与原生记录均在此按层级分流。详见 [文档看护与三层门禁规范](doc_maintenance.md)。

> **检索提示**：仓库根的 [`.rgignore`](../.rgignore) 把 Layer 3 移出默认 `rg` 检索；需要历史证据时用 `rg --no-ignore-dot <词>`，或按本页链接直接打开。

---

## 一、三层知识库检索动线指南（按需查阅）

| 知识层级 | 核心定位与内容 | 何时查阅？（触发场景） | 体积门禁（行 / 字节） |
| :--- | :--- | :--- | :---: |
| **Layer 0 · 根入口** | [README.md](../README.md) · [AGENTS.md](../AGENTS.md) · [ROADMAP.md](../ROADMAP.md) · [CLAUDE.md](../CLAUDE.md) | 每次会话初始化必读，了解全局红线与阶段总目标。 | 90 行 / 8 KB（AGENTS 3 KB） |
| **Layer 1 · 当前状态与规格** | `docs/state/` 状态三件套（文档状态/决策日志/实验台账）+ `00_*` 当前阶段规格书。 | **每次开工必读状态三件套；编写代码或执行任务时**以规格书为唯一蓝图。 | 280 行 / 16 KB |
| **Layer 2 · 筛选方案与 Idea 池** | 由 **[docs/research/INDEX.md](research/INDEX.md)** 与 `docs/ideas/` 管理，收录横向对比方案与结构化 Idea 卡片。 | **做技术选型/消融实验、核对创新性（Novelty）或模块遇瓶颈需替换方案时**查阅。 | 索引 180 行 / 12 KB<br>专题 320 行 / 24 KB |
| **Layer 3 · 原生资料与草稿** | 未经裁剪的头脑风暴、原始探测流水账、底层微基准日志。 | **需要扩大思路（Think out-of-box）或深挖原始探测证据时**按需下潜。 | **豁免**（归档规格书同） |

---

## 规范（Guides）

与门户同层计量，由 [AGENTS.md](../AGENTS.md) §3 引用：

- **[research_principles.md](guides/research_principles.md)**：调研与技术选型原则（事实核查、横向对比、复现可行性、超限拆分）。
- **[idea_principles.md](guides/idea_principles.md)**：科研构思原则（问题驱动、MVP 优先、五要素）。
- **[engineering_principles.md](guides/engineering_principles.md)**：工程优先级、把红线变成测试、Prompt 与 Schema 防漂移。

---

## 二、Layer 1：当前状态与任务规格（State & Specifications）

### 状态层三件套（`docs/state/`，跨会话单一事实源）

| 文件 | 定位 | 维护方式 |
| :--- | :--- | :--- |
| **[status.md](state/status.md)** | 全仓文档状态总表（id/kind/status/取代关系） | **脚本自动生成**，`python3 scripts/check_docs.py --write-status` |
| **[decisions.md](state/decisions.md)** | 只追加决策日志（`D-NNN` 编号） | 新拍板只追加；推翻则新增行并归档旧行 |
| **[experiments.md](state/experiments.md)** | 实验台账（短名/状态/标签/报告/校验值） | 开工先占短名行，收尾补齐十列 |

### 当前阶段任务规格书

| 对应路线图阶段 | 规格书入口 | 核心收敛内容 | 状态 |
| :--- | :--- | :--- | :---: |
| **Stage 1 任务定义** | **[00_stage1_spec.md](research/00_stage1_spec.md)** | 目标边界、核心接口契约、评测指标与阶段验收清单（冷启动示例骨架，可按项目替换）。 | 📝 模板示例 |

---

## 三、Layer 2：筛选方案池、Idea 池与人机交互模板

- **[Layer 2 调研方案池与文献 Novelty 总索引 (`docs/research/INDEX.md`)](research/INDEX.md)**
  - 统管专题调研报告（`01_*.md`..），提供可替换模块备选方案检索表与近邻工作查重矩阵。
- **结构化 Idea 卡片池（`docs/ideas/`）**
  - **[sample_idea_card.md](ideas/sample_idea_card.md)**：五要素 Idea 卡片示例（核心痛点 / 核心假设 / 最小验证路径 / 收益与风险 / 差异化定位）。
- **实验报告区（`docs/experiments/`）**
  - Layer 2 实验封版报告归档处，文件名为"日期-短名"，`code_ref` 指向冻结标签；模板仓初始为空，流程见 [实验收尾流程模板](templates/experiment_closeout.md)。
- **人机对齐标准模板库（`docs/templates/`）**
  - **[task_card.md](templates/task_card.md)**：《任务卡》10 要素标准模板（先确认、后执行）。
  - **[stage_report_card.md](templates/stage_report_card.md)**：《四要素阶段验收汇报卡》标准模板（阶段交付强制汇报契约）。
  - **[doc_status_header.md](templates/doc_status_header.md)**：YAML 状态头字段说明与枚举取值模板。
  - **[experiment_closeout.md](templates/experiment_closeout.md)**：实验开工到归档的标准收尾流程模板。
  - **[layer2_summary.md](templates/layer2_summary.md)**：超限文档拆分后的摘要写法（配合 `scripts/split_doc.py`）。
  - **[AGENTS.general.md](templates/AGENTS.general.md)**：通用软件工程版 `AGENTS.md` 模板（供 `init_project.py --profile general` 选用）。

---

## 四、Layer 3：原生资料与发散草稿（Raw & Brainstorming）

- **[draft.md](../draft.md)**：项目初始发散构想草稿。
- **[docs/raw/sample_probe_log.md](raw/sample_probe_log.md)**：原始环境探测、微基准测试或失败记录流水账示例。
- **[docs/raw/decisions_archive.md](raw/decisions_archive.md)**：被取代旧决策的归档表（从决策日志迁入）。
- 超限 Layer 2 文档拆出的完整正文放 `docs/raw/details/<id>_details.md`，并在此登记。
- 已批准任务卡归档至 `docs/raw/task_cards/`；演示材料放 gitignored `presentations/`，不进入三层体系。
