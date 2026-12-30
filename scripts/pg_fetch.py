#!/usr/bin/env python3
"""
pg_fetch.py - downloads everything a volume needs from archive.org before the OCR starts

    python3 pg_fetch.py 156 157 158 159 160 161          download and check
    python3 pg_fetch.py --check 156 157                  only list what is missing (no network)

For each volume:
  1. the main scan                data/pdf/PGxxx.pdf                     (address: default_url in pg_ocr.sh)
  2. its Internet Archive OCR     data/ia/<item>/                        (running heads -> Migne columns)
  3. the second scan              data/alt/PGxxx/                        (alt_item in pg_ocr.sh): its OCR, the
     file list and every page image leaf_NNNN.jpg, which run v5 otherwise fetches page by page; where
     archive.org has no page images (PG 159), the whole PDF second_scan.pdf, from which v5 draws the pages

Made for a weak connection (public WiFi):
  - when the connection is lost the script waits and goes on by itself (up to --wait hours);
  - a PDF is resumed where it stopped, finished files are never fetched again;
  - a file only gets its name when it is complete: size and MD5 as given by archive.org, a PDF starts with
    %PDF, a page image is a whole JPEG.  So the login page of a WiFi is never saved as a scan.
The second scan is left out where its OCR has no Greek (microfilm copies): its pages could not be matched anyway.

Exit code 0: everything is on the disk.  1: something is missing (run the same command again).
"""
import argparse
import concurrent.futures as cf
import gzip
import hashlib
import http.client
import json
import re
import shutil
import sys
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

VERSION = "1.1 (2026-12-30)"
HERE = Path(__file__).resolve().parent
BASE = "https://archive.org"
AGENT = {"User-Agent": "pg-ocr/fetch 1.0 (research; kraken)"}
TWO_DIGIT = {41, 43, 44, 46, 47, 48, 49, 50}        # as ALT_TWO_DIGIT in pg_ocr_volume.py
NETWORK = (urllib.error.URLError, http.client.HTTPException, OSError)      # HTTPError is handled before
quote = urllib.parse.quote


class Missing(Exception):
    """archive.org says that the file does not exist"""


class Bad(Exception):
    """the server answered, but not with the file"""


class Offline(Exception):
    """no connection for longer than --wait"""


def say(*a):
    print(time.strftime("[%H:%M:%S]"), *a, flush=True)


# ------------------------------------------------------------------ connection
class Net:
    def __init__(self, base, wait_hours, poll=30):
        self.base, self.limit, self.poll = base, wait_hours * 3600, poll
        self.lock, self.dead = threading.Lock(), False

    def alive(self):
        """archive.org itself answers (a WiFi login page does not count)"""
        try:
            with urllib.request.urlopen(urllib.request.Request(self.base + "/metadata/PatrologiaGraeca/metadata/identifier",
                                                               headers=AGENT), timeout=30) as r:
                return json.loads(r.read()).get("result") == "PatrologiaGraeca"
        except urllib.error.HTTPError:
            return False
        except (ValueError, AttributeError, *NETWORK):
            return False

    def wait(self, why):
        """returns when archive.org answers again; one thread asks, the others wait for it.
        True: the connection had been lost; False: archive.org answered all the time"""
        with self.lock:
            if self.dead:
                raise Offline()
            if self.alive():
                return False
            t0 = told = time.time()
            say(f"no connection to archive.org ({why}) - waiting; nothing is lost.")
            say("  On a public WiFi: open any page in the browser, it may ask you to log in again.")
            while time.time() - t0 < self.limit and not self.dead:
                time.sleep(self.poll)
                if self.alive():
                    say(f"connection is back after {(time.time() - t0) / 60:.0f} min - going on")
                    return True
                if time.time() - told > 900:
                    told = time.time()
                    say(f"  still no connection ({(told - t0) / 60:.0f} min)")
            self.dead = True
            raise Offline()

    def open(self, url, start=0, timeout=180):
        h = dict(AGENT)
        if start:
            h["Range"] = f"bytes={start}-"
        return urllib.request.urlopen(urllib.request.Request(url.replace("https://archive.org", self.base, 1), headers=h),
                                      timeout=timeout)

    def retry(self, action, name, tries=6, size=lambda: 0):
        """runs action(); a lost connection is waited for, a refusal of the server is tried a few times.
        size(): bytes on the disk so far; as long as they grow, broken transfers do not count"""
        k = cuts = 0
        while True:
            before = size()
            try:
                return action()
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    raise Missing(name) from None
                k += 1
                if k >= tries:
                    raise Bad(f"{name}: the server answers {e.code}") from None
                time.sleep(min(120, self.poll * k) if e.code in (429, 503) else min(60, self.poll / 3 * k))
            except Bad as e:
                k += 1
                if k >= tries:
                    raise
                self.wait(str(e))
                time.sleep(min(60, self.poll / 6 * k))
            except NETWORK as e:
                why = str(getattr(e, "reason", e))[:80]
                cuts = 0 if self.wait(why) or size() > before else cuts + 1
                if cuts >= 20:                        # archive.org is there, but not this file
                    raise Bad(f"{name}: the transfer breaks off every time ({why})") from None
                time.sleep(min(60, self.poll / 10 * (cuts + 1)))


def get_small(net, url, dest, valid):
    """a file fetched in one piece"""
    def once():
        with net.open(url) as r:
            size, data = r.headers.get("Content-Length"), r.read()
        if size and int(size) != len(data):
            raise OSError("connection cut")
        if not valid(data):
            raise Bad(f"{dest.name}: not the expected file")
        part = dest.with_name(dest.name + ".part")
        part.write_bytes(data)
        part.replace(dest)
        return len(data)
    dest.parent.mkdir(parents=True, exist_ok=True)
    return net.retry(once, dest.name)


def md5_of(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def get_big(net, url, dest, size, md5):
    """a PDF, resumed where it stopped"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    state = {"told": time.time(), "sum": None}

    def head_ok():
        with open(part, "rb") as fh:
            return fh.read(1024).lstrip()[:4] == b"%PDF"

    def once():
        have = part.stat().st_size if part.exists() else 0
        if have and (not head_ok() or size and have > size):
            part.unlink()
            have = 0
        if not size or have < size:
            with net.open(url, have) as r:
                if have and r.status != 206:          # the server starts again from the beginning
                    have = 0
                total = size or have + int(r.headers.get("Content-Length") or 0)
                b = r.read(1 << 18)
                if not have and b.lstrip()[:4] != b"%PDF":      # before the part on the disk is touched
                    raise Bad(f"{dest.name}: not a PDF (login page of the WiFi?)")
                with open(part, "ab" if have else "wb") as fh:
                    while b:
                        fh.write(b)
                        have += len(b)
                        if time.time() - state["told"] > 60:
                            state["told"] = time.time()
                            say(f"  {dest.name}: {have / 1e6:.0f} of {total / 1e6:.0f} MB")
                        b = r.read(1 << 18)
            if total and have < total:
                raise OSError("connection cut")
        if size and have != size:
            part.unlink()
            raise Bad(f"{dest.name}: wrong size")
        if md5:
            got = md5_of(part)
            if got != md5 and got != state["sum"]:    # damaged: once more from the beginning
                state["sum"] = got
                part.unlink()
                raise Bad(f"{dest.name}: checksum differs")
            if got != md5:
                say(f"  {dest.name}: the checksum given by archive.org is out of date (same file twice) - accepted")
        part.replace(dest)
        return have
    return net.retry(once, dest.name, size=lambda: part.stat().st_size if part.exists() else 0)


# ------------------------------------------------------------------ what a volume needs
def table(func, vol):
    """the entry of a volume in the function default_url or alt_item of pg_ocr.sh"""
    s = (HERE / "pg_ocr.sh").read_text(encoding="utf-8")
    body = s[s.index(f"\n{func}() {{"):]
    body = body[:body.index("\n}")]
    m = re.search(rf'^\s*{vol}\) (?:echo|printf \'%s\\n\') "([^"]*)"', body, re.M)
    return m[1] if m else ""


def item_files(net, root, item):
    """{name: (size, md5)} of an archive.org item, kept for a week"""
    f = root / "data" / "ia" / "_files" / f"{item}.json"
    if not f.exists() or time.time() - f.stat().st_mtime > 7 * 86400:
        def valid(data):
            try:
                return bool(json.loads(data).get("result"))
            except (ValueError, AttributeError):
                return False
        get_small(net, f"https://archive.org/metadata/{quote(item)}/files", f, valid)
    return {x["name"]: (int(x.get("size") or 0), x.get("md5")) for x in json.loads(f.read_text(encoding="utf-8"))["result"]}


def gz_ok(data):
    try:
        return len(gzip.decompress(data)) > 0
    except (OSError, EOFError, ValueError):
        return False


def jpg_ok(data):
    return len(data) > 1000 and data[:2] == b"\xff\xd8" and b"\xff\xd9" in data[-64:]


def greek_words(text):
    t = "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c)).lower().replace("ς", "σ")
    return len(re.findall(r"[α-ω]{7,}", t))


class Volume:
    def __init__(self, root, vol):
        self.root, self.vol, self.tag = root, vol, f"PG{vol:03d}"
        self.pdf = root / "data" / "pdf" / f"{self.tag}.pdf"
        self.url = table("default_url", vol)
        m = re.match(r"https://archive\.org/download/([^/]+)/(.+)\.pdf$", self.url)
        self.item, self.prefix = (m[1], urllib.parse.unquote(m[2])) if m else ("", "")
        name = self.prefix if self.prefix != self.item else self.item          # as ia_main() in pg_structure.py
        self.ia = root / "data" / "ia" / re.sub(r"[^\w.-]+", "_", name)
        alt = table("alt_item", vol)
        if alt == "none":
            self.alt_item = self.alt_prefix = ""
        elif alt:
            self.alt_item, _, p = alt.partition("|")
            self.alt_prefix = p or self.alt_item
        else:
            self.alt_item = "PatrologiaGraeca"
            self.alt_prefix = f"Patrologia Graeca Vol. {vol}" if vol in TWO_DIGIT else f"Patrologia Graeca Vol. {vol:03d}"
        self.alt = root / "data" / "alt" / self.tag
        self.alt_pdf = self.alt / "second_scan.pdf"

    def leaves(self):
        """(leaf numbers of the second scan, those still to fetch); None: its OCR is not here yet"""
        st, pi = self.alt / "searchtext.txt.gz", self.alt / "pageindex.json.gz"
        if not (st.exists() and pi.exists()):
            return None
        if greek_words(gzip.decompress(st.read_bytes()).decode("utf-8", "replace")) < 500:
            return [], []
        n = len(json.loads(gzip.decompress(pi.read_bytes())))
        if self.alt_pdf.exists():                      # the pages are drawn from the PDF
            return list(range(n)), []
        gone = self.alt / "leaves_missing.json"
        gone = set(json.loads(gone.read_text())) if gone.exists() else set()
        want = [i for i in range(n) if i not in gone]
        here = {p.name for p in self.alt.glob("leaf_*.jpg")}
        return want, [i for i in want if f"leaf_{i:04d}.jpg" not in here]

    def missing(self):
        """what is not on the disk, as text"""
        out = []
        if not (self.pdf.exists() and self.pdf.stat().st_size):
            out.append("main scan (PDF)")
        if not all((self.ia / f).exists() for f in ("searchtext.txt.gz", "pageindex.json.gz")) \
                and not (self.ia / "no_ocr").exists():
            out.append("OCR of the main scan")
        if self.alt_item:
            lv = self.leaves()
            if lv is None:
                out.append("second scan")
            elif lv[1]:
                out.append(f"{len(lv[1])} of {len(lv[0])} pages of the second scan")
        return out


def fetch(net, v, jobs):
    say(f"===== {v.tag} =====")
    if not v.item:
        raise Bad(f"{v.tag}: no download address in pg_ocr.sh")
    files = item_files(net, v.root, v.item)
    # 1. main scan
    size, md5 = files.get(f"{v.prefix}.pdf", (0, None))
    if v.pdf.exists() and v.pdf.stat().st_size:
        n = v.pdf.stat().st_size
        if size and n != size and not (v.root / "output" / v.tag / "v4" / "summary.json").exists():
            raise Bad(f"{v.pdf} is another file than the scan of {v.tag} on archive.org ({n} instead of {size} bytes); "
                      f"give it another name and run this again")
        say(f"main scan: here ({n / 1e6:.0f} MB)")
    else:
        say(f"main scan: downloading {size / 1e6:.0f} MB")
        t0 = time.time()
        n = get_big(net, v.url, v.pdf, size, md5)
        say(f"main scan: complete, {n / 1e6:.0f} MB in {(time.time() - t0) / 60:.0f} min")
    # 2. OCR of the main scan (page heads)
    for name, suffix in (("searchtext.txt.gz", "_hocr_searchtext.txt.gz"), ("pageindex.json.gz", "_hocr_pageindex.json.gz")):
        f = v.ia / name
        if not f.exists() and not (v.ia / "no_ocr").exists():
            try:
                get_small(net, f"https://archive.org/download/{v.item}/{quote(v.prefix)}{suffix}", f, gz_ok)
            except Missing:                            # pg_works.py then takes the text layer of the PDF
                v.ia.mkdir(parents=True, exist_ok=True)
                (v.ia / "no_ocr").write_text("archive.org has no hOCR text of this scan\n")
                say("OCR of the main scan: archive.org has none (the text layer of the PDF is used)")
    # 3. second scan
    if not v.alt_item:
        say("second scan: there is none for this volume")
        return
    for name, suffix in (("searchtext.txt.gz", "_hocr_searchtext.txt.gz"), ("pageindex.json.gz", "_hocr_pageindex.json.gz")):
        f = v.alt / name
        if not f.exists():
            get_small(net, f"https://archive.org/download/{v.alt_item}/{quote(v.alt_prefix)}{suffix}", f, gz_ok)
    names = [n for n in item_files(net, v.root, v.alt_item) if n.startswith(v.alt_prefix)]
    if not (v.alt / "files.json").exists():            # read by jp2_kinds() in pg_ocr_volume.py
        (v.alt / "files.json").write_text(json.dumps(names, indent=1), encoding="utf-8")
    want, todo = v.leaves()
    if not want:
        say("second scan: its OCR has no Greek, the pages cannot be matched - left out")
        return
    say(f"second scan: {len(want)} pages, {len(want) - len(todo)} here, {len(todo)} to download")
    if not todo:
        return
    kinds = [k for k in ("zip", "tar") if f"{v.alt_prefix}_jp2.{k}" in names]
    if not kinds and f"{v.alt_prefix}.pdf" in names:
        size, md5 = item_files(net, v.root, v.alt_item)[f"{v.alt_prefix}.pdf"]
        say(f"second scan: no page images on archive.org, the whole PDF is taken instead ({size / 1e6:.0f} MB)")
        n = get_big(net, f"https://archive.org/download/{v.alt_item}/{quote(v.alt_prefix)}.pdf", v.alt_pdf, size, md5)
        say(f"second scan: PDF complete, {n / 1e6:.0f} MB")
        return
    kinds = kinds or ["tar", "zip"]

    def leaf(i):
        inner = quote(f"{v.alt_prefix}_jp2/{v.alt_prefix}_{i:04d}.jp2", safe="")
        for k in kinds:
            try:
                return get_small(net, f"https://archive.org/download/{v.alt_item}/{quote(v.alt_prefix)}_jp2.{k}/{inner}&ext=jpg",
                                 v.alt / f"leaf_{i:04d}.jpg", jpg_ok)
            except Missing:
                continue
        raise Missing(f"leaf {i}")

    done = got = 0
    gone, bad, t0, told = [], [], time.time(), time.time()
    with cf.ThreadPoolExecutor(jobs) as pool:
        run = {pool.submit(leaf, i): i for i in todo}
        try:
            for f in cf.as_completed(run):
                try:
                    got += f.result()
                    done += 1
                except Missing:
                    gone.append(run[f])
                except Bad as e:
                    bad.append(run[f])
                    say(f"  {e}")
                if time.time() - told > 60:
                    told = time.time()
                    left = (time.time() - t0) / max(1, done) * (len(todo) - done) / 60
                    say(f"  {done} of {len(todo)} pages, {got / 1e6:.0f} MB, about {left:.0f} min left")
        except (Offline, KeyboardInterrupt):
            net.dead = True                           # the other threads stop as well
            for f in run:
                f.cancel()
            raise
    if gone:
        if len(gone) > max(20, len(want) // 10):       # not a few odd leaves: something is wrong with the address
            raise Bad(f"{v.tag}: {len(gone)} pages of the second scan are not found on archive.org")
        old = v.alt / "leaves_missing.json"
        have = json.loads(old.read_text()) if old.exists() else []
        old.write_text(json.dumps(sorted({*have, *gone})))
        say(f"  not on archive.org: {len(gone)} pages ({', '.join(map(str, sorted(gone)[:12]))})")
    say(f"second scan: {done} pages, {got / 1e6:.0f} MB in {(time.time() - t0) / 60:.0f} min")
    if bad:
        raise Bad(f"{v.tag}: {len(bad)} pages of the second scan could not be fetched")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("vols", type=int, nargs="+")
    ap.add_argument("--root", type=Path, default=Path("/mnt/e/PG_OCR"))
    ap.add_argument("--check", action="store_true", help="only list what is missing")
    ap.add_argument("--wait", type=float, default=12, help="hours to wait for a lost connection")
    ap.add_argument("--jobs", type=int, default=3, help="page images fetched at the same time")
    ap.add_argument("--base", default=BASE, help=argparse.SUPPRESS)            # tests
    ap.add_argument("--poll", type=float, default=30, help=argparse.SUPPRESS)  # tests
    a = ap.parse_args()
    vols = [Volume(a.root, v) for v in a.vols]
    if not a.check:
        say(f"pg_fetch.py {VERSION}: {', '.join(v.tag for v in vols)}")
        (a.root / "data").mkdir(parents=True, exist_ok=True)
        free = shutil.disk_usage(a.root / "data").free / 1e9
        say(f"free space: {free:.0f} GB" + ("  WARNING: less than 20 GB" if free < 20 else ""))
        net = Net(a.base, a.wait, a.poll)
        for v in vols:
            if not v.missing():                       # no network needed
                say(f"===== {v.tag} ===== everything is here")
                continue
            try:
                fetch(net, v, a.jobs)
            except Missing as e:
                say(f"ERROR {v.tag}: not found on archive.org: {e}")
            except Bad as e:
                say(f"ERROR {e}")
            except Offline:
                say(f"no connection for {a.wait:g} hours - stopped; everything finished is kept")
                break
            except KeyboardInterrupt:
                say("stopped by the user; everything finished is kept")
                sys.exit(130)
    print()
    rc = 0
    for v in vols:
        m = v.missing()
        rc |= bool(m)
        print(f"{v.tag}: " + ("complete" if not m else "MISSING " + "; ".join(m)))
    sys.exit(rc)


if __name__ == "__main__":
    main()
