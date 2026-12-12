import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lsa.fetch import FetchBlocked, Fetcher  # noqa: E402

URLS = [
    "https://git-scm.com/docs/git-branch",
    "https://docs.github.com/en/get-started/using-git/about-git",
    "https://example.com/",
]


def main() -> None:
    fetcher = Fetcher(["git-scm.com", "docs.github.com"])
    for url in URLS + URLS[:1]:
        print(f"URL: {url}")
        try:
            page = fetcher.fetch(url)
            print(
                f"  OK cached={page.from_cache} title={page.title!r} "
                f"published={page.published_at} modified={page.modified_at} "
                f"chars={len(page.text)} flags={page.injection_flags}"
            )
        except FetchBlocked as exc:
            print(f"  BLOCKED reason={exc.reason}")


if __name__ == "__main__":
    main()
    