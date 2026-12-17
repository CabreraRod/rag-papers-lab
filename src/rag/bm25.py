"""BM25 keyword search, kept in memory."""

import math
import re
import unicodedata
from collections import Counter, defaultdict

from rag.models import Chunk, Hit

_TOKEN = re.compile(r"\w+(?:[-@.]\w+)*")

# Words that carry no topic. Spanish ones matter most: "al" and "de" would
# otherwise match "et al." and "de Jong" in English papers.
STOPWORDS = frozenset(
    """
    a al algo ante aunque como con cual cuál cuales cuáles cuando cuándo cuanto cuánto de del desde
    donde dónde e el él ella en entre era eran es esa ese eso esta está están este esto fue ha han
    hasta hay la las le les lo los más me mi muy ni no nos o otra otro para pero por porque que qué
    quien quién se ser si sí sin sobre son su sus también tan tanto te tiene tienen u un una uno y ya
    about an and any are as at be been but by can could did do does for from had has have how if in
    into is it its of on or our should so than that the their them then there these they this those to
    was we were what when where which while who why will with would you your
    """.split()
)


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
            if term in STOPWORDS:
                continue
            postings = self._postings.get(term, {})
            idf = math.log(1 + (len(self._lengths) - len(postings) + 0.5) / (len(postings) + 0.5))
            for chunk_id, count in postings.items():
                length = self._lengths[chunk_id] / self._mean_length
                saturation = count + self.k1 * (1 - self.b + self.b * length)
                scores[chunk_id] += idf * count * (self.k1 + 1) / saturation
        ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
        return [Hit(chunk_id, score) for chunk_id, score in ranked[:k]]
