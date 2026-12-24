"""What the other scripts share: the folders, dates, saved texts, the inbox and the disclaimer."""
import contextlib, json, os, re, sys, time, unicodedata
import datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB, WORK, INBOX = ROOT / "library", ROOT / "work", ROOT / "library" / "inbox.json"
LOCK = ROOT / "library" / "inbox.lock"
TODAY = dt.date.today()
DISCLAIMER = ("Սույն ամփոփումն ու տեքստային համեմատությունը կրում են բացառապես տեղեկատվական բնույթ և չեն հանդիսանում իրավաբանական խորհրդատվություն։ Պարտադիր ստուգեք պաշտոնական հրապարակումը։",
              "This summary and redline comparison are provided for informational purposes only and do not constitute legal advice. Always verify against the official published source.")
MONTHS = [("հունվար", "January"), ("փետրվար", "February"), ("մարտ", "March"), ("ապրիլ", "April"), ("մայիս", "May"), ("հունիս", "June"),
          ("հուլիս", "July"), ("օգոստոս", "August"), ("սեպտեմբեր", "September"), ("հոկտեմբեր", "October"), ("նոյեմբեր", "November"), ("դեկտեմբեր", "December")]


# The labels that the scripts look for stay in English in the .md. In an Armenian document word.py puts these in their place.
LABELS = {"Law as of": "Օրենսդրության դրությունը", "Prepared": "Պատրաստվել է", "Question": "Հարց", "Brief": "Ամփոփում", "Look again": "Նորից նայել",
          "Act now": "Պահանջում է քայլեր", "Worth knowing": "Արժե իմանալ", "Left out": "Դուրս է թողնվել", "Coverage": "Ստուգված կայքերը", "Duties": "Պարտականություններ",
          "Practices": "Ոլորտներ", "Searched": "Ի՞նչ է որոնվել", "Higher-ranking acts": "Ավելի բարձր իրավաբանական ուժ ունեցող ակտեր", "Special laws": "Հատուկ օրենքներ",
          "Implementing decrees": "Կիրարկող որոշումներ", "Transitional rules": "Անցումային դրույթներ", "Later changes": "Հետագա փոփոխություններ",
          "Drafts under way": "Քննարկվող նախագծեր", "Court rulings": "Դատական ակտեր", "Expected by the second reader": "Երկրորդ ընթերցողի ակնկալած ակտերը"}


def run(command, usage):
    """Runs a script with the words typed after its name. Errors are one line, not a traceback."""
    try:
        command(*sys.argv[1:])
    except TypeError as e:
        sys.exit(f"{usage}\n({e})")
    except (OSError, ValueError) as e:
        sys.exit(f"FAILED: {type(e).__name__}: {e}")


def when(text):
    """The first date in a line, as YYYY-MM-DD, or nothing."""
    m = re.search(r"\b(\d{4})-(\d\d)-(\d\d)", text)
    if m:
        return m[0]
    m = re.search(r"\b(\d\d)[./](\d\d)[./](\d{4})", text)
    if m:
        return f"{m[3]}-{m[2]}-{m[1]}"
    for i, (month, _) in enumerate(MONTHS, 1):
        m = re.search(rf"\b(\d{{1,2}})\s+{month}\w*\s+(\d{{4}})", text, re.I)
        if m:
            return f"{m[2]}-{i:02}-{int(m[1]):02}"
    return ""


def day(text):
    """The date on a line that a person typed, as YYYY-MM-DD, or nothing. Not for lists of acts: there a title may hold a date too."""
    found = when(text)
    for i, (hy, en) in enumerate(MONTHS, 1):
        m = re.search(rf"\b(\d{{1,2}})\s+{en}\s+(\d{{4}})", text, re.I)
        if m:
            found = f"{m[2]}-{i:02}-{int(m[1]):02}"
        m = re.search(rf"\b(\d{{4}})\s*(?:թ\.|թվականի)\s*{hy}\w*\s+(\d{{1,2}})", text, re.I)
        if m:
            found = f"{m[1]}-{i:02}-{int(m[2]):02}"
    try:
        return str(dt.date.fromisoformat(found))
    except ValueError:
        return ""


def squash(text):
    """Letters, digits and commas count. Spaces, quotation marks, hyphens and the two forms of ԵՎ do not."""
    text = unicodedata.normalize("NFKC", text).lower().replace("և", "եւ")
    return re.sub(r"[\s\xad«»“”„\"'‘’‐‑‒–—―-]+", "", text)


def paragraphs(path):
    """({number: text}, read by eye)"""
    head, _, body = Path(path).read_text("utf-8").partition("\n---\n")
    return dict(re.findall(r"^¶(\S+) (.*)$", body.split("\n## Links")[0], re.M)), "\nread: eye" in head


def missing(quote, text):
    """The first part of a quote, as cut by …, that a squashed text does not have in this order, or nothing."""
    at = 0
    for part in re.split(r"…|\.\.\.", quote):
        at = text.find(squash(part), at)
        if at < 0:
            return part.strip()
    return ""


def header(path):
    """The lines above a saved text: title, url, saved, read, original."""
    return dict(re.findall(r"^(\w+): (.*)$", Path(path).read_text("utf-8").partition("\n---\n")[0], re.M))


def status(path):
    """What ARLIS prints as the status of an act, such as Գործում է (07.04.2018-01.01.2027), or nothing on other pages."""
    if not re.match(r"https?://(www\.)?arlis\.am/", header(path).get("url", "")):
        return ""
    texts = list(paragraphs(path)[0].values())
    return next((b for a, b in reversed(list(zip(texts, texts[1:]))) if a == "Կարգավիճակ"), "")  # it stands below the act


def period(path):
    """(first day in force, first day no longer in force or ""), or nothing if the status does not say "in force"."""
    m = re.fullmatch(r"Գործում է \((\d\d\.\d\d\.\d{4})\s*[-–]\s*(\d\d\.\d\d\.\d{4}|մինչ օրս)\)", status(path))
    return (when(m[1]), when(m[2])) if m else None


@contextlib.contextmanager
def inbox_lock(lock_path=None):
    """Cross-platform exclusive lock so two simultaneous runs cannot clobber inbox.json."""
    target = Path(lock_path or (INBOX.parent / "inbox.lock"))
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and time.time() - target.stat().st_mtime > 600:
        try:
            target.unlink()
        except OSError:
            pass
    try:
        fd = os.open(str(target), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, f"{os.getpid()}\n".encode())
        os.close(fd)
    except FileExistsError:
        raise ValueError("another brief run is updating library/inbox.json right now — wait a minute and try again")
    try:
        yield
    finally:
        try:
            target.unlink()
        except OSError:
            pass


def load():
    return json.loads(INBOX.read_text("utf-8")) if INBOX.exists() else {"runs": [], "items": {}}


def store(box):
    with inbox_lock():
        LIB.mkdir(parents=True, exist_ok=True)
        tmp = INBOX.with_name(f"inbox.json.tmp.{os.getpid()}")
        tmp.write_text(json.dumps(box, ensure_ascii=False, indent=1), "utf-8")
        os.replace(str(tmp), str(INBOX))


def waiting(box):
    return [(url, x) for url, x in box["items"].items() if not x["done"]]
