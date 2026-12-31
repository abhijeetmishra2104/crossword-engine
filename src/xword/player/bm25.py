"""BM25 ranking: which notes share the most telling words with a clue."""

import math
import re
from collections import Counter
from collections.abc import Sequence

K1 = 1.5  # how quickly repeats of a word stop adding to the score
B = 0.75  # how strongly long texts are marked down


def tokenize(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", text.lower())


class BM25:
    def __init__(self, texts: Sequence[str]):
        self._counts = [Counter(tokenize(text)) for text in texts]
        self._lengths = [counts.total() for counts in self._counts]
        self._mean_length = sum(self._lengths) / len(texts) if texts else 0.0
        self._found_in = Counter(token for counts in self._counts for token in counts)

    def _idf(self, token: str) -> float:
        n = self._found_in[token]
        return math.log(1 + (len(self._counts) - n + 0.5) / (n + 0.5))

    def _score(self, query: list[str], index: int) -> float:
        counts = self._counts[index]
        damping = K1 * (1 - B + B * self._lengths[index] / (self._mean_length or 1))
        return sum(
            self._idf(token) * counts[token] * (K1 + 1) / (counts[token] + damping)
            for token in query
            if token in counts
        )

    def top(self, query: str, k: int) -> list[int]:
        """Indexes of the best k texts, best first. Texts sharing no word with the query are left
        out, and equal scores keep the order the texts came in."""
        tokens = sorted(set(tokenize(query)))  # sorted, so the sum is the same in every process
        scores = [self._score(tokens, index) for index in range(len(self._counts))]
        ranked = sorted(range(len(scores)), key=lambda index: -scores[index])
        return [index for index in ranked[:k] if scores[index] > 0]
