"""Download arXiv HTML and turn it into clean sections."""

import time
import urllib.request
from collections.abc import Iterator
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag

from rag.corpus import REQUEST_DELAY_SECONDS, USER_AGENT
from rag.models import Paper, Section

SKIPPED_SECTIONS = {"ltx_bibliography", "ltx_appendix", "ltx_acknowledgements"}
NOISE = ".ltx_note, .ltx_nodisplay, .ltx_ERROR, .ltx_listing_data, script, style"
BLOCKS = ["p", "li", "div", "figcaption", "dt", "dd"]


def load_sections(paper: Paper, cache_dir: Path) -> list[Section]:
    html = download_html(paper, cache_dir).read_text(encoding="utf-8")
    return extract_sections(html, paper.arxiv_id)


def download_html(paper: Paper, cache_dir: Path) -> Path:
    name = f"{paper.arxiv_id}v{paper.version}"
    path = Path(cache_dir) / f"{name}.html"
    if not path.exists():
        html = _get(f"https://arxiv.org/html/{name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix(".part")  # a file cut short must never look complete
        partial.write_text(html, encoding="utf-8", newline="")
        partial.replace(path)
    return path


def extract_sections(html: str, paper_id: str) -> list[Section]:
    soup = BeautifulSoup(html, "html.parser")
    root = soup.find("article")
    if root is None:
        raise ValueError(f"{paper_id}: the page has no article")
    _simplify(soup, root)

    abstract = root.find(class_="ltx_abstract")
    sections = [Section("Abstract", list(_paragraphs(abstract)))] if abstract else []
    body = list(_sections(root))
    if not body:
        raise ValueError(f"{paper_id}: no sections found in the HTML")
    return sections + body


def _simplify(soup: BeautifulSoup, root: Tag) -> None:
    """Replace markup whose plain text would be noise or unreadable."""
    for node in root.select(NOISE):
        node.decompose()
    for math in root.find_all("math"):
        math.replace_with(soup.new_string(math.get("alttext", "")))
    for table in reversed(root.select(".ltx_tabular")):  # innermost first
        table.replace_with(soup.new_string(_table_text(table)))
    for figure in root.find_all("figure"):
        caption = figure.find("figcaption", recursive=False)
        if caption:
            figure.insert(0, caption.extract())
    for block in root.find_all(BLOCKS):
        block.append(NavigableString(" "))  # keeps neighbouring blocks apart


def _table_text(table: Tag) -> str:
    """Rows separated by "; ". Header rows share the first one, joined by " / "."""
    header, body = [], []
    for row in table.select(".ltx_tr"):
        cells = [_text(cell) for cell in row.select(".ltx_td")]
        if any(cells):
            (header if row.find_parent(class_="ltx_thead") else body).append(" | ".join(cells).strip())
    return "; ".join([" / ".join(header), *body] if header else body)


def _sections(node: Tag) -> Iterator[Section]:
    for child in node.find_all("section"):
        classes = [set(tag.get("class") or []) for tag in [child, *child.parents]]
        if any(names & SKIPPED_SECTIONS for names in classes):
            continue
        title = child.find(class_="ltx_title", recursive=False)
        paragraphs = list(_paragraphs(child))
        if paragraphs:
            yield Section(_text(title) if title else "Untitled", paragraphs)


def _paragraphs(section: Tag) -> Iterator[str]:
    for child in section.find_all(True, recursive=False):
        if child.name == "section" or "ltx_title" in (child.get("class") or []):
            continue
        text = _text(child)
        if text:
            yield text


def _text(node: Tag) -> str:
    return " ".join(node.get_text().split())


def _get(url: str) -> str:
    time.sleep(REQUEST_DELAY_SECONDS)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read().decode("utf-8")
