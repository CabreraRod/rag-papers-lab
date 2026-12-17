"""Small builders shared by several test files."""

ARTICLE = """<html><body><article><section class="ltx_section">
<h2 class="ltx_title">1 Intro</h2><div class="ltx_para"><p>Retrieval → finds passages</p></div>
</section></article></body></html>"""


def paper_entry(arxiv_id):
    return {
        "arxiv_id": arxiv_id,
        "version": 1,
        "title": "A title",
        "authors": ["Ana Pérez"],
        "license": "http://creativecommons.org/licenses/by/4.0/",
    }
