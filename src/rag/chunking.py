"""Split sections into chunks small enough to embed and cite."""

import re
from collections.abc import Callable

from rag.models import Chunk, Section

CountTokens = Callable[[str], int]


def chunk_sections(
    paper_id: str,
    sections: list[Section],
    count_tokens: CountTokens,
    max_tokens: int = 300,
    max_overlap: int = 60,
) -> list[Chunk]:
    """Pack whole paragraphs up to the limit, never crossing a section.

    A short closing paragraph is repeated at the start of the next chunk, so an
    idea that spans the cut can still be found.
    """
    chunks: list[Chunk] = []
    for section in sections:
        pieces = [
            piece
            for paragraph in section.paragraphs
            for piece in _split_paragraph(paragraph.strip(), count_tokens, max_tokens)
        ]
        for text in _pack(pieces, count_tokens, max_tokens, max_overlap):
            position = len(chunks)
            chunks.append(Chunk(f"{paper_id}:{position:04d}", paper_id, section.title, position, text))
    return chunks


def _pack(
    pieces: list[str], count_tokens: CountTokens, max_tokens: int, max_overlap: int
) -> list[str]:
    texts: list[str] = []
    current: list[str] = []
    for piece in pieces:
        if current and count_tokens("\n".join([*current, piece])) > max_tokens:
            texts.append("\n".join(current))
            bridge = current[-1]
            fits = count_tokens(f"{bridge}\n{piece}") <= max_tokens
            keep = len(current) > 1 and count_tokens(bridge) <= max_overlap and fits
            current = [bridge] if keep else []
        current.append(piece)
    if current:
        texts.append("\n".join(current))
    return texts


def _split_paragraph(text: str, count_tokens: CountTokens, max_tokens: int) -> list[str]:
    """Split, repeating a table's caption and header so its numbers keep their meaning."""
    if count_tokens(text) <= max_tokens:
        return [text]
    match = re.match(r"[^|]* \| .*?; ", text)
    if match:
        header, rows = match[0], text[match.end() :]
        notes: list[str] = []
        if count_tokens(header) > max_tokens // 2:  # keep one full copy, repeat a short one
            sentences = re.split(r"(?<=\.)\s+", header)
            notes = _split(" ".join(sentences[:-1]), count_tokens, max_tokens)
            header = " ".join([sentences[0], sentences[-1]]) if len(sentences) > 1 else header
        room = max_tokens - count_tokens(header)
        if room >= max_tokens // 2:
            return notes + [header + piece for piece in _split(rows, count_tokens, room)]
    return _split(text, count_tokens, max_tokens)


def _split(paragraph: str, count_tokens: CountTokens, max_tokens: int) -> list[str]:
    """Break a paragraph over the limit by sentence, then by word if needed."""
    if count_tokens(paragraph) <= max_tokens:
        return [paragraph]
    parts = re.split(r"(?<=[.!?;])\s+", paragraph)
    if len(parts) == 1:
        parts = paragraph.split()
    if len(parts) == 1:  # one unbroken string, such as a long URL or formula
        middle = len(paragraph) // 2
        parts = [paragraph[:middle], paragraph[middle:]]
        return [piece for part in parts for piece in _split(part, count_tokens, max_tokens)]
    parts = [piece for part in parts for piece in _split(part, count_tokens, max_tokens)]
    return _join(parts, count_tokens, max_tokens)


def _join(parts: list[str], count_tokens: CountTokens, max_tokens: int) -> list[str]:
    joined: list[str] = []
    current = ""
    for part in parts:
        candidate = f"{current} {part}".strip()
        if current and count_tokens(candidate) > max_tokens:
            joined.append(current)
            candidate = part
        current = candidate
    return [*joined, current] if current else joined
