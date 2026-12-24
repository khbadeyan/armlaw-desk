"""The numbers, dates and months in a text, whatever way they are written in Armenian or English."""
import re, unicodedata

from common import MONTHS

TIMES = [(r"հազար|thousand", 10**3), (r"միլիոն|մլն|million", 10**6), (r"միլիարդ|մլրդ|billion", 10**9)]
UNITS = {"մեկ": 1, "երկու": 2, "երեք": 3, "չորս": 4, "հինգ": 5, "վեց": 6, "յոթ": 7, "ութ": 8, "ինը": 9, "ինն": 9}
TENS = {"տասն": 10, "քսան": 20, "երեսուն": 30, "քառասուն": 40, "հիսուն": 50, "վաթսուն": 60, "յոթանասուն": 70, "ութսուն": 80, "իննսուն": 90}
WORDS = {**UNITS, **TENS, "տաս": 10, "տասը": 10, "հարյուր": 100, **{t + u: a + b for t, a in TENS.items() for u, b in UNITS.items()}}


def numbers(text, words=False):
    """{value: as written}. 5 միլիոն, 5 million, 5,000,000 and 5 000 000 are the same. Months are m1 to m12."""
    found = {}

    def date(m):
        d, mo, y = (m[3], m[2], m[1]) if len(m[1]) == 4 else (m[1], m[2], m[3])
        found.update({float(d): m[0], f"m{int(mo)}": m[0], float(y): m[0]})
        return " "
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"\b(\d{4})-(\d\d)-(\d\d)\b", date, text)
    text = re.sub(r"\b(\d\d?)[./](\d\d?)[./](\d{4})", date, text)
    for i, (hy, en) in enumerate(MONTHS, 1):
        m = re.search(rf"\d[^.;]{{0,12}}\b{hy}|\b{hy}\w*[\s,]+\d", text, re.I) or re.search(rf"\d\s+{en}\b|\b{en}\s+\d", text)
        if m:
            found[f"m{i}"] = m[0]
    for m in re.finditer(r"[1-9]\d{0,2}(?:([ ,.])\d{3})(?:\1\d{3})*(?!\d)|\d+(?:[.,]\d+)?", text):
        raw = m[0]
        value = float(re.sub(r"\D", "", raw)) if m[1] else float(raw.replace(",", "."))
        after = text[m.end():m.end() + 12]
        for word_, times in TIMES:
            if re.match(rf"\s*(?:{word_})", after, re.I):
                value, raw = value * times, raw + after.rstrip()
        found[round(value, 6)] = raw
    if words:
        for w in re.findall(r"[ա-և]+", text.lower()):
            if w in WORDS:
                found.setdefault(float(WORDS[w]), w)
    return found
