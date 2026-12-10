"""Index documents from ..\rag_docs into rag.documents / rag.chunks.
  python rag_ingest.py            index new files only
  python rag_ingest.py --rebuild  wipe and re-index everything
Improvements: text cleaning (NFKC, header/footer removal, hyphen/line joins), chunking by legal article
(Arabic 'مادة' / English 'Article') when a document has them, else paragraph chunks (~1000 chars),
Arabic normalisation column used for full-text search.
Supported: .pdf .docx .txt .md ; optional <name>.meta.json (title, doc_type, issuer, doc_date, lang)."""
import os, sys, re, json, zipfile, collections
import xml.etree.ElementTree as ET
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "libs"))
_qbin = Path(sys.executable).resolve().parents[2] / "bin"
if _qbin.exists():
    os.environ["PATH"] = str(_qbin) + os.pathsep + os.environ.get("PATH", "")
    if hasattr(os, "add_dll_directory"): os.add_dll_directory(str(_qbin))
import psycopg
from rag_text import norm
import unicodedata
for line in (HERE / ".env.rag").read_text().splitlines():
    if "=" in line: k, v = line.split("=", 1); os.environ[k.strip()] = v.strip()
DSN = " ".join(f"{a}={os.environ[b]}" for a, b in [("host","PGHOST"),("port","PGPORT"),("dbname","PGDATABASE"),("user","PGUSER"),("password","PGPASSWORD")])
DOCS = HERE.parent / "rag_docs"
TARGET, MAXLEN = 1000, 1800

def raw_pages(path):
    ext = path.suffix.lower()
    if ext == ".pdf":
        from pypdf import PdfReader
        for i, p in enumerate(PdfReader(str(path)).pages, 1):
            try: yield i, (p.extract_text() or "")
            except Exception: yield i, ""
    elif ext == ".docx":
        with zipfile.ZipFile(path) as z: root = ET.fromstring(z.read("word/document.xml"))
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        yield 1, "\n".join("".join(t.text or "" for t in p.iter(ns + "t")) for p in root.iter(ns + "p"))
    elif ext in (".txt", ".md"):
        yield 1, path.read_text(encoding="utf-8", errors="ignore")

def clean_pages(pages):
    pages = [(n, unicodedata.normalize("NFKC", t)) for n, t in pages]
    # drop lines repeated on many pages (running headers/footers, page numbers, URLs)
    cnt = collections.Counter()
    for _, t in pages:
        for ln in set(re.sub(r"\d+", "#", l.strip()) for l in t.split("\n") if l.strip()):
            cnt[ln] += 1
    lim = max(3, int(0.3 * len(pages)))
    out = []
    for n, t in pages:
        keep = []
        for l in t.split("\n"):
            k = re.sub(r"\d+", "#", l.strip())
            if not k or k == "#" or (len(pages) >= 4 and cnt[k] >= lim and len(k) < 120 and not re.fullmatch(r"[\)\(#\s]*(?:مادة|المادة)[\)\(#\s]*", k)): continue
            keep.append(l.strip())
        s = "\n".join(keep)
        s = re.sub(r"(\w)-\n(\w)", r"\1\2", s)          # hyphenated line breaks
        s = re.sub(r"(?<![.!?:؟\n])\n(?!\s*(?:[\)\(]?\d+\s*مادة|\d+\s*[.)]|[-•]|مادة|المادة|Article))", " ", s)  # join soft line wraps
        s = re.sub(r"[ \t]+", " ", s)
        out.append((n, s.strip()))
    return out

ART = re.compile(r"(?:^|\n|\. )\s*(?:(?:المادة|مادة)\s*[\)\(]?\s*(\d+)\s*[\)\(]?|[\)\(]?(\d+)[\)\(]?\s*(?:مادة)|Article\s*[\[\(]?(\d+)[\]\)]?)", re.M)

def split_long(text, page, label):
    if len(text) <= MAXLEN:
        yield page, label, text; return
    parts = re.split(r"(?<=[.!?؟])\s+", text)
    cur = ""
    for s in parts:
        if len(cur) + len(s) > TARGET and cur:
            yield page, label, cur.strip(); cur = cur[-150:] + " " + s
        else: cur += " " + s
    if cur.strip(): yield page, label, cur.strip()

def make_chunks(pages):
    full, spans = "", []
    for n, t in pages:
        spans.append((len(full), n)); full += t + "\n"
    def page_at(i):
        pg = spans[0][1]
        for off, n in spans:
            if off <= i: pg = n
            else: break
        return pg
    ms = list(ART.finditer(full))
    if len(ms) >= 5:
        starts = [m.start() for m in ms] + [len(full)]
        pre = full[:starts[0]].strip()
        if len(pre) > 60: yield from split_long(pre, page_at(0), "preamble")
        for i, m in enumerate(ms):
            num = next(g for g in m.groups() if g)
            body = full[starts[i]:starts[i + 1]].strip()
            if len(body) > 40: yield from split_long(body, page_at(starts[i]), "art. " + num)
    else:
        for n, t in pages:
            paras = [x.strip() for x in re.split(r"\n{2,}|\n(?=\d+(?:\.\d+)*\s)", t) if x.strip()]
            cur = ""
            for x in paras:
                if cur and len(cur) + len(x) > TARGET:
                    yield from split_long(cur, n, None); cur = x
                else:
                    cur += ("\n" if cur else "") + x
            if cur: yield from split_long(cur, n, None)

def main():
    rebuild = "--rebuild" in sys.argv
    with psycopg.connect(DSN, autocommit=True) as c:
        if rebuild: c.execute("delete from rag.documents")
        for f in sorted(DOCS.iterdir()):
            if f.suffix.lower() not in (".pdf", ".docx", ".txt", ".md"): continue
            if c.execute("select 1 from rag.documents where file_name=%s", (f.name,)).fetchone():
                print("skip (already indexed):", f.name); continue
            meta = {}
            mf = f.with_suffix(".meta.json")
            if mf.exists(): meta = json.loads(mf.read_text(encoding="utf-8"))
            pages = clean_pages(list(raw_pages(f)))
            chars = sum(len(t) for _, t in pages)
            doc_id = c.execute("insert into rag.documents(title,file_name,doc_type,issuer,doc_date,lang) values(%s,%s,%s,%s,%s,%s) returning id",
                (meta.get("title", f.stem), f.name, meta.get("doc_type"), meta.get("issuer"), meta.get("doc_date"), meta.get("lang", "ar"))).fetchone()[0]
            n = 0
            for k, (pg, sec, txt) in enumerate(make_chunks(pages)):
                if len(txt.strip()) < 40: continue
                c.execute("insert into rag.chunks(doc_id,page,chunk_no,section,text,norm) values(%s,%s,%s,%s,%s,%s)", (doc_id, pg, k, sec, txt, norm(txt))); n += 1
            print(f"indexed {f.name}: {len(pages)} pages, {chars} chars, {n} chunks" + ("  ** LOW TEXT: scanned PDF? needs OCR **" if chars < 500 * max(1, len(pages)) * 0.2 else ""))

if __name__ == "__main__":
    main()
