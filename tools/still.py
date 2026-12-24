"""python3 tools/still.py        saves again every page that an approved document quotes, and says which documents need a new look"""
import contextlib, io, re

from approve import fingerprint
from check import source_lines
from common import ROOT, TODAY, WORK, header, missing, paragraphs, period, run, squash, status
from save import save


def again(url, pages):
    """(the text of a page as it is now, why it could not be read). Each page is read once."""
    if url not in pages:
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                path = save(url)
            pages[url] = (path, "" if paragraphs(path)[0] else "it has no readable text")
        except (Exception, SystemExit) as e:  # one page that fails must not hide the others
            pages[url] = (None, f"{type(e).__name__}: {e}"[:160])
    return pages[url]


def stands(quote, place, old, new):
    """Whether the words still stand together, in as many paragraphs as before. Their numbers may have moved."""
    keys, (a, _, b) = list(old), place.partition("-")
    size = keys.index(b or a) - keys.index(a) + 1
    texts = [squash(t) for t in new.values()]
    return any(not missing(quote, "".join(texts[i:i + size])) for i in range(max(1, len(texts) - size + 1)))


def look(path, mark, as_of, pages):
    """What is no longer as it was when the document was approved."""
    if not path.is_file():
        return ["the file is gone"]
    found, quotes = [] if fingerprint(path) == mark else ["the file was changed after its approval: approve it again"], {}
    for m in source_lines(path.read_text("utf-8")):
        quotes.setdefault(m[2], []).append((m[1], m[3], m[4]))
    for file, lines in quotes.items():
        old = ROOT / file
        if not old.is_file():
            found.append(f"{file} is gone")
            continue
        url = header(old).get("url", "")
        if not url.startswith("http"):
            print(f"  not read again, it was added by hand: {file} (quoted in {path.name})")
            continue
        new, why = again(url, pages)
        if why:
            found.append(f"COULD NOT READ {url}: {why}")
            continue
        was, now = period(old), period(new)
        if was != now:
            found.append(f"{url} was \"{status(old)}\" and is now \"{status(new) or 'without a period'}\"")
        elif now and as_of < now[1] <= str(TODAY):
            found.append(f"{url} is no longer in force since {now[1]}")
        if new != old:
            before, after = paragraphs(old)[0], paragraphs(new)[0]
            found += [f"[S{n}] ¶{place} of {file}, these words are gone: «{quote[:150]}». The new text: {new.relative_to(ROOT)}"
                      for n, place, quote in lines if place.partition("-")[0] in before and not stands(quote, place, before, after)]
    return found


def still():
    approved, pages, flagged = WORK / "approved.md", {}, {}
    rows = re.findall(r"^\| (work/.+?) \| (\w{12}) \| .+ \| (\S+) \|$", approved.read_text("utf-8") if approved.exists() else "", re.M)
    for file, (mark, as_of) in {file: rest for file, *rest in rows}.items():
        found = look(ROOT / file, mark, as_of, pages)
        print(f"{'LOOK AGAIN' if found else 'ok        '} {file}" + "".join(f"\n    {x}" for x in found))
        if found:
            flagged[file] = found
    print(f"\n{len({r[0] for r in rows})} approved documents, {len(flagged)} to look at again. Pages read: {len(pages)}" + "".join(f"\n  {'FAILED' if why else 'ok    '} {url}" for url, (_, why) in pages.items()))
    return flagged


if __name__ == "__main__":
    run(still, __doc__)
