# agent-doc-kit 全局文档导航门户（Three-Layer Knowledge Portal）

本文件是连接 **Layer 0（根入口）** 与下属三层知识库的唯一枢纽。为防止入口文件膨胀，所有新增规格、调研方案、交互模板与原生记录均在此按层级分流。详见 [文档看护与三层门禁规范](doc_maintenance.md)。

---

## 一、三层知识库检索动线指南（按需查阅）

| 知识层级 | 核心定位与内容 | 何时查阅？（触发场景） | 行数上限门禁 |
| :--- | :--- | :--- | :---: |
| **Layer 0 · 根入口** | [README.md](../README.md) · [AGENTS.md](../AGENTS.md) · [ROADMAP.md](../ROADMAP.md) · [CLAUDE.md](../CLAUDE.md) | 每次会话初始化必读，了解全局红线与阶段总目标。 | $\le 90$ 行 |
| **Layer 1 · 当前任务规格** | 直接对应当前执行阶段的拍板决策、接口契约与验收标准（不堆砌淘汰方案）。 | **编写代码、搭建 Baseline 或执行当前阶段任务时**作为唯一蓝图。 | $\le 280$ 行 |
| **Layer 2 · 筛选方案与 Idea 池** | 由 **[docs/research/INDEX.md](research/INDEX.md)** 与 `docs/ideas/` 管理，收录横向对比方案与结构化 Idea 卡片。 | **做技术选型/消融实验、核对创新性（Novelty）或模块遇瓶颈需替换方案时**查阅。 | 索引 $\le 180$ 行<br>专题 $\le 320$ 行 |
| **Layer 3 · 原生资料与草稿** | 未经裁剪的头脑风暴、原始探测流水账、底层微基准日志。 | **需要扩大思路（Think out-of-box）或深挖原始探测证据时**按需下潜。 | **豁免行数限制** |

---

## 二、Layer 1：当前阶段任务规格书（Task Specifications）

| 对应路线图阶段 | 规格书入口 | 核心收敛内容 | 状态 |
| :--- | :--- | :--- | :---: |
| **Stage 1 任务定义** | **[00_stage1_spec.md](research/00_stage1_spec.md)** | 目标边界、核心接口契约、评测指标与阶段验收清单（冷启动示例骨架，可按项目替换）。 | 📝 模板示例 |

---

## 三、Layer 2：筛选方案池、Idea 池与人机交互模板

- **[Layer 2 调研方案池与文献 Novelty 总索引 (`docs/research/INDEX.md`)](research/INDEX.md)**
  - 统管专题调研报告（`01_*.md`..），提供可替换模块备选方案检索表与近邻工作查重矩阵。
- **结构化 Idea 卡片池（`docs/ideas/`）**
  - **[sample_idea_card.md](ideas/sample_idea_card.md)**：五要素 Idea 卡片示例（核心痛点 / 核心假设 / 最小验证路径 / 收益与风险 / 差异化定位）。
- **人机对齐标准模板库（`docs/templates/`）**
  - **[task_card.md](templates/task_card.md)**：《任务卡》10 要素标准模板（先确认、后执行）。
  - **[stage_report_card.md](templates/stage_report_card.md)**：《四要素阶段验收汇报卡》标准模板（阶段交付强制汇报契约）。
  - **[AGENTS.general.md](templates/AGENTS.general.md)**：通用软件工程版 `AGENTS.md` 模板（供 `init_project.py --profile general` 选用）。

---

## 四、Layer 3：原生资料与发散草稿（Raw & Brainstorming）

- **[draft.md](../draft.md)**：项目初始发散构想草稿。
- **[docs/raw/sample_probe_log.md](raw/sample_probe_log.md)**：原始环境探测、微基准测试或失败记录流水账示例。
