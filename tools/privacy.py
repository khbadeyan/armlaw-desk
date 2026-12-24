"""python3 tools/privacy.py <file>        blocks client names, ՀՎՀՀ TINs, SSNs, passports, emails and phones not from cited public texts"""
import re, sys
from pathlib import Path

from common import ROOT, paragraphs, run, squash
from web import DOMAINS

TIN_RE = re.compile(r"(?i)\b(?:ՀՎՀՀ|HVHH|TIN|tax\s*id)\b[\s:№#-]*(\d{8})\b")
PSN_RE = re.compile(r"(?i)\b(?:ՀԾՀ|PSN|SSN|սոցիալական\s*քարտ)\b[\s:№#-]*(\d{10})\b")
PASS_RE = re.compile(r"(?i)\b(?:անձնագիր|նույնականացման\s*քարտ|passport|id\s*card)\b[\s:№#-]*([A-ZԱ-Ֆ]{2}\d{7}|\d{9})\b")
HY_CO_RE = re.compile(r"«([^»\n]{2,70})»\s*(ՍՊԸ|ՓԲԸ|ԲԲԸ|ԱՁ|ԼԼՍ)\b")
EN_CO_RE = re.compile(r'"([^"\n]{2,70})"\s*(LLC|CJSC|OJSC|Inc\.?|Ltd\.?)\b')
PUBLIC_ENTITY_HINT = re.compile(
    r"(?i)(?:«[^»]{2,80}»|\b(?:ՍՊԸ|ՓԲԸ|ԲԲԸ|ՓԲ|ԲԲ|INC|LLC|CJSC|OJSC)\b|"
    r"փակ\s+բաժնետիրական|բաց\s+բաժնետիրական|սահմանափակ\s+պատասխանատվությամբ)"
)
CLIENT_RE = re.compile(
    r"(?i)(?:\b(?:our\s+client|client\s*:|for\s+client)\s+|(?:մեր\s+հաճախորդ(?:ը|ի|ին)?|վստահորդ(?:ը|ի|ին)?)\s*[՝:—-]\s*)([«\"A-ZԱ-Ֆ][^\n,.;()]{2,55})"
)
EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+))\b")
PHONE_RE = re.compile(
    r"(?:\+374[\s()-]*\d{2}|(?<!\d)0(?:10|11|12|33|41|43|44|55|77|91|93|94|95|96|97|98|99)\)?)"
    r"[\s-]*(?:\d{3}[\s-]*\d{3}|\d{2}[\s-]*\d{2}[\s-]*\d{2})(?!\d)"
)
GENERIC_CLIENTS = {"the client", "a client", "clients", "հաճախորդը", "հաճախորդի", "հաճախորդին", "վստահորդը"}
SRC_PARSE_RE = re.compile(r"^\[S(\d+)\]\s+(\S+)\s+¶(\S+)")


def _official_host(host):
    host = host.lower().strip(".")
    return any(host == d or host.endswith("." + d) for d in DOMAINS)


def privacy_problems(body, cited_files=(), root=ROOT, source_tail=""):
    """Client/private identifiers in body that do not come from any cited official file in library/."""
    public_chunks = []
    file_paras = {}
    for rel in set(cited_files):
        target = (Path(root) / rel).resolve()
        if target.is_file() and (Path(root) / "library").resolve() in target.parents:
            paras, _ = paragraphs(target)
            file_paras[rel] = paras
            public_chunks.extend(paras.values())
            public_chunks.append(target.read_text("utf-8").partition("\n---\n")[0])
    public = squash(" ".join(public_chunks))

    # Map each [S<n>] to the exact cited official paragraph text so we can distinguish an English translation
    # of a public decree's named entity from a private client entity slipped onto a general-law sentence.
    para_by_s = {}
    for raw in (source_tail or "").splitlines():
        ms = SRC_PARSE_RE.match(raw.strip())
        if not ms:
            continue
        sn, rel, place = ms.groups()
        paras = file_paras.get(rel)
        if not paras:
            continue
        keys = list(paras)
        a, _, b = place.partition("-")
        if a in paras and (not b or b in paras):
            ia, ib = keys.index(a), keys.index(b or a)
            if ia <= ib:
                para_by_s[sn] = " ".join(paras[k] for k in keys[ia:ib + 1])

    def in_public(snippet):
        s = squash(snippet)
        return bool(s) and s in public

    clean = re.sub(r"https?://\S+", " ", body)
    problems = []

    for label, rx in (("8-digit ՀՎՀՀ / TIN", TIN_RE), ("10-digit ՀԾՀ / SSN", PSN_RE), ("passport / ID number", PASS_RE)):
        for m in rx.finditer(clean):
            if not in_public(m[1]):
                problems.append(f"client/private data (Rule 5 — {label}): {m[0].strip()} — replace with a generic role")

    for m in HY_CO_RE.finditer(clean):
        if not in_public(m[1]) and not in_public(m[0]):
            problems.append(f"named company not in cited official sources (Rule 5): {m[0].strip()} — write a generic entity type such as «ընկերությունը»")

    for line in clean.splitlines():
        line_s = re.findall(r"\[S(\d+)\]", line)
        line_hy_in_pub = any(in_public(hy) for hy in re.findall(r"[«`]([Ա-ևա-և\s-]{4,80})[»`]", line))
        line_pub_entity = line_hy_in_pub or any(PUBLIC_ENTITY_HINT.search(para_by_s.get(sn, "")) for sn in line_s)
        for m in EN_CO_RE.finditer(line):
            if not in_public(m[1]) and not in_public(m[0]) and not (line_s and line_pub_entity):
                problems.append(f"named company not in cited official sources (Rule 5): {m[0].strip()} — write a generic entity type such as \"the company\"")

    for m in CLIENT_RE.finditer(clean):
        who = m[1].strip().strip("«»\"'")
        if who.lower() not in GENERIC_CLIENTS and not who.lower().startswith(("is ", "was ", "may ", "must ", "can ", "who ", "that ")):
            if not in_public(who):
                problems.append(f"named client reference (Rule 5): {m[0].strip()[:80]} — write \"the client\" only")

    for m in EMAIL_RE.finditer(clean):
        full, host = m[1], m[2]
        if not _official_host(host) and not in_public(full):
            problems.append(f"private email address (Rule 5): {full} — remove client/contact details")

    for m in PHONE_RE.finditer(clean):
        if not in_public(m[0]):
            problems.append(f"phone number not in cited official sources (Rule 5): {m[0].strip()} — remove contact details")

    return problems


def main(path):
    target = Path(path)
    text = target.read_text("utf-8")
    body, _, tail = text.partition("\n## Sources")
    cited = re.findall(r"^\[S\d+\]\s+(\S+)", tail, re.M)
    found = privacy_problems(body, cited, source_tail=tail)
    for p in found:
        print(f"PROBLEM  {p}")
    print(f"{'FAILED' if found else 'PASSED'}: {len(found)} privacy problems in {path}.")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    run(main, __doc__)
