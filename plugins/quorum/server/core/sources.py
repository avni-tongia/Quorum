"""A project's own sources: papers the researcher brings (PDFs, text, links) and papers
found while checking numbers. Each project chooses how they are kept:

- "copies": the file itself, its link if any, and its text
- "links":  only the link (or where the file sits on this computer) and its text

The text is always kept, so checks work the same either way. Everything lives in
<project>/library/: index.json, <id>.txt (pages separated by form feeds) and, for
copies, <id>-copy.<ext>. Whether a source is a real published paper is decided by looking
it up in OpenAlex, never by a model; a source that isn't found is "your file".
"""

import datetime
import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path
from typing import List, Optional

from . import citations, store

MODES = ("copies", "links")
KINDS = {".pdf": "pdf", ".txt": "text", ".md": "text", ".html": "html", ".htm": "html"}
MAX_BYTES = 50_000_000
MAX_SOURCES = 300
MIN_TEXT = 200  # fewer characters than this and a PDF is treated as scanned (no text layer)
CHUNK = 1200
DOI = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>{}]+[^\s\"<>{}.,;)\]])", re.I)
ARXIV = re.compile(r"(?:arxiv[.:]\s*|arxiv\.org/(?:abs|pdf|html)/)(\d{4}\.\d{4,5})", re.I)
PDF_JS = """function run(a) {
  ObjC.import("PDFKit");
  var d = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(a[0]));
  if (!d || d.isNil()) return "";
  var pages = [];
  for (var i = 0; i < d.pageCount; i++) { var s = d.pageAtIndex(i).string; pages.push(s && !s.isNil() ? s.js : ""); }
  var at = d.documentAttributes, get = function (k) { var v = at.objectForKey(k); return v && !v.isNil() ? ObjC.unwrap(v) : ""; };
  return JSON.stringify({pages: pages, title: String(get("Title") || ""), author: String(get("Author") || "")});
}"""


# ------------------------------------------------------------------ reading files
def pdf_text(path: Path) -> dict:
    """{pages, title, author} from a PDF, using what the computer already has: macOS's
    PDFKit, or pdftotext elsewhere. pages is None when nothing here can read PDFs."""
    if sys.platform == "darwin":
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
            f.write(PDF_JS)
        try:
            out = subprocess.run(["osascript", "-l", "JavaScript", f.name, str(path)], capture_output=True, text=True, timeout=120).stdout
            return json.loads(out) if out.strip() else {"pages": [], "title": "", "author": ""}
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
        finally:
            Path(f.name).unlink(missing_ok=True)
    if shutil.which("pdftotext"):
        try:
            out = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, timeout=120).stdout
            return {"pages": out.split("\f"), "title": "", "author": ""}
        except (OSError, subprocess.SubprocessError):
            pass
    return {"pages": None, "title": "", "author": ""}


def _plain_html(markup: str) -> str:
    from .evidence import _plain
    return _plain(markup)


def read_bytes(data: bytes, kind: str) -> dict:
    """{pages, title, author} for a file's contents."""
    if kind == "pdf" or data[:5] == b"%PDF-":
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            f.write(data)
        try:
            return pdf_text(Path(f.name))
        finally:
            Path(f.name).unlink(missing_ok=True)
    text = data.decode("utf-8", "replace")
    if kind == "html" or re.match(r"\s*<(!doctype|html)", text, re.I):
        title = re.search(r"(?is)<title[^>]*>(.*?)</title>", text)
        return {"pages": [_plain_html(text)], "title": _plain_html(title.group(1)) if title else "", "author": ""}
    return {"pages": [text], "title": "", "author": ""}


# ------------------------------------------------------------------ the index
def folder(project: str) -> Path:
    return store.project_dir(project) / "library"


def mode(project: str) -> str:
    return store.load_project(project).get("sources_mode") or "links"


def entries(project: str) -> List[dict]:
    try:
        return json.loads((folder(project) / "index.json").read_text())
    except (OSError, ValueError):
        return []


def _save(project: str, items: List[dict]) -> None:
    store._write_json(folder(project) / "index.json", items)


def get(project: str, sid: str) -> dict:
    for e in entries(project):
        if e["id"] == sid:
            return e
    raise ValueError(f"No source '{sid}' in project '{project}'. list_sources shows what is there.")


def text(project: str, sid: str) -> str:
    path = folder(project) / f"{get(project, sid)['id']}.txt"
    return path.read_text() if path.exists() else ""


def citation(e: dict) -> str:
    authors = e.get("authors") or ""
    return f'{authors} ({e.get("year") or "n.d."}). "{e.get("title") or e.get("name")}"'.strip()


def find(project: str, doi: str = "", arxiv: str = "", url: str = "", title: str = "") -> Optional[dict]:
    """The library entry for a work, matched by DOI, arXiv id, link or (closely) title."""
    words = citations._tokens(title)
    for e in entries(project):
        if (doi and e.get("doi", "").lower() == doi.lower()) or (arxiv and e.get("arxiv") == arxiv) or (url and e.get("url") == url):
            return e
        mine = citations._tokens(e.get("title", ""))
        if len(words) >= 4 and len(mine) >= 4 and len(words & mine) / len(mine) >= 0.85:
            return e
    return None


# ------------------------------------------------------------------ metadata
def _guess(pages: List[str], title: str, author: str) -> dict:
    head = "\n".join(pages[:2])
    doi, arxiv = DOI.search(head), ARXIV.search(head)
    if not title or len(title) < 8 or re.match(r"(microsoft word|untitled|\S+\.(docx?|tex|pdf)$)", title, re.I):
        lines = [x.strip() for x in (pages[0] if pages else "").splitlines() if len(x.split()) >= 4]
        title = lines[0][:200] if lines else ""
    year = re.search(r"\b(19[5-9]\d|20[0-4]\d)\b", head)
    return {"title": " ".join(title.split()), "authors": " ".join(author.split())[:200], "year": int(year.group(1)) if year else None,
            "doi": doi.group(1).rstrip(".") if doi else "", "arxiv": arxiv.group(1) if arxiv else ""}


def _openalex_doi(doi: str) -> dict:
    w = json.loads(citations._get("https://api.openalex.org/works/doi:" + urllib.parse.quote(doi)))
    names = [a["author"]["display_name"] for a in (w.get("authorships") or []) if a.get("author")]
    return {"title": w.get("display_name") or "", "year": w.get("publication_year"),
            "authors": ", ".join(names[:3]) + (" et al." if len(names) > 3 else "")}


def lookup(meta: dict) -> dict:
    """Is this a published work? By DOI first, then by title. Network trouble leaves it unverified."""
    try:
        if meta.get("doi"):
            found = _openalex_doi(meta["doi"])
            if found["title"]:
                return {**found, "verified": True, "verified_by": "OpenAlex", "verified_link": f"doi:{meta['doi']}"}
        if meta.get("title"):
            hit = citations.check(f'{meta.get("authors", "")} ({meta.get("year") or ""}). "{meta["title"]}"')
            if hit.get("verified"):
                return {"verified": True, "verified_by": hit["verified_by"], "verified_link": hit["verified_link"], "verified_as": hit["verified_as"]}
    except Exception:  # offline, or the index is down: it stays "your file" and can be looked up again
        pass
    return {"verified": False}


# ------------------------------------------------------------------ adding
def _store(project: str, meta: dict, pages: Optional[List[str]], data: Optional[bytes], ext: str, look=lookup) -> dict:
    items = entries(project)
    if len(items) >= MAX_SOURCES:
        raise ValueError(f"A project holds at most {MAX_SOURCES} sources.")
    for e in items:  # the same link or file twice is the same source
        if (meta.get("url") and e.get("url") == meta["url"]) or (meta.get("path") and e.get("path") == meta["path"]):
            return {**e, "already": True}
    n = max([int(e["id"][1:]) for e in items if e["id"][1:].isdigit()] or [0]) + 1
    sid = f"s{n}"
    lib = folder(project)
    lib.mkdir(parents=True, exist_ok=True)
    readable = pages is not None and sum(len(p) for p in pages) >= MIN_TEXT
    if pages is not None:
        (lib / f"{sid}.txt").write_text("\f".join(pages))
    keep = data is not None and (mode(project) == "copies" or not (meta.get("url") or meta.get("path")))
    if keep:
        (lib / f"{sid}-copy{ext}").write_bytes(data)
    found = look(meta)
    entry = {"id": sid, "name": meta.get("name", ""), "origin": meta.get("origin", "file"), "url": meta.get("url", ""), "path": meta.get("path", ""),
             "file": f"{sid}-copy{ext}" if keep else "", "title": found.get("title") or meta.get("title", ""),
             "authors": found.get("authors") or meta.get("authors", ""), "year": found.get("year") or meta.get("year"),
             "doi": meta.get("doi", ""), "arxiv": meta.get("arxiv", ""), "pages": len(pages or []), "chars": sum(len(p) for p in pages or []),
             "readable": readable, "verified": bool(found.get("verified")), "verified_by": found.get("verified_by", ""),
             "verified_link": found.get("verified_link", ""), "added": datetime.datetime.now().isoformat(timespec="seconds")}
    items.append(entry)
    _save(project, items)
    return entry


def add_file(project: str, path: Path, look=lookup) -> dict:
    path = Path(path).expanduser().resolve()
    ext = path.suffix.lower()
    if ext not in KINDS:
        raise ValueError(f"{path.name}: Quorum reads PDF, .txt, .md and .html files.")
    if path.stat().st_size > MAX_BYTES:
        raise ValueError(f"{path.name} is over 50 MB.")
    data = path.read_bytes()
    got = read_bytes(data, KINDS[ext])
    meta = {**_guess(got["pages"] or [], got["title"], got["author"]), "name": path.name, "path": str(path), "origin": "file"}
    return _store(project, meta, got["pages"], data, ext, look)


def add_upload(project: str, name: str, data: bytes, look=lookup) -> dict:
    """A file sent from the browser: there is no path to point back to, so in "links" mode
    only its text is kept (the original stays wherever it came from)."""
    ext = Path(name).suffix.lower()
    if ext not in KINDS:
        raise ValueError(f"{name}: Quorum reads PDF, .txt, .md and .html files.")
    if len(data) > MAX_BYTES:
        raise ValueError(f"{name} is over 50 MB.")
    got = read_bytes(data, KINDS[ext])
    meta = {**_guess(got["pages"] or [], got["title"], got["author"]), "name": Path(name).name, "origin": "upload"}
    keep = data if mode(project) == "copies" else None
    return _store(project, meta, got["pages"], keep, ext, look)


def add_url(project: str, url: str, origin: str = "link", look=lookup, fetch=None) -> dict:
    if not re.match(r"^https?://", url or ""):
        raise ValueError(f"'{url}' is not a web link.")
    data = (fetch or citations._get)(url)
    ext = ".pdf" if data[:5] == b"%PDF-" else ".html"
    got = read_bytes(data, KINDS[ext])
    meta = {**_guess(got["pages"] or [], got["title"], got["author"]), "name": urllib.parse.urlparse(url).path.rsplit("/", 1)[-1] or url,
            "url": url, "origin": origin}
    arxiv = ARXIV.search(url)
    meta["arxiv"] = meta["arxiv"] or (arxiv.group(1) if arxiv else "")
    return _store(project, meta, got["pages"], data, ext, look)


def add(project: str, items: List[str], look=lookup) -> dict:
    """Files, folders (their PDF/text files) and links. Returns what was added and what wasn't."""
    added, problems = [], []
    for item in items:
        item = str(item).strip()
        try:
            if re.match(r"^https?://", item):
                added.append(add_url(project, item, look=look))
                continue
            path = Path(item).expanduser()
            files = sorted(p for p in path.rglob("*") if p.suffix.lower() in KINDS) if path.is_dir() else [path]
            if not path.exists():
                raise ValueError(f"No file or folder at {path}.")
            for f in files:
                try:
                    added.append(add_file(project, f, look))
                except (ValueError, OSError) as e:
                    problems.append(f"{f.name}: {e}")
        except Exception as e:
            problems.append(f"{item}: {e}")
    return {"added": [summary(e) for e in added], "problems": problems, "mode": mode(project)}


def summary(e: dict) -> dict:
    status = "verified" if e["verified"] else "your file"
    if not e["readable"]:
        status += ", no readable text" if e["pages"] else ", text not readable on this computer"
    return {"id": e["id"], "citation": citation(e), "status": status, "pages": e["pages"],
            "kept": "copy" if e["file"] else ("link" if e["url"] else "location on this computer" if e["path"] else "text only"),
            "link": e["url"] or e["verified_link"], **({"already_in_library": True} if e.get("already") else {})}


def listing(project: str) -> List[dict]:
    return [summary(e) for e in entries(project)]


# ------------------------------------------------------------------ reading
def read(project: str, sid: str, query: str = "", limit: int = 6) -> dict:
    """The passages of a source that bear on `query`, with page numbers; its opening without one."""
    e = get(project, sid)
    body = text(project, sid)
    if not body.strip():
        return {**summary(e), "passages": [], "note": "No text could be read from this source by code. Open the original instead."}
    chunks = []
    for page_no, page in enumerate(body.split("\f"), start=1):
        for i in range(0, len(page), CHUNK):
            chunk = " ".join(page[i:i + CHUNK + 200].split())
            if chunk:
                chunks.append((page_no, chunk))
    if not query.strip():
        return {**summary(e), "passages": [{"page": p, "text": t} for p, t in chunks[:3]]}
    want = citations._tokens(query)
    numbers = set(re.findall(r"\d+(?:\.\d+)?", query))
    scored = sorted(((len(want & citations._tokens(t)) + 2 * sum(n in t for n in numbers), -i, p, t) for i, (p, t) in enumerate(chunks)), reverse=True)
    hits = [{"page": p, "text": t} for s, _, p, t in scored[:limit] if s > 0]
    return {**summary(e), "passages": hits, **({} if hits else {"note": "Nothing in this source matches that; try other words."})}


# ------------------------------------------------------------------ changing
def remove(project: str, sid: str) -> dict:
    e = get(project, sid)
    lib = folder(project)
    gone = [lib / f"{sid}.txt"] + ([lib / e["file"]] if e["file"] else [])
    store.trash(*[p for p in gone if p.exists()], name=f"{project}-source-{sid}")
    _save(project, [x for x in entries(project) if x["id"] != sid])
    return {"removed": sid, "title": e["title"]}


def set_mode(project: str, new: str, fetch=None) -> dict:
    """Switch how a project keeps sources. To copies: fetch what is missing; to links: move
    copies that can be found again (a link or a file on this computer) to the trash."""
    if new not in MODES:
        raise ValueError("Choose 'copies' or 'links'.")
    path = store.project_dir(project) / "project.json"
    project_data = store.load_project(project)
    project_data["sources_mode"] = new
    store._write_json(path, project_data)
    items, lib, done, kept, failed = entries(project), folder(project), 0, 0, []
    for e in items:
        if new == "copies" and not e["file"]:
            try:
                if e["path"] and Path(e["path"]).is_file():
                    data, ext = Path(e["path"]).read_bytes(), Path(e["path"]).suffix.lower()
                elif e["url"]:
                    data = (fetch or citations._get)(e["url"])
                    ext = ".pdf" if data[:5] == b"%PDF-" else ".html"
                else:
                    continue
                lib.mkdir(parents=True, exist_ok=True)
                (lib / f"{e['id']}-copy{ext}").write_bytes(data)
                e["file"], done = f"{e['id']}-copy{ext}", done + 1
            except Exception as err:
                failed.append(f"{e['id']}: {type(err).__name__}")
        elif new == "links" and e["file"]:
            if not (e["url"] or e["path"]):
                kept += 1
                continue
            if (lib / e["file"]).exists():
                store.trash(lib / e["file"], name=f"{project}-copy-{e['id']}")
            e["file"], done = "", done + 1
    _save(project, items)
    return {"mode": new, "changed": done, "kept_copies_with_no_link": kept, "could_not_fetch": failed}


def remember_found(project: str, url: str, pages: List[str], data: Optional[bytes], meta: dict) -> Optional[dict]:
    """A paper fetched while checking numbers joins the library as a link and its text."""
    if not project or find(project, url=url):
        return None
    try:
        ext = ".pdf" if data and data[:5] == b"%PDF-" else ".html"
        return _store(project, {**meta, "url": url, "origin": "found", "name": meta.get("title") or url}, pages, data, ext,
                      look=lambda m: {"verified": bool(meta.get("verified")), "verified_by": meta.get("verified_by", ""),
                                      "verified_link": meta.get("verified_link", "")})
    except (ValueError, OSError):
        return None
