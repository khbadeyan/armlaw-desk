"""python3 tools/new.py        what is new on the watched sites and not yet in a brief"""
import datetime as dt, json
import urllib.error, urllib.parse as up
from concurrent.futures import ThreadPoolExecutor

from common import LIB, ROOT, TODAY, load, run, store, waiting, when
from sources import NOT_WATCHED, SOURCES, listing

LIST = LIB / "waiting.txt"


def read_source(name, items):
    """([(address, text, is new)], [problem]) of one source."""
    _, urls, pattern = SOURCES[name]
    first = not any(x["source"] == name for x in items.values())  # the first run starts with the last 7 days
    week, last = str(TODAY - dt.timedelta(days=7)), TODAY.replace(day=1) - dt.timedelta(days=1)
    window = json.dumps({"number": "-Ն", "enactment_date": json.dumps({"start": str(TODAY - dt.timedelta(days=30)), "end": ""})}, ensure_ascii=False)
    got, problems = {}, []
    for template in urls:
        page = 1
        while True:
            url = (template.replace("{page}", str(page)).replace("{arlis}", up.quote(window)).replace("{y}", str(TODAY.year))
                   .replace("{m}", f"{TODAY.month:02}").replace("{ly}", str(last.year)).replace("{lm}", f"{last.month:02}"))
            try:
                found = listing(name, url, pattern)
            except Exception as e:
                if page > 1 and isinstance(e, urllib.error.HTTPError) and e.code in (400, 404):
                    break  # after the last page
                problems.append(f"{type(e).__name__}: {e}"[:160])
                break
            if not found and page == 1 and not (name == "egov" and TODAY.day < 8):
                problems.append("no documents on the first page: the site may have changed")
            unseen = [x for x in found if x[0] not in items and x[0] not in got]
            for link, text in unseen:
                got[link] = (text, not first or (when(text) or week) >= week)
            # These two are not strictly newest first, so all their pages are read.
            whole = name in ("arlis", "egov") and unseen + [x for x in found if x[0] in items]
            if "{page}" not in template or not (whole or (unseen and len(unseen) == len(found) and all(got[x[0]][1] for x in unseen))):
                break
            if page == 60:
                problems.append("more than 60 pages: the rest was not read")
                break
            page += 1
    return [(link, *x) for link, x in got.items()], problems


def new():
    box = load()
    items, this_run = box["items"], {"at": dt.datetime.now().isoformat(timespec="minutes"), "failed": {}}
    print(f"ArmLawDesk {this_run['at']}\n\nCOVERAGE", flush=True)
    with ThreadPoolExecutor() as pool:  # each source has its own site, so each site still gets one request at a time
        results = list(pool.map(lambda name: read_source(name, items), SOURCES))
    for name, (fresh, problems) in zip(SOURCES, results):
        for link, text, is_new in fresh:
            items.setdefault(link, {"n": len(items) + 1, "source": name, "text": text, "found": str(TODAY), "done": None if is_new else "before the first run"})
        if problems:
            this_run["failed"][name] = "; ".join(problems)
        print(f"  {'FAILED' if problems else 'ok':6} {name:9} {SOURCES[name][0]}: {sum(n for *_, n in fresh)} new" + (f" | {this_run['failed'][name]}" if problems else ""))
    box["runs"] = box["runs"][-60:] + [this_run]
    store(box)
    print(f"  NOT WATCHED: {NOT_WATCHED}")
    lines = [f"#{x['n']} [{x['source']}] {x['text']}\n    {url}" for url, x in waiting(box)]
    LIST.write_text("\n".join(lines) + "\n", "utf-8")  # a file, because a long output is cut without a word
    print(f"\nWAITING FOR A BRIEF: {len(lines)} items, in {LIST.relative_to(ROOT)}. Read the whole file, in parts if it is long.")


if __name__ == "__main__":
    run(new, __doc__)
