# Layer 2 摘要模板（拆分后的原路径文档）

文档超过 Layer 2 字节上限时，用 `python3 scripts/split_doc.py <doc> --stub` 拆分，再按本模板填写摘要。

| 部分 | 写法 |
| :--- | :--- |
| front matter | 保留原 `id/kind/status/aliases`；`evidence` 含细节层路径（脚本自动追加）；`updated` 为拆分日 |
| 首段 | 一句说明本页是摘要 + 指向细节层的链接 + "本页数字均出自细节层同名小节" |
| 结论表 | 每个核心问题一行：结论与关键数字 |
| 原 H2/H3 标题 | **全部保留原文字**，其他文档的锚点链接才不会失效；每节 3–8 行或一张压缩表 |
| 适用边界与局限 | 待验证项、外推边界、已知缺口 |

拆分后：在 `docs/INDEX.md` 的 Layer 3 区与方案池索引的"底层记录"列登记细节层，
运行 `python3 scripts/check_docs.py --write-status && python3 scripts/check_docs.py`。
