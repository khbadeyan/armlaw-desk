"""python3 tools/save.py <url>        saves an official page, PDF or DOCX as numbered paragraphs in library/
python3 tools/save.py inbox/<file>        the same for a court ruling, PDF or DOCX, that the lawyer put in inbox/"""
import hashlib, re, sys, unicodedata
import urllib.parse as up
from pathlib import Path

from common import LIB, ROOT, TODAY, run
from extract import docx_lines, pdf_lines, readable
from page import parse
from web import allowed, get


def by_hand(file):
    """(content, name) of a file in inbox/. Nothing else on the computer is read."""
    path = Path(file).resolve()
    if (ROOT / "inbox").resolve() not in path.parents or not path.is_file():
        raise ValueError(f"{file} is not an address, and not a file in inbox/")
    data = path.read_bytes()
    if data[:5] != b"%PDF-" and data[:2] != b"PK":
        raise ValueError(f"{file} is not a PDF or DOCX")
    return data, re.sub(r"\s+", " ", unicodedata.normalize("NFC", path.stem))


def save(url):
    if re.match(r"https?://", url.strip()):
        (data, kind), source, title, added = get(url), allowed(url).split(".")[0], "", ""
        name, key = up.unquote(up.urlsplit(url).path), url.encode()
    else:
        (data, title), kind, source, added = by_hand(url), "", "rulings", f"added: by hand, from inbox/{Path(url).name}\n"
        name, key, url = title, data, "-"  # two rulings may have the same file name
    slug = re.sub(r"[^\w-]+", "-", name).strip("-")[-50:].strip("-") + "-" + hashlib.sha256(key).hexdigest()[:4]
    folder = LIB / source
    folder.mkdir(parents=True, exist_ok=True)
    links, original = [], None
    if data[:5] == b"%PDF-":
        original = folder / f"{slug}-{hashlib.sha256(data).hexdigest()[:6]}.pdf"
        original.write_bytes(data)
        lines = pdf_lines(original)
    elif data[:2] == b"PK":
        original = folder / f"{slug}-{hashlib.sha256(data).hexdigest()[:6]}.docx"
        original.write_bytes(data)
        lines = docx_lines(data)
    elif "html" in kind or data.lstrip()[:1] == b"<":
        page = parse(data, url)
        title, lines = re.sub(r"\s+", " ", page.title).strip(), [x for x in page.text() if not re.match(r"Դիտումներ\W*\d+$", x)]  # a view counter is not a change
        seen = set()
        for link, at, _ in page.links:
            if re.search(r"(?i)\.(pdf|docx?|zip|xlsx?)$|/files?/|/acts/\d+|/download", link) and link not in seen:
                seen.add(link)
                links.append(f"- {' '.join(page.text(at, at + 4))[:110]} {link}")
    else:
        sys.exit(f"Cannot read this kind of file: {kind}. Open {url} in a browser.")
    eye = original is not None and original.suffix == ".pdf" and not readable(lines)
    body = "" if eye else "\n\n".join(f"¶{i} {x}" for i, x in enumerate(lines, 1))
    versions = sorted(folder.glob(f"{slug}-v*.md"), key=lambda p: int(p.stem.rsplit("-v", 1)[1]))
    if versions:
        before = versions[-1].read_text("utf-8")
        if (original.name in before) if eye else (before.split("\n---\n", 1)[1].split("\n\n## Links")[0].strip() == body.strip()):
            print(f"Unchanged since it was saved: {versions[-1].relative_to(ROOT)}")
            return versions[-1]
    path = folder / f"{slug}-v{len(versions) + 1}.md"
    head = f"---\ntitle: {title}\nurl: {url}\nsaved: {TODAY}\nread: {'eye' if eye else 'text'}\noriginal: {original.name if original else '-'}\n{added}---\n"
    path.write_text(head + "\n" + body + ("\n\n## Links\n" + "\n".join(links[:80]) if links else "") + "\n", "utf-8")
    print(f"Saved {path.relative_to(ROOT)}: {0 if eye else len(lines)} paragraphs, {len(links)} links to files and acts")
    if versions:
        print(f"THE TEXT CHANGED since {versions[-1].relative_to(ROOT)}. Compare them.")
    if eye:
        print(f"NO READABLE TEXT (a scan or a broken font). Open {original.relative_to(ROOT)} with Read, and add each paragraph you rely on"
              f" to the .md as '¶p3.1 words exactly as printed' (page 3, first one). Quotes from it are marked 'read by eye'.")
    return path


if __name__ == "__main__":
    run(save, __doc__)
