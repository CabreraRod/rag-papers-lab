"""Retrieval metrics computed against quoted evidence, not chunk ids.

Quotes keep their meaning when the chunking strategy changes; chunk ids do not.
"""

import math
import random
import re
import unicodedata
from statistics import fmean


def normalize(text: str) -> list[str]:
    """Lowercase words, without punctuation."""
    return re.findall(r"\w+", unicodedata.normalize("NFKC", text).lower())


def matches(chunk_text: str, quote: str) -> bool:
    """True when the chunk holds at least half of the quote as one unbroken run of words."""
    words = normalize(quote)
    if not words:
        return False
    needed = math.ceil(len(words) / 2)
    haystack = f" {' '.join(normalize(chunk_text))} "
    starts = range(len(words) - needed + 1)
    return any(f" {' '.join(words[i : i + needed])} " in haystack for i in starts)


def covered(ranked_texts: list[str], evidence: list[list[str]]) -> list[set[int]]:
    """For each rank, the evidence found there for the first time.

    Each piece of evidence is a list of quotes; any of them is enough.
    """
    seen: set[int] = set()
    result = []
    for text in ranked_texts:
        new = {i for i, quotes in enumerate(evidence) if i not in seen and _any(text, quotes)}
        seen |= new
        result.append(new)
    return result


def _any(text: str, quotes: list[str]) -> bool:
    return any(matches(text, quote) for quote in quotes)


def recall_at(cov: list[set[int]], n: int, k: int) -> float:
    return sum(len(new) for new in cov[:k]) / n


def mrr_at(ranked_texts: list[str], evidence: list[list[str]], k: int) -> float:
    for rank, text in enumerate(ranked_texts[:k], start=1):
        if any(_any(text, quotes) for quotes in evidence):
            return 1 / rank
    return 0.0


def ndcg_at(cov: list[set[int]], n: int, k: int) -> float:
    """Gain is the new evidence at each rank; the ideal finds one per rank."""
    gained = sum(len(new) / math.log2(rank + 1) for rank, new in enumerate(cov[:k], start=1))
    ideal = sum(1 / math.log2(rank + 1) for rank in range(1, min(n, k) + 1))
    return min(1.0, gained / ideal)


def bootstrap_ci(values: list[float], seed: int = 0, rounds: int = 10_000) -> tuple[float, float]:
    """95% interval for the mean, resampling questions with replacement."""
    rng = random.Random(seed)
    means = sorted(fmean(rng.choices(values, k=len(values))) for _ in range(rounds))
    return means[int(0.025 * rounds)], means[int(0.975 * rounds) - 1]
