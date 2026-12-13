# 《希腊教父全集》栏号索引

**核验日期** 2026 年 12 月 13 日

## 收录范围

- DCO 的按栏号索引总目录共列出 168 页，覆盖 PG 1–161 中的 160 个卷号。分册沿用 DCO 的后缀，包括 007a/b、016a/b/c、025a/b、029a/b、086a/b 和 087a/b/c。
- DCO 总目录由 PG 017 跳至 PG 019，PG 017 的下一页链接也直达 PG 019。PG 018 的 DCO 扫描入口和 RelTech/Ebind 目录见下方。现已补录 RelTech/Ebind 目录中的全部 43 个栏号条目，覆盖栏号 5 至 1379 的目录条目。
- DCO 总目录的卷次止于 161。DCO 部分核验了总目录的 168 个链接位置及各卷索引的页面行序，提取 24,468 条栏号。项目原有的 14 份本地 HTML 中有 14 份与在线栏号序列完全一致，逐卷结果见清单。

## 文件

| 文件 | 用途 |
| --- | --- |
| `dco_all_columns.csv` | DCO 栏号汇总，按卷号和原索引次序排列。 |
| `by_volume/PG*.csv` | 每个 DCO 分卷一份，表头与汇总表一致。 |
| `volume_manifest.csv` | 逐卷来源链接、文件路径、条目数、`0000` 数量及本地核对结果。 |
| `supplement/PG018_RelTech_columns.csv` | 第 18 卷 RelTech/Ebind 栏号。 |

栏号对应目录条目的起始栏。索引可能跳过中间栏号，也可能有多个条目共用同一个栏号。保留了原索引的排序、重复栏号、前导零和 139 条 `0000`。`0000` 是 DCO 原表的标记，引用时应查原卷。`source_label` 保留 DCO 的原写法，`source_page_line` 为本次读取的网页文本行序（从 0 开始），可与 `index_entry` 和原网页互查。`column_number` 在 CSV 中保留源写法。如需用 Excel 保留前导零，请按文本列导入。

- [DCO 按栏号索引总目录](https://www.documentacatholicaomnia.eu/25_20_30-_Volumina.html)
- [DCO 的 PG 018 影印本入口](https://www.documentacatholicaomnia.eu/04z/z_1815-1875__Migne__PG_018_(00-00)_Methodii_Episcopi_Opera_Omnia__GM.pdf.html)
- [PG 018 的 RelTech/Ebind 目录存档](https://id.scribd.com/doc/62078010/P-G-018)
