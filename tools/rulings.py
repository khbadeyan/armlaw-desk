"""python3 tools/rulings.py "<query>" [civil|criminal|admin|anticorruption]
Single-question Court of Cassation and saved-rulings lookup (follows robots.txt and site terms; no bulk download)."""
import re
import urllib.parse as up
from pathlib import Path

from common import LIB, ROOT, header, paragraphs, run
from page import parse
from web import get

CHAMBERS = {
    "civil": "Քաղաքացիական",
    "criminal": "Քրեական",
    "admin": "Վարչական",
    "anticorruption": "Հակակոռուպցիոն",
}
FORBID_RE = re.compile(
    r"(?i)automated\s+(?:access|scraping|queries)\s+(?:is\s+|are\s+)?(?:prohibited|forbidden)|"
    r"no\s+scraping|արգելվում\s+է\s+ավտոմատ"
)
DOC_LINK_RE = re.compile(r"(?i)\.(?:pdf|docx?)$|/(?:precedent|decision|ruling|case|act|file|download)s?/|sdv-?\d+")
CASE_NO_RE = re.compile(r"\b(?:ԵԴ|ՎԴ|ԱՎԴ|ԿԴ|ՍԴՈ|ԱՐԴ|ՇԴ|ԼԴ|ՏԴ)[-/]\S+")


def _tokens(query):
    words = [w.lower() for w in re.findall(r"[\wԱ-և.-]{2,}", query)]
    return [w for w in words if len(w) >= 2]


def local_matches(query, root=ROOT):
    """Rulings already saved in library/rulings/ or library/concourt/ matching the query."""
    tokens = _tokens(query)
    if not tokens:
        return []
    lib = Path(root) / "library"
    hits = []
    for folder in (lib / "rulings", lib / "concourt"):
        if not folder.is_dir():
            continue
        for md in sorted(folder.glob("*-v*.md")):
            head = header(md)
            paras, _ = paragraphs(md)
            hay = (head.get("title", "") + " " + " ".join(paras.values())).lower()
            matched = sum(1 for t in tokens if t in hay)
            if matched == len(tokens) or (len(tokens) > 2 and matched >= len(tokens) - 1):
                snippet = next((p for p in paras.values() if any(t in p.lower() for t in tokens)), head.get("title", ""))
                hits.append((matched, md.relative_to(root).as_posix(), head.get("url", "-"), snippet[:180]))
    hits.sort(key=lambda x: (-x[0], x[1]))
    return hits[:10]


def remote_search(query, chamber=None):
    """One bounded query against cassationcourt.am (respects robots.txt via web.get; checks terms; max 10 items)."""
    if chamber and chamber not in CHAMBERS:
        raise ValueError(f"unknown chamber '{chamber}'; choose one of: {', '.join(CHAMBERS)}")
    params = {"q": query.strip()}
    if chamber:
        params["chamber"] = CHAMBERS[chamber]
    url = f"https://www.cassationcourt.am/hy/precedents?{up.urlencode(params)}"
    raw, _ = get(url)  # enforces official-domain allowlist, 2s rate limit, and robots.txt
    html_text = raw.decode("utf-8", "replace")
    page = parse(html_text, url)
    full_text = " ".join(page.text())
    if FORBID_RE.search(full_text):
        raise ValueError("cassationcourt.am page terms prohibit automated reading — ask the lawyer for PDF/DOCX rulings in inbox/")

    tokens = _tokens(query)
    chamber_hy = CHAMBERS.get(chamber or "", "").lower()
    seen, candidates = set(), []
    places = [(link.split("#")[0], at, end) for link, at, end in page.links if link.startswith("http")]
    for i, (link, at, end) in enumerate(places):
        if link in seen:
            continue
        next_at = places[i + 1][1] if i + 1 < len(places) else min(len(page.out), (end or at) + 12)
        context = " · ".join(page.text(max(0, at - 4), next_at))[:320]
        is_doc = bool(DOC_LINK_RE.search(up.unquote(link)) or CASE_NO_RE.search(context))
        if not is_doc:
            continue
        seen.add(link)
        hay = (context + " " + up.unquote(link)).lower()
        if chamber_hy and chamber_hy not in hay and len(places) > 5:
            continue
        score = sum(2 for t in tokens if t in hay) + (1 if CASE_NO_RE.search(context) else 0)
        if not tokens or score > 0:
            candidates.append((score, link, context))

    candidates.sort(key=lambda x: -x[0])
    return candidates[:10], bool(places)


def search_rulings(query, chamber=None):
    query = (query or "").strip()
    if not query:
        raise ValueError("give a search phrase, article, or case number")

    saved = local_matches(query)
    if saved:
        print(f"SAVED RULINGS IN LIBRARY ({len(saved)}):")
        for _, path, url, snippet in saved:
            print(f"  {path}" + (f" ({url})" if url != "-" else " (from inbox/)") + f"\n    {snippet}")
    else:
        print("SAVED RULINGS IN LIBRARY: 0 matching files in library/rulings/ or library/concourt/.")

    try:
        remote, had_links = remote_search(query, chamber)
    except (OSError, ValueError) as e:
        print(f"\nCASSATION COURT ONLINE: not available ({e}).")
        print("Ask the lawyer to drop relevant PDF/DOCX rulings into inbox/ (save with 'python3 tools/save.py inbox/<file>'), "
              "or record 'Court rulings: not searched: <reason>' under ## Searched.")
        return saved, []

    if remote:
        print(f"\nCASSATION COURT ONLINE ({len(remote)} match(es) — save any you rely on with 'python3 tools/save.py <url>'):")
        for _, link, context in remote:
            print(f"  {context}\n    {link}")
    elif not had_links:
        print("\nCASSATION COURT ONLINE: page returned no server-rendered links (client-side search shell or empty page). "
              "Ask the lawyer for PDF/DOCX rulings in inbox/ or note under ## Searched.")
    else:
        print("\nCASSATION COURT ONLINE: 0 matches on the precedent page. Ask the lawyer for leading rulings in inbox/ if needed.")
    return saved, remote


if __name__ == "__main__":
    run(search_rulings, __doc__)
