import hashlib
import ipaddress
import json
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Callable
from urllib import robotparser
from urllib.parse import parse_qsl, urlencode, urljoin, urlparse, urlsplit, urlunsplit

from lsa.safety import scan_injection, strip_hidden_chars

ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = ROOT / "data" / "cache" / "web"
LOG_PATH = ROOT / "output" / "fetch_log.jsonl"
USER_AGENT = "lsa-slide-assistant/0.1 (+https://github.com/soarfly777/lecture-slide-assistant)"
HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9",
}
HTML_TYPES = {"text/html", "application/xhtml+xml"}
TEXT_TYPES = {"text/plain", "text/markdown"}
TRACKING_PARAMS = {"ref", "silentlogin", "fbclid", "gclid", "mc_cid", "mc_eid"}
PUBLISHED_KEYS = {
    "article:published_time",
    "datepublished",
    "date",
    "dc.date",
    "citation_publication_date",
    "citation_date",
}
MODIFIED_KEYS = {"article:modified_time", "datemodified", "last-modified", "og:updated_time"}
DISALLOW_ALL = ["User-agent: *", "Disallow: /"]


class FetchBlocked(Exception):
    def __init__(self, reason: str, url: str) -> None:
        super().__init__(f"{reason}: {url}")
        self.reason = reason
        self.url = url


@dataclass(frozen=True)
class FetchedPage:
    url: str
    final_url: str
    title: str | None
    text: str
    published_at: str | None
    modified_at: str | None
    retrieved_at: str
    injection_flags: tuple[str, ...] = ()
    modified_source: str | None = None
    from_cache: bool = False


class _PageParser(HTMLParser):
    SKIP = {"script", "style", "noscript", "nav", "footer", "aside", "form", "svg"}
    BLOCK = {
        "p", "div", "li", "br", "h1", "h2", "h3", "h4", "h5", "h6",
        "tr", "pre", "section", "article",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.published: str | None = None
        self.modified: str | None = None
        self.parts: list[str] = []
        self._in_title = False
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "title":
            self._in_title = True
        if tag == "meta":
            key = (
                attributes.get("property") or attributes.get("name") or attributes.get("itemprop") or ""
            ).lower()
            value = attributes.get("content")
            if value:
                if key in PUBLISHED_KEYS and not self.published:
                    self.published = value
                elif key in MODIFIED_KEYS and not self.modified:
                    self.modified = value
        if tag in self.SKIP:
            self._skip_depth += 1
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in self.SKIP:
            if self._skip_depth > 0:
                self._skip_depth -= 1
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif self._skip_depth == 0:
            self.parts.append(data)


def _clean_text(parts: list[str]) -> str:
    lines = [" ".join(line.split()) for line in "".join(parts).splitlines()]
    out: list[str] = []
    blank = False
    for line in lines:
        if line:
            out.append(line)
            blank = False
        elif out and not blank:
            out.append("")
            blank = True
    return "\n".join(out).strip()

def _first_markdown_heading(text: str) -> str | None:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip() or None
    return None

def host_allowed(host: str, allowlist: list[str]) -> bool:
    host = host.lower().rstrip(".")
    domains = [d.lower().lstrip(".") for d in allowlist]
    return any(host == d or host.endswith("." + d) for d in domains)

def normalize_url(url: str) -> str:
    parts = urlsplit(url)
    query = [
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if key.lower() not in TRACKING_PARAMS and not key.lower().startswith("utm_")
    ]
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), ""))

def _is_private_host(host: str) -> bool:
    if host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast


class Fetcher:
    def __init__(
        self,
        allowlist: list[str],
        session=None,
        cache_dir: Path = CACHE_DIR,
        log_path: Path = LOG_PATH,
        min_interval: float = 1.0,
        timeout: float = 15.0,
        max_bytes: int = 2_000_000,
        max_redirects: int = 3,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        now: Callable[[], str] | None = None,
    ) -> None:
        if session is None:
            import requests

            session = requests.Session()
        self.allowlist = list(allowlist)
        self.session = session
        self.cache_dir = Path(cache_dir)
        self.log_path = Path(log_path)
        self.min_interval = min_interval
        self.timeout = timeout
        self.max_bytes = max_bytes
        self.max_redirects = max_redirects
        self.clock = clock
        self.sleep = sleep
        self.now = now or (lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))
        self._robots: dict[str, robotparser.RobotFileParser] = {}
        self._last_by_host: dict[str, float] = {}

    def _check_url(self, url: str) -> None:
        parsed = urlparse(url)
        if parsed.scheme != "https":
            raise FetchBlocked("non_https", url)
        host = (parsed.hostname or "").lower()
        if not host or _is_private_host(host):
            raise FetchBlocked("private_host", url)
        if not host_allowed(host, self.allowlist):
            raise FetchBlocked("domain_not_allowed", url)

    def _read_limited(self, resp, url: str) -> bytes:
        chunks: list[bytes] = []
        total = 0
        for chunk in resp.iter_content(chunk_size=65536):
            total += len(chunk)
            if total > self.max_bytes:
                raise FetchBlocked("too_large", url)
            chunks.append(chunk)
        return b"".join(chunks)

    def _robots_for(self, url: str) -> robotparser.RobotFileParser:
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin in self._robots:
            return self._robots[origin]
        parser = robotparser.RobotFileParser()
        robots_url = origin + "/robots.txt"
        try:
            resp = self.session.get(
                robots_url, headers=HEADERS, timeout=self.timeout, allow_redirects=True, stream=True
            )
            try:
                final_host = urlparse(getattr(resp, "url", robots_url) or robots_url).hostname or ""
                status = resp.status_code
                if not host_allowed(final_host, self.allowlist):
                    parser.parse(DISALLOW_ALL)
                elif status == 200:
                    body = self._read_limited(resp, robots_url).decode("utf-8", errors="replace")
                    parser.parse(body.splitlines())
                elif 400 <= status < 500 and status != 429:
                    parser.parse([])
                else:
                    parser.parse(DISALLOW_ALL)
            finally:
                close = getattr(resp, "close", None)
                if close:
                    close()
        except Exception:
            parser = robotparser.RobotFileParser()
            parser.parse(DISALLOW_ALL)
        parser.modified()
        self._robots[origin] = parser
        return parser

    def _throttle(self, host: str) -> None:
        slow_hosts = {"arxiv.org": 15.0}
        interval = max(
            [self.min_interval]
            + [
                seconds
                for name, seconds in slow_hosts.items()
                if host == name or host.endswith("." + name)
            ]
        )
        last = self._last_by_host.get(host)
        if last is not None:
            delta = self.clock() - last
            if delta < interval:
                self.sleep(interval - delta)
        self._last_by_host[host] = self.clock()

    def _build_page(self, url, final_url, ctype, body, last_modified) -> FetchedPage:
        raw = body.decode("utf-8", errors="replace")
        if ctype in HTML_TYPES:
            parser = _PageParser()
            parser.feed(raw)
            parser.close()
            title = " ".join(parser.title.split()) or None
            text = _clean_text(parser.parts)
            published, modified = parser.published, parser.modified
        else:
            title, published, modified = None, None, None
            text = _clean_text([raw])
            title = _first_markdown_heading(raw)
        flags = tuple(scan_injection(text))
        text, _ = strip_hidden_chars(text)
        modified_source = "meta" if modified else ("http_header" if last_modified else None)
        return FetchedPage(
            url=url,
            final_url=final_url,
            title=title,
            text=text,
            published_at=published,
            modified_at=modified or last_modified,
            retrieved_at=self.now(),
            injection_flags=flags,
            modified_source=modified_source,
        )
    
    def _fetch_uncached(self, url: str) -> FetchedPage:
        current = url
        for _ in range(self.max_redirects + 1):
            self._check_url(current)
            if not self._robots_for(current).can_fetch(USER_AGENT, current):
                raise FetchBlocked("robots_disallowed", current)
            self._throttle(urlparse(current).hostname or "")
            resp = self.session.get(
                current, headers=HEADERS, timeout=self.timeout, allow_redirects=False, stream=True
            )
            redirect_to = None
            try:
                status = resp.status_code
                headers = resp.headers
                if 300 <= status < 400 and headers.get("Location"):
                    redirect_to = urljoin(current, headers["Location"])
                else:
                    if status != 200:
                        raise FetchBlocked(f"http_{status}", current)
                    ctype = (headers.get("Content-Type") or "").split(";")[0].strip().lower()
                    if ctype not in HTML_TYPES | TEXT_TYPES:
                        raise FetchBlocked("bad_content_type", current)
                    body = self._read_limited(resp, current)
                    last_modified = headers.get("Last-Modified")
            finally:
                close = getattr(resp, "close", None)
                if close:
                    close()
            if redirect_to is not None:
                current = redirect_to
                continue
            return self._build_page(url, normalize_url(current), ctype, body, last_modified)
        raise FetchBlocked("too_many_redirects", url)

    def _read_cache(self, key: str) -> FetchedPage | None:
        path = self.cache_dir / f"{key}.json"
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        data["injection_flags"] = tuple(data.get("injection_flags", ()))
        return FetchedPage(**data, from_cache=True)

    def _write_cache(self, key: str, page: FetchedPage) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        data = asdict(page)
        data.pop("from_cache")
        path = self.cache_dir / f"{key}.json"
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)

    def _log(self, **event) -> None:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        record = {"ts": self.now(), **event}
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def fetch(self, url: str) -> FetchedPage:
        url = normalize_url(url)
        key = hashlib.sha256(url.encode("utf-8")).hexdigest()
        try:
            self._check_url(url)
            cached = self._read_cache(key)
            if cached is not None:
                self._log(url=url, outcome="cache_hit")
                return cached
            page = self._fetch_uncached(url)
        except FetchBlocked as exc:
            self._log(url=url, outcome="blocked", reason=exc.reason)
            raise
        self._write_cache(key, page)
        self._log(url=url, final_url=page.final_url, outcome="fetched", chars=len(page.text))
        return page
        