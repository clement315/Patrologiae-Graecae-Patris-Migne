"""
Split a merged PG volume into its individual works and structure each of them.

    python pg_works.py --vol 94 --model .../best_0.9885.safetensors
    (normally:  bash pg_ocr.sh 94 works)

Steps
  1. Page order.  Some stretches of the main scan are out of order and contain re-scanned
     pages (PG 94: the Dialectica, PDF pp. 297-344).  The second scan is in the right
     order, so every page is placed by the leaf of the second scan it was matched to;
     two pages matched to the same leaf are the same page scanned twice (one is dropped).
  2. Coverage check.  Every leaf of the second scan that carries Greek text must be covered
     by a page of the volume; uncovered leaves are listed (a page missing from the main scan).
  3. Migne columns from the running heads of both scans, fitted in the corrected order.
  4. Each work (table WORKS) is structured according to its kind:
       books     books and numbered chapters (Expositio fidei)
       chapters  numbered chapters, one book (Dialectica)
       sections  titled sections, not numbered (De haeresibus, Contra Jacobitas, ...)
       orations  orations from the running heads, titled sections inside (De imaginibus)
       numbered  sections numbered in the text ('βʹ. Σκυθισμός') (De haeresibus, Contra Jacobitas)
       dialogue  speaker turns (MAN. / ORTH.) start new paragraphs (numbered_dialogue: also numbered)

Outputs: output/PG094/works/<work>/<work>.md, sections/NNN.txt, report.txt;
         output/PG094/works/works.tsv, coverage.txt
"""
import argparse
import collections
import gzip
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pg_structure as S  # noqa: E402

VERSION = "1.85"

WORKS = {
    10: [
        # PG 10: from the DCO column table and the Greek text of the first pages; Latin notices, letters of the popes, prolegomena (Fabricius, Ruggeri) and the Latin Acta Archelai not included
        {"slug": "caius_fragmenta", "title": "Caius Romanus, Fragmenta (Dialogus adversus Proclum; Adversus Artemonem)", "col": 0, "pages": [20, 24], "kind": "sections"},   # cols 25-34
        {"slug": "africanus_ad_aristidem", "title": "Julius Africanus, Epistola ad Aristidem de genealogia Christi", "col": 0, "pages": [33, 39], "kind": "sections"},   # cols 51-64
        {"slug": "africanus_chronographiae_fragmenta", "title": "Julius Africanus, Chronographiae fragmenta", "col": 0, "pages": [40, 54], "kind": "sections"},   # cols 65-94
        {"slug": "africanus_narratio_de_rebus_persicis", "title": "Julius Africanus (attributed), Narratio de iis quae Christo nato in Persia acciderunt", "col": 0, "pages": [56, 61], "kind": "sections"},   # cols 97-108
        {"slug": "asterius_urbanus_contra_montanistas", "title": "Asterius Urbanus (Anonymus apud Eusebium), Fragmenta contra Montanistas", "col": 0, "pages": [80, 85], "kind": "sections"},   # cols 145-156
        {"slug": "alexander_hierosolymitanus_fragmenta", "title": "Alexander Hierosolymitanus, Fragmenta epistolarum", "col": 0, "pages": [115, 116], "kind": "sections"},   # cols 203-206
        {"slug": "anatolius_arithmetica_fragmenta", "title": "Anatolius Laodicensis, Fragmenta ex libris Arithmeticorum", "col": 0, "pages": [10119, 129], "kind": "sections"},   # cols 231-236
        {"slug": "theognostus_fragmenta", "title": "Theognostus Alexandrinus, Fragmenta Hypotyposeon", "col": 0, "pages": [131, 132], "kind": "sections"},   # cols 239-242
        {"slug": "pierius_fragmenta", "title": "Pierius Alexandrinus, Fragmenta", "col": 0, "pages": [133, 134], "kind": "sections"},   # cols 243-246
        {"slug": "malchion_epistola_contra_paulum_samosatenum", "title": "Malchion Antiochenus, Epistola synodi Antiochenae contra Paulum Samosatenum; fragmenta", "col": 0, "pages": [136, 140], "kind": "sections"},   # cols 249-260
        {"slug": "hippolytus_acta_graeca", "title": "Acta Graeca S. Hippolyti et sociorum", "col": 0, "pages": [287, 296], "kind": "sections"},   # cols 551-570
        {"slug": "hippolytus_testimonia_veterum", "title": "Testimonia veterum de S. Hippolyto", "col": 0, "pages": [296, 302], "kind": "sections", "cut": True},   # cols 569-582
        {"slug": "hippolytus_in_genesim", "title": "Hippolytus Romanus, Fragmenta in Genesim", "col": 0, "pages": [303, 314], "kind": "sections"},   # cols 583-606
        {"slug": "hippolytus_in_numeros_et_reges", "title": "Hippolytus Romanus, Fragmenta in Numeros et Reges", "col": 0, "pages": [314, 315], "kind": "sections", "cut": True},   # cols 605-608
        {"slug": "hippolytus_in_psalmos", "title": "Hippolytus Romanus, Fragmenta in Psalmos", "col": 0, "pages": [315, 319], "kind": "sections", "cut": True},   # cols 607-616
        {"slug": "hippolytus_in_proverbia", "title": "Hippolytus Romanus, Fragmenta in Proverbia", "col": 0, "pages": [319, 325], "kind": "sections", "cut": True},   # cols 615-628
        {"slug": "hippolytus_in_canticum", "title": "Hippolytus Romanus, Fragmenta in Canticum canticorum", "col": 0, "pages": [326, 326], "kind": "sections"},   # cols 629-630
        {"slug": "hippolytus_in_isaiam", "title": "Hippolytus Romanus, Fragmenta in Isaiam", "col": 0, "pages": [326, 327], "kind": "sections", "cut": True, "start": "Ἰππολύτου ἐπισκόπου Ῥώμης, περὶ Ἐζεκίου"},   # cols 629-632
        {"slug": "hippolytus_in_jeremiam_et_ezechielem", "title": "Hippolytus Romanus, Fragmenta in Jeremiam et Ezechielem", "col": 0, "pages": [327, 328], "kind": "sections", "cut": True},   # cols 631-634
        {"slug": "hippolytus_in_danielem", "title": "Hippolytus Romanus, Fragmenta in Danielem", "col": 0, "pages": [329, 346], "kind": "sections"},   # cols 635-670
        {"slug": "hippolytus_scholia_in_danielem", "title": "Hippolytus Romanus, Scholia in Danielem", "col": 0, "pages": [346, 355], "kind": "sections", "cut": True},   # cols 669-688
        {"slug": "hippolytus_in_susannam", "title": "Hippolytus Romanus, Fragmenta in Susannam", "col": 0, "pages": [356, 360], "kind": "sections"},   # cols 689-698
        {"slug": "hippolytus_fragmenta_alia_exegetica", "title": "Hippolytus Romanus, Fragmenta alia in Danielem, Matthaeum, Lucam, Joannem", "col": 0, "pages": [360, 362], "kind": "sections", "cut": True},   # cols 697-702
        {"slug": "hippolytus_dubia_in_psalmos", "title": "Hippolytus Romanus (dubium), Fragmenta in Psalmos", "col": 0, "pages": [367, 374], "kind": "sections"},   # cols 711-726
        {"slug": "hippolytus_de_antichristo", "title": "Hippolytus Romanus, Demonstratio de Christo et Antichristo", "col": 0, "pages": [374, 405], "kind": "sections", "cut": True},   # cols 725-788
        {"slug": "hippolytus_adversus_judaeos", "title": "Hippolytus Romanus, Demonstratio adversus Judaeos", "col": 0, "pages": [405, 408], "kind": "sections", "cut": True},   # cols 787-794
        {"slug": "hippolytus_adversus_graecos", "title": "Hippolytus Romanus, Adversus Graecos (De causa universi)", "col": 0, "pages": [409, 412], "kind": "sections"},   # cols 795-802
        {"slug": "hippolytus_contra_noetum", "title": "Hippolytus Romanus, Contra haeresin Noeti", "col": 0, "pages": [413, 426], "kind": "sections"},   # cols 803-830
        {"slug": "hippolytus_contra_beronem", "title": "Hippolytus Romanus (attributed), Contra Beronem et Heliconem", "col": 0, "pages": [426, 437], "kind": "sections", "cut": True},   # cols 829-852
        {"slug": "hippolytus_in_sancta_theophania", "title": "Hippolytus Romanus (attributed), Sermo in sancta Theophania", "col": 0, "pages": [437, 442], "kind": "sections", "cut": True},   # cols 851-862
        {"slug": "hippolytus_fragmenta_sermonum", "title": "Hippolytus Romanus, Fragmenta sermonum et aliorum scriptorum", "col": 0, "pages": [442, 446], "kind": "sections", "cut": True},   # cols 861-870
        {"slug": "hippolytus_narratio_de_virgine_corinthiaca", "title": "Hippolytus (attributed), Narratio de virgine Corinthiaca et de Magistriano", "col": 0, "pages": [447, 448], "kind": "sections"},   # cols 871-874
        {"slug": "hippolytus_de_consummatione_mundi", "title": "Hippolytus (spurium), De consummatione mundi, de Antichristo et secundo adventu", "col": 0, "pages": [463, 485], "kind": "sections"},   # cols 903-952
        {"slug": "hippolytus_de_xii_apostolis_et_lxx_discipulis", "title": "Hippolytus (spurium), De duodecim apostolis; De LXX apostolis", "col": 0, "pages": [485, 488], "kind": "sections", "cut": True},   # cols 951-958
        {"slug": "gregorius_testimonia_veterum", "title": "Testimonia veterum de S. Gregorio Thaumaturgo", "col": 0, "pages": [496, 500], "kind": "sections"},   # cols 973-982
        {"slug": "gregorius_expositio_fidei", "title": "Gregorius Thaumaturgus, Expositio fidei", "col": 0, "pages": [502, 503], "kind": "sections"},   # cols 985-988
        {"slug": "gregorius_metaphrasis_in_ecclesiasten", "title": "Gregorius Thaumaturgus, Metaphrasis in Ecclesiasten", "col": 0, "pages": [504, 518], "kind": "sections"},   # cols 989-1018
        {"slug": "gregorius_epistola_canonica", "title": "Gregorius Thaumaturgus, Epistola canonica, cum commentariis Balsamonis et Zonarae", "col": 0, "pages": [519, 541], "kind": "sections"},   # cols 1019-1048
        {"slug": "gregorius_in_origenem_oratio_panegyrica", "title": "Gregorius Thaumaturgus, In Origenem oratio panegyrica", "col": 0, "pages": [534, 575], "kind": "sections"},   # cols 1049-1104
        {"slug": "gregorius_kata_meros_pistis", "title": "Gregorius Thaumaturgus (Apollinaris), Expositio fidei kata meros", "col": 0, "pages": [576, 585], "kind": "sections"},   # cols 1105-1124
        {"slug": "gregorius_fragmentum_de_fide", "title": "Gregorius Thaumaturgus (dubium), Fragmentum de fide", "col": 0, "pages": [585, 585], "kind": "sections", "cut": True},   # cols 1123-1126
        {"slug": "gregorius_capitula_xii_de_fide", "title": "Gregorius Thaumaturgus (dubium), Capitula duodecim de fide", "col": 0, "pages": [587, 591], "kind": "sections"},   # cols 1127-1136
        {"slug": "gregorius_de_anima_ad_tatianum", "title": "Gregorius Thaumaturgus (dubium), Disputatio de anima ad Tatianum", "col": 0, "pages": [592, 596], "kind": "sections"},   # cols 1137-1146
        {"slug": "gregorius_homilia_i_in_annuntiationem", "title": "Gregorius Thaumaturgus (spurium), Homilia I in Annuntiationem", "col": 0, "pages": [596, 600], "kind": "sections", "cut": True},   # cols 1145-1154
        {"slug": "gregorius_homilia_ii_in_annuntiationem", "title": "Gregorius Thaumaturgus (spurium), Homilia II in Annuntiationem", "col": 0, "pages": [601, 608], "kind": "sections"},   # cols 1155-1170
        {"slug": "gregorius_homilia_iii_in_annuntiationem", "title": "Gregorius Thaumaturgus (spurium), Homilia III in Annuntiationem", "col": 0, "pages": [609, 612], "kind": "sections"},   # cols 1171-1178
        {"slug": "gregorius_homilia_iv_in_theophania", "title": "Gregorius Thaumaturgus (spurium), Homilia IV in sancta Theophania", "col": 0, "pages": [612, 618], "kind": "sections", "cut": True},   # cols 1177-1190
        {"slug": "gregorius_fragmentum_in_matthaeum", "title": "Gregorius Thaumaturgus, Fragmentum in Matthaeum 6,22-23", "col": 0, "pages": [618, 618], "kind": "sections", "cut": True},   # cols 1189-1190
        {"slug": "gregorius_in_omnes_sanctos", "title": "Gregorius Thaumaturgus (spurium), Sermo in omnes sanctos", "col": 0, "pages": [622, 625], "kind": "sections"},   # cols 1197-1204
        {"slug": "dionysius_de_promissionibus", "title": "Dionysius Alexandrinus, Fragmenta ex libris De promissionibus", "col": 0, "pages": [642, 648], "kind": "sections"},   # cols 1237-1250
        {"slug": "dionysius_de_natura", "title": "Dionysius Alexandrinus, Fragmenta ex libris De natura", "col": 0, "pages": [648, 658], "kind": "sections", "cut": True},   # cols 1249-1270
        {"slug": "dionysius_adversus_sabellium", "title": "Dionysius Alexandrinus, Fragmentum adversus Sabellium", "col": 0, "pages": [658, 659], "kind": "sections", "cut": True},   # cols 1269-1272
        {"slug": "dionysius_ad_basilidem", "title": "Dionysius Alexandrinus, Epistola canonica ad Basilidem, cum commentariis", "col": 0, "pages": [659, 668], "kind": "sections", "cut": True},   # cols 1271-1290
        {"slug": "dionysius_epistolae", "title": "Dionysius Alexandrinus, Epistolae", "col": 0, "pages": [669, 695], "kind": "sections"},   # cols 1291-1344
        {"slug": "macarius_magnes_fragmenta", "title": "Macarius Magnes, Fragmenta (cum dissertatione Crusii)", "col": 0, "pages": [712, 726], "kind": "sections"},   # cols 1377-1406
        {"slug": "archelaus_acta_disputationis_graeca", "title": "Archelaus, Acta disputationis cum Manete: the parts preserved in Greek", "col": 0, "pages": [740, 748], "kind": "sections"},   # cols 1433-1450
        {"slug": "archelaus_disputationis_fragmentum", "title": "Archelaus Mesopotamiae, Actorum disputationis cum Manete fragmentum Graecum", "col": 0, "pages": [786, 787], "kind": "sections"},   # cols 1525-1528
        {"slug": "pamphilus_acta", "title": "Acta passionis S. Pamphili et sociorum (Eusebius, De martyribus Palaestinae)", "col": 0, "pages": [790, 798], "kind": "sections"},   # cols 1533-1550
        {"slug": "pamphilus_expositio_capitum_actuum", "title": "Pamphilus Caesariensis (attributed), Expositio capitum Actuum apostolorum", "col": 0, "pages": [798, 802], "kind": "sections", "cut": True},   # cols 1549-1558
        {"slug": "phileas_ad_thmuitas", "title": "Phileas Thmuitanus, Excerptum ex epistola ad Thmuitas", "col": 0, "pages": [804, 806], "kind": "sections"},   # cols 1561-1566
        {"slug": "dionysius_in_ecclesiasten", "title": "Dionysius Alexandrinus, Commentarius in principium Ecclesiastae", "col": 0, "pages": [812, 817], "kind": "sections"},   # cols 1577-1588
        {"slug": "dionysius_in_lucam", "title": "Dionysius Alexandrinus, Interpretatio in Lucam 22,42-48; fragmenta", "col": 0, "pages": [818, 824], "kind": "sections"},   # cols 1589-1602
    ],
    18: [
        # PG 18: the DCO has no table for PG 18: from the running heads and the Greek text of the first pages; Latin notices, Allatius' and Holstenius' notes and the Syriac Sermo de anima et corpore not included
        {"slug": "methodius_testimonia_veterum", "title": "Testimonia veterum de S. Methodio", "col": 0, "pages": [14, 18], "kind": "sections"},   # cols 17-26
        {"slug": "methodius_symposium", "title": "Methodius Olympius, Convivium decem virginum", "col": 0, "pages": [19, 115], "kind": "sections"},   # cols 27-220
        {"slug": "methodius_de_libero_arbitrio", "title": "Methodius Olympius, De libero arbitrio", "col": 0, "pages": [125, 138], "kind": "sections"},   # cols 239-266
        {"slug": "methodius_de_resurrectione", "title": "Methodius Olympius, De resurrectione", "col": 0, "pages": [138, 170], "kind": "sections", "cut": True, "start": "Οὐκ ἐποίησε κακὸν ὁ Θεός"},   # cols 265-330
        {"slug": "methodius_de_creatis", "title": "Methodius Olympius, De creatis", "col": 0, "pages": [171, 177], "kind": "sections"},   # cols 331-344
        {"slug": "methodius_adversus_porphyrium", "title": "Methodius Olympius, Fragmenta adversus Porphyrium", "col": 0, "pages": [178, 178], "kind": "sections"},   # cols 345-346
        {"slug": "methodius_de_symeone_et_anna", "title": "Methodius (spurium), Sermo de Symeone et Anna", "col": 0, "pages": [179, 196], "kind": "sections"},   # cols 347-382
        {"slug": "methodius_in_ramos_palmarum", "title": "Methodius (spurium), In ramos palmarum", "col": 0, "pages": [197, 204], "kind": "sections"},   # cols 383-398
        {"slug": "methodius_de_cruce", "title": "Methodius, De cruce et passione Domini", "col": 0, "pages": [204, 207], "kind": "sections", "cut": True},   # cols 397-404
        {"slug": "methodius_fragmenta_alia", "title": "Methodius Olympius, Fragmenta alia", "col": 0, "pages": [207, 209], "kind": "sections", "cut": True},   # cols 403-408
        {"slug": "alexander_lycopolitanus_contra_manichaeos", "title": "Alexander Lycopolitanus, De placitis Manichaeorum", "col": 0, "pages": [211, 229], "kind": "sections"},   # cols 411-448
        {"slug": "petrus_epistola_canonica", "title": "Petrus Alexandrinus, Epistola canonica, cum commentariis Balsamonis et Zonarae", "col": 0, "pages": [239, 261], "kind": "sections"},   # cols 467-508
        {"slug": "petrus_fragmenta", "title": "Petrus Alexandrinus, Fragmenta", "col": 0, "pages": [262, 269], "kind": "sections"},   # cols 509-524
        {"slug": "alexander_ad_alexandrum_constantinopolitanum", "title": "Alexander Alexandrinus, Epistola ad Alexandrum Constantinopolitanum", "col": 0, "pages": [281, 293], "kind": "sections"},   # cols 547-572
        {"slug": "alexander_epistola_encyclica", "title": "Alexander Alexandrinus, Epistola encyclica", "col": 0, "pages": [293, 298], "kind": "sections", "cut": True},   # cols 571-582
        {"slug": "alexander_depositio_arii", "title": "Alexander Alexandrinus, Depositio Arii", "col": 0, "pages": [298, 298], "kind": "sections", "cut": True},   # cols 581-582
        {"slug": "alexander_ad_aeglonem", "title": "Alexander Alexandrinus, Ad Aeglonem fragmentum", "col": 0, "pages": [299, 299], "kind": "sections"},   # cols 583-584
        {"slug": "eustathius_de_engastrimytho", "title": "Eustathius Antiochenus, De engastrimytho contra Origenem", "col": 0, "pages": [314, 344], "kind": "sections"},   # cols 613-674
        {"slug": "eustathius_allocutio_ad_imperatorem", "title": "Eustathius Antiochenus (spurium), Allocutio ad imperatorem Constantinum", "col": 0, "pages": [344, 345], "kind": "sections", "cut": True},   # cols 673-676
        {"slug": "eustathius_fragmenta", "title": "Eustathius Antiochenus, Fragmenta exegetica et dogmatica", "col": 0, "pages": [345, 356], "kind": "sections", "cut": True},   # cols 675-698
        {"slug": "eustathius_in_hexaemeron", "title": "Eustathius Antiochenus (spurium), Commentarius in Hexaemeron", "col": 0, "pages": [361, 404], "kind": "sections"},   # cols 707-794
        {"slug": "titus_adversus_manichaeos", "title": "Titus Bostrensis, Adversus Manichaeos libri III", "col": 0, "pages": [542, 635], "kind": "sections"},   # cols 1069-1256
        {"slug": "titus_adversus_manichaeos_supplementa", "title": "Titus Bostrensis, Adversus Manichaeos, argumentum et fragmenta", "col": 0, "pages": [636, 639], "kind": "sections"},   # cols 1257-1264
        {"slug": "titus_in_ramos_palmarum", "title": "Titus Bostrensis (spurium), Oratio in ramos palmarum", "col": 0, "pages": [639, 646], "kind": "sections", "cut": True},   # cols 1263-1278
        {"slug": "eugenius_expositio_fidei", "title": "Eugenius diaconus, Expositio fidei ad Athanasium", "col": 0, "pages": [658, 660], "kind": "sections"},   # cols 1301-1306
        {"slug": "theodorus_heracleensis_in_isaiam", "title": "Theodorus Heracleensis, Fragmenta in Isaiam", "col": 0, "pages": [662, 696], "kind": "sections"},   # cols 1309-1378
    ],
    19: [
        # PG 19: from the DCO column table and the running heads; the Armenian-Latin Chronicon only with its Greek fragments; Latin dissertations of Petavius and calendars not included
        {"slug": "eusebius_testimonia_veterum", "title": "Veterum testimonia pro Eusebio et contra Eusebium", "col": 0, "pages": [44, 56], "kind": "sections"},   # cols 73-98
        {"slug": "eusebius_chronicon", "title": "Eusebius Caesariensis, Chronicorum libri II, fragmenta Graeca", "col": 0, "pages": [59, 300], "kind": "sections"},   # cols 103-598
        {"slug": "geminus_elementa_astronomiae", "title": "Geminus, Elementa astronomiae", "col": 0, "pages": [381, 441], "kind": "sections"},   # cols 747-868
        {"slug": "ptolemaeus_de_apparentiis", "title": "Ptolemaeus, De apparentiis inerrantium", "col": 0, "pages": [442, 459], "kind": "sections"},   # cols 869-904
        {"slug": "achilles_tatius_isagoge_in_aratum", "title": "Achilles Tatius, Isagoge ad Arati Phaenomena", "col": 0, "pages": [474, 508], "kind": "sections"},   # cols 933-1002
        {"slug": "hipparchus_in_arati_et_eudoxi_phaenomena", "title": "Hipparchus Bithynus, In Arati et Eudoxi Phaenomena enarrationum libri III", "col": 0, "pages": [508, 575], "kind": "sections", "cut": True},   # cols 1001-1136
        {"slug": "anonymus_ad_arati_phaenomena", "title": "Incerti auctoris Isagoge ad Arati Phaenomena", "col": 0, "pages": [575, 584], "kind": "sections", "cut": True, "start": "Τὴν μὲν δεῖξιν τῶν φαινομένων"},   # cols 1135-1154
        {"slug": "arati_vita", "title": "Arati genus et vita", "col": 0, "pages": [584, 590], "kind": "sections", "cut": True},   # cols 1153-1166
        {"slug": "theodorus_gaza_de_mensibus", "title": "Theodorus Gaza, De mensibus", "col": 0, "pages": [591, 615], "kind": "sections"},   # cols 1167-1216
        {"slug": "maximus_computus_ecclesiasticus", "title": "Maximus Confessor, Computus ecclesiasticus", "col": 0, "pages": [616, 646], "kind": "sections"},   # cols 1217-1278
        {"slug": "isaacus_argyrus_computus", "title": "Isaacus Argyrus, Computus ecclesiasticus", "col": 0, "pages": [647, 672], "kind": "sections"},   # cols 1279-1328
        {"slug": "andreas_methodus_cycli_solaris_et_lunaris", "title": "Andreas Hierosolymitanus (attributed), Methodus investigandi cycli solis et lunae", "col": 0, "pages": [672, 674], "kind": "sections", "cut": True},   # cols 1329-1334
        {"slug": "aetius_de_significationibus_stellarum", "title": "Aetius, De significationibus stellarum", "col": 0, "pages": [674, 676], "kind": "sections", "cut": True},   # cols 1333-1338
    ],
    23: [
        # PG 23: from the DCO column table
        {"slug": "eusebius_in_psalmos", "title": "Eusebius Caesariensis, Commentarii in Psalmos (Ps. 1-118, with the prefaces)", "col": 0, "pages": [40, 725], "kind": "sections"},   # cols 65-1396
    ],
    24: [
        # PG 24: from the DCO column table; the twelve Latin opuscula not included
        {"slug": "eusebius_in_psalmos_supplementum", "title": "Eusebius Caesariensis, Commentariorum in Psalmos supplementum (Ps. 119-150)", "col": 0, "pages": [22, 55], "kind": "sections"},   # cols 9-76
        {"slug": "eusebius_in_proverbia", "title": "Eusebius Caesariensis, Fragmenta in Proverbia", "col": 0, "pages": [55, 56], "kind": "sections", "cut": True},   # cols 75-78
        {"slug": "eusebius_in_isaiam", "title": "Eusebius Caesariensis, Commentarii in Isaiam", "col": 0, "pages": [58, 280], "kind": "sections"},   # cols 81-526
        {"slug": "eusebius_in_danielem", "title": "Eusebius Caesariensis, Fragmenta in Danielem", "col": 0, "pages": [280, 281], "kind": "sections", "cut": True},   # cols 525-528
        {"slug": "eusebius_in_lucam", "title": "Eusebius Caesariensis, Commentarii in Lucam", "col": 0, "pages": [282, 320], "kind": "sections"},   # cols 529-606
        {"slug": "eusebius_in_hebraeos", "title": "Eusebius Caesariensis, Fragmentum in Epistolam ad Hebraeos", "col": 0, "pages": [320, 320], "kind": "sections", "cut": True, "start": "Λέχεται γὰρ κατα"},   # cols 605-606
        {"slug": "eusebius_de_theophania", "title": "Eusebius Caesariensis, De theophania fragmenta", "col": 0, "pages": [322, 362], "kind": "sections"},   # cols 609-690
        {"slug": "eusebius_de_solemnitate_paschali", "title": "Eusebius Caesariensis, De solemnitate paschali", "col": 0, "pages": [364, 370], "kind": "sections"},   # cols 693-706
        {"slug": "eusebius_contra_marcellum", "title": "Eusebius Caesariensis, Contra Marcellum libri II", "col": 0, "pages": [371, 430], "kind": "sections"},   # cols 707-826
        {"slug": "eusebius_de_ecclesiastica_theologia", "title": "Eusebius Caesariensis, De ecclesiastica theologia libri III", "col": 0, "pages": [430, 540], "kind": "sections", "cut": True},   # cols 825-1046
    ],
    163: [
        # PG 16.3 (internal number 163): Philosophumena (PG 16.3, cols. 3017-3454); the title page and the Hexapla pages not included
        {"slug": "hippolytus_refutatio_omnium_haeresium", "title": "Hippolytus Romanus (under Origen's name), Refutatio omnium haeresium (Philosophumena), libri I, IV-X", "col": 0, "pages": [340, 581], "kind": "sections"},   # cols 3017-3454
    ],
    1: [
        # PG 1: Clement of Rome, Apostolic Constitutions (from Migne's column table and the running heads; the Latin prolegomena, the Syriac Epistolae ad virgines in Latin, the Latin Decretals and Rufinus' Latin Recognitiones not included)
        {"slug": "clemens_epistula_i_ad_corinthios", "title": "Clemens Romanus, Epistula I ad Corinthios", "col": 0, "pages": [104, 169], "kind": "sections"},
        {"slug": "clemens_epistula_ii_ad_corinthios", "title": "Clemens Romanus (attributed), Epistula II ad Corinthios", "col": 0, "pages": [169, 179], "kind": "sections", "cut": True},
        {"slug": "constitutiones_apostolicae_i_ii", "title": "Constitutiones apostolicae, libri I-II", "col": 0, "pages": [291, 391], "kind": "sections"},
        {"slug": "constitutiones_apostolicae_iii_v", "title": "Constitutiones apostolicae, libri III-V", "col": 0, "pages": [391, 477], "kind": "sections", "cut": True},
        {"slug": "constitutiones_apostolicae_vi_viii", "title": "Constitutiones apostolicae, libri VI-VIII (with the Canones apostolorum)", "col": 0, "pages": [477, 647], "kind": "sections", "cut": True},
    ],
    2: [
        # PG 2: Clementina, Barnabas, Hermas, Testaments of the Twelve Patriarchs, Epistle to Diognetus (from Migne's column table and the running heads; Latin prefaces, the Latin decretals of Anacletus and the indices not included)
        {"slug": "clementina_homiliae_i_x", "title": "Clementina: Epistolae Petri et Clementis ad Jacobum; Homiliae I-X", "col": 0, "pages": [18, 153], "kind": "sections"},
        {"slug": "clementina_homiliae_xi_xx", "title": "Clementina: Homiliae XI-XX", "col": 0, "pages": [153, 249], "kind": "sections", "cut": True},
        {"slug": "clementina_epitome", "title": "Clementis epitome de gestis S. Petri", "col": 0, "pages": [250, 319], "kind": "sections"},
        {"slug": "liturgia_et_martyrium_clementis", "title": "Liturgia S. Clementis; Martyrium S. Clementis; Ephraem Chersonensis, De miraculo S. Clementis", "col": 0, "pages": [326, 341], "kind": "sections"},
        {"slug": "barnabae_epistola", "title": "Epistola catholica S. Barnabae", "col": 0, "pages": [383, 411], "kind": "sections"},
        {"slug": "hermae_pastor", "title": "Hermas, Pastor (with the Appendix)", "col": 0, "pages": [467, 534], "kind": "sections"},
        {"slug": "testamenta_xii_patriarcharum", "title": "Testamenta duodecim patriarcharum", "col": 0, "pages": [534, 598], "kind": "sections", "cut": True},
        {"slug": "epistola_ad_diognetum", "title": "Epistola ad Diognetum", "col": 0, "pages": [605, 615], "kind": "sections"},
        {"slug": "epistola_de_martyrio_andreae", "title": "Presbyteri et diaconi Achaiae, Epistola de martyrio S. Andreae", "col": 0, "pages": [615, 646], "kind": "sections", "cut": True},
    ],
    3: [
        # PG 3: Dionysius the Areopagite I (from Migne's column table and the running heads; Latin prolegomena, Corderius' Onomasticon and the indices not included)
        {"slug": "de_caelesti_hierarchia", "title": "Dionysius Areopagita, De caelesti hierarchia", "col": 0, "pages": [65, 192], "kind": "sections"},
        {"slug": "de_ecclesiastica_hierarchia", "title": "Dionysius Areopagita, De ecclesiastica hierarchia", "col": 0, "pages": [192, 300], "kind": "sections", "cut": True},
        {"slug": "de_divinis_nominibus", "title": "Dionysius Areopagita, De divinis nominibus", "col": 0, "pages": [300, 506], "kind": "sections", "cut": True},
        {"slug": "de_mystica_theologia", "title": "Dionysius Areopagita, De mystica theologia", "col": 0, "pages": [506, 540], "kind": "sections", "cut": True},
        {"slug": "epistolae", "title": "Dionysius Areopagita, Epistolae X", "col": 0, "pages": [540, 570], "kind": "sections", "cut": True},
    ],
    4: [
        # PG 4: Dionysius the Areopagite II: scholia of Maximus (and John of Scythopolis), paraphrase of Pachymeres, Vitae Dionysii (from Migne's column table and the running heads; Lansel's notes and the indices not included)
        {"slug": "scholia_in_caelestem_hierarchiam", "title": "Maximus Confessor, Scholia in De caelesti hierarchia", "col": 0, "pages": [12, 63], "kind": "sections"},
        {"slug": "scholia_in_ecclesiasticam_hierarchiam", "title": "Maximus Confessor, Scholia in De ecclesiastica hierarchia", "col": 0, "pages": [63, 98], "kind": "sections", "cut": True},
        {"slug": "scholia_in_divina_nomina", "title": "Maximus Confessor, Scholia in De divinis nominibus", "col": 0, "pages": [98, 213], "kind": "sections", "cut": True},
        {"slug": "scholia_in_mysticam_theologiam", "title": "Maximus Confessor, Scholia in De mystica theologia", "col": 0, "pages": [213, 222], "kind": "sections", "cut": True},
        {"slug": "pachymeres_paraphrasis_in_epistolas", "title": "Georgius Pachymeres, Paraphrasis in Epistolas S. Dionysii", "col": 0, "pages": [222, 260], "kind": "sections", "cut": True},
        {"slug": "scholia_in_epistolas", "title": "Maximus Confessor, Scholia in Epistolas S. Dionysii", "col": 0, "pages": [269, 294], "kind": "sections"},
        {"slug": "vitae_dionysii", "title": "Scriptores varii, Vitae et encomia S. Dionysii Areopagitae", "col": 0, "pages": [294, 554], "kind": "sections", "cut": True},
    ],
    5: [
        # PG 5: Ignatius, Polycarp, Melito and other writers of the second century (from Migne's column table and the running heads; the Latin dissertations, the Latin decretals of the popes and the indices not included)
        {"slug": "ignatius_epistolae_genuinae", "title": "Ignatius Antiochenus, Epistolae genuinae", "col": 0, "pages": [320, 372], "kind": "sections"},
        {"slug": "ignatius_epistolae_interpolatae", "title": "Ignatius Antiochenus, Epistolae interpolatae", "col": 0, "pages": [372, 444], "kind": "sections", "cut": True},
        {"slug": "ignatius_epistolae_suppositiciae", "title": "Ignatius Antiochenus (attributed), Epistolae supposititiae", "col": 0, "pages": [444, 492], "kind": "sections", "cut": True},
        {"slug": "martyrium_ignatii", "title": "Martyrium S. Ignatii", "col": 0, "pages": [497, 510], "kind": "sections"},
        {"slug": "polycarpus_ad_philippenses", "title": "Polycarpus Smyrnaeus, Epistola ad Philippenses; Fragmenta", "col": 0, "pages": [510, 522], "kind": "sections", "cut": True},
        {"slug": "martyrium_polycarpi", "title": "Ecclesiae Smyrnensis epistola de martyrio S. Polycarpi", "col": 0, "pages": [522, 530], "kind": "sections", "cut": True},
        {"slug": "melito_fragmenta", "title": "Melito Sardensis, Fragmenta", "col": 0, "pages": [580, 632], "kind": "sections"},
        {"slug": "fragmenta_saeculi_ii", "title": "Fragmenta of the second century: Papias, Quadratus, Aristo, Claudius Apollinaris, Hegesippus, Pantaenus, Rhodon, Maximus, Polycrates, Acta Timothei, Theophilus of Caesarea, Serapion, Apollonius, anonymi", "col": 0, "pages": [632, 708], "kind": "sections", "cut": True},
        {"slug": "epistola_viennensium_et_lugdunensium", "title": "Epistola ecclesiarum Viennensis et Lugdunensis de martyrio S. Pothini et sociorum", "col": 0, "pages": [708, 734], "kind": "sections", "cut": True},
    ],
    6: [
        # PG 6: Justin Martyr, Tatian, Athenagoras, Theophilus of Antioch, Hermias and works attributed to Justin (from Migne's column table and the running heads; Maran's Latin prefaces and the indices not included)
        {"slug": "justinus_cohortatio_ad_graecos", "title": "Justinus (attributed), Cohortatio ad Graecos", "col": 0, "pages": [128, 163], "kind": "sections"},
        {"slug": "justinus_de_monarchia", "title": "Justinus (attributed), De monarchia", "col": 0, "pages": [163, 171], "kind": "sections", "cut": True},
        {"slug": "justinus_apologia_prima", "title": "Justinus Martyr, Apologia prima pro Christianis", "col": 0, "pages": [171, 228], "kind": "sections", "cut": True},
        {"slug": "justinus_apologia_secunda", "title": "Justinus Martyr, Apologia secunda", "col": 0, "pages": [228, 242], "kind": "sections", "cut": True},
        {"slug": "justinus_dialogus_cum_tryphone", "title": "Justinus Martyr, Dialogus cum Tryphone Judaeo", "col": 0, "pages": [243, 409], "kind": "sections"},
        {"slug": "tatianus_oratio_ad_graecos", "title": "Tatianus, Oratio adversus Graecos", "col": 0, "pages": [409, 452], "kind": "sections", "cut": True},
        {"slug": "athenagoras_legatio", "title": "Athenagoras, Legatio pro Christianis", "col": 0, "pages": [452, 494], "kind": "sections", "cut": True},
        {"slug": "athenagoras_de_resurrectione", "title": "Athenagoras, De resurrectione mortuorum", "col": 0, "pages": [494, 519], "kind": "sections", "cut": True},
        {"slug": "theophilus_ad_autolycum", "title": "Theophilus Antiochenus, Ad Autolycum libri III", "col": 0, "pages": [519, 591], "kind": "sections", "cut": True},
        {"slug": "hermias_irrisio", "title": "Hermias, Irrisio gentilium philosophorum", "col": 0, "pages": [592, 598], "kind": "sections"},
        {"slug": "ps_justinus_epistola_ad_zenam", "title": "Pseudo-Justinus, Epistola ad Zenam et Serenum", "col": 0, "pages": [599, 609], "kind": "sections"},
        {"slug": "ps_justinus_expositio_rectae_confessionis", "title": "Pseudo-Justinus, Expositio rectae confessionis", "col": 0, "pages": [609, 628], "kind": "sections", "cut": True},
        {"slug": "ps_justinus_quaestiones_ad_orthodoxos", "title": "Pseudo-Justinus, Quaestiones et responsiones ad orthodoxos", "col": 0, "pages": [628, 708], "kind": "sections", "cut": True},
        {"slug": "ps_justinus_quaestiones_christianae_et_gentiles", "title": "Pseudo-Justinus, Quaestiones Christianae ad gentiles; Quaestiones gentiles ad Christianos; Christianae responsiones", "col": 0, "pages": [708, 752], "kind": "sections", "cut": True},
        {"slug": "ps_justinus_confutatio_aristotelis", "title": "Pseudo-Justinus, Confutatio dogmatum quorumdam Aristotelis", "col": 0, "pages": [752, 793], "kind": "sections", "cut": True},
        {"slug": "fragmenta", "title": "Justinus, Fragmenta (De resurrectione and others); Fragmenta Tatiani et Theophili", "col": 0, "pages": [793, 810], "kind": "sections", "cut": True},
    ],
    7: [
        # PG 7: Irenaeus (works from the running heads; PG 7 has no DCO column table; Massuet's Latin dissertations, Feuardent's and others' notes and the indices not included). Adversus haereses survives mostly in the old Latin version: the Greek here is what Migne prints of the Greek fragments
        {"slug": "adversus_haereses_i", "title": "Irenaeus, Adversus haereses, liber I", "col": 0, "pages": [224, 363], "kind": "sections"},
        {"slug": "adversus_haereses_ii", "title": "Irenaeus, Adversus haereses, liber II", "col": 0, "pages": [363, 430], "kind": "sections", "cut": True},
        {"slug": "adversus_haereses_iii", "title": "Irenaeus, Adversus haereses, liber III", "col": 0, "pages": [430, 495], "kind": "sections", "cut": True},
        {"slug": "adversus_haereses_iv", "title": "Irenaeus, Adversus haereses, liber IV", "col": 0, "pages": [495, 569], "kind": "sections", "cut": True},
        {"slug": "adversus_haereses_v", "title": "Irenaeus, Adversus haereses, liber V", "col": 0, "pages": [569, 622], "kind": "sections", "cut": True},
        {"slug": "fragmenta", "title": "Irenaeus, Fragmenta (with the Gnostic fragments)", "col": 0, "pages": [622, 670], "kind": "sections", "cut": True},
    ],
    34: [
        # PG 34: from the DCO column table (docs/dco) and the running heads of both scans (columns, repeated and missing leaves: see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "macarius_epistola", "title": "Macarius Aegyptius, Epistola", "col": 0, "pages": [214, 231], "kind": "sections"},   # cols 409-444
        {"slug": "macarius_preces", "title": "Macarius Aegyptius, Preces", "col": 0, "pages": [232, 233], "kind": "sections"},   # cols 445-448
        {"slug": "macarius_homiliae_spirituales", "title": "Macarius Aegyptius, Homiliae spirituales L", "col": 0, "pages": [234, 419], "kind": "sections"},   # cols 449-820
        {"slug": "macarius_de_custodia_cordis", "title": "Macarius Aegyptius, De custodia cordis", "col": 0, "pages": [420, 429], "kind": "sections"},   # cols 821-840
        {"slug": "macarius_de_perfectione_in_spiritu", "title": "Macarius Aegyptius, De perfectione in spiritu", "col": 0, "pages": [430, 435], "kind": "sections"},   # cols 841-852
        {"slug": "macarius_de_oratione", "title": "Macarius Aegyptius, De oratione", "col": 0, "pages": [436, 441], "kind": "sections"},   # cols 853-864
        {"slug": "macarius_de_patientia_et_discretione", "title": "Macarius Aegyptius, De patientia et discretione", "col": 0, "pages": [442, 453], "kind": "sections"},   # cols 865-888
        {"slug": "macarius_de_elevatione_mentis", "title": "Macarius Aegyptius, De elevatione mentis", "col": 0, "pages": [454, 463], "kind": "sections"},   # cols 889-907
        {"slug": "macarius_de_caritate", "title": "Macarius Aegyptius, De caritate", "col": 0, "pages": [463, 477], "kind": "sections", "cut": True},   # cols 908-935
        {"slug": "macarius_de_libertate_mentis", "title": "Macarius Aegyptius, De libertate mentis", "col": 0, "pages": [477, 493], "kind": "sections", "cut": True},   # cols 936-968
        {"slug": "palladius_historia_lausiaca", "title": "Palladius Helenopolitanus, Historia Lausiaca", "col": 0, "pages": [507, 639], "kind": "sections"},   # cols 995-1260
    ],
    39: [
        # PG 39: from the DCO column table (docs/dco) and the running heads of both scans (columns, repeated and missing leaves: see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "amphilochius_in_natalitia_christi", "title": "Amphilochius Iconiensis, Oratio I: In Christi natalem", "col": 0, "pages": [23, 26], "kind": "sections"},   # cols 35-42
        {"slug": "amphilochius_in_occursum", "title": "Amphilochius Iconiensis, Oratio II: De occursu Christi, et de Deipara, Anna et Simeone", "col": 0, "pages": [27, 34], "kind": "sections"},   # cols 43-58
        {"slug": "amphilochius_in_lazarum", "title": "Amphilochius Iconiensis, Oratio III: In Lazarum quatriduanum", "col": 0, "pages": [35, 37], "kind": "sections"},   # cols 59-64
        {"slug": "amphilochius_in_mulierem_peccatricem", "title": "Amphilochius Iconiensis, Oratio IV: In mulierem peccatricem", "col": 0, "pages": [38, 49], "kind": "sections"},   # cols 65-88
        {"slug": "amphilochius_in_diem_sabbati_sancti", "title": "Amphilochius Iconiensis, Oratio V: In diem Sabbati sancti", "col": 0, "pages": [50, 53], "kind": "sections"},   # cols 89-96
        {"slug": "amphilochius_sententiae_et_excerpta", "title": "Amphilochius Iconiensis, Sententiae et excerpta", "col": 0, "pages": [54, 64], "kind": "sections"},   # cols 97-118
        {"slug": "amphilochius_in_mesopentecosten", "title": "Amphilochius Iconiensis, Oratio in Mesopentecosten", "col": 0, "pages": [65, 70], "kind": "sections"},   # cols 119-130
        {"slug": "didymus_de_trinitate", "title": "Didymus Alexandrinus, De Trinitate libri III", "col": 0, "pages": [140, 501], "kind": "sections"},   # cols 269-992
        {"slug": "didymus_contra_manichaeos", "title": "Didymus Alexandrinus, Contra Manichaeos", "col": 0, "pages": [548, 560], "kind": "sections"},   # cols 1085-1110
        {"slug": "didymus_fragmenta_in_vetus_testamentum", "title": "Didymus Alexandrinus, Fragmenta in Genesin, Exodum, Reges et Job", "col": 0, "pages": [561, 582], "kind": "sections"},   # cols 1111-1154
        {"slug": "didymus_expositio_in_psalmos", "title": "Didymus Alexandrinus, Expositio in Psalmos (with further fragments on the Psalms)", "col": 0, "pages": [583, 815], "kind": "sections"},   # cols 1155-1620
        {"slug": "didymus_fragmenta_in_proverbia", "title": "Didymus Alexandrinus, Fragmenta in Proverbia", "col": 0, "pages": [816, 827], "kind": "sections"},   # cols 1621-1644
        {"slug": "didymus_fragmenta_in_joannem", "title": "Didymus Alexandrinus, Fragmenta in Joannem", "col": 0, "pages": [828, 831], "kind": "sections"},   # cols 1645-1652
        {"slug": "didymus_fragmenta_in_acta", "title": "Didymus Alexandrinus, Fragmenta in Actus apostolorum", "col": 0, "pages": [832, 844], "kind": "sections"},   # cols 1653-1678
        {"slug": "didymus_fragmenta_in_ii_corinthios", "title": "Didymus Alexandrinus, Fragmenta in Epistolam II ad Corinthios", "col": 0, "pages": [845, 870], "kind": "sections"},   # cols 1679-1730
        {"slug": "didymus_enarratio_in_epistolas_catholicas", "title": "Didymus Alexandrinus, Enarratio in Epistolas catholicas (Greek fragments)", "col": 0, "pages": [880, 914], "kind": "sections"},   # cols 1749-1818
        {"slug": "nectarius_de_festo_theodori", "title": "Nectarius Constantinopolitanus, Enarratio de festo S. Theodori, de jejunio atque eleemosyna", "col": 0, "pages": [916, 925], "kind": "sections"},   # cols 1821-1840
    ],
    40: [
        # PG 40: from the DCO column table (docs/dco) and the running heads of both scans (columns, repeated and missing leaves: see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "philo_carpasius_in_canticum", "title": "Philo Carpasius, Enarratio in Canticum canticorum", "col": 0, "pages": [21, 84], "kind": "sections"},   # cols 27-154
        {"slug": "asterius_homiliae", "title": "Asterius Amasenus, Homiliae (with appendix)", "col": 0, "pages": [89, 247], "kind": "sections"},   # cols 163-480
        {"slug": "nemesius_de_natura_hominis", "title": "Nemesius Emesenus, De natura hominis", "col": 0, "pages": [259, 416], "kind": "sections"},   # cols 503-818
        {"slug": "hieronymus_dialogus_de_trinitate", "title": "Hieronymus theologus Graecus, Dialogus de S. Trinitate inter Judaeum et Christianum", "col": 0, "pages": [431, 436], "kind": "sections"},   # cols 847-858
        {"slug": "hieronymus_de_effectu_baptismi", "title": "Hieronymus theologus Graecus, De effectu baptismi; De cruce", "col": 0, "pages": [437, 440], "kind": "sections"},   # cols 859-866
        {"slug": "serapion_adversus_manichaeos", "title": "Serapion Thmuitanus, Liber adversus Manichaeos", "col": 0, "pages": [457, 468], "kind": "sections"},   # cols 899-922
        {"slug": "serapion_epistolae", "title": "Serapion Thmuitanus, Epistola ad Eudoxium; Epistola ad monachos", "col": 0, "pages": [469, 478], "kind": "sections"},   # cols 923-942
        {"slug": "pachomius_praecepta", "title": "Pachomius Tabennensis, Praecepta (Greek)", "col": 0, "pages": [481, 483], "kind": "sections"},   # cols 947-952
        {"slug": "isaias_capitula", "title": "Isaias abbas, Capitula de religiosa exercitatione et quiete; Fragmenta", "col": 0, "pages": [610, 614], "kind": "sections"},   # cols 1205-1214
        {"slug": "evagrius_capita_practica", "title": "Evagrius Ponticus, Capita practica ad Anatolium", "col": 0, "pages": [617, 632], "kind": "sections"},   # cols 1219-1250
        {"slug": "evagrius_rerum_monachalium_rationes", "title": "Evagrius Ponticus, Rerum monachalium rationes", "col": 0, "pages": [633, 638], "kind": "sections"},   # cols 1251-1262
        {"slug": "evagrius_capitula_xxxiii", "title": "Evagrius Ponticus, Capitula XXXIII", "col": 0, "pages": [639, 640], "kind": "sections"},   # cols 1263-1266
        {"slug": "evagrius_sententiae_spirituales", "title": "Evagrius Ponticus, Sententiae spirituales", "col": 0, "pages": [641, 642], "kind": "sections"},   # cols 1267-1270
        {"slug": "evagrius_de_octo_cogitationibus", "title": "Evagrius Ponticus, De octo vitiosis cogitationibus", "col": 0, "pages": [643, 645], "kind": "sections"},   # cols 1271-1276
    ],
    41: [
        # PG 41: from the DCO column table (docs/dco) and the running heads of both scans (columns, repeated and missing leaves: see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "vita_epiphanii", "title": "Joannes et Polybius, Vita S. Epiphanii", "col": 0, "pages": [31, 76], "kind": "sections"},   # cols 23-114
        {"slug": "acacius_et_paulus_ad_epiphanium", "title": "Acacius et Paulus, Epistola ad Epiphanium; Epiphanii rescriptum", "col": 0, "pages": [97, 105], "kind": "sections"},   # cols 155-172
        {"slug": "epiphanius_panarion_i_ii_1", "title": "Epiphanius Constantiensis, Panarion (Adversus haereses), libri I - II tomus 1", "col": 0, "pages": [106, 619], "kind": "sections"},   # cols 173-1200
    ],
    42: [
        # PG 42: from the DCO column table (docs/dco) and the running heads of both scans (columns, repeated and missing leaves: see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "epiphanius_panarion_ii_2_iii", "title": "Epiphanius Constantiensis, Panarion (Adversus haereses), libri II tomus 2 - III", "col": 0, "pages": [10, 393], "kind": "sections"},   # cols 9-772
        {"slug": "epiphanius_expositio_fidei", "title": "Epiphanius Constantiensis, Expositio fidei catholicae et apostolicae Ecclesiae", "col": 0, "pages": [394, 423], "kind": "sections"},   # cols 773-832
        {"slug": "epiphanius_anacephalaeosis", "title": "Epiphanius Constantiensis, Anacephalaeosis", "col": 0, "pages": [424, 452], "kind": "sections"},   # cols 833-886
    ],
    43: [
        # PG 43: from the DCO column table (docs/dco) and the running heads of both scans (columns, repeated and missing leaves: see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "epiphanius_ancoratus", "title": "Epiphanius Constantiensis, Ancoratus", "col": 0, "pages": [11, 151], "kind": "sections"},   # cols 11-236
        {"slug": "epiphanius_de_mensuris_et_ponderibus", "title": "Epiphanius Constantiensis, De mensuris et ponderibus", "col": 0, "pages": [152, 179], "kind": "sections"},   # cols 237-292
        {"slug": "epiphanius_de_xii_gemmis", "title": "Epiphanius Constantiensis, De XII gemmis", "col": 0, "pages": [180, 185], "kind": "sections"},   # cols 293-304
        {"slug": "epiphanius_de_lxx_interpretibus", "title": "Epiphanius Constantiensis, De LXX interpretibus", "col": 0, "pages": [222, 225], "kind": "sections"},   # cols 373-380
        {"slug": "epiphanius_de_vitis_prophetarum", "title": "Epiphanius Constantiensis, De vitis prophetarum", "col": 0, "pages": [232, 242], "kind": "sections"},   # cols 393-414
        {"slug": "epiphanius_de_vitis_prophetarum_alter", "title": "Epiphanius Constantiensis, De vitis prophetarum, textus alter", "col": 0, "pages": [243, 248], "kind": "sections"},   # cols 415-426
        {"slug": "epiphanius_homiliae", "title": "Epiphanius Constantiensis, Homiliae VII", "col": 0, "pages": [249, 288], "kind": "sections"},   # cols 427-506
        {"slug": "epiphanius_de_numerorum_mysteriis", "title": "Epiphanius Constantiensis, De numerorum mysteriis", "col": 0, "pages": [289, 293], "kind": "sections"},   # cols 507-516
        {"slug": "epiphanius_physiologus", "title": "Epiphanius Constantiensis, Physiologus", "col": 0, "pages": [294, 302], "kind": "sections"},   # cols 517-534
        {"slug": "nonnus_paraphrasis_joannis", "title": "Nonnus Panopolitanus, Paraphrasis in Evangelium secundum Joannem", "col": 0, "pages": [412, 499], "kind": "sections"},   # cols 749-920
        {"slug": "liturgia_praesanctificatorum", "title": "Epiphanius Constantiensis, Liturgia praesanctificatorum", "col": 0, "pages": [685, 707], "kind": "sections"},   # cols 1287-1328
    ],
    65: [
        # PG 65: from the DCO column table (docs/dco) and the running heads of both scans (columns, repeated and missing leaves: see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "severianus_in_dei_apparitionem", "title": "Severianus Gabalitanus, Oratio in Dei apparitionem", "col": 0, "pages": [11, 16], "kind": "sections"},   # cols 15-26
        {"slug": "theophilus_canones", "title": "Theophilus Alexandrinus, Edictum, commonitorium et narrationes (canones)", "col": 0, "pages": [10020, 26], "kind": "sections"},   # cols 33-46
        {"slug": "theophilus_epistolae_paschales", "title": "Theophilus Alexandrinus, Epistolae synodicae et paschales", "col": 0, "pages": [27, 35], "kind": "sections"},   # cols 47-60
        {"slug": "theophilus_epistolae_et_fragmenta", "title": "Theophilus Alexandrinus, Epistolae et fragmenta", "col": 0, "pages": [36, 40], "kind": "sections"},   # cols 61-70
        {"slug": "apophthegmata_patrum", "title": "Apophthegmata Patrum", "col": 0, "pages": [41, 225], "kind": "sections"},   # cols 71-440
        {"slug": "aegyptiorum_monachorum_historia", "title": "Aegyptiorum monachorum historia sive Paradisus", "col": 0, "pages": [226, 233], "kind": "sections"},   # cols 441-456
        {"slug": "philostorgius_historia_ecclesiastica", "title": "Philostorgius, Ex ecclesiasticis historiis epitome a Photio confecta", "col": 0, "pages": [235, 329], "kind": "sections"},   # cols 459-622
        {"slug": "philostorgius_supplementa", "title": "Philostorgius, Supplementa Philostorgiana", "col": 0, "pages": [330, 337], "kind": "sections"},   # cols 623-638
        {"slug": "proclus_orationes", "title": "Proclus Constantinopolitanus, Orationes", "col": 0, "pages": [356, 436], "kind": "sections"},   # cols 679-832
        {"slug": "proclus_homiliae", "title": "Proclus Constantinopolitanus, Homiliae", "col": 0, "pages": [437, 444], "kind": "sections"},   # cols 833-848
        {"slug": "proclus_de_traditione_missae", "title": "Proclus Constantinopolitanus, Tractatus de traditione divinae missae", "col": 0, "pages": [445, 445], "kind": "sections"},   # cols 849-850
        {"slug": "proclus_epistolae", "title": "Proclus Constantinopolitanus, Epistolae Procli et variorum ad ipsum; fragmenta", "col": 0, "pages": [446, 464], "kind": "sections"},   # cols 851-888
        {"slug": "flavianus_epistolae", "title": "Flavianus Constantinopolitanus, Epistolae", "col": 0, "pages": [465, 466], "kind": "sections"},   # cols 889-892
        {"slug": "marcus_eremita_01_de_lege_spirituali", "title": "Marcus Eremita, Opusculum I: De lege spirituali", "col": 0, "pages": [473, 484], "kind": "sections"},   # cols 905-928
        {"slug": "marcus_eremita_02_de_his_qui_putant", "title": "Marcus Eremita, Opusculum II: De his qui putant se ex operibus justificari", "col": 0, "pages": [485, 506], "kind": "sections"},   # cols 929-964
        {"slug": "marcus_eremita_03_de_poenitentia", "title": "Marcus Eremita, Opusculum III: De poenitentia", "col": 0, "pages": [507, 516], "kind": "sections"},   # cols 965-984
        {"slug": "marcus_eremita_04_de_baptismo", "title": "Marcus Eremita, Opusculum IV: De baptismo", "col": 0, "pages": [517, 537], "kind": "sections"},   # cols 985-1026
        {"slug": "marcus_eremita_05_ad_nicolaum", "title": "Marcus Eremita, Opusculum V: Praecepta animae salutaria (ad Nicolaum)", "col": 0, "pages": [538, 550], "kind": "sections"},   # cols 1027-1052
        {"slug": "marcus_eremita_06_capitula_de_temperantia", "title": "Marcus Eremita, Opusculum VI: Capitula de temperantia", "col": 0, "pages": [551, 559], "kind": "sections"},   # cols 1053-1070
        {"slug": "marcus_eremita_07_disputatio_cum_causidico", "title": "Marcus Eremita, Opusculum VII: Disputatio cum quodam causidico", "col": 0, "pages": [560, 581], "kind": "sections"},   # cols 1071-1102
        {"slug": "marcus_eremita_08_consultatio_intellectus", "title": "Marcus Eremita, Opusculum VIII: Consultatio intellectus cum sua ipsius anima", "col": 0, "pages": [582, 584], "kind": "sections"},   # cols 1103-1108
        {"slug": "marcus_eremita_09_de_jejunio", "title": "Marcus Eremita, Opusculum IX: De jejunio", "col": 0, "pages": [585, 588], "kind": "sections"},   # cols 1109-1116
        {"slug": "marcus_eremita_10_de_melchisedech", "title": "Marcus Eremita, Opusculum X: De Melchisedech", "col": 0, "pages": [589, 600], "kind": "sections"},   # cols 1117-1140
        {"slug": "diadochus_de_ascensione", "title": "Diadochus Photicensis, Homilia de Ascensione", "col": 0, "pages": [601, 604], "kind": "sections"},   # cols 1141-1148
        {"slug": "diadochus_contra_arianos", "title": "Diadochus (Marcus Diadochus), Homilia contra Arianos", "col": 0, "pages": [605, 613], "kind": "sections"},   # cols 1149-1166
    ],
    66: [
        # PG 66: from the DCO column table (docs/dco) and the running heads of both scans (columns, repeated and missing leaves: see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "theodorus_in_oseam", "title": "Theodorus Mopsuestenus, Commentarius in Oseam", "col": 0, "pages": [71, 114], "kind": "sections"},   # cols 123-210
        {"slug": "theodorus_in_joelem", "title": "Theodorus Mopsuestenus, Commentarius in Joelem", "col": 0, "pages": [115, 129], "kind": "sections"},   # cols 211-240
        {"slug": "theodorus_in_amosum", "title": "Theodorus Mopsuestenus, Commentarius in Amosum", "col": 0, "pages": [130, 160], "kind": "sections"},   # cols 241-302
        {"slug": "theodorus_in_abdiam", "title": "Theodorus Mopsuestenus, Commentarius in Abdiam", "col": 0, "pages": [161, 167], "kind": "sections"},   # cols 303-316
        {"slug": "theodorus_in_jonam", "title": "Theodorus Mopsuestenus, Commentarius in Jonam", "col": 0, "pages": [168, 181], "kind": "sections"},   # cols 317-344
        {"slug": "theodorus_in_michaeam", "title": "Theodorus Mopsuestenus, Commentarius in Michaeam", "col": 0, "pages": [182, 207], "kind": "sections"},   # cols 345-396
        {"slug": "theodorus_in_nahumum", "title": "Theodorus Mopsuestenus, Commentarius in Nahumum", "col": 0, "pages": [208, 220], "kind": "sections"},   # cols 397-422
        {"slug": "theodorus_in_habacucum", "title": "Theodorus Mopsuestenus, Commentarius in Habacucum", "col": 0, "pages": [221, 233], "kind": "sections"},   # cols 423-448
        {"slug": "theodorus_in_sophoniam", "title": "Theodorus Mopsuestenus, Commentarius in Sophoniam", "col": 0, "pages": [234, 245], "kind": "sections"},   # cols 449-472
        {"slug": "theodorus_in_aggaeum", "title": "Theodorus Mopsuestenus, Commentarius in Aggaeum", "col": 0, "pages": [246, 255], "kind": "sections"},   # cols 473-492
        {"slug": "theodorus_in_zachariam", "title": "Theodorus Mopsuestenus, Commentarius in Zachariam", "col": 0, "pages": [256, 307], "kind": "sections"},   # cols 493-596
        {"slug": "theodorus_in_malachiam", "title": "Theodorus Mopsuestenus, Commentarius in Malachiam", "col": 0, "pages": [308, 325], "kind": "sections"},   # cols 597-632
        {"slug": "theodorus_fragmenta_in_genesin", "title": "Theodorus Mopsuestenus, Fragmenta in Genesin", "col": 0, "pages": [326, 332], "kind": "sections"},   # cols 633-646
        {"slug": "theodorus_expositio_in_psalmos", "title": "Theodorus Mopsuestenus, Expositio in Psalmos", "col": 0, "pages": [333, 357], "kind": "sections"},   # cols 647-696
        {"slug": "theodorus_fragmenta_in_matthaeum_marcum_lucam", "title": "Theodorus Mopsuestenus, Fragmenta in Matthaeum, Marcum et Lucam", "col": 0, "pages": [361, 372], "kind": "sections"},   # cols 703-726
        {"slug": "theodorus_fragmenta_in_joannem", "title": "Theodorus Mopsuestenus, Fragmenta in Joannem; Fragmentum in Acta", "col": 0, "pages": [373, 402], "kind": "sections"},   # cols 727-786
        {"slug": "theodorus_fragmenta_in_romanos", "title": "Theodorus Mopsuestenus, Fragmenta in Epistolam ad Romanos", "col": 0, "pages": [403, 447], "kind": "sections"},   # cols 787-876
        {"slug": "theodorus_fragmenta_in_corinthios", "title": "Theodorus Mopsuestenus, Fragmenta in Epistolas I-II ad Corinthios", "col": 0, "pages": [448, 457], "kind": "sections"},   # cols 877-896
        {"slug": "theodorus_fragmenta_in_epistolas_minores", "title": "Theodorus Mopsuestenus, Fragmenta in Epistolas ad Galatas - Philemonem", "col": 0, "pages": [458, 484], "kind": "sections"},   # cols 897-950
        {"slug": "theodorus_fragmenta_in_hebraeos", "title": "Theodorus Mopsuestenus, Fragmenta in Epistolam ad Hebraeos", "col": 0, "pages": [485, 493], "kind": "sections"},   # cols 951-968
        {"slug": "theodorus_fragmenta_dogmatica", "title": "Theodorus Mopsuestenus, Fragmenta dogmatica", "col": 0, "pages": [494, 519], "kind": "sections"},   # cols 969-1020
        {"slug": "synesius_de_regno", "title": "Synesius Cyrenensis, Oratio de regno", "col": 0, "pages": [536, 563], "kind": "sections"},   # cols 1053-1108
        {"slug": "synesius_dion", "title": "Synesius Cyrenensis, Dion (with Philostratus, De Dione)", "col": 0, "pages": [564, 592], "kind": "sections"},   # cols 1109-1166
        {"slug": "synesius_calvitii_encomium", "title": "Synesius Cyrenensis, Calvitii encomium", "col": 0, "pages": [593, 613], "kind": "sections"},   # cols 1167-1208
        {"slug": "synesius_de_providentia", "title": "Synesius Cyrenensis, De providentia", "col": 0, "pages": [614, 649], "kind": "sections"},   # cols 1209-1280
        {"slug": "synesius_de_insomniis", "title": "Synesius Cyrenensis, De insomniis", "col": 0, "pages": [650, 669], "kind": "sections"},   # cols 1281-1320
        {"slug": "synesius_epistolae", "title": "Synesius Cyrenensis, Epistolae", "col": 0, "pages": [670, 789], "kind": "sections"},   # cols 1321-1560
        {"slug": "synesius_homiliae", "title": "Synesius Cyrenensis, Homiliae", "col": 0, "pages": [790, 791], "kind": "sections"},   # cols 1561-1564
        {"slug": "synesius_catastasis", "title": "Synesius Cyrenensis, Catastasis", "col": 0, "pages": [792, 795], "kind": "sections"},   # cols 1565-1572
        {"slug": "synesius_constitutio", "title": "Synesius Cyrenensis, Constitutio (Catastasis II)", "col": 0, "pages": [796, 797], "kind": "sections"},   # cols 1573-1576
        {"slug": "synesius_de_dono_astrolabii", "title": "Synesius Cyrenensis, De dono astrolabii", "col": 0, "pages": [798, 802], "kind": "sections"},   # cols 1577-1586
        {"slug": "synesius_hymni", "title": "Synesius Cyrenensis, Hymni", "col": 0, "pages": [803, 817], "kind": "sections"},   # cols 1587-1616
        {"slug": "arsenius_doctrina", "title": "Arsenius eremita, Doctrina et exhortatio", "col": 0, "pages": [818, 819], "kind": "sections"},   # cols 1617-1620
        {"slug": "arsenius_ad_nomicum_tentatorem", "title": "Arsenius eremita, Ad nomicum tentatorem", "col": 0, "pages": [820, 821], "kind": "sections"},   # cols 1621-1624
    ],
    105: [
        # PG 105: from the DCO column table (docs/dco) and the running heads of both scans (columns, repeated and missing leaves: see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "nicetas_oratio_01", "title": "Nicetas David Paphlago, Oratio I: In nativitatem Deiparae", "col": 0, "pages": [8, 13], "kind": "sections"},   # cols 15-26
        {"slug": "nicetas_oratio_02", "title": "Nicetas David Paphlago, Oratio II", "col": 0, "pages": [14, 18], "kind": "sections"},   # cols 27-36
        {"slug": "nicetas_oratio_03", "title": "Nicetas David Paphlago, Oratio III: In laudem SS. Petri et Pauli", "col": 0, "pages": [19, 26], "kind": "sections"},   # cols 37-52
        {"slug": "nicetas_oratio_04", "title": "Nicetas David Paphlago, Oratio IV: In laudem S. Andreae", "col": 0, "pages": [27, 39], "kind": "sections"},   # cols 53-78
        {"slug": "nicetas_oratio_05", "title": "Nicetas David Paphlago, Oratio V: In laudem S. Jacobi, filii Zebedaei", "col": 0, "pages": [40, 49], "kind": "sections"},   # cols 79-98
        {"slug": "nicetas_oratio_06", "title": "Nicetas David Paphlago, Oratio VI", "col": 0, "pages": [50, 63], "kind": "sections"},   # cols 99-126
        {"slug": "nicetas_oratio_07", "title": "Nicetas David Paphlago, Oratio VII", "col": 0, "pages": [64, 72], "kind": "sections"},   # cols 127-144
        {"slug": "nicetas_oratio_08", "title": "Nicetas David Paphlago, Oratio VIII: In laudem S. Jacobi Alphaei", "col": 0, "pages": [73, 81], "kind": "sections"},   # cols 145-162
        {"slug": "nicetas_oratio_09", "title": "Nicetas David Paphlago, Oratio IX", "col": 0, "pages": [82, 97], "kind": "sections"},   # cols 163-194
        {"slug": "nicetas_oratio_10", "title": "Nicetas David Paphlago, Oratio X", "col": 0, "pages": [98, 108], "kind": "sections"},   # cols 195-216
        {"slug": "nicetas_oratio_11", "title": "Nicetas David Paphlago, Oratio XI: In laudem S. Matthaei apostoli", "col": 0, "pages": [109, 116], "kind": "sections"},   # cols 217-232
        {"slug": "nicetas_oratio_12", "title": "Nicetas David Paphlago, Oratio XII: In laudem S. Matthiae apostoli", "col": 0, "pages": [117, 126], "kind": "sections"},   # cols 233-252
        {"slug": "nicetas_oratio_13", "title": "Nicetas David Paphlago, Oratio XIII: In laudem S. Judae apostoli", "col": 0, "pages": [127, 134], "kind": "sections"},   # cols 253-268
        {"slug": "nicetas_oratio_14", "title": "Nicetas David Paphlago, Oratio XIV: In laudem S. Marci", "col": 0, "pages": [135, 141], "kind": "sections"},   # cols 269-282
        {"slug": "nicetas_oratio_15", "title": "Nicetas David Paphlago, Oratio XV", "col": 0, "pages": [142, 150], "kind": "sections"},   # cols 283-300
        {"slug": "nicetas_oratio_16", "title": "Nicetas David Paphlago, Oratio XVI: In S. Theclam", "col": 0, "pages": [151, 167], "kind": "sections"},   # cols 301-334
        {"slug": "nicetas_oratio_17", "title": "Nicetas David Paphlago, Oratio XVII", "col": 0, "pages": [168, 187], "kind": "sections"},   # cols 335-374
        {"slug": "nicetas_oratio_18", "title": "Nicetas David Paphlago, Oratio XVIII: In S. Eustathium", "col": 0, "pages": [188, 208], "kind": "sections"},   # cols 375-416
        {"slug": "nicetas_oratio_19", "title": "Nicetas David Paphlago, Oratio XIX: In laudem S. Hyacinthi Amastreni", "col": 0, "pages": [209, 220], "kind": "sections"},   # cols 417-440; Oratio XX (cols 441-486) is Latin only
        {"slug": "nicetas_vita_ignatii", "title": "Nicetas David Paphlago, Vita S. Ignatii archiepiscopi Constantinopolitani", "col": 0, "pages": [244, 287], "kind": "sections"},   # cols 487-574
        {"slug": "nicetas_in_lucam", "title": "Nicetas David Paphlago, Fragmenta expositionis in Lucae Evangelium", "col": 0, "pages": [288, 288], "kind": "sections"},   # cols 575-576
        {"slug": "nicetas_exegesis_carminum", "title": "Nicetas David Paphlago, Exegesis carminum arcanorum Gregorii Theologi", "col": 0, "pages": [289, 291], "kind": "sections"},   # cols 577-582
        {"slug": "nicetas_byzantinus_refutatio_epistolae_armeniae", "title": "Nicetas Byzantinus, Refutatio epistolae regis Armeniae", "col": 0, "pages": [294, 333], "kind": "sections"},   # cols 587-666
        {"slug": "nicetas_byzantinus_confutatio_mohamedis", "title": "Nicetas Byzantinus, Confutatio Mohamedis", "col": 0, "pages": [335, 421], "kind": "sections"},   # cols 669-842
        {"slug": "theognostus_encomium", "title": "Theognostus monachus, Encomium in omnes sanctos", "col": 0, "pages": [425, 427], "kind": "sections"},   # cols 849-854
        {"slug": "theognostus_libellus", "title": "Theognostus monachus, Libellus ad Nicolaum I papam in causa Ignatii", "col": 0, "pages": [428, 431], "kind": "sections"},   # cols 855-862
        {"slug": "vita_nicolai_studitae", "title": "Anonymus, Vita S. Nicolai Studitae", "col": 0, "pages": [432, 463], "kind": "sections"},   # cols 863-926
        {"slug": "vita_josephi_hymnographi", "title": "Joannes diaconus, Vita S. Josephi Hymnographi", "col": 0, "pages": [466, 488], "kind": "sections"},   # cols 931-976
        {"slug": "josephus_mariale_canones", "title": "Josephus Hymnographus, Mariale: canones", "col": 0, "pages": [492, 520], "kind": "sections"},   # cols 983-1040
        {"slug": "josephus_theotocia_ex_menaeis", "title": "Josephus Hymnographus, Mariale: Theotocia ex Menaeis", "col": 0, "pages": [521, 637], "kind": "sections"},   # cols 1041-1274
        {"slug": "josephus_theotocia_ex_paracletica", "title": "Josephus Hymnographus, Mariale: Theotocia ex Paracletica", "col": 0, "pages": [638, 706], "kind": "sections"},   # cols 1275-1412
        {"slug": "josephus_canon_in_terraemotu", "title": "Josephus Hymnographus, Canon in terraemotus periculo", "col": 0, "pages": [707, 711], "kind": "sections"},   # cols 1413-1422
    ],
    106: [
        # PG 106: from the DCO column table (docs/dco) and the running heads of both scans (columns, repeated and missing leaves: see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "josephus_libellus_memorialis", "title": "Josephus (Joseppus) Christianus, Libellus memorialis", "col": 0, "pages": [12, 90], "kind": "sections"},   # cols 15-176
        {"slug": "andreas_in_apocalypsin", "title": "Andreas Caesariensis, Commentarius in Apocalypsin", "col": 0, "pages": [10111, 10248], "kind": "sections"},   # cols 215-458
        {"slug": "arethas_in_apocalypsin", "title": "Arethas Caesariensis, Commentarius in Apocalypsin", "col": 0, "pages": [245, 399], "kind": "sections"},   # cols 493-786
        {"slug": "geometra_in_annuntiationem", "title": "Joannes Geometra, Sermo in SS. Deiparae Annuntiationem", "col": 0, "pages": [412, 441], "kind": "sections"},   # cols 811-846
        {"slug": "geometra_de_malo", "title": "Joannes Geometra, Oratio de malo (On the apple)", "col": 0, "pages": [442, 432], "kind": "sections"},   # cols 847-852
        {"slug": "geometra_hymni", "title": "Joannes Geometra, Hymni V in S. Deiparam", "col": 0, "pages": [445, 451], "kind": "sections"},   # cols 853-866
        {"slug": "geometra_paradisus", "title": "Joannes Geometra, Paradisus (Epigrammata tetrasticha)", "col": 0, "pages": [440, 470], "kind": "sections"},   # cols 867-888
        {"slug": "geometra_in_panteleemonem", "title": "Joannes Geometra, Elogium S. Panteleemonis", "col": 0, "pages": [471, 476], "kind": "sections"},   # cols 889-900
        {"slug": "geometra_carmina_varia", "title": "Joannes Geometra, Carmina varia", "col": 0, "pages": [477, 525], "kind": "sections"},   # cols 901-1002
        {"slug": "cosmas_vestitor_in_joachim_et_annam", "title": "Cosmas Vestitor, Sermo in SS. Joachim et Annam", "col": 0, "pages": [527, 530], "kind": "sections"},   # cols 1005-1012
        {"slug": "canon_in_conceptionem_deiparae", "title": "Anonymus, Canon in festivitatem conceptionis S. Deiparae", "col": 0, "pages": [531, 533], "kind": "sections"},   # cols 1013-1018
        {"slug": "leo_patricius_in_genesim", "title": "Leo Patricius, Epitome interpretationis in Genesim", "col": 0, "pages": [534, 535], "kind": "sections"},   # cols 1019-1022
        {"slug": "athanasius_corinthius_fragmentum", "title": "Athanasius Corinthius, Fragmentum contra Zotum Jacobitam", "col": 0, "pages": [536, 536], "kind": "sections"},   # cols 1023-1024
        {"slug": "octateuchi_divisio", "title": "Anonymus, Octateuchi divisio in capita", "col": 0, "pages": [537, 550], "kind": "sections"},   # cols 1025-1054
        {"slug": "de_quatuor_fluminibus", "title": "Anonymus, De quatuor fluminibus paradisi", "col": 0, "pages": [10561, 552], "kind": "sections"},   # cols 1055-1058
        {"slug": "collectio_in_isaiam", "title": "Anonymus, Collectio interpretationum in Isaiam (praefatio); in Psalmos", "col": 0, "pages": [553, 563], "kind": "sections"},   # cols 1059-1076
        {"slug": "scholia_in_matthaeum", "title": "Anonymus, Scholia vetera in Matthaeum", "col": 0, "pages": [562, 611], "kind": "sections"},   # cols 1077-1172
        {"slug": "scholia_in_marcum", "title": "Anonymus, Scholia vetera in Marcum", "col": 0, "pages": [610, 10621], "kind": "sections"},   # cols 1173-1176
        {"slug": "scholia_in_lucam", "title": "Anonymus, Scholia vetera in Lucam", "col": 0, "pages": [612, 10641], "kind": "sections"},   # cols 1177-1216
        {"slug": "scholia_in_joannem", "title": "Anonymus, Scholia vetera in Joannem", "col": 0, "pages": [632, 670], "kind": "sections"},   # cols 1217-1290
        {"slug": "liturgia_basilii", "title": "Anonymus, Liturgia S. Basilii", "col": 0, "pages": [671, 673], "kind": "sections"},   # cols 1291-1308
        {"slug": "synaxarium_i", "title": "Anonymus, Synaxarium", "col": 0, "pages": [674, 687], "kind": "sections"},   # cols 1309-1324
        {"slug": "synaxarium_ii", "title": "Anonymus, Synaxarium alterum", "col": 0, "pages": [680, 691], "kind": "sections"},   # cols 1325-1332
        {"slug": "formula_abjurationis_athinganorum", "title": "Anonymus, Formula abjurationis Athinganorum", "col": 0, "pages": [10700, 10700], "kind": "sections"},   # cols 1333-1334
        {"slug": "de_festo_acathisti", "title": "Anonymus, De festo Acathisti", "col": 0, "pages": [693, 701], "kind": "sections"},   # cols 1335-1352
        {"slug": "iambi_ascetici", "title": "Anonymus, Iambi ascetici", "col": 0, "pages": [694, 10712], "kind": "sections"},   # cols 1353-1358
        {"slug": "interpretationes_mandatorum", "title": "Anonymus, Interpretationes divinorum mandatorum", "col": 0, "pages": [705, 716], "kind": "sections"},   # cols 1359-1382
        {"slug": "apophthegmata", "title": "Anonymus, Apophthegmata SS. Patrum", "col": 0, "pages": [717, 718], "kind": "sections"},   # cols 1383-1386
    ],
    107: [
        # PG 107: from the DCO column table (docs/dco) and the running heads of both scans (columns, repeated and missing leaves: see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "basilius_exhortationes", "title": "Basilius I Macedo, Exhortationes I-II ad Leonem filium", "col": 0, "pages": [18, 37], "kind": "sections"},   # cols -43--4
        {"slug": "leo_homiliae", "title": "Leo VI Sapiens, Homiliae et panegyrici", "col": 0, "pages": [40, 186], "kind": "sections"},   # cols 1-298
        {"slug": "leo_exapostilaria", "title": "Leo VI Sapiens, Preces liturgicae (Exapostilaria et eothina)", "col": 0, "pages": [187, 191], "kind": "sections"},   # cols 299-308
        {"slug": "leo_canticum_compunctionis", "title": "Leo VI Sapiens, Canticum compunctionis", "col": 0, "pages": [192, 194], "kind": "sections"},   # cols 309-314
        {"slug": "notitiae_episcopatuum", "title": "Notitiae Graecorum episcopatuum", "col": 0, "pages": [204, 246], "kind": "sections"},   # cols 329-418
        {"slug": "leo_novellae", "title": "Leo VI Sapiens, Novellae constitutiones", "col": 0, "pages": [247, 361], "kind": "sections"},   # cols 419-656
        {"slug": "leo_epigrammata", "title": "Leo VI Sapiens, Epigrammata", "col": 0, "pages": [362, 366], "kind": "sections"},   # cols 657-668
        {"slug": "leo_tactica", "title": "Leo VI Sapiens, Tactica sive de re militari", "col": 0, "pages": [369, 575], "kind": "sections"},   # cols 671-1088
        {"slug": "leo_tactica_appendix", "title": "Leo VI Sapiens, Ad Tactica appendix", "col": 0, "pages": [576, 589], "kind": "sections"},   # cols 1089-1116
        {"slug": "leo_oracula", "title": "Leo VI Sapiens, Oracula (with testimonia)", "col": 0, "pages": [588, 599], "kind": "sections"},   # cols 1117-1136
        {"slug": "paraphrasis_oraculorum", "title": "Anonymus, Paraphrasis oraculorum Leonis imperatoris", "col": 0, "pages": [600, 606], "kind": "sections"},   # cols 1137-1150
    ],
    108: [
        # PG 108: from the DCO column table (docs/dco) and the running heads of both scans (columns, repeated and missing leaves: see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "vita_theophanis", "title": "Vita et laudatio S. Theophanis", "col": 0, "pages": [13, 26], "kind": "sections"},   # cols 17-44
        {"slug": "officium_theophanis", "title": "Officium S. Theophanis", "col": 0, "pages": [27, 31], "kind": "sections"},   # cols 45-54
        {"slug": "theophanes_chronographia", "title": "Theophanes Confessor, Chronographia", "col": 0, "pages": [32, 533], "kind": "sections"},   # cols 55-1008
        {"slug": "vita_leonis_armeni", "title": "Anonymus, Vita Leonis Armeni (Scriptor incertus)", "col": 0, "pages": [534, 10535], "kind": "sections"},   # cols 1009-1036
        {"slug": "leo_grammaticus_chronographia", "title": "Leo Grammaticus, Chronographia", "col": 0, "pages": [545, 602], "kind": "sections"},   # cols 1037-1164
    ],
    109: [
        # PG 109: from the DCO column table (docs/dco) and the running heads of both scans (columns, repeated and missing leaves: see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "theophanes_continuatus", "title": "Theophanes continuatus, Chronographia, libri I-VI", "col": 0, "pages": [13, 254], "kind": "sections"},   # cols 15-498
        {"slug": "invectiva_contra_haereticos", "title": "Anonymus, Invectiva orthodoxorum contra haereticos (with protasis)", "col": 0, "pages": [255, 263], "kind": "sections"},   # cols 499-516
        {"slug": "joannes_hierosolymitanus_narratio", "title": "Joannes Hierosolymitanus, Narratio de origine motuum Iconoclastarum", "col": 0, "pages": [264, 265], "kind": "sections"},   # cols 517-520
        {"slug": "ex_miraculis_demetrii", "title": "Ex miraculis S. Demetrii martyris", "col": 0, "pages": [266, 267], "kind": "sections"},   # cols 521-524
        {"slug": "cameniata_de_excidio_thessalonicae", "title": "Joannes Cameniata, De excidio Thessalonicae", "col": 0, "pages": [268, 326], "kind": "sections"},   # cols 525-638
        {"slug": "cydones_monodia", "title": "Demetrius Cydones, Monodia occisorum Thessalonicae", "col": 0, "pages": [327, 333], "kind": "sections"},   # cols 639-652
        {"slug": "vita_basilii_junioris", "title": "Gregorius monachus, Ex Vita Basilii Junioris", "col": 0, "pages": [334, 338], "kind": "sections"},   # cols 653-662
        {"slug": "symeon_magister_annales", "title": "Symeon Magister, Annales", "col": 0, "pages": [339, 422], "kind": "sections"},   # cols 663-822
        {"slug": "vitae_recentiorum_imperatorum", "title": "Georgius Monachus continuatus, Vitae recentiorum imperatorum", "col": 0, "pages": [423, 503], "kind": "sections"},   # cols 823-984
        {"slug": "genesius_historia", "title": "Josephus Genesius, Historia de rebus Constantinopolitanis", "col": 0, "pages": [507, 587], "kind": "sections"},   # cols 991-1154
    ],
    110: [
        # PG 110: from the DCO column table (docs/dco) and the running heads of both scans (columns, repeated and missing leaves: see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "georgius_monachus_chronicon", "title": "Georgius Monachus (Hamartolus), Chronicon", "col": 0, "pages": [26, 718], "kind": "sections"},   # cols 41-1286
    ],
    111: [
        # PG 111: from the DCO column table (docs/dco) and the running heads (IA heads as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "nicolaus_mysticus_epistolae", "title": "Nicolaus Mysticus, Epistolae CLXIII", "col": 0, "pages": [15, 196], "kind": "sections"},   # cols 29-390
        {"slug": "opus_ad_praepositum_sacri_montis", "title": "Opus ad praepositum Sacri Montis, ut typus in ordine vitae (with Nicolaus Mysticus)", "col": 0, "pages": [196, 203], "kind": "sections", "cut": True},   # cols 391-405
        {"slug": "anonymus_de_papis", "title": "Anonymus, De papis (ex chronico)", "col": 0, "pages": [204, 206], "kind": "sections"},   # cols 407-410
        {"slug": "basilius_neopatrensis_prologus_in_prophetas", "title": "Basilius Neopatrensis, Prologus interpretationis XII prophetarum", "col": 0, "pages": [206, 209], "kind": "sections", "cut": True},   # cols 411-416
        {"slug": "basilius_caesariensis_in_gregorium", "title": "Basilius Caesariensis, Commentaria ad S. Gregorii Nazianzeni orationes (excerpta)", "col": 0, "pages": [209, 209], "kind": "sections", "cut": True},   # cols 417-417
        {"slug": "gregorius_presbyter_oratio_in_patres_nicaenos", "title": "Gregorius presbyter, Oratio in CCCXVIII patres et in Constantinum imperatorem", "col": 0, "pages": [210, 220], "kind": "sections", "cut": True},   # cols 419-438
        {"slug": "vita_lucae_junioris", "title": "Anonymus, Vita S. Lucae Junioris (Steiriotae)", "col": 0, "pages": [221, 240], "kind": "sections"},   # cols 441-478
        {"slug": "theodorus_daphnopates_orationes", "title": "Theodorus Daphnopates, Encomium S. Joannis Baptistae; Oratio in translationem manus S. Praecursoris", "col": 0, "pages": [306, 311], "kind": "sections"},   # cols 611-620
        {"slug": "nicephorus_vita_andreae_sali", "title": "Nicephorus presbyter, Vita S. Andreae Sali", "col": 0, "pages": [314, 445], "kind": "sections"},   # cols 627-888
    ],
    112: [
        # PG 112: from the DCO column table (docs/dco) and the running heads (IA heads as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "de_cerimoniis_i", "title": "Constantinus VII Porphyrogenitus, De cerimoniis aulae Byzantinae, liber I", "col": 0, "pages": [33, 423], "kind": "sections"},   # cols 74-825
        {"slug": "de_cerimoniis_i_appendices", "title": "Constantinus VII Porphyrogenitus, De cerimoniis, appendices ad librum I", "col": 0, "pages": [423, 497], "kind": "sections", "cut": True},   # cols 826-973
        {"slug": "de_cerimoniis_ii", "title": "Constantinus VII Porphyrogenitus, De cerimoniis aulae Byzantinae, liber II", "col": 0, "pages": [497, 734], "kind": "sections", "cut": True},   # cols 974-1446
    ],
    113: [
        # PG 113: from the DCO column table (docs/dco) and the running heads (IA heads as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "de_thematibus", "title": "Constantinus VII Porphyrogenitus, De thematibus libri II", "col": 0, "pages": [34, 73], "kind": "sections"},   # cols 63-141
        {"slug": "hierocles_synecdemus", "title": "Hierocles grammaticus, Synecdemus", "col": 0, "pages": [73, 82], "kind": "sections", "cut": True},   # cols 142-157
        {"slug": "de_administrando_imperio", "title": "Constantinus VII Porphyrogenitus, De administrando imperio", "col": 0, "pages": [82, 213], "kind": "sections", "cut": True},   # cols 158-421
        {"slug": "narratio_de_imagine_edessena", "title": "Constantinus VII Porphyrogenitus (attributed), Narratio de imagine Edessena", "col": 0, "pages": [214, 231], "kind": "sections"},   # cols 422-453
        {"slug": "ecloga_leonis_et_constantini", "title": "Leo III et Constantinus V, Ecloga (Delectus legum compendiarius)", "col": 0, "pages": [231, 287], "kind": "sections", "cut": True, "start": "Τενομένη παρὰ Λέοντος καὶ Κωνσταντίνου τῶν"},   # cols 454-549
        {"slug": "constantinus_novellae", "title": "Constantinus VII Porphyrogenitus, Novellae constitutiones", "col": 0, "pages": [287, 319], "kind": "sections", "cut": True, "start": "σεως συγγενων καὶ κοινωνῶν καὶ ἀναμειγέ"},   # cols 550-605
        {"slug": "de_legationibus_prooemium_dexippus", "title": "Excerpta de legationibus: prooemium; Quomodo oportet legatos admittere; ex Dexippo", "col": 0, "pages": [331, 339], "kind": "sections"},   # cols 634-649
        {"slug": "de_legationibus_eunapius", "title": "Excerpta de legationibus: ex Eunapio", "col": 0, "pages": [339, 345], "kind": "sections", "cut": True, "start": "αʹ. Ὅτι τοῦ Ἰουλιανοῦ ἐς τὴν πολεμίαν χωροῦν"},   # cols 650-662
        {"slug": "de_legationibus_petrus_patricius", "title": "Excerpta de legationibus: ex Petro Patricio", "col": 0, "pages": [346, 352], "kind": "sections"},   # cols 663-677
        {"slug": "de_legationibus_priscus", "title": "Excerpta de legationibus: ex Prisco", "col": 0, "pages": [353, 392], "kind": "sections"},   # cols 678-754
        {"slug": "de_legationibus_malchus", "title": "Excerpta de legationibus: ex Malcho", "col": 0, "pages": [393, 413], "kind": "sections"},   # cols 755-790
        {"slug": "de_legationibus_menander", "title": "Excerpta de legationibus: ex Menandro Protectore", "col": 0, "pages": [414, 492], "kind": "sections"},   # cols 791-926
        {"slug": "de_legationibus_theophylactus", "title": "Excerpta de legationibus: ex Theophylacto Simocatta", "col": 0, "pages": [493, 517], "kind": "sections"},   # cols 927-950
        {"slug": "de_virtutibus_argumentum", "title": "Constantinus VII Porphyrogenitus, Argumentum libri I de virtutibus et vitiis", "col": 0, "pages": [518, 519], "kind": "sections"},   # cols 951-954
        {"slug": "vita_niconis", "title": "Vita S. Niconis Metanoeite", "col": 0, "pages": [532, 538], "kind": "sections"},   # cols 975-986
        {"slug": "theodosius_de_expugnatione_cretae", "title": "Theodosius diaconus, De expugnatione Cretae acroases V", "col": 0, "pages": [545, 577], "kind": "sections"},   # cols 993-1057
    ],
    114: [
        # PG 114: from the DCO column table (docs/dco) and the running heads (IA heads as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "psellus_encomium_metaphrastae", "title": "Michael Psellus, Encomium in Symeonem Metaphrasten", "col": 0, "pages": [111, 118], "kind": "sections"},   # cols 183-198
        {"slug": "psellus_officium_metaphrastae", "title": "Michael Psellus, Officium Symeonis Metaphrastae", "col": 0, "pages": [119, 124], "kind": "sections"},   # cols 199-209
        {"slug": "metaphrastes_planctus_mariae", "title": "Symeon Metaphrastes, Planctus B. Mariae", "col": 0, "pages": [124, 128], "kind": "sections", "cut": True},   # cols 210-218
        {"slug": "metaphrastes_precationes_iambi", "title": "Symeon Metaphrastes, Sermones de moribus (ex Basilio), precationes, iambi", "col": 0, "pages": [129, 132], "kind": "sections"},   # cols 219-226
        {"slug": "metaphrastes_epistolae", "title": "Symeon Metaphrastes, Epistolae", "col": 0, "pages": [133, 136], "kind": "sections"},   # cols 227-234
        {"slug": "metaphrastes_epitome_canonum", "title": "Symeon Metaphrastes, Epitome canonum", "col": 0, "pages": [137, 164], "kind": "sections"},   # cols 235-290
        {"slug": "vita_jan_01", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 1, col. 306", "col": 0, "pages": [172, 180], "kind": "sections"},   # cols 306-321
        {"slug": "vita_jan_05", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 5, col. 329", "col": 0, "pages": [184, 215], "kind": "sections"},   # cols 329-392
        {"slug": "vita_jan_07", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 7, col. 393", "col": 0, "pages": [216, 228], "kind": "sections"},   # cols 393-417
        {"slug": "vita_jan_09", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 9, col. 418", "col": 0, "pages": [228, 234], "kind": "sections", "cut": True},   # cols 418-429
        {"slug": "vita_jan_10", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 10, col. 430", "col": 0, "pages": [234, 246], "kind": "sections", "cut": True},   # cols 430-454
        {"slug": "vita_jan_11", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 11, col. 455", "col": 0, "pages": [247, 296], "kind": "sections"},   # cols 455-553
        {"slug": "vita_jan_13", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 13, col. 554", "col": 0, "pages": [296, 301], "kind": "sections", "cut": True},   # cols 554-566
        {"slug": "vita_jan_15", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 15, col. 567", "col": 0, "pages": [302, 310], "kind": "sections"},   # cols 567-582
        {"slug": "vita_jan_20", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 20, col. 583", "col": 0, "pages": [311, 385], "kind": "sections"},   # cols 583-734
        {"slug": "vita_jan_22_a", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 22 (1), col. 735", "col": 0, "pages": [386, 396], "kind": "sections"},   # cols 735-756
        {"slug": "vita_jan_22_b", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 22 (2), col. 757", "col": 0, "pages": [397, 405], "kind": "sections"},   # cols 757-773
        {"slug": "vita_jan_23_a", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 23 (1), col. 774", "col": 0, "pages": [405, 425], "kind": "sections", "cut": True},   # cols 774-810
        {"slug": "vita_jan_23_b", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 23 (2), col. 811", "col": 0, "pages": [426, 469], "kind": "sections"},   # cols 811-893
        {"slug": "vita_jan_23_c", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 23 (3), col. 894", "col": 0, "pages": [469, 505], "kind": "sections", "cut": True},   # cols 894-965
        {"slug": "vita_jan_24", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 24, col. 966", "col": 0, "pages": [505, 513], "kind": "sections", "cut": True},   # cols 966-981
        {"slug": "vita_jan_25_a", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 25 (1), col. 982", "col": 0, "pages": [513, 523], "kind": "sections", "cut": True},   # cols 982-1001
        {"slug": "vita_jan_25_b", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 25 (2), col. 1002", "col": 0, "pages": [523, 527], "kind": "sections", "cut": True},   # cols 1002-1010
        {"slug": "vita_jan_26", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 26, col. 1011", "col": 0, "pages": [528, 545], "kind": "sections"},   # cols 1011-1045
        {"slug": "vita_jan_27", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 27, col. 1046", "col": 0, "pages": [545, 630], "kind": "sections", "cut": True},   # cols 1046-1211
        {"slug": "vita_jan_28", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 28, col. 1212", "col": 0, "pages": [630, 639], "kind": "sections", "cut": True},   # cols 1212-1230
        {"slug": "vita_jan_31", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Januarius, die 31, col. 1231", "col": 0, "pages": [640, 651], "kind": "sections"},   # cols 1231-1253
        {"slug": "vita_feb_01_a", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Februarius, die 1 (1), col. 1254", "col": 0, "pages": [651, 658], "kind": "sections", "cut": True},   # cols 1254-1269
        {"slug": "vita_feb_01_b", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Februarius, die 1 (2), col. 1270", "col": 0, "pages": [659, 667], "kind": "sections"},   # cols 1270-1286
        {"slug": "vita_feb_02_a", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Februarius, die 2 (1), col. 1287", "col": 0, "pages": [668, 679], "kind": "sections"},   # cols 1287-1310
        {"slug": "vita_feb_02_b", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Februarius, die 2 (2), col. 1311", "col": 0, "pages": [680, 689], "kind": "sections"},   # cols 1311-1329
        {"slug": "vita_feb_05", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Februarius, die 5, col. 1330", "col": 0, "pages": [689, 697], "kind": "sections", "cut": True},   # cols 1330-1345
        {"slug": "vita_feb_07", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Februarius, die 7, col. 1346", "col": 0, "pages": [697, 709], "kind": "sections", "cut": True},   # cols 1346-1365
        {"slug": "vita_feb_09", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Februarius, die 9, col. 1366", "col": 0, "pages": [710, 723], "kind": "sections"},   # cols 1366-1374
        {"slug": "vita_feb_14", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Februarius, die 14, col. 1375", "col": 0, "pages": [724, 755], "kind": "sections"},   # cols 1375-1437
        {"slug": "vita_feb_16", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Februarius, die 16, col. 1438", "col": 0, "pages": [755, 762], "kind": "sections", "cut": True},   # cols 1438-1450
        {"slug": "vita_feb_18", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Februarius, die 18, col. 1451", "col": 0, "pages": [762, 767], "kind": "sections", "cut": True, "start": "Αʹ. Ποικίλαι μὲν τοῦ διαβόλου αἱ μηχαναὶ κατὰ"},   # cols 1451-1462
    ],
    115: [
        # PG 115: from the DCO column table (docs/dco) and the running heads (IA heads as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "vita_mar_12", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Martius, die 12, col. 10", "col": 0, "pages": [8, 18], "kind": "sections"},   # cols 10-30
        {"slug": "vita_mar_16_a", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Martius, die 16 (1), col. 31", "col": 0, "pages": [19, 24], "kind": "sections"},   # cols 31-42
        {"slug": "vita_mar_16_b", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Martius, die 16 (2), col. 43", "col": 0, "pages": [25, 42], "kind": "sections"},   # cols 43-77
        {"slug": "vita_apr_01", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Aprilis, die 1, col. 78", "col": 0, "pages": [42, 44], "kind": "sections", "cut": True},   # cols 78-82
        {"slug": "vita_apr_05_a", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Aprilis, die 5 (1), col. 83", "col": 0, "pages": [45, 46], "kind": "sections"},   # cols 83-86
        {"slug": "vita_apr_05_b", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Aprilis, die 5 (2), col. 87", "col": 0, "pages": [47, 48], "kind": "sections"},   # cols 87-90
        {"slug": "vita_apr_07", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Aprilis, die 7, col. 91", "col": 0, "pages": [49, 50], "kind": "sections"},   # cols 91-94
        {"slug": "vita_apr_10", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Aprilis, die 10, col. 95", "col": 0, "pages": [51, 56], "kind": "sections"},   # cols 95-105
        {"slug": "vita_apr_13", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Aprilis, die 13, col. 106", "col": 0, "pages": [56, 66], "kind": "sections", "cut": True},   # cols 106-126
        {"slug": "vita_apr_18", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Aprilis, die 18, col. 127", "col": 0, "pages": [67, 74], "kind": "sections"},   # cols 127-141
        {"slug": "vita_apr_23", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Aprilis, die 23, col. 142", "col": 0, "pages": [74, 84], "kind": "sections", "cut": True},   # cols 142-162
        {"slug": "vita_apr_25", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Aprilis, die 25, col. 163", "col": 0, "pages": [85, 88], "kind": "sections"},   # cols 163-170
        {"slug": "vita_apr_27", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Aprilis, die 27, col. 171", "col": 0, "pages": [89, 94], "kind": "sections"},   # cols 171-182
        {"slug": "vita_mai_01_a", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Maius, die 1 (1), col. 183", "col": 0, "pages": [95, 102], "kind": "sections"},   # cols 183-198
        {"slug": "vita_mai_01_b", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Maius, die 1 (2), col. 199", "col": 0, "pages": [103, 112], "kind": "sections"},   # cols 199-217
        {"slug": "vita_mai_08_a", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Maius, die 8 (1), col. 218", "col": 0, "pages": [112, 124], "kind": "sections", "cut": True},   # cols 218-241
        {"slug": "vita_mai_08_b", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Maius, die 8 (2), col. 242", "col": 0, "pages": [124, 132], "kind": "sections", "cut": True},   # cols 242-257
        {"slug": "vita_mai_14", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Maius, die 14, col. 258", "col": 0, "pages": [132, 136], "kind": "sections", "cut": True},   # cols 258-266
        {"slug": "vita_jun_27", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Junius, die 27, col. 267", "col": 0, "pages": [137, 157], "kind": "sections"},   # cols 267-308
        {"slug": "vita_jul_11", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Julius, die 11, col. 309", "col": 0, "pages": [158, 164], "kind": "sections"},   # cols 309-322
        {"slug": "vita_jul_17_a", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Julius, die 17 (1), col. 323", "col": 0, "pages": [165, 176], "kind": "sections"},   # cols 323-346
        {"slug": "vita_jul_17_b", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Julius, die 17 (2), col. 347", "col": 0, "pages": [177, 180], "kind": "sections"},   # cols 347-354
        {"slug": "vita_jul_18", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Julius, die 18, col. 355", "col": 0, "pages": [181, 188], "kind": "sections"},   # cols 355-370
        {"slug": "vita_jul_21", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Julius, die 21, col. 371", "col": 0, "pages": [189, 205], "kind": "sections"},   # cols 371-403
        {"slug": "vita_jul_22", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Julius, die 22, col. 404", "col": 0, "pages": [205, 216], "kind": "sections", "cut": True},   # cols 404-426
        {"slug": "vita_jul_27_a", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Julius, die 27 (1), col. 427", "col": 0, "pages": [217, 226], "kind": "sections"},   # cols 427-446
        {"slug": "vita_jul_27_b", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Julius, die 27 (2), col. 447", "col": 0, "pages": [227, 242], "kind": "sections"},   # cols 447-477
        {"slug": "vita_jul_29_a", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Julius, die 29 (1), col. 478", "col": 0, "pages": [242, 246], "kind": "sections", "cut": True},   # cols 478-486
        {"slug": "vita_jul_29_b", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Julius, die 29 (2), col. 487", "col": 0, "pages": [247, 264], "kind": "sections"},   # cols 487-497
        {"slug": "vita_aug_01", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Augustus, die 1, col. 498", "col": 0, "pages": [264, 272], "kind": "sections", "cut": True},   # cols 498-513
        {"slug": "vita_aug_12", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Augustus, die 12, col. 523", "col": 0, "pages": [277, 280], "kind": "sections"},   # cols 523-529
        {"slug": "vita_aug_15", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Augustus, die 15, col. 530", "col": 0, "pages": [282, 298], "kind": "sections"},   # cols 530-565
        {"slug": "vita_aug_17_a", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Augustus, die 17 (1), col. 566", "col": 0, "pages": [298, 302], "kind": "sections", "cut": True},   # cols 566-574
        {"slug": "vita_aug_17_b", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Augustus, die 17 (2), col. 575", "col": 0, "pages": [303, 312], "kind": "sections"},   # cols 575-594
        {"slug": "vita_aug_19", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis Augustus, die 19, col. 595", "col": 0, "pages": [313, 324], "kind": "sections"},   # cols 595-617
        {"slug": "vita_sep_05", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis September, die 5, col. 618", "col": 0, "pages": [324, 348], "kind": "sections", "cut": True},   # cols 618-633
        {"slug": "vita_sep_07", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis September, die 7, col. 634", "col": 0, "pages": [348, 350], "kind": "sections", "cut": True},   # cols 634-638
        {"slug": "vita_sep_09_a", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis September, die 9 (1), col. 639", "col": 0, "pages": [351, 358], "kind": "sections"},   # cols 639-653
        {"slug": "vita_sep_09_b", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis September, die 9 (2), col. 654", "col": 0, "pages": [358, 364], "kind": "sections", "cut": True},   # cols 654-665
        {"slug": "vita_sep_11", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis September, die 11, col. 666", "col": 0, "pages": [364, 378], "kind": "sections", "cut": True},   # cols 666-690
        {"slug": "vita_sep_12", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis September, die 12, col. 691", "col": 0, "pages": [379, 384], "kind": "sections"},   # cols 691-702
        {"slug": "vita_sep_15", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis September, die 15, col. 703", "col": 0, "pages": [385, 390], "kind": "sections"},   # cols 703-713
        {"slug": "vita_sep_16", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis September, die 16, col. 714", "col": 0, "pages": [390, 400], "kind": "sections", "cut": True},   # cols 714-733
        {"slug": "vita_sep_19", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis September, die 19, col. 734", "col": 0, "pages": [400, 408], "kind": "sections", "cut": True},   # cols 734-749
        {"slug": "vita_sep_21", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis September, die 21, col. 750", "col": 0, "pages": [408, 446], "kind": "sections", "cut": True},   # cols 750-821
        {"slug": "vita_sep_23", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis September, die 23, col. 822", "col": 0, "pages": [446, 458], "kind": "sections", "cut": True},   # cols 822-846
        {"slug": "vita_sep_24", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis September, die 24, col. 847", "col": 0, "pages": [459, 476], "kind": "sections"},   # cols 847-881
        {"slug": "vita_sep_27", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis September, die 27, col. 882", "col": 0, "pages": [476, 484], "kind": "sections", "cut": True},   # cols 882-898
        {"slug": "vita_sep_28", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis September, die 28, col. 899", "col": 0, "pages": [485, 494], "kind": "sections"},   # cols 899-918
        {"slug": "vita_sep_29", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis September, die 29, col. 919", "col": 0, "pages": [495, 506], "kind": "sections"},   # cols 919-942
        {"slug": "vita_sep_30", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis September, die 30, col. 943", "col": 0, "pages": [507, 536], "kind": "sections"},   # cols 943-997
        {"slug": "vita_oct_05", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis October, die 5, col. 998", "col": 0, "pages": [536, 540], "kind": "sections", "cut": True},   # cols 998-1005
        {"slug": "vita_oct_07", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis October, die 7, col. 1006", "col": 0, "pages": [540, 552], "kind": "sections", "cut": True},   # cols 1006-1030
        {"slug": "vita_oct_09", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis October, die 9, col. 1031", "col": 0, "pages": [553, 562], "kind": "sections"},   # cols 1031-1049
        {"slug": "vita_oct_10", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis October, die 10, col. 1050", "col": 0, "pages": [562, 570], "kind": "sections", "cut": True},   # cols 1050-1066
        {"slug": "vita_oct_11", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis October, die 11, col. 1067", "col": 0, "pages": [571, 592], "kind": "sections"},   # cols 1067-1109
        {"slug": "vita_oct_20_a", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis October, die 20 (1), col. 1110", "col": 0, "pages": [592, 602], "kind": "sections", "cut": True},   # cols 1110-1129
        {"slug": "vita_oct_20_b", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis October, die 20 (2), col. 1130", "col": 0, "pages": [602, 608], "kind": "sections", "cut": True},   # cols 1130-1141
        {"slug": "vita_oct_20_c", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis October, die 20 (3), col. 1142", "col": 0, "pages": [608, 616], "kind": "sections", "cut": True},   # cols 1142-1158
        {"slug": "vita_oct_20_d", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis October, die 20 (4), col. 1159", "col": 0, "pages": [617, 642], "kind": "sections"},   # cols 1159-1210
        {"slug": "vita_oct_22", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis October, die 22, col. 1211", "col": 0, "pages": [643, 662], "kind": "sections"},   # cols 1211-1249
        {"slug": "vita_oct_24", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis October, die 24, col. 1250", "col": 0, "pages": [662, 682], "kind": "sections", "cut": True},   # cols 1250-1289
        {"slug": "vita_oct_25", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis October, die 25, col. 1290", "col": 0, "pages": [682, 684], "kind": "sections", "cut": True},   # cols 1290-1293
        {"slug": "vita_oct_28", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis October, die 28, col. 1294", "col": 0, "pages": [685, 692], "kind": "sections"},   # cols 1294-1309
        {"slug": "vita_oct_30", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis October, die 30, col. 1310", "col": 0, "pages": [692, 696], "kind": "sections", "cut": True},   # cols 1310-1318
        {"slug": "vita_oct_31", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis October, die 31, col. 1319", "col": 0, "pages": [697, 700], "kind": "sections"},   # cols 1319-1326
    ],
    116: [
        # PG 116: from the DCO column table (docs/dco) and the running heads (IA heads as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "vita_nov_02", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis November, die 2, col. 9", "col": 0, "pages": [11, 23], "kind": "sections"},   # cols 9-34
        {"slug": "vita_nov_04", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis November, die 4, col. 35", "col": 0, "pages": [24, 52], "kind": "sections"},   # cols 35-92
        {"slug": "vita_nov_05", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis November, die 5, col. 93", "col": 0, "pages": [53, 60], "kind": "sections"},   # cols 93-108
        {"slug": "vita_nov_07", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis November, die 7, col. 109", "col": 0, "pages": [61, 65], "kind": "sections"},   # cols 109-118
        {"slug": "vita_nov_09", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis November, die 9, col. 119", "col": 0, "pages": [66, 69], "kind": "sections"},   # cols 119-126
        {"slug": "vita_nov_15", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis November, die 15, col. 127", "col": 0, "pages": [70, 87], "kind": "sections"},   # cols 127-162
        {"slug": "vita_nov_22", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis November, die 22, col. 163", "col": 0, "pages": [88, 95], "kind": "sections"},   # cols 163-178
        {"slug": "vita_nov_23_a", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis November, die 23 (1), col. 179", "col": 0, "pages": [96, 100], "kind": "sections"},   # cols 179-188
        {"slug": "vita_nov_23_b", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis November, die 23 (2), col. 189", "col": 0, "pages": [101, 140], "kind": "sections"},   # cols 189-268
        {"slug": "vita_nov_25_a", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis November, die 25 (1), col. 269", "col": 0, "pages": [141, 143], "kind": "sections"},   # cols 269-274
        {"slug": "vita_nov_25_b", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis November, die 25 (2), col. 275", "col": 0, "pages": [144, 156], "kind": "sections"},   # cols 275-300
        {"slug": "vita_dec_04", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis December, die 4, col. 301", "col": 0, "pages": [157, 164], "kind": "sections"},   # cols 301-316
        {"slug": "vita_dec_06", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis December, die 6, col. 317", "col": 0, "pages": [165, 182], "kind": "sections"},   # cols 317-356
        {"slug": "vita_dec_08", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis December, die 8, col. 357", "col": 0, "pages": [183, 187], "kind": "sections"},   # cols 357-366
        {"slug": "vita_dec_10", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis December, die 10, col. 367", "col": 0, "pages": [188, 212], "kind": "sections"},   # cols 367-416
        {"slug": "vita_dec_12", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis December, die 12, col. 417", "col": 0, "pages": [213, 237], "kind": "sections"},   # cols 417-466
        {"slug": "vita_dec_13", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis December, die 13, col. 467", "col": 0, "pages": [238, 255], "kind": "sections"},   # cols 467-506
        {"slug": "vita_dec_14", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis December, die 14, col. 507", "col": 0, "pages": [256, 283], "kind": "sections"},   # cols 507-558
        {"slug": "vita_dec_21", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis December, die 21, col. 559", "col": 0, "pages": [284, 286], "kind": "sections"},   # cols 559-564
        {"slug": "vita_dec_23", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis December, die 23, col. 565", "col": 0, "pages": [287, 290], "kind": "sections"},   # cols 565-572
        {"slug": "vita_dec_25_a", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis December, die 25 (1), col. 573", "col": 0, "pages": [291, 308], "kind": "sections"},   # cols 573-608
        {"slug": "vita_dec_25_b", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis December, die 25 (2), col. 609", "col": 0, "pages": [309, 330], "kind": "sections"},   # cols 609-652
        {"slug": "vita_dec_26_a", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis December, die 26 (1), col. 653", "col": 0, "pages": [331, 345], "kind": "sections"},   # cols 653-682
        {"slug": "vita_dec_27", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis December, die 27, col. 683", "col": 0, "pages": [346, 356], "kind": "sections"},   # cols 683-704
        {"slug": "vita_dec_29", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis December, die 29, col. 705", "col": 0, "pages": [357, 377], "kind": "sections"},   # cols 705-746
        {"slug": "vita_dec_30", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis December, die 30, col. 747", "col": 0, "pages": [378, 380], "kind": "sections"},   # cols 747-752
        {"slug": "vita_dec_31", "title": "Symeon Metaphrastes, Vitae sanctorum: mensis December, die 31, col. 753", "col": 0, "pages": [381, 400], "kind": "sections"},   # cols 753-792
        {"slug": "vita_jan_20", "title": "Symeon Metaphrastes, Vitae sanctorum (addenda): mensis Januarius, die 20, col. 793", "col": 0, "pages": [401, 412], "kind": "sections"},   # cols 793-816
        {"slug": "vita_feb_03", "title": "Symeon Metaphrastes, Vitae sanctorum (addenda): mensis Februarius, die 3, col. 817", "col": 0, "pages": [413, 419], "kind": "sections"},   # cols 817-830
        {"slug": "vita_apr_22", "title": "Symeon Metaphrastes, Vitae sanctorum (addenda): mensis Aprilis, die 22, col. 831", "col": 0, "pages": [420, 434], "kind": "sections"},   # cols 831-860
        {"slug": "vita_addenda_col861", "title": "Symeon Metaphrastes, Vitae sanctorum (addenda): die 4 (month not given in the DCO table), col. 861", "col": 0, "pages": [435, 445], "kind": "sections"},   # cols 861-882
        {"slug": "vita_jun_07", "title": "Symeon Metaphrastes, Vitae sanctorum (addenda): mensis Junius, die 7, col. 883", "col": 0, "pages": [446, 451], "kind": "sections"},   # cols 883-894
        {"slug": "vita_jun_19", "title": "Symeon Metaphrastes, Vitae sanctorum (addenda): mensis Junius, die 19, col. 895", "col": 0, "pages": [452, 457], "kind": "sections"},   # cols 895-906
        {"slug": "vita_oct_08", "title": "Symeon Metaphrastes, Vitae sanctorum (addenda): mensis October, die 8, col. 907", "col": 0, "pages": [458, 463], "kind": "sections"},   # cols 907-918
        {"slug": "vita_nov_08", "title": "Symeon Metaphrastes, Vitae sanctorum (addenda): mensis November, die 8, col. 919", "col": 0, "pages": [464, 481], "kind": "sections"},   # cols 919-954
        {"slug": "vita_nov_25_c", "title": "Symeon Metaphrastes, Vitae sanctorum (addenda): mensis November, die 25 (3), col. 955", "col": 0, "pages": [482, 488], "kind": "sections"},   # cols 955-968
        {"slug": "vita_dec_11", "title": "Symeon Metaphrastes, Vitae sanctorum (addenda): mensis December, die 11, col. 969", "col": 0, "pages": [489, 522], "kind": "sections"},   # cols 969-1036
        {"slug": "vita_dec_26_b", "title": "Symeon Metaphrastes, Vitae sanctorum (addenda): mensis December, die 26 (2), col. 1037", "col": 0, "pages": [523, 544], "kind": "sections"},   # cols 1037-1080
        {"slug": "passiones_demetrii", "title": "Passiones S. Demetrii I-III", "col": 0, "pages": [587, 601], "kind": "sections"},   # cols 1167-1202
        {"slug": "miracula_demetrii", "title": "Miracula S. Demetrii, libri I-III", "col": 0, "pages": [10628, 697], "kind": "sections"},   # cols 1203-1398
        {"slug": "analecta_demetrii", "title": "Analecta de S. Demetrio", "col": 0, "pages": [698, 710], "kind": "sections"},   # cols 1399-1424
    ],
    117: [
        # PG 117: from the DCO column table (docs/dco) and the running heads (IA heads as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "menologium_basilii_i", "title": "Menologium Graecorum Basilii imperatoris, pars I", "col": 0, "pages": [10, 93], "kind": "sections"},   # cols 19-185
        {"slug": "menologium_basilii_ii", "title": "Menologium Graecorum Basilii imperatoris, pars II", "col": 0, "pages": [94, 165], "kind": "sections"},   # cols 186-330
        {"slug": "menologium_basilii_iii", "title": "Menologium Graecorum Basilii imperatoris, pars III", "col": 0, "pages": [166, 309], "kind": "sections"},   # cols 331-613
        {"slug": "basilius_novellae", "title": "Basilius imperator, Novellae constitutiones", "col": 0, "pages": [309, 319], "kind": "sections", "cut": True},   # cols 614-634
        {"slug": "leo_diaconus_historiae", "title": "Leo Diaconus, Historiae libri X", "col": 0, "pages": [330, 463], "kind": "sections"},   # cols 655-925
        {"slug": "nicephorus_phocas_de_velitatione", "title": "Nicephorus II Phocas, De velitatione bellica", "col": 0, "pages": [464, 503], "kind": "sections"},   # cols 926-1006
        {"slug": "excerpta_ex_historiis_arabum", "title": "Excerpta ex historiis Arabum", "col": 0, "pages": [504, 513], "kind": "sections"},   # cols 1007-1025
        {"slug": "hippolytus_thebanus_fragmenta", "title": "Hippolytus Thebanus, Fragmenta ex Syntagmate chronologico", "col": 0, "pages": [514, 527], "kind": "sections"},   # cols 1027-1054
        {"slug": "georgides_gnomologium", "title": "Georgides monachus, Gnomologium", "col": 0, "pages": [529, 581], "kind": "sections"},   # cols 1058-1162
        {"slug": "ignatius_diaconus_versus", "title": "Ignatius diaconus, Drama de primi parentis lapsu; Carmen in Paulum discipulum; Iambi alphabetici", "col": 0, "pages": [582, 589], "kind": "sections"},   # cols 1163-1177
        {"slug": "nilus_versus_alphabetici", "title": "Nilus, Versus alphabetici", "col": 0, "pages": [589, 589], "kind": "sections", "cut": True},   # cols 1178-1178
        {"slug": "christophorus_exhortatio_ad_judaeos", "title": "Christophorus protoasecretis, Exhortatio ad Judaeos", "col": 0, "pages": [590, 591], "kind": "sections"},   # cols 1179-1181
        {"slug": "michael_hamartolus_epistola", "title": "Michael Hamartolus, Epistola ad Tyri episcopum", "col": 0, "pages": [593, 595], "kind": "sections"},   # cols 1182-1189
        {"slug": "anonymus_versus_animae_dolentis", "title": "Anonymus, Versus ex parte animae dolentis", "col": 0, "pages": [595, 597], "kind": "sections", "cut": True},   # cols 1190-1193
    ],
    118: [
        # PG 118: from the DCO column table (docs/dco) and the running heads (IA heads as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "prolegomena_in_acta_et_epistolas", "title": "Prolegomena: epigramma; argumenta in Acta apostolorum; hypothesis epistolarum (iambi)", "col": 0, "pages": [17, 26], "kind": "sections"},   # cols 23-42
        {"slug": "oecumenius_in_acta", "title": "Oecumenius (attributed), Commentaria in Acta apostolorum", "col": 0, "pages": [27, 158], "kind": "sections"},   # cols 43-306
        {"slug": "euthalius_de_paulo", "title": "Euthalius diaconus, Prologus; Peregrinatio et martyrium Pauli apostoli", "col": 0, "pages": [159, 163], "kind": "sections"},   # cols 307-317
        {"slug": "oecumenius_in_romanos", "title": "Oecumenius (attributed), Commentarius in Epistolam ad Romanos", "col": 0, "pages": [164, 327], "kind": "sections"},   # cols 318-634
        {"slug": "oecumenius_in_i_corinthios", "title": "Oecumenius (attributed), Commentarius in Epistolam I ad Corinthios", "col": 0, "pages": [328, 466], "kind": "sections"},   # cols 635-908
        {"slug": "oecumenius_in_ii_corinthios", "title": "Oecumenius (attributed), Commentarius in Epistolam II ad Corinthios", "col": 0, "pages": [467, 561], "kind": "sections"},   # cols 909-1089
        {"slug": "oecumenius_in_galatas", "title": "Oecumenius (attributed), Commentarius in Epistolam ad Galatas", "col": 0, "pages": [561, 601], "kind": "sections", "cut": True},   # cols 1090-1165
        {"slug": "oecumenius_in_ephesios", "title": "Oecumenius (attributed), Commentarius in Epistolam ad Ephesios", "col": 0, "pages": [601, 643], "kind": "sections", "cut": True},   # cols 1166-1254
        {"slug": "oecumenius_in_philippenses", "title": "Oecumenius (attributed), Commentarius in Epistolam ad Philippenses", "col": 0, "pages": [644, 679], "kind": "sections"},   # cols 1255-1326
    ],
    119: [
        # PG 119: from the DCO column table (docs/dco) and the running heads (IA heads as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "oecumenius_in_colossenses", "title": "Oecumenius (attributed), Commentarius in Epistolam ad Colossenses", "col": 0, "pages": [12, 36], "kind": "sections"},   # cols 9-57
        {"slug": "oecumenius_in_i_thessalonicenses", "title": "Oecumenius (attributed), Commentarius in Epistolam I ad Thessalonicenses", "col": 0, "pages": [36, 60], "kind": "sections", "cut": True},   # cols 58-105
        {"slug": "oecumenius_in_ii_thessalonicenses", "title": "Oecumenius (attributed), Commentarius in Epistolam II ad Thessalonicenses", "col": 0, "pages": [60, 74], "kind": "sections", "cut": True},   # cols 106-133
        {"slug": "oecumenius_in_i_timotheum", "title": "Oecumenius (attributed), Commentarius in Epistolam I ad Timotheum", "col": 0, "pages": [74, 106], "kind": "sections", "cut": True},   # cols 134-194
        {"slug": "oecumenius_in_ii_timotheum", "title": "Oecumenius (attributed), Commentarius in Epistolam II ad Timotheum", "col": 0, "pages": [107, 130], "kind": "sections"},   # cols 195-241
        {"slug": "oecumenius_in_titum", "title": "Oecumenius (attributed), Commentarius in Epistolam ad Titum", "col": 0, "pages": [130, 140], "kind": "sections", "cut": True},   # cols 242-261
        {"slug": "oecumenius_in_philemonem", "title": "Oecumenius (attributed), Commentarius in Epistolam ad Philemonem", "col": 0, "pages": [140, 146], "kind": "sections", "cut": True},   # cols 262-278
        {"slug": "oecumenius_in_hebraeos", "title": "Oecumenius (attributed), Commentarius in Epistolam ad Hebraeos", "col": 0, "pages": [147, 230], "kind": "sections"},   # cols 279-450
        {"slug": "oecumenius_in_jacobi", "title": "Oecumenius (attributed), Commentarius in Epistolam Jacobi", "col": 0, "pages": [231, 262], "kind": "sections"},   # cols 459-509
        {"slug": "oecumenius_in_i_petri", "title": "Oecumenius (attributed), Commentarius in Epistolam I Petri", "col": 0, "pages": [262, 296], "kind": "sections", "cut": True},   # cols 509-578
        {"slug": "oecumenius_in_ii_petri", "title": "Oecumenius (attributed), Commentarius in Epistolam II Petri", "col": 0, "pages": [296, 316], "kind": "sections", "cut": True},   # cols 578-617
        {"slug": "oecumenius_in_i_joannis", "title": "Oecumenius (attributed), Commentarius in Epistolam I Joannis", "col": 0, "pages": [316, 348], "kind": "sections", "cut": True},   # cols 618-682
        {"slug": "oecumenius_in_ii_joannis", "title": "Oecumenius (attributed), Commentarius in Epistolam II Joannis", "col": 0, "pages": [349, 356], "kind": "sections"},   # cols 683-697
        {"slug": "oecumenius_in_iii_joannis", "title": "Oecumenius (attributed), Commentarius in Epistolam III Joannis", "col": 0, "pages": [356, 358], "kind": "sections", "cut": True},   # cols 698-702
        {"slug": "oecumenius_in_judae", "title": "Oecumenius (attributed), Commentarius in Epistolam Judae", "col": 0, "pages": [359, 368], "kind": "sections"},   # cols 703-721
        {"slug": "synopsis_in_apocalypsin", "title": "Anonymus, Synopsis ex Oecumenio in Apocalypsin", "col": 0, "pages": [368, 370], "kind": "sections", "cut": True},   # cols 722-725
        {"slug": "sententiae_synodales_i", "title": "Sententiae synodales et sanctiones patriarchales, liber I (Joannes Chrysostomus to incerti patriarchae)", "col": 0, "pages": [370, 418], "kind": "sections", "cut": True},   # cols 726-821
        {"slug": "sententiae_synodales_ii", "title": "Sententiae synodales et sanctiones patriarchales, liber II (Nectarius to incerti patriarchae)", "col": 0, "pages": [418, 462], "kind": "sections", "cut": True},   # cols 822-909
        {"slug": "officia_ecclesiae_et_series_episcoporum", "title": "Officium et definitio patriarchae; Series episcoporum Byzantii; Officia majoris ecclesiae", "col": 0, "pages": [462, 470], "kind": "sections", "cut": True, "start": "Ἀπὸ τοῦ νομίμου βιβλίου· βασιλείου, Κωνσταν"},   # cols 910-925
        {"slug": "responsa_episcoporum", "title": "Responsa et sententiae episcoporum (Basilius Achridenus, Nicetas Heracleensis, Demetrius Chomatenus, Joannes Citri, Elias Cretensis, Nicephorus chartophylax, Nicetas Thessalonicensis, Joannes Zonaras)", "col": 0, "pages": [470, 530], "kind": "sections", "cut": True},   # cols 926-1030
        {"slug": "balsamon_responsa", "title": "Theodorus Balsamon, Responsa", "col": 0, "pages": [531, 572], "kind": "sections"},   # cols 1031-1097
        {"slug": "demetrius_syncellus", "title": "Demetrius Syncellus, De nuptiis", "col": 0, "pages": [572, 582], "kind": "sections", "cut": True},   # cols 1098-1118
        {"slug": "basilius_thessalonicensis", "title": "Basilius Thessalonicensis, Responsa", "col": 0, "pages": [583, 586], "kind": "sections"},   # cols 1119-1130
        {"slug": "mandata_metropolitanis", "title": "Mandata quae dantur metropolitanis, archiepiscopis et aliis, cum ordinantur", "col": 0, "pages": [587, 612], "kind": "sections"},   # cols 1131-1161
        {"slug": "balsamon_meditata", "title": "Theodorus Balsamon, Meditata sive responsa", "col": 0, "pages": [612, 644], "kind": "sections", "cut": True},   # cols 1162-1225
        {"slug": "matthaeus_monachus_de_matrimonio", "title": "Matthaeus monachus, Quaestiones et causae matrimoniales", "col": 0, "pages": [644, 680], "kind": "sections", "cut": True},   # cols 1226-1295
        {"slug": "michael_chumnus", "title": "Michael Chumnus nomophylax, De gradibus matrimonii", "col": 0, "pages": [680, 681], "kind": "sections", "cut": True, "start": "Ἡ συγγένεια, ὄνομά ἐστι κοινὸν καὶ καθολικόν."},   # cols 1296-1300
    ],
    120: [
        # PG 120: from the DCO column table (docs/dco) and the running heads (IA heads as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "vita_nili_junioris", "title": "Anonymus (Bartholomaeus Cryptoferratensis), Vita S. Nili Junioris", "col": 0, "pages": [13, 89], "kind": "sections"},   # cols 16-165
        {"slug": "theodorus_iconiensis_vita_cyrici_julittae", "title": "Theodorus Iconiensis, Vita SS. Cyrici et Julittae", "col": 0, "pages": [89, 93], "kind": "sections", "cut": True},   # cols 166-173
        {"slug": "leo_presbyter_prologi", "title": "Leo presbyter, Prologus ad passionem SS. Rufi et Respicii; Prologus ad vitam S. Joannis Chrysostomi", "col": 0, "pages": [93, 94], "kind": "sections", "cut": True},   # cols 174-176
        {"slug": "epiphanius_vita_deiparae", "title": "Epiphanius monachus, Sermo de vita B. Virginis Deiparae", "col": 0, "pages": [99, 113], "kind": "sections"},   # cols 186-214
        {"slug": "epiphanius_vita_andreae", "title": "Epiphanius monachus, Sermo de vita S. Andreae", "col": 0, "pages": [114, 135], "kind": "sections"},   # cols 215-258
        {"slug": "epiphanius_enarratio_syriae", "title": "Epiphanius monachus, Enarratio Syriae", "col": 0, "pages": [136, 143], "kind": "sections"},   # cols 259-273
        {"slug": "de_religione_christiana", "title": "De religione Christiana libellus", "col": 0, "pages": [143, 149], "kind": "sections", "cut": True},   # cols 274-285
        {"slug": "alexius_constitutiones_synodales", "title": "Alexius patriarcha, Constitutiones synodales", "col": 0, "pages": [149, 149], "kind": "sections", "cut": True},   # cols 286-286
        {"slug": "symeon_novus_theologus_orationes", "title": "Symeon Novus Theologus, Orationes XXXIII", "col": 0, "pages": [167, 258], "kind": "sections"},   # cols 321-506
        {"slug": "symeon_novus_theologus_divini_amores", "title": "Symeon Novus Theologus, Liber divinorum amorum", "col": 0, "pages": [259, 306], "kind": "sections"},   # cols 507-602
        {"slug": "symeon_novus_theologus_capita", "title": "Symeon Novus Theologus, Capita practica et theologica", "col": 0, "pages": [307, 349], "kind": "sections"},   # cols 603-680
        {"slug": "symeon_de_alterationibus", "title": "Symeon Novus Theologus, De alterationibus animae et corporis", "col": 0, "pages": [350, 355], "kind": "sections"},   # cols 681-692
        {"slug": "symeon_de_fide", "title": "Symeon Novus Theologus, De fide", "col": 0, "pages": [356, 360], "kind": "sections"},   # cols 693-701
        {"slug": "symeon_de_tribus_modis_orationis", "title": "Symeon Novus Theologus, De tribus modis orationis", "col": 0, "pages": [360, 364], "kind": "sections", "cut": True},   # cols 702-709
        {"slug": "nicetas_nicaenus_de_schismate", "title": "Nicetas chartophylax Nicaenus, De schismate Graecorum", "col": 0, "pages": [366, 368], "kind": "sections", "cut": True},   # cols 714-718
        {"slug": "cerularius_homilia_de_imaginibus", "title": "Michael Cerularius, Homilia in festo restitutionis imaginum", "col": 0, "pages": [371, 376], "kind": "sections"},   # cols 723-734
        {"slug": "cerularius_edicta", "title": "Michael Cerularius, Edictum synodale; alia edicta; Decretum de sacerdotis uxore", "col": 0, "pages": [377, 384], "kind": "sections"},   # cols 735-750
        {"slug": "cerularius_epistolae", "title": "Michael Cerularius, Epistolae V", "col": 0, "pages": [385, 418], "kind": "sections"},   # cols 751-818
        {"slug": "samonas_de_sacramento_altaris", "title": "Samonas Gazensis, De sacramento altaris", "col": 0, "pages": [420, 425], "kind": "sections"},   # cols 822-832
        {"slug": "leo_achridanus_epistola", "title": "Leo Achridanus, Epistola ad Joannem Tranensem", "col": 0, "pages": [426, 430], "kind": "sections"},   # cols 833-842
        {"slug": "nicetas_pectoratus_centuriae", "title": "Nicetas Pectoratus (Stethatos), Centuriae III (practica, physica, gnostica)", "col": 0, "pages": [435, 516], "kind": "sections"},   # cols 851-1009
        {"slug": "nicetas_de_salutatione_manuali", "title": "Nicetas Pectoratus, De salutatione manuali", "col": 0, "pages": [516, 517], "kind": "sections", "cut": True},   # cols 1010-1011
        {"slug": "nicetas_contra_latinos", "title": "Nicetas Pectoratus, Libellus contra Latinos", "col": 0, "pages": [517, 521], "kind": "sections", "cut": True},   # cols 1012-1020
        {"slug": "mauropus_vita_dorothei", "title": "Joannes Mauropus (Euchaitensis), Vita S. Dorothei Junioris", "col": 0, "pages": [535, 545], "kind": "sections"},   # cols 1051-1074
        {"slug": "mauropus_in_dormitionem", "title": "Joannes Mauropus (Euchaitensis), Sermo in SS. Deiparae dormitionem", "col": 0, "pages": [546, 565], "kind": "sections"},   # cols 1075-1113
        {"slug": "mauropus_versus_in_festa", "title": "Joannes Mauropus (Euchaitensis), Versus iambici in festorum tabulas", "col": 0, "pages": [568, 607], "kind": "sections"},   # cols 1119-1198
        {"slug": "mauropus_epigrammata", "title": "Joannes Mauropus (Euchaitensis), Epigrammata quinque", "col": 0, "pages": [608, 609], "kind": "sections"},   # cols 1199-1201
        {"slug": "xiphilinus_orationes", "title": "Joannes Xiphilinus patriarcha, Orationes VII", "col": 0, "pages": [609, 653], "kind": "sections", "cut": True},   # cols 1202-1290
        {"slug": "joannes_diaconus_de_oeconomia", "title": "Joannes diaconus Constantinopolitanus, De Dei circa hominem oeconomia", "col": 0, "pages": [655, 656], "kind": "sections"},   # cols 1294-1296
    ],
    121: [
        # PG 121: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "cedrenus_compendium_historiarum_i", "title": "Georgius Cedrenus, Compendium historiarum (pars I)", "col": 0, "pages": [17, 602], "kind": "sections"},   # cols 23-1166
    ],
    122: [
        # PG 122: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "cedrenus_compendium_historiarum_ii", "title": "Georgius Cedrenus, Compendium historiarum (continuatio)", "col": 0, "pages": [10, 191], "kind": "sections"},   # cols 9-366
        {"slug": "scylitzes_excerpta", "title": "Joannes Scylitzes, Excerpta ex Breviario historico", "col": 0, "pages": [192, 247], "kind": "sections"},   # cols 367-477
        {"slug": "psellus_opera_theologica", "title": "Michael Psellus, Opera theologica", "col": 0, "pages": [274, 347], "kind": "sections"},   # cols 538-686
        {"slug": "psellus_de_omnifaria_doctrina", "title": "Michael Psellus, De omnifaria doctrina", "col": 0, "pages": [348, 396], "kind": "sections"},   # cols 687-782
        {"slug": "psellus_solutiones_quaestionum_naturalium", "title": "Michael Psellus, Quaestionum naturalium solutiones", "col": 0, "pages": [397, 410], "kind": "sections"},   # cols 783-810
        {"slug": "psellus_versus_de_dogmate", "title": "Michael Psellus, Versus de dogmate", "col": 0, "pages": [411, 414], "kind": "sections"},   # cols 811-817
        {"slug": "psellus_de_operatione_daemonum", "title": "Michael Psellus, Dialogus de operatione daemonum", "col": 0, "pages": [414, 442], "kind": "sections", "cut": True},   # cols 818-874
        {"slug": "psellus_graecorum_opiniones_de_daemonibus", "title": "Michael Psellus, Graecorum opiniones de daemonibus", "col": 0, "pages": [443, 448], "kind": "sections"},   # cols 875-886
        {"slug": "psellus_de_lapidum_virtutibus", "title": "Michael Psellus, De lapidum virtutibus", "col": 0, "pages": [449, 454], "kind": "sections"},   # cols 887-898
        {"slug": "psellus_epigramma_characteres_hierarchae", "title": "Michael Psellus, Epigramma in Gregorium Nazianzenum; Characteres Gregorii, Basilii, Chrysostomi, Gregorii Nysseni; In tres hierarchas", "col": 0, "pages": [457, 462], "kind": "sections"},   # cols 899-909
        {"slug": "psellus_encomium_metaphrastae_collapsio_mors", "title": "Michael Psellus, Encomium et officium Symeonis Metaphrastae; In collapsionem templi S. Sophiae; De mortis determinatione", "col": 0, "pages": [463, 466], "kind": "sections"},   # cols 910-918
        {"slug": "psellus_oblatio_nomocanonis", "title": "Michael Psellus, Oblatio nomocanonis ad Michaelem Ducam", "col": 0, "pages": [467, 469], "kind": "sections"},   # cols 919-923
        {"slug": "psellus_synopsis_legum", "title": "Michael Psellus, Synopsis legum versibus iambicis", "col": 0, "pages": [469, 492], "kind": "sections", "cut": True},   # cols 924-973
        {"slug": "psellus_de_nominibus_actionum_et_legum", "title": "Michael Psellus, De nominibus actionum; De nominibus legum", "col": 0, "pages": [509, 520], "kind": "sections"},   # cols 1007-1029
        {"slug": "psellus_de_anima_opiniones", "title": "Michael Psellus, De anima celebres opiniones", "col": 0, "pages": [520, 542], "kind": "sections", "cut": True},   # cols 1030-1074
        {"slug": "psellus_quod_animae_motus", "title": "Michael Psellus, Quod animae motus caelestibus motibus similes sint", "col": 0, "pages": [543, 544], "kind": "sections"},   # cols 1075-1077
        {"slug": "psellus_in_psychogoniam_platonicam", "title": "Michael Psellus, Commentarius in Psychogoniam Platonicam", "col": 0, "pages": [544, 562], "kind": "sections", "cut": True},   # cols 1078-1114
        {"slug": "psellus_in_oracula_chaldaica", "title": "Michael Psellus, Expositio in oracula Chaldaica; Expositio brevis dogmatum Chaldaicorum", "col": 0, "pages": [563, 582], "kind": "sections"},   # cols 1115-1153
        {"slug": "psellus_in_pimandrum", "title": "Michael Psellus, In Mercurii Trismegisti Pimandrum", "col": 0, "pages": [582, 582], "kind": "sections", "cut": True},   # cols 1154-1154
        {"slug": "psellus_de_locis_atticis_in_equum", "title": "Michael Psellus, De locis et nominibus Atticis; In equum aereum in Hippodromo", "col": 0, "pages": [583, 586], "kind": "sections"},   # cols 1155-1161
        {"slug": "psellus_epistolae_fragmenta", "title": "Michael Psellus, Epistolae XII; Fragmenta", "col": 0, "pages": [586, 598], "kind": "sections", "cut": True},   # cols 1162-1186
        {"slug": "anonymus_de_antiquitatibus_cp", "title": "Anonymus, De antiquitatibus Constantinopolitanis libri IV", "col": 0, "pages": [599, 659], "kind": "sections"},   # cols 1187-1312
        {"slug": "testamentum_salomonis", "title": "Testamentum Salomonis", "col": 0, "pages": [660, 682], "kind": "sections"},   # cols 1313-1357
    ],
    123: [
        # PG 123: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "sophronius_de_matthaeo", "title": "Sophronius, De Matthaeo evangelista", "col": 0, "pages": [79, 81], "kind": "sections"},   # cols 139-144
        {"slug": "theophylactus_in_matthaeum", "title": "Theophylactus Bulgariae, Enarratio in Evangelium Matthaei", "col": 0, "pages": [82, 262], "kind": "sections"},   # cols 145-486
        {"slug": "theophylactus_in_marcum", "title": "Theophylactus Bulgariae, Enarratio in Evangelium Marci (with Vitae Marci)", "col": 0, "pages": [263, 362], "kind": "sections"},   # cols 487-682
        {"slug": "theophylactus_in_lucam", "title": "Theophylactus Bulgariae, Enarratio in Evangelium Lucae (with Vitae Lucae)", "col": 0, "pages": [363, 606], "kind": "sections"},   # cols 683-1126
        {"slug": "theophylactus_in_joannem_i", "title": "Theophylactus Bulgariae, Enarratio in Evangelium Joannis, capp. I-VII (with Vitae Joannis)", "col": 0, "pages": [607, 719], "kind": "sections"},   # cols 1127-1348
    ],
    124: [
        # PG 124: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "theophylactus_in_joannem_ii", "title": "Theophylactus Bulgariae, Enarratio in Evangelium Joannis, capp. VIII-XXI", "col": 0, "pages": [12, 190], "kind": "sections"},   # cols 9-318
        {"slug": "theophylactus_in_romanos", "title": "Theophylactus Bulgariae, Commentarius in Epistolam ad Romanos", "col": 0, "pages": [199, 324], "kind": "sections"},   # cols 335-562
        {"slug": "theophylactus_in_i_corinthios", "title": "Theophylactus Bulgariae, Commentarius in Epistolam I ad Corinthios", "col": 0, "pages": [325, 442], "kind": "sections"},   # cols 563-794
        {"slug": "theophylactus_in_ii_corinthios", "title": "Theophylactus Bulgariae, Commentarius in Epistolam II ad Corinthios", "col": 0, "pages": [443, 522], "kind": "sections"},   # cols 795-953
        {"slug": "theophylactus_in_galatas", "title": "Theophylactus Bulgariae, Commentarius in Epistolam ad Galatas", "col": 0, "pages": [522, 560], "kind": "sections", "cut": True},   # cols 954-1030
        {"slug": "theophylactus_in_ephesios", "title": "Theophylactus Bulgariae, Commentarius in Epistolam ad Ephesios", "col": 0, "pages": [561, 614], "kind": "sections"},   # cols 1031-1138
        {"slug": "theophylactus_in_philippenses", "title": "Theophylactus Bulgariae, Commentarius in Epistolam ad Philippenses", "col": 0, "pages": [615, 648], "kind": "sections"},   # cols 1139-1205
        {"slug": "theophylactus_in_colossenses", "title": "Theophylactus Bulgariae, Commentarius in Epistolam ad Colossenses", "col": 0, "pages": [648, 684], "kind": "sections", "cut": True},   # cols 1206-1278
        {"slug": "theophylactus_in_i_thessalonicenses", "title": "Theophylactus Bulgariae, Commentarius in Epistolam I ad Thessalonicenses", "col": 0, "pages": [685, 708], "kind": "sections"},   # cols 1279-1326
        {"slug": "theophylactus_in_ii_thessalonicenses", "title": "Theophylactus Bulgariae, Commentarius in Epistolam II ad Thessalonicenses", "col": 0, "pages": [709, 724], "kind": "sections"},   # cols 1327-1358
    ],
    125: [
        # PG 125: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "theophylactus_in_i_timotheum", "title": "Theophylactus Bulgariae, Expositio in Epistolam I ad Timotheum", "col": 0, "pages": [9, 61], "kind": "sections"},   # cols 9-89
        {"slug": "theophylactus_in_ii_timotheum", "title": "Theophylactus Bulgariae, Expositio in Epistolam II ad Timotheum", "col": 0, "pages": [61, 87], "kind": "sections", "cut": True},   # cols 90-141
        {"slug": "theophylactus_in_titum", "title": "Theophylactus Bulgariae, Expositio in Epistolam ad Titum", "col": 0, "pages": [87, 101], "kind": "sections", "cut": True},   # cols 142-170
        {"slug": "theophylactus_in_philemonem", "title": "Theophylactus Bulgariae, Expositio in Epistolam ad Philemonem", "col": 0, "pages": [102, 109], "kind": "sections"},   # cols 171-185
        {"slug": "theophylactus_in_hebraeos", "title": "Theophylactus Bulgariae, Expositio in Epistolam ad Hebraeos", "col": 0, "pages": [109, 221], "kind": "sections", "cut": True},   # cols 186-405
        {"slug": "theophylactus_in_acta", "title": "Theophylactus Bulgariae, Expositio in Acta apostolorum (with argumentum)", "col": 0, "pages": [260, 446], "kind": "sections"},   # cols 483-848
        {"slug": "theophylactus_in_acta_textus_vaticanus", "title": "Theophylactus Bulgariae, Expositio in Acta, textus alter ex codice Vaticano", "col": 0, "pages": [447, 557], "kind": "sections"},   # cols 849-1061
        {"slug": "theophylactus_in_acta_textus_florentinus", "title": "Theophylactus Bulgariae, Expositio in Acta, textus tertius ex codice Florentino", "col": 0, "pages": [557, 591], "kind": "sections", "cut": True},   # cols 1062-1130
        {"slug": "theophylactus_in_jacobi", "title": "Theophylactus Bulgariae, Expositio in Epistolam Jacobi (with argumentum)", "col": 0, "pages": [592, 625], "kind": "sections"},   # cols 1131-1189
        {"slug": "theophylactus_in_i_petri", "title": "Theophylactus Bulgariae, Expositio in Epistolam I Petri (with argumentum)", "col": 0, "pages": [625, 669], "kind": "sections", "cut": True},   # cols 1190-1253
        {"slug": "theophylactus_in_ii_petri", "title": "Theophylactus Bulgariae, Expositio in Epistolam II Petri (with argumentum)", "col": 0, "pages": [669, 685], "kind": "sections", "cut": True},   # cols 1254-1286
    ],
    126: [
        # PG 126: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "theophylactus_in_i_joannis", "title": "Theophylactus Bulgariae, Expositio in Epistolam I Joannis", "col": 0, "pages": [12, 40], "kind": "sections"},   # cols 9-66
        {"slug": "theophylactus_in_ii_joannis", "title": "Theophylactus Bulgariae, Expositio in Epistolam II Joannis", "col": 0, "pages": [41, 46], "kind": "sections"},   # cols 67-78
        {"slug": "theophylactus_in_iii_joannis", "title": "Theophylactus Bulgariae, Expositio in Epistolam III Joannis", "col": 0, "pages": [47, 49], "kind": "sections"},   # cols 79-84
        {"slug": "theophylactus_in_judae", "title": "Theophylactus Bulgariae, Expositio in Epistolam Judae", "col": 0, "pages": [50, 60], "kind": "sections"},   # cols 85-105
        {"slug": "theophylactus_oratio_in_crucem", "title": "Theophylactus Bulgariae, Oratio in adorationem venerandae Crucis", "col": 0, "pages": [60, 72], "kind": "sections", "cut": True},   # cols 106-129
        {"slug": "theophylactus_in_praesentationem", "title": "Theophylactus Bulgariae, Oratio in Praesentationem B. Mariae", "col": 0, "pages": [72, 82], "kind": "sections", "cut": True},   # cols 130-150
        {"slug": "theophylactus_martyrium_xv_martyrum", "title": "Theophylactus Bulgariae, Historia martyrii XV martyrum", "col": 0, "pages": [83, 118], "kind": "sections"},   # cols 151-221
        {"slug": "theophylactus_de_latinis", "title": "Theophylactus Bulgariae, Liber de iis quorum Latini incusantur", "col": 0, "pages": [118, 134], "kind": "sections", "cut": True},   # cols 222-253
        {"slug": "theophylactus_institutio_regia", "title": "Theophylactus Bulgariae, Institutio regia", "col": 0, "pages": [134, 150], "kind": "sections", "cut": True},   # cols 254-286
        {"slug": "theophylactus_oratio_in_alexium", "title": "Theophylactus Bulgariae, Oratio in Alexium Comnenum (with testimonium Annae Comnenae)", "col": 0, "pages": [151, 160], "kind": "sections"},   # cols 287-306
        {"slug": "theophylactus_epistolae_vaticanae", "title": "Theophylactus Bulgariae, Epistolae XX ex codice Vaticano", "col": 0, "pages": [161, 186], "kind": "sections"},   # cols 307-357
        {"slug": "theophylactus_epistolae_meursii", "title": "Theophylactus Bulgariae, Epistolae LXXV ex Joanne Meursio", "col": 0, "pages": [186, 256], "kind": "sections", "cut": True},   # cols 358-501
        {"slug": "theophylactus_epistolae_lamii", "title": "Theophylactus Bulgariae, Epistolae XXXV a J. Lamio editae", "col": 0, "pages": [256, 284], "kind": "sections", "cut": True},   # cols 502-558
        {"slug": "theophylactus_prooemium_in_prophetas", "title": "Theophylactus Bulgariae, Prooemium expositionis sanctorum prophetarum", "col": 0, "pages": [288, 292], "kind": "sections"},   # cols 566-574
        {"slug": "theophylactus_in_oseam", "title": "Theophylactus Bulgariae, Expositio in Oseam", "col": 0, "pages": [293, 414], "kind": "sections"},   # cols 575-818
        {"slug": "theophylactus_in_habacuc", "title": "Theophylactus Bulgariae, Expositio in Habacuc", "col": 0, "pages": [415, 458], "kind": "sections"},   # cols 819-905
        {"slug": "theophylactus_in_jonam", "title": "Theophylactus Bulgariae, Expositio in Jonam", "col": 0, "pages": [458, 490], "kind": "sections", "cut": True},   # cols 906-969
        {"slug": "theophylactus_in_nahum", "title": "Theophylactus Bulgariae, Expositio in Nahum", "col": 0, "pages": [490, 530], "kind": "sections", "cut": True},   # cols 970-1049
        {"slug": "theophylactus_in_michaeam", "title": "Theophylactus Bulgariae, Expositio in Michaeam", "col": 0, "pages": [530, 598], "kind": "sections", "cut": True},   # cols 1050-1190
        {"slug": "theophylactus_vita_clementis", "title": "Theophylactus Bulgariae, Vita S. Clementis Bulgariae archiepiscopi", "col": 0, "pages": [600, 634], "kind": "sections"},   # cols 1194-1238
    ],
    127: [
        # PG 127: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "bryennius_historiae", "title": "Nicephorus Bryennius, Historiarum libri IV", "col": 0, "pages": [14, 111], "kind": "sections"},   # cols 19-214
        {"slug": "manasses_compendium_chronicum", "title": "Constantinus Manasses, Compendium chronicum", "col": 0, "pages": [114, 241], "kind": "sections"},   # cols 219-470
        {"slug": "nicolaus_iii_decreta_synodalia", "title": "Nicolaus III patriarcha CP, Decreta synodalia; De praestatione canonum", "col": 0, "pages": [243, 243], "kind": "sections"},   # cols 473-473
        {"slug": "lucas_vita_bartholomaei", "title": "Lucas abbas Cryptoferratensis, Vita S. Bartholomaei Junioris", "col": 0, "pages": [244, 258], "kind": "sections"},   # cols 475-504
        {"slug": "lucas_laudatio_bartholomaei", "title": "Lucas abbas Cryptoferratensis, Laudatio S. Bartholomaei", "col": 0, "pages": [259, 261], "kind": "sections"},   # cols 505-510
        {"slug": "nicon_raithensis", "title": "Nicon Raithensis, Prologus; De jejunio Deiparae", "col": 0, "pages": [263, 265], "kind": "sections"},   # cols 514-517
        {"slug": "anastasius_caesariensis", "title": "Anastasius Caesariensis, Adversus Armenorum religionem; De jejunio Deiparae", "col": 0, "pages": [265, 271], "kind": "sections", "cut": True},   # cols 518-530
        {"slug": "jacobus_coccinobaphus_orationes", "title": "Jacobus monachus Coccinobaphi, Orationes in SS. Deiparam", "col": 0, "pages": [278, 357], "kind": "sections"},   # cols 543-701
        {"slug": "philippus_solitarius_dioptra", "title": "Philippus Solitarius, Dioptra", "col": 0, "pages": [358, 457], "kind": "sections"},   # cols 703-902
        {"slug": "job_monachus", "title": "Job monachus", "col": 0, "pages": [458, 460], "kind": "sections"},   # cols 903-908
        {"slug": "petrus_chrysolanus_de_spiritu_sancto", "title": "Petrus Chrysolanus, Oratio de Spiritu Sancto", "col": 0, "pages": [462, 466], "kind": "sections"},   # cols 912-920
        {"slug": "alexius_novellae", "title": "Alexius I Comnenus, Novellae constitutiones de rebus ecclesiasticis", "col": 0, "pages": [467, 499], "kind": "sections"},   # cols 921-985
        {"slug": "irene_typicum", "title": "Irene Augusta, Typicum (regula monasterii Kecharitomenes)", "col": 0, "pages": [499, 583], "kind": "sections", "cut": True},   # cols 986-1126
        {"slug": "elias_ecdicus_anthologium", "title": "Elias Ecdicus, Anthologium gnomicum; Sententiae gnosticae", "col": 0, "pages": [585, 608], "kind": "sections"},   # cols 1130-1176
        {"slug": "nicetas_in_gregorium_nazianzenum", "title": "Nicetas Serronius, Expositio in orationes S. Gregorii Nazianzeni (XXXVIII-XLIV)", "col": 0, "pages": [609, 762], "kind": "sections"},   # cols 1177-1480
        {"slug": "botaniates_aurea_bulla", "title": "Nicephorus Botaniates, Aurea bulla", "col": 0, "pages": [763, 763], "kind": "sections"},   # cols 1481-1482
        {"slug": "nicetas_seidus_de_paschate", "title": "Nicetas Seidus, De Paschate", "col": 0, "pages": [765, 765], "kind": "sections"},   # cols 1486-1486
    ],
    128: [
        # PG 128: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "euthymius_in_psalterium", "title": "Euthymius Zigabenus, Commentarius in Psalterium", "col": 0, "pages": [25, 699], "kind": "sections"},   # cols 42-1326
    ],
    129: [
        # PG 129: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "euthymius_in_matthaeum", "title": "Euthymius Zigabenus, Expositio in Matthaeum", "col": 0, "pages": [71, 412], "kind": "sections"},   # cols 107-764
        {"slug": "euthymius_in_marcum", "title": "Euthymius Zigabenus, Expositio in Marcum", "col": 0, "pages": [413, 457], "kind": "sections"},   # cols 765-852
        {"slug": "euthymius_in_lucam", "title": "Euthymius Zigabenus, Expositio in Lucam", "col": 0, "pages": [458, 573], "kind": "sections"},   # cols 853-1101
        {"slug": "anonymus_in_duas_odas_lucae", "title": "Anonymus, Interpretatio duarum odarum Evangelii Lucae", "col": 0, "pages": [573, 574], "kind": "sections", "cut": True},   # cols 1102-1104
        {"slug": "euthymius_in_joannem", "title": "Euthymius Zigabenus, Expositio in Joannem", "col": 0, "pages": [575, 757], "kind": "sections"},   # cols 1105-1502
    ],
    130: [
        # PG 130: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "euthymius_panoplia_dogmatica", "title": "Euthymius Zigabenus, Panoplia dogmatica (with prologus ad Alexium Comnenum)", "col": 0, "pages": [17, 718], "kind": "sections"},   # cols 19-1358
        {"slug": "euthymius_panoplia_appendix", "title": "Euthymius Zigabenus, Panoplia dogmatica, appendix", "col": 0, "pages": [719, 720], "kind": "sections"},   # cols 1359-1362
    ],
    131: [
        # PG 131: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "euthymius_expositio_symboli", "title": "Euthymius Zigabenus, Expositio symboli", "col": 0, "pages": [11, 15], "kind": "sections"},   # cols 9-18
        {"slug": "euthymius_disputatio_de_fide", "title": "Euthymius Zigabenus, Disputatio de fide cum philosopho Saraceno; Dialogus de fide Christianorum", "col": 0, "pages": [16, 25], "kind": "sections"},   # cols 19-38
        {"slug": "euthymius_confutatio_massalianorum", "title": "Euthymius Zigabenus, Confutatio Massalianorum (Bogomilorum)", "col": 0, "pages": [26, 30], "kind": "sections"},   # cols 39-49
        {"slug": "euthymius_adversus_phundagiatas", "title": "Euthymius Zigabenus, Adversus Phundagiatas sive Bogomilos", "col": 0, "pages": [30, 35], "kind": "sections", "cut": True, "start": "Καθὼς ἐξ αὐτῶν τῶν διδασκάλων ὁποκριθεὶς μαθη"},   # cols 50-58
        {"slug": "anna_comnena_alexias", "title": "Anna Comnena, Alexias libri XV", "col": 0, "pages": [46, 623], "kind": "sections"},   # cols 79-1210
    ],
    132: [
        # PG 132: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "theophanes_cerameus_homiliae", "title": "Theophanes Cerameus, Homiliae in Evangelia dominicalia et festa totius anni", "col": 0, "pages": [95, 588], "kind": "sections"},   # cols 135-1078
        {"slug": "nilus_doxapatrius_de_thronis", "title": "Nilus Doxapatrius, De thronis patriarchalibus", "col": 0, "pages": [591, 606], "kind": "sections"},   # cols 1083-1114
        {"slug": "joannes_antiochenus_de_monasteriis", "title": "Joannes Antiochenus, De monasteriis laicis non tradendis", "col": 0, "pages": [608, 624], "kind": "sections"},   # cols 1118-1149
        {"slug": "joannes_comnenus_novellae", "title": "Joannes Comnenus imperator, Novellae constitutiones", "col": 0, "pages": [624, 626], "kind": "sections", "cut": True},   # cols 1150-1153
        {"slug": "isaac_armenius_orationes", "title": "Isaac Magnae Armeniae catholicus, Orationes II adversus Armenios", "col": 0, "pages": [627, 668], "kind": "sections"},   # cols 1155-1257
        {"slug": "isaac_armenius_de_rebus_armeniae", "title": "Narratio de rebus Armeniae", "col": 0, "pages": [668, 682], "kind": "sections", "cut": True, "start": "λιήγησις ἀπὸ τοῦ ἁγίου Γρηγορίου μέχρι τοῦ"},   # cols 1258-1266
    ],
    133: [
        # PG 133: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "arsenius_epitome_canonum", "title": "Arsenius monachus, Epitome canonum", "col": 0, "pages": [10, 35], "kind": "sections"},   # cols 9-60
        {"slug": "aristenus_synopsis_canonum", "title": "Lucas Chrysoberges, Decreta synodalia; Alexius Aristenus, Synopsis canonum", "col": 0, "pages": [36, 61], "kind": "sections"},   # cols 61-112
        {"slug": "theorianus_disputationes", "title": "Theorianus, Disputationes II cum Armeniorum catholico; Epistola de jejunio Sabbati", "col": 0, "pages": [67, 156], "kind": "sections"},   # cols 119-298
        {"slug": "cinnamus_historiae", "title": "Joannes Cinnamus, Historiarum libri VII", "col": 0, "pages": [162, 350], "kind": "sections"},   # cols 309-678
        {"slug": "manuel_comnenus_novellae", "title": "Manuel Comnenus imperator, Novellae constitutiones; Alexius Comnenus, Novella constitutio", "col": 0, "pages": [367, 412], "kind": "sections"},   # cols 707-790
        {"slug": "scriptores_de_locis_sanctis", "title": "Scriptores quinque de locis sanctis (ed. L. Allatius)", "col": 0, "pages": [483, 520], "kind": "sections"},   # cols 927-1002
        {"slug": "theodorus_prodromus_opera", "title": "Theodorus Prodromus, Opera (carmina et scripta varia)", "col": 0, "pages": [521, 631], "kind": "sections"},   # cols 1003-1220
        {"slug": "theodorus_prodromus_scripta_miscellanea", "title": "Theodorus Prodromus, Scripta miscellanea", "col": 0, "pages": [632, 733], "kind": "sections"},   # cols 1221-1424
    ],
    134: [
        # PG 134: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "zonaras_annales_i_xv", "title": "Joannes Zonaras, Annales, libri I-XV (with praefatio)", "col": 0, "pages": [25, 746], "kind": "sections"},   # cols 39-1414
    ],
    135: [
        # PG 135: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "zonaras_annales_xvi_xviii", "title": "Joannes Zonaras, Annales, libri XVI-XVIII", "col": 0, "pages": [10, 178], "kind": "sections"},   # cols 9-326
        {"slug": "zonaras_epitome_annorum", "title": "Joannes Zonaras, Epitome annorum ab Adam usque ad initium regni Alexii Comneni", "col": 0, "pages": [179, 181], "kind": "sections"},   # cols 327-332
        {"slug": "zonaras_argumenta", "title": "Joannes Zonaras, Argumenta rerum in Annalibus", "col": 0, "pages": [182, 208], "kind": "sections"},   # cols 333-386
        {"slug": "zonaras_canon_et_expositio", "title": "Joannes Zonaras, Canon in SS. Deiparam; Expositio canonum anastasimorum Joannis Damasceni", "col": 0, "pages": [222, 231], "kind": "sections"},   # cols 413-428
        {"slug": "zonaras_de_matrimonio_sobrinorum", "title": "Joannes Zonaras, De matrimonio sobrinorum; Oratio ad eos qui naturalem seminis fluxum immunditiem existimant; Epistolae; Georgius Xiphilinus, Decretum", "col": 0, "pages": [232, 236], "kind": "sections"},   # cols 429-438
        {"slug": "isaac_angelus_novellae", "title": "Isaac Angelus imperator, Novellae constitutiones", "col": 0, "pages": [237, 264], "kind": "sections"},   # cols 439-494
        {"slug": "neophytus_de_calamitatibus_cypri", "title": "Neophytus presbyter, De calamitatibus Cypri", "col": 0, "pages": [265, 267], "kind": "sections"},   # cols 495-500
        {"slug": "joannes_chilas_de_processione", "title": "Joannes Chilas, Fragmenta dogmatica; De processione Spiritus Sancti", "col": 0, "pages": [268, 270], "kind": "sections"},   # cols 501-506
        {"slug": "nicolaus_methonensis_de_corpore", "title": "Nicolaus Methonensis, De corpore et sanguine Christi", "col": 0, "pages": [271, 276], "kind": "sections"},   # cols 507-518
        {"slug": "eustathius_in_psalmum_xlviii", "title": "Eustathius Thessalonicensis, Oratio in psalmum XLVIII", "col": 0, "pages": [277, 286], "kind": "sections"},   # cols 519-538
        {"slug": "eustathius_oratio_anno_auspicando", "title": "Eustathius Thessalonicensis, Oratio anno auspicando habita", "col": 0, "pages": [287, 297], "kind": "sections"},   # cols 539-560
        {"slug": "eustathius_orationes_in_quadragesimam", "title": "Eustathius Thessalonicensis, Orationes I-IV in S. Quadragesimam", "col": 0, "pages": [298, 381], "kind": "sections"},   # cols 561-728
        {"slug": "eustathius_de_emendanda_vita_monachica", "title": "Eustathius Thessalonicensis, De emendanda vita monachica", "col": 0, "pages": [382, 471], "kind": "sections"},   # cols 729-908
        {"slug": "eustathius_theophilus_et_hierocles", "title": "Eustathius Thessalonicensis, Dialogus Theophilus et Hierocles", "col": 0, "pages": [472, 479], "kind": "sections"},   # cols 909-924
        {"slug": "eustathius_supplicatio_et_allocutio", "title": "Eustathius Thessalonicensis, Supplicatio Manueli Comneno; Allocutio ad imperatorem Manuelem Comnenum", "col": 0, "pages": [480, 504], "kind": "sections"},   # cols 925-972
        {"slug": "eustathius_laudatio_funebris_manuelis", "title": "Eustathius Thessalonicensis, Laudatio funebris Manuelis Comneni", "col": 0, "pages": [504, 534], "kind": "sections", "cut": True, "start": "Τοῦ αὐτοῦ τὸ γραφὲν εἰς τὸν ἀοίδιμον ἐν ἁγίοι"},   # cols 973-1030
        {"slug": "eustathius_epistola_ad_thessalonicenses", "title": "Eustathius Thessalonicensis, Epistola ad Thessalonicenses", "col": 0, "pages": [535, 549], "kind": "sections"},   # cols 1031-1060
    ],
    136: [
        # PG 136: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "eustathius_de_thessalonica_capta", "title": "Eustathius Thessalonicensis, De Thessalonica urbe a Latinis capta", "col": 0, "pages": [10, 77], "kind": "sections"},   # cols 9-140
        {"slug": "eustathius_laudatio_philothei", "title": "Eustathius Thessalonicensis, Laudatio S. Philothei Opsiciani", "col": 0, "pages": [78, 91], "kind": "sections"},   # cols 141-160
        {"slug": "eustathius_in_demetrium", "title": "Eustathius Thessalonicensis, S. Demetrii martyris invocationes; Panegyricus sermo de eodem", "col": 0, "pages": [92, 121], "kind": "sections"},   # cols 161-216
        {"slug": "eustathius_ad_stylitam", "title": "Eustathius Thessalonicensis, Ad Stylitam quemdam Thessalonicensem", "col": 0, "pages": [122, 144], "kind": "sections"},   # cols 217-262
        {"slug": "eustathius_de_alpheo", "title": "Eustathius Thessalonicensis, De SS. Alpheo et sociis martyribus", "col": 0, "pages": [147, 159], "kind": "sections"},   # cols 263-288
        {"slug": "eustathius_de_tribus_pueris", "title": "Eustathius Thessalonicensis, De SS. martyribus Anania, Azaria et Misaele", "col": 0, "pages": [160, 165], "kind": "sections"},   # cols 289-300
        {"slug": "eustathius_de_obedientia", "title": "Eustathius Thessalonicensis, De obedientia magistratui Christiano debita", "col": 0, "pages": [166, 196], "kind": "sections"},   # cols 301-358
        {"slug": "eustathius_prologus_pindaricus", "title": "Eustathius Thessalonicensis, Prologus ad Pindarica", "col": 0, "pages": [197, 203], "kind": "sections"},   # cols 359-372
        {"slug": "eustathius_de_simulatione", "title": "Eustathius Thessalonicensis, De simulatione", "col": 0, "pages": [204, 220], "kind": "sections"},   # cols 373-406
        {"slug": "eustathius_contra_injuriarum_memoriam", "title": "Eustathius Thessalonicensis, Contra injuriarum memoriam (and following orations)", "col": 0, "pages": [221, 267], "kind": "sections"},   # cols 407-500
        {"slug": "eustathius_expositio_hymni_pentecostalis", "title": "Eustathius Thessalonicensis, Expositio hymni pentecostalis Joannis Damasceni", "col": 0, "pages": [268, 406], "kind": "sections"},   # cols 501-764
        {"slug": "antonius_melissa_loci_communes", "title": "Antonius Melissa, Loci communes (Melissa)", "col": 0, "pages": [407, 657], "kind": "sections"},   # cols 765-1244
        {"slug": "eustathius_epistolae", "title": "Eustathius Thessalonicensis, Epistolae", "col": 0, "pages": [658, 699], "kind": "sections"},   # cols 1245-1332
    ],
    137: [
        # PG 137: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "balsamon_in_canones_apostolorum", "title": "Theodorus Balsamon, Commentaria in canones SS. Apostolorum (with Zonaras and Aristenus)", "col": 0, "pages": [27, 117], "kind": "sections"},   # cols 35-216
        {"slug": "balsamon_in_canones_nicaeni", "title": "Theodorus Balsamon, Commentaria in canones Concilii Nicaeni (with Zonaras and Aristenus)", "col": 0, "pages": [118, 163], "kind": "sections"},   # cols 217-308
        {"slug": "balsamon_in_canones_cpolitani_i", "title": "Theodorus Balsamon, Commentaria in canones Concilii Constantinopolitani I (with Zonaras and Aristenus)", "col": 0, "pages": [164, 182], "kind": "sections"},   # cols 309-346
        {"slug": "balsamon_in_canones_ephesini", "title": "Theodorus Balsamon, Commentaria in canones Concilii Ephesini (with Zonaras and Aristenus)", "col": 0, "pages": [183, 199], "kind": "sections"},   # cols 347-380
        {"slug": "balsamon_in_canones_chalcedonensis", "title": "Theodorus Balsamon, Commentaria in canones Concilii Chalcedonensis (with Zonaras and Aristenus)", "col": 0, "pages": [200, 259], "kind": "sections"},   # cols 381-500
        {"slug": "balsamon_in_canones_trullani", "title": "Theodorus Balsamon, Commentaria in canones Concilii in Trullo (with Zonaras and Aristenus)", "col": 0, "pages": [260, 454], "kind": "sections"},   # cols 501-874
        {"slug": "balsamon_in_canones_nicaeni_ii", "title": "Theodorus Balsamon, Commentaria in canones Concilii Nicaeni II (with Zonaras and Aristenus)", "col": 0, "pages": [455, 518], "kind": "sections"},   # cols 875-1002
        {"slug": "balsamon_in_canones_cpolitani_primi_et_secundi", "title": "Theodorus Balsamon, Commentaria in canones Concilii Constantinopolitani primi et secundi (861, 879) (with Zonaras and Aristenus)", "col": 0, "pages": [519, 563], "kind": "sections"},   # cols 1003-1094
        {"slug": "balsamon_in_canones_carthaginensis_prooemium", "title": "Theodorus Balsamon, Commentaria in canones Concilii Carthaginensis (prooemium) (with Zonaras and Aristenus)", "col": 0, "pages": [564, 605], "kind": "sections"},   # cols 1095-1120
        {"slug": "balsamon_in_canones_ancyrani", "title": "Theodorus Balsamon, Commentaria in canones Concilii Ancyrani (with Zonaras and Aristenus)", "col": 0, "pages": [606, 642], "kind": "sections"},   # cols 1121-1194
        {"slug": "balsamon_in_canones_neocaesariensis", "title": "Theodorus Balsamon, Commentaria in canones Concilii Neocaesariensis (with Zonaras and Aristenus)", "col": 0, "pages": [643, 661], "kind": "sections"},   # cols 1195-1232
        {"slug": "balsamon_in_canones_gangrensis", "title": "Theodorus Balsamon, Commentaria in canones Concilii Gangrensis (with Zonaras and Aristenus)", "col": 0, "pages": [662, 681], "kind": "sections"},   # cols 1233-1272
        {"slug": "balsamon_in_canones_antiocheni", "title": "Theodorus Balsamon, Commentaria in canones Concilii Antiocheni (with Zonaras and Aristenus)", "col": 0, "pages": [682, 713], "kind": "sections"},   # cols 1273-1340
        {"slug": "balsamon_in_canones_laodiceni", "title": "Theodorus Balsamon, Commentaria in canones Concilii Laodiceni (with Zonaras and Aristenus)", "col": 0, "pages": [714, 759], "kind": "sections"},   # cols 1341-1420
        {"slug": "balsamon_in_canones_sardicensis", "title": "Theodorus Balsamon, Commentaria in canones Concilii Sardicensis (with Zonaras and Aristenus)", "col": 0, "pages": [760, 806], "kind": "sections"},   # cols 1421-1498
    ],
    138: [
        # PG 138: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "balsamon_in_canones_carthaginenses", "title": "Theodorus Balsamon, Commentaria in canones Concilii Carthaginensis", "col": 0, "pages": [10, 246], "kind": "sections"},   # cols 9-454
        {"slug": "balsamon_in_epistolas_canonicas", "title": "Theodorus Balsamon, Commentaria in epistolas canonicas SS. Patrum (Dionysius Alexandrinus to Tarasius)", "col": 0, "pages": [247, 504], "kind": "sections"},   # cols 455-950
        {"slug": "balsamon_responsa_ad_marcum", "title": "Theodorus Balsamon, Responsa ad interrogationes canonicas Marci patriarchae Alexandrini", "col": 0, "pages": [505, 551], "kind": "sections"},   # cols 951-1012
        {"slug": "balsamon_meditata", "title": "Theodorus Balsamon, Meditata sive responsa", "col": 0, "pages": [552, 583], "kind": "sections"},   # cols 1013-1076
        {"slug": "balsamon_collectio_constitutionum", "title": "Theodorus Balsamon, Ecclesiasticarum constitutionum collectio", "col": 0, "pages": [584, 712], "kind": "sections"},   # cols 1077-1334
        {"slug": "balsamon_epistolae", "title": "Theodorus Balsamon, Epistola de jejuniis; Epistola de rasophoris", "col": 0, "pages": [713, 735], "kind": "sections"},   # cols 1335-1380
    ],
    139: [
        # PG 139: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "isidorus_thessalonicensis_orationes", "title": "Isidorus Thessalonicensis, Orationes", "col": 0, "pages": [3, 81], "kind": "sections"},   # cols 9-165
        {"slug": "nicetas_maroneus_dialogi", "title": "Nicetas Maroneus, Dialogi VI de processione Spiritus Sancti", "col": 0, "pages": [83, 109], "kind": "sections"},   # cols 170-221
        {"slug": "joel_chronographia", "title": "Joel, Chronographia compendiaria", "col": 0, "pages": [110, 141], "kind": "sections"},   # cols 223-286
        {"slug": "nicetas_choniates_historia", "title": "Nicetas Choniates, Historia", "col": 0, "pages": [160, 573], "kind": "sections"},   # cols 319-1057
    ],
    140: [
        # PG 140: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "nicetas_choniates_thesaurus_excerpta", "title": "Nicetas Choniates, Thesaurus orthodoxae fidei (excerpta, books VI-XXV)", "col": 0, "pages": [11, 156], "kind": "sections"},   # cols 9-282
        {"slug": "anonymi_graeci", "title": "Anonymi Graeci", "col": 0, "pages": [162, 164], "kind": "sections"},   # cols 293-298
        {"slug": "michael_acominatus_scripta", "title": "Michael Acominatus, Scripta (orationes, epistolae, laudationes funebres)", "col": 0, "pages": [177, 205], "kind": "sections"},   # cols 323-384
        {"slug": "theodorus_alaniae_scripta", "title": "Theodorus Alaniae episcopus, Scripta", "col": 0, "pages": [206, 218], "kind": "sections"},   # cols 385-412
        {"slug": "theodorus_andidensis_de_liturgia", "title": "Theodorus Andidensis, De divinae liturgiae symbolis ac mysteriis", "col": 0, "pages": [221, 246], "kind": "sections"},   # cols 417-468
        {"slug": "manuel_magnus_rhetor_apologia", "title": "Manuel magnus rhetor, Apologia", "col": 0, "pages": [247, 253], "kind": "sections"},   # cols 469-482
        {"slug": "germanus_ii_scripta", "title": "Germanus II patriarcha, Epistolae ad Cyprios; Homiliae", "col": 0, "pages": [316, 392], "kind": "sections"},   # cols 593-756
        {"slug": "germanus_ii_decreta_et_chumnus", "title": "Germanus II, Decreta synodalia; Michael Chumnus, De gradibus cognationum", "col": 0, "pages": [393, 394], "kind": "sections"},   # cols 757-760
        {"slug": "theodorus_lascaris_scripta", "title": "Theodorus II Ducas Lascaris, Scripta; Canon exhortatorius ad Deiparam", "col": 0, "pages": [395, 403], "kind": "sections"},   # cols 761-778
        {"slug": "methodius_de_schismate", "title": "Methodius monachus, Libellus de schismate vitando", "col": 0, "pages": [407, 418], "kind": "sections"},   # cols 781-804
        {"slug": "nicephorus_ii_de_unctione", "title": "Nicephorus II patriarcha, Contra eos qui dicunt mortuos sacro oleo ungendos esse", "col": 0, "pages": [419, 419], "kind": "sections"},   # cols 805-806
        {"slug": "constantinus_acropolita_scripta", "title": "Constantinus Acropolita, Scripta", "col": 0, "pages": [423, 482], "kind": "sections"},   # cols 814-933
        {"slug": "arsenius_autorianus_scripta", "title": "Arsenius Autorianus, Carmen; Privilegium; Testamentum", "col": 0, "pages": [483, 491], "kind": "sections"},   # cols 935-956
        {"slug": "georgius_acropolita_annales", "title": "Georgius Acropolita, Annales", "col": 0, "pages": [498, 650], "kind": "sections"},   # cols 969-1220
        {"slug": "addenda_scripta_varia", "title": "Addenda (scripta varia Graeca)", "col": 0, "pages": [651, 784], "kind": "sections"},   # cols 1221-1396
        {"slug": "nicephorus_chumnus_scripta", "title": "Nicephorus Chumnus, Scripta", "col": 0, "pages": [786, 851], "kind": "sections"},   # cols 1399-1526
        {"slug": "constitutio_cypria", "title": "Alexander IV, Constitutio Cypria; Sixtus IV, Confirmatio", "col": 0, "pages": [853, 880], "kind": "sections"},   # cols 1529-1566
    ],
    141: [
        # PG 141: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "veccus_de_unione", "title": "Joannes Veccus, De unione Ecclesiarum veteris et novae Romae", "col": 0, "pages": [15, 83], "kind": "sections"},   # cols 15-156
        {"slug": "veccus_de_processione", "title": "Joannes Veccus, De processione Spiritus Sancti", "col": 0, "pages": [84, 140], "kind": "sections"},   # cols 157-274
        {"slug": "veccus_epistola_ad_agallianum", "title": "Joannes Veccus, Epistola ad Agallianum Alexium", "col": 0, "pages": [141, 143], "kind": "sections"},   # cols 275-280
        {"slug": "veccus_sententia_synodalis", "title": "Joannes Veccus, Sententia synodalis", "col": 0, "pages": [144, 147], "kind": "sections"},   # cols 281-288
        {"slug": "veccus_ad_theodorum_sugdeae", "title": "Joannes Veccus, Ad Theodorum Sugdeae episcopum libri III", "col": 0, "pages": [148, 171], "kind": "sections"},   # cols 289-336
        {"slug": "veccus_ad_constantinum", "title": "Joannes Veccus, Ad Constantinum libri IV", "col": 0, "pages": [172, 200], "kind": "sections"},   # cols 337-394
        {"slug": "veccus_in_camateri_animadversiones", "title": "Joannes Veccus, Refutationes adversus Andronici Camateri animadversiones", "col": 0, "pages": [201, 309], "kind": "sections"},   # cols 395-612
        {"slug": "veccus_epigraphae", "title": "Joannes Veccus, Epigraphae in sententias SS. Patrum de processione Spiritus Sancti", "col": 0, "pages": [310, 375], "kind": "sections"},   # cols 613-724
        {"slug": "veccus_refutatio_photii", "title": "Joannes Veccus, Refutatio libri Photii de processione Spiritus Sancti", "col": 0, "pages": [377, 444], "kind": "sections"},   # cols 727-862
        {"slug": "veccus_refutatio_georgii_cyprii", "title": "Joannes Veccus, Refutatio libri Georgii Cyprii", "col": 0, "pages": [445, 483], "kind": "sections"},   # cols 863-924
        {"slug": "veccus_de_pace_ecclesiastica", "title": "Joannes Veccus, De pace ecclesiastica (fragmentum)", "col": 0, "pages": [484, 492], "kind": "sections"},   # cols 925-942
        {"slug": "veccus_de_depositione_i", "title": "Joannes Veccus, De depositione sua oratio I", "col": 0, "pages": [496, 505], "kind": "sections"},   # cols 949-968
        {"slug": "veccus_de_depositione_ii", "title": "Joannes Veccus, De depositione sua oratio II", "col": 0, "pages": [506, 527], "kind": "sections"},   # cols 969-1008
        {"slug": "veccus_apologia", "title": "Joannes Veccus, Apologia", "col": 0, "pages": [528, 532], "kind": "sections"},   # cols 1009-1018
        {"slug": "veccus_de_libris_suis", "title": "Joannes Veccus, De libris suis", "col": 0, "pages": [533, 536], "kind": "sections"},   # cols 1019-1026
        {"slug": "veccus_testamentum", "title": "Joannes Veccus, Testamentum", "col": 0, "pages": [537, 538], "kind": "sections"},   # cols 1027-1030
        {"slug": "constantinus_meliteniota_de_unione_i", "title": "Constantinus Meliteniota, De ecclesiastica unione Latinorum et Graecorum et de processione Spiritus Sancti per Filium oratio I", "col": 0, "pages": [539, 592], "kind": "sections"},   # cols 1031-1138
        {"slug": "constantinus_meliteniota_de_unione_ii", "title": "Constantinus Meliteniota, De ecclesiastica unione Latinorum et Graecorum et de processione Spiritus Sancti per Filium oratio II", "col": 0, "pages": [593, 664], "kind": "sections"},   # cols 1139-1274
        {"slug": "metochita_contra_planudem", "title": "Georgius Metochita, Contra Maximum Planudem", "col": 0, "pages": [665, 680], "kind": "sections"},   # cols 1275-1306
        {"slug": "metochita_contra_manuelem_cretensem", "title": "Georgius Metochita, Contra Manuelem Cretensem", "col": 0, "pages": [681, 737], "kind": "sections"},   # cols 1307-1404
        {"slug": "metochita_fragmenta", "title": "Georgius Metochita, Fragmenta de processione Spiritus Sancti et de unione Ecclesiarum; De dissidio Ecclesiarum fragmenta historica", "col": 0, "pages": [738, 747], "kind": "sections"},   # cols 1405-1424
    ],
    142: [
        # PG 142: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "cyprius_expositio_fidei", "title": "Georgius Cyprius, Expositio fidei contra Veccum; Joannes Chilas, Epistola ad imperatorem", "col": 0, "pages": [117, 123], "kind": "sections"},   # cols 233-246
        {"slug": "cyprius_contra_marcum", "title": "Georgius Cyprius, Contra Marcum", "col": 0, "pages": [124, 125], "kind": "sections"},   # cols 247-250
        {"slug": "cyprius_apologia_pro_tomo", "title": "Georgius Cyprius, Apologia pro tomo suo", "col": 0, "pages": [126, 133], "kind": "sections"},   # cols 251-266
        {"slug": "cyprius_epistola_ad_andronicum", "title": "Georgius Cyprius, Epistola ad Andronicum imperatorem", "col": 0, "pages": [134, 134], "kind": "sections"},   # cols 267-268
        {"slug": "cyprius_de_processione", "title": "Georgius Cyprius, De processione Spiritus Sancti", "col": 0, "pages": [135, 149], "kind": "sections"},   # cols 269-298
        {"slug": "cyprius_laudatio_georgii", "title": "Georgius Cyprius, Laudatio S. Georgii martyris", "col": 0, "pages": [150, 172], "kind": "sections"},   # cols 299-344
        {"slug": "cyprius_encomium_michaelis", "title": "Georgius Cyprius, Encomium Michaelis Palaeologi", "col": 0, "pages": [173, 193], "kind": "sections"},   # cols 345-386
        {"slug": "cyprius_encomium_andronici", "title": "Georgius Cyprius, Encomium Andronici Palaeologi", "col": 0, "pages": [194, 208], "kind": "sections"},   # cols 387-416
        {"slug": "cyprius_chria", "title": "Georgius Cyprius, Chria", "col": 0, "pages": [209, 210], "kind": "sections"},   # cols 417-420
        {"slug": "cyprius_encomium_maris", "title": "Georgius Cyprius, Encomium maris", "col": 0, "pages": [217, 222], "kind": "sections"},   # cols 433-444
        {"slug": "cyprius_proverbia", "title": "Georgius Cyprius, Proverbiorum collectio", "col": 0, "pages": [223, 235], "kind": "sections"},   # cols 445-470
        {"slug": "athanasius_cp_epistolae", "title": "Athanasius Constantinopolitanus, Epistolae", "col": 0, "pages": [240, 257], "kind": "sections"},   # cols 479-514
        {"slug": "blemmida_de_processione", "title": "Nicephorus Blemmida, De processione Spiritus Sancti orationes II", "col": 0, "pages": [267, 302], "kind": "sections"},   # cols 533-604
        {"slug": "blemmida_epistola_encyclica", "title": "Nicephorus Blemmida, Epistola encyclica de Marchesinia", "col": 0, "pages": [303, 305], "kind": "sections"},   # cols 605-610
        {"slug": "blemmida_de_regis_officiis", "title": "Nicephorus Blemmida, Oratio de regis officiis", "col": 0, "pages": [307, 328], "kind": "sections"},   # cols 613-656
        {"slug": "blemmida_de_regis_officiis_alter", "title": "Nicephorus Blemmida, Oratio de regis officiis, textus alter", "col": 0, "pages": [329, 337], "kind": "sections"},   # cols 657-674
        {"slug": "blemmida_epitome_logica", "title": "Nicephorus Blemmida, Epitome logica", "col": 0, "pages": [343, 502], "kind": "sections"},   # cols 685-1004
        {"slug": "blemmida_epitome_physica", "title": "Nicephorus Blemmida, Epitome physica", "col": 0, "pages": [511, 662], "kind": "sections"},   # cols 1021-1320
        {"slug": "blemmida_expositio_in_psalmos", "title": "Nicephorus Blemmida, Expositio in Psalmos", "col": 0, "pages": [663, 813], "kind": "sections"},   # cols 1321-1622
    ],
    143: [
        # PG 143: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "ephraemius_caesares", "title": "Ephraemius chronographus, Caesares", "col": 0, "pages": [11, 174], "kind": "sections"},   # cols 19-318
        {"slug": "ephraemius_patriarcharum_catalogus", "title": "Ephraemius chronographus, Patriarcharum Constantinopolitanorum catalogus", "col": 0, "pages": [175, 204], "kind": "sections"},   # cols 319-378
        {"slug": "theoleptus_de_abscondita_operatione", "title": "Theoleptus Philadelphiensis, De abscondita operatione in Christo", "col": 0, "pages": [206, 217], "kind": "sections"},   # cols 381-404
        {"slug": "pachymeres_michael_palaeologus", "title": "Georgius Pachymeres, Michael Palaeologus (Historiarum libri I-VI)", "col": 0, "pages": [237, 514], "kind": "sections"},   # cols 443-994
    ],
    144: [
        # PG 144: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "pachymeres_andronicus_palaeologus", "title": "Georgius Pachymeres, Andronicus Palaeologus (Historiarum libri VII)", "col": 0, "pages": [8, 358], "kind": "sections"},   # cols 15-716
        {"slug": "pachymeres_descriptio_augusteonis", "title": "Georgius Pachymeres, Descriptio Augusteonis", "col": 0, "pages": [459, 461], "kind": "sections"},   # cols 917-922
        {"slug": "pachymeres_de_processione", "title": "Georgius Pachymeres, De processione Spiritus Sancti", "col": 0, "pages": [462, 464], "kind": "sections"},   # cols 923-928
        {"slug": "metochita_miscellaneorum_index", "title": "Theodorus Metochita, Index Miscellaneorum", "col": 0, "pages": [468, 473], "kind": "sections"},   # cols 935-946
        {"slug": "metochita_de_aegyptiis", "title": "Theodorus Metochita, Quod omnes qui in Aegypto instituti fuerunt asperiore orationis genere uti soleant", "col": 0, "pages": [475, 477], "kind": "sections"},   # cols 949-954
        {"slug": "blastares_syntagma_a_l", "title": "Matthaeus Blastares, Syntagma alphabeticum canonum, litterae A-Λ", "col": 0, "pages": [480, 702], "kind": "sections"},   # cols 959-1400
    ],
    145: [
        # PG 145: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "blastares_syntagma_m_o", "title": "Matthaeus Blastares, Syntagma alphabeticum canonum, litterae M-Ω; Carmina duo de officiis ecclesiae et aulae", "col": 0, "pages": [9, 110], "kind": "sections"},   # cols 9-212
        {"slug": "magister_laudatio_gregorii", "title": "Thomas Magister (Theodulus monachus), Laudatio S. Gregorii Theologi", "col": 0, "pages": [112, 170], "kind": "sections"},   # cols 215-332
        {"slug": "magister_pro_chandreno", "title": "Thomas Magister (Theodulus monachus), Oratio pro Chandreno", "col": 0, "pages": [171, 190], "kind": "sections"},   # cols 333-372
        {"slug": "magister_ad_angelum", "title": "Thomas Magister (Theodulus monachus), Oratio gratulatoria ad magnum stratopedarcham Angelum", "col": 0, "pages": [191, 194], "kind": "sections"},   # cols 373-380
        {"slug": "magister_ad_metochitam", "title": "Thomas Magister (Theodulus monachus), Oratio gratulatoria ad magnum logothetam Metochitam", "col": 0, "pages": [195, 198], "kind": "sections"},   # cols 381-388
        {"slug": "magister_ad_niphonem", "title": "Thomas Magister (Theodulus monachus), Oratio gratulatoria ad patriarcham Niphonem", "col": 0, "pages": [199, 202], "kind": "sections"},   # cols 389-396
        {"slug": "magister_laudatio_regis_cypri", "title": "Thomas Magister (Theodulus monachus), Laudatio regis Cypri", "col": 0, "pages": [203, 205], "kind": "sections"},   # cols 397-402
        {"slug": "magister_epistolae", "title": "Thomas Magister (Theodulus monachus), Epistolae", "col": 0, "pages": [206, 227], "kind": "sections"},   # cols 403-446
        {"slug": "magister_de_regis_officiis", "title": "Thomas Magister (Theodulus monachus), De regis officiis", "col": 0, "pages": [228, 251], "kind": "sections"},   # cols 447-494
        {"slug": "magister_de_subditorum_officiis", "title": "Thomas Magister (Theodulus monachus), De subditorum officiis", "col": 0, "pages": [252, 278], "kind": "sections"},   # cols 495-548
        {"slug": "callistus_allocutio_ad_andronicum", "title": "Nicephorus Callistus Xanthopulus, Allocutio encomiastica ad Andronicum Palaeologum", "col": 0, "pages": [284, 305], "kind": "sections"},   # cols 559-602
        {"slug": "callistus_historia_ecclesiastica_i_vii", "title": "Nicephorus Callistus Xanthopulus, Historia ecclesiastica, libri I-VII", "col": 0, "pages": [306, 667], "kind": "sections"},   # cols 603-1332
    ],
    146: [
        # PG 146: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "callistus_historia_ecclesiastica_viii_xiv", "title": "Nicephorus Callistus Xanthopulus, Historia ecclesiastica, libri VIII-XIV", "col": 0, "pages": [12, 672], "kind": "sections"},   # cols 9-1274
    ],
    147: [
        # PG 147: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "callistus_historia_ecclesiastica_xv_xviii", "title": "Nicephorus Callistus Xanthopulus, Historia ecclesiastica, libri XV-XVIII", "col": 0, "pages": [9, 238], "kind": "sections"},   # cols 9-448
        {"slug": "callistus_de_episcopis_byzantii", "title": "Nicephorus Callistus Xanthopulus, Enarratio de episcopis Byzantii et de patriarchis Constantinopolitanis", "col": 0, "pages": [239, 248], "kind": "sections"},   # cols 449-468
        {"slug": "callistus_in_mariam_magdalenam", "title": "Nicephorus Callistus Xanthopulus, Sermo in S. Mariam Magdalenam", "col": 0, "pages": [284, 301], "kind": "sections"},   # cols 539-574
        {"slug": "callistus_precationes", "title": "Nicephorus Callistus Xanthopulus, Precationes", "col": 0, "pages": [302, 316], "kind": "sections"},   # cols 575-600
        {"slug": "callistus_de_excidio_hierosolymitano", "title": "Nicephorus Callistus Xanthopulus, De excidio Hierosolymitano (carmen iambicum)", "col": 0, "pages": [317, 318], "kind": "sections"},   # cols 601-604
        {"slug": "callistus_synopsis_scripturae", "title": "Nicephorus Callistus Xanthopulus, Divinae Scripturae synopsis", "col": 0, "pages": [319, 332], "kind": "sections"},   # cols 605-632
        {"slug": "callistus_et_ignatius_methodus", "title": "Callistus et Ignatius Xanthopuli, Methodus et regula de his qui elegerunt quiete vivere", "col": 0, "pages": [333, 436], "kind": "sections"},   # cols 633-812
        {"slug": "callistus_patriarcha_capita_de_precatione", "title": "Callistus patriarcha, Capita de precatione", "col": 0, "pages": [437, 438], "kind": "sections"},   # cols 813-816
        {"slug": "callistus_telicoudes_de_quieta_conversatione", "title": "Callistus Telicoudes, Capita de quieta conversatione", "col": 0, "pages": [439, 443], "kind": "sections"},   # cols 817-826
        {"slug": "selecta_de_oratione_et_attentione", "title": "Selecta e SS. Patribus de oratione et attentione", "col": 0, "pages": [444, 446], "kind": "sections"},   # cols 827-832
        {"slug": "callistus_cataphugiota_de_unione_cum_deo", "title": "Callistus Cataphugiota, De unione cum Deo et vita contemplativa", "col": 0, "pages": [447, 501], "kind": "sections"},   # cols 833-942
        {"slug": "nicephorus_monachus_de_sobrietate", "title": "Nicephorus monachus, De sobrietate et cordis custodia", "col": 0, "pages": [502, 515], "kind": "sections"},   # cols 943-966
        {"slug": "planudes_in_sepulturam_domini", "title": "Maximus Planudes, Oratio in sepulturam Domini", "col": 0, "pages": [525, 540], "kind": "sections"},   # cols 985-1016
        {"slug": "planudes_encomium_petri_et_pauli", "title": "Maximus Planudes, Encomium SS. Petri et Pauli", "col": 0, "pages": [541, 587], "kind": "sections"},   # cols 1017-1110
        {"slug": "planudes_interpretatio_augustini_de_trinitate", "title": "Maximus Planudes, Interpretatio capitum S. Augustini ex libro XV De Trinitate", "col": 0, "pages": [588, 596], "kind": "sections"},   # cols 1111-1128
        {"slug": "planudes_syllogismi", "title": "Maximus Planudes, Syllogismi de processione Spiritus Sancti contra Latinos", "col": 0, "pages": [597, 597], "kind": "sections"},   # cols 1129-1130
        {"slug": "augustinus_tractatus_in_joannem_graece", "title": "Incertus interpres, S. Augustini tractatus in Joannem de processione Spiritus Sancti, Graece", "col": 0, "pages": [598, 610], "kind": "sections"},   # cols 1131-1156
        {"slug": "planudes_augustinus_de_cognitione_verae_vitae", "title": "Maximus Planudes, Fragmentum libri S. Augustino ascripti De cognitione verae vitae, Graece", "col": 0, "pages": [611, 612], "kind": "sections"},   # cols 1157-1164
        {"slug": "planudes_comparatio_hiemis_et_veris", "title": "Maximus Planudes, Epistola ad Manuelem Philen (fragmentum); Comparatio hiemis et veris", "col": 0, "pages": [613, 617], "kind": "sections"},   # cols 1165-1174
        {"slug": "planudes_versus_iambici", "title": "Maximus Planudes, Versus iambici", "col": 0, "pages": [618, 619], "kind": "sections"},   # cols 1175-1178
    ],
    148: [
        # PG 148: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "gregoras_historia_byzantina_i_xxiv", "title": "Nicephorus Gregoras, Historia Byzantina, libri I-XXIV", "col": 0, "pages": [67, 752], "kind": "sections"},   # cols 119-1450
    ],
    149: [
        # PG 149: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "gregoras_historia_byzantina_xxv_xxxvii", "title": "Nicephorus Gregoras, Historia Byzantina, libri XXV-XXXVII", "col": 0, "pages": [10, 252], "kind": "sections"},   # cols 9-502
        {"slug": "gregoras_martyrium_codrati", "title": "Nicephorus Gregoras, Martyrium S. Codrati et sociorum", "col": 0, "pages": [253, 259], "kind": "sections"},   # cols 503-520
        {"slug": "gregoras_scholia_in_synesium", "title": "Nicephorus Gregoras, Scholia in Synesium De insomniis", "col": 0, "pages": [260, 322], "kind": "sections"},   # cols 521-642
        {"slug": "gregoras_florentius", "title": "Nicephorus Gregoras, Fragmenta ex dialogo Florentius", "col": 0, "pages": [323, 324], "kind": "sections"},   # cols 643-646
        {"slug": "gregoras_epistolae", "title": "Nicephorus Gregoras, Epistolae", "col": 0, "pages": [327, 350], "kind": "sections"},   # cols 647-674
        {"slug": "nilus_cabasilas_de_dissidio", "title": "Nilus Cabasilas, De dissidio Ecclesiarum", "col": 0, "pages": [355, 362], "kind": "sections"},   # cols 683-698
        {"slug": "nilus_cabasilas_de_primatu_papae", "title": "Nilus Cabasilas, De primatu papae", "col": 0, "pages": [363, 377], "kind": "sections"},   # cols 699-728
        {"slug": "caryophyllus_refutatio_nili", "title": "Matthaeus Caryophyllus, Refutatio Nili", "col": 0, "pages": [378, 462], "kind": "sections"},   # cols 729-878
        {"slug": "meliteniota_sermones", "title": "Theodorus Meliteniota, Sermones IX", "col": 0, "pages": [465, 516], "kind": "sections"},   # cols 883-986
        {"slug": "meliteniota_de_astronomia", "title": "Theodorus Meliteniota, Fragmenta ex libro de astronomia", "col": 0, "pages": [517, 527], "kind": "sections"},   # cols 987-1008
        {"slug": "lapitha_carmen_morale", "title": "Georgius Lapitha, Carmen morale", "col": 0, "pages": [528, 546], "kind": "sections"},   # cols 1009-1046
        {"slug": "catalogus_librorum_patmi", "title": "Catalogus librorum monasterii insulae Patmi", "col": 0, "pages": [547, 549], "kind": "sections"},   # cols 1047-1052
        {"slug": "gregoras_addenda", "title": "Nicephorus Gregoras, Addenda ad opera", "col": 0, "pages": [557, 560], "kind": "sections"},   # cols 1067-1074
    ],
    150: [
        # PG 150: from the DCO column table (docs/dco) and the running heads (IA heads and _page_numbers.json as anchors, see SCAN_FIXES); Latin prefaces, notices, Latin-only works and indices not included
        {"slug": "harmenopulus_de_haeresibus", "title": "Constantinus Harmenopulus, De haeresibus", "col": 0, "pages": [16, 20], "kind": "sections"},   # cols 19-28
        {"slug": "harmenopulus_de_fide_orthodoxa", "title": "Constantinus Harmenopulus, De fide orthodoxa", "col": 0, "pages": [21, 26], "kind": "sections"},   # cols 29-40
        {"slug": "harmenopulus_de_tribus_tomis_synodicis", "title": "Constantinus Harmenopulus, Narratiuncula de tribus tomis synodicis", "col": 0, "pages": [27, 27], "kind": "sections"},   # cols 41-42
        {"slug": "harmenopulus_contra_palamam", "title": "Constantinus Harmenopulus, Tomus contra Gregorium Palamam", "col": 0, "pages": [28, 28], "kind": "sections"},   # cols 43-44
        {"slug": "harmenopulus_epitome_canonum", "title": "Constantinus Harmenopulus, Epitome divinorum sacrorumque canonum", "col": 0, "pages": [29, 90], "kind": "sections"},   # cols 45-168
        {"slug": "macarius_chrysocephalus_in_exaltationem_crucis", "title": "Macarius Chrysocephalus, Oratio in exaltationem S. Crucis", "col": 0, "pages": [93, 121], "kind": "sections"},   # cols 173-230
        {"slug": "macarius_chrysocephalus_oratio_in_incursus", "title": "Macarius Chrysocephalus, Oratio in barbarorum incursus", "col": 0, "pages": [125, 125], "kind": "sections"},   # cols 237-238
        {"slug": "macarius_chrysocephalus_prooemia_et_fragmenta", "title": "Macarius Chrysocephalus, Prooemia ad commentarios in Matthaeum et Lucam; De universali orthodoxiae solemnitate; Fragmenta ex Florilegio", "col": 0, "pages": [126, 130], "kind": "sections"},   # cols 239-248
        {"slug": "calecas_sermo_ante_exaltationem", "title": "Joannes Calecas, Sermo dominica ante exaltationem S. Crucis", "col": 0, "pages": [133, 137], "kind": "sections"},   # cols 253-262
        {"slug": "calecas_sermo_in_adorationem_crucis", "title": "Joannes Calecas, Sermo in tertiam jejuniorum dominicam seu adorandae crucis", "col": 0, "pages": [138, 146], "kind": "sections"},   # cols 263-280
        {"slug": "theophanes_nicaenus_epistolae", "title": "Theophanes Nicaenus, Epistolae III", "col": 0, "pages": [150, 191], "kind": "sections"},   # cols 287-350
        {"slug": "theophanes_nicaenus_gratiarum_actio", "title": "Theophanes Nicaenus, Oratio eucharistica pro liberatione pestis", "col": 0, "pages": [192, 193], "kind": "sections"},   # cols 351-354
        {"slug": "cabasilas_divinae_liturgiae_expositio", "title": "Nicolaus Cabasilas, De divino altaris sacrificio (Sacrae liturgiae interpretatio)", "col": 0, "pages": [200, 261], "kind": "sections"},   # cols 367-490
        {"slug": "cabasilas_de_vita_in_christo", "title": "Nicolaus Cabasilas, De vita in Christo libri VII", "col": 0, "pages": [262, 390], "kind": "sections"},   # cols 491-748
        {"slug": "cabasilas_laudatio_theodorae", "title": "Nicolaus Cabasilas, Laudatio S. Theodorae Thessalonicensis", "col": 0, "pages": [393, 402], "kind": "sections"},   # cols 753-772
        {"slug": "acindynus_iambi_adversus_palamam", "title": "Gregorius Acindynus, Iambi adversus haereses Gregorii Palamae", "col": 0, "pages": [438, 447], "kind": "sections"},   # cols 843-862
        {"slug": "graecorum_sententiae_de_palama", "title": "Graecorum sententiae de Gregorio Palama (Joannes Calecas patriarcha et alii)", "col": 0, "pages": [448, 470], "kind": "sections"},   # cols 863-908
        {"slug": "palamas_theophanes", "title": "Gregorius Palamas, Theophanes (dialogus de divinitate)", "col": 0, "pages": [471, 498], "kind": "sections"},   # cols 909-960
        {"slug": "palamas_vita_petri_athonitae", "title": "Gregorius Palamas, Oratio in vitam S. Petri Athonitae", "col": 0, "pages": [516, 538], "kind": "sections"},   # cols 995-1040
        {"slug": "palamas_ad_xenam", "title": "Gregorius Palamas, Ad Xenam monialem de passionibus et virtutibus", "col": 0, "pages": [539, 572], "kind": "sections"},   # cols 1041-1088
        {"slug": "palamas_decalogus", "title": "Gregorius Palamas, Decalogus Christianae legis", "col": 0, "pages": [573, 578], "kind": "sections"},   # cols 1089-1100
        {"slug": "palamas_de_hesychastis", "title": "Gregorius Palamas, Ex sermonibus de iis qui sacrae indulgent quietudini", "col": 0, "pages": [579, 586], "kind": "sections"},   # cols 1101-1116
        {"slug": "palamas_de_oratione", "title": "Gregorius Palamas, De oratione et puritate cordis capita III", "col": 0, "pages": [587, 588], "kind": "sections"},   # cols 1117-1120
        {"slug": "palamas_capita_cl", "title": "Gregorius Palamas, Capita physica, theologica, moralia et practica CL", "col": 0, "pages": [589, 640], "kind": "sections"},   # cols 1121-1224
        {"slug": "palamas_hagioriticus_tomus", "title": "Gregorius Palamas, Hagioriticus tomus", "col": 0, "pages": [641, 646], "kind": "sections"},   # cols 1225-1236
        {"slug": "sinaita_capita_per_acrostichidem", "title": "Gregorius Sinaita, Capita valde utilia per acrostichidem", "col": 0, "pages": [647, 677], "kind": "sections"},   # cols 1237-1298
        {"slug": "sinaita_alia_capita", "title": "Gregorius Sinaita, Alia capita", "col": 0, "pages": [678, 679], "kind": "sections"},   # cols 1299-1302
        {"slug": "sinaita_de_quiete_et_oratione", "title": "Gregorius Sinaita, De quiete et oratione", "col": 0, "pages": [680, 684], "kind": "sections"},   # cols 1303-1312
        {"slug": "sinaita_de_quietudine_et_duobus_modis", "title": "Gregorius Sinaita, De quietudine et duobus orationis modis", "col": 0, "pages": [685, 692], "kind": "sections"},   # cols 1313-1328
        {"slug": "sinaita_quomodo_sedere_hesychastam", "title": "Gregorius Sinaita, Quomodo oporteat sedere hesychastam ad orationem", "col": 0, "pages": [693, 701], "kind": "sections"},   # cols 1329-1346
        {"slug": "palamas_prosopopoeiae", "title": "Gregorius Palamas, Prosopopoeiae (Animae accusatio et corporis defensio)", "col": 0, "pages": [702, 714], "kind": "sections"},   # cols 1347-1372
    ],
    151: [
        # PG 151: from the DCO column table, one file per homily; Latin notices, Barlaam's Latin letters and Ethica and the index of the homilies not included
        {"slug": "palamas_homilia_01", "title": "Gregorius Palamas, Homilia I", "col": 0, "pages": [5, 9], "kind": "sections", "cut": True},   # cols 9-18
        {"slug": "palamas_homilia_02", "title": "Gregorius Palamas, Homilia II", "col": 0, "pages": [9, 16], "kind": "sections", "cut": True},   # cols 17-32
        {"slug": "palamas_homilia_03", "title": "Gregorius Palamas, Homilia III", "col": 0, "pages": [16, 26], "kind": "sections", "cut": True},   # cols 31-48
        {"slug": "palamas_homilia_04", "title": "Gregorius Palamas, Homilia IV", "col": 0, "pages": [26, 34], "kind": "sections", "cut": True},   # cols 47-64
        {"slug": "palamas_homilia_05", "title": "Gregorius Palamas, Homilia V", "col": 0, "pages": [34, 40], "kind": "sections", "cut": True},   # cols 63-76
        {"slug": "palamas_homilia_06", "title": "Gregorius Palamas, Homilia VI", "col": 0, "pages": [40, 46], "kind": "sections", "cut": True},   # cols 75-88
        {"slug": "palamas_homilia_07", "title": "Gregorius Palamas, Homilia VII", "col": 0, "pages": [46, 49], "kind": "sections", "cut": True},   # cols 87-94
        {"slug": "palamas_homilia_08", "title": "Gregorius Palamas, Homilia VIII", "col": 0, "pages": [49, 54], "kind": "sections", "cut": True},   # cols 93-104
        {"slug": "palamas_homilia_09", "title": "Gregorius Palamas, Homilia IX", "col": 0, "pages": [54, 60], "kind": "sections", "cut": True},   # cols 103-112
        {"slug": "palamas_homilia_10", "title": "Gregorius Palamas, Homilia X", "col": 0, "pages": [60, 66], "kind": "sections", "cut": True},   # cols 111-124
        {"slug": "palamas_homilia_11", "title": "Gregorius Palamas, Homilia XI", "col": 0, "pages": [66, 77], "kind": "sections", "cut": True},   # cols 123-146
        {"slug": "palamas_homilia_12", "title": "Gregorius Palamas, Homilia XII", "col": 0, "pages": [77, 83], "kind": "sections", "cut": True},   # cols 145-158
        {"slug": "palamas_homilia_13", "title": "Gregorius Palamas, Homilia XIII", "col": 0, "pages": [83, 87], "kind": "sections", "cut": True},   # cols 157-166
        {"slug": "palamas_homilia_14", "title": "Gregorius Palamas, Homilia XIV", "col": 0, "pages": [87, 93], "kind": "sections", "cut": True},   # cols 165-178
        {"slug": "palamas_homilia_15", "title": "Gregorius Palamas, Homilia XV", "col": 0, "pages": [93, 99], "kind": "sections", "cut": True},   # cols 177-190
        {"slug": "palamas_homilia_16", "title": "Gregorius Palamas, Homilia XVI", "col": 0, "pages": [99, 114], "kind": "sections", "cut": True},   # cols 189-220
        {"slug": "palamas_homilia_17", "title": "Gregorius Palamas, Homilia XVII", "col": 0, "pages": [114, 122], "kind": "sections", "cut": True},   # cols 219-236
        {"slug": "palamas_homilia_18", "title": "Gregorius Palamas, Homilia XVIII", "col": 0, "pages": [122, 128], "kind": "sections", "cut": True},   # cols 235-248
        {"slug": "palamas_homilia_19", "title": "Gregorius Palamas, Homilia XIX", "col": 0, "pages": [128, 137], "kind": "sections", "cut": True},   # cols 247-266
        {"slug": "palamas_homilia_20", "title": "Gregorius Palamas, Homilia XX", "col": 0, "pages": [137, 142], "kind": "sections", "cut": True},   # cols 265-276
        {"slug": "palamas_homilia_21", "title": "Gregorius Palamas, Homilia XXI", "col": 0, "pages": [142, 147], "kind": "sections", "cut": True},   # cols 275-286
        {"slug": "palamas_homilia_22", "title": "Gregorius Palamas, Homilia XXII", "col": 0, "pages": [147, 153], "kind": "sections", "cut": True},   # cols 285-298
        {"slug": "palamas_homilia_23", "title": "Gregorius Palamas, Homilia XXIII", "col": 0, "pages": [153, 158], "kind": "sections", "cut": True},   # cols 297-308
        {"slug": "palamas_homilia_24", "title": "Gregorius Palamas, Homilia XXIV", "col": 0, "pages": [158, 164], "kind": "sections", "cut": True},   # cols 307-320
        {"slug": "palamas_homilia_25", "title": "Gregorius Palamas, Homilia XXV", "col": 0, "pages": [164, 170], "kind": "sections", "cut": True},   # cols 319-332
        {"slug": "palamas_homilia_26", "title": "Gregorius Palamas, Homilia XXVI", "col": 0, "pages": [170, 175], "kind": "sections", "cut": True},   # cols 331-342
        {"slug": "palamas_homilia_27", "title": "Gregorius Palamas, Homilia XXVII", "col": 0, "pages": [175, 180], "kind": "sections", "cut": True},   # cols 341-354
        {"slug": "palamas_homilia_28", "title": "Gregorius Palamas, Homilia XXVIII", "col": 0, "pages": [180, 185], "kind": "sections", "cut": True},   # cols 353-364
        {"slug": "palamas_homilia_29", "title": "Gregorius Palamas, Homilia XXIX", "col": 0, "pages": [185, 191], "kind": "sections", "cut": True},   # cols 363-376
        {"slug": "palamas_homilia_30", "title": "Gregorius Palamas, Homilia XXX", "col": 0, "pages": [191, 195], "kind": "sections", "cut": True},   # cols 375-388
        {"slug": "palamas_homilia_31", "title": "Gregorius Palamas, Homilia XXXI", "col": 0, "pages": [195, 201], "kind": "sections", "cut": True},   # cols 387-402
        {"slug": "palamas_homilia_32", "title": "Gregorius Palamas, Homilia XXXII", "col": 0, "pages": [201, 206], "kind": "sections", "cut": True},   # cols 401-412
        {"slug": "palamas_homilia_33", "title": "Gregorius Palamas, Homilia XXXIII", "col": 0, "pages": [206, 212], "kind": "sections", "cut": True},   # cols 411-424
        {"slug": "palamas_homilia_34", "title": "Gregorius Palamas, Homilia XXXIV", "col": 0, "pages": [212, 218], "kind": "sections", "cut": True},   # cols 423-434
        {"slug": "palamas_homilia_35", "title": "Gregorius Palamas, Homilia XXXV", "col": 0, "pages": [218, 223], "kind": "sections", "cut": True, "start": "Εἰς τὴν αὐτὴν τοῦ Κυρίου Μετααιιόοσωσεν· ἐν"},   # cols 433-450
        {"slug": "palamas_homilia_36", "title": "Gregorius Palamas, Homilia XXXVI", "col": 0, "pages": [223, 228], "kind": "sections", "cut": True},   # cols 449-460
        {"slug": "palamas_homilia_37", "title": "Gregorius Palamas, Homilia XXXVII", "col": 0, "pages": [228, 233], "kind": "sections", "cut": True},   # cols 459-474
        {"slug": "palamas_homilia_38", "title": "Gregorius Palamas, Homilia XXXVIII", "col": 0, "pages": [234, 237], "kind": "sections", "cut": True},   # cols 473-486
        {"slug": "palamas_homilia_39", "title": "Gregorius Palamas, Homilia XXXIX", "col": 0, "pages": [238, 241], "kind": "sections", "cut": True},   # cols 485-496
        {"slug": "palamas_homilia_40", "title": "Gregorius Palamas, Homilia XL", "col": 0, "pages": [241, 250], "kind": "sections", "cut": True},   # cols 495-514
        {"slug": "palamas_homilia_41", "title": "Gregorius Palamas, Homilia XLI", "col": 0, "pages": [250, 256], "kind": "sections", "cut": True},   # cols 513-526
        {"slug": "palamas_homilia_42", "title": "Gregorius Palamas, Homilia XLII", "col": 0, "pages": [256, 261], "kind": "sections", "cut": True},   # cols 525-536
        {"slug": "palamas_homilia_43", "title": "Gregorius Palamas, Homilia XLIII", "col": 0, "pages": [261, 267], "kind": "sections", "cut": True},   # cols 535-548
        {"slug": "philotheus_encomium_palamae", "title": "Philotheus Constantinopolitanus, Encomium S. Gregorii Palamae", "col": 0, "pages": [268, 318], "kind": "sections"},   # cols 551-656
        {"slug": "nilus_encomium_palamae", "title": "Nilus Constantinopolitanus, Encomium S. Gregorii Palamae", "col": 0, "pages": [318, 329], "kind": "sections", "cut": True},   # cols 655-678
        {"slug": "tomus_synodicus_i_contra_barlaam_et_acindynum", "title": "Tomus synodicus I contra Barlaam et Acindynum (1341)", "col": 0, "pages": [330, 338], "kind": "sections"},   # cols 679-692
        {"slug": "tomus_synodicus_ii_contra_prochorum_cydonium", "title": "Tomus synodicus II contra Prochorum Cydonium (1368)", "col": 0, "pages": [339, 350], "kind": "sections"},   # cols 693-716
        {"slug": "tomus_synodicus_iii_contra_barlaamitas", "title": "Tomus synodicus III contra Barlaamitas et Acindynianos (1351)", "col": 0, "pages": [351, 374], "kind": "sections"},   # cols 717-764
        {"slug": "palamas_confessio_fidei", "title": "Gregorius Palamas, Confessio fidei", "col": 0, "pages": [374, 376], "kind": "sections", "cut": True, "start": "Εἷς Θεὸς πρὸ πάντων"},   # cols 763-768
        {"slug": "relatio_pontificum_ad_annam_palaeologinam", "title": "Relatio pontificum ad Annam Palaeologinam", "col": 0, "pages": [376, 377], "kind": "sections", "cut": True, "start": "Κρατίστὴ καὶ ἄγία"},   # cols 767-770
        {"slug": "cantacuzenus_rescriptum_contra_calecam", "title": "Joannes Cantacuzenus, Rescriptum confirmans synodalem sententiam contra Joannem Calecam", "col": 0, "pages": [377, 389], "kind": "sections", "cut": True},   # cols 769-774
        {"slug": "philotheus_contra_gregoram", "title": "Philotheus Constantinopolitanus, Contra Gregoram antirrhetici libri XII", "col": 0, "pages": [389, 573], "kind": "sections", "cut": True},   # cols 773-1138
        {"slug": "philotheus_appendix_contra_gregoram", "title": "Philotheus Constantinopolitanus, Contra Gregoram: sermones additi", "col": 0, "pages": [574, 589], "kind": "sections"},   # cols 1139-1170
        {"slug": "philotheus_epilogus", "title": "Philotheus Constantinopolitanus, Contra Gregoram: epilogus", "col": 0, "pages": [589, 597], "kind": "sections", "cut": True, "start": "Ἀλλὰ καιρὸς ἂν ειη"},   # cols 1169-1186
        {"slug": "acindynus_de_essentia_et_operatione", "title": "Gregorius Acindynus, De essentia et operatione Dei libri II", "col": 0, "pages": [600, 625], "kind": "sections"},   # cols 1191-1242
        {"slug": "barlaamus_de_papae_principatu", "title": "Barlaamus Calaber, Liber de primatu papae", "col": 0, "pages": [632, 644], "kind": "sections"},   # cols 1255-1280
    ],
    152: [
        # PG 152: from the DCO column table; Calecas' Contra Graecorum errores and the Decades of Cyparissiotes are printed in Latin only and not included
        {"slug": "calecas_adversus_graecos_liber_iv", "title": "Manuel Calecas, Adversus errores Graecorum liber IV (the parts printed in Greek)", "col": 0, "pages": [114, 141], "kind": "sections"},   # cols 227-282
        {"slug": "calecas_de_essentia_et_operatione", "title": "Manuel Calecas, De essentia et operatione", "col": 0, "pages": [142, 214], "kind": "sections"},   # cols 283-428
        {"slug": "calecas_de_fide_deque_principiis", "title": "Manuel Calecas, De fide deque principiis catholicae fidei", "col": 0, "pages": [215, 331], "kind": "sections"},   # cols 429-662
        {"slug": "cyparissiotes_palamiticarum_transgressionum_sermo_i", "title": "Joannes Cyparissiotes, Palamiticarum transgressionum sermo I", "col": 0, "pages": [332, 349], "kind": "sections"},   # cols 663-698
        {"slug": "cyparissiotes_contra_palamitarum_ecclesiam", "title": "Joannes Cyparissiotes, Palamiticam Ecclesiam non esse Christi Ecclesiam (sermo IV)", "col": 0, "pages": [350, 369], "kind": "sections"},   # cols 699-738
        {"slug": "matthaeus_cantacuzenus_in_canticum", "title": "Matthaeus Cantacuzenus, Commentarius in Canticum canticorum", "col": 0, "pages": [499, 542], "kind": "sections"},   # cols 997-1084
        {"slug": "joannes_glycys_acta_patriarchica", "title": "Joannes XIII Glycys, Constitutiones et acta patriarchalia", "col": 0, "pages": [543, 579], "kind": "sections"},   # cols 1085-1158
        {"slug": "esaias_acta_patriarchica", "title": "Esaias Constantinopolitanus, Constitutiones et acta patriarchalia", "col": 0, "pages": [580, 607], "kind": "sections"},   # cols 1159-1214
        {"slug": "joannes_calecas_acta_patriarchica", "title": "Joannes XIV Calecas, Constitutiones et acta patriarchalia", "col": 0, "pages": [608, 642], "kind": "sections"},   # cols 1215-1284
        {"slug": "isidorus_acta_patriarchica", "title": "Isidorus I Constantinopolitanus, Constitutiones et acta patriarchalia", "col": 0, "pages": [642, 651], "kind": "sections", "cut": True},   # cols 1283-1302
        {"slug": "callistus_et_philotheus_acta_patriarchica", "title": "Callistus I et Philotheus Constantinopolitani, Constitutiones et acta patriarchalia", "col": 0, "pages": [652, 730], "kind": "sections"},   # cols 1303-1460
    ],
    153: [
        # PG 153: from the DCO column table; Latin prolegomena not included
        {"slug": "cantacuzenus_historiae_i_iii", "title": "Joannes VI Cantacuzenus, Historiarum libri I-III", "col": 0, "pages": [28, 667], "kind": "sections"},   # cols 41-1300
    ],
    154: [
        # PG 154: from the DCO column table; Latin notices and the index not included
        {"slug": "cantacuzenus_historiae_iv", "title": "Joannes VI Cantacuzenus, Historiarum liber IV", "col": 0, "pages": [8, 183], "kind": "sections"},   # cols 15-370
        {"slug": "cantacuzenus_contra_sectam_mahometicam_apologiae", "title": "Joannes VI Cantacuzenus, Contra sectam Mahometicam apologiae IV", "col": 0, "pages": [184, 290], "kind": "sections"},   # cols 371-584
        {"slug": "cantacuzenus_contra_mahometem_orationes", "title": "Joannes VI Cantacuzenus, Contra Mahometem orationes IV", "col": 0, "pages": [290, 344], "kind": "sections", "cut": True},   # cols 583-692
        {"slug": "christodulus_prooemium_tomi_et_tomus", "title": "Christodulus monachus (Joannes Cantacuzenus), Prooemium tomi contra Barlaam et Acindynum; Tomus synodi", "col": 0, "pages": [345, 352], "kind": "sections"},   # cols 693-708
        {"slug": "philotheus_in_exaltationem_crucis", "title": "Philotheus Constantinopolitanus, Sermo in exaltationem S. Crucis", "col": 0, "pages": [358, 363], "kind": "sections"},   # cols 719-730
        {"slug": "philotheus_de_mandatis", "title": "Philotheus Constantinopolitanus, De mandatis D. N. Jesu Christi", "col": 0, "pages": [363, 371], "kind": "sections", "cut": True},   # cols 729-746
        {"slug": "philotheus_ordo_sacri_ministerii", "title": "Philotheus Constantinopolitanus, Ordo sacri ministerii", "col": 0, "pages": [371, 381], "kind": "sections", "cut": True},   # cols 745-766
        {"slug": "philotheus_laudatio_trium_hierarcharum", "title": "Philotheus Constantinopolitanus, Laudatio SS. Basilii, Gregorii Theologi et Joannis Chrysostomi", "col": 0, "pages": [382, 408], "kind": "sections"},   # cols 767-820
        {"slug": "philotheus_refutatio_anathematismorum_harmenopuli", "title": "Philotheus Constantinopolitanus, Refutatio anathematismorum ab Harmenopulo scriptorum", "col": 0, "pages": [409, 411], "kind": "sections"},   # cols 821-826
        {"slug": "paulus_patriarcha_epistola_de_palamitis", "title": "Paulus patriarcha Constantinopolitanus, Epistola ad papam Urbanum V de Palamitis", "col": 0, "pages": [416, 417], "kind": "sections"},   # cols 835-838
        {"slug": "cydonius_adversus_palamam", "title": "Demetrius Cydonius, Adversus Gregorium Palamam", "col": 0, "pages": [417, 430], "kind": "sections", "cut": True},   # cols 837-864
        {"slug": "cydonius_de_processione_spiritus_sancti", "title": "Demetrius Cydonius, De processione Spiritus Sancti", "col": 0, "pages": [430, 477], "kind": "sections", "cut": True},   # cols 863-958
        {"slug": "cydonius_ad_romaeos_deliberativa", "title": "Demetrius Cydonius, Oratio pro subsidio Latinorum (Ad Romaeos deliberativa)", "col": 0, "pages": [479, 502], "kind": "sections"},   # cols 961-1008
        {"slug": "cydonius_de_non_reddenda_callipoli", "title": "Demetrius Cydonius, Oratio de non reddenda Callipoli", "col": 0, "pages": [503, 516], "kind": "sections"},   # cols 1009-1036
        {"slug": "richardus_confutatio_alcorani", "title": "Richardus (Ricoldus), Confutatio legis Mahometicae, interprete Demetrio Cydonio", "col": 0, "pages": [517, 574], "kind": "sections"},   # cols 1037-1152
        {"slug": "confessio_fidei_saracenis_facta", "title": "Christianae fidei confessio facta Saracenis", "col": 0, "pages": [574, 583], "kind": "sections", "cut": True},   # cols 1151-1170
        {"slug": "cydonius_de_contemnenda_morte", "title": "Demetrius Cydonius, De contemnenda morte", "col": 0, "pages": [583, 604], "kind": "sections", "cut": True},   # cols 1169-1212
        {"slug": "cydonius_epistola", "title": "Demetrius Cydonius, Epistola", "col": 0, "pages": [605, 606], "kind": "sections"},   # cols 1213-1216
        {"slug": "maximus_chrysoberga_de_processione", "title": "Maximus Chrysoberga, Ad Cretenses de processione Spiritus Sancti", "col": 0, "pages": [607, 613], "kind": "sections"},   # cols 1217-1230
        {"slug": "philotheus_selymbriensis_in_agathonicum", "title": "Philotheus Selymbriensis, Oratio in S. Agathonicum", "col": 0, "pages": [613, 617], "kind": "sections", "cut": True},   # cols 1229-1238
        {"slug": "philotheus_sigillium", "title": "Philotheus Constantinopolitanus, Litterae patriarchales (addenda)", "col": 0, "pages": [618, 620], "kind": "sections"},   # cols 1239-1244
        {"slug": "joannes_v_palaeologus_professio_fidei", "title": "Joannes V Palaeologus, Professio fidei Romae facta", "col": 0, "pages": [647, 652], "kind": "sections"},   # cols 1297-1308
    ],
    155: [
        # PG 155: from the DCO column table; Latin notices and indices not included
        {"slug": "dositheus_epistola_dedicatoria_et_praefatio", "title": "Dositheus Hierosolymitanus, Epistola dedicatoria et praefatio in Symeonem", "col": 0, "pages": [19, 22], "kind": "sections"},   # cols 25-32
        {"slug": "symeon_dialogus_contra_haereses", "title": "Symeon Thessalonicensis, Dialogus contra omnes haereses", "col": 0, "pages": [23, 94], "kind": "sections"},   # cols 33-176
        {"slug": "symeon_de_sacramentis", "title": "Symeon Thessalonicensis, De sacramentis", "col": 0, "pages": [94, 125], "kind": "sections", "cut": True},   # cols 175-238
        {"slug": "symeon_de_sacro_ritu_unguenti", "title": "Symeon Thessalonicensis, De sacro ritu sancti unguenti", "col": 0, "pages": [125, 132], "kind": "sections", "cut": True},   # cols 237-252
        {"slug": "symeon_de_sacra_liturgia", "title": "Symeon Thessalonicensis, De sacra liturgia", "col": 0, "pages": [133, 159], "kind": "sections"},   # cols 253-306
        {"slug": "symeon_de_sacro_templo", "title": "Symeon Thessalonicensis, De sacro templo et ejus consecratione", "col": 0, "pages": [159, 187], "kind": "sections", "cut": True},   # cols 305-362
        {"slug": "symeon_de_sacris_ordinationibus", "title": "Symeon Thessalonicensis, De sacris ordinationibus", "col": 0, "pages": [187, 241], "kind": "sections", "cut": True},   # cols 361-470
        {"slug": "symeon_de_poenitentia", "title": "Symeon Thessalonicensis, De poenitentia", "col": 0, "pages": [241, 258], "kind": "sections", "cut": True},   # cols 469-504
        {"slug": "symeon_de_matrimonio", "title": "Symeon Thessalonicensis, De honesto et legitimo conjugio", "col": 0, "pages": [258, 264], "kind": "sections", "cut": True},   # cols 503-516
        {"slug": "symeon_de_ritu_sancti_olei", "title": "Symeon Thessalonicensis, De sacro ritu sancti olei", "col": 0, "pages": [264, 274], "kind": "sections", "cut": True},   # cols 515-536
        {"slug": "symeon_de_sacra_precatione", "title": "Symeon Thessalonicensis, De sacra precatione", "col": 0, "pages": [274, 341], "kind": "sections", "cut": True},   # cols 535-670
        {"slug": "symeon_de_ordine_sepulturae", "title": "Symeon Thessalonicensis, De fine et ordine sepulturae", "col": 0, "pages": [341, 354], "kind": "sections", "cut": True},   # cols 669-696
        {"slug": "symeon_expositio_de_divino_templo", "title": "Symeon Thessalonicensis, Expositio de divino templo", "col": 0, "pages": [355, 389], "kind": "sections"},   # cols 697-750
        {"slug": "symeon_expositio_symboli", "title": "Symeon Thessalonicensis, Expositio sacri Symboli", "col": 0, "pages": [390, 415], "kind": "sections"},   # cols 751-802
        {"slug": "symeon_expositio_vocum_symboli", "title": "Symeon Thessalonicensis, Expositio de sacri Symboli vocibus et dictis", "col": 0, "pages": [416, 423], "kind": "sections"},   # cols 803-818
        {"slug": "symeon_articuli_fidei", "title": "Symeon Thessalonicensis, Articuli fidei Christianae", "col": 0, "pages": [424, 429], "kind": "sections"},   # cols 819-830
        {"slug": "symeon_responsiones_ad_gabrielem", "title": "Symeon Thessalonicensis, Responsiones ad Gabrielem Pentapolitanum", "col": 0, "pages": [429, 490], "kind": "sections", "cut": True},   # cols 829-952
        {"slug": "symeon_de_sacerdotio", "title": "Symeon Thessalonicensis, De sacerdotio ad monachum", "col": 0, "pages": [491, 502], "kind": "sections"},   # cols 953-976
    ],
    156: [
        # PG 156: from the DCO column table and the running heads; Latin notices, the Latin Oratio in dormitionem Deiparae and the indices not included
        {"slug": "chrysoloras_ad_joannem_imperatorem", "title": "Manuel Chrysoloras, Epistola ad Joannem imperatorem (Comparatio veteris et novae Romae)", "col": 0, "pages": [17, 32], "kind": "sections"},   # cols 23-54
        {"slug": "chrysoloras_ad_joannem_chrysoloram", "title": "Manuel Chrysoloras, Epistola ad Joannem Chrysoloram", "col": 0, "pages": [32, 34], "kind": "sections", "cut": True},   # cols 53-58
        {"slug": "chrysoloras_ad_demetrium_chrysoloram", "title": "Manuel Chrysoloras, Epistola ad Demetrium Chrysoloram", "col": 0, "pages": [34, 35], "kind": "sections", "cut": True, "start": "Χρυσολωρᾶς ἀημητρίῳ"},   # cols 57-60
        {"slug": "cananus_de_bello_constantinopolitano", "title": "Joannes Cananus, De bello Constantinopolitano", "col": 0, "pages": [36, 46], "kind": "sections"},   # cols 61-82
        {"slug": "manuel_ad_andream_asanem_de_insomniis", "title": "Manuel II Palaeologus, Epistola ad Andream Asanem de insomniis", "col": 0, "pages": [49, 51], "kind": "sections"},   # cols 87-92
        {"slug": "manuel_dialogi_cum_mahometano", "title": "Manuel II Palaeologus, Dialogi cum Mahometano: praefatio, dialogi I-II", "col": 0, "pages": [68, 92], "kind": "sections"},   # cols 125-174
        {"slug": "manuel_laudatio_funebris_theodori", "title": "Manuel II Palaeologus, Laudatio funebris Theodori despotae (cum argumento)", "col": 0, "pages": [93, 161], "kind": "sections"},   # cols 175-308
        {"slug": "manuel_praecepta_educationis_regiae", "title": "Manuel II Palaeologus, Praecepta educationis regiae", "col": 0, "pages": [164, 199], "kind": "sections"},   # cols 313-384
        {"slug": "manuel_oratio_i", "title": "Manuel II Palaeologus, Orationes ethico-politicae: Oratio I", "col": 0, "pages": [200, 212], "kind": "sections"},   # cols 385-410
        {"slug": "manuel_oratio_ii", "title": "Manuel II Palaeologus, Orationes ethico-politicae: Oratio II", "col": 0, "pages": [212, 217], "kind": "sections", "cut": True},   # cols 409-420
        {"slug": "manuel_oratio_iii", "title": "Manuel II Palaeologus, Orationes ethico-politicae: Oratio III", "col": 0, "pages": [217, 10226], "kind": "sections", "cut": True},   # cols 419-442
        {"slug": "manuel_oratio_iv", "title": "Manuel II Palaeologus, Orationes ethico-politicae: Oratio IV", "col": 0, "pages": [10226, 10236], "kind": "sections", "cut": True},   # cols 441-462
        {"slug": "manuel_oratio_v", "title": "Manuel II Palaeologus, Orationes ethico-politicae: Oratio V", "col": 0, "pages": [10236, 242], "kind": "sections", "cut": True},   # cols 461-484
        {"slug": "manuel_oratio_vi", "title": "Manuel II Palaeologus, Orationes ethico-politicae: Oratio VI", "col": 0, "pages": [242, 260], "kind": "sections", "cut": True},   # cols 483-528
        {"slug": "manuel_oratio_vii", "title": "Manuel II Palaeologus, Orationes ethico-politicae: Oratio VII", "col": 0, "pages": [260, 275], "kind": "sections", "cut": True},   # cols 527-558
        {"slug": "manuel_epilogus_epistolaris", "title": "Manuel II Palaeologus, Epilogus epistolaris", "col": 0, "pages": [275, 277], "kind": "sections", "cut": True},   # cols 557-562
        {"slug": "manuel_preces_matutinae", "title": "Manuel II Palaeologus, Oratio propitii principis; Preces matutinae", "col": 0, "pages": [277, 10294], "kind": "sections", "cut": True},   # cols 561-574
        {"slug": "manuel_opuscula_minora", "title": "Manuel II Palaeologus, Capita compunctionis, Descriptio veris, In persona Tamerlanis", "col": 0, "pages": [284, 10298], "kind": "sections"},   # cols 575-584
        {"slug": "anagnostes_de_excidio_thessalonicensi", "title": "Joannes Anagnostes, De excidio Thessalonicensi; Monodia", "col": 0, "pages": [289, 309], "kind": "sections"},   # cols 587-632
        {"slug": "phrantzes_chronicon_majus", "title": "Georgius Phrantzes, Chronicon majus libri IV", "col": 0, "pages": [312, 506], "kind": "sections"},   # cols 635-1022
        {"slug": "phrantzes_chronicon_minus", "title": "Georgius Phrantzes, Chronicon minus", "col": 0, "pages": [508, 537], "kind": "sections"},   # cols 1025-1080
    ],
    157: [
        # PG 157: from the DCO column table and the running heads; the Latin notes of Gretser and Goar (cols. 123-428) and the indices not included
        {"slug": "codinus_de_officiis", "title": "Georgius Codinus Curopalates (attributed), De officiis magnae Ecclesiae et aulae Constantinopolitanae", "col": 0, "pages": [16, 66], "kind": "sections"},   # cols 25-122
        {"slug": "codinus_de_originibus_constantinopolitanis", "title": "Georgius Codinus (attributed), De originibus Constantinopolitanis", "col": 0, "pages": [202, 329], "kind": "sections"},   # cols 435-634
        {"slug": "codinus_de_annorum_et_imperatorum_serie", "title": "Georgius Codinus (attributed), De annorum et imperatorum serie ab orbe condito", "col": 0, "pages": [330, 338], "kind": "sections"},   # cols 635-652
        {"slug": "incerti_enarrationes_chronographicae", "title": "Incerti auctoris breves enarrationes chronographicae", "col": 0, "pages": [338, 381], "kind": "sections", "cut": True, "start": "ὅτι ὁ ἅγιος Μώκιος πρώην"},   # cols 651-724
        {"slug": "de_sepulcris_imperatorum", "title": "De sepulcris imperatorum quae sunt in templo sanctorum Apostolorum", "col": 0, "pages": [382, 388], "kind": "sections"},   # cols 725-740
        {"slug": "ducas_historia_byzantina", "title": "Ducas Michael, Historia Byzantina", "col": 0, "pages": [390, 555], "kind": "sections"},   # cols 749-1166
        {"slug": "chronicon_breve", "title": "Chronicon breve", "col": 0, "pages": [556, 570], "kind": "sections"},   # cols 1167-1184
    ],
    158: [
        # PG 158: from the DCO column table; Latin dissertation, Latin-only pieces and the index not included
        {"slug": "glycas_annales", "title": "Michael Glycas, Annales", "col": 0, "pages": [35, 339], "kind": "sections"},   # cols 9-622
        {"slug": "glycas_epistolae", "title": "Michael Glycas, Epistolae", "col": 0, "pages": [353, 507], "kind": "sections"},   # cols 649-958
        {"slug": "joannes_diaconus_hadrianopolitanus", "title": "Joannes diaconus Hadrianopolitanus, Versus et epistola", "col": 0, "pages": [509, 513], "kind": "sections"},   # cols 961-970
        {"slug": "esaias_cyprius_epistola_ad_nicolaum_sclengiam", "title": "Esaias Cyprius, Epistola ad Nicolaum Sclengiam de processione Spiritus Sancti", "col": 0, "pages": [514, 516], "kind": "sections"},   # cols 971-976
        {"slug": "hilarion_de_pane_azymo", "title": "Hilarion monachus, Sermo de pane fermentato et azymo", "col": 0, "pages": [517, 520], "kind": "sections"},   # cols 977-984
        {"slug": "argyropulus_de_processione_spiritus_sancti", "title": "Joannes Argyropulus, De processione Spiritus Sancti", "col": 0, "pages": [524, 532], "kind": "sections"},   # cols 991-1008
        {"slug": "agallianus_de_providentia_et_epistolae", "title": "Theodorus Agallianus, Refutatio Joannis Argyropuli", "col": 0, "pages": [534, 554], "kind": "sections"},   # cols 1011-1052
        {"slug": "josephus_methonensis_confessio", "title": "Josephus Constantinopolitanus patriarcha, Confessio", "col": 0, "pages": [554, 555], "kind": "sections", "cut": True},   # cols 1051-1054
        {"slug": "job_monachus_adversus_latinos", "title": "Job monachus, Adversus Latinos", "col": 0, "pages": [555, 556], "kind": "sections", "cut": True},   # cols 1053-1056
        {"slug": "anonymus_de_mahomete", "title": "Anonymus, Vita Mahometis", "col": 0, "pages": [567, 568], "kind": "sections"},   # cols 1077-1080
    ],
    159: [
        # PG 159: from the DCO column table; Leunclavius' Latin works and the other Latin-only pieces not included
        {"slug": "chalcocondyles_historiae", "title": "Laonicus Chalcocondyles, Historiarum de origine ac rebus gestis Turcarum libri X", "col": 0, "pages": [20, 281], "kind": "sections"},   # cols 13-556
        {"slug": "plusiadenus_de_differentiis", "title": "Joannes Plusiadenus (Josephus Methonensis), De differentiis inter Graecos et Latinos (Disceptatio pro concilio Florentino)", "col": 0, "pages": [479, 511], "kind": "sections"},   # cols 959-1024
        {"slug": "plusiadenus_responsio_ad_marcum_eugenicum", "title": "Joannes Plusiadenus (Josephus Methonensis), Responsio ad libellum Marci Eugenici", "col": 0, "pages": [511, 546], "kind": "sections", "cut": True},   # cols 1023-1094
        {"slug": "plusiadenus_canon_in_synodum_florentinam", "title": "Joannes Plusiadenus (Josephus Methonensis), Canon in synodum Florentinam", "col": 0, "pages": [547, 550], "kind": "sections"},   # cols 1095-1102
        {"slug": "plusiadenus_synaxarium_synodi_florentinae", "title": "Joannes Plusiadenus (Josephus Methonensis), Synaxarium synodi Florentinae", "col": 0, "pages": [550, 552], "kind": "sections", "cut": True, "start": "Ἡ ἁγία αὕτη καὶ μεγάλη σύνοδος γέγονεν"},   # cols 1101-1106
        {"slug": "plusiadenus_expositio_pro_synodo_florentina", "title": "Joannes Plusiadenus (Josephus Methonensis), Expositio pro sancta et oecumenica synodo Florentina", "col": 0, "pages": [554, 696], "kind": "sections"},   # cols 1109-1394
    ],
    160: [
        # PG 160: from the DCO column table and the Greek text of the first pages; Latin notices not included
        {"slug": "gregorius_mammas_apologia_contra_ephesii_confessionem", "title": "Gregorius Mammas, Apologia contra Ephesii confessionem", "col": 0, "pages": [12, 60], "kind": "sections"},   # cols 13-110
        {"slug": "gregorius_mammas_responsio_ad_epistolam_ephesii", "title": "Gregorius Mammas, Responsio ad epistolam encyclicam Marci Ephesii", "col": 0, "pages": [61, 109], "kind": "sections"},   # cols 111-204
        {"slug": "gregorius_mammas_ad_imperatorem_trapezuntium", "title": "Gregorius Mammas, Ad imperatorem Trapezuntium", "col": 0, "pages": [110, 131], "kind": "sections"},   # cols 205-248
        {"slug": "historia_patriarchica_excerptum_de_gennadio", "title": "Excerptum ex patriarchica Constantinopoleos historia de Gennadio", "col": 0, "pages": [162, 165], "kind": "sections"},   # cols 311-318
        {"slug": "gennadius_confessio_fidei_i", "title": "Gennadius Scholarius, Confessio fidei prior (dialogus)", "col": 0, "pages": [166, 172], "kind": "sections"},   # cols 319-332
        {"slug": "gennadius_confessio_fidei_ii", "title": "Gennadius Scholarius, Confessio fidei posterior", "col": 0, "pages": [183, 192], "kind": "sections"},   # cols 333-352
        {"slug": "gennadius_de_sacramentali_corpore", "title": "Gennadius Scholarius, Homilia de sacramentali corpore Christi", "col": 0, "pages": [192, 203], "kind": "sections", "cut": True},   # cols 351-374
        {"slug": "gennadius_alia_homilia_de_eucharistia", "title": "Gennadius Scholarius, De eodem argumento homilia altera", "col": 0, "pages": [204, 206], "kind": "sections"},   # cols 375-380
        {"slug": "scholarius_orationes_praefatio", "title": "Georgius Scholarius, Orationes in synodo Florentina habitae: praefatio", "col": 0, "pages": [207, 209], "kind": "sections"},   # cols 381-386
        {"slug": "scholarius_de_pace_et_auxilio_patriae", "title": "Georgius Scholarius, De pace deque ferendo patriae auxilio", "col": 0, "pages": [209, 221], "kind": "sections", "cut": True},   # cols 385-406
        {"slug": "scholarius_oratio_i", "title": "Georgius Scholarius, Oratio I ad synodum oecumenicam", "col": 0, "pages": [221, 237], "kind": "sections", "cut": True},   # cols 405-438
        {"slug": "scholarius_oratio_ii", "title": "Georgius Scholarius, Oratio II", "col": 0, "pages": [238, 254], "kind": "sections"},   # cols 439-476
        {"slug": "scholarius_oratio_iii", "title": "Georgius Scholarius, Oratio III", "col": 0, "pages": [254, 279], "kind": "sections", "cut": True},   # cols 475-526
        {"slug": "gennadius_precatio", "title": "Gennadius Scholarius, Precatio ad Dominum nostrum Jesum Christum", "col": 0, "pages": [10268, 280], "kind": "sections"},   # cols 525-528
        {"slug": "marcus_ephesius_verba_morientis_et_responsio_scholarii", "title": "Marcus Ephesius, Verba morientis ad Georgium Scholarium; Responsio Scholarii", "col": 0, "pages": [281, 285], "kind": "sections"},   # cols 529-538
        {"slug": "gennadius_de_praedestinatione_ad_josephum", "title": "Gennadius Scholarius, Epistola de praedestinatione ad Josephum exarchum", "col": 0, "pages": [285, 310], "kind": "sections", "cut": True},   # cols 537-566
        {"slug": "gennadius_de_deo_uno_in_trinitate", "title": "Gennadius Scholarius, De Deo in Trinitate uno adversus atheos et polytheistas", "col": 0, "pages": [311, 325], "kind": "sections"},   # cols 567-596
        {"slug": "scholarius_epistola_ad_plethonem", "title": "Georgius Scholarius, Epistola ad Plethonem", "col": 0, "pages": [327, 343], "kind": "sections"},   # cols 599-632
        {"slug": "gennadius_ad_josephum_exarchum", "title": "Gennadius Scholarius, Epistola ad Josephum exarchum de libro Gemisti", "col": 0, "pages": [344, 351], "kind": "sections"},   # cols 633-648
        {"slug": "gennadius_contra_acindynistas", "title": "Gennadius Scholarius, Responsio ad amicum contra Acindynistas", "col": 0, "pages": [352, 359], "kind": "sections"},   # cols 649-664
        {"slug": "scholarius_de_processione_spiritus_sancti", "title": "Georgius Scholarius, De processione Spiritus Sancti", "col": 0, "pages": [360, 384], "kind": "sections"},   # cols 665-714
        {"slug": "scholarius_de_additione_ad_symbolum", "title": "Georgius Scholarius, De additione ad Symbolum", "col": 0, "pages": [384, 393], "kind": "sections", "cut": True},   # cols 713-732
        {"slug": "scholarius_de_haeresi_simoniaca", "title": "Georgius Scholarius, De haeresi Simoniaca", "col": 0, "pages": [393, 396], "kind": "sections", "cut": True},   # cols 731-738
        {"slug": "scholarius_de_jejunio_sabbatino", "title": "Georgius Scholarius, De jejunio Sabbatino Latinorum", "col": 0, "pages": [396, 399], "kind": "sections", "cut": True},   # cols 737-744
        {"slug": "scholarius_ad_marcum_ephesi", "title": "Georgius Scholarius, Epistola ad Marcum Ephesi metropolitam; fragmenta", "col": 0, "pages": [399, 401], "kind": "sections", "cut": True},   # cols 743-748
        {"slug": "gennadius_et_notaras_epistolae_amoebaeae", "title": "Gennadius et Lucas Notaras, Epistolae amoebaeae", "col": 0, "pages": [401, 411], "kind": "sections", "cut": True},   # cols 747-768
        {"slug": "gennadius_expositio_inscriptionis_sepulcri_constantini", "title": "Gennadius Scholarius, Expositio litterarum in sepulcro Constantini Magni", "col": 0, "pages": [411, 412], "kind": "sections", "cut": True},   # cols 767-770
        {"slug": "charitonymus_laudatio_plethonis", "title": "Hieronymus Charitonymus, Laudatio Plethonis", "col": 0, "pages": [432, 435], "kind": "sections"},   # cols 805-812
        {"slug": "gregorius_monachus_monodia_in_plethonem", "title": "Gregorius monachus, Monodia in Plethonem", "col": 0, "pages": [435, 439], "kind": "sections", "cut": True},   # cols 811-820
        {"slug": "pletho_de_rebus_peloponnesiacis_i", "title": "Georgius Gemistus Pletho, De rebus Peloponnesiacis oratio I", "col": 0, "pages": [440, 449], "kind": "sections"},   # cols 821-840
        {"slug": "pletho_de_rebus_peloponnesiacis_ii", "title": "Georgius Gemistus Pletho, De rebus Peloponnesiacis oratio II", "col": 0, "pages": [450, 10438], "kind": "sections"},   # cols 841-866
        {"slug": "pletho_de_virtutibus", "title": "Georgius Gemistus Pletho, De virtutibus", "col": 0, "pages": [10438, 469], "kind": "sections", "cut": True, "start": "Ἀρετή ἐστιν ἕξις"},   # cols 865-882
        {"slug": "pletho_de_platonis_et_aristotelis_differentia", "title": "Georgius Gemistus Pletho, De Platonicae et Aristotelicae philosophiae differentia", "col": 0, "pages": [473, 492], "kind": "sections"},   # cols 889-934
        {"slug": "pletho_laudatio_funebris_cleopae", "title": "Georgius Gemistus Pletho, Laudatio funebris Cleopae", "col": 0, "pages": [497, 513], "kind": "sections"},   # cols 939-952
        {"slug": "pletho_laudatio_funebris_helenae", "title": "Georgius Gemistus Pletho, Laudatio funebris Helenae Palaeologinae", "col": 0, "pages": [513, 516], "kind": "sections", "cut": True},   # cols 951-958
        {"slug": "pletho_de_legibus_fragmenta", "title": "Georgius Gemistus Pletho, Fragmenta ex libro De legibus", "col": 0, "pages": [516, 524], "kind": "sections", "cut": True},   # cols 957-974
        {"slug": "pletho_zoroastreorum_et_platonicorum_dogmatum_compendium", "title": "Georgius Gemistus Pletho, Zoroastreorum et Platonicorum dogmatum compendium", "col": 0, "pages": [524, 524], "kind": "sections", "cut": True},   # cols 973-974
        {"slug": "pletho_contra_dogma_latinorum", "title": "Georgius Gemistus Pletho, Contra dogma Latinorum de processione Spiritus Sancti", "col": 0, "pages": [525, 537], "kind": "sections"},   # cols 975-980
        {"slug": "pletho_contra_scholarium_pro_platone", "title": "Georgius Gemistus Pletho, Contra Scholarii defensionem Aristotelis", "col": 0, "pages": [538, 557], "kind": "sections"},   # cols 981-1020
        {"slug": "camariota_synopsis_rhetoricae", "title": "Matthaeus Camariota, Synopsis rhetoricae", "col": 0, "pages": [558, 579], "kind": "sections"},   # cols 1021-1060
        {"slug": "camariota_lamentatio_de_cpoli_capta", "title": "Matthaeus Camariota, Lamentatio de Constantinopoli capta", "col": 0, "pages": [579, 584], "kind": "sections", "cut": True, "start": "Οὐ θρηνήσω μου"},   # cols 1059-1070
        {"slug": "marcus_eugenicus_de_corpore_et_sanguine_christi", "title": "Marcus Eugenicus, De corpore et sanguine Christi", "col": 0, "pages": [589, 594], "kind": "sections"},   # cols 1079-1090
        {"slug": "marcus_eugenicus_epistolae", "title": "Marcus Eugenicus, Epistolae ad Georgium Scholarium, ad Theophanem; De additamento in Symbolo; epigrammata", "col": 0, "pages": [595, 601], "kind": "sections"},   # cols 1091-1104
        {"slug": "gennadius_de_divina_providentia_i", "title": "Gennadius Scholarius, De divina providentia et praedestinatione liber I", "col": 0, "pages": [602, 612], "kind": "sections"},   # cols 1105-1126
        {"slug": "gennadius_de_divina_providentia_iii", "title": "Gennadius Scholarius, De divina providentia liber III", "col": 0, "pages": [612, 618], "kind": "sections", "cut": True},   # cols 1125-1138
        {"slug": "gennadius_de_divina_providentia_iv", "title": "Gennadius Scholarius, De divina providentia liber IV", "col": 0, "pages": [618, 624], "kind": "sections", "cut": True},   # cols 1137-1150
        {"slug": "gennadius_de_divina_providentia_v", "title": "Gennadius Scholarius, De divina providentia liber V", "col": 0, "pages": [624, 627], "kind": "sections", "cut": True},   # cols 1149-1156
        {"slug": "gennadius_de_christi_humanatione", "title": "Gennadius Scholarius, De Christi humanatione", "col": 0, "pages": [628, 630], "kind": "sections"},   # cols 1157-1162
        {"slug": "marcus_eugenicus_expositio_officii_ecclesiastici", "title": "Marcus Eugenicus, Expositio officii ecclesiastici", "col": 0, "pages": [631, 646], "kind": "sections"},   # cols 1163-1194
        {"slug": "marcus_eugenicus_de_vitae_termino", "title": "Marcus Eugenicus, Epistola de vitae termino ad Isidorum", "col": 0, "pages": [646, 649], "kind": "sections", "cut": True},   # cols 1193-1200
        {"slug": "nicolaus_v_epistola_ad_constantinum", "title": "Nicolaus V papa, Epistola ad Constantinum Palaeologum (Graece)", "col": 0, "pages": [650, 655], "kind": "sections"},   # cols 1201-1212
    ],
    161: [
        # PG 161: from the DCO column table and the Greek text of the first pages; Latin notices and Latin-only pieces not included
        {"slug": "apostolius_oratio_funebris_in_bessarionem", "title": "Michael Apostolius, Oratio funebris in Bessarionem (Roman column numbers CXXVII-CXL)", "col": 0, "pages": [66, 72], "kind": "sections"},   # cols CXXVII-CXL
        {"slug": "scholarius_responsio_ad_syllogismos_marci", "title": "Georgius Scholarius, Responsio ad syllogismos Marci Ephesii", "col": 0, "pages": [86, 149], "kind": "sections"},   # cols 9-138
        {"slug": "bessarion_refutatio_syllogismorum_marci", "title": "Bessarion, Refutatio syllogismorum Marci Ephesii", "col": 0, "pages": [149, 202], "kind": "sections", "cut": True},   # cols 137-244
        {"slug": "bessarion_apologia_inscriptionum_vecci", "title": "Bessarion, Apologia inscriptionum Joannis Vecci adversus Palamam", "col": 0, "pages": [202, 224], "kind": "sections", "cut": True},   # cols 243-288
        {"slug": "planudes_syllogismi_cum_refutatione", "title": "Maximus Planudes, Syllogismi de processione Spiritus Sancti, cum refutationibus Demetrii Cydonii et Bessarionis", "col": 0, "pages": [235, 239], "kind": "sections"},   # cols 309-318
        {"slug": "bessarion_ad_alexium_lascarin", "title": "Bessarion, De processione Spiritus Sancti ad Alexium Lascarin Philanthropinum", "col": 0, "pages": [241, 283], "kind": "sections"},   # cols 321-406
        {"slug": "bessarion_epistola_encyclica", "title": "Bessarion, Epistola encyclica ad Graecos", "col": 0, "pages": [305, 321], "kind": "sections"},   # cols 449-482
        {"slug": "bessarion_epitome_asceticorum_basilii", "title": "Bessarion, Epitome asceticorum S. Basilii", "col": 0, "pages": [343, 345], "kind": "sections"},   # cols 525-530
        {"slug": "bessarion_oratio_ad_synodum", "title": "Bessarion, Oratio (concio) in synodo habita", "col": 0, "pages": [346, 351], "kind": "sections"},   # cols 531-542
        {"slug": "bessarion_oratio_dogmatica_de_unione", "title": "Bessarion, Oratio dogmatica pro unione", "col": 0, "pages": [352, 386], "kind": "sections"},   # cols 543-612
        {"slug": "bessarion_in_obitum_theodorae", "title": "Bessarion, In obitum Theodorae Augustae", "col": 0, "pages": [391, 391], "kind": "sections"},   # cols 621-622
        {"slug": "bessarion_epistolae", "title": "Bessarion, Epistolae", "col": 0, "pages": [419, 453], "kind": "sections"},   # cols 677-746
        {"slug": "georgius_trapezuntius_de_processione", "title": "Georgius Trapezuntius, De processione Spiritus Sancti", "col": 0, "pages": [465, 494], "kind": "sections"},   # cols 769-828
        {"slug": "georgius_trapezuntius_de_una_ecclesia", "title": "Georgius Trapezuntius, De processione Spiritus Sancti et de una sancta catholica Ecclesia", "col": 0, "pages": [495, 514], "kind": "sections"},   # cols 829-868
        {"slug": "georgius_trapezuntius_ad_imperatorem", "title": "Georgius Trapezuntius, Ad imperatorem ut in Italiam ad synodum proficiscatur", "col": 0, "pages": [528, 534], "kind": "sections"},   # cols 895-908
        {"slug": "lascaris_epistola_ad_gatum", "title": "Constantinus Lascaris, Epistola ad Joannem Gatum", "col": 0, "pages": [537, 538], "kind": "sections"},   # cols 913-916
        {"slug": "lascaris_gesta_petri_et_pauli", "title": "Gesta sanctorum apostolorum Petri et Pauli (ed. Constantinus Lascaris)", "col": 0, "pages": [545, 546], "kind": "sections"},   # cols 929-932
        {"slug": "lascaris_prooemium_grammaticae", "title": "Constantinus Lascaris, Prooemium ad libros de grammatica", "col": 0, "pages": [546, 550], "kind": "sections", "cut": True},   # cols 931-940
        {"slug": "lascaris_de_quinto_smyrnaeo", "title": "Constantinus Lascaris, Epistola ad Ximenium et argumenta librorum Quinti Smyrnaei", "col": 0, "pages": [550, 555], "kind": "sections", "cut": True},   # cols 939-950
        {"slug": "lascaris_de_poeta", "title": "Constantinus Lascaris, De poeta; epistolae ad discipulos", "col": 0, "pages": [556, 558], "kind": "sections"},   # cols 951-956
        {"slug": "lascaris_epistolae_familiares", "title": "Constantinus Lascaris, Epistolae familiares; carmina parentalia", "col": 0, "pages": [559, 565], "kind": "sections"},   # cols 957-970
        {"slug": "theodorus_gaza_laudatio_canis", "title": "Theodorus Gaza, Laudatio canis", "col": 0, "pages": [573, 579], "kind": "sections"},   # cols 985-998
        {"slug": "theodorus_gaza_de_origine_turcarum", "title": "Theodorus Gaza, De origine Turcarum", "col": 0, "pages": [579, 583], "kind": "sections", "cut": True},   # cols 997-1006
        {"slug": "theodorus_gaza_epistolae", "title": "Theodorus Gaza, Epistolae", "col": 0, "pages": [583, 587], "kind": "sections", "cut": True},   # cols 1007-1014
        {"slug": "callistus_epistola_ad_georgium_disypatum", "title": "Andronicus Callistus, Epistola ad Georgium Palaeologum Disypatum", "col": 0, "pages": [589, 590], "kind": "sections"},   # cols 1017-1020
        {"slug": "novellae_imperatorum_constantinopolitanorum", "title": "Imperatorum Constantinopolitanorum Novellae constitutiones", "col": 0, "pages": [591, 646], "kind": "sections"},   # cols 1021-1132
        {"slug": "callistus_monodia_de_constantinopoli_capta", "title": "Andronicus Callistus, Monodia de Constantinopoli capta", "col": 0, "pages": [646, 651], "kind": "sections", "cut": True},   # cols 1131-1142
    ],
    101: [
        # PG 101: Photius I (from Migne's column table and the running heads; the Latin prolegomena, Stewart's dissertation (Latin) and the indices not included)
        {"slug": "amphilochia_q1_36", "title": "Photius, Amphilochia, quaestiones I-XXXVI", "col": 0, "pages": [45, 154], "kind": "sections"},
        {"slug": "amphilochia_q37_80", "title": "Photius, Amphilochia, quaestiones XXXVII-LXXX", "col": 0, "pages": [154, 294], "kind": "sections", "cut": True},
        {"slug": "amphilochia_q81_136", "title": "Photius, Amphilochia, quaestiones LXXXI-CXXXVI", "col": 0, "pages": [296, 405], "kind": "sections"},
        {"slug": "amphilochia_q137_147_in_categorias", "title": "Photius, Amphilochia, quaestiones CXXXVII-CXLVII (in Aristotelis Categorias)", "col": 0, "pages": [406, 432], "kind": "sections"},
        {"slug": "amphilochia_q148_324", "title": "Photius, Amphilochia, quaestiones CXLVIII-CCCXXIV", "col": 0, "pages": [432, 624], "kind": "sections", "cut": True},
        {"slug": "fragmenta_in_evangelia_et_paulum", "title": "Photius, Fragmenta in Matthaeum, Marcum, Lucam, Joannem et in Epistolas S. Pauli (ex catenis)", "col": 0, "pages": [633, 666], "kind": "sections"},
        {"slug": "amphilochia_supplementum", "title": "Photius, Supplementum ad Quaestiones Amphilochianas", "col": 0, "pages": [677, 694], "kind": "sections"},
    ],
    102: [
        # PG 102: Photius II (from Migne's column table and the running heads; Wolf's and Hergenroether's prefaces and animadversions, Mai's notes and the indices not included)
        {"slug": "contra_manichaeos", "title": "Photius, Contra Manichaeos libri IV", "col": 0, "pages": [8, 144], "kind": "sections"},
        {"slug": "mystagogia_de_spiritu_sancto", "title": "Photius, Mystagogia de Spiritu Sancto", "col": 0, "pages": [152, 210], "kind": "sections"},
        {"slug": "contra_romanos_libellus", "title": "Photius, Libellus contra veteris Romae asseclas (Spiritum Sanctum ex solo Patre procedere), with its second part", "col": 0, "pages": [210, 214], "kind": "sections", "cut": True},
        {"slug": "homiliae_et_carmina", "title": "Photius, Homiliae I-IV; Carmina (Sticheron in S. Methodium, Odae in Basilium imperatorem)", "col": 0, "pages": [290, 309], "kind": "sections"},
        {"slug": "epistolae", "title": "Photius, Epistolae libri III", "col": 0, "pages": [309, 521], "kind": "sections", "cut": True},
    ],
    103: [
        # PG 103: Photius III, Bibliotheca, codd. 1-249 (from Migne's column table and the running heads; split by codices; the Latin prolegomena and indices not included)
        {"slug": "bibliotheca_cod_1_59", "title": "Photius, Bibliotheca (Myriobiblon), epistola ad Tarasium and codd. 1-59", "col": 0, "pages": [25, 75], "kind": "sections"},
        {"slug": "bibliotheca_cod_60_119", "title": "Photius, Bibliotheca, codd. 60-119", "col": 0, "pages": [75, 237], "kind": "sections", "cut": True},
        {"slug": "bibliotheca_cod_120_185", "title": "Photius, Bibliotheca, codd. 120-185", "col": 0, "pages": [237, 309], "kind": "sections", "cut": True},
        {"slug": "bibliotheca_cod_186_222", "title": "Photius, Bibliotheca, codd. 186-222", "col": 0, "pages": [309, 461], "kind": "sections", "cut": True},
        {"slug": "bibliotheca_cod_223_230", "title": "Photius, Bibliotheca, codd. 223-230", "col": 0, "pages": [461, 603], "kind": "sections", "cut": True},
        {"slug": "bibliotheca_cod_231_249", "title": "Photius, Bibliotheca, codd. 231-249", "col": 0, "pages": [603, 861], "kind": "sections", "cut": True},
    ],
    104: [
        # PG 104: Photius IV, Peter of Sicily, Peter of Argos, Bartholomew of Edessa (from Migne's column table and the running heads; Hoeschel's notes, Latin notices and the indices not included)
        {"slug": "photius_bibliotheca_cod_250_280", "title": "Photius, Bibliotheca, codd. 250-280", "col": 0, "pages": [9, 186], "kind": "sections"},
        {"slug": "photius_syntagma_et_nomocanon", "title": "Photius, Syntagma canonum et Nomocanon XIV titulorum", "col": 0, "pages": [224, 676], "kind": "sections"},
        {"slug": "photius_interrogationes_decem", "title": "Photius, Interrogationes decem cum totidem responsionibus", "col": 0, "pages": [676, 682], "kind": "sections", "cut": True},
        {"slug": "petrus_siculus_historia_manichaeorum", "title": "Petrus Siculus, Historia utilis et refutatio haeresis Manichaeorum (Paulicianorum)", "col": 0, "pages": [686, 719], "kind": "sections"},
        {"slug": "petrus_siculus_sermones", "title": "Petrus Siculus, Sermones I-III adversus Manichaeos", "col": 0, "pages": [719, 753], "kind": "sections", "cut": True},
        {"slug": "petrus_argivus_orationes", "title": "Petrus Argivus, Oratio de conceptione S. Annae; Oratio funebris in S. Athanasium Methonensem", "col": 0, "pages": [754, 769], "kind": "sections"},
        {"slug": "bartholomaeus_edessenus_confutatio", "title": "Bartholomaeus Edessenus, Confutatio Agareni; Confutatio Muhammedis", "col": 0, "pages": [770, 808], "kind": "sections"},
    ],
    97: [
        # PG 97: Joannes Malalas, Andreas Cretensis, Theodorus Abucara (from Migne's column table and the running heads; Latin prolegomena, Bentley's letter and the indices not included)
        {"slug": "chronologica_anonymi", "title": "Chronologica anonymi (Excerpta chronologica, printed before Malalas)", "col": 0, "pages": [45, 56], "kind": "sections"},
        {"slug": "malalas_chronographia", "title": "Joannes Malalas, Chronographia (libri II-XVIII)", "col": 0, "pages": [57, 393], "kind": "sections"},
        {"slug": "andreas_orationes", "title": "Andreas Cretensis, Orationes (homiliae) I-XXI", "col": 0, "pages": [439, 723], "kind": "sections"},
        {"slug": "andreas_de_imaginibus_computus", "title": "Andreas Cretensis, De sanctis imaginibus; Computus paschalis", "col": 0, "pages": [723, 725], "kind": "sections", "cut": True},
        {"slug": "andreas_canones_annae_mariae", "title": "Andreas Cretensis, Canones in conceptionem S. Annae et in nativitatem B. Mariae", "col": 0, "pages": [725, 739], "kind": "sections", "cut": True},
        {"slug": "andreas_magnus_canon", "title": "Andreas Cretensis, Magnus canon", "col": 0, "pages": [739, 767], "kind": "sections", "cut": True},
        {"slug": "andreas_canones_triodia_idiomela", "title": "Andreas Cretensis, Canon in Lazarum, Triodia majoris hebdomadae, Canon in mediam Pentecosten, Idiomela", "col": 0, "pages": [767, 793], "kind": "sections", "cut": True},
        {"slug": "andreas_iambi_ad_agathonem", "title": "Andreas Cretensis, Iambi ad Agathonem", "col": 0, "pages": [793, 797], "kind": "sections", "cut": True, "start": "Τοῦ ἀγιωτάτου ἀρχιεπισκόπου Κρήτης· Ἴαμβοι,"},
        {"slug": "theodorus_abucara_opuscula", "title": "Theodorus Abucara, Opuscula", "col": 0, "pages": [805, 922], "kind": "sections"},
    ],
    98: [
        # PG 98: Germanus I CP, Cosmas Hierosolymitanus, Gregorius Agrigentinus, Tarasius and others (from Migne's column table and the running heads; Latin-only pieces (Vita Germani, Epistola ad Armenios, Vita Tarasii), notices and indices not included)
        {"slug": "germanus_de_imagine_romana", "title": "Germanus CP (attributed), De imagine dicta Romana (ex anonymo)", "col": 0, "pages": [22, 24], "kind": "sections"},
        {"slug": "germanus_de_synodis_et_haeresibus", "title": "Germanus CP, Narratio de synodis et haeresibus", "col": 0, "pages": [24, 49], "kind": "sections", "cut": True},
        {"slug": "germanus_de_vitae_termino", "title": "Germanus CP, De vitae termino", "col": 0, "pages": [49, 71], "kind": "sections", "cut": True},
        {"slug": "germanus_epistolae_dogmaticae", "title": "Germanus CP, Epistolae dogmaticae I-IV", "col": 0, "pages": [88, 125], "kind": "sections"},
        {"slug": "germanus_orationes", "title": "Germanus CP, Orationes I-IX", "col": 0, "pages": [125, 206], "kind": "sections", "cut": True},
        {"slug": "germanus_historia_mystica", "title": "Germanus CP, Rerum ecclesiasticarum contemplatio (Historia mystica); Hymnus in Deiparam", "col": 0, "pages": [206, 242], "kind": "sections", "cut": True},
        {"slug": "cosmas_hymni", "title": "Cosmas Hierosolymitanus (Melodus), Hymni (canones) et odae aliae; Scholia in S. Gregorium Nazianzenum", "col": 0, "pages": [244, 277], "kind": "sections"},
        {"slug": "gregorius_agrigentinus_vita", "title": "Leontius monachus, Vita S. Gregorii Agrigentini", "col": 0, "pages": [289, 402], "kind": "sections"},
        {"slug": "gregorius_agrigentinus_in_ecclesiasten", "title": "Gregorius Agrigentinus, Explanatio super Ecclesiasten libri X", "col": 0, "pages": [415, 637], "kind": "sections"},
        {"slug": "anonymus_becuccianus_dogmata", "title": "Anonymus Becuccianus, Dogmata catholica SS. Apostolorum", "col": 0, "pages": [661, 676], "kind": "sections"},
        {"slug": "pantaleon_sermones", "title": "Pantaleon diaconus CP, Sermones I-V", "col": 0, "pages": [678, 692], "kind": "sections"},
        {"slug": "adrianus_isagoge", "title": "Adrianus monachus, Isagoge ad sacras Scripturas", "col": 0, "pages": [692, 712], "kind": "sections", "cut": True},
        {"slug": "epiphanius_catanensis_sermo", "title": "Epiphanius diaconus Catanensis, Sermo laudatorius (in synodo Nicaena II)", "col": 0, "pages": [713, 723], "kind": "sections"},
        {"slug": "pachomius_monachus", "title": "Pachomius monachus, De divinarum Scripturarum utilitate; De Cartanitis haereticis; Prologus in grammaticam", "col": 0, "pages": [723, 740], "kind": "sections", "cut": True},
        {"slug": "philotheus_ascetica", "title": "Philotheus monachus, Ascetica (fragmentum)", "col": 0, "pages": [741, 742], "kind": "sections"},
        {"slug": "tarasius_opera", "title": "Tarasius CP, Apologeticus ad populum, Epistolae, Homilia in Praesentationem Deiparae", "col": 0, "pages": [768, 816], "kind": "sections"},
    ],
    99: [
        # PG 99: Theodorus Studita (from Migne's column table and the running heads; the Latin prolegomena, the Latin Parva catechesis (cols. 506-687), notices and indices not included)
        {"slug": "vita_a_michaele", "title": "Michael monachus, Vita S. Theodori Studitae", "col": 0, "pages": [59, 118], "kind": "sections"},
        {"slug": "vita_altera", "title": "Vita S. Theodori Studitae altera", "col": 0, "pages": [119, 166], "kind": "sections"},
        {"slug": "antirrhetici_iii", "title": "Theodorus Studita, Antirrhetici adversus iconomachos tres", "col": 0, "pages": [166, 220], "kind": "sections", "cut": True},
        {"slug": "refutatio_poematum_iconomachorum", "title": "Theodorus Studita, Refutatio et subversio impiorum poematum (iconomachorum)", "col": 0, "pages": [220, 241], "kind": "sections", "cut": True},
        {"slug": "problemata_et_capita_adversus_iconomachos", "title": "Theodorus Studita, Problemata ad iconomachos; Adversus iconomachos capita VII; Oratio adversus iconomachos; Epistolae ad Theophilum et ad Platonem", "col": 0, "pages": [241, 255], "kind": "sections", "cut": True},
        {"slug": "orationes", "title": "Theodorus Studita, Orationes I-XIII (with the laudations of Plato and Theoctista)", "col": 0, "pages": [346, 454], "kind": "sections"},
        {"slug": "epistolae", "title": "Theodorus Studita, Epistolae (libri I-II) and indiculus epistolarum", "col": 0, "pages": [454, 843], "kind": "sections", "cut": True},
        {"slug": "opuscula_monastica", "title": "Theodorus Studita, Capitula IV, Scholion in Basilii Ascetica, Explicatio liturgiae praesanctificatorum, Catechesis chronica, Constitutiones Studitanae, Canones de confessione, Quaestiones, Poenae monasteriales", "col": 0, "pages": [843, 881], "kind": "sections", "cut": True},
        {"slug": "canones_et_iambi", "title": "Theodorus Studita, Canones (in adorationem crucis, in erectionem imaginum), Iambi de variis argumentis, Sermo in dominica IV jejunii", "col": 0, "pages": [881, 909], "kind": "sections", "cut": True},
        {"slug": "testamentum", "title": "Theodorus Studita, Testamentum", "col": 0, "pages": [909, 915], "kind": "sections", "cut": True},
        {"slug": "naucratius_encyclica", "title": "Naucratius, Encyclica de obitu S. Theodori Studitae", "col": 0, "pages": [915, 930], "kind": "sections", "cut": True},
    ],
    100: [
        # PG 100: Nicephorus I CP, Stephanus diaconus, Procopius, Gregorius Decapolita, Christophorus Alexandrinus, Methodius I, Georgius Nicomediensis (from Migne's column table and the running heads; Latin notices and prefaces, Theophanes' Oratio de exsilio Nicephori and the Latin pieces of Methodius (printed in Latin only) and the indices not included)
        {"slug": "ignatius_vita_nicephori", "title": "Ignatius diaconus, Vita S. Nicephori", "col": 0, "pages": [25, 94], "kind": "sections"},
        {"slug": "nicephorus_epistola_ad_leonem", "title": "Nicephorus CP, Epistola ad Leonem III papam", "col": 0, "pages": [99, 115], "kind": "sections"},
        {"slug": "nicephorus_antirrhetici", "title": "Nicephorus CP, Antirrhetici I-III adversus Constantinum Copronymum", "col": 0, "pages": [117, 295], "kind": "sections"},
        {"slug": "nicephorus_apologeticus", "title": "Nicephorus CP, Apologeticus pro sacris imaginibus", "col": 0, "pages": [295, 457], "kind": "sections", "cut": True},
        {"slug": "nicephorus_apologeticus_minor_canones", "title": "Nicephorus CP, Apologeticus minor; Demonstratio altera de sanctis imaginibus; Canones aliquot (cum appendice)", "col": 0, "pages": [457, 474], "kind": "sections", "cut": True},
        {"slug": "nicephorus_breviarium", "title": "Nicephorus CP, Breviarium historicum (Protheoria, Synopsis chronologica, Breviarium de rebus gestis post Mauricium)", "col": 0, "pages": [525, 540], "kind": "sections"},
        {"slug": "nicephorus_chronographia", "title": "Nicephorus CP, Chronographia brevis; Epistolae ad Theodosium monachum", "col": 0, "pages": [543, 586], "kind": "sections"},
        {"slug": "stephanus_vita_stephani_junioris", "title": "Stephanus diaconus CP, Vita S. Stephani junioris", "col": 0, "pages": [587, 646], "kind": "sections"},
        {"slug": "procopius_encomium_marci", "title": "Procopius diaconus, Encomium in S. Marcum apostolum", "col": 0, "pages": [646, 652], "kind": "sections", "cut": True},
        {"slug": "gregorius_decapolita_sermo", "title": "Gregorius Decapolita, Sermo historicus", "col": 0, "pages": [653, 659], "kind": "sections"},
        {"slug": "christophorus_homilia", "title": "Christophorus Alexandrinus, Homilia (cui vita humana sit similis)", "col": 0, "pages": [660, 668], "kind": "sections"},
        {"slug": "vita_methodii", "title": "Vita S. Methodii (auctore coaevo); Analecta", "col": 0, "pages": [674, 685], "kind": "sections"},
        {"slug": "methodius_opera", "title": "Methodius CP, Martyrium S. Dionysii, Epistolae, De iis qui abnegarunt", "col": 0, "pages": [698, 714], "kind": "sections"},
        {"slug": "georgius_nicomediensis_orationes", "title": "Georgius Nicomediensis, Orationes I-X; Idiomela", "col": 0, "pages": [720, 817], "kind": "sections"},
    ],
    91: [
        # S. Maximus Confessor II (from the running heads and the Greek titles)
        {"slug": "opuscula_theologica_et_polemica", "title": "S. Maximus, Opuscula theologica et polemica", "col": 0, "pages": [11, 161], "kind": "sections"},
        {"slug": "disputatio_cum_pyrrho", "title": "S. Maximus, Disputatio cum Pyrrho", "col": 0, "pages": [162, 199], "kind": "sections"},
        {"slug": "epistolae", "title": "S. Maximus, Epistolae", "col": 0, "pages": [200, 351], "kind": "sections"},
        {"slug": "mystagogia", "title": "S. Maximus, Mystagogia", "col": 0, "pages": [351, 387], "kind": "sections", "cut": True},
        {"slug": "loci_communes", "title": "S. Maximus, Loci communes (capita theologica)", "col": 0, "pages": [387, 541], "kind": "sections", "cut": True},
        {"slug": "expositio_fidei_latinorum", "title": "Expositio fidei Latinorum (appended)", "col": 0, "pages": [541, 546], "kind": "sections", "cut": True},
        {"slug": "ambigua", "title": "S. Maximus, Ambigua (de variis difficilibus locis Dionysii et Gregorii, ad Thomam et ad Joannem)", "col": 0, "pages": [546, 752], "kind": "sections", "cut": True},
        {"slug": "thalassius_de_caritate", "title": "Thalassius abbas, De caritate et continentia centuriae IV", "col": 0, "pages": [752, 779], "kind": "sections", "cut": True},
        {"slug": "theodorus_raithensis", "title": "Theodorus Raithensis, Praeparatio (de incarnatione)", "col": 0, "pages": [780, 806], "kind": "sections"},
    ],
    92: [
        # Chronicon paschale, Georgius Pisida and others (from the running heads and the Greek titles; Du Cange's Latin notes and Rader's notes not included)
        {"slug": "chronicon_paschale", "title": "Chronicon paschale", "col": 0, "pages": [62, 708], "kind": "sections"},
        {"slug": "pisida_expeditio_persica", "title": "Georgius Pisida, De expeditione Heraclii imperatoris contra Persas", "col": 0, "pages": [733, 768], "kind": "sections"},
        {"slug": "pisida_bellum_avaricum", "title": "Georgius Pisida, Bellum Avaricum", "col": 0, "pages": [768, 785], "kind": "sections", "cut": True},
        {"slug": "pisida_heraclias", "title": "Georgius Pisida, Heraclias", "col": 0, "pages": [785, 803], "kind": "sections", "cut": True},
        {"slug": "hymnus_acathistus", "title": "Hymnus acathistus", "col": 0, "pages": [804, 822], "kind": "sections"},
        {"slug": "pisida_in_resurrectionem", "title": "Georgius Pisida, In sanctam Christi resurrectionem", "col": 0, "pages": [823, 829], "kind": "sections"},
        {"slug": "pisida_hexaemeron", "title": "Georgius Pisida, Hexaemeron (de opificio mundi)", "col": 0, "pages": [829, 965], "kind": "sections"},
        {"slug": "pisida_de_vanitate_vitae", "title": "Georgius Pisida, De vanitate vitae", "col": 0, "pages": [967, 987], "kind": "sections"},
        {"slug": "pisida_contra_severum", "title": "Georgius Pisida, Contra impium Severum Antiochenum", "col": 0, "pages": [987, 1026], "kind": "sections", "cut": True},
        {"slug": "pisida_vita_anastasii", "title": "Georgius Pisida, Vita et martyrium S. Anastasii Persae", "col": 0, "pages": [1026, 1063], "kind": "sections", "cut": True},
        {"slug": "tzetzes_exegesis", "title": "Ex Isaacii Tzetzae exegesi (fragmentum)", "col": 0, "pages": [1063, 1076], "kind": "sections", "cut": True},
    ],
    93: [
        # Olympiodorus, Hesychius Hierosolymitanus, Leontius Neapolitanus (from the running heads and the Greek titles; Hesychius In Leviticum is Latin only and not included)
        {"slug": "olympiodorus_in_job", "title": "Olympiodorus Alexandrinus, Commentarii in beatum Job", "col": 0, "pages": [13, 244], "kind": "sections"},
        {"slug": "olympiodorus_in_ecclesiasten", "title": "Olympiodorus Alexandrinus, Commentarii in Ecclesiasten", "col": 0, "pages": [245, 320], "kind": "sections"},
        {"slug": "olympiodorus_in_jeremiam", "title": "Olympiodorus Alexandrinus, Fragmenta in Jeremiam, Baruch et Threnos", "col": 0, "pages": [321, 397], "kind": "sections"},
        {"slug": "hesychius_fragmenta_in_psalmos", "title": "Hesychius Hierosolymitanus, Fragmenta in Psalmos", "col": 0, "pages": [596, 676], "kind": "sections"},
        {"slug": "hesychius_in_xii_prophetas", "title": "Hesychius Hierosolymitanus, In XII prophetas minores (capita)", "col": 0, "pages": [676, 702], "kind": "sections", "cut": True, "start": "Ἔστι μὲν ἀρχαῖον τοῦτο τοῖς θεοφόροις τὸ σποῦ"},
        {"slug": "hesychius_quaestiones", "title": "Hesychius Hierosolymitanus, Collectio difficultatum et solutionum", "col": 0, "pages": [702, 730], "kind": "sections", "cut": True, "start": "Τίνι λόγῳ ἀρξάμενος ὁ Μάρκος καὶ εἰπων, Ἀρχὶ"},
        {"slug": "hesychius_sermones", "title": "Hesychius Hierosolymitanus, Sermones", "col": 0, "pages": [731, 746], "kind": "sections"},
        {"slug": "hesychius_de_temperantia", "title": "Hesychius presbyter, De temperantia et virtute centuriae", "col": 0, "pages": [746, 778], "kind": "sections", "cut": True, "start": "Πρὸς Θεόδουλον λόγος ψυχωφελὴς περὶ Νήψεως"},
        {"slug": "hesychius_martyrium_longini", "title": "Hesychius Hierosolymitanus, Martyrium S. Longini", "col": 0, "pages": [779, 786], "kind": "sections"},
        {"slug": "leontius_sermo_in_symeonem", "title": "Leontius Neapolitanus, Sermo in Symeonem", "col": 0, "pages": [789, 815], "kind": "sections"},
        {"slug": "leontius_vita_symeonis_sali", "title": "Leontius Neapolitanus, Vita S. Symeonis Sali", "col": 0, "pages": [841, 896], "kind": "sections"},
    ],
    861: [
        # PG 86, pars I (from the running heads and the Greek titles; Latin pieces (Joannes Maxentius) not included)
        {"slug": "timotheus_de_receptione", "title": "Timotheus presbyter CP, De iis qui ad Ecclesiam accedunt", "col": 0, "pages": [12, 43], "kind": "sections"},
        {"slug": "theodorus_lector_historia", "title": "Theodorus Lector, Excerpta ex historia ecclesiastica", "col": 0, "pages": [100, 138], "kind": "sections"},
        {"slug": "timotheus_hierosol_in_symeonem", "title": "Timotheus Hierosolymitanus, Oratio in Symeonem", "col": 0, "pages": [139, 146], "kind": "sections"},
        {"slug": "dialogus_timothei_et_aquilae", "title": "Dialogus Timothei christiani et Aquilae judaei", "col": 0, "pages": [146, 148], "kind": "sections", "cut": True},
        {"slug": "timotheus_antioch_in_crucem", "title": "Timotheus Antiochenus, In crucem et transfigurationem", "col": 0, "pages": [148, 156], "kind": "sections", "cut": True},
        {"slug": "timotheus_alexandrinus", "title": "Timotheus Alexandrinus, fragmenta", "col": 0, "pages": [156, 165], "kind": "sections", "cut": True},
        {"slug": "eusebius_alexandrinus_sermones", "title": "Eusebius Alexandrinus, Sermones", "col": 0, "pages": [168, 252], "kind": "sections"},
        {"slug": "eusebius_emesenus", "title": "Eusebius Emesenus, Orationes et fragmenta", "col": 0, "pages": [254, 302], "kind": "sections"},
        {"slug": "gregentius_leges_homeritarum", "title": "Gregentius Taphrensis, Leges Homeritarum", "col": 0, "pages": [304, 330], "kind": "sections"},
        {"slug": "gregentius_disputatio", "title": "Gregentius Taphrensis, Disputatio cum Herbano judaeo", "col": 0, "pages": [331, 411], "kind": "sections"},
        {"slug": "epiphanius_cp_sententia", "title": "Epiphanius Constantinopolitanus, Sententia synodi contra Severum", "col": 0, "pages": [412, 420], "kind": "sections"},
        {"slug": "isaac_syrus", "title": "Isaac Syrus, De cogitationibus", "col": 0, "pages": [463, 466], "kind": "sections"},
        {"slug": "barsanuphius_doctrina", "title": "Barsanuphius, Doctrina", "col": 0, "pages": [466, 477], "kind": "sections", "cut": True},
        {"slug": "eustathius_monachus_epistola", "title": "Eustathius monachus, Epistola ad Timotheum scholasticum de duabus naturis", "col": 0, "pages": [477, 497], "kind": "sections", "cut": True},
        {"slug": "justinianus_imperator", "title": "Justinianus imperator, Scripta (edicta, epistolae, constitutiones)", "col": 0, "pages": [499, 614], "kind": "sections"},
        {"slug": "agapetus_capitula", "title": "Agapetus diaconus, Capitula admonitoria ad Justinianum", "col": 0, "pages": [614, 629], "kind": "sections", "cut": True},
        {"slug": "leontius_de_sectis", "title": "Leontius Byzantinus (scholasticus), De sectis", "col": 0, "pages": [629, 666], "kind": "sections", "cut": True},
        {"slug": "leontius_contra_nestorianos_et_eutychianos", "title": "Leontius Byzantinus, Contra Nestorianos et Eutychianos libri III", "col": 0, "pages": [666, 736], "kind": "sections", "cut": True},
        {"slug": "leontius_hierosol_adversus_nestorianos", "title": "Leontius Hierosolymitanus, Adversus Nestorianos", "col": 0, "pages": [736, 931], "kind": "sections", "cut": True},
    ],
    862: [
        # PG 86, pars II (from the running heads and the Greek titles; Latin notes not included)
        {"slug": "leontius_contra_monophysitas", "title": "Leontius Hierosolymitanus, Contra Monophysitas (aporiae)", "col": 0, "pages": [11, 77], "kind": "sections"},
        {"slug": "leontius_capita_contra_severum", "title": "Leontius Byzantinus, Triginta capita contra Severum", "col": 0, "pages": [77, 84], "kind": "sections", "cut": True},
        {"slug": "leontius_epilysis", "title": "Leontius Byzantinus, Epilysis (solutio argumentorum Severi)", "col": 0, "pages": [84, 100], "kind": "sections", "cut": True},
        {"slug": "leontius_adversus_fraudes_apollinaristarum", "title": "Leontius Byzantinus, Adversus fraudes Apollinaristarum", "col": 0, "pages": [100, 134], "kind": "sections", "cut": True},
        {"slug": "leontius_et_joannes_de_sacris", "title": "Leontius presbyter et Joannes, Rerum sacrarum liber II (fragmenta)", "col": 0, "pages": [135, 185], "kind": "sections"},
        {"slug": "paulus_silentiarius_descriptio_sophiae", "title": "Paulus Silentiarius, Descriptio S. Sophiae", "col": 0, "pages": [186, 252], "kind": "sections"},
        {"slug": "paulus_silentiarius_descriptio_ambonis", "title": "Paulus Silentiarius, Descriptio ambonis", "col": 0, "pages": [252, 263], "kind": "sections", "cut": True},
        {"slug": "eustratius_vita_eutychii", "title": "Eustratius presbyter, Vita Eutychii patriarchae CP", "col": 0, "pages": [263, 319], "kind": "sections", "cut": True},
        {"slug": "eutychius_de_paschate", "title": "Eutychius Constantinopolitanus, Sermo de Paschate et de eucharistia", "col": 0, "pages": [320, 330], "kind": "sections"},
        {"slug": "evagrius_historia_ecclesiastica", "title": "Evagrius Scholasticus, Historia ecclesiastica", "col": 0, "pages": [330, 568], "kind": "sections"},
        {"slug": "eulogius_alexandrinus", "title": "Eulogius Alexandrinus, Sermo in ramos palmarum, capita de duabus naturis, fragmenta", "col": 0, "pages": [581, 608], "kind": "sections"},
        {"slug": "symeon_stylita_junior", "title": "Symeon Stylita junior, Sermones et epistolae", "col": 0, "pages": [608, 734], "kind": "sections"},
        {"slug": "zacharias_hierosol_epistola", "title": "Zacharias Hierosolymitanus, Epistola", "col": 0, "pages": [738, 741], "kind": "sections"},
        {"slug": "de_persica_captivitate", "title": "Incerti, De Persica captivitate opusculum", "col": 0, "pages": [742, 758], "kind": "sections"},
        {"slug": "modestus_hierosol", "title": "Modestus Hierosolymitanus, Encomium in sanctas myrophoras et in dormitionem Deiparae", "col": 0, "pages": [761, 780], "kind": "sections"},
        {"slug": "jobius_monachus", "title": "Jobius monachus, De Verbi incarnatione (fragmentum)", "col": 0, "pages": [781, 785], "kind": "sections"},
        {"slug": "petrus_laodicenus", "title": "Petrus Laodicenus, Expositio in orationem dominicam", "col": 0, "pages": [786, 791], "kind": "sections"},
    ],
    871: [
        # Procopius Gazaeus, Commentarii in Octateuchum, in Regum et Paralipomenon libros, in Proverbia (from the running heads and the Greek titles)
        {"slug": "in_genesin", "title": "Procopius Gazaeus, Commentarii in Genesin", "col": 0, "pages": [18, 273], "kind": "sections"},
        {"slug": "in_exodum", "title": "Procopius Gazaeus, Commentarii in Exodum", "col": 0, "pages": [273, 362], "kind": "sections", "cut": True},
        {"slug": "in_leviticum", "title": "Procopius Gazaeus, Commentarii in Leviticum", "col": 0, "pages": [363, 418], "kind": "sections"},
        {"slug": "in_numeros", "title": "Procopius Gazaeus, Commentarii in Numeros", "col": 0, "pages": [418, 467], "kind": "sections", "cut": True, "start": "Πᾶς ἄρσην, ἀπὸ εἰκοσαέτους καὶ ἐπάνω. Παρα"},
        {"slug": "in_deuteronomium", "title": "Procopius Gazaeus, Commentarii in Deuteronomium", "col": 0, "pages": [468, 519], "kind": "sections"},
        {"slug": "in_josue", "title": "Procopius Gazaeus, Commentarii in Josue", "col": 0, "pages": [519, 544], "kind": "sections", "cut": True, "start": "Δεινὸν ὀργὴ καὶ ἀπιστία, μὴ συγχωροῦντα τέλου"},
        {"slug": "in_judices", "title": "Procopius Gazaeus, Commentarii in Judices (et Ruth)", "col": 0, "pages": [544, 563], "kind": "sections", "cut": True, "start": "Τοῖς ἀγνοοῦσι τοῦ παρόντος βιβλίου τὴν δύναμι"},
        {"slug": "in_1_regnorum", "title": "Procopius Gazaeus, Scholia in I Regnorum", "col": 0, "pages": [563, 583], "kind": "sections", "cut": True},
        {"slug": "in_2_regnorum", "title": "Procopius Gazaeus, Scholia in II Regnorum", "col": 0, "pages": [583, 597], "kind": "sections", "cut": True},
        {"slug": "in_3_regnorum", "title": "Procopius Gazaeus, Scholia in III Regnorum", "col": 0, "pages": [597, 613], "kind": "sections", "cut": True},
        {"slug": "in_4_regnorum", "title": "Procopius Gazaeus, Scholia in IV Regnorum", "col": 0, "pages": [613, 624], "kind": "sections", "cut": True},
        {"slug": "in_1_paralipomenon", "title": "Procopius Gazaeus, Scholia in I Paralipomenon", "col": 0, "pages": [624, 630], "kind": "sections", "cut": True},
        {"slug": "in_2_paralipomenon", "title": "Procopius Gazaeus, Scholia in II Paralipomenon", "col": 0, "pages": [630, 636], "kind": "sections", "cut": True},
        {"slug": "in_proverbia", "title": "Procopius Gazaeus, Commentarii in Proverbia", "col": 0, "pages": [636, 797], "kind": "sections", "cut": True},
    ],
    872: [
        # Procopius Gazaeus (from the running heads and the Greek titles; the Latin supplement to the Proverbs not included)
        {"slug": "in_canticum", "title": "Procopius Gazaeus, Catena in Canticum canticorum", "col": 0, "pages": [12, 129], "kind": "sections"},
        {"slug": "in_isaiam", "title": "Procopius Gazaeus, Commentarii in Isaiam", "col": 0, "pages": [148, 598], "kind": "sections"},
        {"slug": "epistolae", "title": "Procopius Gazaeus, Epistolae", "col": 0, "pages": [598, 639], "kind": "sections", "cut": True, "start": "Ἐγὼ μὲν ᾤμην σε τὸν Νεῖλον πάλαι κατειληφέ"},
    ],
    873: [
        # PG 87, pars III (from the running heads and the Greek titles)
        {"slug": "procopius_panegyricus", "title": "Procopius Gazaeus, Panegyricus in imperatorem Anastasium (et descriptio S. Sophiae)", "col": 0, "pages": [11, 38], "kind": "sections"},
        {"slug": "moschus_pratum_spirituale", "title": "Joannes Moschus, Pratum spirituale", "col": 0, "pages": [39, 170], "kind": "sections"},
        {"slug": "sophronius_epistola_synodica", "title": "Sophronius Hierosolymitanus, Epistola synodica ad Sergium", "col": 0, "pages": [187, 213], "kind": "sections"},
        {"slug": "sophronius_orationes", "title": "Sophronius Hierosolymitanus, Orationes", "col": 0, "pages": [214, 299], "kind": "sections"},
        {"slug": "sophronius_miracula_cyri_et_joannis", "title": "Sophronius Hierosolymitanus, Laudes et miracula SS. Cyri et Joannis", "col": 0, "pages": [300, 474], "kind": "sections"},
        {"slug": "sophronius_anacreontica", "title": "Sophronius Hierosolymitanus, Anacreontica", "col": 0, "pages": [475, 530], "kind": "sections"},
        {"slug": "sophronius_triodium", "title": "Sophronius Hierosolymitanus, Triodium et alia liturgica", "col": 0, "pages": [531, 602], "kind": "sections"},
        {"slug": "sophronius_commentarius_liturgicus", "title": "Sophronius Hierosolymitanus, Commentarius liturgicus", "col": 0, "pages": [602, 617], "kind": "sections", "cut": True, "start": "Σωφρονίου πατριάρχου Ἱεροσολύμων λόγος περι"},
        {"slug": "alexander_de_inventione_crucis", "title": "Alexander monachus, De inventione sanctae crucis", "col": 0, "pages": [619, 655], "kind": "sections"},
    ],
    88: [
        # PG 88 (from the running heads and the Greek titles; Rader's Latin notes, Joannes Raithensis (Latin) and the Latin testimonia not included)
        {"slug": "cosmas_topographia", "title": "Cosmas Indicopleustes, Topographia christiana", "col": 0, "pages": [29, 243], "kind": "sections"},
        {"slug": "constantinus_cp_laudatio_martyrum", "title": "Constantinus diaconus CP, Laudatio omnium martyrum", "col": 0, "pages": [244, 268], "kind": "sections"},
        {"slug": "disputatio_photini_et_pauli", "title": "Disputatio Photini manichaei cum Paulo christiano", "col": 0, "pages": [269, 294], "kind": "sections"},
        {"slug": "climacus_scala_paradisi", "title": "Joannes Climacus, Scala paradisi (cum vita et scholiis)", "col": 0, "pages": [316, 597], "kind": "sections"},
        {"slug": "climacus_ad_pastorem", "title": "Joannes Climacus, Liber ad pastorem", "col": 0, "pages": [597, 620], "kind": "sections", "cut": True},
        {"slug": "agathias_historiae", "title": "Agathias Scholasticus, Historiae", "col": 0, "pages": [655, 843], "kind": "sections"},
        {"slug": "dorotheus_doctrinae", "title": "Dorotheus abbas, Doctrinae diversae et epistolae", "col": 0, "pages": [844, 982], "kind": "sections", "cut": True},
        {"slug": "gregorius_antiochenus", "title": "Gregorius Antiochenus, Orationes et demegoria ad exercitum", "col": 0, "pages": [984, 1007], "kind": "sections"},
        {"slug": "joannes_jejunator", "title": "Joannes Jejunator, De poenitentia et alia", "col": 0, "pages": [1009, 1061], "kind": "sections"},
    ],
    89: [
        # Anastasius Sinaita, Anastasii alii, Antiochus monachus (from the running heads and the Greek titles)
        {"slug": "anastasius_viae_dux", "title": "Anastasius Sinaita, Viae dux (Hodegos)", "col": 0, "pages": [25, 162], "kind": "sections"},
        {"slug": "anastasius_quaestiones", "title": "Anastasius Sinaita, Interrogationes et responsiones", "col": 0, "pages": [163, 420], "kind": "sections"},
        {"slug": "anastasius_de_synaxi", "title": "Anastasius Sinaita, Oratio de sacra synaxi", "col": 0, "pages": [420, 434], "kind": "sections", "cut": True},
        {"slug": "anastasius_in_hexaemeron", "title": "Anastasius Sinaita, Anagogicae contemplationes in Hexaemeron", "col": 0, "pages": [434, 546], "kind": "sections"},
        {"slug": "anastasius_in_psalmum_vi", "title": "Anastasius Sinaita, Oratio in Psalmum VI", "col": 0, "pages": [546, 582], "kind": "sections", "cut": True, "start": "Εὐλόγησον, Πάτερ."},
        {"slug": "anastasius_sermones", "title": "Anastasius Sinaita, Sermones", "col": 0, "pages": [583, 608], "kind": "sections"},
        {"slug": "anastasius_adversus_judaeos", "title": "Anastasius Sinaita, Disputatio adversus Judaeos", "col": 0, "pages": [609, 662], "kind": "sections"},
        {"slug": "anastasii_antiocheni", "title": "Anastasius I Antiochenus et alii, Orationes, sermones, expositio fidei", "col": 0, "pages": [662, 727], "kind": "sections"},
        {"slug": "antiochus_pandectes", "title": "Antiochus monachus, Pandectes (homiliae CXXX) et exomologesis", "col": 0, "pages": [727, 947], "kind": "sections"},
    ],
    90: [
        # S. Maximus Confessor I (from the running heads and the Greek titles; Combefis' Latin notes not included)
        {"slug": "vita_maximi", "title": "Vita ac certamen S. Maximi", "col": 0, "pages": [41, 62], "kind": "sections"},
        {"slug": "acta_maximi", "title": "Acta S. Maximi (relatio motionis, disputatio, epistolae)", "col": 0, "pages": [62, 118], "kind": "sections", "cut": True, "start": "Αʹ. Τῇ ἡμέρᾳ ᾖ προσωρμίσθησαν ταύτῃ τῇ βασιλε"},
        {"slug": "quaestiones_ad_thalassium", "title": "S. Maximus, Quaestiones ad Thalassium (cum scholiis)", "col": 0, "pages": [128, 400], "kind": "sections"},
        {"slug": "quaestiones_et_dubia", "title": "S. Maximus, Quaestiones et dubia", "col": 0, "pages": [400, 435], "kind": "sections", "cut": True},
        {"slug": "expositio_in_psalmum_lix", "title": "S. Maximus, Expositio in Psalmum LIX", "col": 0, "pages": [435, 443], "kind": "sections", "cut": True},
        {"slug": "expositio_orationis_dominicae", "title": "S. Maximus, Expositio orationis dominicae", "col": 0, "pages": [443, 463], "kind": "sections", "cut": True},
        {"slug": "liber_asceticus", "title": "S. Maximus, Liber asceticus", "col": 0, "pages": [463, 487], "kind": "sections", "cut": True},
        {"slug": "capita_de_caritate", "title": "S. Maximus, Capita de caritate (centuriae I-IV)", "col": 0, "pages": [487, 548], "kind": "sections", "cut": True},
        {"slug": "capita_theologica_et_oeconomica", "title": "S. Maximus, Capita theologica et oeconomica (centuriae I-II)", "col": 0, "pages": [548, 595], "kind": "sections", "cut": True},
        {"slug": "capita_quinquies_centena", "title": "S. Maximus, Capitum quinquies centenorum centuriae I-V", "col": 0, "pages": [595, 703], "kind": "sections", "cut": True},
        {"slug": "ad_theopemptum", "title": "S. Maximus, Quaestiones ad Theopemptum", "col": 0, "pages": [704, 708], "kind": "sections"},
        {"slug": "capita_alia", "title": "S. Maximus, Alia capita (ex codicibus Vaticanis) et ex opere dubiorum", "col": 0, "pages": [708, 738], "kind": "sections", "cut": True},
    ],
    81: [
        # Theodoretus Cyrensis II (from the running heads and the Greek titles; Latin prolegomena not included)
        {"slug": "in_canticum", "title": "Theodoretus, Interpretatio in Canticum canticorum", "col": 0, "pages": [21, 115], "kind": "sections"},
        {"slug": "in_isaiam", "title": "Theodoretus, Interpretatio in Isaiam", "col": 0, "pages": [115, 256], "kind": "sections", "cut": True},
        {"slug": "in_jeremiam", "title": "Theodoretus, Interpretatio in Jeremiam (cum Baruch et Threnis)", "col": 0, "pages": [257, 415], "kind": "sections"},
        {"slug": "in_ezechielem", "title": "Theodoretus, Interpretatio in Ezechielem", "col": 0, "pages": [415, 655], "kind": "sections", "cut": True},
        {"slug": "in_danielem", "title": "Theodoretus, Commentarius in visiones Danielis", "col": 0, "pages": [655, 800], "kind": "sections", "cut": True},
        {"slug": "in_xii_prophetas_praefatio", "title": "Theodoretus, Interpretatio in XII prophetas minores, praefatio", "col": 0, "pages": [800, 803], "kind": "sections", "cut": True},
        {"slug": "in_osee", "title": "Theodoretus, Interpretatio in Osee", "col": 0, "pages": [803, 844], "kind": "sections", "cut": True},
        {"slug": "in_joel", "title": "Theodoretus, Interpretatio in Joel", "col": 0, "pages": [844, 859], "kind": "sections", "cut": True},
        {"slug": "in_amos", "title": "Theodoretus, Interpretatio in Amos", "col": 0, "pages": [859, 882], "kind": "sections", "cut": True},
        {"slug": "in_abdiam", "title": "Theodoretus, Interpretatio in Abdiam", "col": 0, "pages": [882, 887], "kind": "sections", "cut": True},
        {"slug": "in_jonam", "title": "Theodoretus, Interpretatio in Jonam", "col": 0, "pages": [887, 898], "kind": "sections", "cut": True},
        {"slug": "in_michaeam", "title": "Theodoretus, Interpretatio in Michaeam", "col": 0, "pages": [898, 921], "kind": "sections", "cut": True},
        {"slug": "in_nahum", "title": "Theodoretus, Interpretatio in Nahum", "col": 0, "pages": [921, 932], "kind": "sections", "cut": True},
        {"slug": "in_habacuc", "title": "Theodoretus, Interpretatio in Habacuc", "col": 0, "pages": [932, 946], "kind": "sections", "cut": True},
        {"slug": "in_sophoniam", "title": "Theodoretus, Interpretatio in Sophoniam", "col": 0, "pages": [946, 957], "kind": "sections", "cut": True},
        {"slug": "in_aggaeum", "title": "Theodoretus, Interpretatio in Aggaeum", "col": 0, "pages": [957, 964], "kind": "sections", "cut": True},
        {"slug": "in_zachariam", "title": "Theodoretus, Interpretatio in Zachariam", "col": 0, "pages": [964, 1007], "kind": "sections", "cut": True},
        {"slug": "in_malachiam", "title": "Theodoretus, Interpretatio in Malachiam", "col": 0, "pages": [1007, 1021], "kind": "sections", "cut": True},
    ],
    82: [
        # Theodoretus Cyrensis III (from the running heads and the Greek titles; Valesius' notes not included)
        {"slug": "in_romanos", "title": "Theodoretus, Interpretatio epistolae ad Romanos (cum praefatione in XIV epistolas)", "col": 0, "pages": [33, 130], "kind": "sections"},
        {"slug": "in_1_corinthios", "title": "Theodoretus, Interpretatio epistolae I ad Corinthios", "col": 0, "pages": [130, 209], "kind": "sections", "cut": True},
        {"slug": "in_2_corinthios", "title": "Theodoretus, Interpretatio epistolae II ad Corinthios", "col": 0, "pages": [209, 253], "kind": "sections", "cut": True},
        {"slug": "in_galatas", "title": "Theodoretus, Interpretatio epistolae ad Galatas", "col": 0, "pages": [253, 276], "kind": "sections", "cut": True},
        {"slug": "in_ephesios", "title": "Theodoretus, Interpretatio epistolae ad Ephesios", "col": 0, "pages": [276, 302], "kind": "sections", "cut": True},
        {"slug": "in_philippenses", "title": "Theodoretus, Interpretatio epistolae ad Philippenses", "col": 0, "pages": [302, 319], "kind": "sections", "cut": True},
        {"slug": "in_colossenses", "title": "Theodoretus, Interpretatio epistolae ad Colossenses", "col": 0, "pages": [319, 339], "kind": "sections", "cut": True},
        {"slug": "in_1_thessalonicenses", "title": "Theodoretus, Interpretatio epistolae I ad Thessalonicenses", "col": 0, "pages": [339, 358], "kind": "sections", "cut": True},
        {"slug": "in_2_thessalonicenses", "title": "Theodoretus, Interpretatio epistolae II ad Thessalonicenses", "col": 0, "pages": [358, 366], "kind": "sections", "cut": True},
        {"slug": "in_hebraeos", "title": "Theodoretus, Interpretatio epistolae ad Hebraeos", "col": 0, "pages": [366, 425], "kind": "sections", "cut": True},
        {"slug": "in_1_timotheum", "title": "Theodoretus, Interpretatio epistolae I ad Timotheum", "col": 0, "pages": [425, 447], "kind": "sections", "cut": True},
        {"slug": "in_2_timotheum", "title": "Theodoretus, Interpretatio epistolae II ad Timotheum", "col": 0, "pages": [447, 460], "kind": "sections", "cut": True},
        {"slug": "in_titum", "title": "Theodoretus, Interpretatio epistolae ad Titum", "col": 0, "pages": [460, 467], "kind": "sections", "cut": True},
        {"slug": "in_philemonem", "title": "Theodoretus, Interpretatio epistolae ad Philemonem", "col": 0, "pages": [467, 472], "kind": "sections", "cut": True},
        {"slug": "historia_ecclesiastica", "title": "Theodoretus, Historia ecclesiastica", "col": 0, "pages": [472, 685], "kind": "sections", "cut": True},
        {"slug": "historia_religiosa", "title": "Theodoretus, Historia religiosa (Philotheus)", "col": 0, "pages": [685, 794], "kind": "sections", "cut": True},
        {"slug": "de_divina_caritate", "title": "Theodoretus, Oratio de divina et sancta caritate", "col": 0, "pages": [794, 806], "kind": "sections", "cut": True},
    ],
    83: [
        # Theodoretus Cyrensis IV (from the running heads and the Greek titles; the Latin indices not included)
        {"slug": "eranistes", "title": "Theodoretus, Eranistes (dialogi I-III)", "col": 0, "pages": [19, 173], "kind": "sections"},
        {"slug": "haereticarum_fabularum_compendium", "title": "Theodoretus, Haereticarum fabularum compendium", "col": 0, "pages": [173, 283], "kind": "sections", "cut": True},
        {"slug": "de_providentia", "title": "Theodoretus, De providentia orationes X", "col": 0, "pages": [283, 409], "kind": "sections", "cut": True},
        {"slug": "graecarum_affectionum_curatio", "title": "Theodoretus, Graecarum affectionum curatio", "col": 0, "pages": [409, 600], "kind": "sections", "cut": True},
        {"slug": "contra_nestorium_ad_sporacium", "title": "Theodoretus, Contra Nestorium ad Sporacium", "col": 0, "pages": [600, 605], "kind": "sections", "cut": True},
        {"slug": "orationes_xxvii", "title": "Theodoretus, Pentalogium et orationes (fragmenta: Logoi xz' pros diaphorous theseis)", "col": 0, "pages": [605, 610], "kind": "sections", "cut": True},
        {"slug": "epistolae", "title": "Theodoretus, Epistolae", "col": 0, "pages": [610, 766], "kind": "sections", "cut": True},
    ],
    84: [
        # Theodoretus Cyrensis V: only the Greek of Garnier's Auctarium and of the Synodicon (Garnier's Latin dissertations not included)
        {"slug": "auctarium", "title": "Theodoretus, Auctarium (Garnier): sermones, homiliae, epistolae et fragmenta", "col": 0, "pages": [15, 54], "kind": "sections"},
        {"slug": "synodicon_graeca", "title": "Synodicon adversus tragoediam Irenaei (Greek passages)", "col": 0, "pages": [280, 437], "kind": "sections"},
    ],
    85: [
        # Basilius Seleuciensis and other authors (from the running heads and the Greek titles; Latin pieces not included)
        {"slug": "basilius_orationes", "title": "Basilius Seleuciensis, Orationes", "col": 0, "pages": [19, 259], "kind": "sections"},
        {"slug": "basilius_vita_theclae", "title": "Basilius Seleuciensis, De vita et miraculis S. Theclae, liber I", "col": 0, "pages": [260, 302], "kind": "sections"},
        {"slug": "basilius_miracula_theclae", "title": "Basilius Seleuciensis, De vita et miraculis S. Theclae, liber II (miracula)", "col": 0, "pages": [302, 345], "kind": "sections", "cut": True},
        {"slug": "euthalius_acta", "title": "Euthalius, Editio Actuum apostolorum", "col": 0, "pages": [349, 368], "kind": "sections"},
        {"slug": "euthalius_epistolae_catholicae", "title": "Euthalius, Editio epistolarum catholicarum", "col": 0, "pages": [368, 382], "kind": "sections", "cut": True},
        {"slug": "euthalius_epistolae_pauli", "title": "Euthalius, Editio epistolarum S. Pauli", "col": 0, "pages": [382, 432], "kind": "sections", "cut": True},
        {"slug": "eudocia_de_cypriano", "title": "Eudocia Augusta, De S. Cypriano libri II", "col": 0, "pages": [461, 481], "kind": "sections"},
        {"slug": "aeneas_theophrastus", "title": "Aeneas Gazaeus, Theophrastus (de immortalitate animae)", "col": 0, "pages": [481, 553], "kind": "sections", "cut": True},
        {"slug": "zacharias_ammonius", "title": "Zacharias Mitylenaeus, Ammonius (de mundi opificio)", "col": 0, "pages": [553, 623], "kind": "sections", "cut": True},
        {"slug": "gelasius_historia_nicaeni", "title": "Gelasius Cyzicenus, Historia concilii Nicaeni", "col": 0, "pages": [644, 743], "kind": "sections"},
        {"slug": "ammonius_fragmenta", "title": "Ammonius Alexandrinus, Fragmenta (in Danielem, in Joannem, in Acta)", "col": 0, "pages": [745, 875], "kind": "sections"},
        {"slug": "gennadius", "title": "Gennadius Constantinopolitanus, Epistola encyclica et fragmenta", "col": 0, "pages": [875, 950], "kind": "sections", "cut": True},
        {"slug": "antipater_homiliae", "title": "Antipater Bostrensis, Homiliae", "col": 0, "pages": [951, 991], "kind": "sections"},
        {"slug": "joannes_carpathius_ad_monachos", "title": "Joannes Carpathius, Ad monachos in India capita", "col": 0, "pages": [992, 1001], "kind": "sections"},
        {"slug": "joannes_carpathius_logos_asceticus", "title": "Joannes Carpathius, Sermo asceticus", "col": 0, "pages": [1002, 1003], "kind": "sections"},
    ],
    78: [
        # S. Isidorus Pelusiota, Zosimus abbas (from the book titles; Latin prolegomena and the Collatio epistolarum not included)
        {"slug": "epistolae_1", "title": "S. Isidorus Pelusiota, Epistolae, liber I", "col": 0, "pages": [89, 228], "kind": "sections"},
        {"slug": "epistolae_2", "title": "S. Isidorus Pelusiota, Epistolae, liber II", "col": 0, "pages": [228, 364], "kind": "sections", "cut": True},
        {"slug": "epistolae_3", "title": "S. Isidorus Pelusiota, Epistolae, liber III", "col": 0, "pages": [364, 524], "kind": "sections", "cut": True},
        {"slug": "epistolae_4", "title": "S. Isidorus Pelusiota, Epistolae, liber IV", "col": 0, "pages": [524, 673], "kind": "sections", "cut": True},
        {"slug": "epistolae_5", "title": "S. Isidorus Pelusiota, Epistolae, liber V", "col": 0, "pages": [673, 843], "kind": "sections", "cut": True},
        {"slug": "zosimus_alloquia", "title": "Zosimus abbas, Alloquia", "col": 0, "pages": [858, 870], "kind": "sections"},
    ],
    79: [
        # S. Nilus (from the running heads; Suarez' dissertations, pp. 723-789, not included)
        {"slug": "epistolae_1", "title": "S. Nilus, Epistolarum liber I", "col": 0, "pages": [35, 107], "kind": "sections"},
        {"slug": "epistolae_2", "title": "S. Nilus, Epistolarum liber II", "col": 0, "pages": [108, 200], "kind": "sections"},
        {"slug": "epistolae_3", "title": "S. Nilus, Epistolarum liber III", "col": 0, "pages": [200, 316], "kind": "sections", "cut": True, "start": "Περὶ τοῦ ψευδοπροφήτου Λουκᾶς γράφει, «Παρα"},
        {"slug": "epistolae_4", "title": "S. Nilus, Epistolarum liber IV", "col": 0, "pages": [316, 336], "kind": "sections", "cut": True, "start": "Ἰδοὺ μετὰ τὰς προλαβούσας ἐπιστολὰς καὶ ταύτα"},
        {"slug": "narrationes", "title": "S. Nilus, Narrationes de caede monachorum in monte Sina", "col": 0, "pages": [336, 402], "kind": "sections", "cut": True},
        {"slug": "oratio_in_albianum", "title": "S. Nilus, Oratio in Albianum", "col": 0, "pages": [402, 411], "kind": "sections", "cut": True},
        {"slug": "de_monastica_exercitatione", "title": "S. Nilus, Liber de monastica exercitatione", "col": 0, "pages": [414, 460], "kind": "sections", "cut": True},
        {"slug": "peristeria", "title": "S. Nilus, Peristeria", "col": 0, "pages": [460, 548], "kind": "sections", "cut": True},
        {"slug": "de_voluntaria_paupertate", "title": "S. Nilus, De voluntaria paupertate ad Magnam", "col": 0, "pages": [548, 594], "kind": "sections", "cut": True},
        {"slug": "de_monachorum_praestantia", "title": "S. Nilus, De monachorum praestantia", "col": 0, "pages": [595, 611], "kind": "sections"},
        {"slug": "tractatus_ad_eulogium", "title": "S. Nilus, Tractatus ad Eulogium monachum", "col": 0, "pages": [611, 636], "kind": "sections", "cut": True, "start": "Οi τὸν οὐράνιον χῶρον νεμόμενοι τοῖς πόνοις, "},
        {"slug": "de_octo_spiritibus_malitiae", "title": "S. Nilus, De octo spiritibus malitiae", "col": 0, "pages": [637, 646], "kind": "sections"},
        {"slug": "de_oratione", "title": "S. Nilus (Evagrius), De oratione", "col": 0, "pages": [647, 664], "kind": "sections"},
        {"slug": "de_malignis_cogitationibus", "title": "S. Nilus (Evagrius), De malignis cogitationibus", "col": 0, "pages": [664, 682], "kind": "sections", "cut": True, "start": "Τῶν ἀντικειμένων δαιμόνων τῇ πρακτικξ, πρῶτοι"},
        {"slug": "institutio_ad_monachos", "title": "S. Nilus, Institutio ad monachos", "col": 0, "pages": [682, 684], "kind": "sections", "cut": True},
        {"slug": "sententiae", "title": "S. Nilus, Sententiae", "col": 0, "pages": [684, 689], "kind": "sections", "cut": True, "start": "αʹ. Ὁδὸς εἰς ἀρετὴν, ἡ τοῦ βίου φυγὴ, ἀγαθή τ"},
        {"slug": "capita_paraenetica", "title": "S. Nilus, Capita paraenetica", "col": 0, "pages": [689, 696], "kind": "sections", "cut": True},
        {"slug": "sermo", "title": "S. Nilus, Sermo", "col": 0, "pages": [696, 704], "kind": "sections", "cut": True, "start": "Τὸ προκείμενον ῥητὸν, κατὰ μὲν τὴν ἱστορίαν,"},
        {"slug": "spuria_tractatus_moralis", "title": "Spuria: Tractatus moralis", "col": 0, "pages": [704, 707], "kind": "sections", "cut": True},
        {"slug": "spuria_epicteti_manuale", "title": "Spuria: Epicteti manuale (christianised paraphrase)", "col": 0, "pages": [707, 723], "kind": "sections", "cut": True},
        {"slug": "de_octo_vitiis", "title": "S. Nilus, De octo vitiis", "col": 0, "pages": [790, 821], "kind": "sections"},
        {"slug": "orationum_fragmenta", "title": "S. Nilus, Orationum et homiliarum fragmenta", "col": 0, "pages": [821, 823], "kind": "sections", "cut": True},
    ],
    80: [
        # Theodoretus Cyrensis I (from the running heads; Latin prolegomena not included)
        {"slug": "quaestiones_in_genesin", "title": "Theodoretus, Quaestiones in Genesin", "col": 0, "pages": [86, 165], "kind": "sections"},
        {"slug": "quaestiones_in_exodum", "title": "Theodoretus, Quaestiones in Exodum", "col": 0, "pages": [165, 201], "kind": "sections", "cut": True, "start": "Πῶς νοητέον τό· «Χύδαιοι ἐγένοντο;»"},
        {"slug": "quaestiones_in_leviticum", "title": "Theodoretus, Quaestiones in Leviticum", "col": 0, "pages": [201, 227], "kind": "sections", "cut": True, "start": "Τίνος ἕνεκεν τὰς θυσίας προσέρεσθαι προσ"},
        {"slug": "quaestiones_in_numeros", "title": "Theodoretus, Quaestiones in Numeros", "col": 0, "pages": [227, 252], "kind": "sections", "cut": True, "start": "Ἵνα τῆς οἰκείας ἐπαγγελίας δείξῃ τὸ ἀληθές. Ὑ"},
        {"slug": "quaestiones_in_deuteronomium", "title": "Theodoretus, Quaestiones in Deuteronomium", "col": 0, "pages": [253, 280], "kind": "sections"},
        {"slug": "quaestiones_in_josue", "title": "Theodoretus, Quaestiones in Josue", "col": 0, "pages": [281, 295], "kind": "sections"},
        {"slug": "quaestiones_in_judices", "title": "Theodoretus, Quaestiones in Judices", "col": 0, "pages": [295, 311], "kind": "sections", "cut": True, "start": "Ὥσπερ τῶν Βασιλειῶν ἡ βίβλος πολλὰ μὲν ἔχει"},
        {"slug": "quaestiones_in_ruth", "title": "Theodoretus, Quaestiones in Ruth", "col": 0, "pages": [312, 316], "kind": "sections"},
        {"slug": "quaestiones_in_1_regnorum", "title": "Theodoretus, Quaestiones in I Regnorum", "col": 0, "pages": [316, 350], "kind": "sections", "cut": True, "start": "Ἐπειδὴ τῆς θείας χάριτος ἀπολαύσαντες, Μωσως"},
        {"slug": "quaestiones_in_2_regnorum", "title": "Theodoretus, Quaestiones in II Regnorum", "col": 0, "pages": [351, 386], "kind": "sections"},
        {"slug": "quaestiones_in_3_regnorum", "title": "Theodoretus, Quaestiones in III Regnorum", "col": 0, "pages": [386, 424], "kind": "sections", "cut": True},
        {"slug": "quaestiones_in_4_regnorum", "title": "Theodoretus, Quaestiones in IV Regnorum", "col": 0, "pages": [425, 452], "kind": "sections"},
        {"slug": "quaestiones_in_paralipomenon", "title": "Theodoretus, Quaestiones in Paralipomenon", "col": 0, "pages": [453, 481], "kind": "sections"},
        {"slug": "interpretatio_in_psalmos", "title": "Theodoretus, Interpretatio in Psalmos", "col": 0, "pages": [481, 1051], "kind": "sections", "cut": True, "start": "Ἐμοὶ μὲν πρὸ τῶν ἄλλων θείων λογίων καταθύ"},
    ],
    20: [
        # Eusebius Caesariensis II (from the book titles in the main scan)
        {"slug": "historia_ecclesiastica_1", "title": "Historia ecclesiastica I", "col": 9, "pages": [26, 70], "kind": "sections"},
        {"slug": "historia_ecclesiastica_2", "title": "Historia ecclesiastica II", "col": 0, "pages": [70, 111], "kind": "sections", "cut": True},
        {"slug": "historia_ecclesiastica_3", "title": "Historia ecclesiastica III", "col": 0, "pages": [112, 156], "kind": "sections"},
        {"slug": "historia_ecclesiastica_4", "title": "Historia ecclesiastica IV", "col": 0, "pages": [156, 207], "kind": "sections", "cut": True},
        {"slug": "historia_ecclesiastica_5", "title": "Historia ecclesiastica V", "col": 0, "pages": [207, 265], "kind": "sections", "cut": True},
        {"slug": "historia_ecclesiastica_6", "title": "Historia ecclesiastica VI", "col": 0, "pages": [265, 323], "kind": "sections", "cut": True},
        {"slug": "historia_ecclesiastica_7", "title": "Historia ecclesiastica VII", "col": 0, "pages": [324, 374], "kind": "sections"},
        {"slug": "historia_ecclesiastica_8", "title": "Historia ecclesiastica VIII (with the appendix to book VIII)", "col": 0, "pages": [374, 404], "kind": "sections", "cut": True},
        {"slug": "historia_ecclesiastica_9", "title": "Historia ecclesiastica IX", "col": 0, "pages": [404, 426], "kind": "sections", "cut": True},
        {"slug": "historia_ecclesiastica_10", "title": "Historia ecclesiastica X", "col": 0, "pages": [426, 457], "kind": "sections", "cut": True},
        {"slug": "vita_constantini_1", "title": "De vita Constantini I", "col": 0, "pages": [458, 494], "kind": "sections"},
        {"slug": "vita_constantini_2", "title": "De vita Constantini II", "col": 0, "pages": [494, 531], "kind": "sections", "cut": True},
        {"slug": "vita_constantini_3", "title": "De vita Constantini III", "col": 0, "pages": [531, 580], "kind": "sections", "cut": True},
        {"slug": "vita_constantini_4", "title": "De vita Constantini IV", "col": 0, "pages": [580, 621], "kind": "sections", "cut": True},
        {"slug": "constantini_oratio_ad_sanctorum_coetum", "title": "Constantinus, Oratio ad sanctorum coetum", "col": 0, "pages": [622, 663], "kind": "sections"},
        {"slug": "de_laudibus_constantini", "title": "De laudibus Constantini (Oratio tricennalis)", "col": 0, "pages": [663, 733], "kind": "sections", "cut": True},
        {"slug": "de_martyribus_palaestinae", "title": "De martyribus Palaestinae", "col": 0, "pages": [734, 765], "kind": "sections"},
        {"slug": "antiquorum_martyriorum_collectio", "title": "Antiquorum martyriorum collectio (fragmenta)", "col": 0, "pages": [765, 777], "kind": "sections", "cut": True},
        {"slug": "epistola_ad_constantiam", "title": "Epistola ad Constantiam Augustam", "col": 0, "pages": [778, 783], "kind": "sections"},
    ],
    21: [
        # Eusebius Caesariensis III: Praeparatio evangelica I-XV (Seguier's notes, pp. 742 ff., not included)
        {"slug": "praeparatio_evangelica_1", "title": "Praeparatio evangelica I", "col": 9, "pages": [16, 51], "kind": "sections"},
        {"slug": "praeparatio_evangelica_2", "title": "Praeparatio evangelica II", "col": 0, "pages": [51, 81], "kind": "sections", "cut": True},
        {"slug": "praeparatio_evangelica_3", "title": "Praeparatio evangelica III", "col": 0, "pages": [81, 125], "kind": "sections", "cut": True},
        {"slug": "praeparatio_evangelica_4", "title": "Praeparatio evangelica IV", "col": 0, "pages": [125, 165], "kind": "sections", "cut": True},
        {"slug": "praeparatio_evangelica_5", "title": "Praeparatio evangelica V", "col": 0, "pages": [165, 219], "kind": "sections", "cut": True},
        {"slug": "praeparatio_evangelica_6", "title": "Praeparatio evangelica VI", "col": 0, "pages": [219, 270], "kind": "sections", "cut": True},
        {"slug": "praeparatio_evangelica_7", "title": "Praeparatio evangelica VII", "col": 0, "pages": [270, 309], "kind": "sections", "cut": True},
        {"slug": "praeparatio_evangelica_8", "title": "Praeparatio evangelica VIII", "col": 0, "pages": [309, 356], "kind": "sections", "cut": True},
        {"slug": "praeparatio_evangelica_9", "title": "Praeparatio evangelica IX", "col": 0, "pages": [356, 399], "kind": "sections", "cut": True},
        {"slug": "praeparatio_evangelica_10", "title": "Praeparatio evangelica X", "col": 0, "pages": [400, 438], "kind": "sections"},
        {"slug": "praeparatio_evangelica_11", "title": "Praeparatio evangelica XI", "col": 0, "pages": [438, 489], "kind": "sections", "cut": True},
        {"slug": "praeparatio_evangelica_12", "title": "Praeparatio evangelica XII", "col": 0, "pages": [489, 544], "kind": "sections", "cut": True},
        {"slug": "praeparatio_evangelica_13", "title": "Praeparatio evangelica XIII", "col": 0, "pages": [545, 603], "kind": "sections"},
        {"slug": "praeparatio_evangelica_14", "title": "Praeparatio evangelica XIV", "col": 0, "pages": [603, 658], "kind": "sections", "cut": True},
        {"slug": "praeparatio_evangelica_15", "title": "Praeparatio evangelica XV", "col": 0, "pages": [658, 717], "kind": "sections", "cut": True},
    ],
    22: [
        # Eusebius Caesariensis IV (from the book titles in the main scan)
        {"slug": "demonstratio_evangelica_1", "title": "Demonstratio evangelica I", "col": 9, "pages": [12, 54], "kind": "sections"},
        {"slug": "demonstratio_evangelica_2", "title": "Demonstratio evangelica II", "col": 0, "pages": [54, 89], "kind": "sections", "cut": True},
        {"slug": "demonstratio_evangelica_3", "title": "Demonstratio evangelica III", "col": 0, "pages": [89, 131], "kind": "sections", "cut": True},
        {"slug": "demonstratio_evangelica_4", "title": "Demonstratio evangelica IV", "col": 0, "pages": [131, 174], "kind": "sections", "cut": True},
        {"slug": "demonstratio_evangelica_5", "title": "Demonstratio evangelica V", "col": 0, "pages": [174, 213], "kind": "sections", "cut": True},
        {"slug": "demonstratio_evangelica_6", "title": "Demonstratio evangelica VI", "col": 0, "pages": [213, 250], "kind": "sections", "cut": True},
        {"slug": "demonstratio_evangelica_7", "title": "Demonstratio evangelica VII", "col": 0, "pages": [250, 303], "kind": "sections", "cut": True},
        {"slug": "demonstratio_evangelica_8", "title": "Demonstratio evangelica VIII", "col": 0, "pages": [303, 354], "kind": "sections", "cut": True},
        {"slug": "demonstratio_evangelica_9", "title": "Demonstratio evangelica IX", "col": 0, "pages": [354, 387], "kind": "sections", "cut": True},
        {"slug": "demonstratio_evangelica_10", "title": "Demonstratio evangelica X", "col": 0, "pages": [387, 427], "kind": "sections", "cut": True},
        {"slug": "contra_hieroclem", "title": "Contra Hieroclem", "col": 0, "pages": [427, 469], "kind": "sections", "cut": True},
        {"slug": "quaestiones_evangelicae", "title": "Quaestiones evangelicae ad Stephanum et ad Marinum (epitome and supplements)", "col": 0, "pages": [469, 538], "kind": "sections", "cut": True},
        {"slug": "eclogae_propheticae", "title": "Eclogae propheticae (Generalis elementaria introductio VI-IX)", "col": 0, "pages": [538, 659], "kind": "sections", "cut": True},
        {"slug": "ex_vitis_prophetarum", "title": "Ex vitis prophetarum", "col": 0, "pages": [659, 667], "kind": "sections", "cut": True},
        {"slug": "epistola_ad_carpianum_canones", "title": "Epistola ad Carpianum and the Canones evangeliorum (beginning)", "col": 0, "pages": [667, 668], "kind": "sections", "cut": True},
    ],
    8: [
        # S. Clemens Alexandrinus I: Cohortatio ad gentes, Paedagogus, Stromata I-V.  Main scan IA patrologiae_cursus_completus_gr_vol_008_clemens_alexandrinus_1; Greek and Latin in parallel columns - provisional, split after the OCR
        {"slug": "opera_vol_8_provisional", "title": "PG 8: S. Clemens Alexandrinus I: Cohortatio ad gentes, Paedagogus, Stromata I-V (provisional, to be split after the OCR)", "col": 0, "pages": [11, 703], "kind": "sections"},
    ],
    9: [
        # S. Clemens Alexandrinus II: Stromata VI-VIII, Quis dives salvetur, Excerpta ex Theodoto, Eclogae propheticae, fragments.  Main scan IA patrologiae_cursus_completus_gr_vol_009_clemens_alexandrinus_2; Greek and Latin in parallel columns - provisional, split after the OCR
        {"slug": "opera_vol_9_provisional", "title": "PG 9: S. Clemens Alexandrinus II: Stromata VI-VIII, Quis dives salvetur, Excerpta ex Theodoto, Eclogae propheticae, fragments (provisional, to be split after the OCR)", "col": 0, "pages": [9, 852], "kind": "sections"},
    ],
    11: [
        # Origenes I: De principiis, Contra Celsum, De oratione, Exhortatio ad martyrium and other works.  Main scan IA patrologiae_cursus_completus_gr_vol_011; Greek and Latin in parallel columns - provisional, split after the OCR
        {"slug": "opera_vol_11_provisional", "title": "PG 11: Origenes I: De principiis, Contra Celsum, De oratione, Exhortatio ad martyrium and other works (provisional, to be split after the OCR)", "col": 0, "pages": [21, 973], "kind": "sections"},
    ],
    12: [
        # Origenes II: on the Old Testament (Genesis - Psalms).  Main scan IA patrologiae_cursus_completus_gr_vol_012; Greek and Latin in parallel columns - provisional, split after the OCR
        {"slug": "opera_vol_12_provisional", "title": "PG 12: Origenes II: on the Old Testament (Genesis - Psalms) (provisional, to be split after the OCR)", "col": 0, "pages": [10, 856], "kind": "sections"},
    ],
    13: [
        # Origenes III: on the Old Testament (Proverbs - prophets) and Commentarius in Matthaeum.  Main scan IA patrologiae_cursus_completus_gr_vol_013; Greek and Latin in parallel columns - provisional, split after the OCR
        {"slug": "opera_vol_13_provisional", "title": "PG 13: Origenes III: on the Old Testament (Proverbs - prophets) and Commentarius in Matthaeum (provisional, to be split after the OCR)", "col": 0, "pages": [15, 1036], "kind": "sections"},
    ],
    14: [
        # Origenes IV: Commentarius in Joannem, In Lucam, In Epistolam ad Romanos.  Main scan IA patrologiae_cursus_completus_gr_vol_014; Greek and Latin in parallel columns - provisional, split after the OCR
        {"slug": "opera_vol_14_provisional", "title": "PG 14: Origenes IV: Commentarius in Joannem, In Lucam, In Epistolam ad Romanos (provisional, to be split after the OCR)", "col": 0, "pages": [12, 699], "kind": "sections"},
    ],
    17: [
        # Origenes VII: scholia and fragments, Origeniana.  Main scan IA patrologiae_cursus_completus_gr_vol_017; Greek and Latin in parallel columns - provisional, split after the OCR
        {"slug": "opera_vol_17_provisional", "title": "PG 17: Origenes VII: scholia and fragments, Origeniana (provisional, to be split after the OCR)", "col": 0, "pages": [15, 680], "kind": "sections"},
    ],
    25: [
        # S. Athanasius, Opera, pars I (historica et dogmatica).  "col": first Migne column
        # (Ordo rerum and running heads of the Oxford copy, checked on the page images); the
        # Latin Monita between the works are left out (work/PG025/exclude_pages.txt).
        # The chapter numerals (Αʹ., Βʹ., ...) are printed in small capitals and read too
        # unreliably to number the chapters: the works are kept as running text.
        {"slug": "contra_gentes", "title": "Oratio contra gentes", "col": 3, "pages": [295, 341],
         "kind": "sections"},
        {"slug": "de_incarnatione", "title": "Oratio de incarnatione Verbi", "col": 95, "pages": [341, 396],
         "kind": "sections", "cut": True},
        {"slug": "expositio_fidei", "title": "Expositio fidei", "col": 199, "pages": [397, 401], "kind": "sections"},
        {"slug": "in_illud_omnia_mihi_tradita", "title": "In illud: Omnia mihi tradita sunt (Mt 11:27)",
         "col": 209, "pages": [402, 407], "kind": "sections"},
        {"slug": "epistola_encyclica", "title": "Epistola encyclica ad episcopos", "col": 221, "pages": [408, 417],
         "kind": "sections"},
        {"slug": "apologia_contra_arianos", "title": "Apologia contra Arianos (Apologia secunda)", "col": 247,
         "pages": [421, 504], "kind": "sections"},
        {"slug": "de_decretis", "title": "De decretis Nicaenae synodi", "col": 415, "pages": [507, 541],
         "kind": "sections"},
        {"slug": "de_sententia_dionysii", "title": "De sententia Dionysii", "col": 479, "pages": [543, 566],
         "kind": "sections"},
        {"slug": "epistola_ad_dracontium", "title": "Epistola ad Dracontium", "col": 523, "pages": [567, 574],
         "kind": "sections"},
        {"slug": "ad_episcopos_aegypti_et_libyae", "title": "Epistola encyclica ad episcopos Aegypti et Libyae",
         "col": 537, "pages": [576, 604], "kind": "sections"},
        {"slug": "apologia_ad_constantium", "title": "Apologia ad Constantium imperatorem", "col": 595,
         "pages": [605, 642], "kind": "sections"},
        # p643: Latin Admonitio, then the Greek title and the first lines of the text
        {"slug": "apologia_de_fuga", "title": "Apologia de fuga sua", "col": 643, "pages": [643, 661],
         "kind": "sections"},
        {"slug": "de_morte_arii", "title": "Epistola ad Serapionem de morte Arii", "col": 685, "pages": [664, 666],
         "kind": "sections"},
        {"slug": "epistola_ad_monachos", "title": "Epistola ad monachos", "col": 691, "pages": [667, 668],
         "kind": "sections"},
        {"slug": "historia_arianorum", "title": "Historia Arianorum ad monachos", "col": 695, "pages": [669, 719],
         "kind": "sections"},
    ],
    26: [
        # S. Athanasius, Opera, pars I (cont.) and pars II.  "col": first Migne column (running
        # heads of the scan: left column = 2p - 15 up to p258, 2p - 35 from p269, after the ten
        # pages the scan contains twice); Latin-only works and Monita are excluded
        # (work/PG026/exclude_pages.txt): De Trinitate et Spiritu sancto, Ep. II ad Luciferum,
        # the Latin version of the Epistolae heortasticae.  Kept as running text with the
        # titled sections the layout model finds (the numerals are not read reliably).
        {"slug": "oratio_1_contra_arianos", "title": "Oratio I contra Arianos", "col": 11, "pages": [13, 80],
         "kind": "sections", "cut": True},
        {"slug": "oratio_2_contra_arianos", "title": "Oratio II contra Arianos", "col": 145, "pages": [80, 167],
         "kind": "sections", "cut": True},
        {"slug": "oratio_3_contra_arianos", "title": "Oratio III contra Arianos", "col": 321, "pages": [168, 241],
         "kind": "sections"},
        {"slug": "oratio_4_contra_arianos", "title": "Oratio IV contra Arianos", "col": 468, "pages": [241, 280],
         "kind": "sections", "cut": True},
        {"slug": "epistolae_ad_serapionem", "title": "Epistolae IV ad Serapionem", "col": 529, "pages": [282, 355],
         "kind": "sections"},
        {"slug": "de_synodis", "title": "Epistola de synodis Arimini et Seleuciae", "col": 681, "pages": [358, 414],
         "kind": "sections"},
        {"slug": "tomus_ad_antiochenos", "title": "Tomus ad Antiochenos", "col": 796, "pages": [415, 422],
         "kind": "sections"},
        {"slug": "epistola_ad_jovianum", "title": "Epistola ad Jovianum imperatorem (with the Petitiones Arianorum)",
         "col": 813, "pages": [424, 429], "kind": "sections"},
        {"slug": "vita_antonii", "title": "Vita S. Antonii", "col": 837, "pages": [436, 505], "kind": "sections"},
        {"slug": "ad_orsisium_et_ammonium", "title": "Epistolae II ad Orsisium; Narratio ad Ammonium", "col": 977,
         "pages": [505, 508], "kind": "sections", "cut": True},
        {"slug": "de_incarnatione_et_contra_arianos", "title": "De incarnatione Verbi et contra Arianos",
         "col": 983, "pages": [509, 531], "kind": "sections"},
        {"slug": "epistola_ad_afros", "title": "Epistola ad Afros episcopos", "col": 1029, "pages": [532, 541],
         "kind": "sections"},
        {"slug": "epistola_ad_epictetum", "title": "Epistola ad Epictetum", "col": 1049, "pages": [542, 552],
         "kind": "sections"},
        {"slug": "epistola_ad_adelphium", "title": "Epistola ad Adelphium", "col": 1072, "pages": [553, 559],
         "kind": "sections"},
        {"slug": "epistola_ad_maximum", "title": "Epistola ad Maximum philosophum", "col": 1085, "pages": [560, 562],
         "kind": "sections"},
        {"slug": "contra_apollinarium_1", "title": "Contra Apollinarium liber I", "col": 1093, "pages": [564, 583],
         "kind": "sections"},
        {"slug": "contra_apollinarium_2", "title": "Contra Apollinarium liber II", "col": 1131, "pages": [583, 600],
         "kind": "sections", "cut": True},
        {"slug": "epistolae_minores", "title": "Epistolae minores (ad Amunem, ep. heort. XXXIX fragm., ad Rufinianum, "
         "ad Luciferum I, ad monachos)", "col": 1165, "pages": [600, 611], "kind": "sections", "cut": True},
        {"slug": "fragmenta_varia", "title": "Fragmenta varia", "col": 1217, "pages": [626, 647], "kind": "sections"},
        {"slug": "sermo_maior_de_fide", "title": "Sermo maior de fide (with the pieces printed after it)", "col": 1265,
         "pages": [650, 665], "kind": "sections"},
        {"slug": "sermones_varii", "title": "Sermones et fragmenta (de patientia, in ramos palmarum, contra "
         "Macedonianos, contra Novatianos, de amuletis, de azymis)", "col": 1297, "pages": [666, 683],
         "kind": "sections"},
        {"slug": "epistolae_heortasticae_graece", "title": "Epistolae heortasticae: fragmenta Graeca", "col": 1433,
         "pages": [734, 739], "kind": "sections"},
    ],
    27: [
        # S. Athanasius, Opera, pars III (exegetica).  "col": first Migne column (running heads:
        # left column = 2p - 11 before the copy pp. 53-54, 2p - 15 up to p522, 2p - 35 after
        # the copy pp. 523-532, 2p - 55 after the copy pp. 673-682)
        {"slug": "epistola_ad_marcellinum", "title": "Epistola ad Marcellinum in interpretationem Psalmorum",
         "col": 11, "pages": [11, 28], "kind": "sections"},
        {"slug": "expositiones_in_psalmos", "title": "Argumentum in Psalmos; Expositiones in Psalmos", "col": 55,
         "pages": [33, 280], "kind": "sections"},
        {"slug": "fragmenta_in_psalmos", "title": "Fragmenta commentarii in Psalmos", "col": 547,
         "pages": [281, 302], "kind": "sections"},
        # Greek lemmata with Latin in the same lines on many pages (lower confidence there)
        {"slug": "de_titulis_psalmorum", "title": "De titulis Psalmorum (ed. Antonelli)", "col": 647,
         "pages": [331, 699], "kind": "sections"},
        {"slug": "fragmenta_exegetica", "title": "Fragmenta exegetica (in Job, in Cantica, in Matthaeum, in Lucam, "
         "in I ad Corinthios)", "col": 1345, "pages": [699, 731], "kind": "sections", "cut": True, "start": "ἈλΝΟΓʹ Τό γε μὴν λέγειν τὴν Γραφήν"},
    ],
    28: [
        # S. Athanasius, Opera, pars IV (dubia et spuria).  Works from the running heads of the
        # scan and the titles the layout model finds; "col": left column of the first page
        # (2p - 15 before, 2p - 19 after the copy pp. 407-408); Latin-only pieces excluded
        # (work/PG028/exclude_pages.txt).  A work starting under a title in mid-page is "cut".
        {"slug": "de_incarnatione_dei_verbi", "title": "De incarnatione Dei Verbi", "col": 25, "pages": [20, 22], "kind": "sections", "cut": True},
        {"slug": "de_communi_essentia", "title": "De communi essentia Patris et Filii et Spiritus sancti", "col": 29, "pages": [22, 47], "kind": "sections", "cut": True, "start": "Α. Περὶ ἐλευθερίας."},
        {"slug": "epistola_catholica", "title": "Epistola catholica", "col": 79, "pages": [48, 49], "kind": "sections"},
        {"slug": "refutatio_hypocriseos_meletii", "title": "Refutatio hypocriseos Meletii et Eusebii", "col": 85, "pages": [50, 51], "kind": "sections"},
        {"slug": "de_incarnatione_2", "title": "De incarnatione Dei Verbi (second piece in the running heads)", "col": 89, "pages": [52, 55], "kind": "sections", "cut": True},
        {"slug": "contra_sabellianos", "title": "Contra Sabellianos", "col": 95, "pages": [55, 68], "kind": "sections", "cut": True, "start": "i. Ἰουδαϊσμὸς ἀντικειται πρὸς Ἑλληνισμὸν, καὶ"},
        {"slug": "quod_unus_sit_christus", "title": "Quod unus sit Christus", "col": 121, "pages": [68, 73], "kind": "sections", "cut": True, "start": "x. Ἔδει μὲν τοὺς ἅπαξ ἀποπηδήσαντας τῆς Ἑλλην"},
        {"slug": "de_sabbatis_et_circumcisione", "title": "De sabbatis et circumcisione", "col": 133, "pages": [74, 78], "kind": "sections", "cut": True},
        {"slug": "homilia_de_semente", "title": "Homilia de semente", "col": 143, "pages": [79, 91], "kind": "sections", "cut": True},
        {"slug": "in_illud_profecti_in_pagum", "title": "In illud: Profecti in pagum", "col": 169, "pages": [92, 100], "kind": "sections"},
        {"slug": "de_passione_et_cruce", "title": "De passione et cruce Domini", "col": 185, "pages": [100, 132], "kind": "sections", "cut": True, "start": "Ξ. «Καὶ ἐλθόντες εἰς τόπον λεγόμενον Γολγοθᾶ,"},
        {"slug": "de_virginitate", "title": "De virginitate", "col": 251, "pages": [133, 148], "kind": "sections", "cut": True},
        {"slug": "synopsis_scripturae", "title": "Synopsis Scripturae sacrae", "col": 281, "pages": [149, 226], "kind": "sections"},
        {"slug": "disputatio_contra_arium", "title": "Disputatio contra Arium (in concilio Nicaeno)", "col": 439, "pages": [227, 258], "kind": "sections", "cut": True},
        {"slug": "sermo_contra_omnes_haereses", "title": "Sermo contra omnes haereses", "col": 501, "pages": [258, 269], "kind": "sections", "cut": True, "start": "ἃ. Τὸ προκείμενον ἀπὸ τοῦ Εὐαγγελίου τοῦ κατὰ"},
        {"slug": "historia_de_melchisedech", "title": "Historia de Melchisedech", "col": 525, "pages": [270, 273], "kind": "sections", "cut": True},
        {"slug": "liber_de_definitionibus", "title": "Liber de definitionibus", "col": 533, "pages": [274, 284], "kind": "sections", "cut": True},
        {"slug": "doctrina_ad_antiochum", "title": "Doctrina ad Antiochum ducem", "col": 551, "pages": [285, 302], "kind": "sections"},
        {"slug": "sermo_ad_antiochum_ducem", "title": "Sermo ad Antiochum ducem (de poenis inferni)", "col": 589, "pages": [302, 306], "kind": "sections"},
        {"slug": "quaestiones_ad_antiochum", "title": "Quaestiones ad Antiochum ducem", "col": 589, "pages": [306, 361], "kind": "sections", "cut": True, "start": "Πρὸς Ἀντίοχον ἄρχοντα, περὶ πλείστων καὶ"},
        {"slug": "quaestiones_aliae", "title": "Quaestiones in Scripturam, in N. T., in Psalmos, in epistolas Pauli, aliae", "col": 709, "pages": [362, 405], "kind": "sections"},
        {"slug": "de_miraculo_beryti", "title": "De miraculo Beryti (imago Christi)", "col": 797, "pages": [406, 412], "kind": "sections"},
        {"slug": "de_passione_imaginis", "title": "De passione imaginis D. N. Jesu Christi", "col": 805, "pages": [412, 415], "kind": "sections", "cut": True, "start": "i. Ἄρατε τοὺς ὀφθαλμοὺς τῆς διανοίας"},
        {"slug": "sermo_contra_latinos", "title": "Sermo contra Latinos", "col": 823, "pages": [421, 425], "kind": "sections", "cut": True},
        {"slug": "syntagma_doctrinae", "title": "Syntagma doctrinae (ad monachos)", "col": 831, "pages": [426, 434], "kind": "sections"},
        {"slug": "epistolae_ad_castorem", "title": "Epistolae ad Castorem", "col": 849, "pages": [434, 462], "kind": "sections", "cut": True, "start": "Ἐπειδή μοι προσέταξας, μακαριώτατε πάτερ Κά"},
        {"slug": "in_nativitatem_praecursoris", "title": "Homilia in nativitatem Praecursoris", "col": 905, "pages": [462, 466], "kind": "sections", "cut": True, "start": "ν. Χώραν μὲν ἀποχερσωθεῖσαν, καὶ ὀνάγρων κα"},
        {"slug": "in_annuntiationem", "title": "Sermo in annuntiationem Deiparae", "col": 913, "pages": [468, 479], "kind": "sections"},
        {"slug": "de_descriptione_deiparae", "title": "Sermo de descriptione Deiparae", "col": 943, "pages": [481, 488], "kind": "sections"},
        {"slug": "in_nativitatem_christi", "title": "Sermo in nativitatem Christi", "col": 959, "pages": [489, 496], "kind": "sections"},
        {"slug": "in_occursum_domini", "title": "Homilia in occursum Domini", "col": 973, "pages": [496, 509], "kind": "sections", "cut": True, "start": "Ι. Τὰ τῆς παρούσης ἱερᾶς πανηγύρεως ἡ εὐαγγε"},
        {"slug": "in_caecum_a_nativitate", "title": "Homilia in caecum a nativitate", "col": 1001, "pages": [510, 521], "kind": "sections", "cut": True},
        {"slug": "in_illud_euntes_in_castellum", "title": "Homilia in illud: Euntes in castellum", "col": 1023, "pages": [521, 533], "kind": "sections", "cut": True, "start": "Ἐκ τοῦ κατὰ Ματθαῖον Εὐαγγελίου εἰς τὸ· Πορεύ"},
        {"slug": "in_feriam_quartam", "title": "Sermo in feriam IV", "col": 1047, "pages": [533, 536], "kind": "sections", "cut": True, "start": "Α. Τοῦ Σωτῆρος τὰ πάθη, πένθος μὲν Ἰουδαίων, "},
        {"slug": "in_passionem_domini", "title": "Sermo in passionem Domini", "col": 1053, "pages": [536, 540], "kind": "sections", "cut": True, "start": "x. Μέγα μὲν οὐρανὸς δημιούργημα, καὶ τῆς ὁρωμ"},
        {"slug": "in_patres_et_prophetas", "title": "Homilia in SS. Patres et prophetas", "col": 1061, "pages": [540, 546], "kind": "sections", "cut": True, "start": "ἃ. Ἡ ποδηγοῦσα πίστις εἰς τὴν ὁδὸν τῆς θεογνω"},
        {"slug": "in_sanctum_pascha", "title": "Sermo in sanctum Pascha", "col": 1073, "pages": [546, 555], "kind": "sections", "cut": True, "start": "ἃ. Εἰ ταῖς τῶν ἀγγέλων ἐνῆν πρὸς τὸ παρὸν χρή"},
        {"slug": "in_assumptionem_domini", "title": "Sermo in assumptionem Domini", "col": 1091, "pages": [555, 559], "kind": "sections", "cut": True, "start": "i. Ἡ μὲν τῆς ἀναστάσεως μνήμη τὰ κατὰ τοῦ θα"},
        {"slug": "in_andream_et_exhortatorius", "title": "Encomium in S. Andream; Sermo exhortatorius", "col": 1101, "pages": [560, 566], "kind": "sections"},
        {"slug": "de_trinitate_dialogi", "title": "De sancta Trinitate dialogi V", "col": 1113, "pages": [567, 653], "kind": "sections"},
        {"slug": "contra_macedonianos_dialogi", "title": "Contra Macedonianos dialogi II", "col": 1289, "pages": [654, 678], "kind": "sections"},
        {"slug": "confutationes_propositionum", "title": "Confutationes quarumdam propositionum", "col": 1337, "pages": [678, 706], "kind": "sections", "cut": True, "start": "Τοῦ αὐτοῦ ἐπιστολὴ, προοιμίου δύναμιν ἔχουσα,"},
        {"slug": "syntagma_ad_politicum", "title": "Syntagma ad quemdam politicum", "col": 1401, "pages": [707, 713], "kind": "sections"},
        {"slug": "sermo_pro_renuntiantibus", "title": "Sermo pro iis qui saeculo renuntiarunt", "col": 1409, "pages": [714, 719], "kind": "sections", "cut": True},
        {"slug": "doctrina_ad_monachos", "title": "Doctrina ad monachos", "col": 1421, "pages": [720, 726], "kind": "sections"},
        {"slug": "epistolae_liberii_athanasii", "title": "Epistolae Liberii et Athanasii (Greek)", "col": 1441, "pages": [730, 731], "kind": "sections"},
        {"slug": "vita_syncleticae", "title": "Vita S. Syncleticae", "col": 1487, "pages": [753, 788], "kind": "sections"},
        {"slug": "epistola_ad_episcopum_persarum", "title": "Epistola ad episcopum Persarum", "col": 1557, "pages": [792, 793], "kind": "sections"},
        {"slug": "symbolum_quicumque", "title": "Symbolum Quicumque (Greek forms)", "col": 1581, "pages": [800, 810], "kind": "sections"},
        {"slug": "de_ratione_paschali", "title": "De ratione Paschali; fragmenta", "col": 1603, "pages": [811, 812], "kind": "sections", "cut": True},
        {"slug": "addenda", "title": "Addenda", "col": 1637, "pages": [828, 831], "kind": "sections"},
    ],
    29: [
        # S. Basilius, Opera, tomus I.  "col": first Migne column (running heads: left column =
        # 2p - 823, from p693 2p - 843 after the copy pp. 683-692).  The Greek Acoluthia triplicis
        # festi and Historia institutionis in the Prolegomena (pp. 341-411, Roman column numbers)
        # are in the merged text but not split as works.
        {"slug": "hexaemeron", "title": "Homiliae IX in Hexaemeron", "col": 3, "pages": [413, 515],
         "kind": "sections"},
        {"slug": "homiliae_in_psalmos", "title": "Homiliae in Psalmos", "col": 209, "pages": [516, 658],
         "kind": "sections"},
        {"slug": "adversus_eunomium", "title": "Adversus Eunomium libri V (IV-V dubii)", "col": 497,
         "pages": [660, 808], "kind": "sections"},
    ],
    30: [
        # S. Basilius, Appendix tomi I (opera dubia et spuria) and Eunomius' Apologia.  Main scan:
        # IA PatrologiaGraeca, Vol. 030 (a Google scan); "col": left column = 2p - 9 (cols. 715-718
        # and 803-806 are missing in the scan, see SCAN_FIXES).
        {"slug": "de_hominis_structura_et_de_paradiso", "title": "De hominis structura orationes I-II; De paradiso oratio",
         "col": 11, "pages": [10, 39], "kind": "sections"},
        {"slug": "homiliae_in_psalmos_spuriae", "title": "Homiliae in Psalmos (spuriae)", "col": 71, "pages": [40, 62],
         "kind": "sections", "cut": True},
        {"slug": "commentarius_in_isaiam", "title": "Enarratio in prophetam Isaiam (dubia)", "col": 117,
         "pages": [63, 338], "kind": "sections"},
        {"slug": "de_virginitate", "title": "De vera virginitate (ad Letoium)", "col": 669, "pages": [339, 405],
         "kind": "sections"},
        {"slug": "sermo_de_contubernalibus", "title": "Sermo de contubernalibus", "col": 809, "pages": [406, 414],
         "kind": "sections"},
        {"slug": "eunomii_apologia", "title": "Eunomius, Liber apologeticus", "col": 835, "pages": [418, 434],
         "kind": "sections", "cut": True},
    ],
    31: [
        # S. Basilius, tomus II: Homiliae et sermones, Ascetica, Appendix.  Main scan: IA
        # patrologiae_cursus_completus_gr_vol_031 (Google ZhfZAAAAMAA).  "col": first column from the
        # volume's index (Ordo rerum, PDF pp. 938-940) and the Greek titles in the IA OCR; running heads:
        # left column = 2p - 17 (pp. 90-399), 2p - 21 (402-575), 2p - 25 (578-629), 2p - 29 (632-817),
        # 2p - 33 (820-877); the steps are the four pairs of pages photographed twice (SCAN_FIXES).
        # Latin-only pieces (Liturgia Coptica, De consolatione in adversis, ...) are excluded pages.
        {"slug": "hom_01_de_jejunio_1", "title": "Homilia I de jejunio", "col": 163, "pages": [90, 100], "kind": "sections"},
        {"slug": "hom_02_de_jejunio_2", "title": "Homilia II de jejunio", "col": 185, "pages": [101, 107], "kind": "sections"},
        {"slug": "hom_03_attende_tibi_ipsi", "title": "Homilia III in illud: Attende tibi ipsi", "col": 197, "pages": [107, 117], "kind": "sections", "cut": True},
        {"slug": "hom_04_de_gratiarum_actione", "title": "Homilia IV de gratiarum actione", "col": 217, "pages": [117, 127], "kind": "sections", "cut": True},
        {"slug": "hom_05_in_julittam", "title": "Homilia V in martyrem Julittam", "col": 237, "pages": [127, 139], "kind": "sections", "cut": True, "start": "καὶ εἰς τὰ λειπόμενα τῆς προλεχθείσης ὁμι"},
        {"slug": "hom_06_destruam_horrea", "title": "Homilia VI in illud Lucae: Destruam horrea mea", "col": 261, "pages": [139, 147], "kind": "sections", "cut": True},
        {"slug": "hom_07_in_divites", "title": "Homilia VII in divites", "col": 277, "pages": [147, 160], "kind": "sections", "cut": True},
        {"slug": "hom_08_in_famem", "title": "Homilia VIII dicta tempore famis et siccitatis", "col": 304, "pages": [160, 173], "kind": "sections", "cut": True},
        {"slug": "hom_09_deus_non_auctor_malorum", "title": "Homilia IX quod Deus non est auctor malorum", "col": 329, "pages": [173, 185], "kind": "sections", "cut": True},
        {"slug": "hom_10_adversus_iratos", "title": "Homilia X adversus eos qui irascuntur", "col": 353, "pages": [185, 194], "kind": "sections", "cut": True},
        {"slug": "hom_11_de_invidia", "title": "Homilia XI de invidia", "col": 372, "pages": [194, 201], "kind": "sections", "cut": True},
        {"slug": "hom_12_in_principium_proverbiorum", "title": "Homilia XII in principium Proverbiorum", "col": 385, "pages": [201, 220], "kind": "sections", "cut": True},
        {"slug": "hom_13_exhortatoria_ad_baptismum", "title": "Homilia XIII exhortatoria ad sanctum baptisma", "col": 424, "pages": [220, 230], "kind": "sections", "cut": True},
        {"slug": "hom_14_in_ebriosos", "title": "Homilia XIV in ebriosos", "col": 444, "pages": [230, 240], "kind": "sections", "cut": True},
        {"slug": "hom_15_de_fide", "title": "Homilia XV de fide", "col": 464, "pages": [240, 244], "kind": "sections", "cut": True},
        {"slug": "hom_16_in_principio_erat_verbum", "title": "Homilia XVI in illud: In principio erat Verbum", "col": 472, "pages": [244, 250], "kind": "sections", "cut": True},
        {"slug": "hom_17_in_barlaam", "title": "Homilia XVII in Barlaam martyrem", "col": 484, "pages": [250, 253], "kind": "sections", "cut": True},
        {"slug": "hom_18_in_gordium", "title": "Homilia XVIII in Gordium martyrem", "col": 489, "pages": [253, 262], "kind": "sections", "cut": True},
        {"slug": "hom_19_in_quadraginta_martyres", "title": "Homilia XIX in sanctos quadraginta martyres", "col": 508, "pages": [262, 271], "kind": "sections", "cut": True},
        {"slug": "hom_20_de_humilitate", "title": "Homilia XX de humilitate", "col": 525, "pages": [271, 278], "kind": "sections", "cut": True},
        {"slug": "hom_21_quod_rebus_mundanis", "title": "Homilia XXI quod rebus mundanis adhaerendum non sit", "col": 540, "pages": [278, 290], "kind": "sections", "cut": True},
        {"slug": "hom_22_ad_adolescentes", "title": "Homilia XXII ad adolescentes (de legendis libris gentilium)", "col": 564, "pages": [290, 303], "kind": "sections", "cut": True},
        {"slug": "hom_23_in_mamantem", "title": "Homilia XXIII in sanctum martyrem Mamantem", "col": 589, "pages": [303, 308], "kind": "sections", "cut": True},
        {"slug": "hom_24_contra_sabellianos", "title": "Homilia XXIV contra Sabellianos, Arium et Anomoeos", "col": 600, "pages": [308, 318], "kind": "sections", "cut": True},
        {"slug": "praevia_institutio_ascetica", "title": "Praevia institutio ascetica", "col": 619, "pages": [318, 321], "kind": "sections", "cut": True},
        {"slug": "sermo_de_renuntiatione_saeculi", "title": "Sermo asceticus et exhortatio de renuntiatione saeculi", "col": 625, "pages": [321, 332], "kind": "sections", "cut": True, "start": "καὶ παραίνεσις περὶ ἀποταγῆς βίου, κὶ τελειώ"},
        {"slug": "sermo_de_ascetica_disciplina", "title": "Sermo de ascetica disciplina", "col": 648, "pages": [333, 335], "kind": "sections"},
        {"slug": "prooemium_de_judicio_dei", "title": "Prooemium de judicio Dei", "col": 653, "pages": [335, 346], "kind": "sections", "cut": True},
        {"slug": "de_fide", "title": "De fide", "col": 676, "pages": [346, 354], "kind": "sections", "cut": True},
        {"slug": "moralia", "title": "Moralia (with the index of the rules)", "col": 691, "pages": [354, 445], "kind": "sections", "cut": True},
        {"slug": "sermones_ascetici", "title": "Sermones ascetici I-II", "col": 869, "pages": [445, 455], "kind": "sections", "cut": True, "start": "ΡΟΓ ΑκΡθΖ ΛΟΓΟΣ ΑΣΗτΚΟ·."},
        {"slug": "regulae_fusius_tractatae", "title": "Regulae fusius tractatae", "col": 889, "pages": [455, 536], "kind": "sections", "cut": True},
        {"slug": "regulae_brevius_tractatae", "title": "Regulae brevius tractatae (with the index of the rules)", "col": 1051, "pages": [536, 667], "kind": "sections", "cut": True},
        {"slug": "poenae_et_epitimia", "title": "Poenae in monachos delinquentes; Epitimia in canonicas", "col": 1305, "pages": [667, 672], "kind": "sections", "cut": True},
        {"slug": "constitutiones_monasticae", "title": "Constitutiones monasticae (with the index of the chapters)", "col": 1315, "pages": [672, 728], "kind": "sections", "cut": True, "start": "αʹ Περὶ τοῦ δεῖν τὴν εὐχὴν προτιθέναι πάντων."},
        {"slug": "app_de_spiritu_sancto", "title": "Appendix: Homilia de Spiritu sancto", "col": 1429, "pages": [729, 733], "kind": "sections", "cut": True},
        {"slug": "app_in_lacizis", "title": "Appendix: Homilia dicta in Lacizis", "col": 1437, "pages": [733, 743], "kind": "sections", "cut": True, "start": "Α. Ἀνταγωνίζεται ὁ ἐχθρὸς, φιλονεικῶν τῷ ἔξωθ"},
        {"slug": "app_in_christi_generationem", "title": "Appendix: Homilia in sanctam Christi generationem", "col": 1457, "pages": [743, 752], "kind": "sections", "cut": True},
        {"slug": "app_de_poenitentia", "title": "Appendix: Homilia de poenitentia", "col": 1475, "pages": [752, 758], "kind": "sections", "cut": True},
        {"slug": "app_adversus_calumniatores", "title": "Appendix: Homilia adversus eos qui per calumniam dicunt dici a nobis deos tres", "col": 1487, "pages": [758, 763], "kind": "sections", "cut": True},
        {"slug": "app_ne_dederis_somnum", "title": "Appendix: Homilia in illud: Ne dederis somnum oculis tuis, and the piece after it", "col": 1497, "pages": [763, 771], "kind": "sections", "cut": True},
        {"slug": "de_baptismo", "title": "De baptismo libri II", "col": 1513, "pages": [771, 831], "kind": "sections", "cut": True},
        {"slug": "liturgia_alexandrina", "title": "Liturgia S. Basilii Alexandrina", "col": 1629, "pages": [831, 844], "kind": "sections", "cut": True},
        {"slug": "orationes_sive_exorcismi", "title": "Orationes sive exorcismi", "col": 1679, "pages": [856, 859], "kind": "sections"},
        {"slug": "sermo_de_sacerdotum_institutione", "title": "Sermo de sacerdotum institutione; Precatio altera", "col": 1685, "pages": [859, 860], "kind": "sections", "cut": True},
        {"slug": "de_misericordia_et_judicio", "title": "De misericordia et judicio", "col": 1705, "pages": [869, 873], "kind": "sections", "cut": True},
        {"slug": "homilia_consolatoria_ad_aegrotum", "title": "Homilia consolatoria ad aegrotum", "col": 1713, "pages": [873, 877], "kind": "sections", "cut": True},
    ],
    32: [
        # S. Basilius, tomus III: De Spiritu sancto, Epistolae (classes I-III, ep. 1-366), Appendix:
        # Symeon Metaphrastes, Sermones XXIV ex Basilio.  Main scan: IA patrologiae_cursus_completus_gr_vol_032.
        # Running heads: left column = 2p - 11 (pp. 39-198), 2p - 15 (201-264), 2p - 19 (267-372),
        # 2p - 23 (375-638), 2p - 27 (641-704); the steps are the four pairs of pages photographed twice.
        {"slug": "de_spiritu_sancto", "title": "De Spiritu sancto (ad Amphilochium)", "col": 67, "pages": [39, 114], "kind": "sections"},
        {"slug": "epistolae", "title": "Epistolae I-CCCLXVI (classes I-III)", "col": 219, "pages": [115, 567], "kind": "sections"},
        {"slug": "symeon_metaphrastes_sermones", "title": "Appendix: Symeon Metaphrastes, Sermones XXIV de moribus ex Basilio",
         "col": 1115, "pages": [569, 704], "kind": "sections"},
    ],
    33: [
        # S. Cyrillus Hierosolymitanus; Petrus II and Timotheus Alexandrini; Apollinaris; Diodorus Tarsensis.
        # Main scan: IA patrologiae_cursus_completus_gr_vol_033.  Running heads: left column = 2p - 11
        # (pp. 152-360), 2p - 15 (363-564), 2p - 19 (567-596), 2p - 23 (599-826); the steps are the three
        # pairs of pages photographed twice.  Touttee's Dissertationes, Milles' preface and notes, the
        # Descriptio ecclesiae Hierosolymitanae and the Latin notices are excluded pages.
        {"slug": "testimonia_veterum", "title": "Cyrillus: Veterum testimonia; tituli catecheseon", "col": 293, "pages": [152, 170], "kind": "sections"},
        {"slug": "procatechesis", "title": "Cyrillus: Procatechesis", "col": 331, "pages": [171, 188], "kind": "sections", "cut": True},
        {"slug": "catecheses_i_xviii", "title": "Cyrillus: Catecheses illuminandorum I-XVIII", "col": 369, "pages": [190, 540], "kind": "sections"},
        {"slug": "catecheses_mystagogicae", "title": "Cyrillus: Catecheses mystagogicae I-V", "col": 1065, "pages": [540, 575], "kind": "sections", "cut": True},
        {"slug": "homilia_in_paralyticum", "title": "Cyrillus: Homilia in paralyticum", "col": 1131, "pages": [575, 592], "kind": "sections", "cut": True},
        {"slug": "epistola_ad_constantium_et_fragmenta", "title": "Cyrillus: Epistola ad Constantium imperatorem; Fragmenta", "col": 1165, "pages": [592, 605], "kind": "sections", "cut": True},
        {"slug": "homilia_in_occursum_domini", "title": "Appendix: Homilia in occursum Domini (incerti)", "col": 1187, "pages": [605, 614], "kind": "sections", "cut": True},
        {"slug": "epistola_ad_augustinum_spuria", "title": "Appendix: Epistola ad Augustinum (spuria)", "col": 1205, "pages": [614, 616], "kind": "sections", "cut": True},
        {"slug": "petrus_ii_alexandrinus", "title": "Petrus II Alexandrinus: Epistola encyclica et alia", "col": 1275, "pages": [649, 657], "kind": "sections"},
        {"slug": "timotheus_alexandrinus", "title": "Timotheus Alexandrinus: Responsa canonica; Epistola", "col": 1295, "pages": [659, 665], "kind": "sections"},
        {"slug": "apollinaris_metaphrasis_psalmorum", "title": "Apollinaris Laodicenus: Metaphrasis Psalmorum", "col": 1313, "pages": [668, 784], "kind": "sections"},
        {"slug": "diodorus_tarsensis_fragmenta", "title": "Diodorus Tarsensis: Fragmenta (in Genesin, in Psalmos, ...); Addenda", "col": 1553, "pages": [788, 826], "kind": "sections"},
    ],
    35: [
        # S. Gregorius Nazianzenus I: Vita (auctore Gregorio presbytero); Orationes I-XXVI.  Main scan: IA
        # patrologiae_cursus_completus_gr_vol_035.  Running heads: left column = 2p - 19 (pp. 131-360), 2p - 23
        # (363-368), 2p - 27 (371-639); the steps are the two pairs of pages photographed twice.
        {"slug": "vita_gregorii", "title": "Vita S. Gregorii Theologi, auctore Gregorio presbytero", "col": 243, "pages": [131, 160], "kind": "sections"},
        {"slug": "oratio_01", "title": "Oratio I: In sanctum Pascha et in tarditatem", "col": 395, "pages": [207, 213], "kind": "sections"},
        {"slug": "oratio_02", "title": "Oratio II: Apologetica (de fuga)", "col": 407, "pages": [213, 268], "kind": "sections", "cut": True},
        {"slug": "oratio_03", "title": "Oratio III: Ad eos qui ipsum acciverant nec occurrerant", "col": 517, "pages": [268, 275], "kind": "sections", "cut": True},
        {"slug": "oratio_04", "title": "Oratio IV: Contra Julianum I", "col": 531, "pages": [275, 341], "kind": "sections", "cut": True},
        {"slug": "oratio_05", "title": "Oratio V: Contra Julianum II", "col": 664, "pages": [341, 374], "kind": "sections", "cut": True},
        {"slug": "oratio_06", "title": "Oratio VI: De pace I", "col": 721, "pages": [374, 391], "kind": "sections", "cut": True},
        {"slug": "oratio_07", "title": "Oratio VII: In laudem Caesarii fratris", "col": 755, "pages": [391, 408], "kind": "sections", "cut": True},
        {"slug": "oratio_08", "title": "Oratio VIII: In laudem sororis Gorgoniae", "col": 789, "pages": [408, 423], "kind": "sections", "cut": True},
        {"slug": "oratio_09", "title": "Oratio IX: Apologetica ad patrem", "col": 819, "pages": [423, 427], "kind": "sections", "cut": True},
        {"slug": "oratio_10", "title": "Oratio X: In seipsum, post reditum", "col": 828, "pages": [427, 429], "kind": "sections", "cut": True},
        {"slug": "oratio_11", "title": "Oratio XI: Ad Gregorium Nyssenum", "col": 832, "pages": [429, 435], "kind": "sections", "cut": True},
        {"slug": "oratio_12", "title": "Oratio XII: Ad patrem, cum ei curam ecclesiae commisisset", "col": 844, "pages": [435, 439], "kind": "sections", "cut": True},
        {"slug": "oratio_13", "title": "Oratio XIII: In consecratione Eulalii Doarensis", "col": 852, "pages": [439, 442], "kind": "sections", "cut": True},
        {"slug": "oratio_14", "title": "Oratio XIV: De pauperum amore", "col": 857, "pages": [442, 469], "kind": "sections", "cut": True},
        {"slug": "oratio_15", "title": "Oratio XV: In laudem Machabaeorum", "col": 912, "pages": [469, 480], "kind": "sections", "cut": True},
        {"slug": "oratio_16", "title": "Oratio XVI: In patrem tacentem propter plagam grandinis", "col": 933, "pages": [480, 495], "kind": "sections", "cut": True},
        {"slug": "oratio_17", "title": "Oratio XVII: Ad cives Nazianzenos et praefectum irascentem", "col": 964, "pages": [495, 506], "kind": "sections", "cut": True},
        {"slug": "oratio_18", "title": "Oratio XVIII: Funebris in patrem", "col": 985, "pages": [506, 535], "kind": "sections", "cut": True},
        {"slug": "oratio_19", "title": "Oratio XIX: Ad Julianum tributorum exaequatorem", "col": 1044, "pages": [535, 546], "kind": "sections", "cut": True},
        {"slug": "oratio_20", "title": "Oratio XX: De dogmate et constitutione episcoporum", "col": 1065, "pages": [546, 554], "kind": "sections", "cut": True},
        {"slug": "oratio_21", "title": "Oratio XXI: In laudem Athanasii", "col": 1081, "pages": [554, 579], "kind": "sections", "cut": True},
        {"slug": "oratio_22", "title": "Oratio XXII: De pace II", "col": 1132, "pages": [579, 589], "kind": "sections", "cut": True},
        {"slug": "oratio_23", "title": "Oratio XXIII: De pace III", "col": 1152, "pages": [589, 598], "kind": "sections", "cut": True},
        {"slug": "oratio_24", "title": "Oratio XXIV: In laudem Cypriani", "col": 1169, "pages": [598, 612], "kind": "sections", "cut": True},
        {"slug": "oratio_25", "title": "Oratio XXV: In laudem Heronis philosophi", "col": 1197, "pages": [612, 627], "kind": "sections", "cut": True},
        {"slug": "oratio_26", "title": "Oratio XXVI: In seipsum, cum rure rediisset", "col": 1228, "pages": [627, 639], "kind": "sections", "cut": True},
    ],
    36: [
        # S. Gregorius Nazianzenus II: Orationes XXVII-XLV; opuscula; liturgiae; commentators (Elias Cretensis,
        # Nicetas Serronius, Nonnus abbas, Basilius Minimus, scholia anonyma).  Main scan: IA
        # patrologiae_cursus_completus_gr_vol_036.  Running heads: left column = 2p - 9 (pp. 9-37), 2p - 29 (48-189),
        # 2p - 49 (200-507), 2p - 69 (518-665); the steps are three blocks of ten pages photographed twice
        # (pp. 38-47 = 28-37, 190-199 = 180-189, 508-517 = 498-507), left out in work/PG036/exclude_pages.txt.
        {"slug": "oratio_27", "title": "Oratio XXVII: Theologica I: Adversus Eunomianos", "col": 12, "pages": [10, 17], "kind": "sections"},
        {"slug": "oratio_28", "title": "Oratio XXVIII: Theologica II: De theologia", "col": 25, "pages": [17, 51], "kind": "sections", "cut": True},
        {"slug": "oratio_29", "title": "Oratio XXIX: Theologica III: De Filio I", "col": 73, "pages": [51, 66], "kind": "sections", "cut": True},
        {"slug": "oratio_30", "title": "Oratio XXX: Theologica IV: De Filio II", "col": 104, "pages": [66, 81], "kind": "sections", "cut": True},
        {"slug": "oratio_31", "title": "Oratio XXXI: Theologica V: De Spiritu sancto", "col": 133, "pages": [81, 101], "kind": "sections", "cut": True},
        {"slug": "oratio_32", "title": "Oratio XXXII: De moderatione in disputando", "col": 173, "pages": [101, 121], "kind": "sections", "cut": True},
        {"slug": "oratio_33", "title": "Oratio XXXIII: Contra Arianos et de seipso", "col": 213, "pages": [121, 135], "kind": "sections", "cut": True},
        {"slug": "oratio_34", "title": "Oratio XXXIV: In Aegyptiorum adventum", "col": 241, "pages": [135, 143], "kind": "sections", "cut": True},
        {"slug": "oratio_35", "title": "Oratio XXXV: In martyres et adversus Arianos (spuria)", "col": 257, "pages": [143, 147], "kind": "sections", "cut": True},
        {"slug": "oratio_36", "title": "Oratio XXXVI: De seipso et ad eos qui ipsum cathedram Constantinopolitanam affectare dicebant", "col": 265, "pages": [147, 155], "kind": "sections", "cut": True},
        {"slug": "oratio_37", "title": "Oratio XXXVII: In dictum Evangelii: Cum consummasset Jesus hos sermones", "col": 281, "pages": [155, 170], "kind": "sections", "cut": True},
        {"slug": "oratio_38", "title": "Oratio XXXVIII: In Theophania (In Natalem Salvatoris)", "col": 312, "pages": [170, 182], "kind": "sections", "cut": True},
        {"slug": "oratio_39", "title": "Oratio XXXIX: In sancta Lumina", "col": 336, "pages": [182, 204], "kind": "sections", "cut": True},
        {"slug": "oratio_40", "title": "Oratio XL: In sanctum Baptisma", "col": 360, "pages": [204, 238], "kind": "sections", "cut": True},
        {"slug": "oratio_41", "title": "Oratio XLI: In Pentecosten", "col": 428, "pages": [238, 253], "kind": "sections", "cut": True},
        {"slug": "oratio_42", "title": "Oratio XLII: Supremum vale (coram 150 episcopis)", "col": 457, "pages": [253, 271], "kind": "sections", "cut": True},
        {"slug": "oratio_43", "title": "Oratio XLIII: Funebris in laudem Basilii Magni", "col": 493, "pages": [271, 328], "kind": "sections", "cut": True},
        {"slug": "oratio_44", "title": "Oratio XLIV: In novam Dominicam", "col": 608, "pages": [328, 336], "kind": "sections", "cut": True},
        {"slug": "oratio_45", "title": "Oratio XLV: In sanctum Pascha", "col": 624, "pages": [336, 356], "kind": "sections", "cut": True},
        {"slug": "opuscula_appendix", "title": "Significatio in Ezechielem; De fide orthodoxa (spuria); Fragmentum ex oratione contra astronomos", "col": 665, "pages": [357, 362], "kind": "sections", "cut": True},
        {"slug": "liturgiae", "title": "Liturgia S. Gregorii Coptica (Greek parts) et Alexandrina; Precatio et exorcismus", "col": 677, "pages": [363, 391], "kind": "sections"},
        {"slug": "elias_cretensis_commentarii", "title": "Elias Cretensis: Commentarii in XIX orationes S. Gregorii (with addenda)", "col": 757, "pages": [403, 475], "kind": "sections"},
        {"slug": "scholia_varia", "title": "Scholia in S. Gregorii orationes (Basilius?)", "col": 903, "pages": [476, 482], "kind": "sections"},
        {"slug": "nicetas_serronius_commentarii", "title": "Nicetas Serronius: Commentarii in orationes S. Gregorii (with notice)", "col": 933, "pages": [491, 526], "kind": "sections"},
        {"slug": "nonnus_abbas", "title": "Nonnus abbas: Collectio et expositio historiarum in orationes S. Gregorii", "col": 985, "pages": [527, 570], "kind": "sections"},
        {"slug": "basilius_minimus_scholia", "title": "Basilius Minimus: Scholia in orationes S. Gregorii", "col": 1073, "pages": [571, 636], "kind": "sections"},
        {"slug": "scholia_anonyma_in_julianum", "title": "Anonymi scholia in orationes contra Julianum", "col": 1205, "pages": [637, 665], "kind": "sections"},
    ],
    37: [
        # S. Gregorius Nazianzenus III: Epistolae; Testamentum; Carmina, liber I (theologica: dogmatica,
        # moralia) and liber II (historica: de seipso, quae spectant ad alios).  Main scan: IA
        # patrologiae_cursus_completus_gr_vol_037, in order with no repeated pages.  Running heads: left
        # column = 2p - 11 (pp. 16-805).  Pp. 1-15 (title, Latin prefaces) and 806-811 (Latin index) are
        # excluded pages.  P. 266 holds the end of I.1.38 (left) and the title of I.2.1 (right): kept whole
        # in the dogmatica, the moralia begin with p. 267.
        {"slug": "epistolae", "title": "Epistolae (I-CCXLIX, with the Epistolae theologicae)", "col": 21, "pages": [16, 199], "kind": "sections"},
        {"slug": "testamentum", "title": "Testamentum", "col": 389, "pages": [200, 203], "kind": "sections"},
        {"slug": "carmina_dogmatica", "title": "Carmina, liber I, sectio I: Poemata dogmatica", "col": 397, "pages": [204, 266], "kind": "sections"},
        {"slug": "carmina_moralia", "title": "Carmina, liber I, sectio II: Poemata moralia", "col": 523, "pages": [266, 489], "kind": "sections", "cut": True, "start": "Αʹ. Παρθενίης ἔπαινος."},
        {"slug": "carmina_de_seipso", "title": "Carmina, liber II, sectio I: Poemata de seipso", "col": 969, "pages": [490, 730], "kind": "sections"},
        {"slug": "carmina_ad_alios", "title": "Carmina, liber II, sectio II: Poemata quae spectant ad alios", "col": 1451, "pages": [731, 805], "kind": "sections"},
    ],
    38: [
        # S. Gregorius Nazianzenus IV: Carmina II.2 (epitaphia, epigrammata); Christus patiens (appendix);
        # Cosmas Hierosolymitanus, Nicetas David and an anonymous paraphrast on the Carmina; S. Caesarius
        # (Pseudo-Caesarius), Dialogi IV.  Main scan: IA patrologiae_cursus_completus_gr_vol_038, in order
        # with no repeated pages.  Running heads: left column = 2p - 11 (pp. 10-600).  Excluded pages: 1-9
        # (title pages), the Latin notices pp. 71, 175, 346, 429-430, and the indexes pp. 601-657.
        {"slug": "epitaphia_et_epigrammata", "title": "Carmina, liber II, sectio II (cont.): Epitaphia; Epigrammata", "col": 9, "pages": [10, 70], "kind": "sections"},
        {"slug": "christus_patiens", "title": "Appendix: Christus patiens (tragoedia)", "col": 133, "pages": [72, 174], "kind": "sections"},
        {"slug": "cosmas_hierosolymitanus_commentarii", "title": "Cosmas Hierosolymitanus: Collectio et expositio historiarum in carmina S. Gregorii (with index)", "col": 341, "pages": [176, 345], "kind": "sections"},
        {"slug": "nicetas_david_paraphrasis", "title": "Nicetas David: Paraphrasis carminum arcanorum S. Gregorii (with an anonymous paraphrasis)", "col": 683, "pages": [347, 428], "kind": "sections"},
        {"slug": "caesarius_dialogi", "title": "S. Caesarius (Pseudo-Caesarius): Dialogi IV (Quaestiones et responsiones)", "col": 851, "pages": [431, 600], "kind": "sections"},
    ],
    44: [
        # S. Gregorius Nyssenus I: exegetical works.  Main scan: IA patrologiae_cursus_completus_gr_vol_044.
        # Running heads: left column = 2p - 15 (pp. 38-258), 2p - 35 (269-689); pp. 259-268 are a second copy of
        # pp. 249-258 (In inscriptiones Psalmorum), photographed twice, left out in work/PG044/exclude_pages.txt.
        # Excluded too: pp. 1-37 (title pages, Latin prolegomena) and 690-727 (Variorum notae, indexes).
        {"slug": "hexaemeron", "title": "Apologia in Hexaemeron", "col": 61, "pages": [38, 69], "kind": "sections"},
        {"slug": "de_hominis_opificio", "title": "De hominis opificio (with Nicetas' epigram)", "col": 123, "pages": [69, 135], "kind": "sections", "cut": True},
        {"slug": "in_verba_faciamus_hominem", "title": "In verba: Faciamus hominem ad imaginem et similitudinem nostram, orationes II (dubiae)", "col": 257, "pages": [136, 156], "kind": "sections"},
        {"slug": "de_vita_moysis", "title": "De vita Moysis", "col": 297, "pages": [156, 222], "kind": "sections", "cut": True},
        {"slug": "in_inscriptiones_psalmorum", "title": "In inscriptiones Psalmorum", "col": 431, "pages": [223, 321], "kind": "sections"},
        {"slug": "in_sextum_psalmum", "title": "In sextum Psalmum, pro octava", "col": 607, "pages": [321, 325], "kind": "sections", "cut": True},
        {"slug": "in_ecclesiasten", "title": "In Ecclesiasten homiliae VIII", "col": 616, "pages": [325, 394], "kind": "sections", "cut": True},
        {"slug": "in_canticum_canticorum", "title": "In Canticum canticorum homiliae XV", "col": 755, "pages": [395, 577], "kind": "sections"},
        {"slug": "de_oratione_dominica", "title": "De oratione dominica orationes V", "col": 1119, "pages": [577, 614], "kind": "sections", "cut": True},
        {"slug": "de_beatitudinibus", "title": "De beatitudinibus orationes VIII", "col": 1193, "pages": [614, 668], "kind": "sections", "cut": True},
        {"slug": "in_illud_tunc_et_ipse_filius", "title": "In illud: Tunc et ipse Filius subjicietur (1 Cor 15:28)", "col": 1303, "pages": [669, 680], "kind": "sections"},
        {"slug": "de_eo_quid_sit_ad_imaginem", "title": "Appendix: De eo quid sit ad imaginem Dei et ad similitudinem (dubium)", "col": 1327, "pages": [681, 689], "kind": "sections"},
    ],
    45: [
        # S. Gregorius Nyssenus II: dogmatic works.  Main scan: IA patrologiae_cursus_completus_gr_vol_045, in
        # order with no repeated pages.  Running heads: left column = 2p - 15 (pp. 12-674).  Excluded pages: 1-11
        # (title pages) and 675-689 (Variorum notae, index).  Contra Eunomium in Migne's twelve books plus
        # liber XIIb (= book II in Jaeger's edition, against Eunomius' second Apology); each book with its
        # list of chapters.
        {"slug": "oratio_catechetica", "title": "Oratio catechetica magna", "col": 9, "pages": [12, 60], "kind": "sections"},
        {"slug": "de_pythonissa", "title": "De pythonissa (De engastrimytho), ad Theodosium episcopum", "col": 107, "pages": [61, 64], "kind": "sections"},
        {"slug": "ad_ablabium_quod_non_sint_tres_dii", "title": "Ad Ablabium, quod non sint tres dii", "col": 115, "pages": [65, 75], "kind": "sections"},
        {"slug": "ad_simplicium_de_fide", "title": "Ad Simplicium, de fide", "col": 135, "pages": [75, 80], "kind": "sections", "cut": True},
        {"slug": "contra_fatum", "title": "Contra fatum", "col": 145, "pages": [80, 95], "kind": "sections", "cut": True},
        {"slug": "ad_graecos_ex_communibus_notionibus", "title": "Ad Graecos, ex communibus notionibus", "col": 175, "pages": [95, 101], "kind": "sections", "cut": True},
        {"slug": "de_anima", "title": "De anima (dubium)", "col": 187, "pages": [101, 118], "kind": "sections", "cut": True},
        {"slug": "epistola_canonica_ad_letoium", "title": "Epistola canonica ad Letoium Melitenes episcopum", "col": 221, "pages": [118, 125], "kind": "sections", "cut": True},
        {"slug": "epistolae_ad_petrum", "title": "Contra Eunomium: Gregory's letter to Peter of Sebaste and Peter's reply", "col": 237, "pages": [126, 129], "kind": "sections"},
        {"slug": "contra_eunomium_i", "title": "Contra Eunomium, liber I (Migne's numbering)", "col": 243, "pages": [130, 239], "kind": "sections"},
        {"slug": "contra_eunomium_ii", "title": "Contra Eunomium, liber II (Migne's numbering)", "col": 463, "pages": [239, 293], "kind": "sections", "cut": True},
        {"slug": "contra_eunomium_iii", "title": "Contra Eunomium, liber III (Migne's numbering)", "col": 571, "pages": [293, 315], "kind": "sections", "cut": True},
        {"slug": "contra_eunomium_iv", "title": "Contra Eunomium, liber IV (Migne's numbering)", "col": 615, "pages": [316, 346], "kind": "sections"},
        {"slug": "contra_eunomium_v", "title": "Contra Eunomium, liber V (Migne's numbering)", "col": 677, "pages": [347, 362], "kind": "sections"},
        {"slug": "contra_eunomium_vi", "title": "Contra Eunomium, liber VI (Migne's numbering)", "col": 709, "pages": [362, 376], "kind": "sections", "cut": True},
        {"slug": "contra_eunomium_vii", "title": "Contra Eunomium, liber VII (Migne's numbering)", "col": 737, "pages": [377, 390], "kind": "sections"},
        {"slug": "contra_eunomium_viii", "title": "Contra Eunomium, liber VIII (Migne's numbering)", "col": 765, "pages": [391, 407], "kind": "sections"},
        {"slug": "contra_eunomium_ix", "title": "Contra Eunomium, liber IX (Migne's numbering)", "col": 799, "pages": [408, 420], "kind": "sections"},
        {"slug": "contra_eunomium_x", "title": "Contra Eunomium, liber X (Migne's numbering)", "col": 825, "pages": [421, 434], "kind": "sections"},
        {"slug": "contra_eunomium_xi", "title": "Contra Eunomium, liber XI (Migne's numbering)", "col": 853, "pages": [436, 449], "kind": "sections"},
        {"slug": "contra_eunomium_xii", "title": "Contra Eunomium, liber XII (Migne's numbering)", "col": 883, "pages": [449, 461], "kind": "sections", "cut": True},
        {"slug": "contra_eunomium_xiib", "title": "Contra Eunomium, liber XIIb: In secundum Eunomii librum (Jaeger's book II)", "col": 909, "pages": [462, 568], "kind": "sections"},
        {"slug": "antirrheticus_adversus_apolinarium", "title": "Antirrheticus adversus Apolinarium", "col": 1123, "pages": [569, 642], "kind": "sections", "cut": True},
        {"slug": "ad_theophilum_adversus_apollinaristas", "title": "Ad Theophilum, adversus Apollinaristas", "col": 1269, "pages": [642, 646], "kind": "sections", "cut": True},
        {"slug": "adversus_arium_et_sabellium", "title": "Adversus Arium et Sabellium (dubium)", "col": 1281, "pages": [648, 658], "kind": "sections"},
        {"slug": "adversus_macedonianos", "title": "Adversus Macedonianos, de Spiritu sancto", "col": 1301, "pages": [658, 674], "kind": "sections", "cut": True},
    ],
    46: [
        # S. Gregorius Nyssenus III: ascetic and moral works, homilies, Lives, Letters.  Main scan: IA
        # patrologiae_cursus_completus_gr_vol_046, in order with no repeated pages.  Running heads: left
        # column = 2p - 15 (pp. 13-597).  Excluded pages: 1-12 (title pages, Monitum), 125 (notices on the Ad
        # Eustathium de Trinitate = PG 32 Basil ep. 189, and the Ad Tatianum de anima), 277 (notices on three
        # pieces printed in other volumes), 598-649 (Variorum notae, indexes).
        {"slug": "de_anima_et_resurrectione", "title": "De anima et resurrectione (Macrinia)", "col": 11, "pages": [13, 87], "kind": "sections"},
        {"slug": "de_infantibus_praemature_abreptis", "title": "De infantibus praemature abreptis", "col": 161, "pages": [88, 104], "kind": "sections"},
        {"slug": "testimonia_adversus_judaeos", "title": "Testimonia adversus Judaeos (dubium)", "col": 193, "pages": [104, 124], "kind": "sections", "cut": True},
        {"slug": "ad_harmonium_de_professione_christiana", "title": "Ad Harmonium, quid nomen professiove Christianorum sibi velit", "col": 237, "pages": [126, 133], "kind": "sections"},
        {"slug": "de_perfectione", "title": "De perfectione, ad Olympium monachum", "col": 251, "pages": [133, 151], "kind": "sections", "cut": True},
        {"slug": "de_instituto_christiano", "title": "De instituto christiano", "col": 287, "pages": [151, 161], "kind": "sections", "cut": True},
        {"slug": "adversus_eos_qui_castigationes_aegre_ferunt", "title": "Adversus eos qui castigationes aegre ferunt", "col": 307, "pages": [161, 166], "kind": "sections", "cut": True},
        {"slug": "de_virginitate", "title": "De virginitate", "col": 317, "pages": [166, 215], "kind": "sections", "cut": True},
        {"slug": "adversus_eos_qui_differunt_baptismum", "title": "Adversus eos qui differunt baptismum", "col": 415, "pages": [215, 223], "kind": "sections", "cut": True},
        {"slug": "contra_usurarios", "title": "Contra usurarios", "col": 433, "pages": [224, 234], "kind": "sections"},
        {"slug": "de_beneficentia", "title": "De beneficentia (De pauperibus amandis I)", "col": 453, "pages": [234, 242], "kind": "sections", "cut": True},
        {"slug": "in_illud_quatenus_uni_ex_his", "title": "In illud: Quatenus uni ex his fecistis (De pauperibus amandis II)", "col": 471, "pages": [243, 252], "kind": "sections"},
        {"slug": "contra_fornicarios", "title": "Contra fornicarios", "col": 489, "pages": [252, 256], "kind": "sections", "cut": True},
        {"slug": "de_mortuis", "title": "De mortuis", "col": 497, "pages": [256, 276], "kind": "sections", "cut": True},
        {"slug": "contra_manichaeos_syllogismi", "title": "Contra Manichaeos syllogismi decem", "col": 541, "pages": [278, 279], "kind": "sections"},
        {"slug": "in_suam_ordinationem", "title": "In suam ordinationem", "col": 543, "pages": [279, 295], "kind": "sections", "cut": True},
        {"slug": "in_diem_luminum", "title": "In diem luminum (In baptismum Christi)", "col": 577, "pages": [296, 307], "kind": "sections"},
        {"slug": "in_sanctum_pascha_orationes_v", "title": "In sanctum Pascha et de tridui spatio orationes V", "col": 599, "pages": [307, 352], "kind": "sections", "cut": True},
        {"slug": "in_ascensionem_christi", "title": "In ascensionem Christi", "col": 689, "pages": [352, 354], "kind": "sections", "cut": True},
        {"slug": "de_spiritu_sancto_in_pentecosten", "title": "De Spiritu sancto, sive in Pentecosten", "col": 695, "pages": [355, 358], "kind": "sections"},
        {"slug": "in_sanctum_stephanum_i", "title": "In sanctum Stephanum I", "col": 701, "pages": [358, 367], "kind": "sections", "cut": True},
        {"slug": "in_sanctum_stephanum_ii", "title": "In sanctum Stephanum II", "col": 721, "pages": [368, 375], "kind": "sections"},
        {"slug": "de_sancto_theodoro", "title": "De sancto Theodoro martyre", "col": 735, "pages": [375, 382], "kind": "sections", "cut": True},
        {"slug": "in_xl_martyres_i", "title": "In XL martyres I (Ia-Ib)", "col": 749, "pages": [382, 393], "kind": "sections", "cut": True},
        {"slug": "in_xl_martyres_ii", "title": "In XL martyres II", "col": 773, "pages": [394, 401], "kind": "sections"},
        {"slug": "in_basilium_fratrem", "title": "In Basilium fratrem", "col": 787, "pages": [401, 417], "kind": "sections", "cut": True},
        {"slug": "de_vita_ephraem", "title": "De vita S. Ephraem Syri", "col": 819, "pages": [417, 433], "kind": "sections", "cut": True},
        {"slug": "in_meletium", "title": "Oratio funebris in Meletium episcopum", "col": 851, "pages": [433, 439], "kind": "sections", "cut": True},
        {"slug": "in_pulcheriam", "title": "Oratio consolatoria in Pulcheriam", "col": 863, "pages": [439, 446], "kind": "sections", "cut": True},
        {"slug": "in_flacillam", "title": "Oratio funebris in Flacillam imperatricem", "col": 877, "pages": [446, 453], "kind": "sections", "cut": True},
        {"slug": "de_vita_gregorii_thaumaturgi", "title": "De vita S. Gregorii Thaumaturgi", "col": 893, "pages": [454, 487], "kind": "sections"},
        {"slug": "vita_macrinae", "title": "Vita S. Macrinae", "col": 959, "pages": [487, 507], "kind": "sections", "cut": True},
        {"slug": "epistolae", "title": "Epistolae", "col": 1000, "pages": [507, 570], "kind": "sections", "cut": True},
        {"slug": "in_diem_natalem_christi", "title": "In diem natalem Christi", "col": 1127, "pages": [571, 583], "kind": "sections"},
        {"slug": "in_occursum_domini", "title": "In occursum Domini (dubium)", "col": 1151, "pages": [583, 597], "kind": "sections", "cut": True},
    ],
    47: [
        # S. Joannes Chrysostomus I: prolegomena, Palladius' Dialogus, ascetic treatises.  Main scan: IA
        # patrologiae_cursus_completus_gr_vol_047.  Greek and Latin on separate pages under the same column
        # numbers; the Latin pages are excluded and dropped, so the Migne column is 2e + c over the Greek
        # pages (e = index among them), re-anchored after each Latin Monitum (pp. 277-279, 384-386).
        {"slug": "testimonia_de_vita", "title": "Prolegomena: Greek testimonies on Chrysostom's life (Martyrius of Antioch, Georgius etc.; Roman column numbers XLIII ff.)", "col": 43, "pages": [33, 55], "kind": "sections"},
        {"slug": "palladii_dialogus", "title": "Palladius, Dialogus de vita S. Joannis Chrysostomi", "col": 5, "pages": [61, 137], "kind": "sections"},
        {"slug": "ad_theodorum_lapsum_i", "title": "Ad Theodorum lapsum I", "col": 277, "pages": [237, 268], "kind": "sections"},
        {"slug": "ad_theodorum_lapsum_ii", "title": "Ad Theodorum lapsum II", "col": 309, "pages": [269, 276], "kind": "sections"},
        {"slug": "adversus_oppugnatores_i", "title": "Adversus oppugnatores vitae monasticae I", "col": 319, "pages": [280, 292], "kind": "sections"},
        {"slug": "adversus_oppugnatores_ii", "title": "Adversus oppugnatores vitae monasticae II: ad patrem infidelem", "col": 331, "pages": [292, 308], "kind": "sections", "cut": True},
        {"slug": "adversus_oppugnatores_iii", "title": "Adversus oppugnatores vitae monasticae III: ad patrem fidelem", "col": 349, "pages": [309, 352], "kind": "sections"},
        {"slug": "de_compunctione_i", "title": "De compunctione I, ad Demetrium", "col": 393, "pages": [355, 373], "kind": "sections"},
        {"slug": "de_compunctione_ii", "title": "De compunctione II, ad Stelechium", "col": 411, "pages": [374, 383], "kind": "sections"},
        {"slug": "ad_stagirium_i", "title": "Ad Stagirium a daemone vexatum I", "col": 425, "pages": [387, 410], "kind": "sections"},
        {"slug": "ad_stagirium_ii", "title": "Ad Stagirium a daemone vexatum II", "col": 447, "pages": [410, 434], "kind": "sections", "cut": True},
        {"slug": "ad_stagirium_iii", "title": "Ad Stagirium a daemone vexatum III", "col": 471, "pages": [434, 458], "kind": "sections", "cut": True},
        {"slug": "contra_eos_qui_subintroductas_habent", "title": "Contra eos qui subintroductas habent virgines", "col": 495, "pages": [458, 475], "kind": "sections", "cut": True},
        {"slug": "quod_regulares_feminae", "title": "Quod regulares feminae viris cohabitare non debeant", "col": 513, "pages": [475, 494], "kind": "sections", "cut": True},
    ],
    48: [
        # S. Joannes Chrysostomus II: De virginitate, De sacerdotio, Contra Anomoeos, Adversus Judaeos, De Lazaro; spuria.  Main scan IA patrologiae_cursus_completus_gr_vol_048;
        # Greek and Latin pages alternate under the same columns (Latin excluded and dropped); works
        # begin under titles in mid-page, so every work after the first is "cut".
        {"slug": "de_virginitate", "title": "De virginitate", "col": 533, "pages": [13, 76], "kind": "sections"},
        {"slug": "ad_viduam_juniorem", "title": "Ad viduam juniorem", "col": 599, "pages": [80, 89], "kind": "sections"},
        {"slug": "de_non_iterando_conjugio", "title": "De non iterando conjugio", "col": 609, "pages": [89, 103], "kind": "sections", "cut": True},
        {"slug": "de_sacerdotio_i", "title": "De sacerdotio I", "col": 623, "pages": [104, 112], "kind": "sections"},
        {"slug": "de_sacerdotio_ii", "title": "De sacerdotio II", "col": 631, "pages": [112, 120], "kind": "sections", "cut": True},
        {"slug": "de_sacerdotio_iii", "title": "De sacerdotio III", "col": 639, "pages": [120, 140], "kind": "sections", "cut": True},
        {"slug": "de_sacerdotio_iv", "title": "De sacerdotio IV", "col": 659, "pages": [140, 152], "kind": "sections", "cut": True},
        {"slug": "de_sacerdotio_v", "title": "De sacerdotio V", "col": 671, "pages": [152, 157], "kind": "sections", "cut": True},
        {"slug": "de_sacerdotio_vi", "title": "De sacerdotio VI", "col": 677, "pages": [157, 173], "kind": "sections", "cut": True},
        {"slug": "sermo_cum_presbyter_fuit_ordinatus", "title": "Sermo cum presbyter fuit ordinatus", "col": 693, "pages": [173, 181], "kind": "sections", "cut": True},
        {"slug": "contra_anomoeos_i", "title": "De incomprehensibili Dei natura (Contra Anomoeos I)", "col": 701, "pages": [181, 189], "kind": "sections", "cut": True},
        {"slug": "contra_anomoeos_ii", "title": "De incomprehensibili Dei natura (Contra Anomoeos II)", "col": 709, "pages": [189, 200], "kind": "sections", "cut": True},
        {"slug": "contra_anomoeos_iii", "title": "De incomprehensibili Dei natura (Contra Anomoeos III)", "col": 719, "pages": [200, 208], "kind": "sections", "cut": True},
        {"slug": "contra_anomoeos_iv", "title": "De incomprehensibili Dei natura (Contra Anomoeos IV)", "col": 727, "pages": [208, 216], "kind": "sections", "cut": True},
        {"slug": "contra_anomoeos_v", "title": "De incomprehensibili Dei natura (Contra Anomoeos V)", "col": 735, "pages": [216, 228], "kind": "sections", "cut": True},
        {"slug": "contra_anomoeos_vi", "title": "Contra Anomoeos VI: De beato Philogonio", "col": 747, "pages": [228, 236], "kind": "sections", "cut": True},
        {"slug": "contra_anomoeos_vii", "title": "Contra Anomoeos VII: De consubstantiali", "col": 755, "pages": [236, 248], "kind": "sections", "cut": True},
        {"slug": "contra_anomoeos_viii", "title": "Contra Anomoeos VIII: De petitione matris filiorum Zebedaei", "col": 767, "pages": [248, 260], "kind": "sections", "cut": True},
        {"slug": "contra_anomoeos_ix", "title": "Contra Anomoeos IX: In quatriduanum Lazarum", "col": 779, "pages": [260, 264], "kind": "sections", "cut": True},
        {"slug": "contra_anomoeos_x", "title": "Contra Anomoeos X: De Christi precibus", "col": 783, "pages": [264, 276], "kind": "sections", "cut": True},
        {"slug": "contra_anomoeos_xi", "title": "Contra Anomoeos XI", "col": 795, "pages": [276, 281], "kind": "sections", "cut": True},
        {"slug": "contra_anomoeos_xii", "title": "Contra Anomoeos XII: De Christi divinitate", "col": 801, "pages": [281, 293], "kind": "sections", "cut": True},
        {"slug": "contra_judaeos_et_gentiles", "title": "Contra Judaeos et gentiles quod Christus sit Deus", "col": 813, "pages": [293, 324], "kind": "sections", "cut": True},
        {"slug": "adversus_judaeos_i", "title": "Adversus Judaeos I", "col": 843, "pages": [324, 337], "kind": "sections", "cut": True},
        {"slug": "adversus_judaeos_ii", "title": "Adversus Judaeos II", "col": 857, "pages": [337, 341], "kind": "sections", "cut": True},
        {"slug": "adversus_judaeos_iii", "title": "Adversus Judaeos III", "col": 861, "pages": [341, 352], "kind": "sections", "cut": True},
        {"slug": "adversus_judaeos_iv", "title": "Adversus Judaeos IV", "col": 871, "pages": [352, 364], "kind": "sections", "cut": True},
        {"slug": "adversus_judaeos_v", "title": "Adversus Judaeos V", "col": 883, "pages": [364, 384], "kind": "sections", "cut": True},
        {"slug": "adversus_judaeos_vi", "title": "Adversus Judaeos VI", "col": 903, "pages": [384, 396], "kind": "sections", "cut": True},
        {"slug": "adversus_judaeos_vii", "title": "Adversus Judaeos VII", "col": 915, "pages": [396, 408], "kind": "sections", "cut": True},
        {"slug": "adversus_judaeos_viii", "title": "Adversus Judaeos VIII", "col": 927, "pages": [408, 425], "kind": "sections", "cut": True},
        {"slug": "de_anathemate", "title": "De anathemate", "col": 945, "pages": [425, 433], "kind": "sections", "cut": True},
        {"slug": "in_kalendas", "title": "In Kalendas", "col": 953, "pages": [433, 444], "kind": "sections", "cut": True},
        {"slug": "de_lazaro_i", "title": "De Lazaro I", "col": 963, "pages": [444, 461], "kind": "sections", "cut": True},
        {"slug": "de_lazaro_ii", "title": "De Lazaro II", "col": 981, "pages": [461, 472], "kind": "sections", "cut": True},
        {"slug": "de_lazaro_iii", "title": "De Lazaro III", "col": 991, "pages": [472, 485], "kind": "sections", "cut": True},
        {"slug": "de_lazaro_iv", "title": "De Lazaro IV", "col": 1005, "pages": [485, 497], "kind": "sections", "cut": True},
        {"slug": "de_lazaro_v", "title": "De Lazaro V", "col": 1017, "pages": [497, 508], "kind": "sections", "cut": True},
        {"slug": "de_lazaro_vi", "title": "De Lazaro VI", "col": 1027, "pages": [508, 524], "kind": "sections", "cut": True},
        {"slug": "de_lazaro_vii", "title": "De Lazaro VII", "col": 1043, "pages": [524, 533], "kind": "sections", "cut": True},
        {"slug": "spuria_quod_non_oportet_ridere", "title": "Spuria: Quod non oportet ridere et jocari (ascetam)", "col": 1055, "pages": [536, 540], "kind": "sections"},
        {"slug": "spuria_de_jejunio_et_eleemosyna", "title": "Spuria: De jejunio et eleemosyna", "col": 1059, "pages": [540, 544], "kind": "sections", "cut": True},
        {"slug": "spuria_theodori_lapsi_epistola", "title": "Dubia: Theodori lapsi epistola ad Chrysostomum", "col": 1063, "pages": [544, 548], "kind": "sections", "cut": True},
        {"slug": "spuria_de_sacerdotio_vii", "title": "Spuria: De sacerdotio VII", "col": 1067, "pages": [548, 549], "kind": "sections", "cut": True},
        {"slug": "spuria_christi_discipulum_benignum", "title": "Spuria: Christi discipulum benignum esse debere", "col": 1071, "pages": [549, 553], "kind": "sections", "cut": True, "start": "ὅτι χρὴ τὸν Χοιστοῦ μαθητὴν ἥπιον εἶναι, καὶ "},
        {"slug": "spuria_simulata_figura_fugienda", "title": "Spuria: Hoti epiplaston schema... (simulata figura fugienda)", "col": 1073, "pages": [553, 556], "kind": "sections", "cut": True},
        {"slug": "spuria_contra_judaeos_gentiles_haereticos", "title": "Spuria: Contra Judaeos, gentiles et haereticos", "col": 1075, "pages": [556, 561], "kind": "sections", "cut": True},
        {"slug": "spuria_de_fide_et_lege_naturae", "title": "Spuria: De fide et lege naturae", "col": 1081, "pages": [561, 568], "kind": "sections", "cut": True},
        {"slug": "spuria_de_sancta_trinitate", "title": "Spuria: De sancta et consubstantiali Trinitate", "col": 1087, "pages": [568, 576], "kind": "sections", "cut": True},
    ],
    49: [
        # S. Joannes Chrysostomus III/1: Ad populum Antiochenum, Catecheses, De diabolo, De poenitentia, festal homilies.  Main scan IA patrologiae_cursus_completus_gr_vol_049;
        # Greek and Latin pages alternate under the same columns (Latin excluded and dropped); works
        # begin under titles in mid-page, so every work after the first is "cut".
        {"slug": "ad_populum_antiochenum", "title": "Ad populum Antiochenum homiliae XXI (De statuis)", "col": 15, "pages": [16, 224], "kind": "sections"},
        {"slug": "catechesis_ad_illuminandos_i", "title": "Catechesis ad illuminandos I", "col": 223, "pages": [224, 232], "kind": "sections", "cut": True},
        {"slug": "catechesis_ad_illuminandos_ii", "title": "Catechesis ad illuminandos II", "col": 231, "pages": [232, 241], "kind": "sections", "cut": True},
        {"slug": "de_diabolo_tentatore", "title": "De diabolo tentatore homiliae III", "col": 241, "pages": [241, 273], "kind": "sections", "cut": True},
        {"slug": "de_poenitentia", "title": "De poenitentia homiliae IX", "col": 277, "pages": [273, 345], "kind": "sections", "cut": True},
        {"slug": "in_diem_natalem", "title": "In diem natalem D. N. Jesu Christi", "col": 351, "pages": [345, 357], "kind": "sections", "cut": True},
        {"slug": "de_baptismo_christi", "title": "De baptismo Christi", "col": 363, "pages": [357, 368], "kind": "sections", "cut": True},
        {"slug": "de_proditione_judae_i", "title": "De proditione Judae I", "col": 373, "pages": [368, 376], "kind": "sections", "cut": True},
        {"slug": "de_proditione_judae_ii", "title": "De proditione Judae II", "col": 381, "pages": [376, 388], "kind": "sections", "cut": True},
        {"slug": "de_coemeterio_et_de_cruce", "title": "De coemeterio et de cruce", "col": 393, "pages": [388, 393], "kind": "sections", "cut": True},
        {"slug": "de_cruce_et_latrone_i", "title": "De cruce et latrone I", "col": 399, "pages": [393, 401], "kind": "sections", "cut": True},
        {"slug": "de_cruce_et_latrone_ii", "title": "De cruce et latrone II", "col": 407, "pages": [401, 409], "kind": "sections", "cut": True},
    ],
    50: [
        # S. Joannes Chrysostomus III/2: festal and panegyric homilies (martyrs, S. Paul, Babylas); spuria.  Main scan IA patrologiae_cursus_completus_gr_vol_050;
        # Greek and Latin pages alternate under the same columns (Latin excluded and dropped); works
        # begin under titles in mid-page, so every work after the first is "cut".
        {"slug": "de_resurrectione_mortuorum", "title": "De resurrectione mortuorum", "col": 417, "pages": [14, 30], "kind": "sections"},
        {"slug": "contra_ebriosos", "title": "Contra ebriosos et de resurrectione", "col": 433, "pages": [30, 38], "kind": "sections", "cut": True},
        {"slug": "in_ascensionem", "title": "In ascensionem D. N. Jesu Christi", "col": 441, "pages": [38, 50], "kind": "sections", "cut": True},
        {"slug": "de_sancta_pentecoste_i", "title": "De sancta Pentecoste I", "col": 453, "pages": [50, 61], "kind": "sections", "cut": True},
        {"slug": "de_sancta_pentecoste_ii", "title": "De sancta Pentecoste II", "col": 463, "pages": [61, 69], "kind": "sections", "cut": True},
        {"slug": "de_laudibus_pauli_i", "title": "De laudibus S. Pauli I", "col": 473, "pages": [70, 74], "kind": "sections"},
        {"slug": "de_laudibus_pauli_ii", "title": "De laudibus S. Pauli II", "col": 477, "pages": [74, 81], "kind": "sections", "cut": True},
        {"slug": "de_laudibus_pauli_iii", "title": "De laudibus S. Pauli III", "col": 483, "pages": [81, 85], "kind": "sections", "cut": True},
        {"slug": "de_laudibus_pauli_iv", "title": "De laudibus S. Pauli IV", "col": 487, "pages": [85, 93], "kind": "sections", "cut": True},
        {"slug": "de_laudibus_pauli_v", "title": "De laudibus S. Pauli V", "col": 495, "pages": [93, 98], "kind": "sections", "cut": True},
        {"slug": "de_laudibus_pauli_vi", "title": "De laudibus S. Pauli VI", "col": 501, "pages": [98, 105], "kind": "sections", "cut": True},
        {"slug": "de_laudibus_pauli_vii", "title": "De laudibus S. Pauli VII", "col": 507, "pages": [105, 113], "kind": "sections", "cut": True},
        {"slug": "de_s_meletio", "title": "De S. Meletio Antiocheno", "col": 515, "pages": [113, 117], "kind": "sections", "cut": True},
        {"slug": "in_s_lucianum", "title": "In S. Lucianum martyrem", "col": 519, "pages": [117, 122], "kind": "sections", "cut": True},
        {"slug": "in_s_babylam", "title": "In S. Babylam", "col": 527, "pages": [126, 130], "kind": "sections"},
        {"slug": "de_s_babyla_contra_julianum", "title": "De S. Babyla contra Julianum et gentiles", "col": 533, "pages": [130, 169], "kind": "sections", "cut": True},
        {"slug": "in_juventinum_et_maximinum", "title": "In SS. Juventinum et Maximinum", "col": 571, "pages": [169, 174], "kind": "sections", "cut": True},
        {"slug": "de_s_pelagia", "title": "De S. Pelagia virgine et martyre", "col": 579, "pages": [177, 181], "kind": "sections"},
        {"slug": "in_s_ignatium", "title": "In S. Ignatium martyrem", "col": 587, "pages": [185, 194], "kind": "sections"},
        {"slug": "in_s_eustathium", "title": "In S. Eustathium Antiochenum", "col": 597, "pages": [194, 202], "kind": "sections", "cut": True},
        {"slug": "in_s_romanum_i", "title": "In S. Romanum martyrem I", "col": 605, "pages": [202, 209], "kind": "sections", "cut": True},
        {"slug": "in_s_romanum_ii", "title": "In S. Romanum martyrem II", "col": 611, "pages": [209, 214], "kind": "sections", "cut": True},
        {"slug": "in_maccabaeos_i", "title": "In sanctos Maccabaeos I", "col": 617, "pages": [214, 221], "kind": "sections", "cut": True},
        {"slug": "in_maccabaeos_ii", "title": "In sanctos Maccabaeos II", "col": 623, "pages": [221, 222], "kind": "sections", "cut": True},
        {"slug": "in_maccabaeos_iii", "title": "In sanctos Maccabaeos III", "col": 625, "pages": [225, 226], "kind": "sections"},
        {"slug": "de_ss_bernice_et_prosdoce", "title": "De SS. Bernice et Prosdoce virginibus et Domnina", "col": 629, "pages": [226, 237], "kind": "sections", "cut": True},
        {"slug": "in_quatriduanum_lazarum", "title": "In quatriduanum Lazarum; De sanctis martyribus (not separated)", "col": 641, "pages": [238, 250], "kind": "sections"},
        {"slug": "non_esse_ad_gratiam_concionandum", "title": "Non esse ad gratiam concionandum", "col": 653, "pages": [250, 258], "kind": "sections", "cut": True},
        {"slug": "in_martyres", "title": "Homilia in martyres", "col": 661, "pages": [261, 262], "kind": "sections"},
        {"slug": "in_s_julianum", "title": "In S. Julianum martyrem", "col": 665, "pages": [262, 273], "kind": "sections", "cut": True},
        {"slug": "in_s_barlaam", "title": "In S. Barlaam martyrem", "col": 675, "pages": [273, 281], "kind": "sections", "cut": True},
        {"slug": "de_s_droside", "title": "De S. Droside martyre", "col": 683, "pages": [281, 290], "kind": "sections", "cut": True},
        {"slug": "in_martyres_aegyptios", "title": "In martyres Aegyptios", "col": 693, "pages": [290, 297], "kind": "sections", "cut": True},
        {"slug": "de_s_phoca", "title": "De S. hieromartyre Phoca", "col": 699, "pages": [297, 302], "kind": "sections", "cut": True},
        {"slug": "in_omnes_sanctos", "title": "Encomium in omnes sanctos", "col": 705, "pages": [302, 309], "kind": "sections", "cut": True},
        {"slug": "de_terrae_motu", "title": "De terrae motu", "col": 713, "pages": [310, 313], "kind": "sections"},
        {"slug": "de_proditione_judae", "title": "Spuria: In proditionem Judae", "col": 715, "pages": [313, 317], "kind": "sections", "cut": True},
        {"slug": "de_s_basso", "title": "De S. Basso martyre", "col": 719, "pages": [317, 322], "kind": "sections", "cut": True},
        {"slug": "in_petrum_et_eliam", "title": "In Petrum apostolum et Eliam prophetam", "col": 725, "pages": [322, 333], "kind": "sections", "cut": True},
        {"slug": "spuria_in_abraham", "title": "Spuria: In beatum Abraham", "col": 737, "pages": [334, 342], "kind": "sections"},
        {"slug": "spuria_in_theclam", "title": "Spuria: In S. protomartyrem Theclam", "col": 745, "pages": [342, 346], "kind": "sections", "cut": True},
        {"slug": "spuria_de_fato_i", "title": "Spuria: De fato et providentia I", "col": 749, "pages": [346, 354], "kind": "sections", "cut": True},
        {"slug": "spuria_de_fato_ii", "title": "Spuria: De fato et providentia II", "col": 757, "pages": [354, 357], "kind": "sections", "cut": True},
        {"slug": "spuria_de_fato_iii", "title": "Spuria: De fato et providentia III", "col": 759, "pages": [357, 362], "kind": "sections", "cut": True},
        {"slug": "spuria_de_fato_iv", "title": "Spuria: De fato et providentia IV", "col": 765, "pages": [362, 366], "kind": "sections", "cut": True},
        {"slug": "spuria_de_fato_v_vi", "title": "Spuria: De fato et providentia V-VI", "col": 769, "pages": [366, 372], "kind": "sections", "cut": True},
        {"slug": "spuria_de_precatione_i", "title": "Spuria: De precatione I", "col": 775, "pages": [373, 377], "kind": "sections"},
        {"slug": "spuria_de_precatione_ii", "title": "Spuria: De precatione II", "col": 779, "pages": [377, 385], "kind": "sections", "cut": True},
        {"slug": "spuria_in_conceptionem_joannis", "title": "Spuria: In conceptionem S. Joannis Baptistae", "col": 787, "pages": [385, 389], "kind": "sections", "cut": True},
        {"slug": "spuria_in_annuntiationem", "title": "Spuria: In Annuntiationem B. V. Mariae", "col": 791, "pages": [389, 393], "kind": "sections", "cut": True},
        {"slug": "spuria_homilia_mellontos", "title": "Spuria: Homilia (inc. Mellontos, agapetoi, tou koinou Soteros)", "col": 795, "pages": [393, 398], "kind": "sections", "cut": True},
        {"slug": "spuria_in_joannem_prodromum", "title": "Spuria: In S. Joannem Prodromum", "col": 801, "pages": [398, 402], "kind": "sections", "cut": True},
        {"slug": "spuria_in_theophania", "title": "Spuria: In sancta Theophania", "col": 805, "pages": [402, 413], "kind": "sections", "cut": True},
        {"slug": "spuria_in_venerabilem_crucem", "title": "Spuria: In venerabilem crucem", "col": 815, "pages": [413, 417], "kind": "sections", "cut": True, "start": "καὶ ζωοποιὸν σταυρὸν, καὶ περὶ τῆς τῶν ρώτων "},
        {"slug": "spuria_in_triduanam_resurrectionem", "title": "Spuria: In triduanam resurrectionem Domini", "col": 821, "pages": [418, 421], "kind": "sections"},
    ],
    51: [
        # S. Joannes Chrysostomus III/3: homilies on passages of Scripture (De mutatione nominum, In principium
        # Actorum, Habentes eundem spiritum...).  Main scan IA patrologiae_cursus_completus_gr_vol_051; Greek and
        # Latin pages alternate (Latin excluded and dropped); p233 (a damaged copy of p235: its left column is
        # misplaced) and p264 (a second copy of p262) are dropped.  Column = 2e + 17 over the Greek pages.
        {"slug": "de_decem_millium_talentorum_debitore", "title": "De decem millium talentorum debitore", "col": 17, "pages": [16, 31], "kind": "sections"},
        {"slug": "in_illud_pater_si_possibile_est", "title": "In illud: Pater, si possibile est, transeat", "col": 33, "pages": [34, 42], "kind": "sections"},
        {"slug": "de_angusta_porta_et_oratione_dominica", "title": "In illud: Angusta est porta; et de oratione dominica", "col": 43, "pages": [43, 50], "kind": "sections"},
        {"slug": "in_paralyticum_demissum_per_tectum", "title": "In paralyticum demissum per tectum", "col": 49, "pages": [50, 66], "kind": "sections", "cut": True},
        {"slug": "in_principium_actorum_i", "title": "In inscriptionem altaris et in principium Actorum I", "col": 67, "pages": [68, 76], "kind": "sections"},
        {"slug": "in_principium_actorum_ii", "title": "In principium Actorum II", "col": 77, "pages": [77, 88], "kind": "sections"},
        {"slug": "in_principium_actorum_iii", "title": "In principium Actorum III: De utilitate lectionis Scripturarum", "col": 87, "pages": [88, 97], "kind": "sections", "cut": True},
        {"slug": "in_principium_actorum_iv", "title": "In principium Actorum IV: Cur in Pentecoste Acta legantur", "col": 97, "pages": [97, 113], "kind": "sections", "cut": True},
        {"slug": "de_mutatione_nominum_i", "title": "De mutatione nominum I", "col": 113, "pages": [113, 124], "kind": "sections", "cut": True},
        {"slug": "de_mutatione_nominum_ii", "title": "De mutatione nominum II", "col": 123, "pages": [124, 132], "kind": "sections", "cut": True},
        {"slug": "de_mutatione_nominum_iii", "title": "De mutatione nominum III", "col": 131, "pages": [132, 144], "kind": "sections", "cut": True},
        {"slug": "de_mutatione_nominum_iv", "title": "De mutatione nominum IV", "col": 143, "pages": [144, 156], "kind": "sections", "cut": True},
        {"slug": "de_gloria_in_tribulationibus", "title": "De gloria in tribulationibus", "col": 155, "pages": [156, 165], "kind": "sections", "cut": True},
        {"slug": "in_illud_scimus_quoniam_diligentibus_deum", "title": "In illud: Scimus quoniam diligentibus Deum omnia cooperantur in bonum", "col": 165, "pages": [165, 172], "kind": "sections", "cut": True},
        {"slug": "in_illud_si_esurierit_inimicus", "title": "In illud: Si esurierit inimicus tuus", "col": 171, "pages": [172, 188], "kind": "sections", "cut": True},
        {"slug": "in_illud_salutate_priscillam_i", "title": "In illud: Salutate Priscillam et Aquilam I", "col": 187, "pages": [188, 196], "kind": "sections", "cut": True},
        {"slug": "in_illud_salutate_priscillam_ii", "title": "In illud: Salutate Priscillam et Aquilam II", "col": 195, "pages": [196, 208], "kind": "sections", "cut": True},
        {"slug": "in_illud_propter_fornicationes", "title": "In illud: Propter fornicationes uxorem quisque suam habeat", "col": 207, "pages": [208, 217], "kind": "sections", "cut": True},
        {"slug": "de_libello_repudii", "title": "De libello repudii", "col": 217, "pages": [217, 224], "kind": "sections", "cut": True},
        {"slug": "quales_ducendae_sint_uxores", "title": "Quales ducendae sint uxores", "col": 225, "pages": [225, 243], "kind": "sections"},
        {"slug": "in_illud_nolo_vos_ignorare", "title": "In illud: Nolo vos ignorare, fratres", "col": 241, "pages": [243, 254], "kind": "sections", "cut": True},
        {"slug": "in_dictum_pauli_oportet_haereses_esse", "title": "In dictum Pauli: Oportet haereses esse", "col": 253, "pages": [255, 262], "kind": "sections"},
        {"slug": "de_eleemosyna", "title": "De eleemosyna", "col": 261, "pages": [265, 276], "kind": "sections"},
        {"slug": "in_illud_habentes_eundem_spiritum_i", "title": "In illud: Habentes eundem spiritum I", "col": 271, "pages": [276, 285], "kind": "sections", "cut": True},
        {"slug": "in_illud_habentes_eundem_spiritum_ii", "title": "In illud: Habentes eundem spiritum II", "col": 281, "pages": [285, 293], "kind": "sections", "cut": True},
        {"slug": "in_illud_habentes_eundem_spiritum_iii", "title": "In illud: Habentes eundem spiritum III", "col": 289, "pages": [293, 305], "kind": "sections", "cut": True},
        {"slug": "in_illud_utinam_sustineretis_modicum", "title": "In illud: Utinam sustineretis modicum", "col": 301, "pages": [305, 316], "kind": "sections", "cut": True},
        {"slug": "de_profectu_evangelii", "title": "De profectu Evangelii (In illud: Sive per occasionem sive per veritatem)", "col": 311, "pages": [316, 325], "kind": "sections", "cut": True},
        {"slug": "in_illud_vidua_eligatur", "title": "In illud: Vidua eligatur", "col": 321, "pages": [325, 341], "kind": "sections", "cut": True},
        {"slug": "in_eliam_et_viduam", "title": "In Eliam et viduam", "col": 337, "pages": [341, 352], "kind": "sections", "cut": True},
        {"slug": "de_futurae_vitae_deliciis", "title": "De futurae vitae deliciis", "col": 347, "pages": [352, 357], "kind": "sections", "cut": True},
        {"slug": "de_non_publicandis_fratrum_peccatis", "title": "De non publicandis fratrum peccatis", "col": 353, "pages": [357, 368], "kind": "sections", "cut": True},
        {"slug": "non_esse_desperandum", "title": "Non esse desperandum", "col": 365, "pages": [369, 376], "kind": "sections"},
        {"slug": "in_illud_in_faciem_ei_restiti", "title": "In illud: In faciem ei restiti", "col": 371, "pages": [376, 392], "kind": "sections", "cut": True},
    ],
    52: [
        # S. Joannes Chrysostomus III/4: homilies on Eutropius and the exile, Quod nemo laeditur, Ad eos qui
        # scandalizati sunt, letters (Innocent, Olympias, others), spuria.  Main scan IA
        # patrologiae_cursus_completus_gr_vol_052; Latin pages excluded and dropped.  Column = 2e + c over the
        # Greek pages, re-anchored after irregular Latin groups (monita): see SCAN_FIXES.
        {"slug": "in_eutropium", "title": "Homilia in Eutropium eunuchum", "col": 391, "pages": [17, 21], "kind": "sections"},
        {"slug": "de_capto_eutropio", "title": "De capto Eutropio et de divitiarum vanitate", "col": 395, "pages": [21, 38], "kind": "sections", "cut": True},
        {"slug": "cum_saturninus_et_aurelianus", "title": "Homilia cum Saturninus et Aurelianus acti essent in exsilium", "col": 413, "pages": [38, 51], "kind": "sections", "cut": True},
        {"slug": "sermo_antequam_iret_in_exsilium", "title": "Sermo antequam iret in exsilium", "col": 427, "pages": [51, 59], "kind": "sections", "cut": True},
        {"slug": "sermo_cum_iret_in_exsilium", "title": "Sermo cum iret in exsilium", "col": 435, "pages": [59, 65], "kind": "sections", "cut": True},
        {"slug": "post_reditum_a_priore_exsilio", "title": "Post reditum a priore exsilio (I-II)", "col": 439, "pages": [65, 69], "kind": "sections", "cut": True},
        {"slug": "de_muliere_chananaea", "title": "Homilia de muliere Chananaea", "col": 449, "pages": [70, 81], "kind": "sections"},
        {"slug": "quod_nemo_laeditur", "title": "Quod nemo laeditur nisi a seipso", "col": 459, "pages": [81, 101], "kind": "sections", "cut": True},
        {"slug": "ad_eos_qui_scandalizati_sunt", "title": "Ad eos qui scandalizati sunt ob adversitates", "col": 479, "pages": [101, 150], "kind": "sections", "cut": True},
        {"slug": "epistolae_ad_innocentium", "title": "Epistolae ad Innocentium papam, with Innocent's letters", "col": 529, "pages": [150, 162], "kind": "sections", "cut": True},
        {"slug": "epistolae", "title": "Epistolae: ad Olympiadem XVII, ad diversos CCXLII (with the letter of Constantius presbyter)", "col": 549, "pages": [168, 364], "kind": "sections"},
        {"slug": "ad_caesarium_monachum", "title": "Epistola ad Caesarium monachum (Greek fragments)", "col": 757, "pages": [374, 378], "kind": "sections"},
        {"slug": "laus_diodori_episcopi", "title": "Laus Diodori episcopi", "col": 761, "pages": [378, 382], "kind": "sections", "cut": True},
        {"slug": "in_sanctum_pascha", "title": "Spuria: In sanctum Pascha", "col": 765, "pages": [382, 389], "kind": "sections", "cut": True},
        {"slug": "spuria_in_ascensionem_i", "title": "Spuria: In ascensionem D. N. Jesu Christi", "col": 773, "pages": [390, 409], "kind": "sections"},
        {"slug": "spuria_in_ascensionem_ii", "title": "Spuria: In ascensionem, homilia I", "col": 791, "pages": [409, 410], "kind": "sections", "cut": True},
        {"slug": "spuria_in_ascensionem_iii", "title": "Spuria: In ascensionem", "col": 793, "pages": [410, 417], "kind": "sections", "cut": True},
        {"slug": "spuria_in_ascensionem_iv", "title": "Spuria: In ascensionem, sermo", "col": 799, "pages": [417, 418], "kind": "sections", "cut": True},
        {"slug": "spuria_in_pentecosten_i", "title": "Spuria: In Pentecosten, sermo I", "col": 803, "pages": [421, 425], "kind": "sections"},
        {"slug": "spuria_in_pentecosten_ii", "title": "Spuria: In sanctam Pentecosten, sermo II", "col": 807, "pages": [425, 430], "kind": "sections", "cut": True},
        {"slug": "spuria_de_spiritu_sancto", "title": "Spuria: Homilia de Spiritu sancto", "col": 813, "pages": [430, 442], "kind": "sections", "cut": True},
        {"slug": "spuria_in_memoriam_martyrum", "title": "Spuria: In memoriam martyrum", "col": 827, "pages": [445, 453], "kind": "sections"},
        {"slug": "spuria_in_adorationem_crucis", "title": "Spuria: In adorationem venerandae crucis", "col": 835, "pages": [453, 457], "kind": "sections", "cut": True},
        {"slug": "spuria_de_cruce_non_erubescendo", "title": "Spuria: Non erubescendum esse de cruce", "col": 841, "pages": [458, 461], "kind": "sections"},
    ],
    53: [
        # S. Joannes Chrysostomus IV/1: Homiliae in Genesim I-XLI.  Main scan IA patrologiae_cursus_completus_gr_vol_053;
        # Latin pages excluded and dropped; column = 2e + 21 over the Greek pages, no irregularities.
        {"slug": "hom_in_genesim_01", "title": "Homiliae in Genesim I", "col": 21, "pages": [23, 27], "kind": "sections"},
        {"slug": "hom_in_genesim_02", "title": "Homiliae in Genesim II", "col": 25, "pages": [27, 34], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_03", "title": "Homiliae in Genesim III", "col": 31, "pages": [34, 42], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_04", "title": "Homiliae in Genesim IV", "col": 39, "pages": [42, 50], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_05", "title": "Homiliae in Genesim V", "col": 47, "pages": [50, 55], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_06", "title": "Homiliae in Genesim VI", "col": 53, "pages": [55, 63], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_07", "title": "Homiliae in Genesim VII", "col": 61, "pages": [63, 71], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_08", "title": "Homiliae in Genesim VIII", "col": 69, "pages": [71, 78], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_09", "title": "Homiliae in Genesim IX", "col": 75, "pages": [78, 83], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_10", "title": "Homiliae in Genesim X", "col": 81, "pages": [83, 91], "kind": "sections", "cut": True, "start": "Ποοτροπὴ πρὸς τοὺς ἑρυθριῶντας μετὰ τὴν ὁστία"},
        {"slug": "hom_in_genesim_11", "title": "Homiliae in Genesim XI", "col": 89, "pages": [91, 99], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_12", "title": "Homiliae in Genesim XII", "col": 97, "pages": [99, 106], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_13", "title": "Homiliae in Genesim XIII", "col": 105, "pages": [107, 111], "kind": "sections"},
        {"slug": "hom_in_genesim_14", "title": "Homiliae in Genesim XIV", "col": 111, "pages": [114, 119], "kind": "sections"},
        {"slug": "hom_in_genesim_15", "title": "Homiliae in Genesim XV", "col": 117, "pages": [119, 127], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_16", "title": "Homiliae in Genesim XVI", "col": 125, "pages": [127, 135], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_17", "title": "Homiliae in Genesim XVII", "col": 133, "pages": [135, 150], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_18", "title": "Homiliae in Genesim XVIII", "col": 147, "pages": [150, 159], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_19", "title": "Homiliae in Genesim XIX", "col": 157, "pages": [159, 167], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_20", "title": "Homiliae in Genesim XX", "col": 165, "pages": [167, 175], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_21", "title": "Homiliae in Genesim XXI", "col": 175, "pages": [178, 187], "kind": "sections"},
        {"slug": "hom_in_genesim_22", "title": "Homiliae in Genesim XXII", "col": 185, "pages": [187, 198], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_23", "title": "Homiliae in Genesim XXIII", "col": 195, "pages": [198, 207], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_24", "title": "Homiliae in Genesim XXIV", "col": 205, "pages": [207, 219], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_25", "title": "Homiliae in Genesim XXV", "col": 217, "pages": [219, 231], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_26", "title": "Homiliae in Genesim XXVI", "col": 229, "pages": [231, 242], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_27", "title": "Homiliae in Genesim XXVII", "col": 239, "pages": [242, 254], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_28", "title": "Homiliae in Genesim XXVIII", "col": 251, "pages": [254, 262], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_29", "title": "Homiliae in Genesim XXIX", "col": 259, "pages": [262, 275], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_30", "title": "Homiliae in Genesim XXX", "col": 273, "pages": [275, 283], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_31", "title": "Homiliae in Genesim XXXI", "col": 281, "pages": [283, 294], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_32", "title": "Homiliae in Genesim XXXII", "col": 291, "pages": [294, 307], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_33", "title": "Homiliae in Genesim XXXIII", "col": 305, "pages": [307, 314], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_34", "title": "Homiliae in Genesim XXXIV", "col": 311, "pages": [314, 323], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_35", "title": "Homiliae in Genesim XXXV", "col": 321, "pages": [323, 334], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_36", "title": "Homiliae in Genesim XXXVI", "col": 331, "pages": [334, 343], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_37", "title": "Homiliae in Genesim XXXVII", "col": 341, "pages": [343, 351], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_38", "title": "Homiliae in Genesim XXXVIII", "col": 349, "pages": [351, 362], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_39", "title": "Homiliae in Genesim XXXIX", "col": 359, "pages": [362, 370], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_40", "title": "Homiliae in Genesim XL", "col": 367, "pages": [370, 375], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_41", "title": "Homiliae in Genesim XLI", "col": 373, "pages": [375, 386], "kind": "sections", "cut": True},
    ],
    54: [
        # S. Joannes Chrysostomus IV/2: Homiliae in Genesim XLII-LXVII, Sermones in Genesim IX, De Anna V, De Davide et
        # Saule III.  Main scan IA patrologiae_cursus_completus_gr_vol_054; column = 2e + 385 over the Greek pages.
        {"slug": "hom_in_genesim_42", "title": "Homiliae in Genesim XLII", "col": 385, "pages": [11, 22], "kind": "sections"},
        {"slug": "hom_in_genesim_43", "title": "Homiliae in Genesim XLIII", "col": 395, "pages": [22, 31], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_44", "title": "Homiliae in Genesim XLIV", "col": 405, "pages": [31, 39], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_45", "title": "Homiliae in Genesim XLV", "col": 413, "pages": [39, 47], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_46", "title": "Homiliae in Genesim XLVI", "col": 421, "pages": [47, 54], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_47", "title": "Homiliae in Genesim XLVII", "col": 427, "pages": [54, 59], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_48", "title": "Homiliae in Genesim XLVIII", "col": 433, "pages": [59, 70], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_49", "title": "Homiliae in Genesim XLIX", "col": 443, "pages": [70, 74], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_50", "title": "Homiliae in Genesim L", "col": 447, "pages": [74, 78], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_51", "title": "Homiliae in Genesim LI", "col": 451, "pages": [78, 82], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_52", "title": "Homiliae in Genesim LII", "col": 455, "pages": [82, 90], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_53", "title": "Homiliae in Genesim LIII", "col": 463, "pages": [90, 98], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_54", "title": "Homiliae in Genesim LIV", "col": 471, "pages": [98, 106], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_55", "title": "Homiliae in Genesim LV", "col": 479, "pages": [106, 111], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_56", "title": "Homiliae in Genesim LVI", "col": 485, "pages": [111, 119], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_57", "title": "Homiliae in Genesim LVII", "col": 493, "pages": [119, 131], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_58", "title": "Homiliae in Genesim LVIII", "col": 505, "pages": [131, 139], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_59", "title": "Homiliae in Genesim LIX", "col": 513, "pages": [139, 146], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_60", "title": "Homiliae in Genesim LX", "col": 519, "pages": [146, 151], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_61", "title": "Homiliae in Genesim LXI", "col": 525, "pages": [151, 158], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_62", "title": "Homiliae in Genesim LXII", "col": 531, "pages": [158, 166], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_63", "title": "Homiliae in Genesim LXIII", "col": 539, "pages": [166, 174], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_64", "title": "Homiliae in Genesim LXIV", "col": 547, "pages": [174, 183], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_65", "title": "Homiliae in Genesim LXV", "col": 557, "pages": [183, 191], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_66", "title": "Homiliae in Genesim LXVI", "col": 565, "pages": [191, 198], "kind": "sections", "cut": True},
        {"slug": "hom_in_genesim_67", "title": "Homiliae in Genesim LXVII", "col": 571, "pages": [198, 206], "kind": "sections", "cut": True},
        {"slug": "sermo_in_genesim_1", "title": "Sermones in Genesim I", "col": 581, "pages": [207, 211], "kind": "sections"},
        {"slug": "sermo_in_genesim_2", "title": "Sermones in Genesim II", "col": 585, "pages": [211, 215], "kind": "sections", "cut": True},
        {"slug": "sermo_in_genesim_3", "title": "Sermones in Genesim III", "col": 589, "pages": [215, 219], "kind": "sections", "cut": True},
        {"slug": "sermo_in_genesim_4", "title": "Sermones in Genesim IV", "col": 593, "pages": [219, 223], "kind": "sections", "cut": True},
        {"slug": "sermo_in_genesim_5", "title": "Sermones in Genesim V", "col": 599, "pages": [226, 230], "kind": "sections"},
        {"slug": "sermo_in_genesim_6", "title": "Sermones in Genesim VI", "col": 603, "pages": [230, 234], "kind": "sections", "cut": True},
        {"slug": "sermo_in_genesim_7", "title": "Sermones in Genesim VII", "col": 607, "pages": [234, 242], "kind": "sections", "cut": True},
        {"slug": "sermo_in_genesim_8", "title": "Sermones in Genesim VIII", "col": 615, "pages": [242, 246], "kind": "sections", "cut": True},
        {"slug": "sermo_in_genesim_9", "title": "Sermones in Genesim IX", "col": 619, "pages": [246, 258], "kind": "sections", "cut": True},
        {"slug": "de_anna_1", "title": "De Anna sermones I", "col": 631, "pages": [258, 270], "kind": "sections", "cut": True},
        {"slug": "de_anna_2", "title": "De Anna sermones II", "col": 643, "pages": [270, 278], "kind": "sections", "cut": True},
        {"slug": "de_anna_3", "title": "De Anna sermones III", "col": 651, "pages": [278, 286], "kind": "sections", "cut": True},
        {"slug": "de_anna_4", "title": "De Anna sermones IV", "col": 659, "pages": [286, 294], "kind": "sections", "cut": True},
        {"slug": "de_anna_5", "title": "De Anna sermones V", "col": 669, "pages": [295, 302], "kind": "sections"},
        {"slug": "de_davide_et_saule_1", "title": "De Davide et Saule homiliae I", "col": 675, "pages": [302, 311], "kind": "sections", "cut": True},
        {"slug": "de_davide_et_saule_2", "title": "De Davide et Saule homiliae II", "col": 687, "pages": [314, 319], "kind": "sections"},
        {"slug": "de_davide_et_saule_3", "title": "De Davide et Saule homiliae III", "col": 695, "pages": [322, 334], "kind": "sections"},
    ],
    55: [
        # S. Joannes Chrysostomus V/1: Expositio in Psalmos, spuria.  Main scan IA patrologiae_cursus_completus_gr_vol_055;
        # psalm titles that were not recognised in the OCR are kept with the preceding psalm (see the titles);
        # column = 2e + 35, re-anchored after the single Latin pages 147 and 554.
        {"slug": "in_psalmum_3", "title": "Expositio in Psalmum III", "col": 35, "pages": [28, 32], "kind": "sections"},
        {"slug": "in_psalmum_4_5", "title": "Expositio in Psalmos IV-V (later starts not recognised; one file)", "col": 39, "pages": [32, 64], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_6", "title": "Expositio in Psalmum VI", "col": 71, "pages": [64, 72], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_7_8", "title": "Expositio in Psalmos VII-VIII (later starts not recognised; one file)", "col": 79, "pages": [72, 113], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_9_10", "title": "Expositio in Psalmos IX-X (later starts not recognised; one file)", "col": 121, "pages": [113, 136], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_11_12", "title": "Expositio in Psalmos XI-XII (later starts not recognised; one file)", "col": 143, "pages": [136, 148], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_41_43", "title": "Expositio in Psalmos XLI, XLIII (later starts not recognised; one file)", "col": 155, "pages": [148, 173], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_44_45", "title": "Expositio in Psalmos XLIV-XLV (later starts not recognised; one file)", "col": 181, "pages": [173, 200], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_46_47", "title": "Expositio in Psalmos XLVI-XLVII (later starts not recognised; one file)", "col": 207, "pages": [200, 213], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_48_49_108", "title": "Expositio in Psalmos XLVIII-XLIX, CVIII (later starts not recognised; one file)", "col": 221, "pages": [213, 256], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_109", "title": "Expositio in Psalmum CIX", "col": 263, "pages": [256, 272], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_110", "title": "Expositio in Psalmum CX", "col": 279, "pages": [272, 281], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_111", "title": "Expositio in Psalmum CXI", "col": 289, "pages": [281, 292], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_112", "title": "Expositio in Psalmum CXII", "col": 299, "pages": [292, 296], "kind": "sections", "cut": True, "start": "γος· οὐδὲ γὰρ τὸ τυχὸν πρᾶγμά ἐστιν, ἀλλὰ θυσ"},
        {"slug": "in_psalmum_113", "title": "Expositio in Psalmum CXIII", "col": 303, "pages": [296, 305], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_114_115", "title": "Expositio in Psalmos CXIV-CXV (later starts not recognised; one file)", "col": 315, "pages": [308, 320], "kind": "sections"},
        {"slug": "in_psalmum_116_117_119", "title": "Expositio in Psalmos CXVI-CXVII, CXIX (later starts not recognised; one file)", "col": 327, "pages": [320, 336], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_120_122", "title": "Expositio in Psalmos CXX-CXXII (later starts not recognised; one file)", "col": 343, "pages": [336, 344], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_123", "title": "Expositio in Psalmum CXXIII", "col": 353, "pages": [345, 348], "kind": "sections"},
        {"slug": "in_psalmum_124", "title": "Expositio in Psalmum CXXIV", "col": 355, "pages": [348, 352], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_125", "title": "Expositio in Psalmum CXXV", "col": 359, "pages": [352, 353], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_126", "title": "Expositio in Psalmum CXXVI", "col": 361, "pages": [353, 357], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_127", "title": "Expositio in Psalmum CXXVII", "col": 365, "pages": [357, 364], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_128", "title": "Expositio in Psalmum CXXVIII", "col": 371, "pages": [364, 364], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_129", "title": "Expositio in Psalmum CXXIX", "col": 373, "pages": [365, 368], "kind": "sections"},
        {"slug": "in_psalmum_130_131", "title": "Expositio in Psalmos CXXX-CXXXI (later starts not recognised; one file)", "col": 377, "pages": [369, 376], "kind": "sections"},
        {"slug": "in_psalmum_132", "title": "Expositio in Psalmum CXXXII", "col": 383, "pages": [376, 377], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_133", "title": "Expositio in Psalmum CXXXIII", "col": 385, "pages": [377, 380], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_134", "title": "Expositio in Psalmum CXXXIV", "col": 387, "pages": [380, 392], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_135_136", "title": "Expositio in Psalmos CXXXV-CXXXVI (later starts not recognised; one file)", "col": 399, "pages": [392, 400], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_137", "title": "Expositio in Psalmum CXXXVII", "col": 407, "pages": [400, 401], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_138", "title": "Expositio in Psalmum CXXXVIII", "col": 411, "pages": [404, 412], "kind": "sections"},
        {"slug": "in_psalmum_139_140", "title": "Expositio in Psalmos CXXXIX-CXL (later starts not recognised; one file)", "col": 419, "pages": [412, 433], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_141", "title": "Expositio in Psalmum CXLI", "col": 441, "pages": [433, 437], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_142_143", "title": "Expositio in Psalmos CXLII-CXLIII (later starts not recognised; one file)", "col": 445, "pages": [437, 456], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_144_145", "title": "Expositio in Psalmos CXLIV-CXLV (later starts not recognised; one file)", "col": 463, "pages": [456, 468], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_146", "title": "Expositio in Psalmum CXLVI", "col": 475, "pages": [468, 469], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_147_148", "title": "Expositio in Psalmos CXLVII-CXLVIII (later starts not recognised; one file)", "col": 477, "pages": [469, 484], "kind": "sections", "cut": True},
        {"slug": "in_psalmum_149", "title": "Expositio in Psalmum CXLIX", "col": 493, "pages": [485, 488], "kind": "sections"},
        {"slug": "in_psalmum_150", "title": "Expositio in Psalmum CL", "col": 495, "pages": [488, 509], "kind": "sections", "cut": True},
        {"slug": "spuria_in_psalmos_monitum_et_protheoria", "title": "Spuria in Psalmos: Latin monitum, protheoria and following pieces (cols. 517-548)", "col": 517, "pages": [512, 541], "kind": "sections"},
        {"slug": "spuria_in_psalmum_13", "title": "Spuria: In Psalmum XIII and following pieces", "col": 549, "pages": [541, 585], "kind": "sections", "cut": True},
        {"slug": "spuria_in_illud_vovete_et_reddite", "title": "Spuria: Sermo in illud: Vovete et reddite (Ps 75) and following pieces", "col": 593, "pages": [585, 621], "kind": "sections", "cut": True},
        {"slug": "spuria_post_admonitionem", "title": "Spuria and dubia after the Latin admonitio (cols. 629-674)", "col": 629, "pages": [621, 668], "kind": "sections", "cut": True},
        {"slug": "spuria_in_psalmum_118", "title": "Spuria: In Psalmum CXVIII", "col": 675, "pages": [668, 776], "kind": "sections", "cut": True},
    ],
    56: [
        # S. Joannes Chrysostomus VI/1: Interpretatio in Isaiam, homilies on Isaiah and others, Synopsis Scripturae, spuria.
        {"slug": "interpretatio_in_isaiam", "title": "Interpretatio in Isaiam prophetam, cap. I-VIII", "col": 13, "pages": [16, 97], "kind": "sections"},
        {"slug": "in_illud_vidi_dominum_1", "title": "Homiliae in illud: Vidi Dominum I", "col": 97, "pages": [101, 112], "kind": "sections"},
        {"slug": "in_illud_vidi_dominum_2", "title": "Homiliae in illud: Vidi Dominum II", "col": 107, "pages": [112, 124], "kind": "sections", "cut": True},
        {"slug": "in_illud_vidi_dominum_3", "title": "Homiliae in illud: Vidi Dominum III", "col": 119, "pages": [124, 133], "kind": "sections", "cut": True},
        {"slug": "in_illud_vidi_dominum_4", "title": "Homiliae in illud: Vidi Dominum IV", "col": 129, "pages": [133, 140], "kind": "sections", "cut": True},
        {"slug": "in_illud_vidi_dominum_5", "title": "Homiliae in illud: Vidi Dominum V", "col": 135, "pages": [140, 145], "kind": "sections", "cut": True},
        {"slug": "in_illud_vidi_dominum_6", "title": "Homiliae in illud: Vidi Dominum VI", "col": 141, "pages": [145, 156], "kind": "sections", "cut": True},
        {"slug": "in_illud_domine_non_est_in_homine", "title": "In illud Jeremiae: Domine, non est in homine via ejus", "col": 153, "pages": [157, 165], "kind": "sections"},
        {"slug": "in_illud_ego_dominus_deus_feci_lumen", "title": "In illud Isaiae: Ego Dominus Deus feci lumen", "col": 163, "pages": [168, 180], "kind": "sections"},
        {"slug": "de_prophetiarum_obscuritate", "title": "De prophetiarum obscuritate (homiliae, with what follows to p. 251)", "col": 175, "pages": [180, 248], "kind": "sections", "cut": True},
        {"slug": "homilia_inc_o_tes_bias", "title": "Homily beginning «Ὢ τῆς βίας, ὢ τῆς τυραννίδος»", "col": 247, "pages": [252, 260], "kind": "sections"},
        {"slug": "homilia_inc_apostoliken_hymin", "title": "Homily beginning «Ἀποστολικὴν ὑμῖν σήμερον βούλομαι παραθεῖναι»", "col": 257, "pages": [261, 265], "kind": "sections"},
        {"slug": "contra_ludos_et_theatra", "title": "Contra ludos et theatra (Πρὸς τοὺς καταλείψαντας τὴν ἐκκλησίαν)", "col": 263, "pages": [268, 273], "kind": "sections"},
        {"slug": "in_illud_hoc_scitote", "title": "In illud: Hoc autem scitote, quod in novissimis diebus", "col": 271, "pages": [276, 284], "kind": "sections"},
        {"slug": "homilia_inc_pasa_praxis_agathe", "title": "Homily beginning «Πᾶσα πρᾶξις ἀγαθὴ καρπὸς ἀγάπης»", "col": 279, "pages": [284, 293], "kind": "sections", "cut": True},
        {"slug": "synopsis_scripturae_sacrae", "title": "Synopsis Scripturae Sacrae (spuria)", "col": 313, "pages": [307, 387], "kind": "sections"},
        {"slug": "spuria_p389", "title": "Spuria: piece beginning «Τῆς Χριστοῦ βασιλείας τὸ Εὐαγγέλιον κηρύττουσι»", "col": 397, "pages": [389, 401], "kind": "sections"},
        {"slug": "spuria_p404", "title": "Spuria: piece beginning «Ἀρχὴ σωτηρίας ἀνθρώπων ὁ τοῦ Θεοῦ φόβος»", "col": 411, "pages": [404, 420], "kind": "sections"},
        {"slug": "spuria_p421", "title": "Spuria: piece beginning «Πᾶσα εὐσεβείας ὑπόθεσις τῶν ψυχῶν ἐστι»", "col": 429, "pages": [421, 429], "kind": "sections"},
        {"slug": "spuria_p429", "title": "Spuria: piece beginning «Ψυχῆς πόθον ἐγείρει Θεοῦ λόγος»", "col": 437, "pages": [429, 440], "kind": "sections", "cut": True},
        {"slug": "spuria_p440", "title": "Spuria: piece beginning «Ὁ μὲν τοῦ κόσμου τεχνίτης ἡλίῳ καὶ σελήνῃ»", "col": 447, "pages": [440, 448], "kind": "sections", "cut": True},
        {"slug": "spuria_p449", "title": "Spuria: piece beginning «Κάμνουσαν ἡμῖν τὴν φωνὴν τῇ προτεραίᾳ»", "col": 457, "pages": [449, 464], "kind": "sections"},
        {"slug": "spuria_p464", "title": "Spuria: piece beginning «Πολλὰ μὲν καὶ μεγάλα τὰ παρὰ τοῦ φιλανθρώπου Θεοῦ»", "col": 471, "pages": [464, 476], "kind": "sections", "cut": True},
        {"slug": "spuria_p476", "title": "Spuria: piece beginning «Φέρε πάλιν τῆς ἐπαγγελίας ἀψώμεθα»", "col": 483, "pages": [476, 492], "kind": "sections", "cut": True},
        {"slug": "spuria_p492", "title": "Spuria: piece beginning «Λόγος περὶ τοῦ κατὰ Μωϋσέως ὄφεως»", "col": 499, "pages": [492, 508], "kind": "sections", "cut": True},
        {"slug": "spuria_p512", "title": "Spuria: piece beginning «Καλοὶ τῆς εὐσεβείας οἱ λειμῶνες»", "col": 519, "pages": [512, 513], "kind": "sections"},
        {"slug": "spuria_p513", "title": "Spuria: piece beginning «Κατ' εἰκόνα Θεοῦ καὶ ὁμοίωσιν γεγονέναι τὸν ἄνθρωπον»", "col": 521, "pages": [513, 517], "kind": "sections", "cut": True},
        {"slug": "spuria_p517", "title": "Spuria: piece beginning «Λόγος εἰς τὴν ἀρχὴν τῆς ἁγίας Τεσσαρακοστῆς»", "col": 525, "pages": [517, 533], "kind": "sections", "cut": True},
        {"slug": "spuria_p533", "title": "Spuria: piece beginning «Πολλοὺς οἶμαι τῶν πρῴην καταλιπόντων ἡμᾶς»", "col": 541, "pages": [533, 544], "kind": "sections", "cut": True},
        {"slug": "spuria_p545", "title": "Spuria: piece beginning «Ἐθαύμασα μεθ' ὑμῶν, ὦ φιλόχριστοι»", "col": 553, "pages": [545, 556], "kind": "sections"},
        {"slug": "spuria_p556", "title": "Spuria: piece beginning «Ἧκεν ἡμῖν ἐνιαύσιος σήμερον ὁ τῆς οἰκουμένης»", "col": 563, "pages": [556, 560], "kind": "sections", "cut": True},
        {"slug": "spuria_p560", "title": "Spuria: piece beginning «Τὰ μεγάλα τῶν πραγμάτων μεγάλων δεῖται διηγημάτων»", "col": 567, "pages": [560, 568], "kind": "sections", "cut": True},
        {"slug": "spuria_p568", "title": "Spuria: piece beginning «Πανταχοῦ μὲν καὶ ἐπὶ πάντων»", "col": 575, "pages": [568, 577], "kind": "sections", "cut": True},
        {"slug": "spuria_p580", "title": "Spuria: piece beginning «Πρὸς τὸν Ἰωσὴφ καὶ περὶ σωφροσύνης»", "col": 587, "pages": [580, 592], "kind": "sections"},
    ],
    57: [
        # S. Joannes Chrysostomus, PG 57; Latin pages excluded and dropped (work/PG057/exclude_pages.txt)
        {"slug": "hom_in_matthaeum_01", "title": "Homiliae in Matthaeum I", "col": 13, "pages": [27, 36], "kind": "sections"},
        {"slug": "hom_in_matthaeum_02", "title": "Homiliae in Matthaeum II", "col": 23, "pages": [36, 44], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_03", "title": "Homiliae in Matthaeum III", "col": 31, "pages": [44, 52], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_04", "title": "Homiliae in Matthaeum IV", "col": 39, "pages": [52, 67], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_05", "title": "Homiliae in Matthaeum V", "col": 55, "pages": [68, 75], "kind": "sections"},
        {"slug": "hom_in_matthaeum_06", "title": "Homiliae in Matthaeum VI", "col": 61, "pages": [75, 84], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_07", "title": "Homiliae in Matthaeum VII", "col": 73, "pages": [87, 95], "kind": "sections"},
        {"slug": "hom_in_matthaeum_08", "title": "Homiliae in Matthaeum VIII", "col": 81, "pages": [95, 103], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_09", "title": "Homiliae in Matthaeum IX", "col": 175, "pages": [103, 111], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_10", "title": "Homiliae in Matthaeum X", "col": 183, "pages": [111, 119], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_11", "title": "Homiliae in Matthaeum XI", "col": 191, "pages": [119, 128], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_12", "title": "Homiliae in Matthaeum XII", "col": 201, "pages": [128, 135], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_13", "title": "Homiliae in Matthaeum XIII", "col": 207, "pages": [135, 144], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_14", "title": "Homiliae in Matthaeum XIV", "col": 217, "pages": [144, 148], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_15", "title": "Homiliae in Matthaeum XV", "col": 223, "pages": [151, 164], "kind": "sections"},
        {"slug": "hom_in_matthaeum_16", "title": "Homiliae in Matthaeum XVI", "col": 239, "pages": [167, 180], "kind": "sections"},
        {"slug": "hom_in_matthaeum_17", "title": "Homiliae in Matthaeum XVII", "col": 255, "pages": [183, 192], "kind": "sections"},
        {"slug": "hom_in_matthaeum_18", "title": "Homiliae in Matthaeum XVIII", "col": 265, "pages": [192, 200], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_19", "title": "Homiliae in Matthaeum XIX", "col": 273, "pages": [200, 212], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_20", "title": "Homiliae in Matthaeum XX", "col": 285, "pages": [212, 220], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_21", "title": "Homiliae in Matthaeum XXI", "col": 293, "pages": [220, 227], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_22", "title": "Homiliae in Matthaeum XXII", "col": 299, "pages": [227, 235], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_23", "title": "Homiliae in Matthaeum XXIII", "col": 307, "pages": [235, 247], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_24", "title": "Homiliae in Matthaeum XXIV", "col": 321, "pages": [248, 255], "kind": "sections"},
        {"slug": "hom_in_matthaeum_25", "title": "Homiliae in Matthaeum XXV", "col": 327, "pages": [255, 260], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_26", "title": "Homiliae in Matthaeum XXVI", "col": 333, "pages": [260, 271], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_27", "title": "Homiliae in Matthaeum XXVII", "col": 343, "pages": [271, 276], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_28", "title": "Homiliae in Matthaeum XXVIII", "col": 349, "pages": [276, 284], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_29", "title": "Homiliae in Matthaeum XXIX", "col": 357, "pages": [284, 288], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_30", "title": "Homiliae in Matthaeum XXX", "col": 361, "pages": [288, 296], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_31", "title": "Homiliae in Matthaeum XXXI", "col": 369, "pages": [296, 303], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_32", "title": "Homiliae in Matthaeum XXXII", "col": 377, "pages": [304, 315], "kind": "sections"},
        {"slug": "hom_in_matthaeum_33", "title": "Homiliae in Matthaeum XXXIII", "col": 387, "pages": [315, 324], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_34", "title": "Homiliae in Matthaeum XXXIV", "col": 397, "pages": [324, 331], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_35", "title": "Homiliae in Matthaeum XXXV", "col": 405, "pages": [332, 339], "kind": "sections"},
        {"slug": "hom_in_matthaeum_36", "title": "Homiliae in Matthaeum XXXVI", "col": 413, "pages": [340, 347], "kind": "sections"},
        {"slug": "hom_in_matthaeum_37", "title": "Homiliae in Matthaeum XXXVII", "col": 419, "pages": [347, 355], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_38", "title": "Homiliae in Matthaeum XXXVIII", "col": 427, "pages": [355, 360], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_39", "title": "Homiliae in Matthaeum XXXIX", "col": 433, "pages": [360, 364], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_40", "title": "Homiliae in Matthaeum XL", "col": 439, "pages": [367, 372], "kind": "sections"},
        {"slug": "hom_in_matthaeum_41", "title": "Homiliae in Matthaeum XLI", "col": 445, "pages": [372, 379], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_42", "title": "Homiliae in Matthaeum XLII", "col": 451, "pages": [379, 383], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_43", "title": "Homiliae in Matthaeum XLIII", "col": 455, "pages": [383, 391], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_44", "title": "Homiliae in Matthaeum XLIV", "col": 463, "pages": [391, 399], "kind": "sections", "cut": True},
    ],
    58: [
        # S. Joannes Chrysostomus, PG 58; Latin pages excluded and dropped (work/PG058/exclude_pages.txt)
        {"slug": "hom_in_matthaeum_45", "title": "Homiliae in Matthaeum XLV", "col": 471, "pages": [11, 15], "kind": "sections"},
        {"slug": "hom_in_matthaeum_46", "title": "Homiliae in Matthaeum XLVI", "col": 475, "pages": [15, 20], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_47", "title": "Homiliae in Matthaeum XLVII", "col": 481, "pages": [20, 24], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_48", "title": "Homiliae in Matthaeum XLVIII", "col": 487, "pages": [27, 35], "kind": "sections"},
        {"slug": "hom_in_matthaeum_49", "title": "Homiliae in Matthaeum XLIX", "col": 495, "pages": [35, 43], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_50", "title": "Homiliae in Matthaeum L", "col": 503, "pages": [43, 48], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_51", "title": "Homiliae in Matthaeum LI", "col": 509, "pages": [48, 56], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_52", "title": "Homiliae in Matthaeum LII", "col": 517, "pages": [56, 64], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_53", "title": "Homiliae in Matthaeum LIII", "col": 525, "pages": [64, 71], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_54", "title": "Homiliae in Matthaeum LIV", "col": 531, "pages": [71, 79], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_55", "title": "Homiliae in Matthaeum LV", "col": 539, "pages": [79, 87], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_56", "title": "Homiliae in Matthaeum LVI", "col": 549, "pages": [88, 96], "kind": "sections"},
        {"slug": "hom_in_matthaeum_57", "title": "Homiliae in Matthaeum LVII", "col": 557, "pages": [96, 104], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_58", "title": "Homiliae in Matthaeum LVIII", "col": 565, "pages": [104, 112], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_59", "title": "Homiliae in Matthaeum LIX", "col": 573, "pages": [112, 123], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_60", "title": "Homiliae in Matthaeum LX", "col": 583, "pages": [123, 127], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_61", "title": "Homiliae in Matthaeum LXI", "col": 587, "pages": [127, 135], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_62", "title": "Homiliae in Matthaeum LXII", "col": 595, "pages": [135, 143], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_63", "title": "Homiliae in Matthaeum LXIII", "col": 603, "pages": [143, 147], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_64", "title": "Homiliae in Matthaeum LXIV", "col": 609, "pages": [148, 155], "kind": "sections"},
        {"slug": "hom_in_matthaeum_65", "title": "Homiliae in Matthaeum LXV", "col": 617, "pages": [156, 164], "kind": "sections"},
        {"slug": "hom_in_matthaeum_66", "title": "Homiliae in Matthaeum LXVI", "col": 625, "pages": [164, 171], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_67", "title": "Homiliae in Matthaeum LXVII", "col": 631, "pages": [171, 179], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_68", "title": "Homiliae in Matthaeum LXVIII", "col": 639, "pages": [179, 187], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_69", "title": "Homiliae in Matthaeum LXIX", "col": 647, "pages": [187, 192], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_70", "title": "Homiliae in Matthaeum LXX", "col": 655, "pages": [195, 200], "kind": "sections"},
        {"slug": "hom_in_matthaeum_71", "title": "Homiliae in Matthaeum LXXI", "col": 661, "pages": [200, 207], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_72", "title": "Homiliae in Matthaeum LXXII", "col": 667, "pages": [207, 211], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_73", "title": "Homiliae in Matthaeum LXXIII", "col": 673, "pages": [212, 216], "kind": "sections"},
        {"slug": "hom_in_matthaeum_74", "title": "Homiliae in Matthaeum LXXIV", "col": 679, "pages": [219, 224], "kind": "sections"},
        {"slug": "hom_in_matthaeum_75", "title": "Homiliae in Matthaeum LXXV", "col": 685, "pages": [224, 232], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_76", "title": "Homiliae in Matthaeum LXXVI", "col": 693, "pages": [232, 240], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_77", "title": "Homiliae in Matthaeum LXXVII", "col": 701, "pages": [240, 248], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_78", "title": "Homiliae in Matthaeum LXXVIII", "col": 711, "pages": [251, 256], "kind": "sections"},
        {"slug": "hom_in_matthaeum_79", "title": "Homiliae in Matthaeum LXXIX", "col": 717, "pages": [256, 263], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_80", "title": "Homiliae in Matthaeum LXXX", "col": 723, "pages": [263, 268], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_81", "title": "Homiliae in Matthaeum LXXXI", "col": 729, "pages": [268, 276], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_82", "title": "Homiliae in Matthaeum LXXXII", "col": 737, "pages": [276, 284], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_83", "title": "Homiliae in Matthaeum LXXXIII", "col": 745, "pages": [284, 291], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_84", "title": "Homiliae in Matthaeum LXXXIV", "col": 751, "pages": [291, 296], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_85", "title": "Homiliae in Matthaeum LXXXV", "col": 757, "pages": [296, 303], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_86", "title": "Homiliae in Matthaeum LXXXVI", "col": 763, "pages": [303, 308], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_87", "title": "Homiliae in Matthaeum LXXXVII", "col": 769, "pages": [308, 312], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_88", "title": "Homiliae in Matthaeum LXXXVIII", "col": 775, "pages": [315, 320], "kind": "sections"},
        {"slug": "hom_in_matthaeum_89", "title": "Homiliae in Matthaeum LXXXIX", "col": 781, "pages": [320, 327], "kind": "sections", "cut": True},
        {"slug": "hom_in_matthaeum_90", "title": "Homiliae in Matthaeum XC", "col": 787, "pages": [327, 332], "kind": "sections", "cut": True},
    ],
    59: [
        # S. Joannes Chrysostomus VIII/1: Homiliae in Joannem I-LXXXVIII, spuria.  Homily starts from the recognised
        # text (αʹ, Ἀμήν) checked against the numbered titles of the IA text layer; where they disagree one file
        # holds several homilies (see the titles).
        {"slug": "hom_in_joannem_01_03", "title": "Homiliae in Joannem I-III (the starts in between were not recognised; one file)", "col": 23, "pages": [25, 46], "kind": "sections"},
        {"slug": "hom_in_joannem_04_06", "title": "Homiliae in Joannem IV-VI (the starts in between were not recognised; one file)", "col": 45, "pages": [46, 62], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_07_16", "title": "Homiliae in Joannem VII-XVI (the starts in between were not recognised; one file)", "col": 61, "pages": [62, 102], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_17_18", "title": "Homiliae in Joannem XVII-XVIII (the starts in between were not recognised; one file)", "col": 101, "pages": [102, 121], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_19", "title": "Homiliae in Joannem XIX", "col": 119, "pages": [121, 125], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_20", "title": "Homiliae in Joannem XX", "col": 123, "pages": [125, 129], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_21", "title": "Homiliae in Joannem XXI", "col": 127, "pages": [129, 133], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_22", "title": "Homiliae in Joannem XXII", "col": 133, "pages": [134, 138], "kind": "sections"},
        {"slug": "hom_in_joannem_23", "title": "Homiliae in Joannem XXIII", "col": 137, "pages": [138, 145], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_24", "title": "Homiliae in Joannem XXIV", "col": 143, "pages": [145, 149], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_25", "title": "Homiliae in Joannem XXV", "col": 147, "pages": [149, 153], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_26", "title": "Homiliae in Joannem XXVI", "col": 153, "pages": [154, 158], "kind": "sections"},
        {"slug": "hom_in_joannem_27", "title": "Homiliae in Joannem XXVII", "col": 157, "pages": [158, 162], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_28", "title": "Homiliae in Joannem XXVIII", "col": 161, "pages": [162, 166], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_29_36", "title": "Homiliae in Joannem XXIX-XXXVI (the starts in between were not recognised; one file)", "col": 165, "pages": [166, 209], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_37", "title": "Homiliae in Joannem XXXVII", "col": 207, "pages": [209, 213], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_38", "title": "Homiliae in Joannem XXXVIII", "col": 211, "pages": [213, 221], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_39", "title": "Homiliae in Joannem XXXIX", "col": 219, "pages": [221, 229], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_40", "title": "Homiliae in Joannem XL", "col": 227, "pages": [229, 234], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_41_43", "title": "Homiliae in Joannem XLI-XLIII (the starts in between were not recognised; one file)", "col": 233, "pages": [234, 249], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_44", "title": "Homiliae in Joannem XLIV", "col": 247, "pages": [249, 250], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_45", "title": "Homiliae in Joannem XLV", "col": 251, "pages": [253, 258], "kind": "sections"},
        {"slug": "hom_in_joannem_46", "title": "Homiliae in Joannem XLVI", "col": 257, "pages": [258, 262], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_47", "title": "Homiliae in Joannem XLVII", "col": 261, "pages": [262, 270], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_48", "title": "Homiliae in Joannem XLVIII", "col": 269, "pages": [270, 274], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_49", "title": "Homiliae in Joannem XLIX", "col": 273, "pages": [274, 278], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_50", "title": "Homiliae in Joannem L", "col": 277, "pages": [278, 282], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_51", "title": "Homiliae in Joannem LI", "col": 283, "pages": [285, 286], "kind": "sections"},
        {"slug": "hom_in_joannem_52", "title": "Homiliae in Joannem LII", "col": 287, "pages": [289, 293], "kind": "sections"},
        {"slug": "hom_in_joannem_53", "title": "Homiliae in Joannem LIII", "col": 291, "pages": [293, 297], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_54", "title": "Homiliae in Joannem LIV", "col": 295, "pages": [297, 302], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_55", "title": "Homiliae in Joannem LV", "col": 301, "pages": [302, 306], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_56", "title": "Homiliae in Joannem LVI", "col": 305, "pages": [306, 310], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_57", "title": "Homiliae in Joannem LVII", "col": 311, "pages": [313, 317], "kind": "sections"},
        {"slug": "hom_in_joannem_58", "title": "Homiliae in Joannem LVIII", "col": 315, "pages": [317, 322], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_59", "title": "Homiliae in Joannem LIX", "col": 321, "pages": [322, 329], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_60", "title": "Homiliae in Joannem LX", "col": 327, "pages": [329, 337], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_61", "title": "Homiliae in Joannem LXI", "col": 335, "pages": [337, 342], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_62", "title": "Homiliae in Joannem LXII", "col": 341, "pages": [342, 342], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_63", "title": "Homiliae in Joannem LXIII", "col": 343, "pages": [345, 354], "kind": "sections"},
        {"slug": "hom_in_joannem_64", "title": "Homiliae in Joannem LXIV", "col": 353, "pages": [354, 361], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_65", "title": "Homiliae in Joannem LXV", "col": 359, "pages": [361, 366], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_66", "title": "Homiliae in Joannem LXVI", "col": 365, "pages": [366, 370], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_67", "title": "Homiliae in Joannem LXVII", "col": 369, "pages": [370, 374], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_68", "title": "Homiliae in Joannem LXVIII", "col": 373, "pages": [374, 378], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_69", "title": "Homiliae in Joannem LXIX", "col": 377, "pages": [378, 382], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_70", "title": "Homiliae in Joannem LXX", "col": 381, "pages": [382, 386], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_71", "title": "Homiliae in Joannem LXXI", "col": 385, "pages": [386, 390], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_72", "title": "Homiliae in Joannem LXXII", "col": 389, "pages": [390, 397], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_73", "title": "Homiliae in Joannem LXXIII", "col": 395, "pages": [397, 401], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_74_76", "title": "Homiliae in Joannem LXXIV-LXXVI (the starts in between were not recognised; one file)", "col": 399, "pages": [401, 410], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_77_78", "title": "Homiliae in Joannem LXXVII-LXXVIII (the starts in between were not recognised; one file)", "col": 409, "pages": [410, 426], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_79", "title": "Homiliae in Joannem LXXIX", "col": 425, "pages": [426, 433], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_80", "title": "Homiliae in Joannem LXXX", "col": 433, "pages": [434, 438], "kind": "sections"},
        {"slug": "hom_in_joannem_81", "title": "Homiliae in Joannem LXXXI", "col": 437, "pages": [438, 442], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_82", "title": "Homiliae in Joannem LXXXII", "col": 441, "pages": [442, 449], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_83", "title": "Homiliae in Joannem LXXXIII", "col": 447, "pages": [449, 454], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_84", "title": "Homiliae in Joannem LXXXIV", "col": 455, "pages": [457, 461], "kind": "sections"},
        {"slug": "hom_in_joannem_85", "title": "Homiliae in Joannem LXXXV", "col": 459, "pages": [461, 469], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_86", "title": "Homiliae in Joannem LXXXVI", "col": 467, "pages": [469, 474], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_87", "title": "Homiliae in Joannem LXXXVII", "col": 473, "pages": [474, 478], "kind": "sections", "cut": True},
        {"slug": "hom_in_joannem_88", "title": "Homiliae in Joannem LXXXVIII", "col": 477, "pages": [478, 485], "kind": "sections", "cut": True},
        {"slug": "spuria_p486", "title": "Spuria et dubia: pieces after the Homilies on John (and any following piece whose start was not recognised)", "col": 485, "pages": [486, 501], "kind": "sections"},
        {"slug": "spuria_p502", "title": "Spuria et dubia: homily beginning «Στέψωμεν ἄνθεσιν ἐγκωμίων τὸν Στέφανον, καὶ τ…» (and any following piece whose start was not recognised)", "col": 501, "pages": [502, 509], "kind": "sections"},
        {"slug": "spuria_p509", "title": "Spuria et dubia: homily beginning «Ὅτε τὸν παναρμόνιον τουτονὶ κόσμον ἐξ ἀρχῆς…» (and any following piece whose start was not recognised)", "col": 507, "pages": [509, 522], "kind": "sections", "cut": True},
        {"slug": "spuria_p522", "title": "Spuria et dubia: homily beginning «Ὥσπερ τις ἀνὴρ φιλέρημος ἔν τινι τόπῳ ἀλσώδει…» (and any following piece whose start was not recognised)", "col": 521, "pages": [522, 533], "kind": "sections", "cut": True},
        {"slug": "spuria_p533", "title": "Spuria et dubia: homily beginning «Πάντοτε μὲν ὁ Θεὸς, ὡς φιλάνθρωπος, καιρὸν εἰ…» (and any following piece whose start was not recognised)", "col": 531, "pages": [533, 537], "kind": "sections", "cut": True},
        {"slug": "spuria_p537", "title": "Spuria et dubia: homily beginning «Σήμερον ἡμῖν ὁ Χριστὸς τοὺς ἄθλους τῆς Σαμαρε…» (and any following piece whose start was not recognised)", "col": 535, "pages": [537, 542], "kind": "sections", "cut": True},
        {"slug": "spuria_p545", "title": "Spuria et dubia: homily beginning «Πηγὴ φωτὸς ὁ τοῦ Θεοῦ λόγος· φωτὸς γὰρ γέμων…» (and any following piece whose start was not recognised)", "col": 543, "pages": [545, 570], "kind": "sections"},
        {"slug": "spuria_p573", "title": "Spuria et dubia: homily beginning «Οἱ σοφοὶ καὶ ἐπιστήμονες τῆς γεωργίας τεχνῖτα…» (and any following piece whose start was not recognised)", "col": 571, "pages": [573, 578], "kind": "sections"},
        {"slug": "spuria_p578", "title": "Spuria et dubia: homily beginning «Ὁρῶ τῇ ποίμνῃ τῶν εὐσεβῶν μεμιγμένα πρόβατα…» (and any following piece whose start was not recognised)", "col": 577, "pages": [578, 586], "kind": "sections", "cut": True},
        {"slug": "spuria_p586", "title": "Spuria et dubia: homily beginning «Ὀφθαλμὸς μὲν ὁρῶν ἢ δένδρον ἀνθοφόρον, ἢ πηγὴ…» (and any following piece whose start was not recognised)", "col": 585, "pages": [586, 593], "kind": "sections", "cut": True},
        {"slug": "spuria_p593", "title": "Spuria et dubia: homily beginning «Μέγιστόν ἐστι διδασκαλεῖον τὸ τῆς Ἐκκλησίας σ…» (and any following piece whose start was not recognised)", "col": 591, "pages": [593, 597], "kind": "sections", "cut": True},
        {"slug": "spuria_p597", "title": "Spuria et dubia: homily beginning «Οἱ πόῤῥωθεν τοὺς λειμῶνας θεασάμενοι, ποικίλη…» (and any following piece whose start was not recognised)", "col": 595, "pages": [597, 610], "kind": "sections", "cut": True},
        {"slug": "spuria_p610", "title": "Spuria et dubia: homily beginning «Ἰωάννης ἐν Ἐφέσῳ τῆς Ἀσίας, Ἰωάννης τῆς Ἀσίας…» (and any following piece whose start was not recognised)", "col": 609, "pages": [610, 621], "kind": "sections", "cut": True},
        {"slug": "spuria_p621", "title": "Spuria et dubia: homily beginning «Ἐνόμιζον μεγάλα τινὰ καὶ ὑπερφυῆ τῇ προτέρα…» (and any following piece whose start was not recognised)", "col": 619, "pages": [621, 653], "kind": "sections", "cut": True},
        {"slug": "spuria_p654", "title": "Spuria et dubia: homily beginning «Εἰ καὶ ἐθόλωσεν ἡμᾶς ἡ κατὰ τὴν ἑσπέραν ταραχ…» (and any following piece whose start was not recognised)", "col": 653, "pages": [654, 665], "kind": "sections"},
        {"slug": "spuria_p665", "title": "Spuria et dubia: homily beginning «Ἐπαινῶ μὲν ὑμῶν τὸν πόθον, καὶ θαυμάζω τὸν ζῆ…» (and any following piece whose start was not recognised)", "col": 663, "pages": [665, 674], "kind": "sections", "cut": True},
        {"slug": "spuria_p677", "title": "Spuria et dubia: homily beginning «Σταυροῦ πρόκειται σήμερον ἑορτὴ, χορὸς ἀγγέλω…» (and any following piece whose start was not recognised)", "col": 675, "pages": [677, 689], "kind": "sections"},
        {"slug": "spuria_p689", "title": "Spuria et dubia: homily beginning «Ὅντως ἐπεφάνη ἡμῖν ἡ χάρις τοῦ Χριστοῦ, καὶ…» (and any following piece whose start was not recognised)", "col": 687, "pages": [689, 714], "kind": "sections", "cut": True},
        {"slug": "spuria_p714", "title": "Spuria et dubia: homily beginning «Ἐβουλόμην εἰς τέλος διανῦσαι τοῦ σταυροῦ τὰ…» (and any following piece whose start was not recognised)", "col": 713, "pages": [714, 721], "kind": "sections", "cut": True},
        {"slug": "spuria_p721", "title": "Spuria et dubia: homily beginning «Ὦ πόση δύναμις τῆς ἡμετέρας πίστεως! ὢ πόσον…» (and any following piece whose start was not recognised)", "col": 719, "pages": [721, 757], "kind": "sections", "cut": True},
        {"slug": "spuria_p758", "title": "Spuria et dubia: homily beginning «Φέρε δὴ, καὶ τῶν ὑμετέρων κρότων τὴν ὑμετέραν…» (and any following piece whose start was not recognised)", "col": 757, "pages": [758, 766], "kind": "sections"},
    ],
    60: [
        # S. Joannes Chrysostomus IX: Homiliae in Acta Apostolorum I-LV, in Epistolam ad Romanos I-XXXII, spuria.
        # Homily starts from the recognised text checked against the numbered titles of the IA text layer.
        {"slug": "hom_in_acta_01", "title": "Homiliae in Acta Apostolorum I", "col": 15, "pages": [17, 29], "kind": "sections"},
        {"slug": "hom_in_acta_02", "title": "Homiliae in Acta Apostolorum II", "col": 27, "pages": [29, 37], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_03", "title": "Homiliae in Acta Apostolorum III", "col": 35, "pages": [37, 45], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_04", "title": "Homiliae in Acta Apostolorum IV", "col": 43, "pages": [45, 53], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_05", "title": "Homiliae in Acta Apostolorum V", "col": 51, "pages": [53, 60], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_06", "title": "Homiliae in Acta Apostolorum VI", "col": 57, "pages": [60, 65], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_07", "title": "Homiliae in Acta Apostolorum VII", "col": 65, "pages": [68, 73], "kind": "sections"},
        {"slug": "hom_in_acta_08", "title": "Homiliae in Acta Apostolorum VIII", "col": 71, "pages": [73, 80], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_09", "title": "Homiliae in Acta Apostolorum IX", "col": 77, "pages": [80, 88], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_10", "title": "Homiliae in Acta Apostolorum X", "col": 87, "pages": [89, 97], "kind": "sections"},
        {"slug": "hom_in_acta_11", "title": "Homiliae in Acta Apostolorum XI", "col": 95, "pages": [97, 104], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_12", "title": "Homiliae in Acta Apostolorum XII", "col": 101, "pages": [104, 108], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_13", "title": "Homiliae in Acta Apostolorum XIII", "col": 107, "pages": [109, 116], "kind": "sections"},
        {"slug": "hom_in_acta_14", "title": "Homiliae in Acta Apostolorum XIV", "col": 113, "pages": [116, 124], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_15", "title": "Homiliae in Acta Apostolorum XV", "col": 121, "pages": [124, 132], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_16", "title": "Homiliae in Acta Apostolorum XVI", "col": 129, "pages": [132, 137], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_17", "title": "Homiliae in Acta Apostolorum XVII", "col": 135, "pages": [137, 144], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_18", "title": "Homiliae in Acta Apostolorum XVIII", "col": 143, "pages": [145, 153], "kind": "sections"},
        {"slug": "hom_in_acta_19", "title": "Homiliae in Acta Apostolorum XIX", "col": 151, "pages": [153, 161], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_20", "title": "Homiliae in Acta Apostolorum XX", "col": 159, "pages": [161, 168], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_21", "title": "Homiliae in Acta Apostolorum XXI", "col": 165, "pages": [168, 176], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_22", "title": "Homiliae in Acta Apostolorum XXII", "col": 173, "pages": [176, 181], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_23", "title": "Homiliae in Acta Apostolorum XXIII", "col": 179, "pages": [181, 188], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_24", "title": "Homiliae in Acta Apostolorum XXIV", "col": 185, "pages": [188, 196], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_25", "title": "Homiliae in Acta Apostolorum XXV", "col": 193, "pages": [196, 201], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_26", "title": "Homiliae in Acta Apostolorum XXVI", "col": 199, "pages": [201, 208], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_27", "title": "Homiliae in Acta Apostolorum XXVII", "col": 205, "pages": [208, 213], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_28", "title": "Homiliae in Acta Apostolorum XXVIII", "col": 211, "pages": [213, 217], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_29_33", "title": "Homiliae in Acta Apostolorum XXIX-XXXIII (the starts in between were not recognised; one file)", "col": 215, "pages": [217, 249], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_34", "title": "Homiliae in Acta Apostolorum XXXIV", "col": 247, "pages": [249, 256], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_35", "title": "Homiliae in Acta Apostolorum XXXV", "col": 253, "pages": [256, 261], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_36", "title": "Homiliae in Acta Apostolorum XXXVI", "col": 259, "pages": [261, 265], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_37", "title": "Homiliae in Acta Apostolorum XXXVII", "col": 263, "pages": [265, 272], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_38", "title": "Homiliae in Acta Apostolorum XXXVIII", "col": 269, "pages": [272, 280], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_39", "title": "Homiliae in Acta Apostolorum XXXIX", "col": 277, "pages": [280, 285], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_40", "title": "Homiliae in Acta Apostolorum XL", "col": 283, "pages": [285, 292], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_41", "title": "Homiliae in Acta Apostolorum XLI", "col": 289, "pages": [292, 300], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_42_43", "title": "Homiliae in Acta Apostolorum XLII-XLIII (the starts in between were not recognised; one file)", "col": 297, "pages": [300, 312], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_44", "title": "Homiliae in Acta Apostolorum XLIV", "col": 309, "pages": [312, 317], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_45_48", "title": "Homiliae in Acta Apostolorum XLV-XLVIII (the starts in between were not recognised; one file)", "col": 315, "pages": [317, 341], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_49", "title": "Homiliae in Acta Apostolorum XLIX", "col": 339, "pages": [341, 348], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_50", "title": "Homiliae in Acta Apostolorum L", "col": 345, "pages": [348, 356], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_51", "title": "Homiliae in Acta Apostolorum LI", "col": 353, "pages": [356, 361], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_52", "title": "Homiliae in Acta Apostolorum LII", "col": 359, "pages": [361, 369], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_53", "title": "Homiliae in Acta Apostolorum LIII", "col": 369, "pages": [372, 377], "kind": "sections"},
        {"slug": "hom_in_acta_54", "title": "Homiliae in Acta Apostolorum LIV", "col": 375, "pages": [377, 384], "kind": "sections", "cut": True},
        {"slug": "hom_in_acta_55", "title": "Homiliae in Acta Apostolorum LV", "col": 381, "pages": [384, 392], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_argumentum", "title": "Homiliae in Epistolam ad Romanos: Argumentum", "col": 391, "pages": [394, 395], "kind": "sections"},
        {"slug": "hom_in_romanos_01_04", "title": "Homiliae in Epistolam ad Romanos I-IV (the starts in between were not recognised; one file)", "col": 395, "pages": [398, 423], "kind": "sections"},
        {"slug": "hom_in_romanos_05", "title": "Homiliae in Epistolam ad Romanos V", "col": 421, "pages": [423, 434], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_06", "title": "Homiliae in Epistolam ad Romanos VI", "col": 431, "pages": [434, 443], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_07", "title": "Homiliae in Epistolam ad Romanos VII", "col": 441, "pages": [443, 455], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_08", "title": "Homiliae in Epistolam ad Romanos VIII", "col": 453, "pages": [455, 467], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_09", "title": "Homiliae in Epistolam ad Romanos IX", "col": 467, "pages": [470, 475], "kind": "sections"},
        {"slug": "hom_in_romanos_10", "title": "Homiliae in Epistolam ad Romanos X", "col": 473, "pages": [475, 486], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_11", "title": "Homiliae in Epistolam ad Romanos XI", "col": 483, "pages": [486, 495], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_12", "title": "Homiliae in Epistolam ad Romanos XII", "col": 493, "pages": [495, 510], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_13", "title": "Homiliae in Epistolam ad Romanos XIII", "col": 507, "pages": [510, 526], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_14", "title": "Homiliae in Epistolam ad Romanos XIV", "col": 523, "pages": [526, 542], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_15", "title": "Homiliae in Epistolam ad Romanos XV", "col": 539, "pages": [542, 550], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_16", "title": "Homiliae in Epistolam ad Romanos XVI", "col": 547, "pages": [550, 566], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_17", "title": "Homiliae in Epistolam ad Romanos XVII", "col": 563, "pages": [566, 574], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_18", "title": "Homiliae in Epistolam ad Romanos XVIII", "col": 571, "pages": [574, 586], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_19", "title": "Homiliae in Epistolam ad Romanos XIX", "col": 583, "pages": [586, 598], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_20", "title": "Homiliae in Epistolam ad Romanos XX", "col": 595, "pages": [598, 603], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_21", "title": "Homiliae in Epistolam ad Romanos XXI", "col": 601, "pages": [603, 611], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_22_24", "title": "Homiliae in Epistolam ad Romanos XXII-XXIV (the starts in between were not recognised; one file)", "col": 611, "pages": [611, 630], "kind": "sections", "cut": True, "start": "Εὐλογεοῖτε τοὺς διώκοντας ὁμᾶς· εὐλογεῖτε, κα"},
        {"slug": "hom_in_romanos_25", "title": "Homiliae in Epistolam ad Romanos XXV", "col": 629, "pages": [630, 639], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_26", "title": "Homiliae in Epistolam ad Romanos XXVI", "col": 639, "pages": [639, 646], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_27", "title": "Homiliae in Epistolam ad Romanos XXVII", "col": 645, "pages": [646, 651], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_28_30", "title": "Homiliae in Epistolam ad Romanos XXVIII-XXX (the starts in between were not recognised; one file)", "col": 651, "pages": [651, 670], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_31", "title": "Homiliae in Epistolam ad Romanos XXXI", "col": 669, "pages": [670, 678], "kind": "sections", "cut": True},
        {"slug": "hom_in_romanos_32", "title": "Homiliae in Epistolam ad Romanos XXXII (with any piece up to p. 701 whose start was not recognised)", "col": 677, "pages": [678, 699], "kind": "sections", "cut": True},
        {"slug": "spuria_sermo_dominica_tyrophagi", "title": "Spuria: Sermo in Dominica Tyrophagi, de poenitentia et eleemosyna, and the following pieces", "col": 701, "pages": [702, 778], "kind": "sections"},
    ],
    61: [
        # S. Joannes Chrysostomus X: Homiliae in I-II Cor., Commentarius in Gal., spuria.  Starts from the recognised text (αʹ, Ἀμήν, titles) checked against the numbered titles
        # of the IA text layer; where they disagree one file holds several homilies (see the titles)
        {"slug": "hom_in_1_cor_01", "title": "Homiliae in Epistolam I ad Corinthios I", "col": 11, "pages": [18, 22], "kind": "sections"},
        {"slug": "hom_in_1_cor_02", "title": "Homiliae in Epistolam I ad Corinthios II", "col": 17, "pages": [23, 27], "kind": "sections"},
        {"slug": "hom_in_1_cor_03", "title": "Homiliae in Epistolam I ad Corinthios III", "col": 21, "pages": [27, 35], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_cor_04", "title": "Homiliae in Epistolam I ad Corinthios IV", "col": 29, "pages": [35, 46], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_cor_05_16", "title": "Homiliae in Epistolam I ad Corinthios V-XVI (the starts in between were not recognised; one file)", "col": 39, "pages": [46, 146], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_cor_17_20", "title": "Homiliae in Epistolam I ad Corinthios XVII-XX (the starts in between were not recognised; one file)", "col": 139, "pages": [146, 175], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_cor_21_31", "title": "Homiliae in Epistolam I ad Corinthios XXI-XXXI (the starts in between were not recognised; one file)", "col": 169, "pages": [175, 270], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_cor_32_35", "title": "Homiliae in Epistolam I ad Corinthios XXXII-XXXV (the starts in between were not recognised; one file)", "col": 263, "pages": [270, 311], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_cor_36", "title": "Homiliae in Epistolam I ad Corinthios XXXVI", "col": 305, "pages": [311, 322], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_cor_37", "title": "Homiliae in Epistolam I ad Corinthios XXXVII", "col": 315, "pages": [322, 327], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_cor_38", "title": "Homiliae in Epistolam I ad Corinthios XXXVIII", "col": 321, "pages": [327, 338], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_cor_39", "title": "Homiliae in Epistolam I ad Corinthios XXXIX", "col": 331, "pages": [338, 354], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_cor_40", "title": "Homiliae in Epistolam I ad Corinthios XL", "col": 347, "pages": [354, 359], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_cor_41", "title": "Homiliae in Epistolam I ad Corinthios XLI", "col": 355, "pages": [362, 367], "kind": "sections"},
        {"slug": "hom_in_1_cor_42", "title": "Homiliae in Epistolam I ad Corinthios XLII", "col": 361, "pages": [367, 374], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_cor_43", "title": "Homiliae in Epistolam I ad Corinthios XLIII", "col": 367, "pages": [374, 379], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_cor_44", "title": "Homiliae in Epistolam I ad Corinthios XLIV", "col": 373, "pages": [379, 387], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_cor_01_06", "title": "Homiliae in Epistolam II ad Corinthios I-VI (the starts in between were not recognised; one file)", "col": 381, "pages": [387, 442], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_cor_07", "title": "Homiliae in Epistolam II ad Corinthios VII", "col": 435, "pages": [442, 459], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_cor_08", "title": "Homiliae in Epistolam II ad Corinthios VIII", "col": 453, "pages": [459, 466], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_cor_09", "title": "Homiliae in Epistolam II ad Corinthios IX", "col": 459, "pages": [466, 471], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_cor_10", "title": "Homiliae in Epistolam II ad Corinthios X", "col": 465, "pages": [471, 479], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_cor_11", "title": "Homiliae in Epistolam II ad Corinthios XI", "col": 473, "pages": [479, 486], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_cor_12", "title": "Homiliae in Epistolam II ad Corinthios XII", "col": 481, "pages": [487, 495], "kind": "sections"},
        {"slug": "hom_in_2_cor_13", "title": "Homiliae in Epistolam II ad Corinthios XIII", "col": 489, "pages": [495, 503], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_cor_14", "title": "Homiliae in Epistolam II ad Corinthios XIV", "col": 497, "pages": [503, 507], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_cor_15", "title": "Homiliae in Epistolam II ad Corinthios XV", "col": 501, "pages": [507, 518], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_cor_16", "title": "Homiliae in Epistolam II ad Corinthios XVI", "col": 511, "pages": [518, 523], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_cor_17", "title": "Homiliae in Epistolam II ad Corinthios XVII", "col": 517, "pages": [523, 527], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_cor_18", "title": "Homiliae in Epistolam II ad Corinthios XVIII", "col": 523, "pages": [530, 534], "kind": "sections"},
        {"slug": "hom_in_2_cor_19", "title": "Homiliae in Epistolam II ad Corinthios XIX", "col": 529, "pages": [535, 542], "kind": "sections"},
        {"slug": "hom_in_2_cor_20", "title": "Homiliae in Epistolam II ad Corinthios XX", "col": 535, "pages": [542, 546], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_cor_21", "title": "Homiliae in Epistolam II ad Corinthios XXI", "col": 541, "pages": [547, 551], "kind": "sections"},
        {"slug": "hom_in_2_cor_22", "title": "Homiliae in Epistolam II ad Corinthios XXII", "col": 547, "pages": [554, 559], "kind": "sections"},
        {"slug": "hom_in_2_cor_23", "title": "Homiliae in Epistolam II ad Corinthios XXIII", "col": 553, "pages": [559, 570], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_cor_24_27", "title": "Homiliae in Epistolam II ad Corinthios XXIV-XXVII (the starts in between were not recognised; one file)", "col": 563, "pages": [570, 595], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_cor_28", "title": "Homiliae in Epistolam II ad Corinthios XXVIII", "col": 589, "pages": [595, 602], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_cor_29", "title": "Homiliae in Epistolam II ad Corinthios XXIX", "col": 595, "pages": [602, 611], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_cor_30", "title": "Homiliae in Epistolam II ad Corinthios XXX", "col": 605, "pages": [611, 618], "kind": "sections", "cut": True},
        {"slug": "commentarius_in_galatas", "title": "Commentarius in Epistolam ad Galatas (cap. I-VI)", "col": 611, "pages": [618, 687], "kind": "sections", "cut": True},
        {"slug": "spuria_p687", "title": "Spuria: piece beginning «καὶ πλῆθος εἰρήνης…» (Ps 71)", "col": 681, "pages": [687, 690], "kind": "sections", "cut": True},
        {"slug": "spuria_p690", "title": "Spuria: In illud: Si Filius Dei es, mitte te deorsum", "col": 683, "pages": [690, 706], "kind": "sections", "cut": True},
        {"slug": "spuria_p706", "title": "Spuria: In Herodem et infantes", "col": 699, "pages": [706, 718], "kind": "sections", "cut": True},
        {"slug": "spuria_p718", "title": "Spuria: In ascensionem D. N. Jesu Christi", "col": 711, "pages": [718, 723], "kind": "sections", "cut": True},
        {"slug": "spuria_p726", "title": "Spuria: Encomium in S. Joannem theologum; In S. Joannem apostolum et evangelistam", "col": 719, "pages": [726, 738], "kind": "sections"},
        {"slug": "spuria_p739", "title": "Spuria: In triduanam resurrectionem Domini", "col": 733, "pages": [739, 742], "kind": "sections"},
        {"slug": "spuria_p743", "title": "Spuria: In Christi natalem diem", "col": 737, "pages": [743, 750], "kind": "sections"},
        {"slug": "spuria_p750", "title": "Spuria: In Samaritanam, feria IV mediae Pentecostes", "col": 743, "pages": [750, 758], "kind": "sections", "cut": True},
        {"slug": "spuria_p758", "title": "Spuria: In illud: Pater, si possibile est, transeat", "col": 751, "pages": [758, 763], "kind": "sections", "cut": True},
        {"slug": "spuria_p763", "title": "Spuria: In nativitatem S. Joannis Baptistae", "col": 757, "pages": [763, 770], "kind": "sections", "cut": True},
        {"slug": "spuria_p770", "title": "Spuria: In natalem D. N. Jesu Christi", "col": 763, "pages": [770, 782], "kind": "sections", "cut": True},
        {"slug": "spuria_p782", "title": "Spuria: In secundum Domini adventum", "col": 775, "pages": [782, 783], "kind": "sections", "cut": True},
        {"slug": "spuria_p783", "title": "Spuria: In paralyticum, feria IV mediae Pentecostes", "col": 777, "pages": [783, 787], "kind": "sections", "cut": True},
        {"slug": "spuria_p787", "title": "Spuria: homily with the title «…καὶ εἰς τὸ, Ἄνθρωπός τις…»", "col": 781, "pages": [787, 790], "kind": "sections", "cut": True},
        {"slug": "spuria_p790", "title": "Spuria: Quod oporteat eum qui gratiam habet scientiae impertiri", "col": 783, "pages": [790, 791], "kind": "sections", "cut": True},
        {"slug": "spuria_p791", "title": "Spuria: De parabola villici iniquitatis", "col": 785, "pages": [791, 799], "kind": "sections", "cut": True},
        {"slug": "spuria_p799", "title": "Spuria: Contra Judaeos, in serpentem aeneum", "col": 793, "pages": [799, 807], "kind": "sections", "cut": True},
    ],
    62: [
        # S. Joannes Chrysostomus XI: Homiliae in Eph., Phil., Col., I-II Thess., I-II Tim., Tit., Philem., spuria.  Starts from the recognised text (αʹ, Ἀμήν, titles) checked against the numbered titles
        # of the IA text layer; where they disagree one file holds several homilies (see the titles)
        {"slug": "hom_in_ephesios_01", "title": "Homiliae in Epistolam ad Ephesios I", "col": 9, "pages": [13, 20], "kind": "sections"},
        {"slug": "hom_in_ephesios_02", "title": "Homiliae in Epistolam ad Ephesios II", "col": 17, "pages": [21, 28], "kind": "sections"},
        {"slug": "hom_in_ephesios_03", "title": "Homiliae in Epistolam ad Ephesios III", "col": 23, "pages": [28, 36], "kind": "sections", "cut": True},
        {"slug": "hom_in_ephesios_04", "title": "Homiliae in Epistolam ad Ephesios IV", "col": 31, "pages": [36, 41], "kind": "sections", "cut": True},
        {"slug": "hom_in_ephesios_05", "title": "Homiliae in Epistolam ad Ephesios V", "col": 37, "pages": [41, 45], "kind": "sections", "cut": True},
        {"slug": "hom_in_ephesios_06", "title": "Homiliae in Epistolam ad Ephesios VI", "col": 43, "pages": [48, 53], "kind": "sections"},
        {"slug": "hom_in_ephesios_07_08", "title": "Homiliae in Epistolam ad Ephesios VII-VIII (the starts in between were not recognised; one file)", "col": 49, "pages": [53, 73], "kind": "sections", "cut": True},
        {"slug": "hom_in_ephesios_09", "title": "Homiliae in Epistolam ad Ephesios IX", "col": 69, "pages": [73, 77], "kind": "sections", "cut": True},
        {"slug": "hom_in_ephesios_10", "title": "Homiliae in Epistolam ad Ephesios X", "col": 75, "pages": [80, 84], "kind": "sections"},
        {"slug": "hom_in_ephesios_11", "title": "Homiliae in Epistolam ad Ephesios XI", "col": 79, "pages": [84, 92], "kind": "sections", "cut": True},
        {"slug": "hom_in_ephesios_12", "title": "Homiliae in Epistolam ad Ephesios XII", "col": 87, "pages": [92, 97], "kind": "sections", "cut": True},
        {"slug": "hom_in_ephesios_13", "title": "Homiliae in Epistolam ad Ephesios XIII", "col": 93, "pages": [97, 104], "kind": "sections", "cut": True},
        {"slug": "hom_in_ephesios_14", "title": "Homiliae in Epistolam ad Ephesios XIV", "col": 99, "pages": [104, 109], "kind": "sections", "cut": True},
        {"slug": "hom_in_ephesios_15_18", "title": "Homiliae in Epistolam ad Ephesios XV-XVIII (the starts in between were not recognised; one file)", "col": 105, "pages": [109, 132], "kind": "sections", "cut": True},
        {"slug": "hom_in_ephesios_19", "title": "Homiliae in Epistolam ad Ephesios XIX", "col": 127, "pages": [132, 137], "kind": "sections", "cut": True},
        {"slug": "hom_in_ephesios_20", "title": "Homiliae in Epistolam ad Ephesios XX", "col": 135, "pages": [140, 153], "kind": "sections"},
        {"slug": "hom_in_ephesios_21_24", "title": "Homiliae in Epistolam ad Ephesios XXI-XXIV (the starts in between were not recognised; one file)", "col": 149, "pages": [153, 181], "kind": "sections", "cut": True},
        {"slug": "hom_in_philippenses_00", "title": "Homiliae in Epistolam ad Philippenses Argumentum", "col": 177, "pages": [181, 185], "kind": "sections", "cut": True},
        {"slug": "hom_in_philippenses_01", "title": "Homiliae in Epistolam ad Philippenses I", "col": 181, "pages": [185, 193], "kind": "sections", "cut": True},
        {"slug": "hom_in_philippenses_02", "title": "Homiliae in Epistolam ad Philippenses II", "col": 189, "pages": [193, 201], "kind": "sections", "cut": True},
        {"slug": "hom_in_philippenses_03", "title": "Homiliae in Epistolam ad Philippenses III", "col": 197, "pages": [201, 209], "kind": "sections", "cut": True},
        {"slug": "hom_in_philippenses_04", "title": "Homiliae in Epistolam ad Philippenses IV", "col": 205, "pages": [209, 216], "kind": "sections", "cut": True},
        {"slug": "hom_in_philippenses_05", "title": "Homiliae in Epistolam ad Philippenses V", "col": 213, "pages": [217, 228], "kind": "sections"},
        {"slug": "hom_in_philippenses_06", "title": "Homiliae in Epistolam ad Philippenses VI", "col": 225, "pages": [229, 232], "kind": "sections"},
        {"slug": "hom_in_philippenses_07", "title": "Homiliae in Epistolam ad Philippenses VII", "col": 227, "pages": [232, 232], "kind": "sections", "cut": True},
        {"slug": "hom_in_philippenses_08", "title": "Homiliae in Epistolam ad Philippenses VIII", "col": 229, "pages": [233, 249], "kind": "sections"},
        {"slug": "hom_in_philippenses_09", "title": "Homiliae in Epistolam ad Philippenses IX", "col": 245, "pages": [249, 260], "kind": "sections", "cut": True},
        {"slug": "hom_in_philippenses_10", "title": "Homiliae in Epistolam ad Philippenses X", "col": 255, "pages": [260, 268], "kind": "sections", "cut": True},
        {"slug": "hom_in_philippenses_11", "title": "Homiliae in Epistolam ad Philippenses XI", "col": 263, "pages": [268, 273], "kind": "sections", "cut": True},
        {"slug": "hom_in_philippenses_12", "title": "Homiliae in Epistolam ad Philippenses XII", "col": 269, "pages": [273, 280], "kind": "sections", "cut": True},
        {"slug": "hom_in_philippenses_13", "title": "Homiliae in Epistolam ad Philippenses XIII", "col": 275, "pages": [280, 285], "kind": "sections", "cut": True},
        {"slug": "hom_in_philippenses_14", "title": "Homiliae in Epistolam ad Philippenses XIV", "col": 281, "pages": [285, 292], "kind": "sections", "cut": True},
        {"slug": "hom_in_philippenses_15", "title": "Homiliae in Epistolam ad Philippenses XV", "col": 287, "pages": [292, 301], "kind": "sections", "cut": True},
        {"slug": "hom_in_colossenses_01", "title": "Homiliae in Epistolam ad Colossenses I", "col": 299, "pages": [304, 313], "kind": "sections"},
        {"slug": "hom_in_colossenses_02", "title": "Homiliae in Epistolam ad Colossenses II", "col": 309, "pages": [313, 321], "kind": "sections", "cut": True},
        {"slug": "hom_in_colossenses_03", "title": "Homiliae in Epistolam ad Colossenses III", "col": 317, "pages": [321, 328], "kind": "sections", "cut": True},
        {"slug": "hom_in_colossenses_04", "title": "Homiliae in Epistolam ad Colossenses IV", "col": 325, "pages": [329, 336], "kind": "sections"},
        {"slug": "hom_in_colossenses_05", "title": "Homiliae in Epistolam ad Colossenses V", "col": 331, "pages": [336, 341], "kind": "sections", "cut": True},
        {"slug": "hom_in_colossenses_06", "title": "Homiliae in Epistolam ad Colossenses VI", "col": 337, "pages": [341, 348], "kind": "sections", "cut": True},
        {"slug": "hom_in_colossenses_07", "title": "Homiliae in Epistolam ad Colossenses VII", "col": 343, "pages": [348, 356], "kind": "sections", "cut": True},
        {"slug": "hom_in_colossenses_08_12", "title": "Homiliae in Epistolam ad Colossenses VIII-XII (the starts in between were not recognised; one file)", "col": 351, "pages": [356, 396], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_thess_01", "title": "Homiliae in Epistolam I ad Thessalonicenses I", "col": 391, "pages": [396, 404], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_thess_02", "title": "Homiliae in Epistolam I ad Thessalonicenses II", "col": 399, "pages": [404, 409], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_thess_03", "title": "Homiliae in Epistolam I ad Thessalonicenses III", "col": 405, "pages": [409, 420], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_thess_04", "title": "Homiliae in Epistolam I ad Thessalonicenses IV", "col": 415, "pages": [420, 425], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_thess_05", "title": "Homiliae in Epistolam I ad Thessalonicenses V", "col": 423, "pages": [428, 432], "kind": "sections"},
        {"slug": "hom_in_1_thess_06", "title": "Homiliae in Epistolam I ad Thessalonicenses VI", "col": 429, "pages": [433, 437], "kind": "sections"},
        {"slug": "hom_in_1_thess_07", "title": "Homiliae in Epistolam I ad Thessalonicenses VII", "col": 435, "pages": [440, 444], "kind": "sections"},
        {"slug": "hom_in_1_thess_08", "title": "Homiliae in Epistolam I ad Thessalonicenses VIII", "col": 439, "pages": [444, 449], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_thess_09_11", "title": "Homiliae in Epistolam I ad Thessalonicenses IX-XI (the starts in between were not recognised; one file)", "col": 445, "pages": [449, 472], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_thess_01", "title": "Homiliae in Epistolam II ad Thessalonicenses I", "col": 467, "pages": [472, 476], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_thess_02", "title": "Homiliae in Epistolam II ad Thessalonicenses II", "col": 471, "pages": [476, 484], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_thess_03", "title": "Homiliae in Epistolam II ad Thessalonicenses III", "col": 479, "pages": [484, 489], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_thess_04", "title": "Homiliae in Epistolam II ad Thessalonicenses IV", "col": 485, "pages": [489, 496], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_thess_05", "title": "Homiliae in Epistolam II ad Thessalonicenses V", "col": 491, "pages": [496, 505], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_tim_01_02", "title": "Homiliae in Epistolam I ad Timotheum I-II (the starts in between were not recognised; one file)", "col": 501, "pages": [505, 517], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_tim_03_06", "title": "Homiliae in Epistolam I ad Timotheum III-VI (the starts in between were not recognised; one file)", "col": 515, "pages": [520, 537], "kind": "sections"},
        {"slug": "hom_in_1_tim_07", "title": "Homiliae in Epistolam I ad Timotheum VII", "col": 533, "pages": [537, 544], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_tim_08", "title": "Homiliae in Epistolam I ad Timotheum VIII", "col": 539, "pages": [544, 548], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_tim_09", "title": "Homiliae in Epistolam I ad Timotheum IX", "col": 543, "pages": [548, 552], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_tim_10", "title": "Homiliae in Epistolam I ad Timotheum X", "col": 547, "pages": [552, 556], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_tim_11", "title": "Homiliae in Epistolam I ad Timotheum XI", "col": 553, "pages": [557, 561], "kind": "sections"},
        {"slug": "hom_in_1_tim_12", "title": "Homiliae in Epistolam I ad Timotheum XII", "col": 557, "pages": [561, 568], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_tim_13", "title": "Homiliae in Epistolam I ad Timotheum XIII", "col": 563, "pages": [568, 576], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_tim_14", "title": "Homiliae in Epistolam I ad Timotheum XIV", "col": 571, "pages": [576, 584], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_tim_15", "title": "Homiliae in Epistolam I ad Timotheum XV", "col": 579, "pages": [584, 589], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_tim_16", "title": "Homiliae in Epistolam I ad Timotheum XVI", "col": 585, "pages": [589, 593], "kind": "sections", "cut": True},
        {"slug": "hom_in_1_tim_17", "title": "Homiliae in Epistolam I ad Timotheum XVII", "col": 591, "pages": [596, 600], "kind": "sections"},
        {"slug": "hom_in_1_tim_18", "title": "Homiliae in Epistolam I ad Timotheum XVIII", "col": 595, "pages": [600, 604], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_tim_01", "title": "Homiliae in Epistolam II ad Timotheum I", "col": 599, "pages": [604, 609], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_tim_02_03", "title": "Homiliae in Epistolam II ad Timotheum II-III (the starts in between were not recognised; one file)", "col": 605, "pages": [609, 621], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_tim_04", "title": "Homiliae in Epistolam II ad Timotheum IV", "col": 617, "pages": [621, 628], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_tim_05_07", "title": "Homiliae in Epistolam II ad Timotheum V-VII (the starts in between were not recognised; one file)", "col": 623, "pages": [628, 645], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_tim_08", "title": "Homiliae in Epistolam II ad Timotheum VIII", "col": 641, "pages": [645, 653], "kind": "sections", "cut": True},
        {"slug": "hom_in_2_tim_09_10", "title": "Homiliae in Epistolam II ad Timotheum IX-X (the starts in between were not recognised; one file)", "col": 649, "pages": [653, 660], "kind": "sections", "cut": True},
        {"slug": "hom_in_titum_01", "title": "Homiliae in Epistolam ad Titum I", "col": 655, "pages": [660, 673], "kind": "sections", "cut": True},
        {"slug": "hom_in_titum_02", "title": "Homiliae in Epistolam ad Titum II", "col": 669, "pages": [673, 680], "kind": "sections", "cut": True},
        {"slug": "hom_in_titum_03", "title": "Homiliae in Epistolam ad Titum III", "col": 675, "pages": [680, 685], "kind": "sections", "cut": True},
        {"slug": "hom_in_titum_04", "title": "Homiliae in Epistolam ad Titum IV", "col": 681, "pages": [685, 692], "kind": "sections", "cut": True},
        {"slug": "hom_in_titum_05", "title": "Homiliae in Epistolam ad Titum V", "col": 687, "pages": [692, 700], "kind": "sections", "cut": True},
        {"slug": "hom_in_titum_06", "title": "Homiliae in Epistolam ad Titum VI", "col": 695, "pages": [700, 705], "kind": "sections", "cut": True},
        {"slug": "hom_in_philemonem_01", "title": "Homiliae in Epistolam ad Philemonem I", "col": 701, "pages": [705, 712], "kind": "sections", "cut": True},
        {"slug": "hom_in_philemonem_02", "title": "Homiliae in Epistolam ad Philemonem II", "col": 707, "pages": [712, 717], "kind": "sections", "cut": True},
        {"slug": "hom_in_philemonem_03", "title": "Homiliae in Epistolam ad Philemonem III", "col": 713, "pages": [717, 720], "kind": "sections", "cut": True},
        {"slug": "spuria_p720", "title": "Spuria: pieces after the Homilies on Philemon (to p. 743)", "col": 715, "pages": [720, 744], "kind": "sections", "cut": True},
        {"slug": "spuria_p744", "title": "Spuria: In illud: Ignem veni mittere in terram", "col": 739, "pages": [744, 756], "kind": "sections", "cut": True},
        {"slug": "spuria_p757", "title": "Spuria: In resurrectionem D. N. Jesu Christi", "col": 753, "pages": [757, 760], "kind": "sections"},
        {"slug": "spuria_p760", "title": "Spuria: In parabolam de eo qui incidit in latrones", "col": 755, "pages": [760, 761], "kind": "sections", "cut": True},
        {"slug": "spuria_p761", "title": "Spuria: De jejunio", "col": 757, "pages": [761, 764], "kind": "sections", "cut": True},
        {"slug": "spuria_p764", "title": "Spuria: De jejunio, et in Esau, et de poenitentia", "col": 759, "pages": [764, 768], "kind": "sections", "cut": True},
        {"slug": "spuria_p768", "title": "Spuria: In Annuntiationem Deiparae", "col": 763, "pages": [768, 772], "kind": "sections", "cut": True},
        {"slug": "spuria_p773", "title": "Spuria: De eleemosyna", "col": 769, "pages": [773, 783], "kind": "sections"},
    ],
    63: [
        # S. Joannes Chrysostomus XII: Homiliae in Hebr. (pp. 246-369, the Latin version of Mutianus, excluded), Homiliae XI, Eclogae, Liturgia.  Starts from the recognised text (αʹ, Ἀμήν, titles) checked against the numbered titles
        # of the IA text layer; where they disagree one file holds several homilies (see the titles)
        {"slug": "hom_in_hebraeos_argumentum", "title": "Homiliae in Epistolam ad Hebraeos: Argumentum", "col": 9, "pages": [14, 18], "kind": "sections"},
        {"slug": "hom_in_hebraeos_01", "title": "Homiliae in Epistolam ad Hebraeos I", "col": 13, "pages": [18, 27], "kind": "sections", "cut": True},
        {"slug": "hom_in_hebraeos_02", "title": "Homiliae in Epistolam ad Hebraeos II", "col": 21, "pages": [27, 35], "kind": "sections", "cut": True},
        {"slug": "hom_in_hebraeos_03", "title": "Homiliae in Epistolam ad Hebraeos III", "col": 29, "pages": [35, 44], "kind": "sections", "cut": True},
        {"slug": "hom_in_hebraeos_04", "title": "Homiliae in Epistolam ad Hebraeos IV", "col": 39, "pages": [44, 52], "kind": "sections", "cut": True},
        {"slug": "hom_in_hebraeos_05", "title": "Homiliae in Epistolam ad Hebraeos V", "col": 47, "pages": [52, 60], "kind": "sections", "cut": True},
        {"slug": "hom_in_hebraeos_06", "title": "Homiliae in Epistolam ad Hebraeos VI", "col": 55, "pages": [60, 67], "kind": "sections", "cut": True},
        {"slug": "hom_in_hebraeos_07", "title": "Homiliae in Epistolam ad Hebraeos VII", "col": 61, "pages": [67, 75], "kind": "sections", "cut": True},
        {"slug": "hom_in_hebraeos_08", "title": "Homiliae in Epistolam ad Hebraeos VIII", "col": 69, "pages": [75, 83], "kind": "sections", "cut": True},
        {"slug": "hom_in_hebraeos_09_18", "title": "Homiliae in Epistolam ad Hebraeos IX-XVIII (the starts in between were not recognised; one file)", "col": 77, "pages": [83, 149], "kind": "sections", "cut": True},
        {"slug": "hom_in_hebraeos_19", "title": "Homiliae in Epistolam ad Hebraeos XIX", "col": 143, "pages": [149, 150], "kind": "sections", "cut": True},
        {"slug": "hom_in_hebraeos_20", "title": "Homiliae in Epistolam ad Hebraeos XX", "col": 147, "pages": [153, 157], "kind": "sections"},
        {"slug": "hom_in_hebraeos_21_24", "title": "Homiliae in Epistolam ad Hebraeos XXI-XXIV (the starts in between were not recognised; one file)", "col": 151, "pages": [157, 169], "kind": "sections", "cut": True},
        {"slug": "hom_in_hebraeos_25_26", "title": "Homiliae in Epistolam ad Hebraeos XXV-XXVI (the starts in between were not recognised; one file)", "col": 163, "pages": [169, 193], "kind": "sections", "cut": True},
        {"slug": "hom_in_hebraeos_27", "title": "Homiliae in Epistolam ad Hebraeos XXVII", "col": 189, "pages": [194, 201], "kind": "sections"},
        {"slug": "hom_in_hebraeos_28", "title": "Homiliae in Epistolam ad Hebraeos XXVIII", "col": 195, "pages": [201, 213], "kind": "sections", "cut": True},
        {"slug": "hom_in_hebraeos_29", "title": "Homiliae in Epistolam ad Hebraeos XXIX", "col": 207, "pages": [213, 217], "kind": "sections", "cut": True},
        {"slug": "hom_in_hebraeos_30", "title": "Homiliae in Epistolam ad Hebraeos XXX", "col": 211, "pages": [217, 221], "kind": "sections", "cut": True},
        {"slug": "hom_in_hebraeos_31", "title": "Homiliae in Epistolam ad Hebraeos XXXI", "col": 217, "pages": [222, 229], "kind": "sections"},
        {"slug": "hom_in_hebraeos_32", "title": "Homiliae in Epistolam ad Hebraeos XXXII", "col": 223, "pages": [229, 233], "kind": "sections", "cut": True},
        {"slug": "hom_in_hebraeos_33", "title": "Homiliae in Epistolam ad Hebraeos XXXIII", "col": 229, "pages": [234, 241], "kind": "sections"},
        {"slug": "hom_in_hebraeos_34", "title": "Homiliae in Epistolam ad Hebraeos XXXIV", "col": 235, "pages": [241, 370], "kind": "sections", "cut": True},
        {"slug": "homiliae_xi_01", "title": "Homiliae XI nunc primum editae I", "col": 0, "pages": [370, 377], "kind": "sections", "cut": True},
        {"slug": "homiliae_xi_02", "title": "Homiliae XI nunc primum editae II", "col": 0, "pages": [377, 383], "kind": "sections", "cut": True},
        {"slug": "homiliae_xi_03_04", "title": "Homiliae XI nunc primum editae III-IV (the starts in between were not recognised; one file)", "col": 0, "pages": [384, 395], "kind": "sections"},
        {"slug": "homiliae_xi_05", "title": "Homiliae XI nunc primum editae V", "col": 0, "pages": [396, 400], "kind": "sections"},
        {"slug": "homiliae_xi_06", "title": "Homiliae XI nunc primum editae VI", "col": 0, "pages": [403, 403], "kind": "sections"},
        {"slug": "homiliae_xi_07", "title": "Homiliae XI nunc primum editae VII", "col": 0, "pages": [404, 411], "kind": "sections"},
        {"slug": "homiliae_xi_08_11", "title": "Homiliae XI nunc primum editae VIII-XI (the starts in between were not recognised; one file)", "col": 0, "pages": [411, 455], "kind": "sections", "cut": True},
        {"slug": "other_p455", "title": "Opera: In illud: In principio erat Verbum, and following pieces", "col": 0, "pages": [455, 460], "kind": "sections", "cut": True},
        {"slug": "other_p463", "title": "Opera: Eclogae ex diversis homiliis (one file)", "col": 0, "pages": [460, 811], "kind": "sections", "cut": True, "start": "αʹ. Οἶμαι πάντας ὑμᾶς ἐπίστασθαι σαφῶς, ὅτι π"},
        {"slug": "other_p811", "title": "Opera: Liturgia S. Joannis Chrysostomi (with the pieces up to p. 847)", "col": 0, "pages": [811, 848], "kind": "sections", "cut": True},
        {"slug": "other_p848", "title": "Opera: De patientia et de consummatione huius saeculi", "col": 0, "pages": [848, 852], "kind": "sections", "cut": True},
    ],
    64: [
        # S. Joannes Chrysostomus XIII: supplementary homilies, testimonia, appendix homilies, fragments on the OT, Meletius De natura hominis.  Starts from the recognised text (αʹ, Ἀμήν, titles) checked against the numbered titles
        # of the IA text layer; where they disagree one file holds several homilies (see the titles)
        {"slug": "homiliae_supplementariae_01", "title": "Homiliae supplementariae I: De poenitentia", "col": 0, "pages": [11, 15], "kind": "sections"},
        {"slug": "homiliae_supplementariae_02_03", "title": "Homiliae supplementariae II-III (De iis qui in jejunio temperantes sunt, ...; one file)", "col": 0, "pages": [15, 18], "kind": "sections", "cut": True},
        {"slug": "homiliae_supplementariae_04_06", "title": "Homiliae supplementariae IV-VI (Quod grave sit Dei benignitate abuti, ...; one file)", "col": 0, "pages": [18, 22], "kind": "sections", "cut": True},
        {"slug": "homiliae_supplementariae_07_08", "title": "Homiliae supplementariae VII-VIII (In illud: Simile est regnum caelorum, ...; one file)", "col": 0, "pages": [22, 34], "kind": "sections", "cut": True},
        {"slug": "homiliae_supplementariae_09", "title": "Homiliae supplementariae IX: In illud: Hic est Filius meus dilectus", "col": 0, "pages": [34, 38], "kind": "sections", "cut": True},
        {"slug": "homiliae_supplementariae_10", "title": "Homiliae supplementariae X: In dictum evangelicum", "col": 0, "pages": [38, 47], "kind": "sections", "cut": True},
        {"slug": "homilia_supplementaria_47", "title": "Homilia (Τοῦ ἐν ἁγίοις πατρὸς ἡμῶν Ἰωάννου …)", "col": 0, "pages": [47, 51], "kind": "sections", "cut": True},
        {"slug": "testimonia_veterum", "title": "Testimonia veterum de S. Joanne Chrysostomo (mostly Latin; Greek pages only)", "col": 0, "pages": [71, 111], "kind": "sections"},
        {"slug": "appendix_homilia_01", "title": "Appendix homiliarum I", "col": 0, "pages": [250, 253], "kind": "sections"},
        {"slug": "appendix_homilia_02", "title": "Appendix homiliarum II", "col": 0, "pages": [253, 258], "kind": "sections", "cut": True},
        {"slug": "appendix_homilia_03", "title": "Appendix homiliarum III", "col": 0, "pages": [258, 267], "kind": "sections", "cut": True},
        {"slug": "appendix_homilia_04", "title": "Appendix homiliarum IV", "col": 0, "pages": [267, 271], "kind": "sections", "cut": True},
        {"slug": "appendix_homilia_05", "title": "Appendix homiliarum V", "col": 0, "pages": [272, 275], "kind": "sections"},
        {"slug": "appendix_homilia_06", "title": "Appendix homiliarum VI", "col": 0, "pages": [276, 278], "kind": "sections"},
        {"slug": "appendix_homilia_07", "title": "Appendix homiliarum VII", "col": 0, "pages": [278, 281], "kind": "sections", "cut": True},
        {"slug": "appendix_homilia_08", "title": "Appendix homiliarum VIII", "col": 0, "pages": [282, 285], "kind": "sections"},
        {"slug": "appendix_homilia_09", "title": "Appendix homiliarum IX (and the following piece)", "col": 0, "pages": [285, 296], "kind": "sections", "cut": True},
        {"slug": "fragmenta_in_vetus_testamentum", "title": "Fragmenta (eclogae) in libros Veteris Testamenti: Job, Proverbia, Jeremias, etc. (one file)", "col": 0, "pages": [296, 574], "kind": "sections", "cut": True},
        {"slug": "precationes", "title": "Precationes (Εὐχαί)", "col": 0, "pages": [574, 580], "kind": "sections", "cut": True},
        {"slug": "meletius_de_natura_hominis", "title": "De natura hominis (Meletius monachus; printed in this volume)", "col": 0, "pages": [580, 700], "kind": "sections", "cut": True},
    ],
    67: [
        # Socrates Scholasticus and Sozomenus, Historiae ecclesiasticae (ed. Valesius).  Main scan IA
        # patrologiaecurs110migngoog (a Google copy outside the gr_vol series); Greek and Latin in parallel columns
        # with Valesius' notes below (left out as footnotes)
        {"slug": "socrates_he_1", "title": "Socrates Scholasticus, Historia ecclesiastica I", "col": 29, "pages": [20, 91], "kind": "sections"},
        {"slug": "socrates_he_2", "title": "Socrates Scholasticus, Historia ecclesiastica II", "col": 0, "pages": [92, 185], "kind": "sections"},
        {"slug": "socrates_he_3", "title": "Socrates Scholasticus, Historia ecclesiastica III", "col": 0, "pages": [185, 230], "kind": "sections", "cut": True},
        {"slug": "socrates_he_4", "title": "Socrates Scholasticus, Historia ecclesiastica IV", "col": 0, "pages": [230, 283], "kind": "sections", "cut": True},
        {"slug": "socrates_he_5", "title": "Socrates Scholasticus, Historia ecclesiastica V", "col": 0, "pages": [283, 329], "kind": "sections", "cut": True},
        {"slug": "socrates_he_6", "title": "Socrates Scholasticus, Historia ecclesiastica VI", "col": 0, "pages": [329, 367], "kind": "sections", "cut": True},
        {"slug": "socrates_he_7", "title": "Socrates Scholasticus, Historia ecclesiastica VII", "col": 0, "pages": [367, 420], "kind": "sections", "cut": True},
        {"slug": "sozomenus_dedicatio", "title": "Sozomenus, Historia ecclesiastica: dedication to Theodosius II", "col": 0, "pages": [421, 425], "kind": "sections"},
        {"slug": "sozomenus_he_1", "title": "Sozomenus, Historia ecclesiastica I", "col": 0, "pages": [426, 466], "kind": "sections"},
        {"slug": "sozomenus_he_2", "title": "Sozomenus, Historia ecclesiastica II", "col": 0, "pages": [466, 519], "kind": "sections", "cut": True},
        {"slug": "sozomenus_he_3", "title": "Sozomenus, Historia ecclesiastica III", "col": 0, "pages": [520, 553], "kind": "sections"},
        {"slug": "sozomenus_he_4", "title": "Sozomenus, Historia ecclesiastica IV", "col": 0, "pages": [554, 601], "kind": "sections"},
        {"slug": "sozomenus_he_5", "title": "Sozomenus, Historia ecclesiastica V", "col": 0, "pages": [601, 636], "kind": "sections", "cut": True},
        {"slug": "sozomenus_he_6", "title": "Sozomenus, Historia ecclesiastica VI", "col": 0, "pages": [637, 688], "kind": "sections"},
        {"slug": "sozomenus_he_7", "title": "Sozomenus, Historia ecclesiastica VII", "col": 0, "pages": [689, 733], "kind": "sections"},
        {"slug": "sozomenus_he_8", "title": "Sozomenus, Historia ecclesiastica VIII", "col": 0, "pages": [733, 774], "kind": "sections", "cut": True},
        {"slug": "sozomenus_he_9", "title": "Sozomenus, Historia ecclesiastica IX", "col": 0, "pages": [775, 793], "kind": "sections"},
    ],
    68: [
        # S. Cyrillus Alexandrinus I: De adoratione et cultu in spiritu et veritate.  Book starts from the running heads of the IA text
        # layer (the book titles were not recognised; a start may lie a few lines before the page named)
        {"slug": "de_adoratione_01", "title": "De adoratione et cultu in spiritu et veritate I", "col": 0, "pages": [73, 114], "kind": "sections"},
        {"slug": "de_adoratione_02", "title": "De adoratione et cultu in spiritu et veritate II", "col": 0, "pages": [115, 140], "kind": "sections"},
        {"slug": "de_adoratione_03", "title": "De adoratione et cultu in spiritu et veritate III", "col": 0, "pages": [141, 162], "kind": "sections"},
        {"slug": "de_adoratione_04", "title": "De adoratione et cultu in spiritu et veritate IV", "col": 0, "pages": [162, 191], "kind": "sections", "cut": True},
        {"slug": "de_adoratione_05", "title": "De adoratione et cultu in spiritu et veritate V", "col": 0, "pages": [191, 215], "kind": "sections", "cut": True},
        {"slug": "de_adoratione_06", "title": "De adoratione et cultu in spiritu et veritate VI", "col": 0, "pages": [215, 252], "kind": "sections", "cut": True},
        {"slug": "de_adoratione_07", "title": "De adoratione et cultu in spiritu et veritate VII", "col": 0, "pages": [253, 280], "kind": "sections"},
        {"slug": "de_adoratione_08", "title": "De adoratione et cultu in spiritu et veritate VIII", "col": 0, "pages": [280, 309], "kind": "sections", "cut": True},
        {"slug": "de_adoratione_09", "title": "De adoratione et cultu in spiritu et veritate IX", "col": 0, "pages": [309, 340], "kind": "sections", "cut": True, "start": "Περὶ τῆς ἁγίας σκηνῆς, ὅτι τύπος ἦν τῆς ἐν"},
        {"slug": "de_adoratione_10", "title": "De adoratione et cultu in spiritu et veritate X", "col": 0, "pages": [340, 380], "kind": "sections", "cut": True},
        {"slug": "de_adoratione_11", "title": "De adoratione et cultu in spiritu et veritate XI", "col": 0, "pages": [380, 408], "kind": "sections", "cut": True},
        {"slug": "de_adoratione_12", "title": "De adoratione et cultu in spiritu et veritate XII", "col": 0, "pages": [408, 439], "kind": "sections", "cut": True},
        {"slug": "de_adoratione_13", "title": "De adoratione et cultu in spiritu et veritate XIII", "col": 0, "pages": [439, 464], "kind": "sections", "cut": True},
        {"slug": "de_adoratione_14", "title": "De adoratione et cultu in spiritu et veritate XIV", "col": 0, "pages": [464, 495], "kind": "sections", "cut": True},
        {"slug": "de_adoratione_15", "title": "De adoratione et cultu in spiritu et veritate XV", "col": 0, "pages": [495, 526], "kind": "sections", "cut": True},
        {"slug": "de_adoratione_16", "title": "De adoratione et cultu in spiritu et veritate XVI", "col": 0, "pages": [526, 552], "kind": "sections", "cut": True},
        {"slug": "de_adoratione_17", "title": "De adoratione et cultu in spiritu et veritate XVII", "col": 0, "pages": [552, 584], "kind": "sections", "cut": True},
    ],
    69: [
        # S. Cyrillus Alexandrinus II: Glaphyra in Pentateuchum, In Regum libros, Explanatio in Psalmos.  Starts from the running
        # heads of the IA text layer
        {"slug": "glaphyra_in_genesim_1", "title": "Glaphyra in Genesim I", "col": 9, "pages": [9, 29], "kind": "sections"},
        {"slug": "glaphyra_in_genesim_2", "title": "Glaphyra in Genesim II", "col": 0, "pages": [29, 59], "kind": "sections", "cut": True, "start": "Πποὶ τοῦ Νῶς καὶ τῆς κισωτοῦ."},
        {"slug": "glaphyra_in_genesim_3", "title": "Glaphyra in Genesim III", "col": 0, "pages": [60, 93], "kind": "sections"},
        {"slug": "glaphyra_in_genesim_4", "title": "Glaphyra in Genesim IV", "col": 0, "pages": [93, 117], "kind": "sections", "cut": True},
        {"slug": "glaphyra_in_genesim_5", "title": "Glaphyra in Genesim V", "col": 0, "pages": [117, 146], "kind": "sections", "cut": True},
        {"slug": "glaphyra_in_genesim_6", "title": "Glaphyra in Genesim VI", "col": 0, "pages": [146, 172], "kind": "sections", "cut": True, "start": "Περὶ τοῦ Ἰωσήφ."},
        {"slug": "glaphyra_in_genesim_7", "title": "Glaphyra in Genesim VII", "col": 0, "pages": [172, 195], "kind": "sections", "cut": True, "start": "Περὶ τῆς εὐλογίας τῶν «θʹ πατριαοχων."},
        {"slug": "glaphyra_in_exodum_1", "title": "Glaphyra in Exodum I", "col": 0, "pages": [195, 211], "kind": "sections", "cut": True},
        {"slug": "glaphyra_in_exodum_2", "title": "Glaphyra in Exodum II", "col": 0, "pages": [211, 245], "kind": "sections", "cut": True, "start": "Περὶ τῆς θυσίας τοῦ ἀμνοῦ."},
        {"slug": "glaphyra_in_exodum_3", "title": "Glaphyra in Exodum III", "col": 0, "pages": [245, 271], "kind": "sections", "cut": True, "start": "Περὶ τῆς παταχθείσης πέτρας."},
        {"slug": "glaphyra_in_leviticum", "title": "Glaphyra in Leviticum", "col": 0, "pages": [272, 297], "kind": "sections"},
        {"slug": "glaphyra_in_numeros", "title": "Glaphyra in Numeros", "col": 0, "pages": [297, 323], "kind": "sections", "cut": True, "start": "παρὶ Χροιστοῦ καὶ τῆς Ἰουδείων Συναγωγῆς."},
        {"slug": "glaphyra_in_deuteronomium", "title": "Glaphyra in Deuteronomium", "col": 0, "pages": [324, 341], "kind": "sections"},
        {"slug": "in_regum_libros", "title": "Fragmenta in libros Regnorum", "col": 0, "pages": [342, 351], "kind": "sections"},
        {"slug": "explanatio_in_psalmos", "title": "Explanatio in Psalmos (with the pieces printed after it)", "col": 0, "pages": [352, 652], "kind": "sections"},
    ],
    70: [
        # S. Cyrillus Alexandrinus III: Commentarius in Isaiam prophetam, books I-V (from the book titles, ΒΙΒΛΙΟΝ ...)
        {"slug": "in_isaiam_1", "title": "Commentarius in Isaiam prophetam I (orationes VI)", "col": 9, "pages": [10, 157], "kind": "sections"},
        {"slug": "in_isaiam_2", "title": "Commentarius in Isaiam prophetam II (tomi V)", "col": 0, "pages": [157, 283], "kind": "sections", "cut": True},
        {"slug": "in_isaiam_3", "title": "Commentarius in Isaiam prophetam III (tomi V)", "col": 0, "pages": [283, 434], "kind": "sections", "cut": True},
        {"slug": "in_isaiam_4", "title": "Commentarius in Isaiam prophetam IV (orationes V)", "col": 0, "pages": [434, 576], "kind": "sections", "cut": True},
        {"slug": "in_isaiam_5", "title": "Commentarius in Isaiam prophetam V (tomi VI)", "col": 0, "pages": [577, 740], "kind": "sections"},
    ],
    71: [
        # S. Cyrillus Alexandrinus IV: Commentarius in XII prophetas minores, Osee - Aggaeus (from the titles ΕΞΗΓΗΣΙΣ ΥΠΟΜΝΗΜΑΤΙΚΗ ΕΙΣ ΤΟΝ ΠΡΟΦΗΤΗΝ ...)
        {"slug": "in_oseam", "title": "Commentarius in Oseam prophetam (with the prooemium to the twelve prophets)", "col": 9, "pages": [12, 187], "kind": "sections"},
        {"slug": "in_joelem", "title": "Commentarius in Joelem prophetam", "col": 0, "pages": [187, 239], "kind": "sections", "cut": True},
        {"slug": "in_amos", "title": "Commentarius in Amos prophetam", "col": 0, "pages": [239, 326], "kind": "sections", "cut": True},
        {"slug": "in_abdiam", "title": "Commentarius in Abdiam prophetam", "col": 0, "pages": [326, 334], "kind": "sections", "cut": True},
        {"slug": "in_jonam", "title": "Commentarius in Jonam prophetam", "col": 0, "pages": [334, 355], "kind": "sections", "cut": True},
        {"slug": "in_michaeam", "title": "Commentarius in Michaeam prophetam", "col": 0, "pages": [355, 423], "kind": "sections", "cut": True},
        {"slug": "in_nahum", "title": "Commentarius in Nahum prophetam", "col": 0, "pages": [423, 457], "kind": "sections", "cut": True},
        {"slug": "in_habacuc", "title": "Commentarius in Habacuc prophetam", "col": 0, "pages": [457, 507], "kind": "sections", "cut": True},
        {"slug": "in_sophoniam", "title": "Commentarius in Sophoniam prophetam", "col": 0, "pages": [507, 566], "kind": "sections", "cut": True},
        {"slug": "in_aggaeum", "title": "Commentarius in Aggaeum prophetam", "col": 0, "pages": [566, 586], "kind": "sections", "cut": True},
    ],
    72: [
        # S. Cyrillus Alexandrinus V: In XII prophetas (end), In Matthaeum, In Lucam
        {"slug": "in_zachariam", "title": "Commentarius in Zachariam prophetam", "col": 9, "pages": [12, 145], "kind": "sections"},
        {"slug": "in_malachiam", "title": "Commentarius in Malachiam prophetam", "col": 0, "pages": [145, 189], "kind": "sections", "cut": True},
        {"slug": "in_matthaeum_fragmenta", "title": "Commentarii in Matthaeum quae supersunt (fragmenta e catenis)", "col": 0, "pages": [190, 243], "kind": "sections"},
        {"slug": "in_lucam", "title": "Explanatio in Lucae Evangelium", "col": 0, "pages": [245, 520], "kind": "sections"},
    ],
    73: [
        # S. Cyrillus Alexandrinus VI: Commentarius in Joannem, books I-VI (from the capita and book titles)
        {"slug": "in_joannem_1", "title": "Commentarius in Joannis Evangelium I (with the prooemium)", "col": 9, "pages": [12, 106], "kind": "sections"},
        {"slug": "in_joannem_2", "title": "Commentarius in Joannis Evangelium II", "col": 0, "pages": [106, 231], "kind": "sections", "cut": True},
        {"slug": "in_joannem_3", "title": "Commentarius in Joannis Evangelium III", "col": 0, "pages": [231, 295], "kind": "sections", "cut": True},
        {"slug": "in_joannem_4", "title": "Commentarius in Joannis Evangelium IV", "col": 0, "pages": [295, 383], "kind": "sections", "cut": True},
        {"slug": "in_joannem_5", "title": "Commentarius in Joannis Evangelium V", "col": 0, "pages": [383, 477], "kind": "sections", "cut": True},
        {"slug": "in_joannem_6", "title": "Commentarius in Joannis Evangelium VI", "col": 0, "pages": [477, 569], "kind": "sections", "cut": True},
    ],
    74: [
        # S. Cyrillus Alexandrinus VII: In Joannem VII-XII, fragments on Acts and the Epistles
        {"slug": "in_joannem_7_8_fragmenta", "title": "Commentarius in Joannis Evangelium VII-VIII (fragmenta)", "col": 9, "pages": [10, 57], "kind": "sections"},
        {"slug": "in_joannem_9", "title": "Commentarius in Joannis Evangelium IX", "col": 0, "pages": [58, 146], "kind": "sections"},
        {"slug": "in_joannem_10", "title": "Commentarius in Joannis Evangelium X", "col": 0, "pages": [146, 228], "kind": "sections", "cut": True},
        {"slug": "in_joannem_11", "title": "Commentarius in Joannis Evangelium XI", "col": 0, "pages": [228, 319], "kind": "sections", "cut": True},
        {"slug": "in_joannem_12", "title": "Commentarius in Joannis Evangelium XII", "col": 0, "pages": [319, 393], "kind": "sections", "cut": True},
        {"slug": "in_acta_fragmenta", "title": "Fragmenta in Acta Apostolorum", "col": 0, "pages": [394, 402], "kind": "sections"},
        {"slug": "in_epistolam_ad_romanos", "title": "Explanatio in Epistolam ad Romanos", "col": 0, "pages": [402, 443], "kind": "sections", "cut": True},
        {"slug": "in_epistolam_1_ad_corinthios", "title": "Explanatio in Epistolam I ad Corinthios", "col": 0, "pages": [443, 475], "kind": "sections", "cut": True},
        {"slug": "in_epistolam_2_ad_corinthios", "title": "Explanatio in Epistolam II ad Corinthios", "col": 0, "pages": [475, 493], "kind": "sections", "cut": True},
        {"slug": "in_epistolam_ad_hebraeos", "title": "Explanatio in Epistolam ad Hebraeos (with other fragments)", "col": 0, "pages": [494, 520], "kind": "sections"},
        {"slug": "in_epistolas_catholicas_fragmenta", "title": "Fragmenta in Epistolas catholicas", "col": 0, "pages": [521, 529], "kind": "sections"},
    ],
    75: [
        # S. Cyrillus Alexandrinus VIII: Thesaurus, De Trinitate dialogi, christological treatises
        {"slug": "thesaurus", "title": "Thesaurus de sancta et consubstantiali Trinitate", "col": 9, "pages": [10, 332], "kind": "sections"},
        {"slug": "de_trinitate_dialogus_1", "title": "De sancta et consubstantiali Trinitate, dialogus I (with the prologue)", "col": 0, "pages": [333, 361], "kind": "sections"},
        {"slug": "de_trinitate_dialogus_2", "title": "De sancta et consubstantiali Trinitate, dialogus II", "col": 0, "pages": [361, 397], "kind": "sections", "cut": True},
        {"slug": "de_trinitate_dialogus_3", "title": "De sancta et consubstantiali Trinitate, dialogus III", "col": 0, "pages": [398, 432], "kind": "sections"},
        {"slug": "de_trinitate_dialogus_4", "title": "De sancta et consubstantiali Trinitate, dialogus IV", "col": 0, "pages": [432, 467], "kind": "sections", "cut": True},
        {"slug": "de_trinitate_dialogus_5", "title": "De sancta et consubstantiali Trinitate, dialogus V", "col": 0, "pages": [467, 503], "kind": "sections", "cut": True},
        {"slug": "de_trinitate_dialogus_6", "title": "De sancta et consubstantiali Trinitate, dialogus VI", "col": 0, "pages": [503, 539], "kind": "sections", "cut": True},
        {"slug": "de_trinitate_dialogus_7", "title": "De sancta et consubstantiali Trinitate, dialogus VII", "col": 0, "pages": [540, 564], "kind": "sections"},
        {"slug": "capita_de_spiritu_sancto", "title": "Capita argumentorum de Spiritu sancto", "col": 0, "pages": [565, 575], "kind": "sections"},
        {"slug": "de_sancta_trinitate", "title": "De sancta et vivifica Trinitate", "col": 0, "pages": [576, 593], "kind": "sections"},
        {"slug": "de_incarnatione_unigeniti", "title": "De incarnatione Unigeniti", "col": 0, "pages": [593, 621], "kind": "sections", "cut": True},
        {"slug": "quod_unus_sit_christus", "title": "Quod unus sit Christus", "col": 0, "pages": [621, 675], "kind": "sections", "cut": True},
        {"slug": "scholia_de_incarnatione", "title": "Scholia de incarnatione Unigeniti", "col": 0, "pages": [679, 700], "kind": "sections"},
        {"slug": "de_incarnatione_verbi", "title": "De incarnatione Verbi Dei", "col": 0, "pages": [701, 704], "kind": "sections"},
        {"slug": "de_incarnatione_domini", "title": "De incarnatione Domini", "col": 0, "pages": [704, 735], "kind": "sections", "cut": True},
    ],
    76: [
        # S. Cyrillus Alexandrinus IX: Adversus Nestorium, the Twelve Chapters, Contra Julianum, De recta fide
        {"slug": "adversus_nestorium_1", "title": "Adversus Nestorii blasphemias, tomus I", "col": 9, "pages": [10, 38], "kind": "sections"},
        {"slug": "adversus_nestorium_2", "title": "Adversus Nestorii blasphemias, tomus II", "col": 0, "pages": [38, 67], "kind": "sections", "cut": True},
        {"slug": "adversus_nestorium_3", "title": "Adversus Nestorii blasphemias, tomus III", "col": 0, "pages": [67, 95], "kind": "sections", "cut": True},
        {"slug": "adversus_nestorium_4", "title": "Adversus Nestorii blasphemias, tomus IV", "col": 0, "pages": [95, 117], "kind": "sections", "cut": True},
        {"slug": "adversus_nestorium_5", "title": "Adversus Nestorii blasphemias, tomus V", "col": 0, "pages": [117, 139], "kind": "sections", "cut": True},
        {"slug": "dialogus_cum_nestorio", "title": "Dialogus cum Nestorio quod sancta Virgo Deipara sit", "col": 0, "pages": [140, 143], "kind": "sections"},
        {"slug": "adversus_nolentes_confiteri_deiparam", "title": "Adversus nolentes confiteri sanctam Virginem esse Deiparam", "col": 0, "pages": [143, 161], "kind": "sections", "cut": True},
        {"slug": "explicatio_duodecim_capitum", "title": "Explicatio duodecim capitum", "col": 0, "pages": [162, 173], "kind": "sections"},
        {"slug": "apologeticus_contra_orientales", "title": "Apologeticus pro duodecim capitibus contra Orientales", "col": 0, "pages": [173, 208], "kind": "sections", "cut": True},
        {"slug": "epistola_ad_euoptium", "title": "Epistola ad Euoptium adversus impugnationem duodecim capitum a Theodoreto editam", "col": 0, "pages": [208, 243], "kind": "sections", "cut": True},
        {"slug": "apologeticus_ad_theodosium", "title": "Apologeticus ad imperatorem Theodosium", "col": 0, "pages": [244, 263], "kind": "sections"},
        {"slug": "contra_julianum_1", "title": "Pro sancta Christianorum religione adversus libros Juliani I (with the dedication to Theodosius)", "col": 0, "pages": [271, 298], "kind": "sections", "cut": True},
        {"slug": "contra_julianum_2", "title": "Adversus Julianum II", "col": 0, "pages": [298, 326], "kind": "sections", "cut": True},
        {"slug": "contra_julianum_3", "title": "Adversus Julianum III", "col": 0, "pages": [326, 357], "kind": "sections", "cut": True},
        {"slug": "contra_julianum_4", "title": "Adversus Julianum IV", "col": 0, "pages": [357, 385], "kind": "sections", "cut": True},
        {"slug": "contra_julianum_5", "title": "Adversus Julianum V", "col": 0, "pages": [385, 409], "kind": "sections", "cut": True},
        {"slug": "contra_julianum_6", "title": "Adversus Julianum VI", "col": 0, "pages": [409, 435], "kind": "sections", "cut": True},
        {"slug": "contra_julianum_7", "title": "Adversus Julianum VII", "col": 0, "pages": [435, 462], "kind": "sections", "cut": True},
        {"slug": "contra_julianum_8", "title": "Adversus Julianum VIII", "col": 0, "pages": [462, 501], "kind": "sections", "cut": True},
        {"slug": "contra_julianum_9", "title": "Adversus Julianum IX", "col": 0, "pages": [501, 530], "kind": "sections", "cut": True},
        {"slug": "contra_julianum_10", "title": "Adversus Julianum X", "col": 0, "pages": [530, 558], "kind": "sections", "cut": True},
        {"slug": "contra_julianum_fragmenta", "title": "Fragmenta ex reliquis libris contra Julianum", "col": 0, "pages": [558, 561], "kind": "sections", "cut": True},
        {"slug": "adversus_anthropomorphitas", "title": "Adversus Anthropomorphitas (with the epistola ad Calosyrium)", "col": 0, "pages": [562, 595], "kind": "sections"},
        {"slug": "de_recta_fide_ad_theodosium", "title": "De recta fide ad imperatorem Theodosium", "col": 0, "pages": [596, 629], "kind": "sections"},
        {"slug": "de_recta_fide_ad_reginas_1", "title": "De recta fide ad reginas, oratio I", "col": 0, "pages": [630, 709], "kind": "sections"},
        {"slug": "de_recta_fide_ad_reginas_2", "title": "De recta fide ad reginas, oratio II", "col": 0, "pages": [709, 771], "kind": "sections", "cut": True},
        {"slug": "fragmenta_dogmatica", "title": "Fragmenta ex operibus dogmaticis deperditis", "col": 0, "pages": [772, 778], "kind": "sections"},
    ],
    77: [
        # S. Cyrillus Alexandrinus X and his contemporaries (by section; letters and homilies not yet split one by one)
        {"slug": "epistolae", "title": "S. Cyrillus Alexandrinus, Epistolae", "col": 9, "pages": [8, 192], "kind": "sections"},
        {"slug": "homiliae_paschales", "title": "S. Cyrillus Alexandrinus, Homiliae paschales I-XXX", "col": 0, "pages": [204, 489], "kind": "sections"},
        {"slug": "homiliae_diversae", "title": "S. Cyrillus Alexandrinus, Homiliae diversae", "col": 0, "pages": [489, 556], "kind": "sections", "cut": True},
        {"slug": "dubia_de_trinitate", "title": "S. Cyrillus Alexandrinus (dubia), De Trinitate", "col": 0, "pages": [557, 585], "kind": "sections"},
        {"slug": "collectanea", "title": "S. Cyrillus et alii, Collectanea", "col": 0, "pages": [585, 643], "kind": "sections", "cut": True},
        {"slug": "theodotus_expositio_symboli", "title": "Theodotus Ancyranus, Expositio symboli Nicaeni", "col": 0, "pages": [652, 668], "kind": "sections"},
        {"slug": "theodotus_homiliae", "title": "Theodotus Ancyranus, Homiliae", "col": 0, "pages": [668, 702], "kind": "sections", "cut": True},
        {"slug": "paulus_emesenus_homiliae", "title": "Paulus Emesenus, Homiliae", "col": 0, "pages": [703, 10767], "kind": "sections"},
        {"slug": "acacius_berrhoeensis_epistola", "title": "Acacius Berrhoeensis, Epistola", "col": 0, "pages": [711, 711], "kind": "sections"},
        {"slug": "joannes_antiochenus_epistolae", "title": "Joannes Antiochenus, Epistolae", "col": 0, "pages": [712, 718], "kind": "sections"},
        {"slug": "memnon_epistola", "title": "Memnon Ephesinus, Epistola ad clerum Constantinopolitanum", "col": 0, "pages": [719, 720], "kind": "sections"},
        {"slug": "acacius_melitenus_homilia", "title": "Acacius Melitenus, Homilia Ephesi habita", "col": 0, "pages": [721, 723], "kind": "sections"},
        {"slug": "firmus_caesariensis_epistolae", "title": "Firmus Caesariensis, Epistolae", "col": 0, "pages": [728, 744], "kind": "sections"},
    ],
    94: [
        {"slug": "vita_joannis", "title": "Vita Joannis Damasceni (auctore Joanne Hierosolymitano)",
         "pages": [215, 256], "kind": "sections"},
        {"slug": "testimonia_veterum", "title": "Testimonia selecta veterum de S. Joanne Damasceno et eius scriptis",
         "pages": [257, 261], "kind": "sections"},
        # Fons scientiae (Pege gnoseos): Migne prints its three parts as separate works;
        # the dedication to Cosmas of Maiuma (p. 266) opens part I
        {"slug": "fons_scientiae_1_dialectica",
         "title": "Fons scientiae (Pege gnoseos), pars I: Dialectica (Capita philosophica)",
         "pages": [264, 355], "kind": "chapters"},
        {"slug": "fons_scientiae_2_de_haeresibus", "title": "Fons scientiae (Pege gnoseos), pars II: De haeresibus",
         "pages": [356, 407], "kind": "numbered"},
        {"slug": "fons_scientiae_3_expositio_fidei",
         "title": "Fons scientiae (Pege gnoseos), pars III: Expositio fidei (Ekdosis akribes tes orthodoxou pisteos)",
         "pages": [412, 633], "kind": "books"},
        {"slug": "orationes_de_imaginibus", "title": "Orationes de imaginibus I-III",
         "pages": [634, 739], "kind": "orations", "run_key": "ORATIO"},
        {"slug": "de_recta_sententia", "title": "De recta sententia", "pages": [740, 745], "kind": "sections"},
        {"slug": "contra_jacobitas", "title": "Contra Jacobitas", "pages": [746, 780], "kind": "numbered"},
        {"slug": "contra_manichaeos", "title": "Dialogus contra Manichaeos", "pages": [781, 823],
         "kind": "numbered_dialogue", "speakers": {"ΜΑΝ.": r"Μ[ΑΛ][ΝΒΕ]|ΚΑΝ|ΜΝ", "ΟΡΘ.": r"ΟΡ?Θ|Ο[ΕΞ]Θ|ΟΘΟΟΖ|ΟΕ"}},
        {"slug": "disputatio_saraceni", "title": "Disputatio Christiani et Saraceni", "pages": [824, 831],
         "kind": "dialogue", "speakers": {}},
        {"slug": "de_draconibus", "title": "De draconibus et strygibus", "pages": [832, 834], "kind": "sections"},
    ],
    95: [
        # "col": first Migne column (table of contents, checked on the page images)
        # "cut": the work starts under its title in the middle of the page (the text above
        # belongs to the previous work or is a Latin preface); a page shared with the next
        # work is split at the same title
        {"slug": "de_sancta_trinitate", "title": "De sancta Trinitate", "col": 9, "pages": [10, 14], "kind": "sections"},
        {"slug": "de_hymno_trisagio", "title": "Epistola de hymno Trisagio (ad Jordanem archimandritam)",
         "pages": [16, 36], "kind": "sections"},
        {"slug": "de_sacris_jejuniis", "title": "De sacris jejuniis", "col": 63, "pages": [37, 44], "kind": "sections",
         "cut": True},
        {"slug": "de_octo_spiritibus_nequitiae", "title": "De octo spiritibus nequitiae", "col": 79, "pages": [45, 47],
         "kind": "sections"},
        {"slug": "de_virtutibus_et_vitiis", "title": "De virtutibus et vitiis", "pages": [48, 54],
         "kind": "sections"},
        {"slug": "institutio_elementaris", "title": "Institutio elementaris ad dogmata", "col": 99, "pages": [55, 61],
         "kind": "chapters"},
        {"slug": "contra_acephalos", "title": "De natura composita contra Acephalos", "col": 111, "pages": [61, 68],
         "kind": "sections", "cut": True},
        {"slug": "de_duabus_voluntatibus", "title": "De duabus in Christo voluntatibus", "col": 127, "pages": [69, 98],
         "kind": "chapters", "cut": True},
        {"slug": "contra_nestorianos", "title": "Dissertatio adversus Nestorianorum haeresim", "col": 187, "pages": [99, 123],
         "kind": "numbered"},
        {"slug": "fragmenta", "title": "Fragmenta (e codice S. Hilarii)", "col": 226, "pages": [124, 130], "kind": "sections"},
        {"slug": "epistola_quid_est_homo", "title": "Epistola de hoc: Quid est homo?", "col": 243, "pages": [133, 134],
         "kind": "sections"},
        {"slug": "de_his_qui_in_fide_dormierunt", "title": "Oratio de his qui in fide dormierunt",
         "col": 250, "pages": [135, 152], "kind": "sections"},
        {"slug": "epistola_de_confessione", "title": "Epistola de confessione", "col": 283, "pages": [155, 164],
         "kind": "sections"},
        {"slug": "adversus_constantinum_cabalinum", "title": "De sacris imaginibus adversus Constantinum Cabalinum",
         "col": 310, "pages": [168, 185], "kind": "sections"},
        {"slug": "epistola_ad_theophilum", "title": "Epistola ad Theophilum imperatorem de sacris imaginibus",
         "col": 346, "pages": [186, 206], "kind": "sections"},
        {"slug": "de_azymis", "title": "De azymis", "col": 387, "pages": [207, 211], "kind": "sections"},
        {"slug": "de_corpore_et_sanguine", "title": "De corpore et sanguine Christi (ad Zachariam)",
         "col": 402, "pages": [214, 219], "kind": "sections", "cut": True},
        {"slug": "fragmenta_dogmatica", "title": "Fragmenta dogmatica", "pages": [220, 221], "kind": "sections"},
        # Expositio in Epistolas Pauli (cols. 441-1034), one work per epistle
        {"slug": "in_romanos", "title": "Expositio in Epistolam ad Romanos", "col": 441, "pages": [236, 302],
         "kind": "chapters", "cut": True},
        {"slug": "in_1_corinthios", "title": "Expositio in Epistolam I ad Corinthios", "pages": [302, 372],
         "kind": "chapters", "cut": True},
        {"slug": "in_2_corinthios", "title": "Expositio in Epistolam II ad Corinthios", "pages": [372, 407],
         "kind": "chapters", "cut": True},
        {"slug": "in_galatas", "title": "Expositio in Epistolam ad Galatas", "pages": [407, 430],
         "kind": "chapters", "cut": True},
        {"slug": "in_ephesios", "title": "Expositio in Epistolam ad Ephesios", "pages": [430, 447],
         "kind": "chapters", "cut": True},
        {"slug": "in_philippenses", "title": "Expositio in Epistolam ad Philippenses", "pages": [447, 461],
         "kind": "chapters", "cut": True},
        {"slug": "in_colossenses", "title": "Expositio in Epistolam ad Colossenses", "pages": [461, 471],
         "kind": "chapters", "cut": True},
        {"slug": "in_thessalonicenses", "title": "Expositio in Epistolas I-II ad Thessalonicenses",
         "pages": [472, 484], "kind": "chapters"},
        {"slug": "in_hebraeos", "title": "Expositio in Epistolam ad Hebraeos", "pages": [484, 513],
         "kind": "chapters", "cut": True},
        {"slug": "in_timotheum_titum_philemonem", "title": "Expositio in Epistolas I-II ad Timotheum, ad Titum, ad Philemonem",
         "pages": [513, 531], "kind": "chapters", "cut": True},
        {"slug": "sacra_parallela", "title": "Sacra Parallela (pars prima, PG 95)", "pages": [534, 825],
         "kind": "sections", "cut": True},
    ],
    96: [
        # "col": first Migne column (table of contents, PDF p. 8; page = (col + 9) / 2 in this scan)
        {"slug": "sacra_parallela_continuatio", "title": "Sacra Parallela (continuatio)", "col": 9,
         "pages": [9, 238], "kind": "sections"},
        {"slug": "parallela_rupefucaldina", "title": "Excerpta ex Parallelis Rupefucaldinis", "col": 467,
         "pages": [238, 277], "kind": "sections", "cut": True},
        {"slug": "homiliae", "title": "Homiliae", "col": 545, "pages": [277, 412], "kind": "sections", "cut": True},
        {"slug": "precationes", "title": "Precationes tres", "col": 815, "pages": [412, 413], "kind": "sections",
         "cut": True},
        {"slug": "carmina", "title": "Carmina et cantica", "col": 818, "pages": [413, 432], "kind": "sections",
         "cut": True},
        # from here: supplement of the Patrologia editor (not in Lequien's edition)
        {"slug": "vita_barlaam_et_joasaph", "title": "Vita Barlaam et Joasaph", "col": 859, "pages": [434, 629],
         "kind": "sections"},
        {"slug": "passio_artemii", "title": "S. Artemii Passio", "col": 1249, "pages": [629, 664],
         "kind": "sections", "cut": True},
        {"slug": "disputatio_cum_manichaeo", "title": "Joannis Orthodoxi Disputatio cum Manichaeo", "col": 1319,
         "pages": [664, 672], "kind": "dialogue", "cut": True,
         "speakers": {"ΜΑΝ.": r"Μ[ΑΛ][ΝΒΕ]|ΚΑΝ|ΜΝ", "ΟΡΘ.": r"ΟΡ?Θ|Ο[ΕΞ]Θ|ΟΘΟΟΖ|ΟΕ"}},
        {"slug": "disputatio_saraceni", "title": "Disputatio Saraceni cum Christiano", "col": 1335,
         "pages": [672, 678], "kind": "dialogue", "speakers": {}, "cut": True},
        {"slug": "adversus_iconoclastas", "title": "Liber adversus Iconoclastas", "col": 1347, "pages": [678, 685],
         "kind": "sections", "cut": True},
        {"slug": "hymni", "title": "Hymni", "col": 1363, "pages": [686, 708], "kind": "sections"},
        {"slug": "fragmenta_in_matthaeum", "title": "Fragmenta in Matthaeum", "col": 1407, "pages": [708, 712],
         "kind": "sections", "cut": True},
        {"slug": "joannes_cp_ad_constantinum", "title": "Joannes CP. patriarcha: Epistola ad Constantinum papam",
         "col": 1415, "pages": [712, 722], "kind": "sections", "cut": True},
        {"slug": "joannes_nicaenus_de_nativitate", "title": "Joannes Nicaenus: De Nativitate Domini sermo",
         "col": 1435, "pages": [722, 729], "kind": "sections", "cut": True},
        {"slug": "joannes_euboeensis_in_conceptionem", "title": "Joannes Euboeensis: Sermo in Conceptionem Deiparae",
         "col": 1459, "pages": [734, 754], "kind": "sections"},
        {"slug": "joannes_euboeensis_in_innocentes", "title": "Joannes Euboeensis: Sermo in SS. Innocentes",
         "col": 1501, "pages": [755, 757], "kind": "sections"},
    ],
}


# Corrections of the main scan read from the running heads on the page images, where no
# independent second scan exists (PG 95: the IA "second scan" is the same digitisation).
#   order:   stretches of shuffled pages, each in its true sequence
#   cols:    left Migne column of single pages (anchors for the column count)
#   missing: Migne columns not contained in the scan (reported in coverage.txt)
#   in_order: the main scan is complete and in order (no reordering by the second scan)
#   same_scan: the second scan is the same digitisation (copies found by their text; column
#            numbers from sparse running heads of 2-4 digits, single changes confirmed by 3 of 4)
SCAN_FIXES = {
    # PG 10, 18, 19, 23, 24, 16.3, 151-161 (pg_works 1.84): columns, repeated pages and page order from pg_colmap.tsv
    # (read from the page heads); here only the pages left out (Roman column numbers, Syriac, Hexapla table)
    160: {"in_order": True, "drop": [], "cols": {}},
    24: {"in_order": True, "drop": [19, 20, 21], "cols": {}},
    18: {"in_order": True, "drop": [300, 301, 302, 303, 304, 305, 306, 307, 308, 309, 310, 311], "cols": {}},
    19: {"in_order": True, "drop": [], "cols": {}},
    23: {"in_order": True, "drop": [], "cols": {}},
    153: {"in_order": True, "drop": [], "cols": {}},
    151: {"in_order": True, "drop": [], "cols": {}},
    152: {"in_order": True, "drop": [], "cols": {}},
    154: {"in_order": True, "drop": [], "cols": {}},
    155: {"in_order": True, "drop": [], "cols": {}},
    158: {"in_order": True, "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34], "cols": {}},
    161: {"in_order": True, "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 73, 74, 75, 76, 77, 78, 79, 80, 81], "cols": {}},
    10: {"in_order": True, "drop": [], "cols": {}},
    163: {"in_order": True, "drop": [3, 333, 334, 583, 584, 585, 586, 587, 588, 589, 590, 591, 592, 593, 594, 595], "cols": {}},
    156: {"in_order": True, "drop": [], "cols": {}},
    159: {"in_order": True, "drop": [10], "cols": {}},
    157: {"in_order": True, "drop": [603, 604, 607, 608, 609, 610, 611, 612, 613, 614, 615, 616, 617, 618], "cols": {}},
    # PG 34, 39-43, 65, 66, 105-110 (pg_works 1.80): columns read from the running heads of the main scan and checked against the
    # second scan; ids 10000+n in "order" are leaves n of the second scan that fill gaps of the main scan (works_34_110.sh)
    34: {"in_order": True, "drop": [], "cols": {10: 1, 214: 409, 232: 445, 234: 449, 420: 821, 430: 841, 436: 853, 442: 865, 454: 889, 463: 907, 477: 935, 507: 995}},
    39: {"in_order": True, "drop": [], "cols": {6: 1, 23: 35, 27: 43, 35: 59, 38: 65, 50: 89, 54: 97, 65: 119, 140: 269, 548: 1085, 561: 1111, 583: 1155, 816: 1621, 828: 1645, 832: 1653, 845: 1679, 880: 1749, 916: 1821}},
    40: {"in_order": True, "drop": [], "cols": {8: 1, 21: 27, 89: 163, 259: 503, 431: 847, 437: 859, 457: 899, 469: 923, 481: 947, 610: 1205, 617: 1219, 633: 1251, 639: 1263, 641: 1267, 643: 1271}},
    41: {"in_order": True, "drop": [], "cols": {20: 1, 31: 23, 97: 155, 106: 173}},
    42: {"in_order": True, "drop": [283, 284, 447, 448], "cols": {6: 1, 10: 9, 394: 773, 424: 833}},
    43: {"in_order": True, "drop": [33, 34, 35, 36, 41, 42, 43, 44, 75, 76, 77, 78, 79, 80, 81, 82, 89, 90, 113, 114, 115, 116, 117, 118, 119, 120, 131, 132, 195, 196, 397, 398, 449, 450, 607, 608, 695, 696], "cols": {6: 1, 11: 11, 152: 237, 180: 293, 222: 373, 232: 393, 243: 415, 249: 427, 289: 507, 294: 517, 412: 749, 685: 1287}},
    65: {"in_order": True, "drop": [19, 20, 33, 34, 302, 303, 304, 305, 311, 313, 314, 315, 316, 317, 318, 319, 320, 386, 387, 420, 421, 486, 487, 488, 489, 566, 567, 568, 569, 570, 571, 618], "cols": {4: 1, 11: 15, 27: 47, 36: 61, 41: 71, 226: 441, 235: 459, 330: 623, 349: 665, 356: 679, 437: 833, 445: 849, 446: 851, 465: 889, 473: 905, 485: 929, 507: 965, 517: 985, 538: 1027, 551: 1053, 560: 1071, 582: 1103, 585: 1109, 589: 1117, 601: 1141, 605: 1149, 10020: 33}, "order": [[18, 10020], [312, 299, 300, 301, 306, 307, 308, 309, 310]]},
    66: {"in_order": True, "drop": [], "cols": {10: 1, 71: 123, 115: 211, 130: 241, 161: 303, 168: 317, 182: 345, 208: 397, 221: 423, 234: 449, 246: 473, 256: 493, 308: 597, 326: 633, 333: 647, 361: 703, 373: 727, 403: 787, 448: 877, 458: 897, 485: 951, 494: 969, 536: 1053, 564: 1109, 593: 1167, 614: 1209, 650: 1281, 670: 1321, 790: 1561, 792: 1565, 796: 1573, 798: 1577, 803: 1587, 818: 1617, 820: 1621}},
    105: {"in_order": True, "drop": [], "cols": {1: 1, 8: 15, 14: 27, 19: 37, 27: 53, 40: 79, 50: 99, 64: 127, 73: 145, 82: 163, 98: 195, 109: 217, 117: 233, 127: 253, 135: 269, 142: 283, 151: 301, 168: 335, 188: 375, 209: 417, 220: 439, 244: 487, 288: 575, 289: 577, 294: 587, 335: 669, 425: 849, 428: 855, 432: 863, 466: 931, 492: 983, 521: 1041, 535: 1069, 547: 1093, 559: 1117, 571: 1141, 583: 1165, 595: 1189, 607: 1213, 619: 1237, 631: 1261, 638: 1275, 707: 1413}},
    106: {"in_order": True, "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 16, 48, 59, 67, 72, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 111, 114, 115, 122, 128, 137, 139, 142, 143, 160, 165, 166, 167, 172, 174, 183, 190, 194, 200, 206, 207, 211, 227, 228, 229, 230, 231, 233, 234, 235, 236, 237, 238, 239, 240, 241, 242, 243, 244, 260, 274, 275, 283, 289, 292, 297, 303, 304, 309, 318, 322, 324, 327, 328, 329, 331, 333, 334, 335, 343, 344, 353, 354, 359, 364, 367, 376, 380, 381, 386, 389, 400, 401, 402, 403, 404, 405, 406, 407, 408, 409, 410, 417, 421, 424, 426, 428, 430, 435, 439, 443, 444, 446, 448, 449, 450, 452, 454, 455, 457, 458, 459, 460, 461, 464, 481, 484, 493, 494, 500, 511, 557, 568, 607, 613, 621, 622, 633, 642, 648, 657, 668, 679, 684, 696, 697, 698, 702, 706, 708, 712, 713, 715, 741], "cols": {12: 15, 232: 467, 245: 493, 411: 809, 412: 811, 440: 867, 442: 847, 445: 853, 471: 889, 477: 901, 527: 1005, 531: 1013, 534: 1019, 536: 1023, 537: 1025, 553: 1059, 562: 1077, 610: 1173, 612: 1177, 632: 1217, 671: 1291, 674: 1309, 680: 1325, 693: 1335, 694: 1353, 705: 1359, 717: 1383, 10013: 19, 10043: 79, 10056: 105, 10064: 121, 10069: 131, 10081: 155, 10082: 157, 10111: 215, 10112: 217, 10113: 219, 10116: 221, 10117: 223, 10118: 225, 10125: 239, 10126: 241, 10130: 249, 10159: 287, 10166: 301, 10167: 303, 10168: 305, 10169: 307, 10171: 311, 10172: 313, 10187: 343, 10188: 345, 10199: 363, 10209: 383, 10215: 395, 10219: 403, 10225: 415, 10226: 417, 10236: 433, 10248: 457, 10281: 519, 10282: 521, 10285: 527, 10304: 561, 10322: 577, 10325: 583, 10326: 585, 10336: 605, 10337: 607, 10342: 617, 10345: 623, 10352: 637, 10363: 659, 10364: 661, 10375: 683, 10376: 685, 10383: 699, 10384: 701, 10388: 709, 10397: 727, 10402: 737, 10405: 743, 10409: 751, 10410: 753, 10451: 835, 10453: 839, 10455: 843, 10490: 913, 10492: 917, 10493: 919, 10495: 923, 10511: 955, 10514: 961, 10521: 975, 10522: 977, 10561: 1055, 10613: 1159, 10614: 1161, 10621: 1175, 10625: 1183, 10632: 1197, 10641: 1215, 10652: 1237, 10660: 1253, 10663: 1259, 10681: 1295, 10682: 1297, 10686: 1305, 10689: 1311, 10690: 1313, 10694: 1321, 10700: 1333, 10712: 1357, 10714: 1361, 10717: 1367, 10719: 1371}, "order": [[13, 10013], [15, 14], [43, 10043], [45, 44], [47, 46], [56, 10056], [58, 57], [64, 10064], [66, 65], [69, 10069], [71, 70], [81, 10081, 10082], [98, 10111, 10112, 10113, 10116, 10117, 10118], [116, 109, 110, 119, 112, 113, 10125, 10126, 124, 117, 118, 10130, 120, 121, 130, 123, 132, 125, 126, 127, 136, 129, 138, 131, 140, 133, 134, 135], [144, 145, 10159, 147, 148, 141, 150, 151, 146, 10166, 10167, 10168, 10169, 149, 10171, 10172], [168, 161, 162, 163, 164], [173, 10187, 10188, 176, 169, 170, 171, 180, 181, 182, 175, 10199, 177, 178, 179], [189, 10209], [196, 195, 10215], [199, 10219], [205, 10225, 10226], [213, 212], [215, 214, 10236], [226, 10248], [257, 10281, 10282], [259, 10285], [278, 10304], [280, 279], [282, 281], [286, 10322], [288, 287, 10325, 10326], [294, 293], [296, 295], [300, 10336, 10337], [306, 10342], [308, 307, 10345], [311, 310], [313, 312], [315, 314, 10352], [326, 319, 320, 321, 330, 323, 332, 325, 10363, 10364], [347, 10375, 10376], [355, 10383, 10384], [358, 10388], [366, 365], [369, 10397], [371, 370], [373, 372, 10402], [375, 10405], [379, 10409, 10410], [388, 387], [429, 418, 419, 420, 433, 422, 423, 10451, 425, 10453, 427, 10455, 441, 442, 431, 432, 445, 434, 447, 436, 437, 438, 451, 440], [462, 463, 456], [482, 483, 480, 10490], [486, 10492, 10493, 485, 10495], [497, 498, 495, 496], [501, 502, 499], [504, 505, 10511, 503], [508, 10514, 506, 507], [510, 509], [513, 10521, 10522], [551, 550, 10561], [559, 558], [561, 560], [563, 562], [565, 564], [567, 566], [604, 10613, 10614], [609, 608], [611, 610, 10621], [615, 614, 10625], [623, 10632], [625, 624], [627, 626], [629, 628], [631, 630, 10641], [635, 634], [637, 636], [639, 638], [641, 640], [643, 10652], [645, 644], [647, 646], [651, 10660], [653, 652, 10663], [659, 658], [661, 660], [663, 662], [665, 664], [667, 666], [672, 10681, 10682], [675, 676, 677, 10686, 673, 674, 10689, 10690], [683, 678, 685, 10694, 687, 680, 681, 682, 691, 10700, 693, 686, 695, 688, 689, 690, 699, 692, 701, 694, 703, 10712, 705, 10714, 707, 700, 10717, 710, 10719, 704, 709], [714, 711]]},
    107: {"in_order": True, "drop": [41, 202, 203, 367, 400, 401, 406, 417, 498, 587, 590], "cols": {40: 1, 44: 9, 70: 65, 187: 299, 192: 309, 204: 329, 205: 335, 247: 419, 332: 593, 362: 657, 368: 669, 369: 671, 405: 739, 416: 761, 431: 795, 487: 911, 499: 935, 576: 1089, 585: 1111, 588: 1117, 600: 1137}, "order": [[43, 42], [405, 404], [416, 415], [589, 588]]},
    108: {"in_order": True, "drop": [71, 79, 80, 82, 83, 84, 85, 86, 87, 88, 253, 256, 257, 258, 259, 260, 262, 264, 303, 306, 307, 308, 309, 311, 312, 315, 316, 320, 323, 504], "cols": {5: 1, 13: 17, 27: 45, 32: 55, 534: 1009, 545: 1037, 605: 1175, 616: 1201, 627: 1225, 644: 1263, 664: 1305, 10242: 469, 10407: 783, 10481: 927, 10497: 959, 10501: 967, 10529: 1023, 10531: 1027, 10535: 1035, 10547: 1059, 10557: 1079, 10569: 1103, 10571: 1107, 10577: 1119, 10581: 1127}, "order": [[81, 72, 73, 74, 75, 76, 77, 78], [248, 10242], [261, 254, 263, 255], [314, 304, 305, 317, 318, 319, 310, 321, 322, 313], [423, 10407], [494, 10481], [503, 502], [510, 10497], [513, 10501], [540, 10529], [541, 10531], [544, 10535], [555, 10547], [564, 10557], [575, 10569], [576, 10571], [581, 10577], [584, 10581]]},
    109: {"in_order": True, "drop": [301, 302, 345, 346, 387, 388], "cols": {6: 1, 13: 15, 255: 499, 264: 517, 266: 521, 268: 525, 327: 639, 334: 653, 339: 663, 423: 823, 507: 991, 10531: 1055}, "order": [[538, 10531]]},
    110: {"in_order": True, "drop": [211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 229, 230, 267, 268, 325, 326, 385, 386, 387, 388, 389, 390, 391, 392, 393, 394, 395, 396, 397, 398, 399, 400, 401, 402, 403, 404, 475, 476, 477, 478, 479, 480, 481, 482, 483, 484, 519, 520, 539, 540, 609, 610, 611, 612, 613, 614, 615, 616, 617, 618, 619, 620, 621, 622, 623, 624, 625, 626, 627, 628, 10583], "cols": {6: 1, 26: 41}},
    # PG 112-120 (pg_works 1.70): repeated leaves found by comparing the OCR text of the pages (the later copy dropped);
    # anchors = first page of each stretch where the IA running heads agree (IA page_numbers / searchtext), see NOTES
    112: {"in_order": True, "drop": [136, 137, 138, 139, 140, 141, 142, 144, 145, 374, 375], "cols": {36: 79, 146: 279, 210: 403, 256: 491, 265: 511, 328: 639, 416: 811, 543: 1067, 578: 1129, 645: 1267}},
    113: {"in_order": True, "drop": [248, 249, 250, 251, 252, 253, 254, 255, 418, 419, 420, 421, 422, 423, 424, 425, 426, 427, 496, 497, 498, 499, 500, 501, 502, 503, 504, 505], "cols": {52: 99, 435: 813, 486: 915, 554: 1011}},
    114: {"in_order": True, "drop": [73, 704, 712, 713, 714, 715, 716, 717, 718, 719, 720, 721], "cols": {43: 59, 75: 119, 91: 143, 319: 601, 413: 785, 438: 831, 610: 1171, 705: 1357}},
    115: {"in_order": True, "drop": [249, 250, 251, 252, 253, 254, 255, 256, 257, 258, 259, 261, 329, 330, 331, 332, 369, 370], "cols": {27: 47, 260: 489, 334: 605, 374: 681, 440: 809, 528: 981}},
    116: {"in_order": True, "drop": [], "cols": {13: 13, 181: 353, 243: 481, 282: 555, 554: 1101, 589: 1175, 599: 1197, 602: 1205, 605: 1213}, "order": [[180, 10182, 10183], [598, 10624], [601, 10628], [604, 10632]]},
    118: {"in_order": True, "drop": [316], "cols": {30: 49, 199: 383, 256: 493, 413: 801, 483: 933, 578: 1119, 631: 1229}},
    119: {"in_order": True, "drop": [515, 516, 517, 518, 519, 520, 521, 522, 543, 544, 545, 546, 547, 548, 549, 550, 595, 596, 597, 598, 599, 600, 601, 602, 603, 604], "cols": {15: 15, 95: 171, 140: 265, 253: 495, 265: 515, 436: 857, 586: 1129}},
    120: {"in_order": True, "drop": [172, 174, 175, 177, 341, 342, 343, 344, 345, 346, 579], "cols": {23: 33, 181: 349, 222: 433, 279: 547, 309: 611, 497: 971, 532: 1045, 543: 1069, 581: 1145}},
    121: {"in_order": True, "drop": [33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 221, 222, 305, 306, 603, 604, 605, 606, 607, 608, 609, 610, 611, 612, 613, 614, 615], "cols": {17: 23, 20: 29, 395: 751, 420: 801}},
    122: {"in_order": True, "drop": [49, 50, 283, 284, 376, 377, 455, 456], "cols": {10: 9, 12: 13, 61: 103, 83: 149, 192: 367, 266: 519, 268: 523, 274: 537, 275: 539, 302: 589, 306: 599, 308: 603, 311: 611, 324: 639, 348: 687, 397: 783, 407: 803, 411: 811, 414: 817, 441: 871, 443: 875, 446: 881, 449: 887, 457: 899, 462: 909, 467: 919, 469: 923, 473: 935, 509: 1007, 520: 1029, 543: 1075, 544: 1077, 563: 1115, 582: 1153, 583: 1155, 586: 1161, 599: 1187, 655: 1303, 660: 1313}, "order": [[305, 10304], [310, 10310], [323, 10324], [472, 10476, 10477], [654, 10702, 10703]]},
    123: {"in_order": True, "drop": [135, 136, 139, 140, 181, 182, 215, 216, 345, 346, 423, 424, 425, 426, 431, 432, 473, 474, 580, 581, 582, 583, 584, 585, 586, 587, 588, 589, 590, 591, 592, 678], "cols": {53: 87, 79: 139, 82: 145, 128: 233, 263: 487, 363: 683, 593: 1099, 607: 1127, 679: 1267}},
    124: {"in_order": True, "drop": [16, 19, 20, 21, 25, 26, 27, 28, 29, 30, 31, 32, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 133, 134, 235, 236, 237, 238, 239, 240, 241, 242, 257, 258, 259, 260, 399, 400], "cols": {12: 9, 37: 35, 199: 335, 325: 563, 443: 795, 522: 953, 561: 1031, 615: 1139, 648: 1205, 685: 1279, 709: 1327}},
    125: {"in_order": True, "drop": [30, 31, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 150, 151, 306, 307, 380, 381, 464, 465, 466, 467, 602, 603, 620, 621, 634, 635, 640, 641, 642, 643, 644, 645, 646, 647, 648, 649], "cols": {9: 9, 61: 89, 69: 105, 87: 141, 102: 171, 109: 185, 260: 483, 447: 849, 557: 1061, 592: 1131, 625: 1189, 669: 1253}},
    126: {"in_order": True, "drop": [602, 604, 608, 612, 615, 616, 619, 620], "cols": {12: 9, 41: 67, 47: 79, 50: 85, 56: 97, 60: 105, 72: 129, 83: 151, 118: 221, 134: 253, 151: 287, 161: 307, 186: 357, 223: 435, 256: 501, 288: 565, 293: 575, 415: 819, 458: 905, 490: 969, 530: 1049, 580: 1153, 600: 1193, 617: 1203, 630: 1229}},
    127: {"in_order": True, "drop": [512, 513, 552, 553, 558, 559, 560, 561, 562, 563, 564, 565, 566, 567], "cols": {14: 19, 52: 95, 114: 219, 243: 473, 244: 475, 247: 481, 259: 505, 263: 513, 265: 517, 278: 543, 358: 703, 458: 903, 462: 911, 467: 921, 499: 985, 585: 1129, 609: 1177, 700: 1355, 763: 1481, 765: 1485}},
    128: {"in_order": True, "drop": [56, 57, 164, 165, 404, 405, 406, 407, 408, 409, 410, 411, 412, 413, 462, 463, 608, 609, 628, 629, 634, 635, 636, 637, 638, 639, 640, 641, 642, 643, 674, 675], "cols": {25: 41, 55: 101, 383: 749, 427: 817}},
    129: {"in_order": True, "drop": [385, 401, 402, 403, 404, 405, 406, 407, 408, 409, 410, 433, 434, 476, 520, 521], "cols": {63: 91, 71: 107, 413: 765, 458: 853, 530: 1013, 566: 1087, 573: 1101, 575: 1105, 592: 1141, 675: 1333, 724: 1433, 729: 1445}, "order": [[529, 10519, 10521], [591, 10585], [723, 10735]]},
    130: {"in_order": True, "drop": [37, 38, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 315, 316, 351, 352, 401, 402, 417, 418, 419, 420, 421, 422, 423, 424, 425, 426, 595, 596, 669, 670], "cols": {17: 19, 35: 55, 719: 1359}},
    131: {"in_order": True, "drop": [56, 57, 58, 59, 296, 297, 346, 347, 406, 407, 610, 611], "cols": {11: 9, 16: 19, 26: 39, 31: 49, 46: 79, 70: 119}},
    132: {"in_order": True, "drop": [54, 209, 210, 211, 212, 213, 214, 215, 216, 217, 218, 313, 314, 315, 316, 317, 318, 319, 320, 321, 322, 375, 376, 519, 520], "cols": {95: 135, 96: 137, 493: 891, 591: 1083, 608: 1117, 624: 1149, 627: 1155, 678: 1257}},
    133: {"in_order": True, "drop": [63, 64, 77, 78, 205, 206, 223, 224, 373, 374, 387, 388], "cols": {10: 9, 36: 61, 67: 119, 70: 125, 109: 203, 162: 309, 362: 697, 363: 699, 367: 707, 371: 715, 376: 721, 420: 805, 425: 815, 432: 825, 483: 927, 521: 1003, 522: 1001, 632: 1221}},
    134: {"in_order": True, "drop": [55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 145, 146, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 279, 280, 389, 390, 513, 514, 711, 712], "cols": {25: 39, 53: 95}},
    135: {"in_order": True, "drop": [147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 227, 228, 305, 306, 326, 327, 521, 522], "cols": {10: 9, 27: 43, 179: 327, 182: 333, 222: 413, 232: 429, 237: 439, 265: 495, 268: 501, 271: 507, 277: 519, 287: 539, 298: 561, 300: 569, 328: 619, 353: 671, 382: 729, 472: 909, 480: 925, 505: 975, 535: 1031}},
    136: {"in_order": True, "drop": [51, 52, 85, 86, 87, 119, 120, 145, 146, 183, 184, 298, 299, 325, 375, 397, 421, 460, 461, 567, 568, 569, 570, 571, 572, 574, 575, 576], "cols": {10: 9, 16: 21, 78: 141, 88: 153, 92: 161, 122: 217, 147: 263, 160: 289, 166: 301, 197: 359, 204: 373, 221: 407, 268: 501, 379: 713, 407: 765, 429: 805, 477: 901, 658: 1245, 688: 1309}},
    137: {"in_order": True, "drop": [409, 410, 411, 412, 413, 414, 419, 420, 571, 572, 573, 574, 575, 576, 577, 578, 579, 580, 581, 582, 583, 584, 585, 586, 589, 590, 591, 592, 593, 594, 595, 596, 597, 598, 599, 600, 733, 734, 737, 738, 739, 740, 741, 742, 789, 790, 791, 792, 793, 794, 795, 796], "cols": {27: 35, 61: 103, 118: 217, 164: 309, 183: 347, 200: 381, 260: 501, 455: 875, 519: 1003, 565: 1095, 606: 1121, 643: 1195, 662: 1233, 682: 1273, 699: 1311, 714: 1341, 717: 1351, 760: 1421}, "order": [[716, 10721, 10722]]},
    138: {"in_order": True, "drop": [65, 66, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 293, 337, 338, 347, 348, 393, 394, 462, 509, 510, 514, 523, 524, 525, 526, 527, 528, 529, 530, 531, 532, 533, 534], "cols": {10: 9, 13: 15, 247: 455, 296: 549, 408: 761, 435: 815, 476: 893, 505: 951, 546: 1001, 552: 1013, 584: 1077, 713: 1335}},
    139: {"in_order": True, "drop": [184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 218, 219, 220, 221, 222, 223, 224, 225, 226, 227, 252, 253, 254, 255, 256, 257, 258, 259, 260, 261, 262, 263, 264, 265, 266, 267, 268, 269, 270, 317, 319, 320, 321, 322, 323, 324, 325, 345, 346, 367, 368, 391, 392, 507, 508, 509, 510, 511, 512, 513, 514, 515, 516, 581, 582, 586, 587, 588, 589, 590], "cols": {3: 9, 28: 59, 83: 169, 109: 221, 110: 223, 153: 305, 160: 319, 274: 409, 288: 503, 291: 509, 295: 519, 331: 579, 358: 633, 407: 723, 451: 811, 556: 1003, 571: 1053, 572: 1055, 596: 1085, 629: 1129, 640: 1151, 649: 1145, 662: 1173, 665: 1159, 672: 1173, 676: 1183, 693: 1225, 698: 1237, 722: 1297, 740: 1341, 743: 1349, 756: 1385}},
    140: {"in_order": True, "drop": [19, 20, 21, 22, 23, 24, 29, 30, 31, 352, 404, 405, 590, 591, 592, 593, 594, 595, 596, 597, 598, 599, 600, 601, 602, 603, 604, 605, 606, 607, 608, 609, 610, 611, 612, 613, 615, 617, 618, 619, 660, 661, 662, 663, 664, 665, 666, 667, 668, 669, 670, 671, 672, 673, 674, 675, 677, 678, 679, 699, 700, 701, 757, 758, 769, 774, 775, 776, 777, 838, 839, 872, 873, 874, 875, 876, 877], "cols": {11: 9, 33: 35, 162: 293, 177: 323, 203: 377, 204: 381, 206: 385, 212: 399, 221: 417, 247: 469, 268: 497, 316: 593, 339: 641, 341: 645, 393: 757, 395: 761, 407: 781, 414: 795, 419: 805, 423: 813, 474: 917, 483: 935, 492: 957, 498: 969, 524: 1023, 525: 1025, 527: 1031, 588: 1155, 589: 1157, 625: 1169, 651: 1221, 709: 1285, 747: 1363, 751: 1351, 754: 1357, 760: 1369, 783: 1393, 786: 1399, 853: 1529, 888: 1581}, "order": [[203, 10187]]},
    141: {"in_order": True, "drop": [339, 340, 341, 342, 343, 344, 371, 372, 373, 374, 457, 458, 463, 464, 465, 466, 467, 468, 513, 514, 607, 608, 609, 610, 611, 612, 697, 698, 699, 700, 703, 704, 705, 706], "cols": {15: 15, 27: 39, 71: 131, 75: 139, 83: 155, 84: 157, 88: 169, 93: 179, 141: 275, 144: 281, 148: 289, 172: 337, 201: 395, 310: 613, 377: 727, 445: 863, 484: 925, 496: 949, 506: 969, 528: 1009, 533: 1019, 537: 1027, 539: 1031, 593: 1139, 661: 1267, 665: 1275, 681: 1307, 683: 1311, 738: 1405}},
    142: {"in_order": True, "drop": [634, 635], "cols": {2: 3, 117: 233, 124: 247, 126: 251, 134: 267, 135: 269, 150: 299, 173: 345, 194: 387, 209: 417, 217: 433, 223: 445, 240: 479, 267: 533, 303: 605, 307: 613, 329: 657, 343: 685, 511: 1021, 663: 1321}},
    143: {"in_order": True, "drop": [45, 46, 48, 49, 50, 71, 72, 102, 103, 104, 105, 106, 107, 108, 359, 360, 591, 592, 605, 606, 663, 664], "cols": {11: 19, 175: 319, 206: 381, 237: 443}},
    144: {"in_order": True, "drop": [678, 679], "cols": {4: 7, 8: 15, 459: 917, 462: 923, 468: 935, 475: 949, 480: 959}},
    145: {"in_order": True, "drop": [], "cols": {9: 9, 10: 11, 112: 215, 171: 333, 191: 373, 195: 381, 199: 389, 203: 397, 206: 403, 228: 447, 252: 495, 284: 559, 306: 603, 533: 1059, 573: 1143, 574: 1145}},
    146: {"in_order": True, "drop": [91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 227, 228, 341, 342, 343, 344, 345, 346, 347, 348, 357, 358, 359, 360, 361, 362, 363, 364, 503, 504], "cols": {12: 9, 39: 63, 179: 327, 198: 365}, "order": [[178, 10187, 10188]]},
    147: {"in_order": True, "drop": [12, 54, 55, 84, 85, 118, 119, 226, 227, 314, 315, 400, 401, 402, 403, 404, 405, 406, 407, 408, 409, 410, 411, 412, 413, 510, 511], "cols": {10: 9, 14: 15, 239: 449, 284: 539, 302: 575, 317: 601, 319: 605, 333: 633, 437: 813, 439: 817, 444: 827, 447: 833, 502: 943, 525: 985, 541: 1017, 588: 1111, 597: 1129, 598: 1131, 611: 1157, 612: 1163, 613: 1165, 618: 1175}, "order": [[611, 10673, 10674]]},
    148: {"in_order": True, "drop": [221, 222, 223, 224, 225, 226, 227, 228, 309, 310, 515, 516, 517, 518, 519, 520, 521, 522, 671, 672, 673, 674], "cols": {13: 11, 67: 119, 378: 725, 381: 731}},
    149: {"in_order": True, "drop": [41, 42, 275, 276, 325, 326, 329, 330, 331, 332, 333, 334, 335, 336, 337, 338, 409, 410, 411, 412, 413, 414, 415, 416, 417, 418], "cols": {10: 9, 12: 13, 29: 51, 33: 59, 71: 135, 73: 139, 173: 343, 174: 345, 253: 503, 259: 519, 260: 521, 323: 643, 327: 647, 355: 683, 363: 699, 378: 729, 465: 883, 517: 987, 528: 1009, 547: 1047, 557: 1067}, "order": [[172, 10180, 10181], [258, 10278, 10279]]},
    150: {"in_order": True, "drop": [152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 490, 491, 550, 551, 552, 553, 554, 555, 556, 557, 558, 559], "cols": {16: 19, 21: 29, 27: 41, 28: 43, 29: 45, 50: 87, 93: 173, 125: 237, 126: 239, 133: 253, 138: 263, 150: 287, 192: 351, 200: 367, 262: 491, 393: 753, 438: 843, 448: 863, 471: 909, 516: 995, 539: 1041, 573: 1089, 579: 1101, 587: 1117, 589: 1121, 641: 1225, 647: 1237, 678: 1299, 680: 1303, 685: 1313, 693: 1329, 702: 1347}},
    # PG 1-7: repeated leaves dropped as for PG 97-104 (PG 1 is the PatrologiaGraeca scan); anchors from the running heads
    1: {"in_order": True, "drop": [48, 49, 50, 51, 52, 53, 225, 226, 227, 228, 229, 230, 231, 454, 455, 462, 463, 464, 465, 466, 467, 468, 469, 482, 483, 484, 485, 486, 487, 526, 527, 528, 529, 530, 531, 560, 561, 562, 563, 564, 565, 566, 567, 568, 569, 570, 571, 572, 573, 606, 607, 608, 609, 610, 611, 612, 613, 614, 615, 616, 617, 618, 619, 620, 621, 622, 623, 624, 625], "cols": {3: 9, 204: 399, 214: 419, 247: 469, 341: 657, 470: 895, 594: 1091, 666: 1195, 789: 1449}},
    2: {"in_order": True, "drop": [91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 297, 298, 351, 352, 389, 390, 463, 464, 551, 552, 649, 650], "cols": {13: 15, 175: 319, 308: 581, 410: 777, 411: 783, 428: 817, 553: 1059, 598: 1149, 599: 1155, 674: 1301}, "order": [[410, 10415, 10416]]},   # cols 779-782 and 1151-1154 missing in the scan (p351-352 are second copies of p349-350)
    3: {"in_order": True, "drop": [], "cols": {14: 13, 135: 255, 262: 509, 410: 805, 532: 1049}},
    4: {"in_order": True, "drop": [275, 276], "cols": {14: 17, 150: 289, 274: 537, 277: 543, 404: 797, 528: 1045}},   # cols 539-542 missing (p275-276 are second copies of p264-265)
    5: {"in_order": True, "drop": [], "cols": {15: 15, 190: 365, 312: 609, 437: 859, 557: 1099, 710: 1405}},
    6: {"in_order": True, "drop": [], "cols": {8: 1, 158: 301, 281: 547, 407: 799, 528: 1041, 648: 1281, 788: 1561, 909: 1803}},
    7: {"in_order": True, "drop": [337, 338, 931, 932], "cols": {15: 15, 207: 399, 332: 649, 455: 891, 590: 1161, 714: 1409, 856: 1693, 976: 1929}},
    # PG 101-104: one scan each (PatrologiaGraeca); repeated leaves and blocks dropped as for PG 97-100.  Where a
    # repeated leaf stands in the place of a missing one the anchors jump (columns missing in the scan, see NOTES).
    101: {"in_order": True, "drop": [298, 299, 352, 562, 563, 564, 565, 566, 567, 568, 569, 570, 571, 572, 573], "cols": {25: 5, 152: 259, 272: 499, 401: 749, 522: 991, 642: 1207}},
    102: {"in_order": True, "drop": [74, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 96, 99, 196, 197, 270, 271, 331, 381, 393, 435, 436, 440, 441, 442, 443, 444, 445, 446, 447, 448, 449], "cols": {7: 13, 73: 145, 75: 149, 87: 153, 89: 157, 132: 239, 254: 479, 328: 623, 335: 637, 377: 721, 378: 723, 395: 757, 497: 937}},   # cols 147-148 and 155-156 missing; c. 2 cols before p335, c. 4 before p395
    103: {"in_order": True, "drop": [47, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 128, 176, 177, 178, 179, 180, 181, 182, 183, 186, 187, 200, 201, 202, 203, 206, 207, 208, 209, 350, 351, 352, 353, 354, 355, 356, 357, 419, 488, 489, 490, 491, 492, 493, 494, 495, 496, 497, 690, 691, 692, 693, 694, 695, 696, 697], "cols": {10: 11, 127: 217, 161: 285, 282: 491, 404: 719, 476: 859, 498: 879, 503: 889, 524: 931, 648: 1179, 768: 1403}},   # c. 2 cols missing before p161; pp. 486-487 carry no columns
    104: {"in_order": True, "drop": [128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 211, 388, 414, 415, 416, 417, 418, 419, 420, 421, 422, 423, 424, 425, 426, 427, 482, 483, 484, 485, 486, 487, 488, 489, 490, 491, 492, 493, 494, 495, 496, 497, 596, 597, 598, 599, 600, 601, 602, 603, 604, 605, 606, 607, 654, 655, 656, 657, 658, 659, 660, 661, 662, 663, 664, 665, 666, 667, 720, 721, 722, 723, 724, 725, 726, 727, 728, 729, 730, 731], "cols": {9: 9, 12: 15, 65: 121, 66: 127, 95: 185, 96: 191, 126: 251, 140: 263, 186: 355, 203: 391, 261: 505, 385: 753, 507: 933, 627: 1149, 747: 1337}},   # cols 123-126 and 187-190 missing; c. 4 cols before p140, c. 2 before p203
    # PG 97-100: one scan each (PatrologiaGraeca).  The scans repeat leaves and blocks of 10-20 leaves that the
    # page comparison of the OCR did not catch (found by page images, the Greek text and the running heads):
    # those second copies are dropped.  Anchors from the running heads (columns = 2 per kept page).
    97: {"in_order": True, "drop": [13, 16, 17, 31, 68, 83, 84, 85, 106, 107, 160, 161, 194, 228, 229, 246, 247, 336, 337, 364, 365, 370, 371, 414, 415, 476, 477, 510, 511, 514, 515, 516, 517, 594, 595, 634, 635, 638, 639, 658, 659, 660, 661, 662, 663, 664, 665, 666, 667, 668, 669, 672, 673, 680, 681, 682, 683, 694, 695, 710, 711, 736, 737, 824, 825, 826, 827, 828, 829, 830, 831, 832, 833, 834, 835, 836, 837, 838, 839, 840, 841, 842, 843, 844, 845, 866, 867, 868, 869, 870, 894, 895, 896, 897, 898, 899, 900, 901, 902, 903, 904, 905, 911, 919, 920, 921, 923, 924, 925, 926, 927, 940, 941, 942, 943, 944, 945, 946, 947, 948, 949, 961], "cols": {14: 11, 151: 261, 283: 509, 412: 755, 535: 981, 655: 1209, 777: 1405, 933: 1621}},
    98: {"in_order": True, "drop": [76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 306, 307, 308, 309, 310, 311, 312, 313, 314, 315, 316, 317, 318, 319, 320, 321, 322, 323, 324, 325, 350, 351, 352, 353, 354, 355, 356, 357, 358, 359, 434, 435, 662, 663, 664, 665, 666, 667, 668, 669, 670, 671, 798, 799, 800, 801, 802, 803, 804, 805, 806, 807], "cols": {12: 15, 156: 283, 340: 611, 476: 859, 600: 1107, 727: 1341}},
    99: {"in_order": True, "drop": [782, 783], "cols": {8: 11, 128: 251, 248: 491, 381: 757, 503: 1001, 656: 1307, 665: 1329, 669: 1337, 776: 1551, 907: 1809}},   # about 4 columns (c. 1325-1328) missing in the scan before p665
    100: {"in_order": True, "drop": [50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 128, 129, 160, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 426, 432, 433, 434, 435, 436, 437, 438, 439, 440, 441, 461, 554, 555, 556, 557, 558, 559, 560, 561, 562, 563], "cols": {11: 13, 139: 245, 269: 481, 420: 783, 541: 997, 661: 1217, 803: 1501}},
    # PG 91-93: 91 and 92 one scan (PatrologiaGraeca), 93 Toronto copy with PatrologiaGraeca as second scan; anchors after the OCR
    91: {"in_order": True, "drop": [], "cols": {173: 309, 557: 1049, 748: 1419}},   # anchors from the running heads
    92: {"in_order": True, "drop": [], "cols": {54: 51, 265: 349, 391: 601, 512: 833, 557: 913, 627: 1049, 697: 1149, 728: 1187, 902: 1507}},   # anchors from the running heads
    93: {"in_order": True, "drop": [], "cols": {14: 13, 204: 393, 657: 1295}},   # anchors from the running heads
    # PG 86-90 (86 and 87 in parts: 861, 862, 871-873); repeated pages and anchors after the OCR
    861: {"in_order": True, "drop": [], "cols": {}},
    862: {"in_order": True, "drop": [], "cols": {12: 1771, 30: 1807}},   # anchors from the running heads
    871: {"in_order": True, "drop": [], "cols": {}},
    872: {"in_order": True, "drop": [], "cols": {}},
    873: {"in_order": True, "drop": [], "cols": {11: 2795, 123: 3019, 392: 3561, 685: 4151}},   # anchors from the running heads
    88: {"in_order": True, "drop": [], "cols": {}},
    89: {"in_order": True, "drop": [], "cols": {25: 35, 37: 59, 314: 613, 872: 1705, 928: 1817}},   # anchors from the running heads
    90: {"in_order": True, "drop": [], "cols": {37: 59, 111: 207}},   # anchors from the running heads
    # PG 81-85: Google scans (IA gr_vol series), second scan PatrologiaGraeca; repeated pages and anchors after the OCR
    81: {"in_order": True, "drop": [], "cols": {}},
    82: {"in_order": True, "drop": [], "cols": {}},
    83: {"in_order": True, "drop": [], "cols": {}},
    84: {"in_order": True, "drop": [], "cols": {15: 19, 107: 203}},   # anchors from the running heads
    85: {"in_order": True, "drop": [], "cols": {}},
    # PG 78-80: runs of pages photographed twice dropped (found by comparing the OCR text of all pages)
    78: {"in_order": True, "drop": list(range(576, 586)) + list(range(816, 826)),
         "cols": {89: 177, 92: 183, 402: 803, 701: 1381, 861: 1681}},
    79: {"in_order": True, "drop": list(range(122, 134)) + list(range(204, 216)) + list(range(274, 288))
                                   + list(range(342, 352)) + list(range(504, 514)),
         "cols": {301: 513, 501: 893, 643: 1157, 820: 1495}},
    80: {"in_order": True, "drop": [], "cols": {86: 75, 88: 79, 481: 857, 1050: 1995}},   # anchors from the running heads
    # PG 20-22 (Eusebius): Google scans (IA gr_vol series), second scan PatrologiaGraeca; runs of pages photographed
    # twice dropped (found by comparing the OCR text of all pages)
    # PG 20, 21: the leaves of the second scan added by fix_20_21.sh (p10xxx) turned out to be copies of main-scan
    # pages (the second scan repeats runs of pages too, which misled its page map); they are left out again
    20: {"in_order": True, "drop": [10605, 10608, 10609, 10610, 10612, 10613], "cols": {}},
    21: {"in_order": True, "drop": list(range(95, 101)) + list(range(185, 191))
                                   + [10088, 10095, 10096, 10097, 10098] + list(range(10183, 10189)), "cols": {}},
    22: {"in_order": True, "drop": list(range(283, 295)) + list(range(329, 339)), "cols": {}},
    # PG 8, 9 (Clemens Alexandrinus), 11-14, 17 (Origenes): Google scans (IA gr_vol series); second scans
    # PatrologiaGraeca (8, 9) or another IA copy (11-14, 17, see pg_ocr.sh alt_item); repeated pages
    # and anchors are set after the OCR
    8: {"in_order": True, "drop": [], "cols": {}},
    9: {"in_order": True, "drop": [], "cols": {}},
    11: {"in_order": True, "drop": [], "cols": {}},
    12: {"in_order": True, "drop": [], "cols": {}},
    13: {"in_order": True, "drop": [], "cols": {}},
    14: {"in_order": True, "drop": [], "cols": {}},
    17: {"in_order": True, "drop": [], "cols": {}},
    # PG 96: main scan complete and in order (left column = 2 x page - 9 on every page, checked
    # on the running heads); the second scan's page map is only used for its text
    96: {"in_order": True},
    # PG 27: main scan in order (running heads); the IA "PatrologiaGraeca" copy has other
    # leaves and its own repeated pages, so it must not reorder the pages.  The pages the
    # scan contains twice are left out of the column count; p332/p333 (Ps. 1 twice, the
    # second time with the commentary) are different pages.
    27: {"in_order": True, "drop": [53, 54] + list(range(523, 533)) + list(range(673, 683))},
    # PG 28: main scan in order (running heads 2p - 15, then 2p - 19); pp. 407-408 repeat pp. 405-406
    28: {"in_order": True, "drop": [407, 408]},
    # PG 29: main scan in order; pp. 683-692 repeat pp. 673-682 (the IA "PatrologiaGraeca" copy
    # has its own extra leaves, so it must not reorder the pages)
    29: {"in_order": True, "drop": list(range(683, 693))},
    # PG 30: one scan (IA PatrologiaGraeca Vol. 030); two leaves are missing in it (running heads on
    # the page images: p361 = cols. 713-714, p362 = 719-720; p403 = 801-802, p404 = 807-808),
    # filled from the microfilm copy on archive.org (bim_early-english-books-1641-1700_1857_30,
    # left column = 2 x leaf - 5)
    30: {
        "in_order": True,
        "order": [[361, 20715, 20717, 362], [403, 20803, 20805, 404]],
        "cols": {362: 719, 404: 807},
        "missing": [("715-718 (De virginitate)", [20715, 20717]), ("803-806 (De virginitate)", [20803, 20805])],
        # the four leaves (360, 361, 404, 405 of the microfilm copy) as a 4-page PDF: border cropped,
        # contrast raised, and on leaves 360 and 404 (Latin left in that copy) the columns swapped
        "patch": {"pdf": "PG030_bim4c.pdf", "source": "archive.org bim_early-english-books-1641-1700_1857_30",
                  "pages": {20715: 1, 20717: 2, 20803: 3, 20805: 4}},
    },
    # PG 31: main scan in order; the pairs pp. 400-401, 576-577, 630-631, 818-819 repeat the two
    # pages before them (each step of 4 in the running heads)
    31: {"in_order": True, "drop": [400, 401, 576, 577, 630, 631, 818, 819],
         "cols": {90: 163, 402: 783, 578: 1131, 632: 1235, 820: 1607}},
    # PG 32: main scan in order; the pairs pp. 199-200, 265-266, 373-374, 639-640 repeat the two
    # pages before them (each step of 4 in the running heads)
    32: {"in_order": True, "drop": [199, 200, 265, 266, 373, 374, 639, 640],
         "cols": {39: 67, 201: 387, 267: 515, 375: 727, 641: 1255}},
    # PG 33: main scan in order; the pairs pp. 361-362, 565-566, 597-598 repeat the two pages before them
    33: {"in_order": True, "drop": [361, 362, 565, 566, 597, 598],
         "cols": {152: 293, 363: 711, 567: 1115, 599: 1175}},
    # PG 35: main scan in order; the pairs pp. 361-362 and 369-370 repeat the two pages before them
    35: {"in_order": True, "drop": [361, 362, 369, 370],
         "cols": {131: 243, 363: 703, 371: 715}},
    # PG 36: main scan in order; three blocks of ten pages photographed twice (excluded pages)
    36: {"in_order": True, "drop": list(range(38, 48)) + list(range(190, 200)) + list(range(508, 518)),
         "cols": {9: 9, 48: 67, 200: 351, 518: 967}},
    # PG 37: main scan in order, no repeated pages; left column = 2p - 11 throughout
    37: {"in_order": True, "drop": [], "cols": {16: 21}},
    # PG 38: main scan in order, no repeated pages; left column = 2p - 11 throughout
    38: {"in_order": True, "drop": [], "cols": {10: 9}},
    # PG 44: main scan in order; pp. 259-268 repeat pp. 249-258 (excluded pages)
    44: {"in_order": True, "drop": list(range(259, 269)), "cols": {38: 61, 269: 503},
         # p222 (cols. 429-430): two blocks of Greek set across the full width (end of the De vita Moysis),
         # missed by the layout model; transcribed from the page image (IA PatrologiaGraeca Vol. 44, leaf 220)
         "supply": [
             {"slug": "de_vita_moysis", "page": 222, "after": "πῶς ἂν ἁμαυρω",
              "text": "θήσεται διὰ τοῦ σκότους, οὗ ἠλλοτρίωται; καὶ ὁ τὴν ἀφθαρσίαν ἐν πάσῃ τῇ ζωῇ κατορθώσας, "
                      "οὐδεμίαν πάντως φθορὰν ἐφ´ ἑαυτοῦ παραδέχεται. Ὁ γὰρ ἀληθῶς κατ´ εἰκόνα Θεοῦ γεγονὼς, καὶ "
                      "μηδαμοῦ παρατραπεὶς τοῦ θείου χαρακτῆρος· ἐφ´ ἑαυτοῦ τὰ γνωρίσματα φέρει, καὶ συμβαίνει διὰ "
                      "πάντων τῇ ὁμοιώσει πρὸς τὸ ἀρχέτυπον, τῷ ἀφθάρτῳ τε καὶ ἀναλλοιώτῳ, καὶ πάσης ἀμιγεῖ κακίας "
                      "τὴν ἰδίαν ψυχὴν καλλωπίζων.\n\n"},
             {"slug": "de_vita_moysis", "page": 222, "after": "καὶ μόνον τίμιόν τε καὶ ἐράσμιον",
              "text": " ἑαυτοῖς κρῖναι, τὸ φίλον γενέσθαι Θεῷ· ὅπερ ἐστὶ, κατά γε τὸν ἐμὸν λόγον, ἡ τελειότης τοῦ "
                      "βίου. Ὅ τι δ´ ἂν παρὰ σοῦ πρὸς τὸ μεγαλοπρεπέστερόν τε καὶ θειότερον ἐπαρθείσης σοι τῆς "
                      "διανοίας, εὑρεθῇ· πολλῶν δὲ..... εὑρεθήσεται· κοινὸν ἔσται πάντως τὸ κέρδος, ἐν Χριστῷ Ἰησοῦ "
                      "τῷ Κυρίῳ ἡμῶν, ᾧ ἡ δόξα καὶ τὸ κράτος εἰς τοὺς αἰῶνας. Ἀμήν."},
         ]},
    # PG 45: main scan in order, no repeated pages; left column = 2p - 15 throughout
    45: {"in_order": True, "drop": [], "cols": {12: 9}},
    # PG 46: main scan in order, no repeated pages; left column = 2p - 15 throughout
    46: {"in_order": True, "drop": [], "cols": {13: 11}},
    # PG 47: Greek pages only (the Latin pages are excluded and dropped); anchors from the page heads
    47: {"in_order": True, "min_gap": 150,      # titles between works are small in this edition
         "drop": [34, 36, 38, 40, 42, 44, 46, 48, 50, 52, 54, 56, 57, 58, 59, 60, 62, 63, 66, 67, 70, 71, 74, 75, 78, 79, 82, 83, 86, 87, 90, 91, 94, 95, 98, 99, 102, 103, 106, 107, 110, 111, 114, 115, 118, 119, 122, 123, 126, 127, 130, 131, 134, 135, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199, 200, 201, 202, 203, 204, 205, 206, 207, 208, 209, 210, 211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 238, 239, 242, 243, 246, 247, 250, 251, 254, 255, 258, 259, 262, 263, 266, 267, 270, 271, 274, 275, 277, 278, 279, 282, 283, 286, 287, 290, 291, 294, 295, 298, 299, 302, 303, 306, 307, 310, 311, 314, 315, 318, 319, 322, 323, 326, 327, 330, 331, 334, 335, 338, 339, 342, 343, 346, 347, 350, 351, 353, 354, 356, 357, 360, 361, 364, 365, 368, 369, 372, 373, 376, 377, 380, 381, 384, 385, 386, 388, 389, 392, 393, 396, 397, 400, 401, 404, 405, 408, 409, 412, 413, 416, 417, 420, 421, 424, 425, 428, 429, 432, 433, 436, 437, 440, 441, 444, 445, 448, 449, 452, 453, 456, 457, 460, 461, 464, 465, 468, 469, 472, 473, 476, 477, 480, 481, 484, 485, 488, 489, 492, 493, 495, 496, 497, 498, 499, 500],
         "cols": {33: 43, 61: 5, 237: 277, 280: 319, 309: 349, 355: 393, 374: 411, 383: 421, 387: 425,
                  410: 447, 458: 495, 475: 513}},
    # PG 48: Greek pages only (Latin pages excluded and dropped); anchors fitted to Migne columns
    48: {"in_order": True, "min_gap": 150,
         "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15, 18, 19, 22, 23, 26, 27, 30, 31, 34, 35, 38, 39, 42, 43, 46, 47, 50, 51, 54, 55, 58, 59, 62, 63, 66, 67, 70, 71, 74, 75, 77, 78, 79, 82, 83, 86, 87, 90, 91, 94, 95, 98, 99, 101, 102, 103, 106, 107, 110, 111, 114, 115, 118, 119, 122, 123, 126, 127, 130, 131, 134, 135, 138, 139, 142, 143, 146, 147, 150, 151, 154, 155, 158, 159, 162, 163, 166, 167, 170, 171, 174, 175, 178, 179, 182, 183, 186, 187, 190, 191, 194, 195, 198, 199, 202, 203, 206, 207, 210, 211, 214, 215, 218, 219, 222, 223, 226, 227, 230, 231, 234, 235, 238, 239, 242, 243, 246, 247, 250, 251, 254, 255, 258, 259, 262, 263, 266, 267, 270, 271, 274, 275, 278, 279, 282, 283, 286, 287, 290, 291, 294, 295, 298, 299, 302, 303, 306, 307, 310, 311, 314, 315, 318, 319, 321, 322, 323, 326, 327, 330, 331, 334, 335, 338, 339, 342, 343, 346, 347, 350, 351, 354, 355, 358, 359, 362, 363, 366, 367, 370, 371, 374, 375, 378, 379, 382, 383, 386, 387, 390, 391, 394, 395, 398, 399, 402, 403, 406, 407, 410, 411, 414, 415, 418, 419, 422, 423, 424, 426, 427, 430, 431, 434, 435, 438, 439, 442, 443, 446, 447, 450, 451, 454, 455, 458, 459, 462, 463, 466, 467, 470, 471, 474, 475, 478, 479, 482, 483, 486, 487, 490, 491, 494, 495, 498, 499, 502, 503, 506, 507, 510, 511, 514, 515, 518, 519, 522, 523, 526, 527, 530, 531, 534, 535, 538, 539, 542, 543, 546, 547, 550, 551, 554, 555, 558, 559, 562, 563, 566, 567, 570, 571, 574, 575, 577, 578, 579, 580, 581, 582, 583, 584, 585, 586, 587, 588, 589, 590, 591, 592, 593, 594, 595, 596, 597, 598, 599, 600, 601],
         "cols": {13: 533, 80: 599, 104: 623, 324: 843, 425: 945}},
    # PG 49: Greek pages only (Latin pages excluded and dropped); anchors fitted to Migne columns
    49: {"in_order": True, "min_gap": 150,
         "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 18, 19, 22, 23, 26, 27, 30, 31, 34, 35, 38, 39, 42, 43, 46, 47, 50, 51, 54, 55, 58, 59, 62, 63, 66, 67, 70, 71, 74, 75, 78, 79, 82, 83, 86, 87, 90, 91, 94, 95, 98, 99, 102, 103, 106, 107, 110, 111, 114, 115, 118, 119, 122, 123, 126, 127, 130, 131, 134, 135, 138, 139, 142, 143, 146, 147, 150, 151, 154, 155, 158, 159, 162, 163, 166, 167, 170, 171, 174, 175, 178, 179, 182, 183, 186, 187, 190, 191, 194, 195, 198, 199, 202, 203, 206, 207, 210, 211, 214, 215, 218, 219, 222, 223, 226, 227, 230, 231, 234, 235, 238, 239, 242, 243, 246, 247, 250, 251, 254, 255, 258, 259, 262, 263, 266, 267, 270, 274, 275, 278, 279, 282, 283, 286, 287, 290, 291, 294, 295, 298, 299, 302, 303, 306, 307, 310, 311, 314, 315, 318, 319, 322, 323, 326, 327, 330, 331, 334, 335, 338, 339, 342, 344, 346, 347, 350, 351, 354, 355, 358, 359, 362, 363, 366, 367, 370, 371, 374, 375, 378, 379, 382, 383, 386, 387, 390, 391, 394, 395, 398, 399, 402, 403, 406, 407, 410, 411, 412, 413, 414, 415],
         "cols": {16: 15, 224: 223, 241: 241, 273: 277, 345: 351, 357: 363, 368: 373, 388: 393, 393: 399}},
    # PG 50: Greek pages only (Latin pages excluded and dropped); anchors fitted to Migne columns
    50: {"in_order": True, "min_gap": 150,
         "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 19, 20, 23, 24, 27, 28, 31, 32, 35, 36, 39, 40, 43, 44, 47, 48, 51, 52, 55, 56, 59, 60, 63, 64, 67, 69, 71, 72, 75, 76, 79, 80, 83, 84, 87, 88, 91, 92, 95, 96, 99, 100, 103, 104, 107, 108, 111, 112, 115, 116, 119, 120, 123, 124, 125, 127, 128, 131, 132, 135, 136, 139, 140, 143, 144, 147, 148, 151, 152, 155, 156, 159, 160, 163, 164, 167, 168, 171, 172, 175, 176, 179, 180, 182, 183, 184, 187, 188, 191, 192, 195, 196, 199, 200, 203, 204, 207, 208, 211, 212, 215, 216, 219, 220, 223, 224, 227, 228, 231, 232, 235, 236, 239, 240, 243, 244, 247, 248, 251, 252, 255, 256, 259, 260, 263, 264, 267, 268, 271, 272, 275, 276, 279, 280, 283, 284, 287, 288, 291, 292, 295, 296, 299, 300, 303, 304, 307, 308, 311, 312, 315, 316, 319, 320, 323, 324, 327, 328, 331, 332, 335, 336, 339, 340, 343, 344, 347, 348, 351, 352, 355, 356, 359, 360, 363, 364, 367, 368, 371, 372, 375, 376, 379, 380, 383, 384, 387, 388, 391, 392, 395, 396, 399, 400, 403, 404, 407, 408, 411, 412, 415, 416, 419, 420, 422, 423, 424, 425, 426, 427, 428, 429, 430, 431, 432, 433, 434, 435, 436, 437, 438, 439, 440, 441, 442],
         "cols": {14: 417, 126: 529, 185: 587}},
    # PG 51: Greek pages only (Latin pages, p233 and p264 excluded and dropped); one anchor: col = 2e + 17
    51: {"in_order": True, "min_gap": 150,
         "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18, 20, 21, 24, 25, 28, 29, 32, 33, 36, 37, 40, 41, 44, 45, 48, 49, 52, 53, 56, 57, 60, 61, 64, 65, 67, 70, 71, 74, 75, 78, 79, 82, 83, 86, 87, 90, 91, 94, 95, 98, 99, 102, 103, 106, 107, 110, 111, 114, 115, 118, 119, 122, 123, 126, 127, 130, 131, 134, 135, 138, 139, 142, 143, 146, 147, 150, 151, 154, 155, 158, 159, 162, 163, 166, 167, 170, 171, 174, 175, 178, 179, 182, 183, 186, 187, 190, 191, 194, 195, 198, 199, 202, 203, 206, 207, 210, 211, 214, 215, 218, 219, 222, 223, 226, 227, 230, 231, 233, 234, 236, 237, 240, 241, 244, 245, 248, 249, 252, 253, 256, 257, 260, 261, 263, 264, 266, 267, 270, 271, 274, 275, 278, 279, 282, 283, 286, 287, 290, 291, 294, 295, 298, 299, 302, 303, 306, 307, 310, 311, 314, 315, 318, 319, 322, 323, 326, 327, 330, 331, 334, 335, 338, 339, 342, 343, 346, 347, 350, 351, 354, 355, 358, 359, 362, 363, 366, 367, 370, 371, 374, 375, 378, 379, 382, 383, 386, 387, 390, 391, 393, 394, 395, 396, 397, 398, 399],
         "cols": {16: 17}},
    # PG 52: Greek pages only (Latin pages excluded and dropped); anchors from the page heads and known starts
    52: {"in_order": True, "min_gap": 150,
         "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 19, 20, 23, 24, 27, 28, 31, 32, 35, 36, 39, 40, 43, 44, 46, 47, 48, 49, 50, 53, 54, 56, 57, 58, 61, 62, 63, 64, 67, 68, 71, 72, 75, 76, 79, 80, 83, 84, 87, 88, 91, 92, 95, 96, 99, 100, 103, 104, 107, 108, 111, 112, 115, 116, 119, 120, 123, 124, 127, 128, 131, 132, 135, 136, 139, 140, 143, 144, 147, 148, 151, 152, 155, 156, 159, 160, 161, 163, 164, 165, 166, 167, 169, 170, 173, 174, 177, 178, 181, 182, 185, 186, 189, 190, 193, 194, 197, 198, 201, 202, 205, 206, 209, 210, 213, 214, 217, 218, 221, 222, 225, 226, 229, 230, 233, 234, 237, 238, 241, 242, 245, 246, 249, 250, 253, 254, 257, 258, 261, 262, 265, 266, 269, 270, 273, 274, 277, 278, 281, 282, 285, 286, 289, 290, 293, 294, 297, 298, 299, 301, 302, 305, 306, 309, 310, 313, 314, 317, 318, 321, 322, 325, 326, 329, 330, 333, 334, 337, 338, 341, 342, 345, 346, 349, 350, 353, 354, 357, 358, 361, 362, 365, 366, 367, 368, 369, 370, 371, 372, 373, 375, 376, 379, 380, 383, 384, 387, 388, 391, 392, 395, 396, 399, 400, 403, 404, 407, 408, 411, 412, 415, 416, 419, 420, 423, 424, 427, 428, 431, 432, 435, 436, 439, 440, 443, 444, 447, 448, 451, 452, 455, 456, 459, 460, 462, 463, 464, 465, 466, 467, 468, 469, 470, 471, 472, 473, 474, 475, 476, 477, 478, 479, 480, 481, 482],
         "cols": {17: 391, 51: 427, 59: 435, 70: 449, 101: 479, 150: 529, 168: 549, 374: 757}},
    # PG 53: Greek pages only (Latin pages excluded and dropped)
    53: {"in_order": True, "min_gap": 150,
         "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 24, 25, 28, 29, 32, 33, 36, 37, 40, 41, 44, 45, 48, 49, 52, 53, 56, 57, 60, 61, 64, 65, 68, 69, 72, 73, 76, 77, 80, 81, 84, 85, 88, 89, 92, 93, 96, 97, 100, 101, 104, 105, 108, 109, 112, 113, 116, 117, 120, 121, 124, 125, 128, 129, 132, 133, 136, 137, 140, 141, 144, 145, 148, 149, 152, 153, 156, 157, 160, 161, 164, 165, 168, 169, 172, 173, 176, 177, 180, 181, 184, 185, 188, 189, 192, 193, 196, 197, 200, 201, 204, 205, 208, 209, 212, 213, 216, 217, 220, 221, 224, 225, 228, 229, 232, 233, 236, 237, 240, 241, 244, 245, 248, 249, 252, 253, 256, 257, 260, 261, 264, 265, 268, 269, 272, 273, 276, 277, 280, 281, 284, 285, 288, 289, 292, 293, 296, 297, 300, 301, 304, 305, 308, 309, 312, 313, 316, 317, 320, 321, 324, 325, 328, 329, 332, 333, 336, 337, 340, 341, 344, 345, 348, 349, 352, 353, 356, 357, 360, 361, 364, 365, 368, 369, 372, 373, 376, 377, 380, 381, 384, 385, 387, 388, 389, 390, 391, 392, 393, 394, 395, 396, 397],
         "cols": {23: 21}},
    # PG 54: Greek pages only (Latin pages excluded and dropped)
    54: {"in_order": True, "min_gap": 150,
         "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13, 16, 17, 20, 21, 24, 25, 28, 29, 32, 33, 36, 37, 40, 41, 44, 45, 48, 49, 52, 53, 56, 57, 60, 61, 64, 65, 68, 69, 72, 73, 76, 77, 80, 81, 84, 85, 88, 89, 92, 93, 96, 97, 100, 101, 104, 105, 108, 109, 112, 113, 116, 117, 120, 121, 124, 125, 128, 129, 132, 133, 136, 137, 140, 141, 144, 145, 148, 149, 152, 153, 156, 157, 160, 161, 164, 165, 168, 169, 172, 173, 176, 177, 180, 181, 184, 185, 188, 189, 192, 193, 196, 197, 200, 201, 204, 205, 208, 209, 212, 213, 216, 217, 220, 221, 224, 225, 228, 229, 232, 233, 236, 237, 240, 241, 244, 245, 248, 249, 252, 253, 256, 257, 260, 261, 264, 265, 268, 269, 272, 273, 276, 277, 280, 281, 284, 285, 288, 289, 292, 293, 296, 297, 300, 301, 304, 305, 308, 309, 312, 313, 316, 317, 320, 321, 324, 325, 328, 329, 332, 333, 335, 336, 337, 338, 339, 340, 341, 342, 343, 344, 345, 346, 347, 348, 349, 350, 351, 352, 353],
         "cols": {11: 385}},
    # PG 55: Greek pages only (Latin pages excluded and dropped)
    55: {"in_order": True, "min_gap": 150,
         "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 30, 31, 34, 35, 38, 39, 42, 43, 46, 47, 50, 51, 54, 55, 58, 59, 62, 63, 66, 67, 70, 71, 74, 75, 78, 79, 82, 83, 86, 87, 90, 91, 94, 95, 98, 99, 102, 103, 106, 107, 110, 111, 114, 115, 118, 119, 122, 123, 126, 127, 130, 131, 134, 135, 138, 139, 142, 143, 147, 150, 151, 154, 155, 158, 159, 162, 163, 166, 167, 170, 171, 174, 175, 178, 179, 182, 183, 186, 187, 190, 191, 194, 195, 198, 199, 202, 203, 206, 207, 210, 211, 214, 215, 218, 219, 222, 223, 226, 227, 230, 231, 234, 235, 238, 239, 242, 243, 246, 247, 250, 251, 254, 255, 258, 259, 262, 263, 266, 267, 270, 271, 274, 275, 278, 279, 282, 283, 286, 287, 290, 291, 294, 295, 298, 299, 302, 303, 306, 307, 310, 311, 314, 315, 318, 319, 322, 323, 326, 327, 330, 331, 334, 335, 338, 339, 342, 343, 346, 347, 350, 351, 354, 355, 358, 359, 362, 363, 366, 367, 370, 371, 374, 375, 378, 379, 382, 383, 386, 387, 390, 391, 394, 395, 398, 399, 402, 403, 406, 407, 410, 411, 414, 415, 418, 419, 422, 423, 426, 427, 430, 431, 434, 435, 438, 439, 442, 443, 446, 447, 450, 451, 454, 455, 458, 459, 462, 463, 466, 467, 470, 471, 474, 475, 478, 479, 482, 483, 486, 487, 490, 491, 494, 495, 498, 499, 502, 503, 506, 507, 510, 511, 514, 515, 518, 519, 522, 523, 526, 527, 530, 531, 534, 535, 538, 539, 542, 543, 546, 547, 550, 551, 554, 558, 559, 562, 563, 566, 567, 570, 571, 574, 575, 578, 579, 582, 583, 586, 587, 590, 591, 594, 595, 598, 599, 602, 603, 606, 607, 610, 611, 614, 615, 618, 619, 622, 623, 626, 627, 630, 631, 634, 635, 638, 639, 642, 643, 646, 647, 650, 651, 654, 655, 658, 659, 662, 663, 666, 667, 670, 671, 674, 675, 678, 679, 682, 683, 686, 687, 690, 691, 694, 695, 698, 699, 702, 703, 706, 707, 710, 711, 714, 715, 718, 719, 722, 723, 726, 727, 730, 731, 734, 735, 738, 739, 742, 743, 746, 747, 750, 751, 754, 755, 758, 759, 762, 763, 766, 767, 770, 771, 774, 775, 777, 778, 779, 780, 781, 782, 783],
         "cols": {28: 35, 148: 155, 555: 561}},
    # PG 56: Greek pages only (Latin pages excluded and dropped)
    56: {"in_order": True, "min_gap": 150,
         "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 18, 19, 22, 23, 26, 27, 30, 31, 34, 35, 38, 39, 42, 43, 46, 47, 50, 51, 54, 55, 58, 59, 62, 63, 66, 67, 70, 71, 74, 75, 78, 79, 82, 83, 86, 87, 90, 91, 94, 95, 98, 99, 100, 102, 103, 106, 107, 110, 111, 114, 115, 118, 119, 122, 123, 126, 127, 130, 131, 134, 135, 138, 139, 142, 143, 146, 147, 150, 151, 154, 155, 158, 159, 162, 163, 166, 167, 170, 171, 174, 175, 178, 179, 182, 183, 186, 187, 190, 191, 194, 195, 198, 199, 202, 203, 206, 207, 210, 211, 214, 215, 218, 219, 222, 223, 226, 227, 230, 231, 234, 235, 238, 239, 242, 243, 246, 247, 249, 250, 251, 254, 255, 258, 259, 262, 263, 266, 267, 270, 271, 274, 275, 278, 279, 282, 283, 286, 287, 290, 291, 294, 295, 296, 297, 298, 299, 300, 301, 302, 303, 304, 305, 306, 308, 309, 312, 313, 316, 317, 320, 321, 324, 325, 328, 329, 332, 333, 336, 337, 340, 341, 344, 345, 348, 349, 352, 353, 356, 357, 360, 361, 364, 365, 368, 369, 372, 373, 376, 377, 380, 381, 384, 385, 388, 390, 391, 394, 395, 398, 399, 402, 403, 406, 407, 410, 411, 414, 415, 418, 419, 422, 423, 426, 427, 430, 431, 434, 435, 438, 439, 442, 443, 446, 447, 450, 451, 454, 455, 458, 459, 462, 463, 466, 467, 470, 471, 474, 475, 478, 479, 482, 484, 486, 487, 490, 491, 494, 495, 498, 499, 502, 503, 506, 507, 509, 510, 511, 514, 515, 518, 519, 522, 523, 526, 527, 530, 531, 534, 535, 538, 539, 542, 543, 546, 547, 550, 551, 554, 555, 558, 559, 562, 563, 566, 567, 570, 571, 574, 575, 578, 579, 582, 583, 586, 587, 590, 591, 593, 594, 595, 596, 597, 598, 599, 600, 601, 602, 603, 604, 605, 606, 607, 608, 609, 610, 611, 612, 613, 614, 615, 616, 617, 618, 619, 620, 621, 622, 623, 624, 625, 626, 627, 628, 629, 630, 631, 632, 633, 634, 635, 636, 637, 638, 639, 640, 641, 642, 643, 644, 645, 646, 647, 648, 649, 650, 651, 652, 653, 654, 655, 656, 657, 658, 659, 660, 661, 662, 663, 664, 665, 666, 667, 668, 669, 670, 671, 672, 673, 674, 675, 676, 677, 678, 679, 680, 681, 682, 683, 684, 685, 686, 687, 688, 689, 690, 691, 692, 693, 694, 695, 696, 697, 698, 699, 700, 701, 702, 703, 704, 705, 706, 707, 708, 709, 710, 711, 712, 713, 714, 715, 716, 717, 718, 719, 720, 721, 722, 723, 724, 725, 726, 727, 728, 729, 730, 731, 732, 733, 734, 735, 736, 737, 738, 739, 740, 741, 742, 743, 744, 745, 746, 747, 748, 749, 750, 751, 752, 753, 754, 755, 756, 757, 758, 759, 760, 761, 762, 763, 764, 765, 766, 767, 768, 769, 770, 771, 772, 773, 774, 775],
         "cols": {16: 13, 248: 245, 285: 303, 387: 395, 508: 517}},
    # PG 57: Greek pages only (Latin pages excluded and dropped)
    57: {"in_order": True, "min_gap": 150,
         "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 29, 30, 33, 34, 37, 38, 41, 42, 45, 46, 49, 50, 53, 54, 57, 58, 61, 62, 65, 66, 69, 70, 73, 74, 77, 78, 81, 82, 85, 86, 89, 90, 93, 94, 97, 98, 101, 102, 105, 106, 109, 110, 113, 114, 117, 118, 121, 122, 125, 126, 129, 130, 133, 134, 137, 138, 141, 142, 145, 146, 149, 150, 153, 154, 157, 158, 161, 162, 165, 166, 169, 170, 173, 174, 177, 178, 181, 182, 185, 186, 189, 190, 193, 194, 197, 198, 201, 202, 205, 206, 209, 210, 213, 214, 217, 218, 221, 222, 225, 226, 229, 230, 233, 234, 237, 238, 241, 242, 245, 246, 249, 250, 253, 254, 257, 258, 261, 262, 265, 266, 269, 270, 273, 274, 277, 278, 281, 282, 285, 286, 289, 290, 293, 294, 297, 298, 301, 302, 305, 306, 309, 310, 313, 314, 317, 318, 321, 322, 325, 326, 329, 330, 333, 334, 337, 338, 341, 342, 345, 346, 349, 350, 353, 354, 357, 358, 361, 362, 365, 366, 369, 370, 373, 374, 377, 378, 381, 382, 385, 386, 389, 390, 393, 394, 397, 398, 400, 401, 402, 403],
         "cols": {27: 13, 103: 175}},
    # PG 58: Greek pages only (Latin pages excluded and dropped)
    58: {"in_order": True, "min_gap": 150,
         "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 13, 14, 17, 18, 21, 22, 25, 26, 29, 30, 33, 34, 37, 38, 41, 42, 45, 46, 49, 50, 53, 54, 57, 58, 61, 62, 65, 66, 69, 70, 73, 74, 77, 78, 81, 82, 85, 86, 89, 90, 93, 94, 97, 98, 101, 102, 105, 106, 109, 110, 113, 114, 117, 118, 121, 122, 125, 126, 129, 130, 133, 134, 137, 138, 141, 142, 145, 146, 149, 150, 153, 154, 157, 158, 161, 162, 165, 166, 169, 170, 173, 174, 177, 178, 181, 182, 185, 186, 189, 190, 193, 194, 197, 198, 201, 202, 205, 206, 209, 210, 213, 214, 217, 218, 221, 222, 225, 226, 229, 230, 233, 234, 237, 238, 241, 242, 245, 246, 249, 250, 253, 254, 257, 258, 261, 262, 265, 266, 269, 270, 273, 274, 277, 278, 281, 282, 285, 286, 289, 290, 293, 294, 297, 298, 301, 302, 305, 306, 309, 310, 313, 314, 317, 318, 321, 322, 325, 326, 329, 330, 333, 334, 335, 336, 337, 338, 339, 340, 341, 342, 343, 344, 345, 346, 347, 348, 349, 350, 351, 352, 353, 354, 355, 356, 357, 358, 359, 360, 361, 362, 363, 364, 365, 366, 367, 368, 369, 370, 371, 372, 373, 374, 375, 376, 377, 378, 379, 380, 381, 382, 383, 384, 385, 386, 387, 388, 389, 390, 391, 392, 393, 394, 395, 396, 397, 398, 399, 400, 401, 402, 403, 404, 405, 406, 407, 408, 409, 410, 411, 412, 413, 414, 415, 416, 417, 418, 419, 420, 421, 422, 423, 424, 425, 426, 427, 428, 429, 430, 431, 432, 433, 434, 435, 436, 437, 438, 439, 440, 441, 442, 443, 444, 445, 446, 447, 448, 449, 450, 451, 452, 453, 454, 455, 456, 457, 458, 459, 460, 461, 462, 463, 464, 465, 466, 467, 468, 469, 470, 471, 472],
         "cols": {11: 471}},
    # PG 59: Greek pages only (Latin pages excluded and dropped)
    59: {"in_order": True, "min_gap": 150,
         "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 27, 28, 31, 32, 35, 36, 39, 40, 43, 44, 47, 48, 51, 52, 55, 56, 59, 60, 63, 64, 67, 68, 71, 72, 75, 76, 79, 80, 83, 84, 87, 88, 91, 92, 95, 96, 99, 100, 103, 104, 107, 108, 111, 112, 115, 116, 119, 120, 123, 124, 127, 128, 131, 132, 135, 136, 139, 140, 143, 144, 147, 148, 151, 152, 155, 156, 159, 160, 163, 164, 167, 168, 171, 172, 175, 176, 179, 180, 183, 184, 187, 188, 191, 192, 195, 196, 199, 200, 203, 204, 207, 208, 211, 212, 215, 216, 219, 220, 223, 224, 227, 228, 231, 232, 235, 236, 239, 240, 243, 244, 247, 248, 251, 252, 255, 256, 259, 260, 263, 264, 267, 268, 271, 272, 275, 276, 279, 280, 283, 284, 287, 288, 291, 292, 295, 296, 299, 300, 303, 304, 307, 308, 311, 312, 315, 316, 319, 320, 323, 324, 327, 328, 331, 332, 335, 336, 339, 340, 343, 344, 347, 348, 351, 352, 355, 356, 359, 360, 363, 364, 367, 368, 371, 372, 375, 376, 379, 380, 383, 384, 387, 388, 391, 392, 395, 396, 399, 400, 403, 404, 407, 408, 411, 412, 415, 416, 419, 420, 423, 424, 427, 428, 431, 432, 435, 436, 439, 440, 443, 444, 447, 448, 451, 452, 455, 456, 459, 460, 463, 464, 467, 468, 471, 472, 475, 476, 479, 480, 483, 484, 487, 488, 491, 492, 495, 496, 499, 500, 503, 504, 507, 508, 511, 512, 515, 516, 519, 520, 523, 524, 527, 528, 531, 532, 535, 536, 539, 540, 543, 544, 547, 548, 551, 552, 555, 556, 559, 560, 563, 564, 567, 568, 571, 572, 575, 576, 579, 580, 583, 584, 587, 588, 591, 592, 595, 596, 599, 600, 603, 604, 607, 608, 611, 612, 615, 616, 619, 620, 623, 624, 627, 628, 631, 632, 635, 636, 639, 640, 643, 644, 647, 648, 651, 652, 655, 656, 659, 660, 663, 664, 667, 668, 671, 672, 675, 676, 679, 680, 683, 684, 687, 688, 691, 692, 695, 696, 699, 700, 703, 704, 707, 708, 711, 712, 715, 716, 719, 720, 723, 724, 727, 728, 731, 732, 735, 736, 739, 740, 743, 744, 747, 748, 751, 752, 755, 756, 759, 760, 763, 764, 767, 768, 769, 770, 771, 772, 773, 774, 775, 776],
         "cols": {23: 19}},
    # PG 60: Greek pages only (Latin pages excluded and dropped)
    60: {"in_order": True, "min_gap": 150,
         "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 18, 19, 22, 23, 26, 27, 30, 31, 34, 35, 38, 39, 42, 43, 46, 47, 50, 51, 54, 55, 58, 59, 62, 63, 66, 67, 70, 71, 74, 75, 78, 79, 82, 83, 86, 87, 90, 91, 94, 95, 98, 99, 102, 103, 106, 107, 110, 111, 114, 115, 118, 119, 122, 123, 126, 127, 130, 131, 134, 135, 138, 139, 142, 143, 146, 147, 150, 151, 154, 155, 158, 159, 162, 163, 166, 167, 170, 171, 174, 175, 178, 179, 182, 183, 186, 187, 190, 191, 194, 195, 198, 199, 202, 203, 206, 207, 210, 211, 214, 215, 218, 219, 222, 223, 226, 227, 230, 231, 234, 235, 238, 239, 242, 243, 246, 247, 250, 251, 254, 255, 258, 259, 262, 263, 266, 267, 270, 271, 274, 275, 278, 279, 282, 283, 286, 287, 290, 291, 294, 295, 298, 299, 302, 303, 306, 307, 310, 311, 314, 315, 318, 319, 322, 323, 326, 327, 330, 331, 334, 335, 338, 339, 342, 343, 346, 347, 350, 351, 354, 355, 358, 359, 362, 363, 366, 367, 370, 371, 374, 375, 378, 379, 382, 383, 386, 387, 389, 391, 393, 396, 397, 400, 401, 404, 405, 408, 409, 412, 413, 416, 417, 420, 421, 424, 425, 428, 429, 432, 433, 436, 437, 440, 441, 444, 445, 448, 449, 452, 453, 456, 457, 460, 461, 464, 465, 468, 469, 472, 473, 476, 477, 480, 481, 484, 485, 488, 489, 492, 493, 496, 497, 500, 501, 504, 505, 508, 509, 512, 513, 516, 517, 520, 521, 524, 525, 528, 529, 532, 533, 536, 537, 540, 541, 544, 545, 548, 549, 552, 553, 556, 557, 560, 561, 564, 565, 568, 569, 572, 573, 576, 577, 580, 581, 584, 585, 588, 589, 592, 593, 596, 597, 600, 601, 604, 605, 608, 609, 612, 613, 616, 617, 620, 621, 624, 625, 628, 629, 632, 633, 636, 637, 640, 641, 644, 645, 648, 649, 652, 653, 656, 657, 660, 661, 664, 665, 668, 669, 672, 673, 676, 677, 680, 681, 684, 685, 688, 689, 692, 693, 696, 697, 700, 701, 704, 705, 708, 709, 712, 713, 716, 717, 720, 721, 724, 725, 728, 729, 732, 733, 736, 737, 740, 741, 744, 745, 748, 749, 752, 753, 756, 757, 760, 761, 764, 765, 768, 769, 772, 773, 776, 777, 779, 780, 781, 782, 783, 784],
         "cols": {15: 13, 606: 605}},
    # PG 61: Greek pages only (Latin pages excluded and dropped)
    61: {"in_order": True, "min_gap": 150,
         "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 20, 21, 24, 25, 28, 29, 32, 33, 36, 37, 40, 41, 44, 45, 48, 49, 52, 53, 56, 57, 60, 61, 64, 65, 68, 69, 72, 73, 76, 77, 80, 81, 84, 85, 88, 89, 92, 93, 96, 97, 100, 101, 104, 105, 108, 109, 112, 113, 116, 117, 120, 121, 124, 125, 128, 129, 132, 133, 136, 137, 140, 141, 144, 145, 148, 149, 152, 153, 156, 157, 160, 161, 164, 165, 168, 169, 172, 173, 176, 177, 180, 181, 184, 185, 188, 189, 192, 193, 196, 197, 200, 201, 204, 205, 208, 209, 212, 213, 216, 217, 220, 221, 224, 225, 228, 229, 232, 233, 236, 237, 240, 241, 244, 245, 248, 249, 252, 253, 256, 257, 260, 261, 264, 265, 268, 269, 272, 273, 276, 277, 280, 281, 284, 285, 288, 289, 292, 293, 296, 297, 300, 301, 304, 305, 308, 309, 312, 313, 316, 317, 320, 321, 324, 325, 328, 329, 332, 333, 336, 337, 340, 341, 344, 345, 348, 349, 352, 353, 356, 357, 360, 361, 364, 365, 368, 369, 372, 373, 376, 377, 380, 381, 384, 385, 388, 389, 392, 393, 396, 397, 400, 401, 404, 405, 408, 409, 412, 413, 416, 417, 420, 421, 424, 425, 428, 429, 432, 433, 436, 437, 440, 441, 444, 445, 448, 449, 452, 453, 456, 457, 460, 461, 464, 465, 468, 469, 472, 473, 476, 477, 480, 481, 484, 485, 488, 489, 492, 493, 496, 497, 500, 501, 504, 505, 508, 509, 512, 513, 516, 517, 520, 521, 524, 525, 528, 529, 532, 533, 536, 537, 540, 541, 544, 545, 548, 549, 552, 553, 556, 557, 560, 561, 564, 565, 568, 569, 572, 573, 576, 577, 580, 581, 584, 585, 588, 589, 592, 593, 596, 597, 600, 601, 604, 605, 608, 609, 612, 613, 616, 617, 620, 621, 624, 625, 628, 629, 632, 633, 636, 637, 640, 641, 644, 645, 648, 649, 652, 653, 656, 657, 660, 661, 664, 665, 668, 669, 672, 673, 676, 677, 680, 681, 684, 685, 688, 689, 692, 693, 696, 697, 700, 701, 704, 705, 708, 709, 712, 713, 716, 717, 720, 721, 724, 725, 728, 729, 732, 733, 736, 737, 740, 741, 744, 745, 748, 749, 752, 753, 756, 757, 760, 761, 764, 765, 768, 769, 772, 773, 776, 777, 780, 781, 784, 785, 788, 789, 792, 793, 796, 797, 800, 801, 804, 805, 808, 809, 810, 811, 812, 813, 814, 815],
         "cols": {18: 11}},
    # PG 62: Greek pages only (Latin pages excluded and dropped)
    62: {"in_order": True, "min_gap": 150,
         "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15, 18, 19, 22, 23, 26, 27, 30, 31, 34, 35, 38, 39, 42, 43, 46, 47, 50, 51, 54, 55, 58, 59, 62, 63, 66, 67, 70, 71, 74, 75, 78, 79, 82, 83, 86, 87, 90, 91, 94, 95, 98, 99, 102, 103, 106, 107, 110, 111, 114, 115, 118, 119, 122, 123, 126, 127, 130, 131, 134, 135, 138, 139, 142, 143, 146, 147, 150, 151, 154, 155, 158, 159, 162, 163, 166, 167, 170, 171, 174, 175, 178, 179, 182, 183, 186, 187, 190, 191, 194, 195, 198, 199, 202, 203, 206, 207, 210, 211, 214, 215, 218, 219, 222, 223, 226, 227, 230, 231, 234, 235, 238, 239, 242, 243, 246, 247, 250, 251, 254, 255, 258, 259, 262, 263, 266, 267, 270, 271, 274, 275, 278, 279, 282, 283, 286, 287, 290, 291, 294, 295, 298, 299, 302, 303, 306, 307, 310, 311, 314, 315, 318, 319, 322, 323, 326, 327, 330, 331, 334, 335, 338, 339, 342, 343, 346, 347, 350, 351, 354, 355, 358, 359, 362, 363, 366, 367, 370, 371, 374, 375, 378, 379, 382, 383, 386, 387, 390, 391, 394, 395, 398, 399, 402, 403, 406, 407, 410, 411, 414, 415, 418, 419, 422, 423, 426, 427, 430, 431, 434, 435, 438, 439, 442, 443, 446, 447, 450, 451, 454, 455, 458, 459, 462, 463, 466, 467, 470, 471, 474, 475, 478, 479, 482, 483, 486, 487, 490, 491, 494, 495, 498, 499, 502, 503, 506, 507, 510, 511, 514, 515, 518, 519, 522, 523, 526, 527, 530, 531, 534, 535, 538, 539, 542, 543, 546, 547, 550, 551, 554, 555, 558, 559, 562, 563, 566, 567, 570, 571, 574, 575, 578, 579, 582, 583, 586, 587, 590, 591, 594, 595, 598, 599, 602, 603, 606, 607, 610, 611, 614, 615, 618, 619, 622, 623, 626, 627, 630, 631, 634, 635, 638, 639, 642, 643, 646, 647, 650, 651, 654, 655, 658, 659, 662, 663, 666, 667, 670, 671, 674, 675, 678, 679, 682, 683, 686, 687, 690, 691, 694, 695, 698, 699, 702, 703, 706, 707, 710, 711, 714, 715, 718, 719, 722, 723, 726, 727, 730, 731, 734, 735, 738, 739, 742, 743, 746, 747, 750, 751, 754, 755, 758, 759, 762, 763, 766, 767, 770, 771, 774, 775, 778, 779, 782, 784, 785, 786, 787, 788, 789],
         "cols": {13: 9}},
    # PG 63: Greek pages only (Latin pages excluded and dropped)
    63: {"in_order": True, "min_gap": 150,
         "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 19, 21, 22, 25, 26, 29, 30, 33, 34, 37, 38, 41, 42, 45, 46, 49, 50, 53, 54, 57, 58, 61, 62, 65, 66, 69, 70, 73, 74, 77, 78, 81, 82, 85, 86, 89, 90, 93, 94, 97, 98, 101, 102, 105, 106, 109, 110, 113, 114, 117, 118, 121, 122, 125, 126, 128, 131, 132, 135, 136, 139, 140, 143, 144, 147, 148, 151, 152, 155, 156, 159, 160, 163, 164, 167, 168, 171, 172, 175, 176, 179, 180, 183, 184, 187, 188, 191, 192, 195, 196, 199, 200, 203, 204, 207, 208, 211, 212, 215, 216, 219, 220, 223, 224, 227, 228, 231, 232, 235, 236, 239, 240, 243, 244, 246, 247, 248, 249, 250, 251, 252, 253, 254, 255, 256, 257, 258, 259, 260, 261, 262, 263, 264, 265, 266, 267, 268, 269, 270, 271, 272, 273, 274, 275, 276, 277, 278, 279, 280, 281, 282, 283, 284, 285, 286, 287, 288, 289, 290, 291, 292, 293, 294, 295, 296, 297, 298, 299, 300, 301, 302, 303, 304, 305, 306, 307, 308, 309, 310, 311, 312, 313, 314, 315, 316, 317, 318, 319, 320, 321, 322, 323, 324, 325, 326, 327, 328, 329, 330, 331, 332, 333, 334, 335, 336, 337, 338, 339, 340, 341, 342, 343, 344, 345, 346, 347, 348, 349, 350, 351, 352, 353, 354, 355, 356, 357, 358, 359, 360, 361, 362, 363, 364, 365, 366, 367, 368, 369, 371, 372, 375, 376, 379, 380, 382, 385, 386, 389, 390, 393, 394, 397, 398, 401, 402, 405, 406, 409, 410, 413, 414, 417, 418, 421, 422, 425, 426, 429, 430, 433, 434, 437, 438, 441, 442, 445, 446, 449, 450, 453, 454, 457, 458, 461, 462, 465, 467, 468, 469, 474, 477, 478, 481, 482, 485, 486, 489, 490, 493, 494, 497, 498, 501, 502, 505, 506, 509, 510, 513, 514, 517, 518, 521, 522, 525, 526, 529, 530, 533, 534, 537, 538, 541, 542, 545, 546, 549, 550, 553, 554, 557, 558, 561, 562, 565, 566, 569, 570, 573, 574, 577, 578, 581, 582, 585, 586, 589, 590, 593, 594, 597, 599, 600, 603, 604, 607, 608, 611, 612, 615, 616, 619, 620, 623, 624, 627, 628, 631, 632, 635, 636, 639, 640, 643, 644, 647, 648, 651, 652, 655, 656, 659, 660, 663, 664, 667, 668, 671, 672, 675, 676, 679, 680, 683, 684, 687, 688, 691, 692, 695, 696, 699, 700, 703, 704, 707, 708, 711, 712, 715, 716, 719, 720, 723, 724, 727, 728, 731, 732, 735, 736, 739, 740, 743, 744, 747, 748, 751, 752, 755, 756, 759, 760, 763, 764, 767, 768, 770, 773, 774, 777, 778, 781, 782, 785, 786, 789, 790, 793, 794, 797, 798, 801, 802, 805, 806, 809, 810, 813, 814, 817, 818, 821, 822, 825, 826, 829, 830, 833, 834, 837, 838, 841, 842, 845, 846, 849, 850, 853, 854, 855, 856, 857, 858, 859, 860, 861, 862, 863, 864],
         "cols": {14: 9, 370: 459}},
    # PG 64: Greek pages only (Latin pages excluded and dropped)
    64: {"in_order": True, "min_gap": 150,
         "drop": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 13, 16, 17, 20, 21, 24, 25, 28, 29, 32, 33, 36, 37, 40, 41, 44, 45, 48, 49, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 72, 73, 76, 77, 80, 81, 84, 85, 88, 89, 92, 93, 94, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199, 200, 201, 202, 203, 204, 205, 206, 207, 208, 209, 210, 211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 257, 295, 374, 375, 581, 582, 701, 702, 703, 704, 705, 706, 707, 708, 709, 710, 711, 712, 713, 714, 715, 716, 717, 718, 719, 720, 721, 722, 723, 724, 725, 726, 727, 728, 729, 730, 731, 732, 733, 734, 735, 736, 737, 738, 739, 740, 741, 742, 743, 744, 745, 746, 747, 748, 749, 750, 751, 752, 753, 754, 755, 756, 757, 758, 759, 760, 761, 762, 763, 764, 765, 766, 767],
         "cols": {11: 9, 250: 411, 580: 1073}},
    # PG 67: main scan complete and in order; front matter and indexes excluded (exclude_pages.txt)
    # (anchors from the running heads of the main scan: the column fit alone drifted by up to 40 cols in Sozomenus)
    67: {"in_order": True, "drop": [], "cols": {20: 29, 426: 853, 465: 937, 553: 1109, 601: 1207, 638: 1289, 691: 1421, 734: 1509, 777: 1597}},
    # PG 68: main scan complete and in order; front matter and indexes excluded (exclude_pages.txt)
    68: {"in_order": True, "drop": [], "cols": {100: 181}},
    # PG 69: main scan complete and in order; front matter and indexes excluded (exclude_pages.txt)
    69: {"in_order": True, "drop": [], "cols": {9: 9, 100: 191}},
    # PG 70: main scan complete and in order; front matter and indexes excluded (exclude_pages.txt)
    70: {"in_order": True, "drop": [], "cols": {10: 9, 300: 589, 600: 1189}},
    # PG 71-77: Google scans with repeated and missing leaves; anchors from running heads of the main scan;
    # runs of 8-20 pages photographed twice (found by comparing the OCR text of all pages) are dropped
    # (three consecutive heads n-2, n, n+2); Latin-only pages, front matter and indexes excluded (exclude_pages.txt)
    71: {"in_order": True, "drop": list(range(155, 169)) + list(range(201, 213)) + list(range(527, 547)),
         "cols": {12: 9, 239: 407, 314: 557, 459: 847, 494: 917, 582: 1053}},
    72: {"in_order": True, "drop": list(range(271, 279)) + list(range(311, 321)) + list(range(347, 361)),
         "cols": {12: 9, 31: 47, 67: 119, 450: 813, 451: 815, 504: 917}},
    73: {"in_order": True, "drop": list(range(113, 123)) + list(range(217, 225)) + list(range(487, 497)),
         "cols": {12: 9, 231: 399, 333: 603, 439: 815, 481: 899, 521: 959, 551: 1019}},
    74: {"in_order": True, "drop": list(range(305, 315)),
         "cols": {10: 9, 54: 97, 247: 483, 319: 607, 446: 861, 476: 917, 511: 987}},
    75: {"in_order": True, "drop": [],
         "order": [[249, 10292, 250], [423, 10467, 424], [430, 10475, 431], [585, 10631, 586, 10633, 587, 10635, 588],
                   [590, 10639, 591], [599, 10649, 600, 10651, 601], [603, 10655, 604], [608, 10661, 609]],
         # p10xxx = leaf xxx of the second scan (IA PatrologiaGraeca Vol. 075), missing in the main scan (the text breaks
         # off between the two main pages around it)
         "cols": {10: 9, 84: 157, 232: 453, 312: 615, 496: 987, 552: 1099, 580: 1155, 600: 1205, 675: 1361, 735: 1481}},
    76: {"in_order": True, "drop": list(range(469, 479)) + list(range(633, 643)) + list(range(713, 723)) + list(range(747, 757)),
         "cols": {10: 9, 27: 43, 121: 215, 122: 217, 321: 603, 322: 605, 349: 659, 444: 849, 536: 1013, 649: 1219,
                  691: 1303, 692: 1305, 694: 1309, 696: 1313, 698: 1317, 701: 1319, 712: 1341, 723: 1343, 734: 1365, 746: 1389, 757: 1391, 760: 1397, 775: 1427}},
    # PG 77: the main scan misses 22 leaves (homilies, Theodotus, Paulus Emesenus) and shuffles pp. 512-527;
    # p10xxx = leaf xxx of the second scan (IA PatrologiaGraeca Vol. 077), put where the text breaks off
    77: {"in_order": True, "drop": [520, 522, 524, 525, 526],
         "order": [[436, 10475, 10476, 437], [460, 10501, 461], [463, 10505, 10506, 464],
                   [511, 10555, 512, 521, 513, 10559, 514], [519, 10566, 10567, 10568, 523, 10570, 10571, 10572, 527],
                   [652, 10701, 653], [655, 10705, 656], [676, 10727, 10728, 677], [684, 10737, 685, 10739, 10740, 686],
                   [709, 10767, 10768, 711]],
         "cols": {8: 9, 32: 57, 87: 167, 248: 489, 306: 609, 350: 693, 535: 1079, 575: 1157, 666: 1345, 687: 1393,
                  708: 1439, 723: 1471, 744: 1513}},
    95: {
        "same_scan": True,      # no independent second scan: sparse running heads, copies by text
        # pages 2xxxx: Migne column xxxx from another copy (Google Books TM1DAQAAMAAJ), see
        # "patch" below; they are put in place by these sequences
        "order": [[490, 491, 501, 493, 494, 495, 492, 20955, 20957, 20959, 20961, 20963, 497, 498,
                   20969, 20971, 20973, 502],
                  [325, 20617, 20619, 326, 327, 330],
                  [618, 21209, 620, 21213, 622, 21217, 624, 21221, 626],
                  [653, 21257, 655, 656, 657, 654]],         # p654 holds cols. 1265-6 (p658 is its copy)
        "drop": [621],          # photographed blank (its column 1213 comes from the other copy)
        "cols": {326: 621, 490: 941, 501: 945, 492: 953, 497: 965, 502: 975,
                 620: 1211, 621: 1213, 622: 1215, 624: 1219, 626: 1223, 655: 1259, 654: 1265},
        "missing": [("617-620 (In I Cor.)", [20617, 20619]),
                    ("955-964 (In Hebr.)", [20955, 20957, 20959, 20961, 20963]),
                    ("969-974 (In Hebr.)", [20969, 20971, 20973]),
                    ("1209-1210 (Sacra Parallela)", [21209]),
                    ("1213-1214 (Sacra Parallela; page photographed blank)", [21213]),
                    ("1217-1218 (Sacra Parallela)", [21217]),
                    ("1221-1222 (Sacra Parallela)", [21221]),
                    ("1257-1258 (Sacra Parallela)", [21257])],
        # the missing pages in the other copy: PDF page there -> page id here
        "patch": {"pdf": "Patrologiae_cursus_completus_seu_Bibliot.pdf", "source": "Google Books TM1DAQAAMAAJ",
                  "pages": {20617: 318, 20619: 319, 20955: 487, 20957: 488, 20959: 489, 20961: 490,
                            20963: 491, 20969: 494, 20971: 495, 20973: 496, 21209: 614, 21213: 616,
                            21217: 618, 21221: 620, 21257: 638}},
    },
}


def load_colmap(vol):
    """pg_colmap.tsv (beside this script): PDF page -> left Migne column, read from or checked against the
    printed page heads (January 2027), and the pages that repeat another page of the scan."""
    f = Path(__file__).resolve().parent / "pg_colmap.tsv"
    left, copies = {}, {}
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines()[1:]:
            v, p, c, k = (line.split("\t") + [""])[:4]
            if int(v) == vol:
                left[int(p)] = int(c)
                if k:
                    copies[int(p)] = int(k)
    return left, copies


def patch_ids(vol):
    """Page ids 2xxxx: Migne column xxxx taken from another copy."""
    return set(SCAN_FIXES.get(vol, {}).get("patch", {}).get("pages", {}))


# ----------------------------------------------------------------- helpers
def gz_text(f):
    return gzip.decompress(f.read_bytes()).decode("utf-8", "replace")


def gz_json(f):
    return json.loads(gzip.decompress(f.read_bytes()))


def greek_words(text, n=7):
    t = unicodedata.normalize("NFD", text)
    t = "".join(c for c in t if not unicodedata.combining(c)).lower().replace("ς", "σ")
    return set(re.findall(r"[α-ω]{%d,}" % n, t))


HEAD_DIGITS = "3,4"


def head_numbers(text):
    """Column numbers in the running head (3-4 digits; 2-4 when the heads are sparse, so that
    the first columns of a volume (< 100) count too)."""
    return [int(x) for x in re.findall(r"(?<!\d)(\d{%s})(?!\d)" % HEAD_DIGITS, text[:160])]


def pdf_pages(args, best=None):
    """Number of pages of the main PDF (None if it cannot be read)."""
    try:
        try:
            import pymupdf as fitz
        except ImportError:
            import fitz
        return len(fitz.open(str(args.pdf)))
    except Exception:
        try:
            out = subprocess.run(["pdfinfo", str(args.pdf)], capture_output=True, text=True).stdout
            return int(re.search(r"^Pages:\s+(\d+)", out, re.M).group(1))
        except Exception:
            return None


def main_scan_ocr(args, best):
    """IA OCR (running heads) of the main scan; empty if the item has none.

    Some Google scans on the Internet Archive (PG 95: patrologicursus50migngoog) carry no
    OCR; the column numbers then come from the running heads of the second scan alone."""
    n = pdf_pages(args, best)
    try:
        S.running_heads(args, max(best) + 20)      # downloads and caches the IA OCR
        mcache = args.root / "data" / "ia" / S.ia_main(args.main_item)[2]
        text, index = gz_text(mcache / "searchtext.txt.gz"), gz_json(mcache / "pageindex.json.gz")
    except Exception as e:
        print(f"[works] no IA OCR for the main scan {args.main_item} ({e})", flush=True)
        text, index = "", None
    if index is not None and (n is None or len(index) == n):
        return text, index
    # the IA OCR counts other leaves than the PDF (PG 96: 796 entries, 792 PDF pages) or is
    # missing: use the PDF's own text layer, which is aligned page by page
    own = pdf_text_index(args)
    if own:
        if index is not None:
            print(f"[works] IA OCR has {len(index)} pages, the PDF {n}: running heads read from the "
                  f"PDF's text layer instead", flush=True)
        return own
    if index is not None:
        print(f"[works] IA OCR has {len(index)} pages, the PDF {n}, and the PDF has no text layer: "
              f"column numbers from the second scan only", flush=True)
    return "", [[0, 0]] * (n or max(p for p in best if p < 10000))


def pdf_text_index(args, min_share=0.5):
    """Text layer of the main PDF as (text, [start, end] per page), or None if it has none."""
    cache = args.root / "data" / "ia" / f"{S.ia_main(args.main_item)[2]}_pdftext"
    st, pi = cache / "searchtext.txt.gz", cache / "pageindex.json.gz"
    if not (st.exists() and pi.exists()):
        try:
            try:
                import pymupdf as fitz
            except ImportError:
                import fitz
            parts, index, pos, full = [], [], 0, 0
            for page in fitz.open(str(args.pdf)):
                t = " ".join(page.get_text().split()) + " "
                full += len(t) > 200
                parts.append(t)
                index.append([pos, pos + len(t)])
                pos += len(t)
        except Exception:
            return None
        if full < min_share * max(1, len(index)):
            return None
        cache.mkdir(parents=True, exist_ok=True)
        st.write_bytes(gzip.compress("".join(parts).encode("utf-8")))
        pi.write_bytes(gzip.compress(json.dumps(index).encode("utf-8")))
    return gz_text(st), gz_json(pi)


def title_gap(rec, min_gap=300):
    """Where a new work starts on a page: (gap start, gap end) in page pixels, or None.

    Works that begin in mid-page start under a title that the layout model often does not
    see as a whole, but the Greek text always breaks there: the text above and below the
    title are separate Greek boxes.  The gap chosen is the first one (also the one above
    the first box) that contains a detected title; else the largest gap between Greek
    boxes, if it is at least `min_gap` px."""
    if not rec or not rec.get("greek"):
        return None
    boxes = sorted((g["box"] for g in rec["greek"]), key=lambda b: b[1])
    titles = [d["box"] for d in rec.get("detections", []) if d["cls"] == "MainText_Title" and d["conf"] >= 0.25]
    gaps, prev = [], 0
    for b in boxes:
        gaps.append((prev, b[1]))
        prev = max(prev, b[3])
    gaps.append((prev, rec["size"][1]))          # a title below the last box: nothing follows it
    for a, b in gaps:
        if any(a - 20 <= (t[1] + t[3]) / 2 <= b + 20 for t in titles):
            return (a, b)
    inner = [(b - a, a, b) for a, b in gaps[1:-1] if b - a >= min_gap]
    return (max(inner)[1], max(inner)[2]) if inner else None


ALPHA_START = re.compile(r"^\s*[αΑ]\s?[ʹ΄'’`]\s*[.·]?\s")
TITLE_WORD = re.compile(r"ΟΜΙΛΙ|ΛΟΓΟΣ|ΕΓΚΩΜΙ|^\W*ΕΙΣ\s|^\W*ΠΕΡΙ\s|^\W*ΚΑΤΑ\s|^\W*ΤΟΥ\s+ΑΥΤΟΥ")


def text_cut(items):
    """Where a new work starts on a page, from the recognised text, when title_gap finds no gap:
    the first Greek block that begins with an upper-case title line (ΟΜΙΛΙΑ, ΛΟΓΟΣ, ΕΓΚΩΜΙΟΝ,
    ΕΙΣ ...) or with the opening "αʹ." of a homily.  Returns the block's top y, or None.  Only a
    block that begins with such a line can be cut at (the y split works on whole blocks)."""
    first = {}
    for it in items:
        if it["kind"] == "line" and (it["col"] not in first or it["n"] < first[it["col"]]["n"]):
            first[it["col"]] = it
    cands = []
    for it in first.values():
        t = it["text"].strip()
        letters = [c for c in t if c.isalpha()]
        upper = letters and sum(c.isupper() for c in letters) / len(letters) > 0.6
        if (upper and TITLE_WORD.search(t)) or ALPHA_START.match(t):
            cands.append(it["y"])
    return min(cands) if cands else None


TITLE_START = re.compile(r"^\W*(Εἰ?ς\s|Είς\s|ΕΙΣ\s|Περὶ\s|ΠΕΡΙ\s|Λόγος|ΛΟΓΟΣ|Ὁμιλία|ΟΜΙΛΙΑ|Πρὸς\s|ΠΡΟΣ\s|Κατὰ\s|ΚΑΤΑ\s)")


def text_cut_index(items):
    """(1.31) Where a new work starts inside a column, from the recognised lines: the position in
    reading order (left column, then right) of the opening "αʹ." line, moved back over up to four
    title lines before it (Εἰς τὸ ..., Περὶ ..., Λόγος ..., upper case) and the "Ἀμήν." that
    ends the previous work.  Returns an index into items, or None."""
    for k, it in enumerate(items):
        if it["kind"] == "line" and ALPHA_START.match(it["text"]) and k > 0:
            j = k
            for i in range(k - 1, max(-1, k - 5), -1):
                t = items[i].get("text", "") if items[i]["kind"] == "line" else "T"
                if items[i]["kind"] == "block" or TITLE_START.match(t):
                    j = i
                elif "Ἀμήν" in t or "Ἀμὴν" in t:
                    break
            return j          # (1.34) also without a recognised title or "Ἀμήν" before it
    # no "αʹ." recognised: the line after the "Ἀμήν." that closes the previous work
    for k, it in enumerate(items[:-1]):
        if it["kind"] == "line" and re.search(r"Ἀμήν\.?\s*$", it["text"]):
            return k + 1
    return None


def text_start(items, words):
    """(1.84) "start" of a work in the table: the opening words as the OCR has them.  Index of the line
    (reading order) that holds them, accents and spaces aside; None if they are not found."""
    def plain(t):
        t = unicodedata.normalize("NFD", t.lower())
        return "".join(c for c in t if c.isalpha() and not unicodedata.combining(c)).replace("ς", "σ")
    w = plain(words)
    for k, it in enumerate(items):
        if it["kind"] == "line" and w in plain(it["text"]):
            return k
    return None


# ----------------------------------------------------------------- 1: order and duplicates
def page_words(lines):
    return set(re.findall(r"\w{5,}", " ".join(l[3] for l in lines)))


def order_pages(pages, best, altmap, report, max_jump=20, dup_jaccard=0.7, known_dups=None, text_jaccard=None):
    """Sort pages by their leaf in the second scan; drop second copies of a page.

    A page's own leaf is trusted only if it lies within max_jump leaves of what its
    neighbours predict (a wrongly matched page keeps its PDF position)."""
    matched = sorted((p, v["leaf"] - p) for p, v in altmap.items() if v["how"] == "matched")

    def expected_leaf(p):
        near = sorted(matched, key=lambda x: abs(x[0] - p))[:9]
        if not near:
            return p
        offs = sorted(o for _, o in near)
        return p + offs[len(offs) // 2]

    keyleaf, dropped, distrusted = {}, dict(known_dups or {}), []
    for p in pages:
        v = altmap.get(p)
        exp = expected_leaf(p)
        if v and v["how"] == "extra":
            keyleaf[p] = v["leaf"]              # a leaf added from the second scan
        elif v and v["how"] == "matched" and abs(v["leaf"] - exp) <= max_jump:
            keyleaf[p] = v["leaf"]
        else:
            keyleaf[p] = exp
            if v and v["how"] == "matched":
                distrusted.append(p)
    # second copies: same leaf and (nearly) the same text
    by_leaf = collections.defaultdict(list)
    for p in pages:
        if p not in dropped:
            by_leaf[keyleaf[p]].append(p)
    for leaf, ps in by_leaf.items():
        ps = sorted(ps, key=lambda p: (-len(best.get(p, [])), p))
        for p in ps[1:]:
            a, b = page_words(best.get(ps[0], [])), page_words(best.get(p, []))
            # same leaf and same text, or an empty page (a copy the merge already removed)
            trusted = altmap.get(p, {}).get("how") == "matched" and p not in distrusted
            if a and ((b and len(a & b) / len(a | b) >= dup_jaccard) or (not b and trusted)):
                dropped[p] = ps[0]
    # copies the second scan cannot show (PG 95: the "second scan" is the same digitisation,
    # with the same re-scanned pages): a page whose text largely repeats a page 2-14 pages
    # before it is a second copy; the first occurrence stands in the right place
    kept = [p for p in pages if p not in dropped] if text_jaccard else []
    words = {p: page_words(best.get(p, [])) for p in kept}
    for i, p in enumerate(kept):
        if p in dropped or len(words[p]) < 40:
            continue
        for q in kept[i + 1:i + 15]:
            if q in dropped or len(words[q]) < 40 or not 2 <= q - p <= 14:
                continue
            if len(words[p] & words[q]) / len(words[p] | words[q]) >= text_jaccard:
                dropped[q] = p
    order = sorted((p for p in pages if p not in dropped), key=lambda p: (keyleaf[p], p))
    moved = sum(1 for a, b in zip(order, order[1:]) if b < a)
    report.append(f"page order: {moved} places where the scan order was corrected; "
                  f"{len(distrusted)} page(s) kept in PDF position (doubtful match: "
                  f"{', '.join('p%d' % p for p in distrusted) or '-'})")
    report.append(f"{len(dropped)} second copies of a page dropped: "
                  + (", ".join(f"p{a}=p{b}" for a, b in sorted(dropped.items())) or "-"))
    return order, dropped


# ----------------------------------------------------------------- 2: coverage
def coverage(best, altmap, alt_text, alt_index, lo, hi):
    """Greek leaves of the second scan whose words are not found on any page."""
    vocab = collections.Counter()
    page_words = {}
    for p, lines in best.items():
        w = greek_words(" ".join(l[3] for l in lines))
        page_words[p] = w
        vocab.update(w)
    inv = collections.defaultdict(set)
    for p, w in page_words.items():
        for x in w:
            inv[x].add(p)
    used = {v["leaf"] for v in altmap.values()}
    missing = []
    for leaf in range(lo, min(hi, len(alt_index) - 1) + 1):
        a = alt_index[leaf]
        real = [x for x in greek_words(alt_text[a[0]:a[1]]) if vocab[x] >= 2]
        if len(real) < 80:
            continue                        # Latin page, plate or little Greek
        hits = collections.Counter()
        for x in real:
            for p in inv[x]:
                hits[p] += 1
        p, n = hits.most_common(1)[0]
        if n / len(real) < 0.4:
            missing.append((leaf, leaf in used, len(real), round(n / len(real), 2)))
    return missing


# ----------------------------------------------------------------- 3: columns
def page_votes(p, k, main_text, main_index, alt_text, alt_index, altmap):
    """Votes for the offset c in 'left column = 2k + c' from the running heads of page p."""
    nums = []
    if p - 1 < len(main_index):
        a = main_index[p - 1]
        nums += head_numbers(main_text[a[0]:a[1]])
    v = altmap.get(p)
    if v and v["leaf"] < len(alt_index):
        a = alt_index[v["leaf"]]
        nums += head_numbers(alt_text[a[0]:a[1]])
    c = collections.Counter()
    for n in nums:
        for m in ([n, n + 600] if 100 <= n < 200 else [n]):   # ABBYY often reads the 7 of 7xx as 1
            c[m - 2 * k] += 1
            c[m - 1 - 2 * k] += 1
    return c


def fit_columns_ordered(order, main_text, main_index, alt_text, alt_index, altmap, window=5, confirm=3, reach=60,
                        anchors=None, exact=(), sparse=False):
    """Left Migne column of every page, from the running heads of both scans.

    The offset c in 'left column = 2k + c' (k = position in the corrected order) is
    constant while no page is missing; a page missing from the scan raises c by 2.
    Such steps are accepted when `confirm` following pages agree on the new value.
    Returns (columns, steps) with steps = [(page before, page after, pages missing)]."""
    own = []
    for k, p in enumerate(order):
        v = page_votes(p, k, main_text, main_index, alt_text, alt_index, altmap)
        best = v.most_common(2)
        # a page's own value counts if it is supported twice (left+right number, or both scans)
        own.append(best[0][0] if best and best[0][1] >= 2 and (len(best) == 1 or best[0][1] > best[1][1]) else None)
    # starting value: the first value that `confirm` successive readable heads agree on
    # (front matter and plates before the text have no usable running heads)
    seen = [x for x in own if x is not None]
    start = next((seen[i] for i in range(len(seen) - confirm + 1)
                  if all(x == seen[i] for x in seen[i:i + confirm])), seen[0] if seen else 0)
    cur, cols, steps = None, {}, []
    anchors = anchors or {}
    for k, p in enumerate(order):
        if cur is None:
            if sparse:
                cur = start
            else:
                vals = [x for x in own[k:k + 2 * window] if x is not None]
                cur = collections.Counter(vals).most_common(1)[0][0] if vals else 0
            if p in anchors:
                cur = anchors[p] - 2 * k
        elif p in anchors:
            # a work's first column from the volume's table of contents (the left or the
            # right column of its first page), or a page's left column read on the image
            c = min((anchors[p] - 2 * k, anchors[p] - 1 - 2 * k), key=lambda x: abs(x - cur)) \
                if p not in exact else anchors[p] - 2 * k
            if c != cur:
                steps.append((order[k - 1] if k else p, p, (c - cur) // 2))
                cur = c
        elif sparse and own[k] is not None and own[k] != cur and abs(own[k] - cur) <= 60:
            # `confirm` of the next confirm+1 readable heads (within `reach` pages; heads are
            # sparse when only one scan has OCR) must agree on the new value; misread
            # numbers far from the current value are ignored
            ahead = [x for x in own[k:k + reach] if x is not None and abs(x - cur) <= 60][:confirm + 1]
            if ahead.count(own[k]) >= confirm:
                steps.append((order[k - 1], p, (own[k] - cur) // 2))
                cur = own[k]
        elif not sparse and own[k] is not None and own[k] != cur:
            ahead = [x for x in own[k:k + confirm + 2] if x is not None][:confirm]
            if len(ahead) == confirm and all(x == own[k] for x in ahead):
                steps.append((order[k - 1], p, (own[k] - cur) // 2))
                cur = own[k]
        cols[p] = (2 * k + cur, 2 * k + cur + 1)
    return cols, steps


def gap_leaves(steps, altmap, used, is_copy):
    """Split column steps into real gaps (unused, non-duplicate leaves of the second scan
    lie between the two pages) and mere corrections of the column count."""
    gaps, corrections = [], []
    for before, after, n in steps:
        la, lb = altmap.get(before, {}).get("leaf"), altmap.get(after, {}).get("leaf")
        cand = [l for l in range(la + 1, lb) if l not in used and not is_copy(l)] \
            if n > 0 and la is not None and lb is not None and lb > la + 1 else []
        if cand:
            gaps.append((before, after, n, cand[:n]))
        else:
            corrections.append((before, after, n))
    return gaps, corrections


# ----------------------------------------------------------------- 4: works
def section_heads(order, items_of):
    """Title blocks on the Greek side as section headings (not numbered)."""
    heads = []
    for p in order:
        for k, it in enumerate(items_of[p]):
            if it["kind"] != "block":
                continue
            good = [t.strip() for t, c in it["lines"] if c >= 0.85 and len(t.strip()) >= 4]
            if good:                            # unreadable title blocks are left out
                heads.append({"page": p, "k": k, "text": " ".join(good)})
    return heads


NUM_RX = re.compile(r"^(?:⟦\?⟧\s*)?[«(\[]?\s*([α-ωϛϟ]{1,3})\s?[ʹ'΄´]\s?[.,·]\s*(.*)$")


def numbered_heads(order, items_of, report, max_step=4, gap_cost=0.6):
    """Sections numbered in the text ('βʹ. Σκυθισμός ...', 'ιʹ. Εἰ μερικὰς ...').

    Every line that starts with a Greek numeral is a candidate; the longest increasing
    chain with small steps is kept (dynamic programming), so OCR-garbled numerals and
    sub-lists that restart at 1 (e.g. the Messalian propositions) do not break it."""
    cand = []
    for p in order:
        for k, it in enumerate(items_of[p]):
            if it["kind"] != "line":
                continue
            m = NUM_RX.match(it["text"].strip())
            if m:
                v = S.greek_number(m.group(1))
                if v:
                    cand.append((p, k, v, m.group(2)))
    n = len(cand)
    if not n:
        return []
    score, back = [1.0] * n, [-1] * n
    for j in range(n):
        for i in range(max(0, j - 60), j):
            d = cand[j][2] - cand[i][2]
            if 1 <= d <= max_step and score[i] + 1 - gap_cost * (d - 1) > score[j]:
                score[j], back[j] = score[i] + 1 - gap_cost * (d - 1), i
    j = max(range(n), key=lambda x: score[x])
    chain = []
    while j >= 0:
        chain.append(cand[j])
        j = back[j]
    chain.reverse()
    heads, prev = [], 0
    for p, k, v, rest in chain:
        if v > prev + 1:
            report.append(f"number(s) {prev + 1}-{v - 1} not found before PDF p. {p}")
        name = re.split(r"(?<=[^\s]{3})[·.,;:]", rest, maxsplit=1)[0][:60].strip()
        heads.append({"page": p, "k": k, "text": f"{S.greek_ord(v)}. {name}".strip(), "no": v,
                      "keep_line": True})
        prev = v
    report.append(f"{len(heads)} numbered sections (1-{prev}) out of {n} numeral-like line starts")
    return heads


def oration_of_page(main_text, main_index, key, pages):
    """Oration number per page from running heads such as 'DE IMAGINIBUS ORATIO III.'"""
    raw = {}
    for p in pages:
        if p - 1 < len(main_index):
            a = main_index[p - 1]
            m = re.search(key + r"\s*([IVXLlT1H]{1,4})\b", main_text[a[0]:a[0] + 160])
            if m:
                v = S.roman_to_int(m.group(1).replace("H", "II"))
                if v:
                    raw[p] = v
    out, last = {}, 1
    for p in pages:
        near = [raw[q] for q in pages if abs(q - p) <= 4 and q in raw]
        if near:
            v = collections.Counter(near).most_common(1)[0][0]
            if v >= last:
                last = v
        out[p] = last
    return out


def build_sections(order, items_of, heads, cols, mark_conf, oration=None):
    hk = {(h["page"], h["k"]): h for h in heads}
    secs = []
    cur = {"head": None, "items": [], "page": order[0] if order else None, "col": None, "book": None}
    last_or = None
    for p in order:
        for k, it in enumerate(items_of[p]):
            col = cols.get(p, (None, None))[0 if it["side"] in ("L", "W") else 1]
            if oration and oration.get(p) != last_or:
                secs.append(cur)
                last_or = oration.get(p)
                cur = {"head": None, "items": [], "page": p, "col": col, "book": last_or}
            if (p, k) in hk:
                h = hk[(p, k)]
                secs.append(cur)
                cur = {"head": h["text"], "items": [], "page": p, "col": col,
                       "book": last_or, "no": h.get("no")}
                if not h.get("keep_line"):
                    continue
            if it["kind"] == "block":
                continue
            cur["items"].append({"kind": "line", "text": it["text"], "unsure": it["conf"] < mark_conf,
                                 "col": col, "page": p})
    secs.append(cur)
    return [s for s in secs if s["head"] is not None or s["items"]]


def speaker_breaks(paras, speakers):
    """Start a new paragraph at every speaker label (MAN. / ORTH.), normalised."""
    if not speakers:
        return paras
    alts = "|".join(f"(?P<s{i}>{pat})" for i, pat in enumerate(speakers.values()))
    names = list(speakers)
    rx = re.compile(r"(?:(?<=\s)|^)(?:" + alts + r")\.\s")
    out = []
    for para in paras:
        pieces, last = [], 0
        for m in rx.finditer(para):
            name = names[[i for i in range(len(names)) if m.group(f"s{i}")][0]]
            if m.start() > last:
                pieces.append(para[last:m.start()].strip())
            pieces.append(f"**{name}**")
            last = m.end()
        pieces.append(para[last:].strip())
        merged, buf = [], ""
        for x in pieces:
            if x.startswith("**") and x.endswith("**"):
                if buf:
                    merged.append(buf)
                buf = x + " "
            else:
                buf += x
        if buf.strip():
            merged.append(buf.strip())
        out += [m for m in merged if m]
    return out


SUPPLIED = []      # (slug, page, words) of the text supplied by SCAN_FIXES "supply", for coverage.txt


def apply_supply(vol, slug, paras):
    """Lines the layout model misses (Greek set across the whole page width below the two columns, e.g.
    at the end of a work) are supplied from SCAN_FIXES[vol]["supply"], transcribed from the page image:
    each entry inserts "text" right after the first occurrence of "after" in the work."""
    out = []
    whole = " ".join(paras)
    for f in SCAN_FIXES.get(vol, {}).get("supply", []):
        # already read by the OCR (pg_ocr_volume >= 3.5 reads Greek set across the full width)
        if f["slug"] == slug and f["text"].strip()[:25] in whole:
            f["_done"] = f["_read"] = True
    for p in paras:
        for f in SCAN_FIXES.get(vol, {}).get("supply", []):
            if f["slug"] == slug and not f.get("_done") and f["after"] in p:
                p = p.replace(f["after"], f["after"] + f["text"], 1)
                f["_done"] = True
                SUPPLIED.append((slug, f["page"], len(f["text"].split())))
        out.append(p)
    return out


def write_work(w, units, outdir, vol, mark, mode):
    d = outdir / w["slug"]
    (d / "sections").mkdir(parents=True, exist_ok=True)
    for f in (d / "sections").glob("*.txt"):
        f.unlink()
    md = [f"# {w['title']}", "",
          f"Migne, PG {vol}, PDF pp. {w['pages'][0]}-{w['pages'][1]}. [col. N] = start of Migne column N. "
          f"⟦?⟧ = uncertain line. Uncorrected OCR.", ""]
    rows = ["no\tbook\theading\tpdf_page\tmigne_col\twords"]
    last_book, n = None, 0
    for u in units:
        paras = S.paragraphs(u["items"], mark)
        paras = speaker_breaks(paras, w.get("speakers"))
        paras = apply_supply(vol, w["slug"], paras)
        if u.get("book") and u["book"] != last_book:
            label = {"books": "Liber", "orations": "Oratio"}.get(mode, "Pars")
            md += [f"## {label} {u['book']}", ""]
            last_book = u["book"]
        head = u["head"] if isinstance(u["head"], str) else (" ".join(u["head"]) if u["head"] else None)
        cite = f"PG {vol}, {u['col']}" if u.get("col") else f"PDF p. {u['page']}"
        if head:
            n += 1
            md += [f"### {head}  ({cite})", ""]
        elif paras:
            md += [f"### [{'beginning' if n == 0 else 'continued'}]  ({cite})", ""]
        md += [p + "\n" for p in paras]
        words = sum(len(p.split()) for p in paras)
        no = u.get("no") or n
        rows.append(f"{no}\t{u.get('book') or ''}\t{head or ''}\t{u['page']}\t{u.get('col') or ''}\t{words}")
        if paras:
            (d / "sections" / f"{len(rows) - 1:03d}.txt").write_text(
                (head or "[untitled]") + f"\n({cite})\n\n" + "\n\n".join(paras) + "\n", encoding="utf-8")
    (d / f"{w['slug']}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (d / "sections.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    return len(rows) - 1


# ----------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--vol", type=int, required=True)
    ap.add_argument("--root", type=Path, default=Path("/mnt/e/PG_OCR"))
    ap.add_argument("--model", type=Path, required=True)
    ap.add_argument("--text-tag", default="best")
    ap.add_argument("--works", type=Path, default=None, help="JSON list of works (default: built-in table)")
    ap.add_argument("--only", default=None, help="comma-separated work slugs")
    ap.add_argument("--main-item", default=None)
    ap.add_argument("--alt-run", default=None,
                    help="run of the second scan (v5: Internet Archive item; v6: local PDF); default: the one with an altmap")
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--mark-conf", type=float, default=0.80)
    ap.add_argument("--mark", default="⟦?⟧ ")
    ap.add_argument("--no-titles", action="store_true")
    args = ap.parse_args()
    tag = f"PG{args.vol:03d}"
    args.main_item = args.main_item or S.MAIN_ITEMS.get(args.vol)
    args.pdf = args.root / "data" / "pdf" / f"{tag}.pdf"
    works = json.loads(args.works.read_text()) if args.works else WORKS.get(args.vol)
    if not works:
        sys.exit(f"no table of works for PG {args.vol}: give --works")
    all_table = list(works)
    if args.only:
        keep = set(args.only.split(","))
        works = [w for w in works if w["slug"] in keep]
    print(f"pg_works.py version {VERSION}", flush=True)

    out = args.root / "output" / tag / args.text_tag
    best = S.load_best(out / f"{tag}_lines.tsv")
    base = {}
    rep = out / "merge_report.tsv"
    if rep.exists():
        for row in rep.read_text(encoding="utf-8").splitlines()[1:]:
            f = row.split("\t")
            base[int(f[0])] = f[1]
    runs = sorted(set(base.values())) or ["v4"]
    for p in best:
        base.setdefault(p, runs[0])
    layouts = {}
    for r in runs:
        lf = args.root / "work" / tag / r / "layout.jsonl"
        layouts[r] = {}
        if lf.exists():
            for l in lf.read_text(encoding="utf-8").splitlines():
                if l.strip():
                    d = json.loads(l)
                    layouts[r][d["page"]] = d
    # the second scan: the Internet Archive item (run v5, OCR in data/alt/) or a local PDF of
    # another copy (run v6, --source pdf2, its text layer in data/pdf2/PGxxx_<file>/)
    alt_run = args.alt_run or next((r for r in ("v5", "v6")
                                    if (args.root / "work" / tag / r / "altmap.json").exists()), "v5")
    amf = args.root / "work" / tag / alt_run / "altmap.json"
    altmap = {int(k): v for k, v in json.loads(amf.read_text()).items() if not k.startswith("_")} \
        if amf.exists() else {}

    main_text, main_index = main_scan_ocr(args, best)
    acache = args.root / "data" / "alt" / tag
    if alt_run != "v5" or not (acache / "searchtext.txt.gz").exists():
        cand = sorted((args.root / "data" / "pdf2").glob(f"{tag}_*/searchtext.txt.gz"))
        if cand:
            acache = cand[0].parent
    if (acache / "searchtext.txt.gz").exists():
        print(f"[works] second scan: run {alt_run}, text from {acache.relative_to(args.root)}", flush=True)
        alt_text, alt_index = gz_text(acache / "searchtext.txt.gz"), gz_json(acache / "pageindex.json.gz")
    else:
        # one scan only (PG 30): no second scan to check the page order and coverage with
        print("[works] no second scan: page order and columns from the main scan alone", flush=True)
        alt_text, alt_index = "", []

    report = []
    # the whole volume is ordered (also pages without Greek), so that column numbers
    # can be counted page by page; the works then take their pages from this order
    n_pdf = len(main_index)
    fixes = SCAN_FIXES.get(args.vol, {})
    same = bool(fixes.get("same_scan"))
    global HEAD_DIGITS
    HEAD_DIGITS = "2,4" if same else "3,4"
    known = {}
    # pages left out as copies: by the merge, or (one digitisation only) by one of the runs
    # for a page that has no text in the merged result either
    for r in [args.text_tag] + (runs if same else []):
        sf = args.root / "output" / tag / r / "summary.json"
        if sf.exists():
            for d in json.loads(sf.read_text()).get("duplicate_pages_skipped", []):
                a, b = d.split(" = ")
                a, b = int(a[1:]), int(b[1:])
                if r == args.text_tag or a not in best:
                    known.setdefault(a, b)
    # pages the second-scan run already recognised as a copy of an earlier page (PG 25: pairs
    # of pages photographed twice, e.g. p199-200 = p197-198)
    for p, v in altmap.items():
        m = re.match(r"duplicate of p(\d+)", str(v.get("how", "")))
        if m and p not in best:
            known.setdefault(p, int(m.group(1)))
    extra = sorted(p for p in best if p > n_pdf)        # leaves added from the second scan
    order, dropped = order_pages(list(range(1, n_pdf + 1)) + extra, best,
                                 {} if fixes.get("in_order") else altmap, report, known_dups=known,
                                 text_jaccard=0.25 if same else None)
    drop = [p for p in fixes.get("drop", []) if p in order]
    if drop:
        order = [p for p in order if p not in drop]
        report.append(f"left out (blank, unusable or repeated page): {', '.join('p%d' % p for p in drop)}")
    for seq in fixes.get("order", []):
        seq = [p for p in seq if p in order]
        if seq:
            at = min(order.index(p) for p in seq)
            rest = [p for p in order if p not in seq]
            order = rest[:at] + seq + rest[at:]
            report.append(f"page order fixed from the running heads: {', '.join('p%d' % p for p in seq)}")
    anchors = {w["pages"][0]: w["col"] for w in all_table if w.get("col")}
    anchors.update(fixes.get("cols", {}))
    anchors.update({p: p - 20000 for p in patch_ids(args.vol) if p in order})
    cols, steps = fit_columns_ordered(order, main_text, main_index, alt_text, alt_index, altmap, anchors=anchors,
                                      exact=set(fixes.get("cols", {})) | patch_ids(args.vol), sparse=same)
    # the numbers checked against the page heads count before the computed ones; pages that repeat
    # another page are left out, and the pages are read in the order of their columns
    left, copies = load_colmap(args.vol)
    if left:
        again = [p for p in order if p in copies and copies[p] in best]
        order = [p for p in order if p not in again]
        for p in order:
            if p in left:
                cols[p] = (left[p], left[p] + 1)
        moved, num = [], [left[p] for p in order if p in left]
        if len(num) == len(set(num)):       # (PG 25: cols. 449-456 are printed twice, the order stays)
            key, last = {}, 0
            for p in order:
                last = left.get(p, last)
                key[p] = last
            new = sorted(order, key=key.get)
            moved = [p for p, q in zip(order, new) if p != q]
            order = new
        report.append(f"columns of {sum(p in left for p in order)} pages from pg_colmap.tsv; "
                      f"{len(again)} repeated pages left out, {len(moved)} positions changed"
                      + (": " + ", ".join(f"p{p}=p{copies[p]}" for p in sorted(again)) if again else ""))
        seq = sorted(set(left.values()))
        gap = [(a, b) for a, b in zip(seq, seq[1:]) if 2 < b - a]
        if gap and collections.Counter(b - a for a, b in zip(seq, seq[1:])).most_common(1)[0][0] == 2:
            report.append("columns without a page (missing in the scans, or Latin only): " + ", ".join(f"{a + 2}-{b - 1}" for a, b in gap))
    try:   # page -> left/right Migne column, for checking against the running heads
        pc = Path(args.root) / "output" / f"PG{args.vol:03d}" / "works"
        pc.mkdir(parents=True, exist_ok=True)
        (pc / "pagecols.tsv").write_text("pdf_page\tleft_col\tright_col\n" + "".join(
            f"{p}\t{cols[p][0]}\t{cols[p][1]}\n" for p in order if p in cols), encoding="utf-8")
    except Exception as e:
        print(f"pagecols.tsv not written: {e}")
    vocab_pages = collections.defaultdict(set)
    for p, lines in best.items():
        for x in greek_words(" ".join(l[3] for l in lines)):
            vocab_pages[x].add(p)

    def is_copy(leaf):
        """True if most Greek words of this leaf are found together on one of our pages."""
        a = alt_index[leaf]
        w = [x for x in greek_words(alt_text[a[0]:a[1]]) if x in vocab_pages]
        if len(w) < 10:
            return True                     # hardly any Greek: not a missing Greek page
        hits = collections.Counter(p for x in w for p in vocab_pages[x])
        return hits.most_common(1)[0][1] / len(w) >= 0.4
    gaps, corrections = gap_leaves(steps, altmap, {v["leaf"] for v in altmap.values()}, is_copy)
    # a work runs from the position of its first page to the position of its last page in
    # the corrected order (a page misplaced in the scan goes with the work it belongs to)
    pos = {p: i for i, p in enumerate(order)}

    def position(p, last=False):
        if p in pos:
            return pos[p]
        if p > n_pdf:       # a leaf of the second scan that is not there (not read yet): its neighbour
            for seq in fixes.get("order", []):
                if p in seq:
                    i = seq.index(p)
                    for q in (seq[:i][::-1] if last else seq[i + 1:]):
                        if q in pos:
                            return pos[q]
                    p = next(q for q in seq if q <= n_pdf)
        cand = [q for q in pos if q <= n_pdf and (q >= p if not last else q <= p)]
        q = min(cand) if not last else max(cand)
        return pos[q]
    work_pages = {}
    for w in works:
        a, b = position(w["pages"][0]), position(w["pages"][1], last=True)
        work_pages[w["slug"]] = [p for p in order[a:b + 1] if p in best]
    order = [p for p in order if p in best and any(p in v for v in work_pages.values())]
    leaves = [altmap[p]["leaf"] for p in order if p in altmap]
    missing = coverage({p: best[p] for p in order}, {p: altmap[p] for p in order if p in altmap},
                       alt_text, alt_index, min(leaves), max(leaves)) if leaves else []

    titles = {} if args.no_titles else S.ocr_titles(args, layouts, base, order)
    items_of = {p: S.page_items(p, best, layouts, base, titles) for p in order}
    for p in (int(x) for x in os.environ.get("PG_WORKS_DEBUG_PAGES", "").split(",") if x.strip()):
        for it in items_of.get(p, []):
            t = it.get("text") or " / ".join(x for x, _ in it.get("lines", []))
            print(f"DBG p{p} {it['kind'][0]} {it['side']} z{it['zone']} y{it['y']} c{it['col']} n{it['n']}: {t[:70]}")
    ia_main = {i + 1: main_text[a[0]:a[1]] for i, a in enumerate(main_index)}
    ia_alt = {p: alt_text[alt_index[v["leaf"]][0]:alt_index[v["leaf"]][1]]
              for p, v in altmap.items() if v["leaf"] < len(alt_index)}

    wdir = out.parent / "works"
    wdir.mkdir(parents=True, exist_ok=True)
    summary = ["slug\ttitle\tpdf_pages\tmigne_cols\tunits\tlines"]
    all_works = all_table
    for w in works:
        wp = work_pages[w["slug"]]
        if not wp:
            report.append(f"{w['slug']}: no pages")
            continue
        wrep = []
        kind = w["kind"]
        # a work that starts under its title in mid-page, and a page shared with the next work
        items_w = dict(items_of)
        first, last = w["pages"]
        if w.get("cut") and w.get("start") and first in items_w and text_start(items_of[first], w["start"]) is not None:
            k = text_start(items_of[first], w["start"])
            items_w[first] = items_of[first][k:]
            wrep.append(f"p{first}: work starts at its opening words (line {k})")
        elif w.get("cut") and first in items_w:
            g = title_gap(layouts.get(base.get(first), {}).get(first), SCAN_FIXES.get(args.vol, {}).get("min_gap", 300))
            if g:
                # the text below the title; title blocks inside the gap are section headings
                # of a work in sections, but not chapter headings
                lo = g[1] if kind in ("books", "chapters") else g[0]
                items_w[first] = [it for it in items_of[first] if it["y"] >= lo]
            elif (lo := text_cut(items_of[first])) is not None:
                items_w[first] = [it for it in items_of[first] if it["y"] >= lo]
                wrep.append(f"p{first}: work starts at the block opening with its title / αʹ (y {lo})")
            elif (k := text_cut_index(items_of[first])) is not None:
                items_w[first] = items_of[first][k:]
                wrep.append(f"p{first}: work starts at the title / αʹ line inside a column (line {k})")
            elif len(layouts.get(base.get(first), {}).get(first, {}).get("greek", [])) > 1:
                wrep.append(f"p{first}: no break before the work's title found - whole page kept")
        i = next((j for j, x in enumerate(all_works) if x["slug"] == w["slug"]), None)
        nxt = all_works[i + 1] if i is not None and i + 1 < len(all_works) else None
        if nxt and nxt.get("cut") and nxt["pages"][0] == last and last in items_w and nxt.get("start") \
                and text_start(items_w[last], nxt["start"]) is not None:
            items_w[last] = items_w[last][:text_start(items_w[last], nxt["start"])]
        elif nxt and nxt.get("cut") and nxt["pages"][0] == last and last in items_w:
            g = title_gap(layouts.get(base.get(last), {}).get(last), SCAN_FIXES.get(args.vol, {}).get("min_gap", 300))
            if g:
                items_w[last] = [it for it in items_of[last] if it["y"] < g[0]]
            elif (lo := text_cut(items_of[last])) is not None:
                items_w[last] = [it for it in items_of[last] if it["y"] < lo]
            elif (k := text_cut_index(items_of[last])) is not None:
                items_w[last] = items_of[last][:k]
            else:
                wrep.append(f"p{last}: shared with the next work, no break found - whole page kept in both")
        items_of_all, items_of = items_of, items_w
        if kind in ("books", "chapters"):
            books = S.fit_books(S.running_heads(args, max(best) + 20), wp) if kind == "books" else {p: 1 for p in wp}
            heads = S.resolve_headings(wp, items_of, ia_main, ia_alt, wrep)
            S.number_headings(heads, books, wrep)
            units = S.build_chapters(wp, items_of, heads, cols, args.mark_conf)
            if kind == "chapters":
                for u in units:
                    u["book"] = None
        elif kind in ("numbered", "numbered_dialogue"):
            heads = numbered_heads(wp, items_of, wrep)
            units = build_sections(wp, items_of, heads, cols, args.mark_conf)
        else:
            heads = section_heads(wp, items_of)
            oration = oration_of_page(main_text, main_index, w.get("run_key", "ORATIO"), wp) \
                if kind == "orations" else None
            units = build_sections(wp, items_of, heads, cols, args.mark_conf, oration)
        n = write_work(w, units, wdir, args.vol, args.mark, kind)
        c0 = cols.get(wp[0], ("?",))[0]
        c1 = cols.get(wp[-1], ("?", "?"))[1]
        nlines = sum(len(best[p]) for p in wp)
        summary.append(f"{w['slug']}\t{w['title']}\t{w['pages'][0]}-{w['pages'][1]}\t{c0}-{c1}\t{n}\t{nlines}")
        (wdir / w["slug"] / "report.txt").write_text(
            f"{w['title']}\nPDF pp. {w['pages'][0]}-{w['pages'][1]}, Migne cols. {c0}-{c1}\n"
            f"{n} {'chapters' if kind in ('books', 'chapters') else 'sections'}\n\n" + "\n".join(wrep or ["-"]) + "\n",
            encoding="utf-8")
        print(f"[works] {w['slug']:26s} pp. {w['pages'][0]}-{w['pages'][1]}  cols. {c0}-{c1}  {n} units", flush=True)
        items_of = items_of_all

    (wdir / "works.tsv").write_text("\n".join(summary) + "\n", encoding="utf-8")
    cov = [f"pg_works.py {VERSION}", ""] + report + ["",
           "Gaps in the Migne column sequence (running heads):"]
    for before, after, n, leaves in gaps:
        cov.append(f"  between p{before} and p{after}: {n} page(s) missing in the main scan; "
                   f"second-scan leaves to add: {','.join(map(str, leaves))}")
    if not gaps:
        cov.append("  none")
    if corrections:
        cov.append("  (column count re-synchronised at: "
                   + ", ".join(f"p{a}/p{b} ({n:+d})" for a, b, n in corrections) + ";"
                   + " + = pages missing in the scan, or a page without running head; - = an extra"
                   " page, e.g. a plate or table)")
    if fixes.get("missing"):
        still = [m for m, ids in fixes["missing"] if not all(p in best for p in ids)]
        filled = [m for m, ids in fixes["missing"] if all(p in best for p in ids)]
        if still:
            cov += ["", "Migne columns missing in the scan (checked on the page images; another copy of",
                    f"PG {args.vol} is needed for them):"] + [f"  cols. {m}" for m in still]
        if filled:
            src = fixes.get("patch", {}).get("source", "another copy")
            cov += ["", f"Migne columns missing in the scan, filled from {src}:"] + [f"  cols. {m}" for m in filled]
        pm = fixes.get("patch", {})
        if still and pm:
            todo = {p: q for p, q in pm["pages"].items() if p not in best}
            cov += ["", "To fill them (the other copy in data/pdf/), then merge and run this step again:",
                    f"  PDF_FILE=$PG_ROOT/data/pdf/{pm['pdf']} RUN=patch bash pg_ocr.sh {args.vol} map:"
                    + ",".join(f"{p}={q}" for p, q in sorted(todo.items())),
                    f"  bash pg_ocr.sh {args.vol} merge v4,v5+patch"]
    add = [l for _, _, _, leaves in gaps for l in leaves]
    if add:
        cov += ["", "To add them, then merge and run this step again:",
                f"  SOURCE=alt RUN=v5 bash pg_ocr.sh {args.vol} leaf:" + ",".join(map(str, add)),
                f"  bash pg_ocr.sh {args.vol} merge v4,v5"]
    sup = SCAN_FIXES.get(args.vol, {}).get("supply", [])
    if sup:
        cov += ["", "Text supplied by hand from the page image (lines the layout model missed, SCAN_FIXES \"supply\"):"]
        cov += [f"  {f['slug']}: p{f['page']}, {len(f['text'].split())} words after \"...{f['after'][-30:]}\""
                + ("  - not needed: the OCR has read it" if f.get("_read") else "" if f.get("_done")
                   else "  - NOT APPLIED (anchor not found)") for f in sup]
    cov += ["", "Greek leaves of the second scan whose words are found on no page (check):"]
    cov += [f"  alt leaf {l} (matched to a page: {u}; {n} Greek words; best overlap {o})"
            for l, u, n, o in missing] or ["  none"]
    (wdir / "coverage.txt").write_text("\n".join(cov) + "\n", encoding="utf-8")
    print("\n".join(cov))
    print(f"-> {wdir}")


if __name__ == "__main__":
    main()
