import pytest

from lsa.fetch import FetchBlocked, Fetcher, normalize_url

HTML = (
    "<html><head><title> Git  Branch </title>"
    '<meta property="article:published_time" content="2025-03-01">'
    '<meta name="last-modified" content="2026-10-02">'
    "</head><body><nav>menu</nav><h1>Branches</h1>"
    "<p>A branch is a pointer.</p><script>alert(1)</script></body></html>"
).encode("utf-8")
HTML_HEADERS = {"Content-Type": "text/html; charset=utf-8"}
URL = "https://git-scm.com/docs/git-branch"
ROBOTS = "https://git-scm.com/robots.txt"


class FakeResp:
    def __init__(self, status=200, body=b"", headers=None):
        self.status_code = status
        self._body = body
        self.headers = headers or {}
        self.url = ""

    def iter_content(self, chunk_size=65536):
        for i in range(0, len(self._body), chunk_size):
            yield self._body[i : i + chunk_size]

    def close(self):
        pass


class FakeSession:
    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def get(self, url, headers=None, timeout=None, allow_redirects=False, stream=False):
        self.calls.append(url)
        resp = self.routes.get(url) or FakeResp(404)
        resp.url = url
        return resp


class FakeTime:
    def __init__(self):
        self.t = 0.0
        self.sleeps = []

    def clock(self):
        return self.t

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.t += seconds


def make_fetcher(tmp_path, routes, allowlist=("git-scm.com",), **kw):
    session = FakeSession(routes)
    fetcher = Fetcher(
        list(allowlist),
        session=session,
        cache_dir=tmp_path / "cache",
        log_path=tmp_path / "log.jsonl",
        min_interval=kw.pop("min_interval", 0.0),
        now=lambda: "2026-12-12T00:00:00+00:00",
        **kw,
    )
    return fetcher, session


def test_fetch_extracts_title_dates_and_text(tmp_path):
    fetcher, _ = make_fetcher(tmp_path, {URL: FakeResp(200, HTML, HTML_HEADERS)})
    page = fetcher.fetch(URL)
    assert page.title == "Git Branch"
    assert page.published_at == "2025-03-01"
    assert page.modified_at == "2026-10-02"
    assert page.modified_source == "meta"
    assert "A branch is a pointer." in page.text
    assert "menu" not in page.text and "alert" not in page.text
    assert page.retrieved_at == "2026-12-12T00:00:00+00:00"
    assert not page.from_cache
    assert '"outcome": "fetched"' in (tmp_path / "log.jsonl").read_text(encoding="utf-8")


def test_cache_hit_skips_network(tmp_path):
    fetcher, session = make_fetcher(tmp_path, {URL: FakeResp(200, HTML, HTML_HEADERS)})
    fetcher.fetch(URL)
    calls = len(session.calls)
    page = fetcher.fetch(URL)
    assert page.from_cache
    assert len(session.calls) == calls


def test_domain_not_allowed(tmp_path):
    fetcher, session = make_fetcher(tmp_path, {})
    with pytest.raises(FetchBlocked) as exc:
        fetcher.fetch("https://example.com/x")
    assert exc.value.reason == "domain_not_allowed"
    assert session.calls == []


def test_non_https_is_blocked(tmp_path):
    fetcher, _ = make_fetcher(tmp_path, {})
    with pytest.raises(FetchBlocked) as exc:
        fetcher.fetch("http://git-scm.com/x")
    assert exc.value.reason == "non_https"


def test_private_host_is_blocked(tmp_path):
    fetcher, _ = make_fetcher(tmp_path, {}, allowlist=("127.0.0.1",))
    with pytest.raises(FetchBlocked) as exc:
        fetcher.fetch("https://127.0.0.1/")
    assert exc.value.reason == "private_host"


def test_robots_disallow_blocks_page_request(tmp_path):
    routes = {ROBOTS: FakeResp(200, b"User-agent: *\nDisallow: /private/", {})}
    fetcher, session = make_fetcher(tmp_path, routes)
    with pytest.raises(FetchBlocked) as exc:
        fetcher.fetch("https://git-scm.com/private/a")
    assert exc.value.reason == "robots_disallowed"
    assert session.calls == [ROBOTS]


def test_robots_server_error_disallows_all(tmp_path):
    routes = {ROBOTS: FakeResp(500), URL: FakeResp(200, HTML, HTML_HEADERS)}
    fetcher, _ = make_fetcher(tmp_path, routes)
    with pytest.raises(FetchBlocked) as exc:
        fetcher.fetch(URL)
    assert exc.value.reason == "robots_disallowed"


def test_redirect_to_disallowed_domain_is_blocked(tmp_path):
    routes = {URL: FakeResp(302, b"", {"Location": "https://evil.example/x"})}
    fetcher, _ = make_fetcher(tmp_path, routes)
    with pytest.raises(FetchBlocked) as exc:
        fetcher.fetch(URL)
    assert exc.value.reason == "domain_not_allowed"


def test_bad_content_type_is_blocked(tmp_path):
    routes = {URL: FakeResp(200, b"%PDF", {"Content-Type": "application/pdf"})}
    fetcher, _ = make_fetcher(tmp_path, routes)
    with pytest.raises(FetchBlocked) as exc:
        fetcher.fetch(URL)
    assert exc.value.reason == "bad_content_type"


def test_too_large_is_blocked(tmp_path):
    fetcher, _ = make_fetcher(
        tmp_path, {URL: FakeResp(200, HTML, HTML_HEADERS)}, max_bytes=10
    )
    with pytest.raises(FetchBlocked) as exc:
        fetcher.fetch(URL)
    assert exc.value.reason == "too_large"


def test_throttle_spaces_requests_to_same_host(tmp_path):
    other = "https://git-scm.com/docs/git-merge"
    routes = {
        URL: FakeResp(200, HTML, HTML_HEADERS),
        other: FakeResp(200, HTML, HTML_HEADERS),
    }
    fake = FakeTime()
    fetcher, _ = make_fetcher(
        tmp_path, routes, min_interval=1.0, clock=fake.clock, sleep=fake.sleep
    )
    fetcher.fetch(URL)
    fetcher.fetch(other)
    assert fake.sleeps == [1.0]

def test_last_modified_header_is_marked_as_http_header(tmp_path):
    html = b"<html><head><title>T</title></head><body><p>x</p></body></html>"
    headers = {"Content-Type": "text/html", "Last-Modified": "Sat, 12 Dec 2026 00:45:47 GMT"}
    fetcher, _ = make_fetcher(tmp_path, {URL: FakeResp(200, html, headers)})
    page = fetcher.fetch(URL)
    assert page.modified_at == "Sat, 12 Dec 2026 00:45:47 GMT"
    assert page.modified_source == "http_header"

def test_normalize_url_strips_tracking_params_and_fragment():
    assert normalize_url("https://a.com/p?ref=cms&silentLogin=done&x=1#frag") == "https://a.com/p?x=1"
    assert normalize_url("https://a.com/p?utm_source=n") == "https://a.com/p"


def test_markdown_content_type_is_accepted(tmp_path):
    body = "# Title\n\nhello markdown".encode("utf-8")
    headers = {"Content-Type": "text/markdown; charset=utf-8"}
    fetcher, _ = make_fetcher(tmp_path, {URL: FakeResp(200, body, headers)})
    page = fetcher.fetch(URL)
    assert "hello markdown" in page.text


def test_markdown_title_is_taken_from_first_heading(tmp_path):
    body = "> ## Context\n> - index\n\n# Function calling guide\n\nhello markdown".encode("utf-8")
    headers = {"Content-Type": "text/markdown; charset=utf-8"}
    fetcher, _ = make_fetcher(tmp_path, {URL: FakeResp(200, body, headers)})
    page = fetcher.fetch(URL)
    assert page.title == "Function calling guide"
    