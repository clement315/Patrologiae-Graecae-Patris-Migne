#!/usr/bin/env python3
"""pg_hexapla_review.py - the list of places in the Hexapla tables (PG 15-16) that a person has to
check against the scan, made from the output of pg_hexapla.py (text stage).

    python3 pg_hexapla_review.py --vol 15 [--root /mnt/e/PG_OCR] [--field <field-hexapla dir>]

What is listed (one row per place, most urgent first):
  1  word unknown to Field's whole vocabulary, a Field word of the same reading is almost the same
     (very likely an OCR error: "ἀδαλφοί" -> "ἀδελφοί")
  2  word unknown to Field's vocabulary, a similar word elsewhere in Field (likely OCR error)
  3  word unknown, nothing similar (OCR garbage, a name, or a form Field does not have)
  4  same word as in Field's reading but accents/breathings differ
  5  whole cell: kraken was unsure (mean confidence < 0.80) and nothing in Field confirms it
  6  verse number not read in the scan (supplied from Field or missing)
  7  region laid out as a table that is not one (notes, text block): to recognise as prose
Words that Field confirms (same letters in the linked reading, or a known Greek form) are not listed.

Output in output/PGxxx/hexapla/review/:
  PGxxx_review.tsv    the list (status and correction columns empty, to be filled in)
  PGxxx_review.html   the same list with the cut-out of the scan beside every place; decisions are
                      kept in the browser and can be exported as a TSV
  snips/              the cut-outs (from the column images of the work folder)
"""
import argparse
import collections
import csv
import difflib
import html
import json
import re
import sys
import unicodedata
from pathlib import Path

VERSION = "1.0"
PUNCT = " .,;·:·'’ʼ´`()[]{}«»\"!?※↙⁂÷—–-…*+†‡§|/\\0123456789"


def strip_marks(s):
    return "".join(ch for ch in unicodedata.normalize("NFD", s) if not unicodedata.combining(ch))


def base(w):
    """letters only, no accents, lower case, final sigma = sigma"""
    w = strip_marks(w).lower().replace("ς", "σ")
    return "".join(ch for ch in w if "α" <= ch <= "ω")


def accented(w):
    """the word with its accents and breathings, grave = acute, no final punctuation, lower case"""
    w = unicodedata.normalize("NFD", w.strip(PUNCT)).replace("\u0300", "\u0301")
    w = "".join(ch for ch in w if unicodedata.combining(ch) or "α" <= ch.lower() <= "ω" or ch in "ςΣ")
    return unicodedata.normalize("NFC", w).lower().replace("ς", "σ")


def enclitic_only(a, b):
    """the only difference is a second acute before an enclitic (στόχασαί σε) or its absence"""
    da = unicodedata.normalize("NFD", a)
    db = unicodedata.normalize("NFD", b)
    return da.replace("\u0301", "") == db.replace("\u0301", "") and \
        abs(da.count("\u0301") - db.count("\u0301")) == 1 and min(da.count("\u0301"), db.count("\u0301")) >= 1


def tokens(t):
    out = []
    for w in t.split():
        core = w.strip(PUNCT)
        if core:
            out.append(core)
    return out


class Vocab:
    def __init__(self, field_root):
        self.count = collections.Counter()
        self.acc = collections.defaultdict(collections.Counter)
        for f in sorted(Path(field_root).glob("data/*.json")):
            d = json.loads(f.read_text(encoding="utf-8"))
            for es in d["verses"].values():
                for e in es:
                    for w in tokens(re.sub(r"\^\d+", "", e.get("t", ""))):
                        b = base(w)
                        if len(b) >= 1:
                            self.count[b] += 1
                            self.acc[b][accented(w)] += 1
        self.by_key = collections.defaultdict(list)
        for b in self.count:
            if len(b) >= 3:
                self.by_key[(b[0], len(b))].append(b)

    def near(self, b, cutoff=0.8):
        cands = []
        for L in range(len(b) - 2, len(b) + 3):
            cands += self.by_key.get((b[0], L), [])
        if len(b) >= 4:          # the first letter itself may be misread (Αίβανος, Τελλίῳ)
            for L in range(len(b) - 1, len(b) + 2):
                for k, v in self.by_key.items():
                    if k[1] == L and k[0] != b[0]:
                        cands += [x for x in v if x[1:] == b[1:]]
        m = difflib.get_close_matches(b, cands, n=1, cutoff=cutoff)
        return m[0] if m else None


def word_confs(xml):
    """{word: lowest confidence} of a kraken PAGE/ALTO file"""
    out = {}
    if not xml.exists():
        return out
    txt = xml.read_text(encoding="utf-8", errors="replace")
    for m in re.finditer(r"<Word\b.*?</Word>", txt, re.S):
        u = re.findall(r"<Unicode>(.*?)</Unicode>", m.group(0), re.S)     # the word's own TextEquiv is last
        c = re.findall(r'conf="([\d.]+)"', m.group(0))
        if u and c:
            w = unicodedata.normalize("NFC", html.unescape(u[-1])).strip()
            out[w] = min(out.get(w, 1.0), float(c[-1]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vol", type=int, required=True)
    ap.add_argument("--root", default="/mnt/e/PG_OCR")
    ap.add_argument("--field", default=None)
    ap.add_argument("--no-snips", action="store_true")
    args = ap.parse_args()
    root = Path(args.root)
    tag = f"PG{args.vol:03d}"
    hx = root / "output" / tag / "hexapla"
    work = root / "work" / tag / "hexapla"
    froot = Path(args.field) if args.field else next(
        (p for p in [root / "field-hexapla-main" / "field-hexapla-main", root / "field-hexapla-main",
                     root / "field-hexapla"] if (p / "data").is_dir()), None)
    if froot is None:
        sys.exit("Field data (field-hexapla) not found - give --field")
    out = hx / "review"
    (out / "snips").mkdir(parents=True, exist_ok=True)
    print(f"[review] {tag}: Field vocabulary from {froot}", flush=True)
    voc = Vocab(froot)
    print(f"[review] {len(voc.count)} word forms in Field", flush=True)
    cells = [json.loads(l) for l in open(hx / f"{tag}_hexapla.jsonl", encoding="utf-8") if l.strip()]
    layout = {}
    for l in open(work / "layout.jsonl", encoding="utf-8"):
        if l.strip():
            r = json.loads(l)
            layout[r["page"]] = r
    boxes = {c["crop"]: c["box"] for r in layout.values() for c in r["crops"]}
    wconf_cache = {}

    items = []
    snip_of = {}

    def snip(c):
        key = (c["crop"], c["y"])
        if key in snip_of:
            return snip_of[key]
        name = f"{c['crop']}_{c['y']}.jpg"
        snip_of[key] = name
        if args.no_snips or (out / "snips" / name).exists():
            return name
        png = work / "crops" / f"{c['crop']}.png"
        box = boxes.get(c["crop"])
        if not png.exists() or not box:
            snip_of[key] = ""
            return ""
        from PIL import Image
        ys = [l[0] - box[1] for l in c["lines"]] or [c["y"] - box[1]]
        with Image.open(png) as im:
            y0, y1 = max(0, min(ys) - 60), min(im.height, max(ys) + 22)
            part = im.crop((0, y0, im.width, y1)).convert("L")
            if part.width > 700:
                part = part.resize((700, round(part.height * 700 / part.width)))
            part.save(out / "snips" / name, quality=70)
        return name

    def add(prio, cat, c, word="", sugg="", src="", note=""):
        f = c.get("field") or {}
        items.append({
            "priority": prio, "category": cat, "pdf_page": c["page"], "migne_col": c["migne_col"],
            "quarter": c["quarter"], "version": c["version"] + (f" ({c['siglum']})" if c.get("siglum") else ""),
            "verse": c["verse"] or "", "verse_from": c["verse_from"], "word": word, "suggestion": sugg,
            "suggestion_from": src, "note": note, "ocr_cell": c["text"],
            "field": f"{f.get('book', '')} {f.get('key', '')} (F. {f.get('vol', '')}:{f.get('page', '')})" if f else "",
            "field_reading": f.get("reading", "") if f else "", "conf": c["conf"] or "",
            "snip": snip(c), "status": "", "correction": ""})

    cats = {1: "OCR? (Field reading has almost the same word)", 2: "OCR? (similar word elsewhere in Field)",
            3: "unknown word", 4: "accents/breathings differ from Field", 5: "whole cell garbled or uncertain (read it again)",
            6: "verse number not read", 7: "not a table (recognise as prose)"}
    for c in cells:
        if c["version"] == "Hebr-gr":
            continue            # transliterated Hebrew: Field rarely has it; checked with the Hebrew, not here
        f = c.get("field") or {}
        reading = f.get("reading") or ""
        rtoks = {base(w): w for w in tokens(reading)} if reading else {}
        etoks = {base(w): w for w in tokens(re.sub(r"\^\d+", "", f.get("entry", "")))} if f else {}
        if c["crop"] not in wconf_cache:
            wconf_cache[c["crop"]] = word_confs(work / "crops" / f"{c['crop']}.xml")
        wc = wconf_cache[c["crop"]]
        listed = 0
        pending = []
        toks_ = tokens(c["text"])
        for w in toks_:
            b = base(w)
            if len(b) < 2:
                continue
            if b in rtoks or b in etoks:
                fw = rtoks.get(b) or etoks.get(b)
                if accented(w) != accented(fw) and strip_marks(accented(w)) == strip_marks(accented(fw)) \
                        and any(unicodedata.combining(x) for x in unicodedata.normalize("NFD", fw)) \
                        and not enclitic_only(accented(w), accented(fw)):
                    pending.append((4, w, fw, "Field reading", f"kraken word conf {wc.get(w, '')}"))
                continue
            if voc.count.get(b, 0) >= 1:
                continue        # a Greek form Field knows (another verse); not checked further
            best = None
            for fb, fw in list(rtoks.items()) + list(etoks.items()):
                r = difflib.SequenceMatcher(None, b, fb).ratio()
                if r >= 0.7 and (best is None or r > best[0]):
                    best = (r, fw)
            conf = wc.get(w, "")
            if best:
                pending.append((1, w, best[1], "Field reading", f"similarity {best[0]:.2f}; kraken word conf {conf}"))
            else:
                nb = voc.near(b) if len(b) >= 3 else None
                if nb:
                    fw = voc.acc[nb].most_common(1)[0][0]
                    pending.append((2, w, fw, "Field vocabulary", f"kraken word conf {conf}"))
                else:
                    pending.append((3, w, "", "", f"kraken word conf {conf}"))
        bad = [x for x in pending if x[0] in (2, 3)]
        if len(bad) >= 3 and len(bad) >= 0.35 * max(1, len(toks_)):
            # a garbled cell: read the whole cell again rather than word by word
            add(5, cats[5], c, note=f"{len(bad)} of {len(toks_)} words unknown; mean kraken confidence "
                                    f"{c['conf'] if c['conf'] is not None else '?'}")
            listed = 1
        else:
            for pr, w, sg, src, nt in pending:
                add(pr, cats[pr], c, w, sg, src, nt)
            listed = len(pending)
        if c["conf"] is not None and c["conf"] < 0.80 and not listed and not (c.get("field_seg_score", 0) >= 0.9):
            add(5, cats[5], c, note=f"mean kraken confidence {c['conf']:.2f}")
        if c["verse_from"] in ("from Field", "not read"):
            add(6, cats[6], c, note="verse " + ("supplied from Field" if c["verse_from"] == "from Field" else "missing"))
    ls = hx / f"{tag}_layout_suspect.tsv"
    if ls.exists():
        for r in csv.DictReader(open(ls, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE):
            p = int(r["pdf_page"])
            items.append({"priority": 7, "category": cats[7], "pdf_page": p, "migne_col": "", "quarter": "",
                          "version": "", "verse": "", "verse_from": "", "word": "", "suggestion": "",
                          "suggestion_from": "", "note": f"region {r['region']} (y {r['y0']}-{r['y1']}): {r['reason']}",
                          "ocr_cell": r["text (kraken, cut by the table columns)"][:400], "field": "",
                          "field_reading": "", "conf": "", "snip": "", "status": "", "correction": ""})
    items.sort(key=lambda x: (x["priority"], x["pdf_page"], str(x["quarter"])))
    for k, it in enumerate(items, 1):
        it["id"] = k
    cols = ["id", "priority", "category", "pdf_page", "migne_col", "quarter", "version", "verse", "word",
            "suggestion", "suggestion_from", "note", "ocr_cell", "field", "field_reading", "snip", "status", "correction"]
    with open(out / f"{tag}_review.tsv", "w", encoding="utf-8", newline="") as fh:
        wr = csv.writer(fh, delimiter="\t", quoting=csv.QUOTE_MINIMAL, lineterminator="\n")
        wr.writerow(cols)
        for it in items:
            wr.writerow([str(it[k]).replace("\t", " ").replace("\n", " ") for k in cols])
    write_html(out / f"{tag}_review.html", tag, items, cats)
    cnt = collections.Counter(it["priority"] for it in items)
    print(f"[review] {len(items)} places to check:")
    for p in sorted(cnt):
        print(f"   {p}  {cats[p]}: {cnt[p]}")
    print(f"[review] -> {out}")


def write_html(path, tag, items, cats):
    data = json.dumps([{k: it[k] for k in ("id", "priority", "pdf_page", "migne_col", "quarter", "version", "verse",
                                          "word", "suggestion", "suggestion_from", "note", "ocr_cell", "field",
                                          "field_reading", "snip")} for it in items], ensure_ascii=False)
    catj = json.dumps({str(k): v for k, v in cats.items()}, ensure_ascii=False)
    page = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TAG__ Hexapla review</title>
<style>
:root{--bg:#fbfaf7;--fg:#1d1b18;--mut:#6b665e;--line:#e2ddd3;--card:#fff;--acc:#8a3b12;--ok:#2f6b3a;--bad:#a3261b}
@media (prefers-color-scheme:dark){:root{--bg:#191816;--fg:#ece8e1;--mut:#a29b90;--line:#38352f;--card:#22211e;--acc:#e09a6b;--ok:#7fc28b;--bad:#ef8a7f}}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.45 "Gentium Plus","GFS Didot","Noto Serif",Georgia,serif}
header{position:sticky;top:0;background:var(--bg);border-bottom:1px solid var(--line);padding:10px 16px;z-index:2}
h1{font-size:18px;margin:0 0 6px}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;font:13px system-ui,sans-serif}
select,input,button{font:inherit;padding:4px 8px;border:1px solid var(--line);border-radius:4px;background:var(--card);color:var(--fg)}
button{cursor:pointer}
main{padding:12px 16px;max-width:1100px}
.it{background:var(--card);border:1px solid var(--line);border-radius:6px;padding:10px 12px;margin:0 0 10px;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:12px}
@media (max-width:760px){.it{grid-template-columns:1fr}}
.it img{max-width:100%;border:1px solid var(--line);background:#fff}
.meta{font:12px system-ui,sans-serif;color:var(--mut)}
.w{font-size:18px}.w b{color:var(--bad)} .w .s{color:var(--ok)}
.cell{margin:4px 0}.fr{color:var(--mut)}
.done{opacity:.55}
.act{display:flex;gap:6px;flex-wrap:wrap;margin-top:6px;font:13px system-ui,sans-serif}
.act .on{outline:2px solid var(--acc)}
mark{background:#f3d9a4;color:#000}
</style></head><body>
<header><h1>__TAG__ – Hexapla: places to check against the scan</h1>
<div class="bar">
<label>kind <select id="cat"><option value="">all</option></select></label>
<label>page from <input id="pf" type="number" style="width:5em"></label><label>to <input id="pt" type="number" style="width:5em"></label>
<label><input id="hide" type="checkbox"> hide checked</label>
<button id="exp">export decisions (TSV)</button>
<span id="cnt"></span></div></header>
<main id="list"></main>
<script>
const ITEMS=__DATA__, CATS=__CATS__, KEY="hexapla-review-__TAG__";
let st={}; try{st=JSON.parse(localStorage.getItem(KEY)||"{}")}catch(e){}
function save(){try{localStorage.setItem(KEY,JSON.stringify(st))}catch(e){}}
const sel=document.getElementById("cat");
for(const k in CATS){const o=document.createElement("option");o.value=k;o.textContent=k+" "+CATS[k]+" ("+ITEMS.filter(i=>i.priority==k).length+")";sel.appendChild(o)}
function esc(s){return String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]))}
function hl(t,w){if(!w)return esc(t);const i=t.indexOf(w);return i<0?esc(t):esc(t.slice(0,i))+"<mark>"+esc(w)+"</mark>"+esc(t.slice(i+w.length))}
const PAGE=200; let shown=PAGE;
function render(){
 const c=sel.value,pf=+document.getElementById("pf").value||0,pt=+document.getElementById("pt").value||1e9,h=document.getElementById("hide").checked;
 const L=ITEMS.filter(i=>(!c||i.priority==c)&&i.pdf_page>=pf&&i.pdf_page<=pt&&!(h&&st[i.id]&&st[i.id].s));
 document.getElementById("cnt").textContent=L.length+" shown · "+Object.values(st).filter(x=>x.s).length+" of "+ITEMS.length+" decided";
 const m=document.getElementById("list"); m.innerHTML="";
 for(const i of L.slice(0,shown)){
  const d=document.createElement("div"); const s=st[i.id]||{};
  d.className="it"+(s.s?" done":"");
  d.innerHTML=`<div><div class="meta">#${i.id} · ${esc(CATS[i.priority])} · p. ${i.pdf_page} · col. ${esc(i.migne_col)} ${esc(i.quarter)} · ${esc(i.version)} · v. ${esc(i.verse)}</div>
  ${i.word?`<div class="w"><b>${esc(i.word)}</b>${i.suggestion?` → <span class="s">${esc(i.suggestion)}</span> <span class="meta">(${esc(i.suggestion_from)})</span>`:""}</div>`:""}
  <div class="meta">${esc(i.note)}</div>
  <div class="cell">${hl(i.ocr_cell,i.word)}</div>
  ${i.field?`<div class="fr">Field ${esc(i.field)}: ${esc(i.field_reading)}</div>`:""}
  <div class="act"><button data-s="ok">scan = OCR (correct)</button>${i.suggestion?`<button data-s="sugg">scan = suggestion</button>`:""}<button data-s="fix">other:</button><input placeholder="what the scan has" value="${esc(s.c||"")}" style="flex:1;min-width:8em"></div></div>
  <div>${i.snip?`<img loading="lazy" src="snips/${encodeURIComponent(i.snip)}" alt="scan p. ${i.pdf_page}">`:`<span class="meta">(no cut-out: open the page)</span>`}</div>`;
  for(const b of d.querySelectorAll("button[data-s]")){ if(s.s==b.dataset.s)b.classList.add("on");
   b.onclick=()=>{const inp=d.querySelector("input");st[i.id]={s:b.dataset.s,c:b.dataset.s=="sugg"?i.suggestion:inp.value};save();render()}}
  d.querySelector("input").onchange=e=>{st[i.id]={s:"fix",c:e.target.value};save();render()};
  m.appendChild(d)}
 if(L.length>shown){const b=document.createElement("button");b.textContent="show more";b.onclick=()=>{shown+=PAGE;render()};m.appendChild(b)}
}
for(const id of ["cat","pf","pt","hide"])document.getElementById(id).onchange=()=>{shown=PAGE;render()};
document.getElementById("exp").onclick=()=>{
 const rows=[["id","pdf_page","migne_col","quarter","version","verse","word","status","correction"]];
 for(const i of ITEMS){const s=st[i.id];if(s&&s.s)rows.push([i.id,i.pdf_page,i.migne_col,i.quarter,i.version,i.verse,i.word,s.s,s.c||""])}
 const b=new Blob([rows.map(r=>r.join("\\t")).join("\\n")+"\\n"],{type:"text/tab-separated-values"});
 const a=document.createElement("a");a.href=URL.createObjectURL(b);a.download="__TAG___review_decisions.tsv";a.click()};
render();
</script></body></html>"""
    path.write_text(page.replace("__DATA__", data).replace("__CATS__", catj).replace("__TAG__", tag), encoding="utf-8")


if __name__ == "__main__":
    main()
