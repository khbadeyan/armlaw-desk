"""The watched sites, and how the list of documents of each one is read. Add a site here."""
import html, json, re
import urllib.parse as up

from common import when
from page import parse
from web import get

# name: (what it is, listing addresses, pattern of the links that are documents)
SOURCES = {
    "arlis": ("ARLIS, normative acts (-Ն)", ["https://www.arlis.am/hy/search/page/{page}?{arlis}&order_by=title%20ASC"], r"/acts/\d+"),
    "edraft": ("e-Draft, drafts open for comments", ["https://www.e-draft.am/projects?in=all&order_by=latest&page={page}"], r"/projects/\d+$"),
    "egov": ("Government decrees", ["https://www.e-gov.am/gov-decrees/calendar/{y}/{m}/page/{page}/",
                                    "https://www.e-gov.am/gov-decrees/calendar/{ly}/{lm}/page/{page}/"], r"/item/\d+"),
    "src": ("Tax service, orders and clarifications", ["https://src.am/am/getMenusContents/229"], None),
    "cba": ("Central Bank", ["https://www.cba.am/hy/Board-decisions/?page={page}", "https://www.cba.am/hy/Chairman's-decisions/?page={page}",
                             "https://www.cba.am/hy/circulars-notices/?publication_category_id=37&page={page}"],
            r"/hy/(Board-decisions|Chairman.{1,3}s-decisions|circulars-notices)/\d+|/storage/.*\.pdf|/uploads/.*\.pdf"),
    "psrc": ("Public Services Regulatory Commission, sessions", ["https://psrc.am/contents/staticPages/press/page:{page}/sort:Page.date/direction:DESC"], r"/contents/newsPress/"),
    "cpc": ("Competition commission, news", ["https://competition.am/wp-json/wp/v2/posts?categories=935&per_page=20&page={page}"], None),
    "concourt": ("Constitutional Court, rulings", ["https://www.concourt.am/decisions/cc-decision/?page={page}"], r"(?i)sdv-?\d+.*\.pdf$"),
}
NOT_WATCHED = "parliament.am (its robots.txt closes the bills), minfin.am (no dated list), mtad.am, migration.e-gov.am, moj.am, amx.am, cda.am, hightech.gov.am, court.am, datalex.am"


def listing(name, url, pattern):
    """[(address, text)] of the documents on one listing page."""
    body = get(url, ajax=name == "arlis")[0].decode("utf-8", "replace")
    if name == "cpc":
        return [(p["link"], f'{p["date"][:10]} {html.unescape(re.sub("<[^>]+>", "", p["title"]["rendered"]))}') for p in json.loads(body)]
    if name == "src":
        menus, _ = json.JSONDecoder().raw_decode(body.split("window.menus = ", 1)[1])
        found, stack = [], [menus]
        while stack:
            m = stack.pop()
            if isinstance(m, list):
                stack.extend(m)
                continue
            stack.extend(m.get("child_menus") or [])
            # Only these sections. 228 names private debtors with their social security numbers: never read it.
            if m.get("id") in (227, 229, 235, 237):
                found += [(up.urljoin(url, f["file_path_am"]), f'{f["created_at"][:10]} {f["title_am"]}')
                          for entry in m.get("content") or [] for f in entry.get("files") or []
                          if f.get("file_path_am") and re.search("[ա-ֆ]", f.get("title_am") or "")]
        return sorted(set(found), key=lambda x: x[1], reverse=True)
    if name == "arlis":
        body = json.loads(body)["html"]
    page, items = parse(body, url), {}
    for link, at, end in page.links:
        link = link.split("#")[0]
        if re.search(pattern, up.unquote(link)):
            items.setdefault(link, (at, end))
    places, found = sorted(items.items(), key=lambda x: x[1][0]), []
    for i, (link, (at, end)) in enumerate(places):
        if name in ("egov", "concourt"):  # the number and date stand before the link, everywhere else after it
            row = page.text(places[i - 1][1][1] if i else 0, end)
            heads = [j for j, x in enumerate(row) if when(x)]
            # the page heading stands before the first row
            row = row[heads[0] if name == "concourt" or i else heads[-1]:] if heads else row
        else:
            row = page.text(at, places[i + 1][1][0] if i + 1 < len(places) else None)
        text = " · ".join(row).split(" · Մանրամասն Փակել")[0]
        days = " – ".join(re.findall(r"\d\d\.\d\d\.\d{4}", text)[-2:]) if name == "edraft" else ""
        found.append((link, (f"[comments: {days}] " if days else "") + text[:600]))
    return found
