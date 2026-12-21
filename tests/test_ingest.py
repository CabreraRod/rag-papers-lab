from pathlib import Path

import pytest

from rag import ingest
from rag.ingest import download_html, extract_sections, load_sections
from rag.models import Paper

HTML = (Path(__file__).parent / "fixtures" / "paper.html").read_text(encoding="utf-8")
PAPER = Paper("2401.00001", 2, "t", ["a"], "http://creativecommons.org/licenses/by/4.0/")


def all_text(sections):
    return "\n".join(p for s in sections for p in s.paragraphs)


def test_extracts_abstract_and_sections_in_order():
    titles = [s.title for s in extract_sections(HTML, "x")]
    assert titles == ["Abstract", "1 Introduction", "2 Method", "2.1 Reranking"]


def test_paragraph_text_is_clean():
    introduction = extract_sections(HTML, "x")[1]
    assert introduction.paragraphs == [
        "Dense retrieval uses vectors, not words.",
        "First item Second item",
    ]


def test_skips_bibliography_and_appendix():
    text = all_text(extract_sections(HTML, "x"))
    assert "Reference entry" not in text and "Appendix text" not in text


def test_keeps_math_as_latex_and_tables_as_text():
    text = all_text(extract_sections(HTML, "x"))
    assert r"The score is \frac{a}{b}." in text
    assert "Recall | 0.81" in text
    assert "Table 1: Results" in text


def test_subsection_text_is_not_repeated_in_parent():
    assert all_text(extract_sections(HTML, "x")).count("Cross-encoders read both texts") == 1


def test_paper_without_sections_fails_with_its_id():
    with pytest.raises(ValueError, match="2401.00001"):
        extract_sections("<html><body><p>No HTML available</p></body></html>", "2401.00001")


def test_download_uses_cache(tmp_path, monkeypatch):
    requests = []
    monkeypatch.setattr(ingest, "_get", lambda url: requests.append(url) or HTML)
    first = download_html(PAPER, tmp_path)
    assert download_html(PAPER, tmp_path) == first
    assert first.read_text(encoding="utf-8") == HTML
    assert requests == ["https://arxiv.org/html/2401.00001v2"]


def test_load_sections_downloads_and_parses(tmp_path, monkeypatch):
    monkeypatch.setattr(ingest, "_get", lambda url: HTML)
    assert load_sections(PAPER, tmp_path) == extract_sections(HTML, "2401.00001")


def test_table_starts_with_caption_and_joins_its_header_rows():
    html = """<article><section class="ltx_section"><h2 class="ltx_title">1 Results</h2>
    <figure class="ltx_table"><table class="ltx_tabular">
    <thead class="ltx_thead"><tr class="ltx_tr"><th class="ltx_td">Method</th><th class="ltx_td">DL19</th></tr>
    <tr class="ltx_tr"><th class="ltx_td"></th><th class="ltx_td">mAP</th></tr></thead>
    <tbody><tr class="ltx_tr"><td class="ltx_td">BM25</td><td class="ltx_td">30.13</td></tr></tbody></table>
    <figcaption class="ltx_caption">Table 2: Scores.</figcaption></figure></section></article>"""
    [section] = extract_sections(html, "x")
    assert section.paragraphs == ["Table 2: Scores. Method | DL19 / | mAP; BM25 | 30.13"]


def test_hidden_descriptions_do_not_repeat_the_caption():
    html = """<article><section class="ltx_section"><h2 class="ltx_title">1 Results</h2>
    <figure><figcaption class="ltx_caption">Figure 4. Speed.<span class="ltx_acm_description ltx_nodisplay">Speed.</span>
    </figcaption></figure></section></article>"""
    assert extract_sections(html, "x")[0].paragraphs == ["Figure 4. Speed."]


def test_interrupted_download_leaves_no_file(tmp_path, monkeypatch):
    monkeypatch.setattr(ingest, "_get", lambda url: HTML)

    def fail(self, target):
        raise OSError("disk full")

    monkeypatch.setattr(Path, "replace", fail)
    with pytest.raises(OSError, match="disk full"):
        download_html(PAPER, tmp_path)
    assert list(tmp_path.glob("*.html")) == []
