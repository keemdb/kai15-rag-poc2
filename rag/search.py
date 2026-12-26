"""Keyword search (BM25 over Korean morphemes) and reciprocal rank fusion."""
import re
from functools import lru_cache

from kiwipiepy import Kiwi
from rank_bm25 import BM25Okapi

CONTENT_TAGS = ("NN", "NR", "SL", "SN", "XR", "VV", "VA")
AGE_RANGE = re.compile(r"(\d+)\s*[-~∼～–]\s*(\d+)")


@lru_cache(maxsize=1)
def _kiwi():
    return Kiwi()


def tokenize(text: str) -> list[str]:
    ranges = [f"{a}-{b}" for a, b in AGE_RANGE.findall(text)]
    return [t.form.lower() for t in _kiwi().tokenize(text) if t.tag.startswith(CONTENT_TAGS)] + ranges


class KeywordIndex:
    def __init__(self, hits):
        self.hits = hits
        self.bm25 = BM25Okapi([tokenize(h.content) for h in hits]) if hits else None

    def search(self, query: str, k: int):
        if not self.bm25:
            return []
        words = tokenize(query)
        scores = self.bm25.get_scores(words)
        order = sorted(range(len(self.hits)), key=lambda i: -scores[i])[:k]
        return [self.hits[i] for i in order if scores[i] != 0]


def rrf(rankings: list[list], k: int = 60) -> list:
    """Items ordered by the sum of 1/(k + rank) over all rankings."""
    scores = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, 1):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=lambda i: -scores[i])
