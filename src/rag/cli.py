"""Command line entry point: `rag <command>`."""

import argparse
import sys
from pathlib import Path

from rag import corpus, ingest

PAPERS = Path("corpus/papers.yaml")
HTML_CACHE = Path("data/html")


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")  # papers contain symbols Windows consoles reject

    parser = argparse.ArgumentParser(prog="rag")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add-paper", help="add an open-license arXiv paper to the corpus")
    add.add_argument("arxiv_id")
    add.add_argument("--papers", type=Path, default=PAPERS)
    add.set_defaults(run=_add_paper)

    download = commands.add_parser("download", help="download and check every paper")
    download.add_argument("--papers", type=Path, default=PAPERS)
    download.add_argument("--cache", type=Path, default=HTML_CACHE)
    download.set_defaults(run=_download)

    args = parser.parse_args(argv)
    try:
        args.run(args)
    except (ValueError, RuntimeError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _add_paper(args: argparse.Namespace) -> None:
    paper = corpus.add_paper(args.arxiv_id, args.papers)
    print(f"added {paper.arxiv_id}v{paper.version}: {paper.title}")


def _download(args: argparse.Namespace) -> None:
    failed = []
    for paper in corpus.load_papers(args.papers):
        try:
            sections = ingest.load_sections(paper, args.cache)
        except (ValueError, OSError) as error:
            failed.append(paper.arxiv_id)
            print(f"{paper.arxiv_id}  failed: {error}", file=sys.stderr)
            continue
        words = sum(len(text.split()) for section in sections for text in section.paragraphs)
        print(f"{paper.arxiv_id}  {len(sections)} sections  {words} words  {paper.title}")
    if failed:
        raise RuntimeError(f"{len(failed)} papers could not be read: {', '.join(failed)}")


if __name__ == "__main__":
    sys.exit(main())
