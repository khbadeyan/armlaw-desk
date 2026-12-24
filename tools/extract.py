"""The text of a PDF or a DOCX, as paragraphs."""
import io, re, shutil, subprocess, unicodedata, zipfile
import xml.etree.ElementTree as ET


def docx_lines(data):
    w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    try:
        root = ET.fromstring(zipfile.ZipFile(io.BytesIO(data)).read("word/document.xml"))
    except (KeyError, zipfile.BadZipFile, ET.ParseError):
        raise ValueError("this is not a Word document")
    return [t for t in ("".join(x.text or "" for x in p.iter(w + "t")).strip() for p in root.iter(w + "p")) if t]


def pdf_lines(path):
    if not shutil.which("pdftotext"):
        return []
    out = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, timeout=60).stdout.decode("utf-8", "replace")
    lines, part = [], []
    for line in out.replace("\f", "\n\n").split("\n") + [""]:
        line = re.sub(r"\s+", " ", line).strip()
        if line and not re.match(r"(\d+(\.\d+)*[.)]|[ա-ֆ]\))\s", line):
            part.append(line)
            continue
        if part:
            lines.append(" ".join(part))
        part = [line] if line else []
    return lines


def readable(lines):
    """Official texts are Armenian. A PDF that gives few Armenian letters is a scan or has a broken font."""
    letters = [c for c in "".join(lines) if c.isalpha()]
    return len(letters) > 80 and sum("ARMENIAN" in unicodedata.name(c, "") for c in letters) > len(letters) * 0.5
