"""BM25 keyword search, kept in memory."""

import math
import re
import unicodedata
from collections import Counter, defaultdict

from rag.models import Chunk, Hit

_TOKEN = re.compile(r"\w+(?:[-@.]\w+)*")


def tokenize(text: str) -> list[str]:
    """Lowercase words, keeping terms such as nDCG@10, re-ranking and GPT-3.5 whole."""
    return _TOKEN.findall(unicodedata.normalize("NFKC", text).lower())


class BM25:
    def __init__(self, chunks: list[Chunk], k1: float = 1.2, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self._lengths: dict[str, int] = {}
        self._postings: dict[str, dict[str, int]] = defaultdict(dict)  # term -> chunk -> count
        for chunk in chunks:
            tokens = tokenize(chunk.text)
            self._lengths[chunk.id] = len(tokens)
            for term, count in Counter(tokens).items():
                self._postings[term][chunk.id] = count
        self._mean_length = sum(self._lengths.values()) / len(chunks) if chunks else 0.0

    def search(self, query: str, k: int) -> list[Hit]:
        scores: dict[str, float] = defaultdict(float)
        for term in tokenize(query):
            postings = self._postings.get(term, {})
            idf = math.log(1 + (len(self._lengths) - len(postings) + 0.5) / (len(postings) + 0.5))
            for chunk_id, count in postings.items():
                length = self._lengths[chunk_id] / self._mean_length
                saturation = count + self.k1 * (1 - self.b + self.b * length)
                scores[chunk_id] += idf * count * (self.k1 + 1) / saturation
        ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
        return [Hit(chunk_id, score) for chunk_id, score in ranked[:k]]
