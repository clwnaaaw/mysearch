"""Command-line interface: ``mysearch index`` and ``mysearch query``."""

from __future__ import annotations

import argparse
import sys
import time
from typing import List, Optional

from . import __version__
from .index import Index
from .tokenizer import tokenize, tokenize_uz

DEFAULT_INDEX_FILE = ".mysearch.json"


def _positive(text: str) -> int:
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mysearch",
        description="Local full-text search over Markdown and text files.",
    )
    parser.add_argument(
        "--version", action="version", version=f"mysearch {__version__}"
    )
    commands = parser.add_subparsers(dest="command", required=True)

    index_cmd = commands.add_parser("index", help="build an index from a folder")
    index_cmd.add_argument("folder", help="folder with .md and .txt files")
    index_cmd.add_argument(
        "--index",
        default=DEFAULT_INDEX_FILE,
        help=f"where to save the index (default: {DEFAULT_INDEX_FILE})",
    )
    index_cmd.add_argument(
        "--uz",
        action="store_true",
        help="match Uzbek words in both Latin and Cyrillic script",
    )

    query_cmd = commands.add_parser("query", help="search the index")
    query_cmd.add_argument(
        "query", help='words to search for; use "double quotes" for a phrase'
    )
    query_cmd.add_argument(
        "--index",
        default=DEFAULT_INDEX_FILE,
        help=f"index file to read (default: {DEFAULT_INDEX_FILE})",
    )
    query_cmd.add_argument(
        "--top", type=_positive, default=10, help="number of results (default: 10)"
    )
    return parser


def _run_index(args: argparse.Namespace) -> int:
    started = time.perf_counter()
    try:
        index = Index.build(
            args.folder, tokenizer=tokenize_uz if args.uz else tokenize
        )
        index.save(args.index)
    except OSError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    elapsed = time.perf_counter() - started
    print(
        f"Indexed {index.num_docs} files, "
        f"{index.num_terms:,} unique terms in {elapsed:.2f}s"
    )
    return 0


def _run_query(args: argparse.Namespace) -> int:
    try:
        index = Index.load(args.index)
    except FileNotFoundError:
        print(
            f"error: index file '{args.index}' not found. "
            "Run 'mysearch index <folder>' first.",
            file=sys.stderr,
        )
        return 2
    except (ValueError, OSError):
        print(f"error: could not read index file '{args.index}'", file=sys.stderr)
        return 2

    hits = index.search(args.query, top_k=args.top)
    if not hits:
        print(f"No results for: {args.query}")
        return 0

    width = max(len(hit.path) for hit in hits)
    for rank, hit in enumerate(hits, start=1):
        print(f"{rank}. {hit.path:<{width}}  score {hit.score:.2f}")
        if hit.snippet:
            print(f"   {hit.snippet}")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "index":
        return _run_index(args)
    return _run_query(args)


if __name__ == "__main__":
    sys.exit(main())
