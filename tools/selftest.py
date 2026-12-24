"""python3 tools/selftest.py        checks the scripts themselves, without the internet"""
import contextlib, io, json, re, tempfile, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

import approve, compare, privacy, rulings, save, sources, still, word
from check import SEARCHED, check
from common import DISCLAIMER, header, inbox_lock, paragraphs, run
from extract import docx_lines
from facts import numbers
from web import allowed
from wordfile import WordFile


def living():
    """Approve documents, change the pages they quote, and see which ones still.py names."""
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        root = Path(tmp).resolve()
        (root / "work").mkdir()
        approve.ROOT = save.ROOT = still.ROOT = root
        approve.WORK = still.WORK = root / "work"
        save.LIB = root / "library"
        approve.report = lambda path: not check(path, root)[0]
        pages, asked = {}, []

        def get(url):
            asked.append(url)
            if url not in pages:
                raise OSError("the site is down")
            words, state = pages[url]
            return f"<p>Գլուխ</p><p>{words}</p><p>Կարգավիճակ</p><p>Գործում է ({state})</p>".encode(), "text/html"
        save.get = get
        words, open_, closed = "Ժամկետը տասը օր է։", "07.04.2018-մինչ օրս", "07.04.2018-01.01.2027"

        def document(name, state, mark="", quotes=1):
            url = f"https://www.arlis.am/hy/acts/{name}"
            pages[url] = (words, state)
            source = save.save(url).relative_to(root).as_posix()
            path = root / "work" / f"{name}.md"
            path.write_text("Law as of: 19 December 2026\n\nThe period is short. [S1]\n\n## Sources\n" + f"[S1] {source} ¶2 «Ժամկետը … օր է» {mark}\n" * quotes, "utf-8")
            approve.approve(path, "A. Lawyer")
            return url
        same, ended, changed, down, moved, expired, ends, edited = (document("same", open_, quotes=2), document("ended", open_), document("changed", open_), document("down", open_),
            document("moved", open_), document("expired", "07.04.2018-01.01.2020", "(earlier version)"), document("ends", closed), document("edited", open_))
        bad = root / "work" / "bad.md"
        bad.write_text("The period is 11 days.", "utf-8")
        (root / "inbox").mkdir()
        for path in (root / "inbox" / "ruling.docx", root / "other.docx"):
            ruling = WordFile({})
            ruling.paragraph("Դատարանը որոշեց")
            ruling.save(path)
        (root / "inbox" / "a.txt").write_text("Դատարանը որոշեց", "utf-8")
        saved = save.save(str(root / "inbox" / "ruling.docx"))
        assert saved.parent == root / "library" / "rulings" and header(saved)["added"] == "by hand, from inbox/ruling.docx" and paragraphs(saved)[0] == {"1": "Դատարանը որոշեց"}
        for path in (root / "other.docx", root / "inbox" / ".." / "other.docx", root / "inbox" / "a.txt", root / "inbox" / "none.pdf", "file:///etc/hosts"):
            try:
                save.save(str(path))
            except ValueError:
                continue
            raise AssertionError(path)
        for path in (bad, root / "library" / "x.md"):
            try:
                approve.approve(path, "A. Lawyer")
            except (SystemExit, ValueError):
                continue
            raise AssertionError(path)
        pages[ended], pages[changed], pages[moved] = (words, closed), ("Ժամկետը տասը ժամ է։", open_), (f"Նոր կետ</p><p>{words}", open_)
        del pages[down]
        (root / "work" / "edited.md").write_text((root / "work" / "edited.md").read_text("utf-8") + "\n", "utf-8")
        asked.clear()
        still.TODAY = "2026-12-20"
        flagged = still.still()
        assert sorted(flagged) == [f"work/{x}.md" for x in ("changed", "down", "edited", "ended")] and len(asked) == len(set(asked)) == 8, flagged
        assert "01.01.2027" in flagged["work/ended.md"][0] and "¶2" in flagged["work/changed.md"][0] and down in flagged["work/down.md"][0]
        still.TODAY = "2027-01-01"
        assert "work/ends.md" in still.still() and "work/expired.md" not in still.still()


def documents():
    """A Word file without and with a template, plus formal Armenian and English pinpoint statutory citations."""
    act = {str(i): t for i, t in enumerate(["Հոդված 1. | Ա", "Ժամկետը տասը օր է։", "Հոդված 5.1.", "Բ", "Հավելված", "Գ"], 1)}
    assert [word.article(act, k) for k in "12346"] == ["1", "1", "5.1", "5.1", ""]
    assert word.article({**act, "7": "Հոդված 2. | Դ"}, "2") == ""  # not in order: no article rather than a wrong one
    pin_act = {
        "1": "Հոդված 5. | Լիազորություններ",
        "2": "1. Կառավարությունը սահմանում է՝",
        "3": "6) որակավորման կարգը.",
        "4": "Հավելված N 1",
        "5": "25. Ծանուցումը հրապարակվում է հարթակում։",
    }
    assert word.pinpoint(pin_act, "3", hy=True) == "հոդված 5, մաս 1, կետ 6"
    assert word.pinpoint(pin_act, "3", hy=False) == "Article 5, part 1, point 6"
    assert word.pinpoint(pin_act, "5", hy=True) == "Հավելված N 1, կետ 25"
    assert word.pinpoint(pin_act, "5", hy=False) == "Annex 1, point 25"
    assert word.format_act("29.06.2017, N 759-Ն", hy=True) == "2017 թ. հունիսի 29, N 759-Ն"
    assert word.clean_title("«Գնումների մասին» օրենք - ARLIS") == "«Գնումների մասին» օրենք"
    cba_paras = {"1": "ԿԲ խորհուրդ", "2": "15 դեկտեմբերի 2026 թվականի թիվ 324 Լ", "3": "1. Սահմանել տոկոսադրույքը 7.25%։"}
    assert "324 Լ" in word.find_act(cba_paras) and word.pinpoint(cba_paras, "3", hy=True) == "կետ 1"

    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        root = word.ROOT = Path(tmp).resolve()
        word.report = lambda path: not check(path, root)[0]
        (root / "library").mkdir()
        (root / "library" / "a.md").write_text("---\ntitle: Օրենք <Ա> & Բ - ARLIS\nurl: https://www.arlis.am/hy/acts/1?a=1&b=2\nread: text\n---\n\n¶1 Հոդված 7.\n\n¶2 Ժամկետը տասը օր է։\n\n"
                                               "¶3 Կարգավիճակ\n\n¶4 Գործում է (07.04.2018-մինչ օրս)\n\n¶5 Հիմնական ակտ 29.06.2017, N 759-Ն\n", "utf-8")
        (root / "t.md").write_text("# Title [S1]\nLaw as of: 19 December 2026\n\nA **bold [S1]** & <b> [page](https://www.arlis.am/x?a=1&b=2)\n- one [S1]\n- two\n\n1. first\n2. second\n\n"
                                   "| Who | What |\n|---|---|\n| All | 10 days [S1] |\n\n## Sources\n[S1] library/a.md ¶2 «Ժամկետը տասը օր է»\n", "utf-8")

        def made():
            word.word(root / "t.md")
            data = (root / "t.docx").read_bytes()
            files = zipfile.ZipFile(io.BytesIO(data))
            parts = {n: files.read(n).decode() for n in files.namelist()}
            for text in parts.values():
                ET.fromstring(text)
            page, notes = parts["word/document.xml"], parts["word/footnotes.xml"]
            assert page.count("<w:footnoteReference ") == notes.count("<w:footnoteRef/>") == 4 and notes.count("29.06.2017, N 759-Ն, Article 7 ") == 4
            assert "- ARLIS" not in notes
            assert docx_lines(data)[-2:] == list(DISCLAIMER) and "library/" not in page + notes and "[S1]" not in page and "A bold & <b> page" in docx_lines(data)
            used = set(re.findall(r'<w:(?:pStyle|rStyle|tblStyle) w:val="([^"]+)"', page + notes))
            assert used <= set(re.findall(r'w:styleId="([^"]+)"', parts["word/styles.xml"])), used
            assert set(re.findall(r'<w:numId w:val="(\d+)"', page)) == set(re.findall(r'<w:num w:numId="(90\d+)"', parts["word/numbering.xml"])) == {"9001", "9002"}
            assert set(re.findall(r'r:id="([^"]+)"', page)) <= set(re.findall(r' Id="([^"]+)"', parts["word/_rels/document.xml.rels"]))
            return parts
        parts = made()
        hy = "Ժամկետը սահմանված է օրենքով, և պարտավորված անձինք պետք է հետևեն դրան ամեն տարի՝ առանց բացառության"
        memo = [f"# {hy}", "Law as of: 19 December 2026", "", f"{hy} [S1] (future version)", "", "- View: կարծիք", "", "## Searched"] + [f"- **{name}:** not searched: չկա" for name in SEARCHED]
        source = "\n\n## Sources\n[S1] library/a.md ¶2 «Ժամկետը տասը օր է»\n"
        (root / "memo-hy.md").write_text("\n".join(memo) + source, "utf-8")
        word.word(root / "memo-hy.md")
        hy_bytes = (root / "memo-hy.docx").read_bytes()
        lines = docx_lines(hy_bytes)[:-1]  # without the English disclaimer
        assert not re.search("[A-Za-z]", " ".join(lines)) and "Օրենսդրության դրությունը՝ 2026 թվականի դեկտեմբերի 19" in lines and "Ի՞նչ է որոնվել" in lines, lines
        hy_notes = zipfile.ZipFile(io.BytesIO(hy_bytes)).read("word/footnotes.xml").decode()
        assert "2017 թ. հունիսի 29, N 759-Ն, հոդված 7" in hy_notes, hy_notes
        for extra, wrong in (("\n## Who is affected", 1), ("\nՄինչև 1 January 2027", 4), ("\n## Duties", 0), ("\n2027 թվականի հունվարի 1", 3)):
            (root / "memo-hy.md").write_text("\n".join(memo[:4]) + extra + "\n\n" + "\n".join(memo[4:]) + source, "utf-8")
            assert len(check(root / "memo-hy.md", root)[0]) == wrong, (extra, check(root / "memo-hy.md", root)[0])
        (root / "template").mkdir()
        with zipfile.ZipFile(root / "template" / "firm.docx", "w") as z:  # a firm's file: other style ids, a header, its own text
            for name, text in parts.items():
                if name in ("word/document.xml", "word/styles.xml"):
                    text = text.replace('"Heading1"', '"Titre1"').replace("<w:sectPr>", '<w:sectPr><w:headerReference w:type="default" r:id="rIdHead"/>').replace("bold", "firm text")
                if name == "word/numbering.xml":
                    text = re.sub("900(?=[12])", "1", text)
                if name.startswith("word/_rels/"):
                    text = re.sub(r'<Relationship [^>]*hyperlink"[^>]*>', "", text).replace("</Relationships>", '<Relationship Id="rIdHead" Type="x/header" Target="header1.xml"/></Relationships>')
                z.writestr(name, text)
            z.writestr("word/header1.xml", "<firm/>")
        firm = made()
        assert "word/header1.xml" in firm and "rIdHead" in firm["word/document.xml"] and 'w:val="Titre1"' in firm["word/document.xml"] and "firm text" not in firm["word/document.xml"]
        assert len(re.findall('w:name w:val="heading 1"', firm["word/styles.xml"])) == 1


def redline():
    """The marks give back both texts, every change is on the page, and what is not the act stands apart."""
    for old, new in (("Ա Բ Գ", "Ա Դ Ե Գ"), ("", "Ա"), ("Ա", ""), ("Ա Բ Գ Դ", "Ա Ե Զ Դ"), ("3. Ա բ գ", "3. Ե զ է ը թ"), ("Ա Բ", "Ա Բ  Գ ")):
        parts = compare.marks(old, new)
        assert "".join(t for k, t in parts if k != "+") == old and "".join(t for k, t in parts if k != "-") == new, parts
    assert compare.marks("Ա Բ Գ Դ", "Ա Ե Զ Դ") == [("=", "Ա "), ("-", "Բ Գ"), ("+", "Ե Զ"), ("=", " Դ")]
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        root = compare.ROOT = Path(tmp).resolve()
        compare.WORK = root / "work"

        def page(name, state, *lines):
            lines = ["ARLIS", *lines, "Տեղեկատվություն", "Կարգավիճակ", f"Գործում է ({state})"]
            (root / f"{name}.md").write_text("---\ntitle: Ա <Բ>\nurl: https://www.arlis.am/hy/acts/1?a=1&b=2\n---\n\n" + "\n\n".join(f"¶{i} {x}" for i, x in enumerate(lines, 1)) + "\n", "utf-8")
            return root / f"{name}.md"
        compare.compare(page("old", "07.04.2018-01.01.2027", "Հոդված 1. | Ժամկետը", "1. Ժամկետը տասը օր է <b>։", "2. Սա չի փոխվել։", "3. Այս կետը հանվում է։", "Հոդված 2.", "1. Հին նախադասությունը դուրս է գալիս։"),
                        page("new", "01.01.2027-մինչ օրս", "Հոդված 1. | Ժամկետը", "1. Ժամկետը հինգ օր է <b>։", "(1-ին մասը փոփ. 17.12.26 N 1834-Ն)", "2. Սա չի փոխվել։", "3. (մասն ուժը կորցրել է 17.12.26 N 1834-Ն)", "Հոդված 2.", "Միանգամայն ուրիշ բառեր։", "2)"))

        def read_reg(path):
            raw = path.read_text("utf-8")
            m = re.search(r"register\w+\((?:[^,]+,\s*)?([\[{].*[\]}])\);\s*$", raw, re.S)
            assert m, path
            return json.loads(m[1])
        shell = (root / "work" / "redline.html").read_text("utf-8")
        assert 'href="assets/redline.css"' in shell and 'src="assets/redline.js"' in shell and 'src="redlines/index.js"' in shell
        assert "<style" not in shell and "{{" not in shell
        assert (root / "work" / "assets" / "redline.css").exists() and (root / "work" / "assets" / "redline.js").exists()
        chunk = root / "work" / "redlines" / "old-to-new"
        meta = read_reg(chunk / "meta.js")
        cards = read_reg(chunk / "changes.js")
        gaps = read_reg(chunk / "unchanged.js")
        assert [c["kind"] for c in cards] == ["reworded", "removed", "removed", "added", "added"], cards
        assert [c["bare"] for c in cards] == [False] * 4 + [True]
        assert cards[0]["figure"] and cards[0]["label"] == "Հոդված 1 › 1." and "17.12.26" in str(cards[0]["noteParts"])
        assert ["-", "տասը"] in cards[0]["parts"] and ["+", "հինգ"] in cards[0]["parts"]
        assert "Այս կետը" in str(cards[1]["parts"]) and "ուժը կորցրել է" in str(cards[1]["parts"]) and "Հոդված 2" in cards[2]["label"]
        assert meta["title"] == "Ա <Բ>" and meta["after"]["url"] == "https://www.arlis.am/hy/acts/1?a=1&b=2"
        assert meta["disclaimer"] == {"hy": DISCLAIMER[0], "en": DISCLAIMER[1]}
        assert meta["pageChanges"] and not any("2027" in str(c["parts"]) for c in cards)
        assert sum(len(g["items"]) for g in gaps) == meta["counts"]["unchangedParas"]
        assert (root / "work" / "redline-old-to-new.txt").read_text("utf-8").count("old ¶") == 7
        compare.compare(page("old2", "07.04.2018-01.01.2027", "Հոդված 1.", "1. Առաջին տարբերակ։"),
                        page("new2", "01.01.2027-մինչ օրս", "Հոդված 1.", "1. Երկրորդ տարբերակ։"))
        manifest = read_reg(root / "work" / "redlines" / "index.js")
        assert [r["id"] for r in manifest["redlines"]] == ["old2-to-new2", "old-to-new"], manifest


def safeguards():
    """Tests ARLIS bare-point check, client-secrecy guard, inbox lock, and offline Court of Cassation search."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        (root / "library" / "arlis").mkdir(parents=True)
        (root / "library" / "rulings").mkdir(parents=True)
        # 1. Exclusive inbox.lock prevents two concurrent writes.
        lock_file = root / "library" / "inbox.lock"
        with inbox_lock(lock_file):
            try:
                with inbox_lock(lock_file):
                    raise AssertionError("second lock should fail")
            except ValueError as e:
                assert "another brief run" in str(e)
        assert not lock_file.exists()

        # 2. ARLIS bare-point check: quoting an article with bare '25)' must fail unless amending/future act or Open: is present.
        (root / "library" / "arlis" / "bare.md").write_text(
            "---\nurl: https://www.arlis.am/hy/acts/999\nread: text\n---\n\n"
            "¶1 Հոդված 2. | Հասկացություններ\n\n¶2 24) պայմանագիր՝ գրավոր գործարք.\n\n¶3 25)\n\n"
            "¶4 (25-րդ կետը լրաց. 22.10.26 ՀՕ-328-Ն)\n\n¶5 Հոդված 3.\n\n¶6 Այլ նորմ։\n\n"
            "¶7 Կարգավիճակ\n\n¶8 Գործում է (07.04.2018-մինչ օրս)\n",
            "utf-8",
        )
        doc = root / "memo-bare.md"
        searched_block = "\n## Searched\n" + "\n".join(f"- {name}: searched, nothing found" for name in SEARCHED)
        doc.write_text(
            "# T\nLaw as of: 19 December 2026\n\nA contract is a written transaction. [S1]\n"
            + searched_block
            + "\n\n## Sources\n[S1] library/arlis/bare.md ¶2 «պայմանագիր՝ գրավոր գործարք»\n",
            "utf-8",
        )
        probs, _, _ = check(doc, root)
        assert any("bare number" in p for p in probs), probs

        # Disclosing under Open: turns the bare-point error into a note.
        doc.write_text(
            "# T\nLaw as of: 19 December 2026\n\nA contract is a written transaction. [S1]\n\nOpen: future point is not yet in force on ARLIS.\n"
            + searched_block
            + "\n\n## Sources\n[S1] library/arlis/bare.md ¶2 «պայմանագիր՝ գրավոր գործարք»\n",
            "utf-8",
        )
        probs2, notes2, _ = check(doc, root)
        assert not probs2 and any("bare future point" in n for n in notes2), (probs2, notes2)

        # Quoting Article 3 (which has NO bare points) passes without needing Open:.
        doc.write_text(
            "# T\nLaw as of: 19 December 2026\n\nAnother rule applies. [S1]\n"
            + searched_block
            + "\n\n## Sources\n[S1] library/arlis/bare.md ¶6 «Այլ նորմ»\n",
            "utf-8",
        )
        assert not check(doc, root)[0]

        # 3. Client-data & Advocate-secrecy guard: private data fails, public entities cited in library/ pass.
        (root / "library" / "arlis" / "pub.md").write_text(
            "---\nurl: https://www.arlis.am/hy/acts/1000\nread: text\n---\n\n"
            "¶1 «Գազպրոմ Արմենիա» ՓԲԸ-ի ներդրումային ծրագիր։\n\n¶2 Կարգավիճակ\n\n¶3 Գործում է (07.04.2018-մինչ օրս)\n",
            "utf-8",
        )
        for leak in (
            "ՀՎՀՀ 01234567",
            "ՀԾՀ 1234567890",
            "«Ալֆա Թրեյդ» ՍՊԸ",
            '"Alpha Trade" LLC',
            "Our client Petrosyan Holdings asked",
            "ceo@privatefirm.com",
            "+374 91 123456",
        ):
            assert privacy.privacy_problems(leak, ["library/arlis/pub.md"], root), leak
        assert not privacy.privacy_problems("«Գազպրոմ Արմենիա» ՓԲԸ investment plan. The client asked.", ["library/arlis/pub.md"], root)
        assert not privacy.privacy_problems(
            'Decree approves "Gazprom Armenia" CJSC («Գազպրոմ Արմենիա») [S1]',
            ["library/arlis/pub.md"],
            root,
            "[S1] library/arlis/pub.md ¶1 «Գազպրոմ Արմենիա»",
        )
        assert privacy.privacy_problems(
            'Under general law, "Alpha Trade" LLC must pay [S1]',
            ["library/arlis/bare.md"],
            root,
            "[S1] library/arlis/bare.md ¶6 «Այլ նորմ»",
        )

        # 4. Offline & mocked single-question Court of Cassation search (rulings.py).
        (root / "library" / "rulings" / "ed-001-v1.md").write_text(
            "---\ntitle: Վճռաբեկ դատարանի որոշում ԵԴ/1234/02/24\nurl: -\nread: text\nadded: by hand\n---\n\n"
            "¶1 Գնումների պայմանագրի վաղաժամկետ լուծման հիմքերը։\n",
            "utf-8",
        )
        local_hits = rulings.local_matches("գնումների պայմանագրի", root)
        assert len(local_hits) == 1 and "ed-001-v1.md" in local_hits[0][1], local_hits

        orig_get = rulings.get
        try:
            rulings.get = lambda url: (
                '<p>Քաղաքացիական պալատ · ԵԴ/5555/02/25 գնումների վեճ <a href="/files/precedent-5555.pdf">Որոշում</a></p>'.encode("utf-8"),
                "text/html",
            )
            remote_hits, had_links = rulings.remote_search("գնումների", "civil")
            assert had_links and len(remote_hits) == 1 and remote_hits[0][1].endswith("/files/precedent-5555.pdf"), remote_hits

            rulings.get = lambda url: ("<p>Արգելվում է ավտոմատ ընթերցումը (automated scraping is prohibited)</p>".encode("utf-8"), "text/html")
            try:
                rulings.remote_search("գնումների")
                raise AssertionError("should refuse when terms forbid automated access")
            except ValueError as e:
                assert "prohibit" in str(e)
        finally:
            rulings.get = orig_get


def selftest():
    def same(a, b):
        return set(numbers(a)) == set(numbers(b))
    assert same("5 միլիոն դրամ", "AMD 5,000,000") and same("5 000 000", "5 million") and same("7,25 %", "7.25%")
    assert same("2026 թվականի դեկտեմբերի 15-ին", "on 15 December 2026") and same("15.12.2026", "2026-12-15")
    assert not same("2027 թվականի օգոստոսի 1", "1 September 2027") and not numbers("It may apply.")
    assert 10.0 in numbers("տասը օրվա ընթացքում", words=True) and {50.0, 25.0, 12.0} <= set(numbers("հիսուն, քսանհինգ, տասներկու", words=True))
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        (root / "library").mkdir()
        (root / "library" / "a.md").write_text("---\nread: text\n---\n\n¶1 Սահմանել «տոկոսադրույքը»՝ 7,25 %։\n\n¶2 Ժամկետը տասը օր է։\n", "utf-8")

        def problems(body, source="[S1] library/a.md ¶1 «Սահմանել տոկոսադրույքը՝ 7,25 %»", as_of="Law as of: 19 December 2026"):
            (root / "t.md").write_text(f"# T\n{as_of}\n\n{body}\n\n## Sources\n{source}\n", "utf-8")
            return check(root / "t.md", root)[0]
        assert not problems("The rate is 7.25%. [S1]") and not problems("# Brief\nPrepared: 19 December 2026\n\nThe rate is 7.25%. [S1]")
        assert not problems("The rate is 7.25%. [S1]\n\n## Look again\n- memo.md: closed on 1 May 2026")
        assert problems("The rate is 7.5%. [S1]") and problems("The rate is 7.25%.") and problems("The rate is 7.25%. [S1] [S2]")
        assert problems("The rate is 7.25%. [S1]", "[S1] library/a.md ¶1 «Սահմանել 7,5 %»")
        assert problems("The rate is 7.25%. [S1]", "[S1] library/a.md ¶2 «Սահմանել տոկոսադրույքը՝ 7,25 %»")
        assert problems("The rate is 7.25%. [S1]", "[S1] ../a.md ¶1 «7,25 %»")
        assert not problems("| In 2017 | Now |\n|---|---|\n| The rate | 7.25% [S1] |") and problems("| Act |\n|---|\n| The rate is 7.5% [S1] |")
        assert not problems("The period is 10 days. [S1]", "[S1] library/a.md ¶2 «Ժամկետը տասը օր է»")

        def dated(state, mark="", as_of="19 December 2026"):
            lines = ["Ժամկետը տասը օր է։"] + (["Կարգավիճակ", state, "Սկզբնաղբյուր"] if state else [])
            (root / "library" / "b.md").write_text("---\nurl: https://www.arlis.am/hy/acts/1\nread: text\n---\n\n" + "\n\n".join(f"¶{i} {x}" for i, x in enumerate(lines, 1)) + "\n", "utf-8")
            return problems("The period is 10 days. [S1]", f"[S1] library/b.md ¶1 «Ժամկետը տասը օր է» {mark}", f"Law as of: {as_of}")
        now, old, next_ = "Գործում է (07.04.2018-մինչ օրս)", "Գործում է (07.04.2018-19.12.2026)", "Գործում է (01.01.2027-մինչ օրս)"
        assert not dated(now) and dated(old) and dated(next_)
        assert not dated(old, as_of="18.12.2026") and not dated(next_, as_of="2027 թվականի հունվարի 1")  # the end is not included, the start is
        assert not dated(old, "(earlier version)") and not dated(next_, "(future version)") and not dated("", "(draft)") and not dated("")
        assert dated(now, "(earlier version)") and dated(old, "(future version)") and dated(now, "(draft)") and dated(now, "(old)")
        assert dated("Ուժը կորցրել է") and dated(now, as_of="soon") and dated(now, as_of="31 February 2026") and problems("The rate is 7.25%. [S1]", as_of="")

        def memo(lines, source="[S1] library/a.md ¶1 «Սահմանել տոկոսադրույքը՝ 7,25 %»"):
            (root / "memo-t.md").write_text("Law as of: 19 December 2026\n\nThe rate is 7.25%. [S1]\n\n" + "\n".join(lines) + f"\n\n## Sources\n{source}\n", "utf-8")
            return check(root / "memo-t.md", root)[0]
        lines = ["## Searched"] + [f"- {name}: searched, nothing found" for name in SEARCHED]
        assert not memo(lines) and len(memo([])) == 1 and len(memo(lines[:-1])) == 1 and len(memo(["## Searched"])) == 8
        for said, right in (("N 5 of 2019 [S1]", True), ("**[ARLIS](https://www.arlis.am/hy/acts/1)**", True), ("not searched: the site was down", True),
                            ("", False), ("not searched:", False), ("nothing", False), ("https://example.com/a", False), ("[S2]", False)):
            assert bool(memo(lines[:1] + [f"- **{SEARCHED[0]}:** {said}"] + lines[2:])) != right, said
    living()
    documents()
    redline()
    safeguards()
    egov = '<h1>Դեկտեմբեր 2026</h1><p>17 Դեկտեմբերի 2026, 1820 - Ն <a href="/item/1">Ա</a></p><p>17 Դեկտեմբերի 2026, 1821 - Ա <a href="/item/2">Բ</a></p>'
    sources.get = lambda url, ajax=False: (egov.encode(), "text/html")
    rows = sources.listing("egov", "https://www.e-gov.am/", r"/item/\d+")
    assert ["1820" in rows[0][1], "1821" in rows[1][1], "1821" in rows[0][1]] == [True, True, False], rows
    assert allowed("https://psrc.am/x") == "psrc.am" and allowed("https://www.src.am/x") == "src.am" and allowed("https://www.cassationcourt.am/hy") == "cassationcourt.am"
    for bad in ("https://example.com/a", "file:///etc/passwd", "https://notarlis.am/"):
        try:
            allowed(bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    print("selftest passed")


if __name__ == "__main__":
    run(selftest, __doc__)
