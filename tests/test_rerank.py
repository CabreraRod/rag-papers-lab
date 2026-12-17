import pytest

from rag.models import Hit
from rag.rerank import Reranker

TEXTS = {"a": "short", "b": "a much longer text", "c": "medium text"}
HITS = [Hit("a", 0.9), Hit("b", 0.5), Hit("c", 0.1)]


class LengthModel:
    """Scores a pair by the length of its passage."""

    def __init__(self):
        self.pairs = []

    def predict(self, pairs, **options):
        self.pairs += pairs
        return [len(passage) for _, passage in pairs]


def test_reorders_without_adding_or_losing_chunks():
    model = LengthModel()
    ranked = Reranker("fake", model=model).rerank("why?", HITS, TEXTS)
    assert ranked == [Hit("b", 18.0), Hit("c", 11.0), Hit("a", 5.0)]
    assert model.pairs[0] == ("why?", "short")


def test_empty_hits_returns_empty_without_calling_model():
    model = LengthModel()
    assert Reranker("fake", model=model).rerank("why?", [], TEXTS) == []
    assert model.pairs == []


@pytest.mark.integration
def test_real_model_prefers_the_answer_to_a_spanish_question():
    texts = {
        "off": "Bananas are a good source of potassium.",
        "near": "Hybrid search was evaluated on two datasets.",
        "answer": "Chunks that are too large mix several topics and hurt retrieval precision.",
    }
    hits = [Hit("off", 3), Hit("near", 2), Hit("answer", 1)]
    ranked = Reranker().rerank("¿Qué pasa si los fragmentos son demasiado grandes?", hits, texts)
    assert ranked[0].chunk_id == "answer"
