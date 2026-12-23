from lsa.fetch import Fetcher


class _Clock:
    def __init__(self):
        self.now = 100.0
        self.sleeps = []

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)


def _fetcher(tmp_path, fake, min_interval=1.0):
    return Fetcher(
        ["arxiv.org", "git-scm.com"],
        session=object(),
        cache_dir=tmp_path / "cache",
        log_path=tmp_path / "fetch_log.jsonl",
        min_interval=min_interval,
        clock=fake.clock,
        sleep=fake.sleep,
    )


def test_throttle_uses_crawl_delay_for_arxiv(tmp_path):
    fake = _Clock()
    fetcher = _fetcher(tmp_path, fake)
    fetcher._throttle("arxiv.org")
    fetcher._throttle("arxiv.org")
    assert fake.sleeps == [15.0]


def test_throttle_uses_crawl_delay_for_arxiv_subdomain(tmp_path):
    fake = _Clock()
    fetcher = _fetcher(tmp_path, fake)
    fetcher._throttle("ar5iv.labs.arxiv.org")
    fetcher._throttle("ar5iv.labs.arxiv.org")
    assert fake.sleeps == [15.0]


def test_throttle_keeps_default_for_other_hosts(tmp_path):
    fake = _Clock()
    fetcher = _fetcher(tmp_path, fake)
    fetcher._throttle("git-scm.com")
    fetcher._throttle("git-scm.com")
    assert fake.sleeps == [1.0]


def test_throttle_prefers_larger_min_interval(tmp_path):
    fake = _Clock()
    fetcher = _fetcher(tmp_path, fake, min_interval=20.0)
    fetcher._throttle("arxiv.org")
    fetcher._throttle("arxiv.org")
    assert fake.sleeps == [20.0]
    