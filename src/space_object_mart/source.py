"""Read the files of GCAT, and its dates.

GCAT writes a date as precisely as it is known: ``2007 Jan 11 2228``, ``1965 Oct``, ``1962 Q3``
or ``1980s``. A question mark after it says that it is a guess. ``*`` means now.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import polars as pl

if TYPE_CHECKING:
    from pathlib import Path

#: The numbers from 100,000 are in files of their own.
FILES = (
    "satcat", "satcat100k", "auxcat", "ecat", "psatcat", "psatcat100k",
    "launch", "lv", "orgs", "sites",
)  # fmt: skip
_MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
_DATE = r"^(\d{4})(s)?(?: (?:Q([1-4])|([A-Za-z]{3}))(?: +(\d{1,2})(?: |$|\?|\.))?)?"


class SourceError(Exception):
    """A file of the source isn't there, or isn't what this package knows how to read."""


def read(folder: Path) -> dict[str, pl.DataFrame]:
    """Read every file, with the names of the columns in lower case."""
    if absent := [n for n in FILES if not (folder / f"{n}.tsv").exists()]:
        msg = f"{folder} has no {', '.join(f'{n}.tsv' for n in absent)}: get them from GCAT"
        raise SourceError(msg)
    return {name: table(folder / f"{name}.tsv") for name in FILES}


def table(path: Path) -> pl.DataFrame:
    """Read a file as text. An empty value and a dash are both nothing."""
    lines = path.read_text(encoding="utf-8", errors="replace").split("\n")
    names = [n.strip().lower() for n in lines[0].lstrip("#").split("\t")]
    rows = [line.split("\t") for line in lines[1:] if line and not line.startswith("#")]
    if wrong := next((r for r in rows if len(r) != len(names)), None):
        msg = f"{path.name}: {len(wrong)} values for {len(names)} columns, at {wrong[0]}"
        raise SourceError(msg)
    # The place of a letter in the type means something, so its spaces stay.
    values = [
        [v.rstrip() if n == "type" else v.strip() for v in c]
        for n, c in zip(names, zip(*rows, strict=True), strict=True)
    ]
    frame = pl.DataFrame(
        dict(zip(names, values, strict=True)), schema=dict.fromkeys(names, pl.String)
    )
    return frame.with_columns(
        pl.when(~pl.all().str.strip_chars().is_in(["", "-"])).then(pl.all())
    ).with_row_index("line")


def day(column: str) -> pl.Expr:
    """Take the first day that a date can be."""
    part = [pl.col(column).str.extract(_DATE, i) for i in range(1, 6)]
    month = pl.coalesce(
        (part[2].cast(pl.Int32) - 1) * 3 + 1,
        part[3]
        .str.to_lowercase()
        .replace_strict(_MONTHS, range(1, 13), default=None, return_dtype=pl.Int32),
        pl.lit(1),
    )
    first = pl.date(part[0].cast(pl.Int32), month, part[4].cast(pl.Int32).fill_null(1))
    return pl.when(part[0].is_not_null()).then(first)


def precision(column: str) -> pl.Expr:
    """Say how much of a date is known."""
    decade, quarter, month, of_month = (pl.col(column).str.extract(_DATE, i) for i in range(2, 6))
    return (
        pl.when(day(column).is_null())
        .then(None)
        .when(of_month.is_not_null())
        .then(pl.lit("day"))
        .when(month.is_not_null())
        .then(pl.lit("month"))
        .when(quarter.is_not_null())
        .then(pl.lit("quarter"))
        .when(decade.is_not_null())
        .then(pl.lit("decade"))
        .otherwise(pl.lit("year"))
    )
