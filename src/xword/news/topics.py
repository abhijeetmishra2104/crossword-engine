"""Which topic a publisher's section belongs to. Data only, no model call."""

from collections.abc import Mapping, Sequence
from urllib.parse import urlsplit

from xword.types import Topic

MAIN_TOPICS: tuple[Topic, ...] = ("sports", "entertainment", "current_affairs")
DROPPED = "dropped"

INDIAN_EXPRESS: dict[str, str] = {
    "sports": "sports",
    "entertainment": "entertainment",
    "india": "current_affairs",
    "political-pulse": "current_affairs",
    "business": "current_affairs",
    "technology": "current_affairs",
    "world": "current_affairs",
    "explained": "current_affairs",
    "elections": "current_affairs",
    "cities": "other",
    "lifestyle": "other",
    "education": "other",
    "legal-news": "other",
    "trending": "other",
    "opinion": DROPPED,
    "horoscope": DROPPED,
    "photos": DROPPED,
    "videos": DROPPED,
    "web-stories": DROPPED,
    "brand": DROPPED,
}

THE_HINDU: dict[str, str] = {
    "sport": "sports",
    "entertainment": "entertainment",
    "news/national": "current_affairs",
    "news/international": "current_affairs",
    "business": "current_affairs",
    "sci-tech/technology": "current_affairs",
    "opinion": DROPPED,
    "crossword": DROPPED,
}

# The well-known Indian sites the GDELT fallback may use. They name sections in similar ways.
FALLBACK: dict[str, str] = {
    **INDIAN_EXPRESS,
    "sport": "sports",
    "cricket": "sports",
    "football": "sports",
    "movies": "entertainment",
    "television": "entertainment",
    "national": "current_affairs",
    "politics": "current_affairs",
    "economy": "current_affairs",
    "tech": "current_affairs",
}

TABLES: dict[str, Mapping[str, str]] = {
    "indianexpress.com": INDIAN_EXPRESS,
    "thehindu.com": THE_HINDU,
    "indiatoday.in": FALLBACK,
    "news18.com": FALLBACK,
    "deccanherald.com": FALLBACK,
    "theprint.in": FALLBACK,
    "tribuneindia.com": FALLBACK,
}

# Links with any of these in the address are never used.
DROPPED_MARKERS = (
    "live-updates",  # rolling pages mix many stories; the two score pages are the same thing
    "live-score",
    "live-cricket-score",
    "/sponsored/",
    "re-imagined",  # a year-end series about results that did not happen
    "2026-reimagined",
)


def domain_of(url: str) -> str:
    return urlsplit(url).netloc.lower().removeprefix("www.")


def section_of(url: str) -> str:
    """The publisher's section: the path without a leading "article" and without the page itself."""
    parts = [part for part in urlsplit(url).path.split("/") if part]
    if parts and parts[0] == "article":
        parts = parts[1:]
    if parts and parts[-1].endswith(".ece"):  # The Hindu: .../<slug>/article123.ece
        parts = parts[:-1]
    return "/".join(parts[:-1])


def _lookup(table: Mapping[str, str], segments: Sequence[str]) -> str:
    """The first path segment (or pair of segments) that the table knows."""
    for index, segment in enumerate(segments):
        pair = "/".join(segments[index : index + 2])
        if pair in table:
            return table[pair]
        if segment in table:
            return table[segment]
    return "other"


def topic_for(url: str) -> Topic | None:
    """The topic of a link, or None if links like it are never used."""
    if any(marker in url for marker in DROPPED_MARKERS):
        return None
    topic = _lookup(TABLES.get(domain_of(url), {}), section_of(url).split("/"))
    return None if topic == DROPPED else topic  # type: ignore[return-value]
