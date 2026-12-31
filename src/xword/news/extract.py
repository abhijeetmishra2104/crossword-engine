"""Turn one article page into an `Article`, or None if it is not usable for the day."""

import hashlib
import json
import re
import warnings
from datetime import datetime

from xword.config import TIMEZONE
from xword.news.sources import Link
from xword.news.topics import topic_for
from xword.types import Article

MIN_WORDS = 120
MAX_WORDS = 900

# Embedded posts: other people's words, often in another language, cut off by links.
EMBEDS = ["//blockquote[contains(@class, 'twitter-tweet') or contains(@class, 'instagram-media')]"]

BOILERPLATE = re.compile(
    r"""
    ^(also|must|don['’]t\ miss)\s*(,\s*)?(read|watch|see)?\b\s*[|:\-–—]   # ALSO READ | another story
    | ^(also\ read|must\ read|read\ more|read\ also|read\ here|recommended)\b
    | ^read\s*[|:]
    | ^[^|]{3,60}\s\|\s\S                      # EXPLAINED | another story
    | ^click\ here\b | \bclick\ here\ (to|for)\b
    | \bread\ more$                            # the author's biography, cut short
    | ^stay\ updated\ with\b
    | \b(subscribe|sign\ up)\ (to|for|now|here)\b.{0,80}\b(newsletter|channel|premium|subscription|updates)\b
    | \bfollow\ us\ on\b
    | \bjoin\ (us|our)\b.{0,40}\b(whatsapp|telegram)\b
    | ^(story\ continues\ below|advertisement\b)
    | ^\(?(photo|image|file\ photo|express\ photo|source)(\ (credit|by))?\s*[:)]
    | \bt\.co/ | pic\.twitter\.com
    | ^[—–-]\ .+\(@\w+\)                       # the signature under a post
    | ^disclaimer\s*: | ^click\ for\ more\b | ^alt\ hl\s*:
    | ^written\ by\ \S+(\ \S+){0,4}$
    | ^\(?with\ (\w+\ )?(inputs?\b.{0,60}|pti|ani|reuters|ap)\)?\.?$
    | ^\(?(the\ (writer|author)|[A-Z]\w+\ [A-Z]\w+)\ i[sn]\ an\ intern\b
    """,
    re.IGNORECASE | re.VERBOSE,
)


def clean_text(text: str) -> str:
    kept = []
    in_tags = False
    for line in (re.sub(r"\s+", " ", line).strip() for line in text.splitlines()):
        if re.fullmatch(r"(- )?tags:", line, re.IGNORECASE):
            in_tags = True  # the page's keyword list follows, one "- keyword" a line
            continue
        in_tags = in_tags and line.startswith("- ")
        if line and not in_tags and not BOILERPLATE.search(line):
            kept.append(line)
    return "\n".join(kept)


def trim_words(text: str, limit: int = MAX_WORDS) -> str:
    """At most `limit` words, ending at the end of a sentence when there is one."""
    words = list(re.finditer(r"\S+", text))
    if len(words) <= limit:
        return text
    cut = text[: words[limit - 1].end()]
    ends = [match.end() for match in re.finditer(r"[.!?][\"'”’)]*(?=\s|$)", cut)]
    return cut[: ends[-1]] if ends else cut


def ist_date(stamp: str) -> str | None:
    """The Indian date of a timestamp. One without a zone is already Indian time."""
    try:
        moment = datetime.fromisoformat(stamp.strip())
    except ValueError:
        return None
    if moment.tzinfo is not None:
        moment = moment.astimezone(TIMEZONE)
    return moment.date().isoformat()


def published_date(html: str, fallback: str | None) -> str | None:
    """The page's own publishing time. The meta tag comes first: Indian Express repeats the time in
    its JSON-LD with a wrong "Z" zone."""
    tag = re.search(r"<meta[^>]*article:published_time[^>]*>", html)
    stamps = re.findall(r'content=["\']([^"\']+)', tag.group()) if tag else []
    stamps += re.findall(r'"datePublished"\s*:\s*"([^"]+)"', html)[:1]
    stamps += [fallback] if fallback else []
    return next((day for day in map(ist_date, stamps) if day), None)


def is_usable_page(html: str) -> bool:
    """False for rolling live pages and for stories the publisher marks as subscribers only."""
    return not re.search(r'"@type"\s*:\s*"LiveBlogPosting"', html) and not re.search(
        r'"isAccessibleForFree"\s*:\s*"?false', html, re.IGNORECASE
    )


def extract_article(html: str, link: Link, day: str) -> Article | None:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # urllib3 complains about a proxy extra nobody uses here
        import trafilatura  # slow to import, and every `xword` command loads this package

    topic = topic_for(link.url)
    if topic is None or not is_usable_page(html):
        return None
    raw = trafilatura.extract(
        html,
        output_format="json",
        with_metadata=True,
        include_comments=False,
        include_tables=False,
        prune_xpath=EMBEDS,
    )
    if not raw:
        return None
    page = json.loads(raw)
    title = re.sub(r"\s+", " ", page.get("title") or "").strip()
    text = clean_text(page.get("text") or "")
    if not title or len(text.split()) < MIN_WORDS:
        return None
    if published_date(html, page.get("date")) != day:
        return None
    return Article(
        id=hashlib.sha1(link.url.encode()).hexdigest()[:12],
        url=link.url,
        title=title,
        published_date=day,
        topic=topic,
        section=link.section,
        source=link.source,
        text=trim_words(text),
    )
