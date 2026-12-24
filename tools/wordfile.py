"""Writes a Word file with the standard library: headings, lists, tables, links and real footnotes, in the firm's template if there is one."""
import re, zipfile
from xml.sax.saxutils import escape, quoteattr

MAIN = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE = "http://schemas.openxmlformats.org/package/2006"
KIND = "application/vnd.openxmlformats-officedocument.wordprocessingml"
XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
FONT = '<w:rFonts w:ascii="Arial" w:hAnsi="Noto Sans Armenian" w:cs="Noto Sans Armenian"/>'

# What an empty document consists of, when there is no template.
EMPTY = {
    "[Content_Types].xml": f'{XML}<Types xmlns="{PACKAGE}/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                           f'<Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="{KIND}.document.main+xml"/>'
                           f'<Override PartName="/word/styles.xml" ContentType="{KIND}.styles+xml"/><Override PartName="/word/settings.xml" ContentType="{KIND}.settings+xml"/></Types>',
    "_rels/.rels": f'{XML}<Relationships xmlns="{PACKAGE}/relationships"><Relationship Id="rId1" Type="{REL}/officeDocument" Target="word/document.xml"/></Relationships>',
    "word/_rels/document.xml.rels": f'{XML}<Relationships xmlns="{PACKAGE}/relationships"><Relationship Id="rId1" Type="{REL}/styles" Target="styles.xml"/>'
                                    f'<Relationship Id="rId2" Type="{REL}/settings" Target="settings.xml"/></Relationships>',
    "word/document.xml": f'{XML}<w:document xmlns:w="{MAIN}" xmlns:r="{REL}"><w:body><w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
                         '<w:pgMar w:top="1418" w:right="1418" w:bottom="1418" w:left="1418" w:header="709" w:footer="709" w:gutter="0"/></w:sectPr></w:body></w:document>',
    "word/settings.xml": f'{XML}<w:settings xmlns:w="{MAIN}"><w:footnotePr><w:footnote w:id="-1"/><w:footnote w:id="0"/></w:footnotePr><w:compat>'
                         '<w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat></w:settings>',
    "word/styles.xml": f'{XML}<w:styles xmlns:w="{MAIN}"><w:docDefaults><w:rPrDefault><w:rPr>{FONT}<w:sz w:val="22"/></w:rPr></w:rPrDefault>'
                       '<w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="264" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
                       '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style></w:styles>',
}


def heading(level, size):
    return "paragraph", f'<w:pPr><w:keepNext/><w:spacing w:before="240" w:after="80"/><w:outlineLvl w:val="{level}"/></w:pPr><w:rPr><w:b/><w:sz w:val="{size}"/></w:rPr>'


EDGES = "".join(f'<w:{side} w:val="single" w:sz="4" w:space="0" w:color="808080"/>' for side in ("top", "left", "bottom", "right", "insideH", "insideV"))
STYLES = {  # used only if the template has no style of this name
    "heading 1": heading(0, 32), "heading 2": heading(1, 26), "heading 3": heading(2, 23), "heading 4": heading(3, 22),
    "footnote text": ("paragraph", '<w:pPr><w:spacing w:after="40" w:line="240" w:lineRule="auto"/></w:pPr><w:rPr><w:sz w:val="17"/></w:rPr>'),
    "footnote reference": ("character", '<w:rPr><w:vertAlign w:val="superscript"/></w:rPr>'),
    "Hyperlink": ("character", '<w:rPr><w:color w:val="0563C1"/><w:u w:val="single"/></w:rPr>'),
    "Table Grid": ("table", f'<w:tblPr><w:tblBorders>{EDGES}</w:tblBorders><w:tblCellMar><w:left w:w="100" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr>'),
}
INLINE = re.compile(r"\*\*(.+?)\*\*|\[([^\]]+)\]\((https?://[^)\s]+)\)|\[S(\d+)\]")
BULLETS, NUMBERS = 9001, 9002  # far above the numbers of the lists in a template


def words(text, bold=False, style=""):
    if not text:
        return ""
    look = (f'<w:rStyle w:val="{style}"/>' if style else "") + ("<w:b/>" if bold else "")
    text = escape(re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text))  # not allowed in XML
    return f'<w:r>{f"<w:rPr>{look}</w:rPr>" if look else ""}<w:t xml:space="preserve">{text}</w:t></w:r>'


class WordFile:
    def __init__(self, sources, template=None):
        """sources: {"1": (words of the footnote, its address or "")}"""
        self.sources, self.body, self.notes, self.starts = sources, [], [], []
        self.links = {"document": [], "footnotes": []}
        self.files = {name: text.encode() for name, text in EMPTY.items()}
        if template:
            with zipfile.ZipFile(template) as z:
                self.files = {name: z.read(name) for name in z.namelist()}
            if MAIN.encode() not in self.files.get("word/document.xml", b""):
                raise ValueError(f"{template} is not an ordinary Word document: open it in Word and save it as .docx")
        self.style = {name: self.find_style(name, *rest) for name, rest in STYLES.items()}

    def put(self, name, before, new):
        """Adds XML to a part, in front of the first of these tags that it has."""
        text = self.files[name].decode("utf-8-sig")
        at = next(text.index(tag) for tag in before if tag in text)
        self.files[name] = (text[:at] + new + text[at:]).encode()

    def part(self, kind, empty=""):
        """The name of a part of the document, such as its styles. Adds it if the file has none."""
        rels = self.files["word/_rels/document.xml.rels"].decode("utf-8-sig")
        for rel in re.findall(r"<Relationship\b[^>]*>", rels):
            if f'/relationships/{kind}"' in rel:
                target = re.search(r'Target="([^"]+)"', rel)[1]
                return target[1:] if target.startswith("/") else f"word/{target}"
        self.put("word/_rels/document.xml.rels", ["</Relationships>"], f'<Relationship Id="rIdArmLaw-{kind}" Type="{REL}/{kind}" Target="{kind}.xml"/>')
        self.put("[Content_Types].xml", ["</Types>"], f'<Override PartName="/word/{kind}.xml" ContentType="{KIND}.{kind}+xml"/>')
        self.files[f"word/{kind}.xml"] = empty.encode()
        return f"word/{kind}.xml"

    def find_style(self, name, kind, look):
        """The id of a style. Word translates the ids, but not the names."""
        part = self.part("styles")
        for style in re.findall(r"<w:style\b.*?</w:style>", self.files[part].decode("utf-8-sig"), re.S):
            if re.search(rf'<w:name w:val="{name}"', style, re.I):
                return re.search(r'w:styleId="([^"]+)"', style)[1]
        new = name.title().replace(" ", "")
        self.put(part, ["</w:styles>"], f'<w:style w:type="{kind}" w:styleId="{new}"><w:name w:val="{name}"/>{look}</w:style>')
        return new

    def link(self, where, url, shown, bold=False):
        self.links[where].append(url)
        return f'<w:hyperlink xmlns:r="{REL}" r:id="rIdArmLaw{len(self.links[where])}">{words(shown, bold, self.style["Hyperlink"])}</w:hyperlink>'

    def note(self, said, url):
        mark = f'<w:r><w:rPr><w:rStyle w:val="{self.style["footnote reference"]}"/></w:rPr>'
        link = self.link("footnotes", url, url) if url else ""
        n = len(self.notes) + 1
        self.notes.append(f'<w:footnote w:id="{n}"><w:p><w:pPr><w:pStyle w:val="{self.style["footnote text"]}"/></w:pPr>{mark}<w:footnoteRef/></w:r>'
                          f'{words(f" {said} ")}{link}</w:p></w:footnote>')
        return f'{mark}<w:footnoteReference w:id="{n}"/></w:r>'

    def inline(self, text, bold=False):
        out, at = "", 0
        for m in INLINE.finditer(text):
            out += words(text[at:m.start()], bold)
            at = m.end()
            out += self.inline(m[1], True) if m[1] else self.link("document", m[3], m[2].replace("**", ""), bold) if m[2] else self.note(*self.sources[m[4]])
        return out + words(text[at:], bold)

    def paragraph(self, text, look=""):
        self.body.append(f'<w:p>{f"<w:pPr>{look}</w:pPr>" if look else ""}{self.inline(text)}</w:p>')

    def heading(self, text, level):
        self.paragraph(text, f'<w:pStyle w:val="{self.style[f"heading {level}"]}"/>')

    def items(self, texts, start=None):
        """A list: with bullets, or numbered from start."""
        if start is not None:
            self.starts.append(start)
        number = BULLETS if start is None else BULLETS + len(self.starts)
        for text in texts:
            self.paragraph(text, f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{number}"/></w:numPr>')

    def table(self, rows, header):
        n = max(map(len, rows))
        out = [f'<w:tbl><w:tblPr><w:tblStyle w:val="{self.style["Table Grid"]}"/><w:tblW w:w="5000" w:type="pct"/></w:tblPr><w:tblGrid>{f"""<w:gridCol w:w="{9070 // n}"/>""" * n}</w:tblGrid>']
        for i, row in enumerate(rows):
            top = header and i == 0
            out.append(f'<w:tr>{"<w:trPr><w:tblHeader/></w:trPr>" if top else ""}' + "".join(f'<w:tc><w:tcPr><w:tcW w:w="{5000 // n}" w:type="pct"/></w:tcPr><w:p>{self.inline(cell, top)}</w:p></w:tc>'
                                                                                                for cell in row + [""] * (n - len(row))) + "</w:tr>")
        self.body.append("".join(out) + "</w:tbl><w:p/>")  # two tables with nothing between them become one

    def save(self, path):
        def level(kind, sign):
            return (f'<w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="{kind}"/><w:lvlText w:val="{sign}"/><w:lvlJc w:val="left"/>'
                    '<w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr></w:lvl></w:abstractNum>')
        lists = self.part("numbering", f'{XML}<w:numbering xmlns:w="{MAIN}"></w:numbering>')
        self.put(lists, ["<w:num ", "<w:numIdMacAtCleanup", "</w:numbering>"], f'<w:abstractNum w:abstractNumId="{BULLETS}">{level("bullet", "•")}<w:abstractNum w:abstractNumId="{NUMBERS}">{level("decimal", "%1.")}')
        self.put(lists, ["<w:numIdMacAtCleanup", "</w:numbering>"], f'<w:num w:numId="{BULLETS}"><w:abstractNumId w:val="{BULLETS}"/></w:num>' + "".join(
            f'<w:num w:numId="{BULLETS + i}"><w:abstractNumId w:val="{NUMBERS}"/><w:lvlOverride w:ilvl="0"><w:startOverride w:val="{start}"/></w:lvlOverride></w:num>' for i, start in enumerate(self.starts, 1)))
        notes = self.part("footnotes")
        lines = "".join(f'<w:footnote w:type="{kind}" w:id="{n}"><w:p><w:r><w:{tag}/></w:r></w:p></w:footnote>' for kind, n, tag in (("separator", -1, "separator"), ("continuationSeparator", 0, "continuationSeparator")))
        self.files[notes] = f'{XML}<w:footnotes xmlns:w="{MAIN}">{lines}{"".join(self.notes)}</w:footnotes>'.encode()

        def targets(where):
            return "".join(f'<Relationship Id="rIdArmLaw{i}" Type="{REL}/hyperlink" Target={quoteattr(url)} TargetMode="External"/>' for i, url in enumerate(self.links[where], 1))
        self.put("word/_rels/document.xml.rels", ["</Relationships>"], targets("document"))
        self.files[f'word/_rels/{notes.rpartition("/")[2]}.rels'] = f'{XML}<Relationships xmlns="{PACKAGE}/relationships">{targets("footnotes")}</Relationships>'.encode()
        page = self.files["word/document.xml"].decode("utf-8-sig")
        layout = re.findall(r"<w:sectPr\b.*?</w:sectPr>", page, re.S)[-1:]  # the page size, the header and the footer
        page = re.sub(r"<w:body>.*</w:body>", lambda _: "<w:body>" + "".join(self.body + layout) + "</w:body>", page, flags=re.S)
        self.files["word/document.xml"] = page.encode()
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for name, data in self.files.items():
                z.writestr(name, data)
