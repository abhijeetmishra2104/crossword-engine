"""Comparing words and sentences the way the source checks need."""

import re
import unicodedata
from functools import lru_cache
from pathlib import Path

STOPLIST = Path(__file__).with_name("stoplist.txt")
_DASHES = dict.fromkeys(map(ord, "‐‑‒–—―"), "-")
_QUOTES = re.compile(r"[\"'`´‘’‚‛“”„‟]")


def fold(text: str) -> str:
    """Lower case without accents, so BEYONCE is found in "Beyoncé"."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()


def has_word(text: str, answer: str) -> bool:
    """True if the answer stands in the text as a whole word."""
    return re.search(rf"(?<![a-z0-9]){re.escape(fold(answer))}(?![a-z0-9])", fold(text)) is not None


def is_initials(text: str, answer: str) -> bool:
    """True if the text only ever writes the answer in capitals, as it does NMC."""
    seen = re.findall(rf"(?<![A-Za-z0-9]){re.escape(answer)}(?![A-Za-z0-9])", text, re.I)
    return bool(seen) and all(word == answer for word in seen)


def flat(text: str) -> str:
    """Text for comparing quotations: spacing, quote marks and kinds of dash do not count."""
    return " ".join(_QUOTES.sub("", fold(text).translate(_DASHES)).split())


def tokens(text: str) -> list[str]:
    """The words of a text, folded. A possessive "'s" is dropped."""
    return re.findall(r"[a-z0-9]+", re.sub(r"['’]s\b", "", fold(text)))


@lru_cache(maxsize=1)
def _sections() -> dict[str, frozenset[str]]:
    found: dict[str, set[str]] = {}
    for line in STOPLIST.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            words = found.setdefault(line.removeprefix("#").strip(), set())
        else:
            words.update(line.split())
    return {name: frozenset(words) for name, words in found.items()}


def stop_words() -> frozenset[str]:
    """Words too common to make an answer."""
    return frozenset().union(*_sections().values()) - illness_words()


def illness_words() -> frozenset[str]:
    """Illness and suffering: in the news these are always somebody's, so never an answer."""
    return _sections()["illness and suffering"]


def content_words(text: str) -> list[str]:
    """The words that carry meaning, with a plural "s" dropped so that forms compare equal."""
    skip = _sections()["function words"]
    return [
        word[:-1] if len(word) > 3 and word.endswith("s") else word
        for word in tokens(text) if len(word) > 1 and word not in skip
    ]


def is_only_a_date(text: str) -> bool:
    """True if nothing but dates and numbers is left once the function words are gone."""
    skip = _sections()["function words"] | _sections()["calendar"] | _sections()["numbers"]
    return not [w for w in tokens(text) if len(w) > 1 and w not in skip and not w[0].isdigit()]
