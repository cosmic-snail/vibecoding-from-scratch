# agent-doc-kit

面向 AI Agent 协作的三层渐进式文档管理与人机对齐冷启动模板仓。

---

## 1. 根入口导航（Layer 0 · 渐进式披露）

> **防膨胀铁律**：本文件作为 **Layer 0（根入口）** 严格控制在 90 行以内。所有阶段规格（Layer 1）、调研方案与 Idea 池（Layer 2）、模板与原生记录（Layer 3）统一由 **[docs/INDEX.md](docs/INDEX.md)** 路由索引。

| 入口文档 | 层级与定位 | 维护方 |
| :--- | :--- | :--- |
| **[docs/INDEX.md](docs/INDEX.md)** | **全局文档总门户（必读入口）**：通往 Layer 1~3 文档与交互模板的唯一枢纽。 | 人类 + Agent |
| [AGENTS.md](AGENTS.md) | **Layer 0 · Agent 全局协作红线**：沟通规范、《任务卡》机制与工作原则。 | 人类 + Agent |
| [CLAUDE.md](CLAUDE.md) | **Layer 0 · 跨工具规则入口**：指向 [AGENTS.md](AGENTS.md)。 | 人类 + Agent |
| [ROADMAP.md](ROADMAP.md) | **Layer 0 · 项目阶段路线图**：定义当前项目的粗粒度阶段目标。 | 人类 |
| [docs/doc_maintenance.md](docs/doc_maintenance.md) | **文档看护指南（Deslop）与三层门禁规范**：定义看护四步法与自动化门禁。 | 人类 + Agent |

---

## 2. 仓库目录结构

```text
agent-doc-kit/
├── README.md                  # Layer 0：项目总入口（<= 90 行）
├── AGENTS.md                  # Layer 0：Agent 全局协作红线（<= 3 KB）
├── CLAUDE.md                  # Layer 0：跨 Agent 规则引导入口
├── ROADMAP.md                 # Layer 0：项目阶段路线图（<= 90 行）
├── draft.md                   # Layer 3：发散想法与原生草稿（豁免行数门禁）
├── docs_gate.json             # 三层文档门禁配置（路径、行数/字节/单行阈值、门禁开关）
├── ruff.toml                  # ruff 静态检查配置（含 F 规则）
├── .rgignore                  # 默认 rg 检索排除 Layer 3
├── docs/                      # 三层渐进式文档库（受 check_docs.py 自动看护）
│   ├── INDEX.md               # 全局文档门户（串联 Layer 1 / Layer 2 / Layer 3）
│   ├── doc_maintenance.md     # 文档看护（deslop）与三层拓扑门禁规范
│   ├── state/                 # Layer 1 状态层：status.md（生成）/ decisions.md / experiments.md
│   ├── experiments/           # Layer 2 实验封版报告区（文件名为"日期-短名"，初始为空）
│   ├── guides/                # 调研 / 构思 / 工程细则（由 AGENTS.md 引用）
│   ├── templates/             # 人机对齐模板（任务卡 / 汇报卡 / 状态头 / 实验收尾 / 摘要 / 通用版 AGENTS）
│   ├── research/              # Layer 1 规格书 (00_*) + Layer 2 方案池 (INDEX.md, 01_*)
│   ├── ideas/                 # Layer 2 结构化 Idea 卡片池
│   └── raw/                   # Layer 3 原生日志、任务卡、决策归档、details/ 细节层
├── scripts/
│   ├── check_docs.py          # 纯标准库三层文档门禁检查器
│   ├── init_project.py        # 零依赖一键冷启动初始化脚本
│   ├── split_doc.py           # 超限文档拆成摘要 + 细节层
│   └── install_hooks.sh       # 本地 Git pre-commit 自动拦截钩子安装脚本
└── tests/
    ├── test_check_docs.py     # 门禁脚本与冷启动流程单元测试
    └── test_static_contracts.py # 硬编码绝对路径静态契约
```

---

## 3. 新项目冷启动与验证命令

```bash
# 1. 一键初始化新项目（支持 --profile research 或 general，交互模式直接运行即可）
python3 scripts/init_project.py --name "MyProject" --profile research --install-hooks

# 2. 手动执行文档三层门禁检查（死链/锚点/行数/越级引用/入池/可达性/双语一致）
python3 scripts/check_docs.py

# 3. 单独安装或更新本地 Git pre-commit 自动拦截钩子
bash scripts/install_hooks.sh

# 4. 运行门禁与初始化自测套件（纯 Python 标准库 unittest）
python3 -m unittest discover -s tests -v
```
