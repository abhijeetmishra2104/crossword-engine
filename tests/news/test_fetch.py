"""The downloader, against a fake server."""

import httpx
import pytest

from xword.news import fetch
from xword.news.fetch import Downloader, FetchError

URL = "https://news.example/a-1/"


@pytest.fixture
def sleeps(monkeypatch) -> list[float]:
    naps: list[float] = []
    monkeypatch.setattr(fetch.time, "sleep", naps.append)
    monkeypatch.setattr(fetch.time, "monotonic", lambda: 100.0)
    return naps


def server(*statuses: int):
    """Answers with each status in turn, then 200 for ever. Returns the transport and its log."""
    left = list(statuses)
    seen: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(left.pop(0) if left else 200, text=f"page {len(seen)}")

    return httpx.MockTransport(handle), seen


def test_a_page_is_downloaded_once(tmp_path, sleeps):
    transport, seen = server()
    assert Downloader(tmp_path, transport=transport).get(URL) == "page 1"
    assert Downloader(tmp_path, transport=transport).get(URL) == "page 1"
    assert len(seen) == 1
    assert "Mozilla/5.0" in seen[0].headers["user-agent"]


def test_refresh_and_listings_go_past_the_cache(tmp_path, sleeps):
    transport, seen = server()
    Downloader(tmp_path, transport=transport).get(URL)
    assert Downloader(tmp_path, transport=transport, refresh=True).get(URL) == "page 2"
    web = Downloader(tmp_path, transport=transport)
    assert web.get(URL) == "page 2"
    assert web.get(URL, cached=False) == "page 3"
    assert web.get(URL) == "page 2"


def test_waits_between_requests_to_one_host_only(tmp_path, sleeps):
    transport, _ = server()
    web = Downloader(tmp_path, transport=transport)
    web.get(URL)
    web.get("https://other.example/a-1/")
    assert sleeps == []
    web.get("https://news.example/a-2/")
    assert sleeps == [1.0]


def test_two_retries_then_an_error(tmp_path, sleeps):
    transport, seen = server(503, 429)
    assert Downloader(tmp_path, transport=transport).get(URL) == "page 3"
    transport, seen = server(500, 500, 500)
    with pytest.raises(FetchError, match="HTTP 500"):
        Downloader(tmp_path, transport=transport, refresh=True).get(URL)
    assert len(seen) == 3


def test_a_refusal_is_not_retried(tmp_path, sleeps):
    transport, seen = server(403)
    with pytest.raises(FetchError, match="HTTP 403"):
        Downloader(tmp_path, transport=transport).get(URL)
    assert len(seen) == 1
    assert not list(tmp_path.rglob("*.html"))
