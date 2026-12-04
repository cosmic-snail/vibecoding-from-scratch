# 通用文档看护指南（Deslop）与三层文档门禁规范

本文档定义 agent-doc-kit 的文档看护（deslop）准则、**三层渐进式文档架构**及自动化门禁检查规范。由 [README.md](../README.md)、[AGENTS.md](../AGENTS.md) 与 [全局文档门户](INDEX.md) 直接引用。

---

## 一、通用文档看护指南（Deslop）

文档看护的核心目标是让新接手的同事或 AI Agent 能从项目入口顺畅走到“今天怎么做”的确定答案，而不是在过时的过程流水账里猜。

### 1. 做一次文档看护的四步法

1. **从入口走到答案。** 从 [README.md](../README.md) 或 [docs/INDEX.md](INDEX.md) 出发，跟着链接走一遍，记下第一个需要猜的地方。不仅看链接是否能打开，还要读目标段落，确认它回答的是“今天怎么做”，而不是“当时做到了哪一步”。
2. **找出能决定对错的依据。** 先定读者使用的版本。命令和配置查该版本的帮助、配置定义或可运行示例；一次运行结果查带版本、输入和平台的原始记录。缺少依据的结论保留为 `[待验证]`，并指出缺的是哪一项。
3. **决定删、移、补还是留。** 去掉一句话后，若读者的操作和判断都不变，就删掉过程铺垫直接写决定或结果。同一事实散落多处时，只保留随实现同步更新的一处，其余改为引用。历史运行记录移回 Layer 3（`docs/raw/`）。
4. **用自动化门禁核验全量链接。** 移动文件或改标题后，运行 `python3 scripts/check_docs.py` 检查死链、锚点失效与孤儿文档。

### 2. 两个改写例子

| 原句 | 先核对什么 | 有依据时可以这样写 |
| :--- | :--- | :--- |
| “部署超时后重试。” | 超时时服务端是否已受理？能否按原请求号查状态？ | “未收到回复时，用原请求号查询状态；查明结果前不要重复提交。” |
| “迁移验证通过。” | 覆盖了哪些版本？在哪个平台跑到哪一步？ | “在 Linux 测试库上 v2 迁移完成且行数一致；v1 字段转换失败；Windows `[待验证]`。” |

---

## 二、三层渐进式文档架构与自动化门禁

所有层级阈值与路径配置集中存放在 [docs_gate.json](../docs_gate.json)，由 [scripts/check_docs.py](../scripts/check_docs.py) 强制执行 **9 项自动化门禁**：

| 层级 | 默认包含文件 / 目录 | 职责与维护准则 | `check_docs.py` 强制门禁规则 |
| :--- | :--- | :--- | :--- |
| **Layer 0**<br>根入口层 | [README.md](../README.md)<br>[AGENTS.md](../AGENTS.md)<br>[CLAUDE.md](../CLAUDE.md)<br>[ROADMAP.md](../ROADMAP.md) | 仅存全局红线、粗粒度路线图与指向 [docs/INDEX.md](INDEX.md) 的指针。**严禁直连下层明细**。 | 1. **行数上限**：$\le 90$ 行；<br>2. **防越级门禁**：禁止直连 `docs/research/*.md` 或 `docs/raw/*.md`；`docs/state/*` 在 `allow_layer0_prefixes` 白名单中允许直连。 |
| **Portal / 规范** | [docs/INDEX.md](INDEX.md)<br>[docs/doc_maintenance.md](doc_maintenance.md)<br>[docs/research/INDEX.md](research/INDEX.md) | 全局导航门户、文档看护规范、以及 Layer 2 方案池总索引。 | 1. **行数上限**：$\le 180$ 行；<br>2. 必须从 Layer 0 可达。 |
| **Layer 1**<br>当前状态与规格层 | [docs/state/status.md](state/status.md)<br>[docs/state/decisions.md](state/decisions.md)<br>[docs/state/experiments.md](state/experiments.md)<br>`docs/research/00_*.md` | `docs/state/` 记录当前事实（文档状态总表、拍板决策、实验台账）；`00_*` 记录当前执行阶段的冻结边界、接口契约与验收标准。随任务演进，不堆砌淘汰方案。 | 1. **行数上限**：$\le 280$ 行；<br>2. 必须被 [docs/INDEX.md](INDEX.md) 索引；<br>3. `status.md` 只由 `--write-status` 生成，手改或过期即报错；<br>4. 若存在 `*_zh.md` / `*_en.md` 配对则校验结构同步。 |
| **Layer 2**<br>筛选方案、Idea 与实验报告池 | `docs/research/0[1-9]_*.md`<br>`docs/ideas/*.md`<br>`docs/experiments/*.md`<br>`docs/templates/*.md` | 横向对比的备选方案、已核查文献、Idea 卡片、实验封版报告与复用模板。原始日志剥离至 Layer 3。 | 1. **行数上限**：$\le 320$ 行；<br>2. **强制入池门禁**：`docs/research/` 下非 `00_*` 文档必须在 [docs/research/INDEX.md](research/INDEX.md) 中注册。 |
| **Layer 3**<br>原生资料与草稿层 | [draft.md](../draft.md)<br>`docs/raw/**/*.md` | 头脑风暴草稿、原始探测流水账、微基准记录、已批准任务卡与决策归档。 | **豁免行数门禁**（`docs/raw/*.md` 仍做死链与可达性检查）。 |

### 新增文档归类规则

| 材料类型 | 归档位置 | 说明 |
| :--- | :--- | :--- |
| 项目内自行推导、可独立复核的命题 | `docs/ideas/` | 必须写清假设、适用边界与可证伪路径；不是文献综述或实验结果。 |
| 实验封版报告 | `docs/experiments/<日期-短名>.md` | 逐件日志同步归入 `docs/raw/`；报告 front matter 用 `code_ref` 指向冻结标签。 |
| 逐件运行日志 / 原始记录 | `docs/raw/` | 保留原版本与失败记录，供上层结论追溯。 |
| 已批准任务卡 | `docs/raw/task_cards/` | 保留批准时口径；执行完成后把 front matter `status` 改为 `completed`。 |
| 演示材料 | `presentations/` | 已 gitignore，不进入三层文档体系，也不参与门禁。 |

### 自动化门禁清单（与 [docs_gate.json](../docs_gate.json) 配置一一对应）

1. **死链与锚点门禁**：本地相对路径、`file://`、标题锚点必须真实存在；**禁止本地 `#L` 行号锚点**（`forbid_line_anchors`，行号随编辑漂移属静默失效源）。
2. **分层行数上限门禁**：Layer 0 ≤ 90 / 门户 ≤ 180 / Layer 1 ≤ 280 / Layer 2 ≤ 320，Layer 3 豁免。
3. **防膨胀越级拓扑门禁**：Layer 0 门面禁止直连 `forbid_layer0_prefixes`，`allow_layer0_prefixes`（默认 `docs/state`）除外。
4. **入口可达性与 Layer 2 入池门禁**：受护文档必须从 Layer 0 可达；`docs/research/` 专题必须在方案池索引注册。
5. **中英文双语配对规格门禁**：`*_zh.md` 与 `*_en.md` 结构一致性（`enable_bilingual_pair_check` 可关）。
6. **YAML 状态头门禁**：`front_matter_globs` 命中的文档必须具备全部必填键，`kind`/`status` 枚举合法；`supersedes`/`superseded_by` 必须双向互指，`status: superseded` 当且仅当 `superseded_by` 非空。
7. **状态总表门禁**：`docs/state/status.md` 由 `python3 scripts/check_docs.py --write-status` 生成，默认运行与重新生成结果不一致即报错。
8. **反引号仓库路径门禁**：形如 `docs/…`、`src/…`、`scripts/…`、`tests/…` 且以 `.md/.py/.yaml/.json` 结尾的反引号路径必须存在；文档 front matter 带 `code_ref` 时可回退到该 git 标签解析（`enable_repo_path_gate` 可关）。
9. **实验台账门禁**：台账中 archive/paused 标签必须 `git rev-parse` 可解析、manifest 清单路径必须存在；空表（初始状态）自动放行。

> 门禁 7、9 以及取代关系校验属于**状态类门禁**：若项目未启用状态层（`docs/state/` 不存在）则自动跳过，不影响 general 模式与轻量项目。

### 运行与本地 Git Hook 拦截方式

```bash
# 手动执行全量门禁检查（可在 docs_gate.json 调整阈值与开关）
python3 scripts/check_docs.py

# 安装/更新本地 Git pre-commit 钩子（每次 git commit 自动运行）
bash scripts/install_hooks.sh
```

---

## 三、可复制到合并请求的交付清单

（已同步内置于 [.github/pull_request_template.md](../.github/pull_request_template.md)）

- [ ] 写明本次变更替哪类读者解决哪个问题，以及适用版本。
- [ ] 为改动事实指出实现、配置或原始记录；重复说明已改为引用。
- [ ] 从正常入口（`README.md` $\rightarrow$ `docs/INDEX.md`）走到答案，确认未违反三层行数上限与防越级门禁。
- [ ] 已通过 `python3 scripts/check_docs.py`，尚未实测的结论已显式标注 `[待验证]`。
