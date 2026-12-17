"""Command line entry point: `rag <command>`."""

import argparse
import sys
from pathlib import Path

from rag import corpus

PAPERS = Path("corpus/papers.yaml")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="rag")
    commands = parser.add_subparsers(dest="command", required=True)

    add = commands.add_parser("add-paper", help="add an open-license arXiv paper to the corpus")
    add.add_argument("arxiv_id")
    add.add_argument("--papers", type=Path, default=PAPERS)
    add.set_defaults(run=_add_paper)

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


if __name__ == "__main__":
    sys.exit(main())
