# Patrologiae Graecae Patris Migne

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25899919.svg)](https://doi.org/10.5281/zenodo.25899919)

*English · Deutsch*

OCR pipeline and Greek text of J.-P. Migne, *Patrologiae cursus completus, series Graeca* (PG):
a [kraken](https://kraken.re) recognition model trained on published PG ground truth, recognition
of whole volumes from public-domain scans, word-level merging of two independent scans, and a
structured text divided into works, with Migne's column numbers.

*Deutsch:* OCR-Pipeline und griechischer Text von J.-P. Migne, *Patrologiae cursus completus,
series Graeca* (PG): ein mit veröffentlichter PG-Ground-Truth trainiertes
[kraken](https://kraken.re)-Erkennungsmodell, die Erkennung ganzer Bände aus gemeinfreien Scans,
die wortweise Zusammenführung zweier unabhängiger Scans und ein in Werke gegliederter Text mit
Mignes Spaltenzählung.

## Status of the texts · Stand der Texte

| Volume / Band | Form / Form | Status / Stand |
|---|---|---|
| [PG 9](texts/PG009) | Print edition with facsimile, Greek corpus · Druckausgabe mit Faksimile, griechisches Korpus | **1.1.0**, transcription reviewed against the facsimile · Transkription am Faksimile geprüft |
| [PG 8](texts/PG008) | Specimen edition with facsimile, Greek corpus · Probeband mit Faksimile, griechisches Korpus | **0.9.0**, OCR not yet proofread · OCR noch nicht korrigiert |
| all other volumes · alle übrigen Bände | Text files by work · Textdateien nach Werken | uncorrected OCR · unkorrigierte OCR |

The uncorrected texts have about 0.5–1 % character errors on clean pages; lines marked ⟦?⟧ in the
works files are uncertain. They are a searchable reading and translation aid, not a critical
text. Corrections are welcome (issues or pull requests).

*Deutsch:* Die unkorrigierten Texte haben auf sauberen Seiten etwa 0,5–1 % Zeichenfehler; mit ⟦?⟧
markierte Zeilen in den Werkdateien sind unsicher. Sie dienen als durchsuchbare Lese- und
Übersetzungshilfe, nicht als kritischer Text. Korrekturen sind willkommen (Issues oder Pull
Requests).

## Texts · Texte

Greek text of 159 volumes and of the prose part of PG 16.3, split into 2846 works with Migne column numbers, in
[`texts/`](texts) (format: [`texts/README.md`](texts/README.md)).

*Deutsch:* Griechischer Text von 159 Bänden und des Prosateils von PG 16.3, gegliedert in 2846 Werke mit Mignes Spaltenzählung, in
[`texts/`](texts) (Format: [`texts/README.md`](texts/README.md)).

| Volume / Band | Contents / Inhalt | Works / Werke | PDF pages / PDF-Seiten | Lines / Zeilen | Mean line confidence / mittlere Zeilenkonfidenz |
|---|---|---|---|---|---|
| [PG 1](texts/PG001) | Clement of Rome I: Epistulae I–II ad Corinthios; Constitutiones apostolicae (main scan only; repeated leaves dropped; the Syriac Epistulae ad virgines and Rufinus' Latin Recognitiones not included) | 5 | 742 | 14,786 | 0.9304 |
| [PG 2](texts/PG002) | Clementina: Homiliae I–XX, Epitome; Liturgy and Martyrdom of Clement; Epistle of Barnabas; Hermas, Pastor (Greek); Testaments of the Twelve Patriarchs; Epistle to Diognetus; Letter of the presbyters of Achaia on the martyrdom of Andrew (two scans; two leaves taken from the second scan, cols. 1151–1154 missing in both) | 9 | 509 | 21,250 | 0.9762 |
| [PG 3](texts/PG003) | Pseudo-Dionysius the Areopagite: De caelesti hierarchia, De ecclesiastica hierarchia, De divinis nominibus, De mystica theologia, Epistolae (two scans) | 5 | 480 | 21,453 | 0.9835 |
| [PG 4](texts/PG004) | Maximus the Confessor, Scholia on Pseudo-Dionysius; George Pachymeres, Paraphrase of the Epistles; Vitae Dionysii (two scans) | 7 | 341 | 17,139 | 0.9775 |
| [PG 5](texts/PG005) | Ignatius of Antioch: genuine, interpolated and spurious letters, Martyrium Ignatii; Polycarp, Ad Philippenses; Martyrium Polycarpi; Melito; second-century fragments (Papias, Hegesippus and others); Letter of the Churches of Vienne and Lyon (two scans) | 9 | 433 | 9,703 | 0.9431 |
| [PG 6](texts/PG006) | Justin Martyr: Cohortatio, De monarchia, Apologiae I–II, Dialogus cum Tryphone; Tatian; Athenagoras; Theophilus, Ad Autolycum; Hermias; Pseudo-Justin; fragments (two scans) | 16 | 781 | 31,674 | 0.9759 |
| [PG 7](texts/PG007) | Irenaeus, Adversus haereses I–V (the Greek parts; the work survives mostly in Latin) and Greek fragments (main scan only) | 6 | 1,023 | 7,745 | 0.9632 |
| [PG 8](texts/PG008) | Clement of Alexandria I: Protrepticus, Paedagogus, Stromata I–IV | 3 | 667 | 23,156 | 0.9888 |
| [PG 9](texts/PG009) | Clement of Alexandria II: Stromata V–VIII, Quis dives salvetur, Excerpta ex Theodoto, Eclogae propheticae, fragments | 5 | 379 | 14,334 | 0.9861 |
| [PG 10](texts/PG010) | Fathers of the third century: Caius; Julius Africanus; Asterius Urbanus; Alexander of Jerusalem, Anatolius, Theognostus, Pierius, Malchion (fragments); Hippolytus: fragments on Scripture, De antichristo, Contra Noetum and other works, with the doubtful and spurious pieces; Gregory Thaumaturgus; Dionysius of Alexandria; Macarius Magnes (fragments); Archelaus (the Greek parts); Pamphilus; Phileas (two scans; cols. 231–234 and 931–934 taken from the second scan; what Migne prints in Latin only is not included) | 62 | 517 | 20,193 | 0.9700 |
| [PG 11](texts/PG011) | Origen I: On First Principles (Greek excerpts), On Prayer, Exhortation to Martyrdom, Against Celsus, other works | 7 | 786 | 33,597 | 0.9854 |
| [PG 12](texts/PG012) | Origen II: Greek Old Testament exegesis, from Genesis to the Psalms | 16 | 397 | 19,261 | 0.9761 |
| [PG 13](texts/PG013) | Origen III: Greek Old Testament fragments, Commentary on Matthew, and Luke material printed in this volume | 11 | 645 | 27,726 | 0.9839 |
| [PG 14](texts/PG014) | Origen IV: Commentary on John, Acts fragments and Philocalia (Latin Romans commentary excluded) | 3 | 410 | 20,074 | 0.9839 |
| [PG 16.3](texts/PG016_3) | Hippolytus (printed under Origen): Refutatio omnium haeresium (Philosophumena), cols. 3017–3454 (two scans; cols. 3057–3058 missing in both). Origen's Hexapla from the same volume: see below | 1 | 218 | 10,219 | 0.9780 |
| [PG 17](texts/PG017) | Origen VII: exegetical supplements and fragments, including Greek quotations in Huet's Origeniana | 7 | 349 | 11,498 | 0.9624 |
| [PG 18](texts/PG018) | Methodius of Olympus: Symposium, De libero arbitrio, De resurrectione, homilies, fragments; Alexander of Lycopolis; Peter of Alexandria; Alexander of Alexandria; Eustathius of Antioch: De engastrimytho, In Hexaemeron, fragments; Titus of Bostra, Adversus Manichaeos; Theodore of Heraclea, In Isaiam (two scans; the Syriac pages, cols. 585–608, not included) | 26 | 618 | 27,866 | 0.9695 |
| [PG 19](texts/PG019) | Eusebius of Caesarea I: Chronicon (the Greek fragments); ancient works on astronomy and the calendar: Geminus, Ptolemy, Achilles Tatius, Hipparchus, Theodore Gaza, Maximus' Computus ecclesiasticus, Isaac Argyrus and others (two scans) | 13 | 540 | 20,942 | 0.9692 |
| [PG 20](texts/PG020) | Eusebius of Caesarea II: Historia ecclesiastica I–X, Vita Constantini I–IV, Constantine's Oratio ad sanctorum coetum, De laudibus Constantini, De martyribus Palaestinae | 19 | 759 | 27,300 | 0.9884 |
| [PG 21](texts/PG021) | Eusebius of Caesarea III: Praeparatio evangelica I–XV | 15 | 747 | 33,774 | 0.9817 |
| [PG 22](texts/PG022) | Eusebius of Caesarea IV: Demonstratio evangelica I–X, Contra Hieroclem, Quaestiones evangelicae, Eclogae propheticae, Ex vitis prophetarum | 15 | 649 | 33,735 | 0.9855 |
| [PG 23](texts/PG023) | Eusebius of Caesarea V: Commentarii in Psalmos, Ps. 1–118, with the prefaces (two scans; repeated leaves dropped) | 1 | 680 | 37,775 | 0.9803 |
| [PG 24](texts/PG024) | Eusebius of Caesarea VI: supplement to the Commentary on the Psalms, Commentary on Isaiah, fragments on Proverbs, Daniel, Luke and Hebrews, De theophania, De solemnitate paschali, Contra Marcellum, De ecclesiastica theologia (two scans; repeated leaves dropped) | 10 | 515 | 26,570 | 0.9828 |
| [PG 25](texts/PG025) | Athanasius I | 15 | 458 | 21,799 | 0.9897 |
| [PG 26](texts/PG026) | Athanasius II | 22 | 637 | 26,518 | 0.9885 |
| [PG 27](texts/PG027) | Athanasius III | 5 | 669 | 33,355 | 0.9734 |
| [PG 28](texts/PG028) | Athanasius IV (dubia et spuria) | 51 | 749 | 38,037 | 0.9860 |
| [PG 29](texts/PG029) | Basil I | 3 | 455 | 20,474 | 0.9892 |
| [PG 30](texts/PG030) | Basil II (dubia et spuria; Eunomius) | 6 | 426 | 20,463 | 0.9785 |
| [PG 31](texts/PG031) | Basil III | 47 | 761 | 35,014 | 0.9848 |
| [PG 32](texts/PG032) | Basil IV (De Spiritu sancto, Epistolae) | 3 | 657 | 29,106 | 0.9896 |
| [PG 33](texts/PG033) | Cyril of Jerusalem; Peter II and Timothy of Alexandria; Apollinaris; Diodorus of Tarsus | 12 | 600 | 23,526 | 0.9825 |
| [PG 34](texts/PG034) | Macarius of Egypt: Epistola, Preces, Homiliae spirituales, Opuscula ascetica; Palladius, Historia Lausiaca (two scans) | 11 | 418 | 25,519 | 0.9807 |
| [PG 35](texts/PG035) | Gregory of Nazianzus I (Vita; Orationes I-XXVI) | 27 | 451 | 17,844 | 0.9913 |
| [PG 36](texts/PG036) | Gregory of Nazianzus II (Orationes XXVII-XLV; commentators) | 27 | 588 | 29,029 | 0.9714 |
| [PG 37](texts/PG037) | Gregory of Nazianzus III (Epistolae, Testamentum, Carmina I-II) | 6 | 790 | 23,434 | 0.9789 |
| [PG 38](texts/PG038) | Gregory of Nazianzus IV (Epitaphia, Epigrammata, Christus patiens); Cosmas, Nicetas David; Caesarius | 5 | 585 | 29,309 | 0.9754 |
| [PG 39](texts/PG039) | Amphilochius of Iconium: Orationes, Sententiae; Didymus of Alexandria: De Trinitate, Contra Manichaeos, Expositio in Psalmos and other exegetical fragments; Nectarius (two scans) | 17 | 820 | 36,239 | 0.9804 |
| [PG 40](texts/PG040) | Philo of Carpasia; Asterius of Amasea; Nemesius of Emesa; Hieronymus; Serapion of Thmuis; Pachomius; Isaias; Evagrius Ponticus (two scans; the Greek parts) | 14 | 476 | 19,387 | 0.9845 |
| [PG 41](texts/PG041) | Epiphanius I: Vita S. Epiphanii; Panarion I – II tom. 1 (two scans) | 3 | 574 | 27,764 | 0.9835 |
| [PG 42](texts/PG042) | Epiphanius II: Panarion II tom. 2 – III; Expositio fidei; Anacephalaeosis (two scans; repeated leaves dropped) | 3 | 473 | 21,818 | 0.9836 |
| [PG 43](texts/PG043) | Epiphanius III: Ancoratus, De mensuris et ponderibus, De XII gemmis, De vitis prophetarum, Homiliae, Physiologus; Nonnus, Paraphrasis in Joannem; Liturgia praesanctificatorum (two scans; repeated leaves dropped) | 11 | 473 | 22,499 | 0.9536 |
| [PG 44](texts/PG044) | Gregory of Nyssa I (Hexaemeron, De hominis opificio, De vita Moysis, exegetical homilies) | 12 | 642 | 35,176 | 0.9854 |
| [PG 45](texts/PG045) | Gregory of Nyssa II (Oratio catechetica, Contra Eunomium I-XIIb, anti-Apollinarian works) | 26 | 660 | 35,352 | 0.9878 |
| [PG 46](texts/PG046) | Gregory of Nyssa III (De anima et resurrectione, De virginitate, homilies, Lives, Epistolae) | 35 | 576 | 28,534 | 0.9887 |
| [PG 47](texts/PG047) | John Chrysostom I (Palladius' Dialogus; Ad Theodorum, Adversus oppugnatores, De compunctione, Ad Stagirium, subintroductae) | 14 | 177 | 20,176 | 0.9820 |
| [PG 48](texts/PG048) | John Chrysostom II (De virginitate, De sacerdotio, Contra Anomoeos, Adversus Judaeos, De Lazaro; spuria) | 49 | 278 | 31,898 | 0.9782 |
| [PG 49](texts/PG049) | John Chrysostom III/1 (Ad populum Antiochenum, Catecheses, De diabolo tentatore, De poenitentia, festal homilies) | 12 | 198 | 22,256 | 0.9766 |
| [PG 50](texts/PG050) | John Chrysostom III/2 (festal and panegyric homilies: S. Paul, Babylas, martyrs; spuria) | 55 | 202 | 21,549 | 0.9737 |
| [PG 51](texts/PG051) | John Chrysostom III/3 (homilies on Scripture passages: De mutatione nominum, In principium Actorum, Habentes eundem spiritum, De eleemosyna) | 34 | 185 | 20,783 | 0.9780 |
| [PG 52](texts/PG052) | John Chrysostom III/4 (In Eutropium, homilies on the exile, Quod nemo laeditur, Ad eos qui scandalizati sunt, Epistolae; spuria) | 24 | 212 | 22,713 | 0.9821 |
| [PG 53](texts/PG053) | John Chrysostom IV/1 (Homiliae in Genesim I-XLI) | 41 | 182 | 22,526 | 0.9757 |
| [PG 54](texts/PG054) | John Chrysostom IV/2 (Homiliae in Genesim XLII-LXVII, Sermones in Genesim, De Anna, De Davide et Saule) | 43 | 162 | 19,766 | 0.9769 |
| [PG 55](texts/PG055) | John Chrysostom V/1 (Expositio in Psalmos; spuria) | 45 | 377 | 46,251 | 0.9756 |
| [PG 56](texts/PG056) | John Chrysostom VI/1 (Interpretatio in Isaiam, homilies In illud Vidi Dominum, other homilies, Synopsis Scripturae; spuria) | 34 | 280 | 32,031 | 0.9762 |
| [PG 57](texts/PG057) | John Chrysostom VII/1 (Homiliae in Matthaeum I-XLIV) | 44 | 187 | 21,657 | 0.9819 |
| [PG 58](texts/PG058) | John Chrysostom VII/2 (Homiliae in Matthaeum XLV-XC) | 46 | 162 | 18,903 | 0.9832 |
| [PG 59](texts/PG059) | John Chrysostom VIII (Homiliae in Joannem I-LXXXVIII; spuria) | 83 | 373 | 47,685 | 0.9776 |
| [PG 60](texts/PG060) | John Chrysostom IX (Homiliae in Acta Apostolorum, in Epistolam ad Romanos; spuria) | 74 | 382 | 47,275 | 0.9786 |
| [PG 61](texts/PG061) | John Chrysostom X (Homiliae in I-II ad Corinthios, Commentarius in Galatas; spuria) | 57 | 396 | 48,230 | 0.9775 |
| [PG 62](texts/PG062) | John Chrysostom XI (Homiliae in Eph., Phil., Col., I-II Thess., I-II Tim., Tit., Philem.; spuria) | 92 | 386 | 45,455 | 0.9773 |
| [PG 63](texts/PG063) | John Chrysostom XII (Homiliae in Hebraeos, Homiliae XI, Eclogae, Liturgia) | 33 | 353 | 41,982 | 0.9798 |
| [PG 64](texts/PG064) | John Chrysostom XIII (supplementary and appendix homilies, Testimonia, fragments on the OT, Meletius De natura hominis) | 20 | 477 | 27,971 | 0.9776 |
| [PG 65](texts/PG065) | Severianus; Theophilus of Alexandria; Apophthegmata patrum; Philostorgius; Proclus of Constantinople; Flavianus; Marcus Eremita; Diadochus of Photice (two scans; repeated leaves dropped) | 25 | 548 | 25,303 | 0.9844 |
| [PG 66](texts/PG066) | Theodore of Mopsuestia: In XII prophetas minores and fragments; Synesius of Cyrene; Arsenius (two scans) | 34 | 774 | 37,575 | 0.9786 |
| [PG 67](texts/PG067) | Socrates Scholasticus and Sozomenus, Historiae ecclesiasticae (books I-VII, I-IX) | 17 | 767 | 30,029 | 0.9841 |
| [PG 68](texts/PG068) | Cyril of Alexandria I: De adoratione et cultu in spiritu et veritate (books I-XVII) | 17 | 501 | 27,099 | 0.9733 |
| [PG 69](texts/PG069) | Cyril of Alexandria II: Glaphyra in Pentateuchum, In Regum libros, Explanatio in Psalmos | 15 | 636 | 34,112 | 0.9801 |
| [PG 70](texts/PG070) | Cyril of Alexandria III: Commentarius in Isaiam (books I-V) | 5 | 727 | 41,016 | 0.9853 |
| [PG 71](texts/PG071) | Cyril of Alexandria IV: Commentarius in XII prophetas minores (Osee - Aggaeus) | 10 | 573 | 31,940 | 0.9825 |
| [PG 72](texts/PG072) | Cyril of Alexandria V: In Zachariam, In Malachiam, In Matthaeum (fragments), In Lucam | 4 | 502 | 27,100 | 0.9792 |
| [PG 73](texts/PG073) | Cyril of Alexandria VI: Commentarius in Joannem I-VI | 6 | 552 | 30,890 | 0.9789 |
| [PG 74](texts/PG074) | Cyril of Alexandria VII: In Joannem VII-XII; fragments on Acts and the Epistles | 11 | 518 | 28,519 | 0.9866 |
| [PG 75](texts/PG075) | Cyril of Alexandria VIII: Thesaurus, De Trinitate dialogi I-VII, De incarnatione Unigeniti, Quod unus sit Christus, Scholia | 15 | 715 | 37,752 | 0.9819 |
| [PG 76](texts/PG076) | Cyril of Alexandria IX: Adversus Nestorium, the Twelve Chapters, Contra Julianum I-X, De recta fide | 27 | 742 | 38,551 | 0.9866 |
| [PG 77](texts/PG077) | Cyril of Alexandria X: Epistolae, Homiliae paschales, Homiliae diversae; Theodotus of Ancyra, Paul of Emesa, John of Antioch, Acacius, Memnon, Firmus | 13 | 701 | 35,605 | 0.9808 |
| [PG 78](texts/PG078) | Isidore of Pelusium: Epistolae I–V; Zosimus abbas, Alloquia (main scan only) | 6 | 802 | 33,303 | 0.9786 |
| [PG 79](texts/PG079) | Nilus of Ancyra: Epistolae I–IV, Narrationes, ascetic treatises, De oratione, spuria | 22 | 741 | 36,336 | 0.9819 |
| [PG 80](texts/PG080) | Theodoret of Cyrrhus I: Quaestiones in Octateuchum, in Regnorum et Paralipomenon libros; Interpretatio in Psalmos | 14 | 966 | 44,145 | 0.9833 |
| [PG 81](texts/PG081) | Theodoret of Cyrrhus II: Interpretatio in Canticum, in Isaiam, Jeremiam, Ezechielem, Danielem, XII prophetas minores | 18 | 981 | 48,802 | 0.9832 |
| [PG 82](texts/PG082) | Theodoret of Cyrrhus III: Interpretatio XIV epistolarum S. Pauli; Historia ecclesiastica; Historia religiosa; De divina caritate | 17 | 762 | 38,666 | 0.9849 |
| [PG 83](texts/PG083) | Theodoret of Cyrrhus IV: Eranistes, Haereticarum fabularum compendium, De providentia, Graecarum affectionum curatio, Epistolae | 7 | 716 | 36,643 | 0.9830 |
| [PG 84](texts/PG084) | Theodoret of Cyrrhus V: the Greek pieces of Garnier's Auctarium and of the Synodicon (the rest of the volume is Latin) | 2 | 65 | 1,720 | 0.9181 |
| [PG 85](texts/PG085) | Basil of Seleucia, Euthalius, Eudocia, Aeneas of Gaza, Zacharias of Mytilene, Gelasius of Cyzicus, Ammonius, Gennadius, Antipater of Bostra, John of Carpathus | 15 | 860 | 38,762 | 0.9863 |
| [PG 86.1](texts/PG086_1) | Sixth-century authors I: Timothy of Constantinople, Theodore Lector, Eusebius of Alexandria, Gregentius, Barsanuphius, Justinian, Agapetus, Leontius (main scan only) | 19 | 774 | 36,649 | 0.9755 |
| [PG 86.2](texts/PG086_2) | Sixth-century authors II: Leontius, Paul the Silentiary, Eustratius, Evagrius Scholasticus, Eulogius, Symeon Stylites the Younger, Modestus (main scan only) | 17 | 729 | 32,145 | 0.9775 |
| [PG 87.1](texts/PG087_1) | Procopius of Gaza I: Commentarii in Octateuchum, in Regum et Paralipomenon libros, in Proverbia | 14 | 707 | 28,978 | 0.9844 |
| [PG 87.2](texts/PG087_2) | Procopius of Gaza II: In Canticum, In Isaiam, Epistolae | 3 | 611 | 31,972 | 0.9835 |
| [PG 87.3](texts/PG087_3) | Procopius of Gaza, Panegyricus; John Moschus, Pratum spirituale; Sophronius of Jerusalem; Alexander the Monk | 9 | 604 | 30,058 | 0.9825 |
| [PG 88](texts/PG088) | Cosmas Indicopleustes, Constantine the Deacon, John Climacus, Agathias, Dorotheus of Gaza, Gregory of Antioch, John the Faster (main scan only) | 9 | 925 | 45,436 | 0.9591 |
| [PG 89](texts/PG089) | Anastasius of Sinai; Anastasius I of Antioch and others; Antiochus the Monk | 9 | 782 | 38,644 | 0.9859 |
| [PG 90](texts/PG090) | Maximus the Confessor I: Vita et Acta, Quaestiones ad Thalassium, Quaestiones et dubia, Liber asceticus, Capita | 12 | 680 | 33,348 | 0.9824 |
| [PG 91](texts/PG091) | Maximus the Confessor II: Opuscula theologica et polemica, Disputatio cum Pyrrho, Epistolae, Mystagogia, Loci communes, Ambigua; Thalassius; Theodore of Raithu (main scan only) | 9 | 777 | 36,726 | 0.9697 |
| [PG 92](texts/PG092) | Chronicon paschale; George of Pisidia; Hymnus acathistus (main scan only) | 11 | 793 | 27,201 | 0.9649 |
| [PG 93](texts/PG093) | Olympiodorus of Alexandria; Hesychius of Jerusalem; Leontius of Neapolis | 11 | 640 | 32,937 | 0.9815 |
| [PG 94](texts/PG094) | John of Damascus I | 11 | 664 | 24,875 | 0.9763 |
| [PG 95](texts/PG095) | John of Damascus II | 29 | 785 | 39,875 | 0.9755 |
| [PG 96](texts/PG096) | John of Damascus III | 16 | 743 | 37,148 | 0.9803 |
| [PG 97](texts/PG097) | John Malalas, Chronographia; Andrew of Crete: Orationes, Great Canon and other canons; Theodore Abu Qurrah (main scan only; repeated leaves of the scan dropped) | 9 | 836 | 33,495 | 0.9724 |
| [PG 98](texts/PG098) | Germanus I of Constantinople; Cosmas of Jerusalem; Gregory of Agrigentum (Vita, In Ecclesiasten); Pantaleon, Adrian, Epiphanius of Catania, Pachomius, Tarasius (main scan only; repeated leaves dropped) | 16 | 770 | 30,831 | 0.9812 |
| [PG 99](texts/PG099) | Theodore the Studite: Vitae, Antirrhetici, Orationes, Epistolae, monastic writings, Testamentum; Naucratius (main scan only; the Latin Parva catechesis not included) | 11 | 958 | 41,762 | 0.9479 |
| [PG 100](texts/PG100) | Nicephorus I of Constantinople; Stephen the Deacon, Vita Stephani junioris; Procopius, Gregory of Decapolis, Christopher of Alexandria, Methodius I, George of Nicomedia (main scan only; repeated leaves dropped) | 14 | 782 | 34,741 | 0.9787 |
| [PG 101](texts/PG101) | Photius I: Amphilochia; fragments on the Gospels and the Pauline Epistles (main scan only; repeated leaves dropped) | 7 | 678 | 30,665 | 0.9811 |
| [PG 102](texts/PG102) | Photius II: Contra Manichaeos, Mystagogia de Spiritu Sancto, Homiliae, Epistolae (main scan only; repeated leaves dropped, a few leaves missing in the scan) | 5 | 509 | 18,321 | 0.9687 |
| [PG 103](texts/PG103) | Photius III: Bibliotheca, codd. 1–249 (main scan only; repeated leaves dropped) | 6 | 807 | 38,156 | 0.9696 |
| [PG 104](texts/PG104) | Photius IV: Bibliotheca, codd. 250–280, Syntagma canonum et Nomocanon; Peter of Sicily, Historia Manichaeorum and Sermones; Peter of Argos; Bartholomew of Edessa (main scan only; repeated leaves dropped, a few leaves missing in the scan) | 7 | 775 | 35,329 | 0.9599 |
| [PG 105](texts/PG105) | Nicetas David Paphlago; Nicetas Byzantinus; Theognostus; Vita Nicolai Studitae; Vita Josephi Hymnographi; Joseph the Hymnographer, Mariale (main scan only; Nicetas' Oratio XX is Latin only) | 32 | 662 | 30,332 | 0.9750 |
| [PG 106](texts/PG106) | Josephus, Libellus memorialis; Andreas and Arethas of Caesarea, In Apocalypsin; John Geometres; Cosmas Vestitor; anonymous scholia on the Gospels, liturgical and ascetic texts (two scans; many repeated leaves dropped, 85 leaves taken from the second scan) | 28 | 649 | 33,958 | 0.9582 |
| [PG 107](texts/PG107) | Basil I, Exhortationes; Leo VI: Homiliae, Novellae, Tactica, Oracula and minor works; Notitiae episcopatuum (main scan only; repeated leaves dropped, about 10 leaves missing in the scan) | 11 | 562 | 27,751 | 0.9525 |
| [PG 108](texts/PG108) | Theophanes Confessor, Chronographia, with Vita and Officium; Scriptor incertus, Vita Leonis Armeni; Leo Grammaticus (two scans; repeated leaves dropped) | 5 | 578 | 24,027 | 0.9749 |
| [PG 109](texts/PG109) | Theophanes Continuatus; Symeon Magister; Genesius; John Cameniata, De excidio Thessalonicae; Demetrius Cydones, Monodia; and others (two scans; repeated leaves dropped) | 10 | 574 | 30,496 | 0.9691 |
| [PG 110](texts/PG110) | George the Monk (Hamartolus), Chronicon (two scans; repeated leaves dropped) | 1 | 653 | 31,979 | 0.9663 |
| [PG 111](texts/PG111) | Nicholas Mysticus, Epistolae; Opus ad praepositum Sacri Montis; Basil of Neopatras; Gregory the Presbyter, Oratio in patres Nicaenos; Vita S. Lucae Junioris; Nicephorus, Vita S. Andreae Sali (main scan only; Eutychius' Annales and Moses Bar-Cepha are Latin only) | 7 | 618 | 18,986 | 0.9793 |
| [PG 112](texts/PG112) | Constantine VII Porphyrogenitus I: De cerimoniis aulae Byzantinae I–II with the appendices to book I (two scans; repeated leaves dropped) | 3 | 680 | 20,134 | 0.9797 |
| [PG 113](texts/PG113) | Constantine VII Porphyrogenitus II: De thematibus, De administrando imperio, Narratio de imagine Edessena, Novellae; Hierocles, Synecdemus; Ecloga of Leo III and Constantine V; Excerpta de legationibus (Dexippus, Eunapius, Peter the Patrician, Priscus, Malchus, Menander, Theophylact); Theodosius the Deacon, De expugnatione Cretae (main scan only; repeated leaves dropped; work limits from few running heads) | 14 | 640 | 22,716 | 0.9753 |
| [PG 114](texts/PG114) | Symeon Metaphrastes I: Psellus' encomium and office of Metaphrastes; Planctus Mariae, Epistolae, Epitome canonum; Vitae sanctorum, January–February (two scans; repeated leaves dropped) | 37 | 662 | 34,473 | 0.9662 |
| [PG 115](texts/PG115) | Symeon Metaphrastes II: Vitae sanctorum, March–October (two scans; repeated leaves dropped) | 60 | 565 | 29,052 | 0.9708 |
| [PG 116](texts/PG116) | Symeon Metaphrastes III: Vitae sanctorum, November–December and addenda; Passiones and Miracula S. Demetrii (two scans) | 37 | 651 | 33,777 | 0.9798 |
| [PG 117](texts/PG117) | Menologium of Basil II; Novellae of Basil; Leo the Deacon, Historiae; Nicephorus II Phocas, De velitatione bellica; Hippolytus of Thebes; Georgides, Gnomologium; Ignatius the Deacon and other verse (microfilm scan only) | 12 | 749 | 24,588 | 0.9459 |
| [PG 118](texts/PG118) | Oecumenius (attributed) I: Commentaries on Acts, Romans, 1–2 Corinthians, Galatians, Ephesians, Philippians; Euthalius on Paul (two scans; repeated leaves dropped) | 9 | 643 | 35,777 | 0.9719 |
| [PG 119](texts/PG119) | Oecumenius (attributed) II: Commentaries on Colossians to Hebrews and the Catholic Epistles; Synopsis on the Apocalypse; synodal decisions of the patriarchs of Constantinople; canonical answers (Balsamon, Demetrius Chomatenus, Zonaras and others) (two scans; repeated leaves dropped) | 27 | 639 | 34,346 | 0.9807 |
| [PG 120](texts/PG120) | Vita S. Nili Junioris; Epiphanius the Monk; Symeon the New Theologian (Greek parts); Nicetas of Nicaea; Michael Cerularius; Samonas of Gaza; Leo of Ochrid; Nicetas Stethatos; John Mauropus; John Xiphilinus (two scans; repeated leaves dropped) | 24 | 481 | 23,356 | 0.9790 |
| [PG 121](texts/PG121) | George Cedrenus, Compendium historiarum I (two scans; repeated leaves dropped) | 1 | 572 | 30,242 | 0.9811 |
| [PG 122](texts/PG122) | George Cedrenus, Compendium historiarum II; John Scylitzes, Excerpta; Michael Psellus: theological, philosophical, legal and poetic works, In oracula chaldaica, De operatione daemonum, Epistolae; Anonymus, De antiquitatibus Constantinopolitanis; Testamentum Salomonis (two scans; repeated leaves dropped, about 11 leaves missing in the scan) | 23 | 659 | 33,903 | 0.9752 |
| [PG 123](texts/PG123) | Theophylact of Ochrid I: Commentaries on Matthew, Mark, Luke and John 1ff. (two scans; repeated leaves dropped) | 5 | 609 | 34,018 | 0.9746 |
| [PG 124](texts/PG124) | Theophylact of Ochrid II: Commentary on John (end); Commentaries on Romans, 1–2 Corinthians, Galatians, Ephesians, Philippians, Colossians, 1–2 Thessalonians (two scans; repeated leaves dropped) | 10 | 668 | 35,366 | 0.9799 |
| [PG 125](texts/PG125) | Theophylact of Ochrid III: Commentaries on 1–2 Timothy, Titus, Philemon and Hebrews; on Acts (three texts); on James and 1–2 Peter (two scans; repeated leaves dropped) | 11 | 610 | 32,808 | 0.9793 |
| [PG 126](texts/PG126) | Theophylact of Ochrid IV: Commentaries on 1–3 John and Jude; Orationes; Institutio regia; Epistolae; Commentaries on Hosea, Habakkuk, Jonah, Nahum and Micah; Vita S. Clementis (two scans; repeated leaves dropped) | 20 | 618 | 30,995 | 0.9768 |
| [PG 127](texts/PG127) | Nicephorus Bryennius, Historiae; Constantine Manasses, Compendium chronicum; James of Coccinobaphus, Orationes; Philippus Solitarius, Dioptra; Typicon of Irene; Elias Ecdicus; Alexius I, Novellae; and others (main scan only; repeated leaves dropped) | 16 | 462 | 21,715 | 0.9773 |
| [PG 128](texts/PG128) | Euthymius Zigabenus I: Commentary on the Psalter (two scans; repeated leaves dropped) | 1 | 647 | 31,352 | 0.9770 |
| [PG 129](texts/PG129) | Euthymius Zigabenus II: Commentaries on the four Gospels (two scans; repeated leaves dropped, about 15 leaves missing in the scan) | 5 | 691 | 33,887 | 0.9440 |
| [PG 130](texts/PG130) | Euthymius Zigabenus III: Panoplia dogmatica (two scans; repeated leaves dropped) | 2 | 677 | 37,148 | 0.9777 |
| [PG 131](texts/PG131) | Euthymius Zigabenus IV: Expositio symboli, Disputatio de fide, Confutatio Massalianorum; Anna Comnena, Alexias (main scan only; repeated leaves dropped) | 5 | 598 | 22,691 | 0.9791 |
| [PG 132](texts/PG132) | Theophanes Cerameus, Homiliae; Nilus Doxapatrius, De thronis patriarchalibus; John of Antioch, De monasteriis; John II Comnenus, Novellae; Isaac of Armenia, Orationes adversus Armenios (main scan only; repeated leaves dropped) | 6 | 586 | 23,425 | 0.9785 |
| [PG 133](texts/PG133) | Arsenius, Epitome canonum; Alexius Aristenus, Synopsis canonum; Theorianus, Disputationes; John Cinnamus, Historiae; Manuel I Comnenus, Novellae; Descriptions of the holy places; Theodore Prodromus (two scans; repeated leaves dropped) | 8 | 595 | 30,501 | 0.9529 |
| [PG 134](texts/PG134) | John Zonaras I: Annales I–XV (two scans; repeated leaves dropped) | 1 | 691 | 37,435 | 0.9796 |
| [PG 135](texts/PG135) | John Zonaras II: Annales XVI–XVIII, Expositio canonum; Isaac II Angelus, Novellae; Neophytus; John Chilas; Nicholas of Methone; Eustathius of Thessalonica I: Orationes, De emendanda vita monachica (two scans; repeated leaves dropped) | 17 | 497 | 28,060 | 0.9767 |
| [PG 136](texts/PG136) | Eustathius of Thessalonica II: De Thessalonica capta, Laudationes, Prologus Pindaricus, Expositio hymni pentecostalis, Epistolae; Antonius Melissa, Loci communes (two scans; repeated leaves dropped) | 13 | 659 | 39,299 | 0.9720 |
| [PG 137](texts/PG137) | Theodore Balsamon I: Commentaries on the canons of the Apostles and the Councils (two scans; repeated leaves dropped) | 15 | 736 | 35,529 | 0.9796 |
| [PG 138](texts/PG138) | Theodore Balsamon II: Commentaries on the canons of Carthage and the canonical letters; Responsa ad Marcum, Meditata, Collectio constitutionum, Epistolae (two scans; repeated leaves dropped) | 6 | 687 | 34,935 | 0.9692 |
| [PG 139](texts/PG139) | Isidore of Thessalonica, Orationes; Nicetas of Maroneia, Dialogi; Joel, Chronographia; Nicetas Choniates I: Historia (two scans; repeated leaves dropped, about 15 leaves missing in the scan) | 4 | 517 | 26,917 | 0.9766 |
| [PG 140](texts/PG140) | Nicetas Choniates II: Thesaurus (Greek excerpts); Michael Acominatus; Theodore of Alania; Theodore of Andida; Germanus II; Theodore II Lascaris; Constantine Acropolita; Arsenius Autorianus; George Acropolita, Annales; Nicephorus Chumnus; Constitutio Cypria (two scans; repeated leaves dropped, several leaves missing in the scan) | 17 | 686 | 32,391 | 0.9532 |
| [PG 141](texts/PG141) | John XI Veccus; Constantine Meliteniotes; George Metochites (main scan only; repeated leaves dropped, about 3 leaves missing in the scan) | 21 | 697 | 37,747 | 0.9732 |
| [PG 142](texts/PG142) | Gregory (George) of Cyprus; Athanasius I of Constantinople, Epistolae; Nicephorus Blemmydes (microfilm scan only; repeated leaves dropped) | 19 | 681 | 37,614 | 0.9383 |
| [PG 143](texts/PG143) | Ephraemius, Caesares; Theoleptus of Philadelphia; George Pachymeres I: Michael Palaeologus (two scans; repeated leaves dropped) | 4 | 484 | 19,873 | 0.9598 |
| [PG 144](texts/PG144) | George Pachymeres II: Andronicus Palaeologus and minor works; Theodore Metochites (parts); Matthew Blastares, Syntagma Α–Λ (microfilm scan only; repeated leaves dropped) | 6 | 447 | 18,053 | 0.9376 |
| [PG 145](texts/PG145) | Matthew Blastares, Syntagma Μ–Ω; Theodulus (Thomas) Magister; Nicephorus Callistus Xanthopulus I: Historia ecclesiastica I–VII (main scan only, about 2 leaves missing in the scan) | 12 | 652 | 34,074 | 0.9621 |
| [PG 146](texts/PG146) | Nicephorus Callistus Xanthopulus II: Historia ecclesiastica VIII–XIV (two scans; repeated leaves dropped) | 1 | 631 | 33,321 | 0.9852 |
| [PG 147](texts/PG147) | Nicephorus Callistus Xanthopulus III: Historia ecclesiastica XV–XVIII and minor works; Callistus and Ignatius Xanthopuli; Callistus Cataphygiotes; Nicephorus the Monk; Maximus Planudes (two scans; repeated leaves dropped) | 19 | 545 | 30,274 | 0.9808 |
| [PG 148](texts/PG148) | Nicephorus Gregoras I: Historia Byzantina I–XXIV (two scans; repeated leaves dropped) | 1 | 693 | 33,792 | 0.9788 |
| [PG 149](texts/PG149) | Nicephorus Gregoras II: Historia Byzantina XXV–XXXVII and minor works; Nilus Cabasilas; Matthew Caryophylles; Theodore Meliteniotes; George Lapithes (two scans; repeated leaves dropped) | 13 | 512 | 28,676 | 0.9710 |
| [PG 150](texts/PG150) | Constantine Harmenopulus; Macarius Chrysocephalus; Manuel Calecas (parts); Theophanes of Nicaea; Nicholas Cabasilas; Gregory Acindynus; Gregory Palamas; Gregory of Sinai (main scan only; repeated leaves dropped) | 31 | 635 | 33,921 | 0.9770 |
| [PG 151](texts/PG151) | Gregory Palamas: homilies I–XLIII, Confessio fidei; encomia of Palamas by Philotheus and Nilus; the three synodal tomes; Philotheus, Contra Gregoram; Gregory Acindynus; Barlaam (one scan; 32 columns missing, see `coverage.txt`; repeated leaves dropped) | 56 | 622 | 52,021 | 0.9527 |
| [PG 152](texts/PG152) | Manuel Calecas; John Cyparissiotes (the Greek parts); Matthew Cantacuzenus, In Canticum; patriarchal acts of John XIII Glycys, Isaiah, John XIV Calecas, Isidore I, Callistus I and Philotheus (one microfilm scan) | 11 | 489 | 34,352 | 0.9532 |
| [PG 153](texts/PG153) | John VI Cantacuzenus, Historiae I–III (two scans) | 1 | 625 | 31,063 | 0.9841 |
| [PG 154](texts/PG154) | John VI Cantacuzenus: Historiae IV, Contra sectam Mahometicam, Contra Mahometem; Philotheus; Demetrius Cydonius; Ricoldus, Confutatio Alcorani in Cydonius' translation; Maximus Chrysoberges; Philotheus of Selymbria (one microfilm scan; cols. 163–166 missing) | 22 | 612 | 32,759 | 0.9555 |
| [PG 155](texts/PG155) | Symeon of Thessalonica (one scan; repeated leaves dropped) | 18 | 496 | 27,435 | 0.9596 |
| [PG 156](texts/PG156) | Manuel Chrysoloras; John Cananus; Manuel II Palaeologus; John Anagnostes; George Phrantzes (Sphrantzes), Chronicon majus and minus (two scans; 24 leaves taken from the second scan; repeated leaves dropped) | 21 | 510 | 30,541 | 0.9800 |
| [PG 157](texts/PG157) | George Codinus (attributed): De officiis, De originibus Constantinopolitanis and other works; Ducas, Historia Byzantina; Chronicon breve (two scans; 93 leaves taken from the second scan) | 7 | 548 | 22,515 | 0.9552 |
| [PG 158](texts/PG158) | Michael Glycas: Annales, Epistulae; John Argyropulus; Theodore Agallianus; minor authors of the fifteenth century (one microfilm scan of poor quality; cols. 139–142 missing) | 10 | 490 | 20,838 | 0.9156 |
| [PG 159](texts/PG159) | Laonicus Chalcocondyles, Historiae I–X; John Plusiadenus (Joseph of Methone) on the Council of Florence (two scans; 12 leaves taken from the second scan) | 6 | 502 | 26,468 | 0.9730 |
| [PG 160](texts/PG160) | Gregory Mammas; Gennadius II (George Scholarius); George Gemistus Pletho; Matthew Camariotes; Mark Eugenicus; Nicholas V (two scans; 8 leaves taken from the second scan; repeated leaves dropped) | 51 | 558 | 36,052 | 0.9824 |
| [PG 161](texts/PG161) | Bessarion; George of Trebizond; Constantine Lascaris; Theodore Gaza; Andronicus Callistus; Novellae of the emperors (one microfilm scan of poor quality) | 27 | 464 | 22,953 | 0.9254 |

### Hexapla (PG 15–16)

Origen's Hexapla in Montfaucon's edition: the Greek tables cell by cell, partly corrected OCR, every linked cell
with its reference to Field's edition. The state of the review is described in each folder.

*Deutsch:* Origenes' Hexapla in Montfaucons Ausgabe: die griechischen Tabellen Zelle für Zelle, teilweise
korrigierte OCR, mit Verweis auf Fields Ausgabe. Der Stand der Prüfung steht in jedem Ordner.

| Volume / Band | Contents / Inhalt | Cells / Zellen | Changed in the review / bei der Prüfung geändert | Hebrew / Hebräisch |
|---|---|---|---|---|
| [PG 15](texts/PG015) | Prolegomena, Genesis – I Samuel | 8,203 | 4,560 | checked / geprüft |
| [PG 16.1](texts/PG016_1) | II Samuel – II Chronicles, Job, Psalms | 7,703 | 2,519 | unchecked / ungeprüft |
| [PG 16.2](texts/PG016_2) | Proverbs, Ecclesiastes, Song of Songs, Isaiah, Jeremiah, Lamentations | 7,779 | 2,633 | unchecked / ungeprüft |
| [PG 16.3](texts/PG016_3) | Ezekiel, Daniel, the Twelve Prophets | 2,640 | 752 | unchecked / ungeprüft |

### Column concordance · Spaltenkonkordanz

For PG 1–7, 10, 16.3 (prose), 18–24, 34, 39–43, 65, 66, 78–93 and 97–161, `texts/PGxxx/columns/` also holds the Greek text column by
column (made by [`scripts/pg_columns.py`](scripts/pg_columns.py)):

- `PGxxx_columns.md`: the Greek text of every Migne column, printed lines kept, with Migne's
  section letters before the line beside them: `|ᴬ| |ᴮ| |ᶜ| |ᴰ|` (found on the page image),
  `|ᴮ?|` (not found, placed from the quarter height); `⟦?⟧` = uncertain line.
- `PGxxx_columns.tsv`: one row per column (PDF page, scan, image file, box on the page, lines,
  line numbers of A–D, mean confidence).
- `PGxxx_lines.jsonl`: one row per line (column, line, section letter, text, confidence,
  position in the column image and on the page).

The column images themselves are not in the repository.

The column numbers were checked against the numbers printed at the head of the pages in January 2027
(13,164 pages in 80 volumes corrected, see [`docs/column_check/`](docs/column_check)). The name of a
column image is only an identifier; it may contain the number the column had before this check.

*Deutsch:* Für PG 1–7, 10, 16.3 (Prosa), 18–24, 34, 39–43, 65, 66, 78–93 und 97–161 enthält `texts/PGxxx/columns/` den griechischen Text
zusätzlich Spalte für Spalte: `PGxxx_columns.md` (Text jeder Spalte mit den gedruckten Zeilen und
Mignes Abschnittsbuchstaben A–D; `|ᴮ?|` = nach der Viertelhöhe gesetzt, ⟦?⟧ = unsichere Zeile),
`PGxxx_columns.tsv` (eine Zeile je Spalte) und `PGxxx_lines.jsonl` (eine Zeile je Druckzeile mit
Konfidenz und Position). Die Spaltenbilder selbst sind nicht im Repositorium.
Die Spaltenzahlen wurden im Januar 2027 an den gedruckten Zahlen der Kopfzeilen geprüft (13.164 Seiten
in 80 Bänden berichtigt, siehe [`docs/column_check/`](docs/column_check)). Der Name eines Spaltenbilds ist nur
eine Kennung und kann noch die frühere Spaltenzahl enthalten.

### General index · Gesamtregister · 总目索引

[*Patrologiæ Græcæ Indices* / 希腊教父全集总目索引](docs/index/PG_Indices_ed3_2027.pdf) (PDF, 508 pages, edited by
Clemence, 3rd edition, January 2027) lists the authors and works of PG 1–161 by volume and column,
with Latin and Chinese names and titles, indexes of authors and works, and references to modern
critical editions. Sources and limits: [`docs/index/README.md`](docs/index/README.md).

*Deutsch:* Das Gesamtregister (PDF, 508 Seiten, herausgegeben von Clemence, 3. Auflage, Januar 2027)
verzeichnet die Autoren und Werke von PG 1–161 nach Band und Spalte, mit lateinischen und chinesischen
Namen und Titeln, Autoren- und Werkregister und Hinweisen auf moderne kritische Ausgaben. Grundlage und
Grenzen: [`docs/index/README.md`](docs/index/README.md).

## How to cite · Zitiervorschlag

Cite the Greek text by **Migne's volume, column and section letter** (e.g. PG 8, 64 B), which
are the same in every copy of the print; the PDF pages refer only to the scans used here. When
you cite this repository, give the version (release or commit) and the date of access, because
the uncorrected texts are still being revised. GitHub's "Cite this repository" button uses
[`CITATION.cff`](CITATION.cff).

*Deutsch:* Zitieren Sie den griechischen Text nach **Mignes Band, Spalte und
Abschnittsbuchstaben** (z. B. PG 8, 64 B); diese sind in jedem Exemplar des Drucks gleich, die
PDF-Seiten beziehen sich nur auf die hier verwendeten Scans. Geben Sie beim Zitieren des
Repositoriums die Version (Release oder Commit) und das Zugriffsdatum an, da die unkorrigierten
Texte weiter überarbeitet werden. Die Schaltfläche „Cite this repository“ auf GitHub verwendet
[`CITATION.cff`](CITATION.cff).

> clement315, *Patrologiae Graecae Patris Migne: OCR pipeline and Greek text of the Patrologia
> Graeca*, version 1.0.0, Zenodo, 2027, https://doi.org/10.5281/zenodo.25899920.

This DOI stands for version 1.0.0; [10.5281/zenodo.25899919](https://doi.org/10.5281/zenodo.25899919)
always leads to the latest version. For a later state of the repository give the commit and the date of
access instead · Diese DOI bezeichnet Version 1.0.0; [10.5281/zenodo.25899919](https://doi.org/10.5281/zenodo.25899919)
führt immer zur neuesten Version. Für einen späteren Stand des Repositoriums nennen Sie stattdessen Commit
und Zugriffsdatum.

A single edition / eine einzelne Ausgabe:

> PG_OCR project (clement315), *Clement of Alexandria II: Greek text of PG 9 with facsimile*,
> edition 1.1.0 (2026), https://github.com/clement315/Patrologiae-Graecae-Patris-Migne/tree/main/texts/PG009.

## Usage · Verwendung

The project folder defaults to `/mnt/e/PG_OCR` (set `PG_ROOT` to change it). All steps are
resumable. Pages without Greek text (Latin prefaces, title pages, index) can be listed in
`work/PGxxx/exclude_pages.txt`; recognition and merge leave them out.

*Deutsch:* Der Projektordner ist standardmäßig `/mnt/e/PG_OCR` (änderbar über `PG_ROOT`). Alle
Schritte lassen sich fortsetzen. Seiten ohne griechischen Text (lateinische Vorreden, Titelseiten,
Register) können in `work/PGxxx/exclude_pages.txt` aufgeführt werden; Erkennung und Zusammenführung
lassen sie aus.

```bash
powershell -ExecutionPolicy Bypass -File setup\setup_pg_ocr.ps1   # Windows: data, layout model
bash setup/setup_kraken.sh                                        # WSL: kraken environment

bash scripts/pg_train.sh                                # train the recognition model
bash scripts/run_pg_volume.sh 95                        # a whole volume: both scans + merge, resumable
bash scripts/pg_ocr.sh 94 all                           # main scan
SOURCE=alt RUN=v5 bash scripts/pg_ocr.sh 94 215-834     # second scan (IA "PatrologiaGraeca")
bash scripts/pg_ocr.sh 94 merge v4,v5                   # word-level merge -> output/PG094/best/
bash scripts/pg_ocr.sh 94 works                         # split into works, check page order -> output/PG094/works/
SOURCE=alt RUN=v5 bash scripts/pg_ocr.sh 94 leaf:487,488  # add leaves missing from the main scan
SOURCE=pdf2 ALT_PDF=other_copy.pdf RUN=v6 bash scripts/pg_ocr.sh 95 10-825  # second scan from a local PDF (e.g. Google Books)
bash scripts/pg_ocr.sh 95 merge v4,v6+patch             # '+patch': pages taken from another copy (map:)
```

## Scripts · Skripte

| Script / Skript | Purpose | Zweck |
|---|---|---|
| `scripts/prepare_gt.py` | Normalise the ground truth and split it into train / val / test | Ground Truth normalisieren und in Training / Validierung / Test aufteilen |
| `scripts/pg_train.sh` | Train the kraken recognition model (watchdog, OOM fallback) | kraken-Erkennungsmodell trainieren (Watchdog, Rückfall bei Speichermangel) |
| `scripts/run_pg_volume.sh` | One volume start to finish: checks, download and title-page check, both scans, merge, report | Ein Band von Anfang bis Ende: Prüfungen, Download und Titelblattkontrolle, beide Scans, Zusammenführung, Bericht |
| `scripts/pg_ocr.sh` | Entry point: recognise, merge, structure | Einstieg: erkennen, zusammenführen, gliedern |
| `scripts/pg_ocr_volume.py` | Layout → column crops → kraken → text with line and word confidences | Layout → Spaltenausschnitte → kraken → Text mit Zeilen- und Wortkonfidenzen |
| `scripts/pg_merge.py` | Combine two runs word by word (confidence and in-volume frequency) | Zwei Durchläufe wortweise kombinieren (Konfidenz und Häufigkeit im Band) |
| `scripts/pg_works.py` | Split the volume into its works, restore the page order, find pages missing from the main scan, structure each work (books / chapters / sections / orations / dialogue) | Band in Werke teilen, Seitenfolge wiederherstellen, im Hauptscan fehlende Seiten finden, jedes Werk gliedern (Bücher / Kapitel / Abschnitte / Reden / Dialog) |
| `scripts/pg_structure.py` | Chapter detection and numbering, Migne columns (used by `pg_works.py`) | Kapitelerkennung und -zählung, Migne-Spalten (von `pg_works.py` verwendet) |
| `scripts/pg_hexapla_publish.py` | Reviewed Hexapla tables as folders for `texts/` | Geprüfte Hexapla-Tabellen als Ordner für `texts/` |
| `scripts/pg_hexapla.py` | Origen's Hexapla (PG 15–16): table layout, versions, link to Field's edition | Origenes' Hexapla (PG 15–16): Tabellenlayout, Versionen, Verknüpfung mit Fields Ausgabe |
| `scripts/pg_concord_tlg.py` | Concordance of Migne columns with critical editions (citations only) | Konkordanz der Migne-Spalten mit kritischen Ausgaben (nur Stellenangaben) |

## Results · Ergebnisse

- Recognition model, test set: **CER 0.96 %**, WER 4.66 %.
- Most volumes are read from two independent scans, merged word by word (PG 30 from one scan,
  with two missing leaves taken from a microfilm copy); pages missing from or repeated in the
  scans are found from the Migne running heads and fixed (see each volume's `coverage.txt`).
- PG 94, *Expositio fidei* (cols. 789–1228): about 0.5 % character errors in a manual sample;
  99 of 100 chapters detected.

*Deutsch:* Erkennungsmodell auf dem Testset: **CER 0,96 %**, WER 4,66 %. Die meisten Bände werden
aus zwei unabhängigen Scans gelesen und wortweise zusammengeführt (PG 30 aus einem Scan, zwei
fehlende Blätter aus einer Mikrofilmkopie); in den Scans fehlende oder doppelte Seiten werden über
Mignes Kolumnentitel erkannt und behoben (siehe `coverage.txt` jedes Bandes). PG 94, *Expositio
fidei* (Sp. 789–1228): etwa 0,5 % Zeichenfehler in einer manuellen Stichprobe; 99 von 100 Kapiteln
erkannt.

Development notes / Entwicklungsnotizen: [`docs/NOTES.md`](docs/NOTES.md).

## Sources and references · Quellen und Literatur

**Edition · Ausgabe.** J.-P. Migne (ed.), *Patrologiae cursus completus, series Graeca*, 161 vols.
in 166, Paris: Migne, 1857–1866. Public domain · gemeinfrei.

**Scans · Scans.** Internet Archive (`patrologiae_cursus_completus_gr_vol_0NN_…`, `PatrologiaGraeca`)
and Google Books (e.g. `patrologicursus53migngoog`); the scan of each volume is named in its
`coverage.txt` · der Scan jedes Bandes ist in seiner `coverage.txt` genannt.

**Ground truth and layout model · Ground Truth und Layoutmodell.**
- C. Vidal-Gorène, B. Kindt, *Patrologia Graeca (OCR ground truth)*, Zenodo, v2, 2026,
  [doi:10.5281/zenodo.20008699](https://doi.org/10.5281/zenodo.20008699), CC BY 4.0.
- C. Vidal-Gorène, B. Kindt, “The Patrologia Graeca Corpus: OCR, Annotation, and Open Release of
  Noisy Nineteenth-Century Polytonic Greek Editions”, in *Proceedings of the Fifteenth Language
  Resources and Evaluation Conference (LREC 2026)*, Palma de Mallorca: ELRA, 2026, 6519–6527,
  [doi:10.63317/2gvtaxwvjtc7](https://doi.org/10.63317/2gvtaxwvjtc7).
- Layout model `REG-YOLOv12s.pt` from Calfa,
  [github.com/calfa-co/Patrologia-Graeca](https://github.com/calfa-co/Patrologia-Graeca) (CC BY 4.0),
  run with [Ultralytics YOLO](https://github.com/ultralytics/ultralytics).

**Software.** B. Kiessling, “Kraken – an Universal Text Recognizer for the Humanities”, in
*Digital Humanities 2019 (DH2019), Utrecht*, ADHO, 2019; [kraken.re](https://kraken.re).

**Critical editions · Kritische Ausgaben.** The concordances of PG 8 and PG 9 give places in the
editions of the *Sources Chrétiennes* and the *Griechische Christliche Schriftsteller*; full
references are in the README of each volume. No text of these editions is included · Die
Konkordanzen zu PG 8 und PG 9 verweisen auf die Ausgaben der *Sources Chrétiennes* und der
*Griechischen Christlichen Schriftsteller*; die vollständigen Angaben stehen im README des
jeweiligen Bandes. Text dieser Ausgaben ist nicht enthalten.

Source scan files, models and intermediate OCR data are not included here · Scandateien, Modelle
und OCR-Zwischendaten sind nicht enthalten.

## License · Lizenz

- Code (`scripts/`, `setup/`): MIT, see [`LICENSE`](LICENSE).
- Texts (`texts/`): Migne's edition is in the public domain; the OCR, merging, page repairs,
  division into works, transcriptions and editorial matter are licensed under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), see [`texts/LICENSE.md`](texts/LICENSE.md).

*Deutsch:* Code (`scripts/`, `setup/`): MIT, siehe [`LICENSE`](LICENSE). Texte (`texts/`): Mignes
Ausgabe ist gemeinfrei; OCR, Zusammenführung, Seitenreparaturen, Gliederung in Werke,
Transkriptionen und editorische Beigaben stehen unter
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.de), siehe
[`texts/LICENSE.md`](texts/LICENSE.md).
