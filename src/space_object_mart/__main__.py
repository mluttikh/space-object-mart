"""Build the mart from the files of GCAT."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

import duckdb

from . import answers, checks, source
from .build import BuildError, build
from .load import LoadError

if TYPE_CHECKING:
    from collections.abc import Sequence


def main() -> int:
    """Build the database, and answer the ten questions if asked to."""
    parser = argparse.ArgumentParser(prog="space-object-mart", description=__doc__)
    parser.add_argument("files", type=Path, help="the folder with satcat.tsv and the others")
    parser.add_argument("--to", type=Path, default=Path("space-objects.duckdb"))
    parser.add_argument("--answers", action="store_true", help="also answer the ten questions")
    parser.add_argument("--missing", action="store_true", help="also say what is empty, per year")
    given = parser.parse_args()
    try:
        path = build(given.files, given.to, say=print)
    except (BuildError, LoadError, source.SourceError) as exc:
        print(exc, file=sys.stderr)
        return 1
    if given.answers:
        show(path)
    if given.missing:
        missing(path)
    print(f"\n{path}")
    return 0


def show(path: Path) -> None:
    """Print the first rows of each answer, and what it leaves out."""
    with duckdb.connect(str(path), read_only=True) as con:
        for one in answers.QUESTIONS:
            names, rows = answers.ask(con, one)
            table(one.text, names, rows[:10])
            print(f"  {len(rows)} rows. {one.note}")


def missing(path: Path) -> None:
    """Print what varda can't know: what is empty in each year, and which codes came or went."""
    with duckdb.connect(str(path), read_only=True) as con:
        for one in checks.ask(con):
            table(one.question, one.names, one.rows)


def table(title: str, names: Sequence[str], rows: Sequence[tuple[Any, ...]]) -> None:
    """Print a result."""
    print(f"\n{title}\n  {' | '.join(names)}")
    for row in rows:
        print("  " + " | ".join("-" if v is None else str(v) for v in row))


if __name__ == "__main__":
    sys.exit(main())
