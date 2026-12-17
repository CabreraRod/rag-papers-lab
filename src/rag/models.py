"""Types shared by every stage of the pipeline."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Paper:
    arxiv_id: str
    version: int
    title: str
    authors: list[str]
    license: str


@dataclass(frozen=True)
class Section:
    title: str
    paragraphs: list[str]


@dataclass(frozen=True)
class Chunk:
    id: str
    paper_id: str
    section: str
    position: int
    text: str


@dataclass(frozen=True)
class Hit:
    chunk_id: str
    score: float
