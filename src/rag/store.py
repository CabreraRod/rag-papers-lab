"""Chunks and their vectors in Postgres with pgvector."""

import os

import numpy as np
import psycopg
from dotenv import dotenv_values
from pgvector.psycopg import register_vector

from rag.models import Chunk, Hit

DEFAULT_DSN = "postgresql://rag:local-dev-only@127.0.0.1:5433/rag"

SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS chunks (
    id text PRIMARY KEY,
    paper_id text NOT NULL,
    section text NOT NULL,
    position integer NOT NULL,
    text text NOT NULL,
    embedding vector(384) NOT NULL
);
CREATE TABLE IF NOT EXISTS index_info (has_context boolean NOT NULL);
"""


def database_url() -> str:
    """The environment wins over a `.env` file in the current folder."""
    name = "RAG_DATABASE_URL"
    return os.environ.get(name) or dotenv_values(".env").get(name) or DEFAULT_DSN


class Store:
    def __init__(self, dsn: str | None = None):
        try:
            self._connection = psycopg.connect(dsn or database_url(), autocommit=True, connect_timeout=5)
        except psycopg.OperationalError as error:
            raise RuntimeError(
                f"cannot connect to Postgres: {' '.join(str(error).split())} "
                "If it is not running, open Docker and run: docker compose up -d. "
                "If you changed the password, set RAG_DATABASE_URL in .env to match."
            ) from error
        self._connection.execute(SCHEMA)
        register_vector(self._connection)

    def __enter__(self) -> "Store":
        return self

    def __exit__(self, *exception: object) -> None:
        self._connection.close()

    def replace_all(self, chunks: list[Chunk], vectors: np.ndarray, context: bool = False) -> None:
        """Swap the whole index in one transaction, so a failure changes nothing.

        `context` says whether the vectors also cover the paper title and section.
        """
        rows = [
            (c.id, c.paper_id, c.section, c.position, c.text, vector)
            for c, vector in zip(chunks, vectors, strict=True)
        ]
        with self._connection.transaction(), self._connection.cursor() as cursor:
            cursor.execute("DELETE FROM chunks")
            cursor.executemany("INSERT INTO chunks VALUES (%s, %s, %s, %s, %s, %s)", rows)
            cursor.execute("DELETE FROM index_info")
            cursor.execute("INSERT INTO index_info VALUES (%s)", (context,))

    def has_context(self) -> bool:
        row = self._connection.execute("SELECT has_context FROM index_info").fetchone()
        return bool(row and row[0])

    def all_chunks(self) -> list[Chunk]:
        rows = self._connection.execute(
            "SELECT id, paper_id, section, position, text FROM chunks ORDER BY id"
        )
        return [Chunk(*row) for row in rows]

    def all_vectors(self) -> np.ndarray:
        """One row per chunk, in the order of `all_chunks`."""
        rows = self._connection.execute("SELECT embedding FROM chunks ORDER BY id")
        return np.array([row[0].to_numpy() for row in rows], dtype=np.float32)

    def search(self, vector: np.ndarray, k: int) -> list[Hit]:
        """Exact cosine search; a few thousand chunks need no approximate index."""
        rows = self._connection.execute(
            "SELECT id, 1 - (embedding <=> %(v)s) FROM chunks ORDER BY embedding <=> %(v)s, id LIMIT %(k)s",
            {"v": np.asarray(vector, dtype=np.float32), "k": k},
        )
        return [Hit(chunk_id, score) for chunk_id, score in rows]
