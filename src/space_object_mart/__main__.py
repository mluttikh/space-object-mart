"""Build the mart from the files of GCAT."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import duckdb

from . import answers, source
from .build import BuildError, build
from .load import LoadError


def main() -> int:
    """Build the database, and answer the ten questions if asked to."""
    parser = argparse.ArgumentParser(prog="space-object-mart", description=__doc__)
    parser.add_argument("files", type=Path, help="the folder with satcat.tsv and the others")
    parser.add_argument("--to", type=Path, default=Path("space-objects.duckdb"))
    parser.add_argument("--answers", action="store_true", help="also answer the ten questions")
    given = parser.parse_args()
    try:
        path = build(given.files, given.to, say=print)
    except (BuildError, LoadError, source.SourceError) as exc:
        print(exc, file=sys.stderr)
        return 1
    if given.answers:
        show(path)
    print(f"\n{path}")
    return 0


def show(path: Path) -> None:
    """Print the first rows of each answer, and what it leaves out."""
    with duckdb.connect(str(path), read_only=True) as con:
        for one in answers.QUESTIONS:
            names, rows = answers.ask(con, one)
            print(f"\n{one.text}\n  {' | '.join(names)}")
            for row in rows[:10]:
                print("  " + " | ".join("-" if v is None else str(v) for v in row))
            print(f"  {len(rows)} rows. {one.note}")


if __name__ == "__main__":
    sys.exit(main())
