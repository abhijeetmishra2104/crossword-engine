"""One day of news: listed, fetched, cleaned and cached."""

import json
import re
import sys
from collections import Counter
from datetime import date as Date
from datetime import datetime
from pathlib import Path

from xword.config import TIMEZONE, get_settings
from xword.news.extract import extract_article
from xword.news.fetch import Downloader, FetchError, write_text
from xword.news.sources import Link, list_gdelt, list_indian_express
from xword.news.topics import MAIN_TOPICS, topic_for
from xword.types import Article, NewsDay, Topic

CAPS: dict[Topic, int] = {"sports": 20, "entertainment": 20, "current_affairs": 20, "other": 8}
THIN = 8  # fewer articles than this in a main topic brings in the fallback source
INDEX_DIR = Path("outputs/news_index")
INDEX_FIELDS = {"id", "title", "url", "published_date", "topic", "source"}


def _warn(message: str) -> None:
    print(f"news: {message}", file=sys.stderr)


def _today() -> str:
    return datetime.now(TIMEZONE).date().isoformat()


def cache_path(date: str) -> Path:
    return get_settings().cache_dir / "news" / f"{date}.json"


def _title_key(title: str) -> str:
    return re.sub(r"[\W_]+", "", title.casefold())


class _Collector:
    """Takes links in order and keeps usable articles until each topic is full."""

    def __init__(self, date: str, web: Downloader):
        self.date = date
        self.web = web
        self.kept: list[Article] = []
        self.counts: Counter[str] = Counter()
        self.titles: set[str] = set()
        self.failures = 0

    def add(self, links: list[Link], topics: tuple[Topic, ...]) -> None:
        for link in links:
            topic = topic_for(link.url)
            if topic not in topics or self.counts[topic] >= CAPS[topic]:
                continue
            try:
                article = extract_article(self.web.get(link.url), link, self.date)
            except FetchError as error:
                self.failures += 1
                _warn(f"skipped {error}")
                continue
            if article is None or _title_key(article.title) in self.titles:
                continue
            self.titles.add(_title_key(article.title))
            self.counts[topic] += 1
            self.kept.append(article)

    def thin_topics(self) -> tuple[Topic, ...]:
        return tuple(topic for topic in MAIN_TOPICS if self.counts[topic] < THIN)


def _build(date: str, web: Downloader) -> NewsDay:
    def listing(url: str) -> str:
        return web.get(url, cached=False)

    collector = _Collector(date, web)
    collector.add(list_indian_express(date, listing), tuple(CAPS))
    if thin := collector.thin_topics():
        _warn(f"{date} is thin in {', '.join(thin)}; asking GDELT")
        try:
            collector.add(list_gdelt(date, listing), thin)
        except (FetchError, ValueError) as error:
            _warn(f"GDELT gave nothing: {error}")
    if not collector.kept:
        raise FetchError(f"no usable articles for {date} ({collector.failures} failed downloads)")
    return NewsDay(date=date, articles=sorted(collector.kept, key=lambda a: (a.topic, a.url)))


def write_index(day: NewsDay) -> Path:
    """The part of a day that goes into git: headlines and links, never article text."""
    path = INDEX_DIR / f"{day.date}.json"
    rows = [article.model_dump(include=INDEX_FIELDS) for article in day.articles]
    write_text(path, json.dumps(rows, indent=2, ensure_ascii=False) + "\n")
    return path


def load_day(date: str, *, refresh: bool = False) -> NewsDay:
    """That day's Indian news. The first call downloads it; later calls read the cache.

    A day that is not over yet is returned but not saved, so half a day is never frozen.
    """
    date = Date.fromisoformat(date).isoformat()
    today = _today()
    if date > today:
        raise ValueError(f"{date} has not happened yet")
    path = cache_path(date)
    if path.is_file() and not refresh:
        return NewsDay.model_validate_json(path.read_text(encoding="utf-8"))
    day = _build(date, Downloader(refresh=refresh))
    if date == today:
        _warn(f"{date} is not over, so it was not saved; fetch it again tomorrow")
        return day
    write_text(path, day.model_dump_json(indent=2))
    write_index(day)
    return day
