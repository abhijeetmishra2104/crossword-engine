"""`xword fetch`: download and cache news days."""

import argparse
from collections import Counter

from xword.config import get_settings
from xword.news.day import INDEX_DIR, cache_path, load_day, write_index
from xword.news.fetch import FetchError
from xword.news.topics import MAIN_TOPICS
from xword.types import NewsDay

MIN_PER_TOPIC = 6


def summary(day: NewsDay) -> str:
    topics = Counter(article.topic for article in day.articles)
    sources = Counter(article.source for article in day.articles)
    counts = "  ".join(f"{topic} {topics[topic]}" for topic in (*MAIN_TOPICS, "other"))
    return f"{day.date}  {counts}  | {', '.join(f'{s} {n}' for s, n in sources.most_common())}"


def thin_topics(day: NewsDay) -> list[str]:
    topics = Counter(article.topic for article in day.articles)
    return [topic for topic in MAIN_TOPICS if topics[topic] < MIN_PER_TOPIC]


def _fetch(args: argparse.Namespace) -> int:
    settings = get_settings()
    failed = False
    for date in args.dates or sorted({*settings.valid_dates, *settings.train_dates}):
        try:
            day = load_day(date, refresh=args.refresh)
        except (FetchError, ValueError) as error:
            print(f"{date}  FAILED: {error}")
            failed = True
            continue
        thin = thin_topics(day)
        failed |= bool(thin)
        print(summary(day) + (f"  TOO FEW: {', '.join(thin)}" if thin else ""), flush=True)
        # The cache is shared by every worktree, so the index may be missing from this one.
        if cache_path(day.date).is_file() and not (INDEX_DIR / f"{day.date}.json").is_file():
            write_index(day)
    return int(failed)


def register(subparsers) -> None:
    parser = subparsers.add_parser("fetch", help="download and cache news days")
    parser.add_argument("--dates", nargs="+", metavar="D", help="YYYY-MM-DD; default: all in settings")
    parser.add_argument("--refresh", action="store_true", help="download again even if cached")
    parser.set_defaults(func=_fetch)
