"""Diagnostic for the pinned original Gen9 archive; no persistent/shared cache."""
from hashlib import sha256
from html.parser import HTMLParser
from http.cookiejar import CookieJar
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler, HTTPCookieProcessor

from scripts.official_rules.restore import GEN9_DOWNLOAD_PAGE, GEN9_SHA256, GEN9_URL

RAR = (b"Rar!\x1a\x07\x00", b"Rar!\x1a\x07\x01\x00")
PAGE_LIMIT = 524_288
ARCHIVE_LIMIT = 512 * 1024 * 1024
HEADERS = {"User-Agent": "Mozilla/5.0", "Accept-Encoding": "identity"}


def trusted(url):
    if not isinstance(url, str):
        return False
    p = urlsplit(url)
    return (p.scheme == "https" and p.port in (None, 443) and
            p.username is None and p.password is None and
            (p.hostname in {"eeveeexpo.com","www.mediafire.com","mediafire.com"} or
             bool(re.fullmatch(r"download[0-9]+\.mediafire\.com", p.hostname or ""))))


class OriginalRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not trusted(newurl):
            raise ValueError("redirect outside the pinned source families")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class SourceLink(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
    def handle_starttag(self, tag, attributes):
        values = dict(attributes)
        if tag == "a" and values.get("id") == "downloadButton":
            self.links.append(values.get("href"))


def html_download_link(html):
    if len(html) > PAGE_LIMIT:
        raise ValueError("original download page exceeds limit")
    parser = SourceLink()
    parser.feed(html.decode("utf-8", errors="replace"))
    if len(parser.links) != 1 or not trusted(parser.links[0]):
        raise ValueError("no unique trusted original asset link")
    return parser.links[0]


def write_verified(stream, prefix, target, *, digest):
    if not prefix.startswith(RAR):
        raise ValueError("original response lacked RAR magic")
    total = len(prefix)
    hashed = sha256(prefix)
    owned = False
    verified = False
    try:
        with target.open("xb") as handle:
            owned = True
            handle.write(prefix)
            for data in iter(lambda: stream.read(64 * 1024), b""):
                total += len(data)
                if total > ARCHIVE_LIMIT:
                    raise ValueError("original archive exceeds limit")
                hashed.update(data)
                handle.write(data)
        if hashed.hexdigest() != digest:
            raise ValueError(f"original archive SHA-256 failed verification ({total} bytes)")
        verified = True
        return total
    finally:
        if owned and not verified:
            target.unlink(missing_ok=True)


def full_range_response(response):
    # The official CDN served valid RAR magic for a bounded Range request.
    # A partial page must never become a cached archive; also require full SHA.
    status = getattr(response, "status", 200)
    if status == 200:
        return
    if status == 206:
        raw = response.headers.get("Content-Range", "")
        m = re.fullmatch(r"bytes 0-([0-9]{1,10})/([0-9]{1,10})", raw)
        if m and 8 <= int(m[2]) <= ARCHIVE_LIMIT and 1+int(m[1]) == int(m[2]):
            return
    raise ValueError("original CDN did not return a complete byte range")


def fetch_original(target, *, opener=None):
    opener = opener if opener is not None else build_opener(OriginalRedirect(), HTTPCookieProcessor(CookieJar()))
    errors = []
    for url in (GEN9_URL, GEN9_DOWNLOAD_PAGE):
        origin = urlsplit(url).hostname
        try:
            with opener.open(Request(url, headers=HEADERS), timeout=25) as response:
                prefix = response.read(8)
                if prefix.startswith(RAR):
                    return ("direct", origin, write_verified(response, prefix, target, digest=GEN9_SHA256))

                page_url = response.geturl() if hasattr(response,"geturl") else url
                if not trusted(page_url):
                    raise ValueError("redirect outside the pinned source families")
                html = prefix + response.read(PAGE_LIMIT - len(prefix) + 1)
            link = html_download_link(html)
            # Preserve just the official referring origin, not dynamic query values.
            referer = "https://" + urlsplit(page_url).hostname + "/"
            requested = Request(link, headers={
                **HEADERS, "Range": "bytes=0-", "Referer": referer,
                "Accept": "application/octet-stream,*/*;q=0.1",
            })
            with opener.open(requested, timeout=25) as response:
                full_range_response(response)
                prefix = response.read(8)
                if not prefix.startswith(RAR):
                    rawtype = response.headers.get("Content-Type", "").split(";", 1)[0].lower() if hasattr(response,"headers") else ""
                    category = ("html" if rawtype == "text/html" else "binary" if rawtype in
                                ("application/octet-stream","application/vnd.rar","application/x-rar-compressed") else "other")
                    raise ValueError("original response lacked RAR magic type=" + category)
                return ("html", origin, write_verified(response, prefix, target, digest=GEN9_SHA256))
        except FileExistsError:
            raise
        except (HTTPError, URLError, OSError, ValueError) as e:
            if isinstance(e, HTTPError):
                reason = f"http-{e.code}"
            elif isinstance(e, ValueError):
                reason = next((prefix for prefix in (
                    "redirect outside", "original download page exceeds",
                    "no unique trusted", "original response lacked RAR magic",
                    "original archive exceeds", "original archive SHA-256 failed",
                    "original CDN did not return a complete byte range",
                ) if str(e).startswith(prefix)), "unexpected source format")
                if reason == "original response lacked RAR magic":
                    m = re.search(r" type=(html|binary|other)\Z", str(e))
                    if m:
                        reason += f" type={m[1]}"
                if reason == "original archive SHA-256 failed":
                    n = re.search(r"\(([0-9]{1,10}) bytes\)\Z", str(e))
                    if n:
                        reason += f" bytes={n[1]}"
            else:
                reason = type(e).__name__
            errors.append(origin + ":" + reason)
    raise ValueError("GEN9_333_ORIGINAL_UNAVAILABLE " + " ".join(errors))


def main():
    with TemporaryDirectory(prefix="mapid-gen9-original-probe-") as temp:
        mode, origin, size = fetch_original(Path(temp) / "gen9-v3.3.3.rar")
        print(f"GEN9_333_ORIGINAL_FULL_SHA_OK mode={mode} origin={origin} bytes={size} sha256={GEN9_SHA256}")


if __name__ == "__main__":
    main()
