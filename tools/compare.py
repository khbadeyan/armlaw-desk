"""python3 tools/compare.py <old.md> <new.md>        modular redline in work/redline.html + work/redlines/<slug>/ + .txt"""
import difflib, json, re, shutil
from collections import Counter
from datetime import date
from pathlib import Path

from common import DISCLAIMER, ROOT, WORK, header, paragraphs, period, run, squash, status
from facts import numbers
from word import article

NOTE = re.compile(r"\(.*\b\d\d\.\d\d\.\d\d,? (?:N |ՀՕ).*\)")  # ARLIS adds these under a changed provision: (3-րդ կետը փոփ. 17.12.26 N 1834-Ն)
HEAD = re.compile(r"[IVXLC]+\.\s|ԳԼՈՒԽ|Գ Լ ՈՒ Խ|ԲԱԺԻՆ|Բ Ա Ժ Ի Ն|Հավելված|Հոդված\s+\d")
NUMBER = re.compile(r"(\d+(?:[.․]\d+)*)([.․)])(?:\s|$)")
REPEALED = re.compile(r"[\d.․)\s]*\([^()]*ուժը կորցրել է[^()]*\)")  # what ARLIS leaves of a repealed provision: 5) (կետն ուժը կորցրել է 30.06.21 ՀՕ-285-Ն)
FRAME = {"ARLIS", "Հայաստանի իրավական տեղեկատվական համակարգ", "Պաշտոնական ինկորպորացիա", "Руский"}
TOOLS_DIR = Path(__file__).resolve().parent


def marks(old, new_):
    """[("=" or "-" or "+", text)]: = and - give the old text, = and + the new one."""
    x, y = re.findall(r"\s+|\S+", old), re.findall(r"\s+|\S+", new_)
    match = difflib.SequenceMatcher(None, x, y, autojunk=False)
    if not old or not new_ or match.ratio() < 0.4:  # a text written anew is unreadable word by word
        return [m for m in (("-", old), ("+", new_)) if m[1]]
    out, gone, came = [], "", ""
    for o, p1, p2, q1, q2 in match.get_opcodes() + [("equal", 0, 0, 0, 0)]:
        a, b = "".join(x[p1:p2]), "".join(y[q1:q2])
        if o != "equal" or (a.isspace() and (gone or came)):  # a space between two changed words belongs to the change
            gone, came = gone + a, came + b
        else:
            out += [m for m in (("-", gone), ("+", came), ("=", a)) if m[1]]
            gone = came = ""
    return out


def align(a, b):
    """Pairs each old paragraph with the new one that replaced it, in order. (old, None) was removed, (None, new) added."""
    def traits(text):
        number = NUMBER.match(text)
        return Counter(re.findall(r"\w+", text.lower())), number and number[0].strip(), bool(NOTE.fullmatch(text)), bool(REPEALED.fullmatch(text))

    def like(p, q):
        if p[2] != q[2]:
            return 0
        if q[3] and p[1] and p[1] == q[1]:
            return 1
        score = 2 * sum((p[0] & q[0]).values()) / (sum(p[0].values()) + sum(q[0].values()) or 1) + (0.3 if p[1] and p[1] == q[1] else 0)
        return score if score >= 0.5 else 0
    if not a or not b or len(a) * len(b) > 250_000:  # shortcut: a block this large is shown as removed and added, pair it when an act needs it
        return [(p, None) for p in a] + [(None, q) for q in b]
    ta, tb = [traits(t) for _, t in a], [traits(t) for _, t in b]
    likes = [[like(p, q) for q in tb] for p in ta]
    best = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in reversed(range(len(a))):
        for j in reversed(range(len(b))):
            best[i][j] = max(best[i + 1][j], best[i][j + 1], likes[i][j] and likes[i][j] + best[i + 1][j + 1])
    out, i, j = [], 0, 0
    while i < len(a) and j < len(b):
        if likes[i][j] and best[i][j] == likes[i][j] + best[i + 1][j + 1]:
            out.append((a[i], b[j]))
            i, j = i + 1, j + 1
        elif best[i][j] == best[i + 1][j]:
            out.append((a[i], None))
            i += 1
        else:
            out.append((None, b[j]))
            j += 1
    return out + [(p, None) for p in a[i:]] + [(None, q) for q in b[j:]]


def places(paras):
    """{paragraph: (the heading it stands under, its own number)}"""
    found, head, point = {}, "", ""
    for key, text in paras.items():
        number, own = NUMBER.match(text), ""
        if HEAD.match(text) and len(text) < 300:
            head, point = text.replace(" | ", " "), ""
        elif number and number[2] == ")":
            own = f"{point} {number[0].strip()}".strip()
        elif number:
            own = point = number[0].strip()
        found[key] = head, own
    return found


def outside(path, paras):
    """The paragraphs of an ARLIS page that are not the act: the top of the page, and the details below the act."""
    if "arlis.am/" not in header(path).get("url", ""):
        return set()
    keys = list(paras)
    end = max((i for i, k in enumerate(keys) if paras[k] == "Տեղեկատվություն"), default=len(keys))
    return {k for i, k in enumerate(keys) if i >= end or (i < 5 and paras[k] in FRAME)}


def _js_safe(data):
    """JSON string safe to embed inside a JS file (even if text contains </script>)."""
    return json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/")


def _version_info(path):
    head, dates = header(path), period(path)
    return {
        "url": head.get("url", ""),
        "state": status(path),
        "fromDate": dates[0] if dates else "",
    }


def _install_shell(work_dir):
    """Keep the thin HTML shell and external assets in work/."""
    assets_dir = work_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(TOOLS_DIR / "redline.html", work_dir / "redline.html")
    shutil.copyfile(TOOLS_DIR / "redline.css", assets_dir / "redline.css")
    shutil.copyfile(TOOLS_DIR / "redline.js", assets_dir / "redline.js")


def _update_manifest(redlines_dir, entry):
    """Add or update this comparison in work/redlines/index.js without dropping older ones."""
    index_path = redlines_dir / "index.js"
    existing = []
    if index_path.exists():
        raw = index_path.read_text("utf-8")
        m = re.search(r"registerManifest\((\{.*\})\)\s*;?", raw, re.S)
        if m:
            try:
                existing = json.loads(m[1]).get("redlines", [])
            except json.JSONDecodeError:
                existing = []
    updated = [entry] + [r for r in existing if r.get("id") != entry["id"]]
    body = "window.ARMLAW_REDLINE.registerManifest(" + _js_safe({"redlines": updated}) + ");\n"
    index_path.write_text(body, "utf-8")


def compare(old, new_):
    before, after = paragraphs(old)[0], paragraphs(new_)[0]
    a, b, rows = list(before.items()), list(after.items()), []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, [squash(t) for _, t in a], [squash(t) for _, t in b], autojunk=False).get_opcodes():
        rows += [(p, q, False) for p, q in zip(a[i1:i2], b[j1:j2])] if op == "equal" else [(p, q, True) for p, q in align(a[i1:i2], b[j1:j2])]
    frame, stands = (outside(old, before), outside(new_, after)), (places(before), places(after))

    plain, changes, unchanged_groups, page_changes, same = [], [], [], [], []
    kinds, figures, unchanged_paras = Counter(), 0, 0
    pending_gap = None

    def flush_gap(before_card_id):
        nonlocal unchanged_paras
        if same:
            gap_id = f"g{len(unchanged_groups) + 1}"
            unchanged_groups.append({
                "id": gap_id,
                "beforeCardId": before_card_id,
                "items": list(same),
            })
            unchanged_paras += len(same)
            same.clear()

    for p, q, changed in rows:
        (key, text), side = q or p, 1 if q else 0
        if changed:
            parts = marks(p[1] if p else "", q[1] if q else "")
            numbers_ = f"old ¶{p[0] if p else '-'} → new ¶{q[0] if q else '-'}"
            plain.append(f"{numbers_}\n" + "".join({"=": t, "-": f"[-{t}-]", "+": f"[+{t}+]"}[k] for k, t in parts))
        if key in frame[side]:
            if changed:
                page_changes.append([[k, t] for k, t in parts])
            continue
        if not changed:
            same.append({"key": key, "text": text})
            continue
        note = NOTE.fullmatch(text)
        if note and not same and changes:  # it explains the change right above it
            changes[-1]["noteParts"] = [[k, t] for k, t in parts]
            continue

        n = sum(kinds.values()) + 1
        card_id = f"c{n}"
        flush_gap(card_id)

        kind = "note" if note else "removed" if not q or (p and REPEALED.fullmatch(q[1]) and not REPEALED.fullmatch(p[1])) else "reworded" if p else "added"
        figure = not note and len({frozenset(numbers(NUMBER.sub("", x[1], count=1) if x else "", words=True)) for x in (p, q)}) > 1
        kinds[kind] += 1
        figures += figure

        head, own = stands[side][key]
        if head.startswith("Հոդված"):
            art = article((before, after)[side], key)
            head, short = (head, f"Հոդված {art}") if art else ("", "")  # no article rather than a wrong one
        else:
            short = re.split(r"(?<=\.)\s", head)[0][:20]
        label = " › ".join(filter(None, (short, own)))
        snippet = next((t for k, t in parts if k != "=" and t.strip()), "").strip()[:70]

        changes.append({
            "id": card_id,
            "key": key,
            "kind": kind,
            "figure": bool(figure),
            "label": label,
            "head": head if head and head != text.replace(" | ", " ") else "",
            "ref": numbers_.replace("old ", "").replace("new ", ""),
            "snippet": snippet,
            "parts": [[k, t] for k, t in parts],
            "noteParts": None,
            "bare": bool(NUMBER.fullmatch(text)),
        })

    flush_gap(None)

    slug = f"{Path(old).stem[-24:]}-to-{Path(new_).stem[-24:]}"
    title = header(new_).get("title") or header(old).get("title") or "Redline"
    short_title = title if len(title) <= 72 else title[:69].rstrip() + "…"
    total = sum(kinds.values())
    meta = {
        "id": slug,
        "title": title,
        "generatedAt": date.today().isoformat(),
        "before": _version_info(old),
        "after": _version_info(new_),
        "counts": {
            "total": total,
            "reworded": kinds["reworded"],
            "added": kinds["added"],
            "removed": kinds["removed"],
            "note": kinds["note"],
            "figures": figures,
            "unchangedGroups": len(unchanged_groups),
            "unchangedParas": unchanged_paras,
        },
        "pageChanges": page_changes,
        "disclaimer": {"hy": DISCLAIMER[0], "en": DISCLAIMER[1]},
    }

    WORK.mkdir(exist_ok=True)
    _install_shell(WORK)

    out_dir = WORK / "redlines" / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "meta.js").write_text(
        f'window.ARMLAW_REDLINE.registerMeta({json.dumps(slug)}, {_js_safe(meta)});\n',
        "utf-8",
    )
    (out_dir / "changes.js").write_text(
        f'window.ARMLAW_REDLINE.registerChanges({json.dumps(slug)}, {_js_safe(changes)});\n',
        "utf-8",
    )
    (out_dir / "unchanged.js").write_text(
        f'window.ARMLAW_REDLINE.registerUnchanged({json.dumps(slug)}, {_js_safe(unchanged_groups)});\n',
        "utf-8",
    )

    txt_path = WORK / f"redline-{slug}.txt"
    txt_path.write_text("\n\n".join(plain) + "\n", "utf-8")

    _update_manifest(WORK / "redlines", {
        "id": slug,
        "label": f"{short_title} ({date.today().isoformat()})",
        "meta": f"redlines/{slug}/meta.js",
        "changes": f"redlines/{slug}/changes.js",
        "unchanged": f"redlines/{slug}/unchanged.js",
        "txt": txt_path.name,
        "changesCount": total,
    })

    print(
        f"{len(plain)} changed places. For the lawyer: {(WORK / 'redline.html').relative_to(ROOT)}#id={slug} "
        f"(data: {out_dir.relative_to(ROOT)}/). For you, read all of it: {txt_path.relative_to(ROOT)} ([-removed-] [+added+])"
    )


if __name__ == "__main__":
    run(compare, __doc__)
