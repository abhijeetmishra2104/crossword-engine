from pathlib import Path

import pytest


@pytest.fixture(scope="session")
def news_words() -> list[str]:
    """300 different news-like words of 3 to 9 letters."""
    return (Path(__file__).parent / "words.txt").read_text().split()


@pytest.fixture(scope="session")
def pool40() -> list[str]:
    """The size of pool a real day of news gives, with lengths from 3 to 9."""
    return """
        TRAILER WICKET ALBUM BUDGET MEDAL MERGER ACTOR SINGER KOHLI SENSEX
        RUPEE STUMPS INNINGS BOWLER GOAL STRIKER LEAGUE FINAL CUP FILM
        SONG AWARD OSCAR DIRECTOR BOXOFFICE TEASER CONCERT MINISTER ELECTION BILL
        COURT TARIFF EXPORT STARTUP INFLATION MODI DELHI MUMBAI CENTURY OPENER
    """.split()
