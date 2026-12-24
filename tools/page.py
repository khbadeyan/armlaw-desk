"""Turns a web page into paragraphs and links."""
import re
import urllib.parse as up
from html.parser import HTMLParser


class Page(HTMLParser):
    """The text of a page as paragraphs, and its links with the place where each one stands."""
    BLOCK = set("p div li tr h1 h2 h3 h4 h5 h6 br table section article ul ol dt dd option".split())
    SKIP = set("script style nav header footer noscript select head svg button".split())

    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base, self.out, self.links, self.skip, self.title, self.in_title = base, [], [], [], "", False

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.in_title = True
        if tag in self.SKIP:
            self.skip.append(tag)
        if tag in self.BLOCK:
            self.out.append("\n")
        if tag in ("td", "th"):
            self.out.append(" | ")
        href = dict(attrs).get("href")
        if tag == "a" and href and not self.skip:
            try:
                self.links.append([up.urljoin(self.base, href.strip()), len(self.out), None])
            except ValueError:
                pass

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "a" and self.links and self.links[-1][2] is None:
            self.links[-1][2] = len(self.out)
        if tag in self.skip:
            while self.skip and self.skip.pop() != tag:
                pass
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        elif not self.skip:
            self.out.append(re.sub(r"\s+", " ", data))

    def text(self, start=0, end=None):
        lines = (re.sub(r"\s+", " ", x).strip(" |") for x in "".join(self.out[start:end]).split("\n"))
        return [x for x in lines if x]


def parse(body, url):
    page = Page(url)
    page.feed(body if isinstance(body, str) else body.decode("utf-8", "replace"))
    return page
