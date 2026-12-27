"""Types shared by every stage of the pipeline."""

from dataclasses import dataclass, field
from typing import Literal

Kind = Literal["concept", "exact", "comparison", "unanswerable"]
Split = Literal["dev", "test", "dev2", "test2", "unanswerable"]  # test and test2 are held out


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


@dataclass(frozen=True)
class Evidence:
    """One fact the answer needs. Papers repeat themselves, so other quotes may state it too."""

    paper_id: str
    quote: str
    alternatives: list["Evidence"] = field(default_factory=list)

    @property
    def quotes(self) -> list[str]:
        return [self.quote, *(other.quote for other in self.alternatives)]


@dataclass(frozen=True)
class Question:
    id: str
    kind: Kind
    split: Split
    text: dict[str, str]
    evidence: list[Evidence]
    reviewed: bool
