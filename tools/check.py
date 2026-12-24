"""python3 tools/check.py work/<file>.md        every quote is in its source, every number is in a quote"""
import re, sys
from pathlib import Path

from common import LABELS, MONTHS, ROOT, day, header, missing, paragraphs, period, run, squash, status
from extract import readable
from facts import numbers
from privacy import privacy_problems
from web import allowed

SOURCE_LINE = re.compile(r"^\[S(\d+)\]\s+(\S+)\s+¶(\S+)\s+«(.+)»\s*(?:\((earlier version|future version|draft)\))?\s*$")
BARE_POINT = re.compile(r"^\d+(?:[.․]\d+)*[).․]$")
SECTION_BOUND = re.compile(r"^(?:Հոդված\s+\d+(?:[.․]\d+)*|Հավելված(?:\s+N?\s*\d+)?\s*$|Տեղեկատվություն$)")
AMEND_NOTE = re.compile(r"^\(.*\b\d\d\.\d\d\.\d\d,?\s*(?:N\s*\S+|ՀՕ-\S+).*\)$")
BARE_DISCLOSED = re.compile(
    r"(?i)\b(?:Open|Բաց հարց)\s*:|only a number|bare[- ]number|not (?:yet )?in force|not incorporated|"
    r"առանց տեքստի|միայն համար|ուժի մեջ չի մտել|ուժի մեջ չմտած|ապագա խմբագր"
)

SEARCHED = ("Higher-ranking acts", "Special laws", "Implementing decrees", "Transitional rules", "Later changes", "Drafts under way", "Court rulings",
            "Expected by the second reader")


def source_lines(text):
    """The lines under ## Sources that have the right form: [1] number, [2] file, [3] paragraph, [4] words, [5] mark."""
    return filter(None, (SOURCE_LINE.match(x.strip()) for x in text.partition("\n## Sources")[2].split("\n")))


def official(url):
    try:
        return bool(allowed(url))
    except ValueError:
        return False


def searched(body):
    """The problems of the section in which a memo says where its writer looked."""
    part = re.search(r"^## Searched[ \t]*$(.*?)(?=^## |\Z)", body, re.M | re.S)
    if not part:
        return [f"a memo needs a section ## Searched with these lines: {', '.join(SEARCHED)}"]
    problems = []
    for name in SEARCHED:
        m = re.search(rf"^[-* \t]*{name}[* \t]*:[* \t]*(.*)$", part[1], re.M | re.I)
        said = m[1] if m else ""
        if not (re.match(r"searched, nothing found|not searched:\s*\w", said, re.I) or re.search(r"\[S\d+\]", said) or any(map(official, re.findall(r"https?://[^\s)]+", said)))):
            problems.append(f"## Searched, \"{name}:\" needs on the same line a [S…], an official link, \"searched, nothing found\", or \"not searched:\" with the reason")
    return problems


def armenian(body):
    """Whether a document is in Armenian. The fixed English labels and the addresses do not count."""
    labels = "|".join(sorted(LABELS, key=len, reverse=True))
    return readable([re.sub(rf"(?i)^Law as of:.*$|^Prepared:.*$|{labels}|searched, nothing found|not searched|\b(View|Open):|(earlier|future) version|https?://\S+", "", body, flags=re.M)])


def english(body):
    """The English dates and headings left in an Armenian document."""
    if not armenian(body):
        return []
    text = re.sub(r"^(Prepared|Law as of):.*$|\{calc:[^}]*\}|\]\([^)]*\)", "", body, flags=re.M)
    months = "|".join(en for _, en in MONTHS)
    dates = re.findall(rf"\b\d{{1,2}} (?:{months})\b(?: \d{{4}})?|\b(?:{months}) \d{{4}}", text)
    heads = [h for h in re.findall(r"^#{1,4}\s+(.+?)\s*$", text, re.M) if not re.search("[Ա-և]", h) and h not in LABELS]
    return ([f"English date in an Armenian document, write it as 2027 թվականի հունվարի 1: {x}" for x in dates]
            + [f"English heading in an Armenian document: {x}" for x in heads])


def law_date(text):
    """The day of the line "Law as of:", or nothing."""
    m = re.search(r"^Law as of:(.*)$", text, re.M)
    return day(m[1]) if m else ""


def bare_in_section(target, paras, keys, start_idx, end_idx):
    """Bare-number future points (such as '25)') printed by ARLIS in the same article/section as the cited paragraph."""
    if "arlis.am/" not in header(target).get("url", ""):
        return []
    lo, hi, in_article = start_idx, end_idx, False
    while lo > 0:
        if SECTION_BOUND.match(paras[keys[lo]]):
            in_article = paras[keys[lo]].startswith("Հոդված")
            break
        lo -= 1
    if SECTION_BOUND.match(paras[keys[lo]]):
        in_article = paras[keys[lo]].startswith("Հոդված")
    while hi + 1 < len(keys) and not SECTION_BOUND.match(paras[keys[hi + 1]]):
        hi += 1
    if not in_article:  # outside numbered articles (such as a large annex), stay close to the cited paragraph
        lo, hi = max(lo, start_idx - 12), min(hi, end_idx + 12)
    found = []
    for i in range(lo, hi + 1):
        txt = paras[keys[i]].strip()
        if BARE_POINT.fullmatch(txt):
            hint = paras[keys[i + 1]].strip() if i + 1 <= hi and AMEND_NOTE.match(paras[keys[i + 1]].strip()) else ""
            found.append(f"¶{keys[i]} {txt}" + (f" {hint}" if hint else ""))
    return found


def check(path, root=ROOT):
    """(problems, notes, how many quotes)"""
    body, _, tail = Path(path).read_text("utf-8").partition("\n## Sources")
    problems, notes, quotes, marks_seen, cited_files, bare_hits, used, undated, as_of = [], [], {}, set(), [], [], set(), set(), law_date(body)
    if not as_of:
        problems.append("there is no line with a date such as: Law as of: 19 December 2026")
    problems += english(body)
    if Path(path).name.startswith("memo-"):
        problems += searched(body)
    for line in (x.strip() for x in tail.split("\n")):
        if not line.startswith("[S"):
            continue
        m = SOURCE_LINE.match(line)
        if not m:
            problems.append(f"source line not in the form [S1] library/… ¶12 «words», with nothing after it but (earlier version), (future version) or (draft): {line[:90]}")
            continue
        n, file, para, quote, mark = m.groups()
        target = (root / file).resolve()
        quotes[n] = quote
        if mark:
            marks_seen.add(mark)
        if (root / "library").resolve() not in target.parents or not target.is_file():
            problems.append(f"[S{n}] there is no {file} in library/")
            continue
        cited_files.append(file)
        paras, eye = paragraphs(target)
        keys = list(paras)
        a, _, b = para.partition("-")
        if a not in paras or (b and b not in paras):
            problems.append(f"[S{n}] {file} has no ¶{para}")
            continue
        ia, ib = keys.index(a), keys.index(b or a)
        if ia > ib:
            problems.append(f"[S{n}] paragraph range ¶{para} is backwards")
            continue
        place = squash(" ".join(paras[k] for k in keys[ia:ib + 1]))
        part = missing(quote, place)
        if part:
            elsewhere = [k for k, t in paras.items() if squash(part) in squash(t)]
            problems.append(f"[S{n}] NOT IN THE TEXT of {file} ¶{para}: «{part[:90]}»" + (f" (it is in ¶{elsewhere[0]})" if elsewhere else ""))
        bare = bare_in_section(target, paras, keys, ia, ib)
        if bare:
            bare_hits.append((n, file, para, bare))
        span = period(target)
        if not status(target):
            undated.add(file)
        elif not span:
            problems.append(f"[S{n}] the status of {file} is \"{status(target)}\": it may be repealed")
        elif as_of:
            right = "future version" if as_of < span[0] else "earlier version" if span[1] and as_of >= span[1] else None
            if mark != right:
                problems.append(f"[S{n}] {file} is in force from {span[0]}{f', until {span[1]}' if span[1] else ''}. For the law as of {as_of}, the line must end with {f'({right})' if right else '», without a mark'}")
        if eye:
            notes.append(f"[S{n}] read by eye from a scan: compare it with the page of the PDF yourself")

    # Enforce client-secrecy / public-law-only boundary against anything not in the cited public files.
    problems += privacy_problems(body, cited_files, root, tail)

    # Enforce ARLIS bare-number future points (such as '25)' omitted because not yet in force).
    has_future_or_open = ("future version" in marks_seen) or bool(BARE_DISCLOSED.search(body))
    seen_bare_sections = set()
    for n, file, para, bare in bare_hits:
        sig = (file, tuple(bare))
        if sig in seen_bare_sections:
            continue
        seen_bare_sections.add(sig)
        shown = ", ".join(bare[:4]) + (f" (+{len(bare) - 4} more)" if len(bare) > 4 else "")
        point_tokens = [x.split()[1] for x in bare if len(x.split()) > 1]
        mentioned = has_future_or_open or any(tok in body for tok in point_tokens)
        if mentioned:
            notes.append(f"[S{n}] ARLIS prints bare future point(s) without text in the cited section of {file} ({shown}): confirm against the amending act")
        else:
            problems.append(f"[S{n}] ARLIS omits future text behind bare number(s) in the cited section of {file} ({shown}): save and cite the amending/future act or disclose under Open:")

    notes += [f"no period in force on the page, find out yourself whether it applies: {file}" for file in sorted(undated)]
    section = ""
    lines = [x.strip() for x in re.split(r"\n(?=\s*(?:[-*|]|\d+\.|#)\s?|Prepared:|Question:|Law as of:)|\n\s*\n", body)]
    for line, below in zip(lines, lines[1:] + [""]):
        if line.startswith("## "):
            section = line[3:]
        if re.match("Coverage|Left out|Look again", section) or not line or re.match(r"(Prepared|Question|Law as of|Practices):|\|[\s|:-]+\|$", line) or re.match(r"\|[\s|:-]+\|$", below):  # the last is a table header
            continue
        cited = re.findall(r"\[S(\d+)\]", line)
        used.update(cited)
        problems += [f"[S{n}] is cited but not listed under ## Sources" for n in cited if n not in quotes]
        if section.startswith("Searched"):
            continue
        for calc in re.findall(r"\{calc:[^}]*\}", line):
            notes.append(f"calculated, check by hand: {calc}")
        plain = re.sub(r"\{calc:[^}]*\}|\[S\d+\]|#\d+\b|\]\([^)]*\)|https?://\S+|^\s*(?:#+|\d+\.)\s", " ", line)
        have = numbers(" ; ".join(quotes.get(n, "") for n in cited), words=True)
        for value, raw in numbers(plain).items():
            if value not in have:
                problems.append(f"number or month not in the cited words: {raw.strip()} — in: {plain.strip()[:100]}")
        if not cited and not line.startswith("#") and not re.match(r"[-*\s]*\**(View|Open|Practices|Կարծիք|Բաց հարց|Ոլորտներ)", line):
            notes.append(f"no source: {plain.strip()[:110]}")
    if not quotes:
        problems.append("there is no ## Sources section with quotes")
    notes += [f"[S{n}] is listed but not used" for n in quotes if n not in used]
    return problems, notes, len(quotes)


def report(path):
    problems, notes, total = check(path)
    for p in problems:
        print(f"PROBLEM  {p}")
    for n in notes:
        print(f"note     {n}")
    print(f"\n{'FAILED' if problems else 'PASSED'}: {total} quotes, {len(problems)} problems, {len(notes)} notes."
          + ("" if problems else " The quotes and numbers are in the saved texts. Whether they mean what the text says is for a lawyer to judge."))
    return not problems


def main(path):
    sys.exit(0 if report(path) else 1)


if __name__ == "__main__":
    run(main, __doc__)
