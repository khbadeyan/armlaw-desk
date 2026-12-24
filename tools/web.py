"""Reads the official sites, and only those: one request per 2 seconds for each site, and robots.txt is followed."""
import random, ssl, time
import urllib.error, urllib.parse as up, urllib.request, urllib.robotparser
from pathlib import Path

AGENT = "armlaw-desk-legal-reader/1.0"
DOMAINS = ("arlis.am e-draft.am e-gov.am src.am minfin.am cba.am psrc.am competition.am concourt.am parliament.am mtad.am "
           "mcs-permits.am pdpa.am moj.am amx.am cda.am hightech.gov.am court.am cassationcourt.am advocates.am gov.am").split()


class NoRedirectOut(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        allowed(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def allowed(url):
    """The official site of an address. An error for any other address."""
    u = up.urlsplit(url)
    host = u.hostname or ""
    site = next((d for d in DOMAINS if host == d or host.endswith("." + d)), None)
    if u.scheme not in ("http", "https") or not site:
        raise ValueError(f"{url} is not on an official site of the list")
    return site


_last, _robots, _opener = {}, {}, None


def request(url, ajax=False):
    global _opener
    if not _opener:
        ctx = ssl.create_default_context()
        # competition.am does not send this intermediate certificate
        ctx.load_verify_locations(Path(__file__).with_name("ssl-com-tls-issuing-rsa-ca-r1.crt"))
        _opener = urllib.request.build_opener(NoRedirectOut, urllib.request.HTTPSHandler(context=ctx))
    allowed(url)
    host = up.urlsplit(url).hostname
    head = {"User-Agent": AGENT}
    if ajax:
        head.update({"X-Requested-With": "XMLHttpRequest", "Accept": "application/json"})
    for attempt in range(3):
        pause = _last.get(host, -9) + 2 + random.uniform(0.3, 0.9) - time.monotonic()  # polite: one request per 2 s
        if pause > 0:
            time.sleep(pause)
        try:
            with _opener.open(urllib.request.Request(url, headers=head), timeout=60) as r:
                return r.read(50 << 20), r.headers.get("Content-Type", "")
        except urllib.error.HTTPError as e:
            if e.code < 500 or attempt == 2:
                raise
        except OSError:
            if attempt == 2:
                raise
        finally:
            _last[host] = time.monotonic()


def get(url, ajax=False):
    url = up.quote(url.strip(), safe="%/:=&?~#+!$,;'@()*[]")
    allowed(url)
    u = up.urlsplit(url)
    if u.hostname not in _robots:
        rules = urllib.robotparser.RobotFileParser()
        try:
            rules.parse(request(f"{u.scheme}://{u.netloc}/robots.txt")[0].decode("utf-8", "replace").splitlines())
        except urllib.error.HTTPError:
            rules.parse([])
        _robots[u.hostname] = rules
    if not _robots[u.hostname].can_fetch(AGENT, url):
        raise ValueError(f"robots.txt of {u.hostname} does not allow {url}")
    return request(url, ajax)
