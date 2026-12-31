"""Listing links and the topic table."""

import json
from pathlib import Path

import pytest

from xword.news.sources import (
    gdelt_url,
    indian_express_url,
    list_gdelt,
    list_indian_express,
    parse_sitemap,
)
from xword.news.topics import topic_for

SAMPLES = Path(__file__).parent / "samples"
IE = "https://indianexpress.com"


def test_indian_express_links_and_sections():
    asked = []

    def get(url: str) -> str:
        asked.append(url)
        return (SAMPLES / "sitemap.xml").read_text()

    links = list_indian_express("2026-12-28", get)
    assert asked == [f"{IE}/sitemap.xml?yyyy=2026&mm=12&dd=28"] == [indian_express_url("2026-12-28")]
    assert len(links) == 9  # ten entries, one of which is a list page without a story number
    assert [link.section for link in links[:5]] == [
        "sports/chess",
        "india",
        "lifestyle/feelings",
        "cities/pune",
        "entertainment/bollywood",
    ]
    assert {link.source for link in links} == {"indianexpress.com"}


def test_sitemap_ignores_image_addresses():
    urls = parse_sitemap((SAMPLES / "sitemap.xml").read_text())
    assert len(urls) == 10
    assert not any("images." in url for url in urls)


@pytest.mark.parametrize(
    ("url", "topic"),
    [
        (f"{IE}/article/sports/chess/pranav-praggnanandhaa-world-rapid-champion-11024700/", "sports"),
        (f"{IE}/article/entertainment/bollywood/apoorva-lakhia-reacts-11024376/", "entertainment"),
        (f"{IE}/article/india/seven-naga-men-killed-in-manipur-11024696/", "current_affairs"),
        (f"{IE}/article/political-pulse/rahul-gandhi-akhilesh-yadav-11024190/", "current_affairs"),
        (f"{IE}/article/explained/explained-global/sheikh-hasina-return-11024564/", "current_affairs"),
        (f"{IE}/article/technology/artificial-intelligence/some-story-11024001/", "current_affairs"),
        (f"{IE}/article/cities/pune/more-buses-11024671/", "other"),
        (f"{IE}/article/express-sunday-eye/a-sport-story-11020001/", "other"),
        (f"{IE}/article/opinion/columns/a-column-11024002/", None),
        (f"{IE}/videos/explained/indias-bullet-train-9-years-later/", None),
        (f"{IE}/article/world/us-israel-iran-war-live-updates-trump-11023347/", None),
        (f"{IE}/article/sports/tennis/zverev-no-1-2026-re-imagined-11022464/", None),
        (f"{IE}/article/technology/sponsored/a-phone-11022465/", None),
        ("https://www.thehindu.com/sport/cricket/a-match/article71861334.ece", "sports"),
        ("https://www.thehindu.com/news/national/kerala/a-story/article71861335.ece", "current_affairs"),
        ("https://www.thehindu.com/sci-tech/technology/a-chip/article71861336.ece", "current_affairs"),
        ("https://www.thehindu.com/news/cities/chennai/a-flyover/article71862291.ece", "other"),
        ("https://www.thehindu.com/opinion/editorial/a-view/article71862292.ece", None),
        ("https://www.indiatoday.in/movies/bollywood/story/a-film-2850001-2026-12-28", "entertainment"),
    ],
)
def test_topic_table(url, topic):
    assert topic_for(url) == topic


def test_gdelt_covers_the_indian_day_and_keeps_known_sites_only():
    url = gdelt_url("2026-12-28")
    assert "startdatetime=20261227183000" in url and "enddatetime=20261228182959" in url
    reply = {
        "articles": [
            {"url": "https://www.deccanherald.com/sports/cricket/a-match-3850001"},
            {"url": "https://www.unknown-aggregator.example/sports/a-match-1"},
            {"url": "https://www.deccanherald.com/sports/cricket/a-match-3850001"},
        ]
    }
    links = list_gdelt("2026-12-28", lambda _: json.dumps(reply))
    assert [(link.source, link.section) for link in links] == [("deccanherald.com", "sports/cricket")]
