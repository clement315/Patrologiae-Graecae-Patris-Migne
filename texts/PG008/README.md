# PG 8 — Clement of Alexandria I / 亚历山大的革利免（上）

## 双栏对照样卷 · Side-by-side specimen edition

[白底黑白打印版 / Monochrome print PDF](PG008_Clemens_Alexandrinus_I_Print.pdf) · [希腊文语料 / Greek corpus](PG008_Greek_Text_CCBY4.zip) · [删除的拉丁文清单 / Latin removed](PG008_latin_removed.tsv) · [SHA-256](SHA256SUMS.txt)

样卷 0.9.0 共 684 页（编辑说明 2 页，正文 682 页），覆盖第 13–1381 栏的 681 个栏位。左栏为米涅《希腊教父集成》影印，右栏为同一栏的希腊文 OCR 转录，**尚未逐行校对**：抽样估计词错误率不计重音约 3%，计重音约 4–5%。OCR 把米涅的拉丁文误读成希腊字母的地方（《文献史略》中的出处和拉丁题名、《杂记》的几处拉丁小标题、第 684 栏的脚注）已从转录中删去，原处标 [lat.]，删除内容逐条列在清单中。语料包含 23,587 行，提供 TXT 和按印本栏组织的 JSONL，以 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 授权本项目的转录与编辑成果。

Specimen version 0.9.0 has 684 pages: 2 pages of editorial notes, then 682 pages covering the 681 columns 13–1381. Each page sets the Migne facsimile beside the Greek OCR transcription. The transcription **has not been proofread line by line**. A sample audit estimates the word error rate at about 3 % without accents and 4–5 % with accents. Where the OCR read Migne's Latin as Greek letters, the Latin has been removed and its place marked [lat.]. This covers the source references and Latin titles of the *Notitia historico-litteraria*, a few Latin headings in the *Stromata* and the footnotes of col. 684. Each removal is listed in `PG008_latin_removed.tsv`. The corpus contains 23,587 lines in plain text and column-indexed JSONL. The project's transcription and editorial contributions are available under CC BY 4.0.

## 校订本对照 · Concordantia

页底 *Concordantia* 给出对应校订本的定位坐标：《劝勉希腊人》用 SC 2[^sc2]，《导师》卷 I–III 用 SC 70[^sc70]、SC 108[^sc108]、SC 158[^sc158]，《杂记》卷 I–IV 用 GCS 52[^gcs52]。坐标由转录与 TLG 所收这些校订本（TLG 0555.001、.002、.004）的数字文本自动逐词对齐得出，TLG 只在本机使用，本库不收录其任何文字。

The *Concordantia* footnotes give the corresponding locations in the critical editions: SC 2 for the *Protrepticus*, SC 70, 108 and 158 for *Paedagogus* I–III, and GCS 52 for *Stromata* I–IV. They were found by aligning the transcription word by word with the TLG digital text of these editions (TLG 0555.001, .002, .004). The TLG was consulted locally, and no text from it is included here.

[^sc2]: C. Mondésert, *Clément d'Alexandrie. Le protreptique*, 2nd edn (SC 2), Paris 1949 · [Éditions du Cerf](https://www.editionsducerf.fr/librairie/sc-2-le-protreptique/)
[^sc70]: H.-I. Marrou, M. Harl, *Le pédagogue I* (SC 70), Paris 1960 · [Éditions du Cerf](https://www.editionsducerf.fr/librairie/sc-70-le-pedagogue-i/)
[^sc108]: C. Mondésert, H.-I. Marrou, *Le pédagogue II* (SC 108), Paris 1965 · [Éditions du Cerf](https://www.editionsducerf.fr/librairie/sc-108-le-pedagogue-ii/)
[^sc158]: C. Mondésert, C. Matray, H.-I. Marrou, *Le pédagogue III* (SC 158), Paris 1970 · [Éditions du Cerf](https://www.editionsducerf.fr/librairie/sc-158-le-pedagogue-iii/)
[^gcs52]: O. Stählin, L. Früchtel, *Clemens Alexandrinus II: Stromata I–VI*, 3rd edn (GCS 52 [15]), Berlin 1960 · [GCS catalogue — BBAW](https://bibelexegese.bbaw.de/publikationsreihen/gcs/) · [GCS 52, digital facsimile](https://digilib.bbaw.de/digitallibrary/digilib.html?fn=/silo10/GCS/GCS_52/)

## 引用 · How to cite

PG_OCR project (clement315), *Clement of Alexandria I: Greek text of PG 8 with facsimile*, specimen edition 0.9.0 (2026), https://github.com/clement315/Patrologiae-Graecae-Patris-Migne/tree/main/texts/PG008. Cite the text by Migne's column and section letter, for example PG 8, 64 B.

源本 Source: J.-P. Migne, *Patrologiae cursus completus, series Graeca*, t. 8, Paris 1857; scan: Internet Archive, `patrologiae_cursus_completus_gr_vol_008_clemens_alexandrinus_1`. 构建脚本 Build: [`scripts/pg008_specimen/`](../../scripts/pg008_specimen).
