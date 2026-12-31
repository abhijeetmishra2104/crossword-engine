"""load_day and `xword fetch`, with a made-up web."""

import json
import re

import pytest

from xword import cli
from xword.news import day as day_module
from xword.news import load_day
from xword.news.fetch import FetchError
from xword.types import NewsDay

DATE = "2026-12-28"
BASE = "https://indianexpress.com/article"


def page(title: str, date: str = DATE) -> str:
    sentence = f"In {title.lower()}, the people of the town met to talk about the plan for the year. "
    body = "".join(f"<p>{sentence * 3}Point {n} was agreed.</p>" for n in range(5))
    return (
        f'<html><head><title>{title}</title><meta property="og:title" content="{title}">'
        f'<meta property="article:published_time" content="{date}T10:00:00+05:30"></head>'
        f"<body><article><h1>{title}</h1>{body}</article></body></html>"
    )


class FakeWeb:
    """Stands in for Downloader."""

    def __init__(self, pages: dict[str, str], gdelt: list[str] | None = None):
        self.pages = pages
        self.gdelt = gdelt
        self.requests: list[str] = []

    def __call__(self, **_) -> "FakeWeb":
        return self

    def get(self, url: str, *, cached: bool = True) -> str:
        self.requests.append(url)
        if "sitemap.xml" in url:
            entries = "".join(f"<url><loc>{u}</loc></url>" for u in self.pages if u.startswith(BASE))
            return f"<urlset>{entries}</urlset>"
        if "gdeltproject" in url:
            if self.gdelt is None:
                raise FetchError("HTTP 429")
            return json.dumps({"articles": [{"url": u} for u in self.gdelt]})
        return self.pages[url]


def many(section: str, count: int) -> dict[str, str]:
    return {f"{BASE}/{section}/story-{n}/": page(f"Story {n} from {section}") for n in range(count)}


@pytest.fixture
def web(monkeypatch, tmp_path):
    monkeypatch.setattr(day_module, "INDEX_DIR", tmp_path / "index")
    monkeypatch.setattr("xword.news.cli.INDEX_DIR", tmp_path / "index")
    monkeypatch.setattr(day_module, "_today", lambda: "2026-12-31")

    def install(pages: dict[str, str], gdelt: list[str] | None = None) -> FakeWeb:
        fake = FakeWeb(pages, gdelt)
        monkeypatch.setattr(day_module, "Downloader", fake)
        return fake

    return install


def full_day() -> dict[str, str]:
    return {
        **many("sports/cricket", 25),
        **many("entertainment/bollywood", 22),
        **many("india", 12),
        **many("business", 12),
        **many("cities/pune", 10),
        **many("opinion/columns", 3),
    }


def topics(day: NewsDay) -> dict[str, int]:
    names = [article.topic for article in day.articles]
    return {name: names.count(name) for name in set(names)}


def test_caps_order_dates_and_cache(web, tmp_path):
    fake = web(full_day())
    first = load_day(DATE)
    assert topics(first) == {"sports": 20, "entertainment": 20, "current_affairs": 20, "other": 8}
    assert [(a.topic, a.url) for a in first.articles] == sorted((a.topic, a.url) for a in first.articles)
    assert all(article.published_date == DATE for article in first.articles)
    assert not any("opinion" in url for url in fake.requests)

    fake.requests.clear()
    assert load_day(DATE) == first
    assert fake.requests == []
    assert load_day(DATE, refresh=True) == first
    assert fake.requests


def test_index_has_no_text(web, tmp_path):
    web(full_day())
    day = load_day(DATE)
    rows = json.loads((tmp_path / "index" / f"{DATE}.json").read_text())
    assert [row["id"] for row in rows] == [article.id for article in day.articles]
    assert all(set(row) == {"id", "title", "url", "published_date", "topic", "source"} for row in rows)


def test_duplicates_and_other_days_are_left_out(web):
    pages = full_day() | {
        f"{BASE}/india/story-0/": page("The same headline"),
        f"{BASE}/world/story-1/": page("The Same Headline!"),
        f"{BASE}/india/story-1/": page("Yesterday's news", "2026-12-27"),
    }
    web(pages)
    titles = [article.title for article in load_day(DATE).articles]
    assert len([title for title in titles if re.match("the same headline", title, re.I)]) == 1
    assert "Yesterday's news" not in titles


def test_a_thin_topic_is_filled_from_gdelt(web):
    extra = {f"https://www.deccanherald.com/sports/match-{n}": page(f"Match {n}") for n in range(9)}
    politics = "https://www.deccanherald.com/india/a-story-1"
    pages = full_day() | extra | {politics: page("Not needed")}
    for n in range(4, 25):
        del pages[f"{BASE}/sports/cricket/story-{n}/"]
    fake = web(pages, [*extra, politics])
    assert topics(load_day(DATE))["sports"] == 13
    assert politics not in fake.requests


def test_a_thin_day_survives_a_silent_gdelt(web, capsys):
    web(many("sports", 3) | many("india", 9) | many("entertainment", 9))
    assert cli.main(["fetch", "--dates", DATE]) == 1
    out = capsys.readouterr()
    assert "TOO FEW: sports" in out.out
    assert "GDELT gave nothing" in out.err


def test_fetch_command_succeeds_on_a_full_day(web, capsys):
    web(full_day())
    assert cli.main(["fetch", "--dates", DATE]) == 0
    assert "sports 20  entertainment 20  current_affairs 20  other 8" in capsys.readouterr().out


def test_an_unfinished_day_is_not_saved(web, monkeypatch, tmp_path):
    fake = web(full_day())
    monkeypatch.setattr(day_module, "_today", lambda: DATE)
    assert cli.main(["fetch", "--dates", DATE]) == 0
    assert not day_module.cache_path(DATE).exists()
    assert not (tmp_path / "index").exists()
    fake.requests.clear()
    load_day(DATE)
    assert fake.requests


def test_a_future_or_empty_day_is_an_error(web):
    web({})
    with pytest.raises(ValueError, match="not happened"):
        load_day("2027-01-05")
    with pytest.raises(FetchError, match="no usable articles"):
        load_day(DATE)


@pytest.mark.live
def test_live_day():
    day = load_day(DATE, refresh=True)
    counts = topics(day)
    assert all(counts.get(topic, 0) >= 8 for topic in ("sports", "entertainment", "current_affairs"))
    assert {article.published_date for article in day.articles} == {DATE}
