# PG 16, part 3: Origen's Hexapla · Origenes' Hexapla

Montfaucon's edition, arranged by C. L. F. Drach and reprinted by Migne: Ezekiel, Daniel, the Twelve Prophets (cols. 2399–3006). The Greek text of the tables, cell by cell (version × verse), 2,640 cells.

**Partly corrected OCR, not a critical text.** Status:

- **Greek:** a review list (2,351 items: words unknown to Field or different from his readings, words read with low confidence, garbled cells, unread verse numbers) was checked against the scan; 752 cells were changed. All other words are uncorrected OCR.
- **To be checked again:** 547 further items were passed without a note; a sample showed that many of them do not agree with the print. Their OCR text is kept and they are listed in `PG016_3_review_held.tsv`.
- **Hebrew:** machine reading (tesseract), not checked; no six-column arrangement yet.
- The Latin tables and Montfaucon's notes are not included.
- The Philosophumena (cols. 3017–3454), printed in the same volume, are in `works/`, `columns/` and `PG016_3_text.txt`:
  uncorrected OCR, file format as in the other volumes (see [`texts/README.md`](../README.md)).

| File | Contents |
|---|---|
| `PG016_3_hexapla.md` | The tables page by page, with the reference to Field |
| `PG016_3_hexapla.jsonl` | One cell per line: page, column, verse, version, `text`, `text_ocr` (before correction), `review` (corrections), `exclude` (left out of the table, with the reason), Field reference and similarity |
| `PG016_3_review_applied.tsv` | Every decision of the review and what was done with it |
| `PG016_3_review_held.tsv` | Items to be checked again |
| `PG016_3_hebrew_unchecked.tsv` | The Hebrew column, unchecked |

Verse numbers are Montfaucon's. Migne's column numbers were often misread in the scan and are set right from the page sequence. Field = F. Field, *Origenis Hexaplorum quae supersunt* (Oxford 1875), linked through I. M. Itkin (ed.), *Field's Hexapla – a digital transcription* (field-hexapla), CC BY 4.0.

*Deutsch:* Montfaucons Hexapla in der Bearbeitung Drachs, Abdruck bei Migne. Teilweise korrigierte OCR: Die Wörter der Prüfliste wurden am Scan geprüft, alle übrigen sind unkorrigiert. 547 Einträge in `PG016_3_review_held.tsv` sind erneut zu prüfen; das Hebräische ist ungeprüft.
