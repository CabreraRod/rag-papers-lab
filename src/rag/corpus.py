"""The list of papers, restricted to licenses that allow redistribution."""

import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import asdict
from pathlib import Path

import yaml

from rag.models import Paper

OAI_URL = "https://oaipmh.arxiv.org/oai"
RAW = "{http://arxiv.org/OAI/arXivRaw/}"
USER_AGENT = "rag-papers-corpus/0.1"
REQUEST_DELAY_SECONDS = 3

_OPEN_LICENSE = re.compile(
    r"https?://creativecommons\.org/(licenses/by(-sa)?|publicdomain/zero)/\d"
)


def is_open_license(uri: str) -> bool:
    """Accept only CC BY, CC BY-SA and CC0."""
    return _OPEN_LICENSE.match(uri) is not None


def load_papers(path: Path) -> list[Paper]:
    entries = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or []
    papers = [Paper(**entry) for entry in entries]
    seen: set[str] = set()
    for paper in papers:
        if paper.arxiv_id in seen:
            raise ValueError(f"{paper.arxiv_id}: duplicate paper")
        seen.add(paper.arxiv_id)
        _require_open_license(paper)
    return papers


def add_paper(arxiv_id: str, path: Path) -> Paper:
    papers = load_papers(path) if Path(path).exists() else []
    if any(paper.arxiv_id == arxiv_id for paper in papers):
        raise ValueError(f"{arxiv_id}: duplicate paper")
    paper = fetch_paper(arxiv_id)
    _require_open_license(paper)
    entries = [asdict(p) for p in [*papers, paper]]
    text = yaml.safe_dump(entries, allow_unicode=True, sort_keys=False, width=100)
    Path(path).write_text(text, encoding="utf-8", newline="\n")
    return paper


def fetch_paper(arxiv_id: str) -> Paper:
    """Read title, authors, latest version and license from arXiv."""
    record = ET.fromstring(_get(arxiv_id)).find(f".//{RAW}arXivRaw")
    if record is None:
        raise ValueError(f"{arxiv_id}: arXiv has no record with this id")
    versions = [int(v.get("version").removeprefix("v")) for v in record.iter(f"{RAW}version")]
    return Paper(
        arxiv_id=arxiv_id,
        version=max(versions),
        title=_text(record, "title"),
        authors=re.split(r",\s+and\s+|,\s+|\s+and\s+", _text(record, "authors")),
        license=_text(record, "license"),
    )


def _require_open_license(paper: Paper) -> None:
    if not is_open_license(paper.license):
        raise ValueError(f"{paper.arxiv_id}: license does not allow reuse ({paper.license})")


def _text(record: ET.Element, tag: str) -> str:
    return " ".join((record.findtext(f"{RAW}{tag}") or "").split())


def _get(arxiv_id: str) -> str:
    query = urllib.parse.urlencode(
        {
            "verb": "GetRecord",
            "identifier": f"oai:arXiv.org:{arxiv_id}",
            "metadataPrefix": "arXivRaw",
        }
    )
    request = urllib.request.Request(f"{OAI_URL}?{query}", headers={"User-Agent": USER_AGENT})
    time.sleep(REQUEST_DELAY_SECONDS)
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read().decode("utf-8")
