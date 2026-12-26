import os

import numpy as np
import pytest

from rag.models import Chunk
from rag.store import DEFAULT_DSN, Store, database_url

TEST_DSN = os.environ.get("RAG_TEST_DATABASE_URL", DEFAULT_DSN + "_test")
CHUNKS = [Chunk(f"p:{i:04d}", "p", "Sección", i, f"text {i}") for i in range(3)]


def vector(*values):
    return np.array([*values, *[0.0] * (384 - len(values))])


VECTORS = np.array([vector(1, 0), vector(0.8, 0.6), vector(0, 1)])


@pytest.fixture
def store():
    with Store(TEST_DSN) as store:
        store.replace_all(CHUNKS, VECTORS)
        yield store


@pytest.mark.integration
def test_search_orders_by_cosine_similarity(store):
    hits = store.search(vector(1, 0), k=2)
    assert [h.chunk_id for h in hits] == ["p:0000", "p:0001"]
    assert [h.score for h in hits] == pytest.approx([1.0, 0.8], abs=1e-5)


@pytest.mark.integration
def test_chunks_are_read_back_identical(store):
    assert store.all_chunks() == CHUNKS
    assert np.allclose(store.all_vectors(), VECTORS)


@pytest.mark.integration
def test_indexing_twice_does_not_duplicate(store):
    store.replace_all(CHUNKS, VECTORS)
    assert len(store.all_chunks()) == len(CHUNKS)


@pytest.mark.integration
def test_failed_indexing_keeps_the_previous_chunks(store):
    with pytest.raises(Exception):
        store.replace_all([CHUNKS[0], CHUNKS[0]], VECTORS[:2])  # duplicate id
    assert store.all_chunks() == CHUNKS


def test_database_off_explains_how_to_start_it():
    with pytest.raises(RuntimeError, match="docker compose up -d"):
        Store("postgresql://localhost:1/none")


def test_connection_error_keeps_the_real_cause():
    with pytest.raises(RuntimeError, match="(?i)port 1 .*RAG_DATABASE_URL"):
        Store("postgresql://localhost:1/none")


def test_database_url_comes_from_the_env_file(tmp_path, monkeypatch):
    monkeypatch.delenv("RAG_DATABASE_URL", raising=False)
    (tmp_path / ".env").write_text("RAG_DATABASE_URL=postgresql://from-env-file/rag\n")
    monkeypatch.chdir(tmp_path)
    assert database_url() == "postgresql://from-env-file/rag"


@pytest.mark.integration
def test_store_remembers_whether_the_vectors_include_context(store):
    assert store.has_context() is False
    store.replace_all(CHUNKS, VECTORS, context=True)
    assert store.has_context() is True
    assert store.all_chunks() == CHUNKS
