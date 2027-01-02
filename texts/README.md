# Texts · Texte

One folder per volume (`PG025`, …); volumes bound in parts have one folder per part (`PG086_1`,
`PG086_2`, `PG087_1` … `PG087_3` for PG 86, pars I-II and PG 87, pars I-III; Migne numbers the columns
continuously through the parts). The Greek text only; the Latin translation, prefaces and notes
are not included. All volumes are uncorrected OCR except PG 9 (transcription reviewed against the facsimile,
edition 1.1.0) and PG 8 (specimen edition 0.9.0 with facsimile, OCR not yet proofread).
PG 15 and PG 16 (`PG015`, `PG016_1` … `PG016_3`) hold Origen's Hexapla as tables and have files of their own, see the
README in each folder; `PG016_3` also holds the Philosophumena in the usual files.

*Deutsch:* Ein Ordner je Band (`PG025`, …); in Teilen gebundene Bände haben einen Ordner je Teil
(`PG086_1`, `PG086_2`, `PG087_1` … `PG087_3` für PG 86, pars I-II und PG 87, pars I-III; Migne zählt die
Spalten über die Teile hinweg durch). Nur der griechische Text; lateinische Übersetzung,
Vorreden und Anmerkungen sind nicht enthalten. Alle Bände sind unkorrigierte OCR, außer PG 9
(Transkription am Faksimile geprüft, Ausgabe 1.1.0) und PG 8 (Probeband 0.9.0 mit Faksimile, OCR noch
nicht korrigiert).
PG 15 und PG 16 (`PG015`, `PG016_1` … `PG016_3`) enthalten Origenes' Hexapla als Tabellen, siehe README im jeweiligen Ordner;
`PG016_3` enthält außerdem die Philosophumena in den üblichen Dateien.

| File / Datei | Contents | Inhalt |
|---|---|---|
| `works/<work>.md` | One work: title, PDF pages, sections or chapters, `[col. N]` = start of Migne column N, ⟦?⟧ = uncertain line | Ein Werk: Titel, PDF-Seiten, Abschnitte oder Kapitel, `[col. N]` = Beginn von Mignes Spalte N, ⟦?⟧ = unsichere Zeile |
| `works.tsv` | List of the works: slug, title, PDF pages, Migne columns, number of units, number of lines | Liste der Werke: Kurzname, Titel, PDF-Seiten, Migne-Spalten, Zahl der Einheiten und Zeilen |
| `coverage.txt` | Checks of the volume: pages repeated in the scan, gaps in the Migne column sequence, pages of the second scan not found | Prüfungen des Bandes: doppelte Seiten im Scan, Lücken in der Spaltenfolge, nicht gefundene Seiten des zweiten Scans |
| `PGxxx_text.txt` | The whole merged Greek text of the volume, page by page | Der gesamte zusammengeführte griechische Text des Bandes, Seite für Seite |
| `summary.json` | Statistics of the merge (pages, lines, mean line confidence, words taken from the second scan) | Statistik der Zusammenführung (Seiten, Zeilen, mittlere Zeilenkonfidenz, aus dem zweiten Scan übernommene Wörter) |

"PDF pages" refer to the main scan of each volume (named in `coverage.txt` and in
`scripts/pg_works.py`). For citation use the Migne column numbers, which are the same in every copy.

*Deutsch:* „PDF-Seiten“ beziehen sich auf den Hauptscan des jeweiligen Bandes (genannt in
`coverage.txt` und in `scripts/pg_works.py`). Zitiert wird nach Mignes Spaltenzählung, die in jedem
Exemplar gleich ist.
