import numpy as np
import pytest

from rag.embeddings import Embedder


class FakeModel:
    def __init__(self):
        self.seen = []

    def encode(self, texts, **options):
        self.seen += texts
        return np.ones((len(texts), 2))


def test_queries_and_passages_get_the_prefixes_e5_was_trained_with():
    model = FakeModel()
    embedder = Embedder("fake", model=model)
    embedder.embed_query("hola")
    embedder.embed_passages(["uno", "dos"])
    assert model.seen == ["query: hola", "passage: uno", "passage: dos"]


@pytest.fixture(scope="module")
def embedder():
    return Embedder()


@pytest.mark.integration
def test_vectors_are_normalized_384(embedder):
    vector = embedder.embed_query("hola")
    assert vector.shape == (384,)
    assert np.linalg.norm(vector) == pytest.approx(1, abs=1e-3)


@pytest.mark.integration
def test_spanish_question_is_closest_to_its_english_answer(embedder):
    query = embedder.embed_query("¿Cómo recupero mi contraseña?")
    passages = embedder.embed_passages(["Bananas are rich in potassium.", "Steps to reset your password."])
    assert np.argmax(passages @ query) == 1


@pytest.mark.integration
def test_count_tokens_ignores_special_tokens(embedder):
    assert embedder.count_tokens("") == 0
    assert embedder.count_tokens("retrieval") >= 1
