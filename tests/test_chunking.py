import re

from rag.chunking import chunk_sections
from rag.models import Section


def words(text):
    return len(text.split())


SENTENCES = [f"Sentence number {i} has exactly ten words inside it okay." for i in range(70)]
ONE_PARAGRAPH = Section("A", [" ".join(SENTENCES)])
LONG = [ONE_PARAGRAPH, Section("B", [f"p{i} " * 90 for i in range(8)])]


def test_no_chunk_exceeds_limit():
    assert all(words(c.text) <= 300 for c in chunk_sections("p", LONG, words))


def test_chunks_never_mix_sections():
    chunks = chunk_sections("p", [Section("A", ["alpha"]), Section("B", ["beta"])], words)
    assert [(c.section, c.text) for c in chunks] == [("A", "alpha"), ("B", "beta")]


def test_paragraphs_are_packed_together_until_the_limit():
    section = Section("A", ["a " * 140, "b " * 140, "c " * 140])
    assert [set(c.text.split()) for c in chunk_sections("p", [section], words)] == [{"a", "b"}, {"c"}]


def test_short_last_paragraph_is_repeated_in_next_chunk():
    section = Section("A", ["a " * 200, "short bridge", "b " * 200])
    first, second = chunk_sections("p", [section], words)
    assert first.text.endswith("short bridge") and second.text.startswith("short bridge")


def test_overlap_is_dropped_when_it_would_exceed_the_limit():
    section = Section("A", ["a " * 200, "bridge " * 50, "b " * 290])
    first, second = chunk_sections("p", [section], words)
    assert set(second.text.split()) == {"b"}


def test_long_paragraph_is_split_by_sentence_without_losing_text():
    chunks = chunk_sections("p", [ONE_PARAGRAPH], words)
    found = [s for c in chunks for s in re.split(r"(?<=\.)\s+", c.text)]
    assert set(SENTENCES) <= set(found)


def test_single_sentence_over_the_limit_is_split_by_words():
    numbers = [str(i) for i in range(700)]
    chunks = chunk_sections("p", [Section("A", [" ".join(numbers)])], words)
    assert " ".join(c.text for c in chunks).split() == numbers
    assert all(words(c.text) <= 300 for c in chunks)


def test_ids_and_positions_are_sequential():
    chunks = chunk_sections("p", LONG, words)
    assert [c.id for c in chunks][:2] == ["p:0000", "p:0001"]
    assert [c.position for c in chunks] == list(range(len(chunks)))


def test_unbroken_string_over_the_limit_is_split_even_between_words():
    text = "see " + "x" * 1000 + " now"
    chunks = chunk_sections("p", [Section("A", [text])], len)
    assert all(len(c.text) <= 300 for c in chunks)
    assert "".join("".join(c.text.split()) for c in chunks) == text.replace(" ", "")
