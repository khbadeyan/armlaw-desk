"""python3 tools/word.py work/<file>.md        the same check as check.py, then a Word file with footnotes"""
import re, sys
from pathlib import Path

from check import armenian, report, source_lines
from common import DISCLAIMER, LABELS, MONTHS, ROOT, day, header, paragraphs, run
from wordfile import WordFile

ARMENIAN = {"earlier version": "նախկին խմբագրություն", "future version": "ապագա խմբագրություն", "draft": "նախագիծ"}
PHRASES = {"searched, nothing found": "որոնվել է, ոչինչ չի գտնվել", "not searched:": "չի որոնվել՝", "View:": "Կարծիք՝", "Open:": "Բաց հարց՝",
           **{f"({en})": f"({hy})" for en, hy in ARMENIAN.items()}}
ACT_LINE = re.compile(
    r"(?:\b\d{1,2}\s+[Ա-ևա-և]+\s+\d{4}\s*(?:թ\.|թվականի)?\s*(?:թիվ|N)\s*[\w/-]+\s*[ՆԱԼ]?|\bՍԴՈ-\d+\b)"
)
PART_NUM = re.compile(r"^(\d+(?:[.․]\d+)*)[.․]\s+\S")
POINT_NUM = re.compile(r"^(\d+(?:[.․]\d+)*|[ա-ֆ])\)\s+\S")
ANNEX_HEAD = re.compile(r"^Հավելված(?:\s+N?\s*(\d+))?\s*$")


def translated(text):
    """An Armenian document with its fixed English labels in Armenian."""
    def dated(m):
        found = day(m[2])
        return f"{m[1]}: {found[:4]} թվականի {MONTHS[int(found[5:7]) - 1][0]}ի {int(found[8:])}" if found else m[0]
    text = re.sub(r"^(Law as of|Prepared):(.*)$", dated, text, flags=re.M)
    for en, hy in PHRASES.items():
        text = text.replace(en, hy)
    for en, hy in LABELS.items():
        text = re.sub(rf"^([#\-* \t]*){en}(:|(?=[* \t]*$))", lambda m: m[1] + hy + ("՝" if m[2] else ""), text, flags=re.M | re.I)
    return text


def clean_title(raw):
    """Strips website suffixes like ' - ARLIS' while leaving the official act title intact."""
    return re.sub(r"\s*(?:[-–|]\s*ARLIS|^ARLIS\s*[-–|])\s*", "", (raw or "").strip(), flags=re.I).strip()


def format_act(act, hy):
    """Formats '29.06.2017, N 759-Ն' into formal Armenian ('2017 թ. հունիսի 29, N 759-Ն') when writing an Armenian document."""
    if not act or not hy:
        return act
    m = re.match(r"^(\d\d)\.(\d\d)\.(\d{4}),\s*(.+)$", act.strip())
    if not m:
        return act
    d, mo, y, num = int(m[1]), int(m[2]), m[3], m[4]
    if 1 <= mo <= 12:
        return f"{y} թ. {MONTHS[mo - 1][0]}ի {d}, {num}"
    return act


def find_act(paras):
    """Official date and number of an act: ARLIS's 'Հիմնական ակտ ...' first, then header paragraphs of decrees/CBA/Constitutional Court."""
    arlis = next((t[len("Հիմնական ակտ "):] for t in paras.values() if re.match(r"Հիմնական ակտ \d", t)), "")
    if arlis:
        return arlis
    for t in list(paras.values())[:20]:
        m = ACT_LINE.search(t)
        if m:
            return re.sub(r"\s+", " ", m[0]).strip()
    return ""


def article(paras, place):
    """The number of the article that a paragraph stands in, or nothing if that is not certain."""
    last, now, found = (), "", ""
    for key, text in paras.items():
        m = re.match(r"Հոդված\s+(\d+(?:[.․]\d+)*)(?=[.․]|\s*\||\s*$)", text)
        if m:
            now = m[1].replace("․", ".")
            number = tuple(map(int, now.split(".")))
            if number <= last:
                return ""  # articles for another act stand between its own
            last = number
        elif ANNEX_HEAD.match(text):
            now = ""
        if key == place:
            found = now
    return found


def pinpoint(paras, place, hy):
    """Formal pinpoint citation: article (+ part/point), annex (+ point), or standalone decision point."""
    art = article(paras, place)
    annex, cur_part, cur_point = None, "", ""
    for key, text in paras.items():
        if re.match(r"Հոդված\s+\d", text):
            annex, cur_part, cur_point = None, "", ""
        elif ANNEX_HEAD.match(text):
            m_an = ANNEX_HEAD.match(text)
            annex, cur_part, cur_point = (m_an[1] or ""), "", ""
        elif text == "Տեղեկատվություն":
            cur_part = cur_point = ""
        else:
            mp = PART_NUM.match(text)
            mpt = POINT_NUM.match(text)
            if mp:
                cur_part, cur_point = mp[1].replace("․", "."), ""
            elif mpt:
                cur_point = mpt[1].replace("․", ".")
            elif key == place:
                # Unnumbered paragraph inside an article/annex: cite only the article/annex, not an earlier sibling part/point.
                cur_part = cur_point = ""
        if key == place:
            break

    pieces = []
    if art:
        pieces.append(f"{'հոդված' if hy else 'Article'} {art}")
        if cur_part:
            pieces.append(f"{'մաս' if hy else 'part'} {cur_part}")
        if cur_point:
            pieces.append(f"{'կետ' if hy else 'point'} {cur_point}")
    elif annex is not None:
        pieces.append((f"Հավելված N {annex}" if annex else "Հավելված") if hy else (f"Annex {annex}" if annex else "Annex"))
        if cur_part:
            pieces.append(f"{'կետ' if hy else 'point'} {cur_part}")
        if cur_point:
            pieces.append(f"{'ենթակետ' if hy else 'subpoint'} {cur_point}")
    else:
        if cur_part:
            pieces.append(f"{'կետ' if hy else 'point'} {cur_part}")
        elif cur_point:
            pieces.append(f"{'կետ' if hy else 'point'} {cur_point}")
    return ", ".join(pieces)


def footnotes(text):
    """{"1": (title, date and number, pinpoint; address)}. The path and the paragraph stay in the .md."""
    hy, notes = armenian(text.partition("\n## Sources")[0]), {}
    for m in source_lines(text):
        head, paras = header(ROOT / m[2]), paragraphs(ROOT / m[2])[0]
        title = clean_title(head.get("title", ""))
        act = format_act(find_act(paras), hy)
        pin = pinpoint(paras, m[3].partition("-")[0], hy)
        mark = m[5]
        url = head.get("url", "")
        notes[m[1]] = (", ".join(filter(None, [title, act, pin, ARMENIAN[mark] if mark and hy else mark])),
                       url if url.startswith("http") else "")
    return notes


def fill(doc, text):
    kind, rows = None, []
    lines = text.split("\n") + [""]
    for line, below in zip(lines, lines[1:] + [""]):
        line = line.rstrip()
        item, row = re.match(r"\s*(?:[-*]|(\d+)\.)\s+(.*)", line), line.startswith("|")
        now = ("ol" if item[1] else "ul") if item else "table" if row else None
        if kind != now:
            if kind == "table":
                doc.table(rows, titled)
            elif kind:
                doc.items(rows, start)
            kind, rows = now, []
            start, titled = int(item[1]) if item and item[1] else None, bool(re.fullmatch(r"[|\s:-]+", below))
        head = re.match(r"(#{1,4})\s+(.*)", line)
        if item:
            rows.append(item[2])
        elif row:
            if not re.fullmatch(r"[|\s:-]+", line):
                rows.append([c.strip() for c in line.strip("|").split("|")])
        elif head:
            doc.heading(head[2], len(head[1]))
        elif line:
            doc.paragraph(line)


def word(path):
    if not report(path):
        sys.exit("No Word file until the check passes.")
    path, template = Path(path), ROOT / "template" / "firm.docx"
    text = re.sub(r"(?<!\])[ \t]+(?=\[S\d+\])", "", path.read_text("utf-8"))  # a footnote number stands right after its word
    doc = WordFile(footnotes(text), template if template.exists() else None)
    body = text.partition("\n## Sources")[0]
    fill(doc, translated(body) if armenian(body) else body)
    doc.paragraph(DISCLAIMER[0], '<w:pBdr><w:top w:val="single" w:sz="4" w:space="6" w:color="808080"/></w:pBdr><w:spacing w:before="360"/>')
    doc.paragraph(DISCLAIMER[1])
    doc.save(path.with_suffix(".docx"))
    print(f"Word file: {path.with_suffix('.docx')}, {len(doc.notes)} footnotes" + ("" if template.exists() else ". There is no template/firm.docx, so it has a plain layout"))


if __name__ == "__main__":
    run(word, __doc__)
