"""Where a day's article links come from.

The Hindu's dated sitemap is not used: its robots.txt disallows /sitemap/archive for everyone.
"""

import json
import re
import xml.etree.ElementTree as ET
from collections.abc import Callable
from datetime import UTC, date, datetime, time, timedelta
from typing import NamedTuple
from urllib.parse import urlencode

from xword.config import TIMEZONE
from xword.news.topics import TABLES, domain_of, section_of

Get = Callable[[str], str]  # url -> body


class Link(NamedTuple):
    url: str
    section: str
    source: str


def make_link(url: str) -> Link:
    return Link(url, section_of(url), domain_of(url))


def indian_express_url(day: str) -> str:
    year, month, dom = day.split("-")
    return f"https://indianexpress.com/sitemap.xml?yyyy={year}&mm={month}&dd={dom}"


def parse_sitemap(xml: str) -> list[str]:
    """Page addresses in file order. Image and video addresses inside an entry are ignored."""
    urls = []
    for entry in ET.fromstring(xml.encode()):
        loc = next((child for child in entry if child.tag.rpartition("}")[2] == "loc"), None)
        if loc is not None and loc.text:
            urls.append(loc.text.strip())
    return urls


def list_indian_express(day: str, get: Get) -> list[Link]:
    # A real article ends in its number; pages such as /article/trending/trending-in-india/ are lists.
    urls = [url for url in parse_sitemap(get(indian_express_url(day))) if re.search(r"-\d+/?$", url)]
    return [make_link(url) for url in dict.fromkeys(urls)]


def gdelt_url(day: str) -> str:
    start = datetime.combine(date.fromisoformat(day), time(), TIMEZONE).astimezone(UTC)
    end = start + timedelta(days=1, seconds=-1)
    query = {
        "query": "sourcecountry:IN sourcelang:english",
        "mode": "artlist",
        "maxrecords": 250,
        "format": "json",
        "startdatetime": f"{start:%Y%m%d%H%M%S}",
        "enddatetime": f"{end:%Y%m%d%H%M%S}",
    }
    return f"https://api.gdeltproject.org/api/v2/doc/doc?{urlencode(query)}"


def list_gdelt(day: str, get: Get) -> list[Link]:
    """The last resort for a thin day, kept to the well-known sites in the topic tables."""
    found = json.loads(get(gdelt_url(day)), strict=False).get("articles", [])
    urls = dict.fromkeys(item["url"] for item in found if item.get("url"))
    return [link for link in map(make_link, urls) if link.source in TABLES]
