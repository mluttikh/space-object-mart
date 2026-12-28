"""Build the database from the files, and leave the old one alone until the new one is right."""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import TYPE_CHECKING

import duckdb

from . import checks, source, transform
from .load import load
from .schema.tables import metadata

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    import polars as pl


class BuildError(Exception):
    """There is no new database, and the old one is as it was."""


def build(files: Path, path: Path, say: Callable[[str], object] = lambda _: None) -> Path:
    """Build a database from the files in a folder, and give its path."""
    if path.name.split(".")[0] == metadata.schema:
        msg = f"call the file something else: DuckDB can't tell {path.name} from its schema"
        raise BuildError(msg)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent, ignore_cleanup_errors=True) as tmp:
        new = Path(tmp) / path.name
        with duckdb.connect(str(new)) as con:
            fill(con, source.read(files), say)
        new.replace(path)
    return path


def fill(
    con: duckdb.DuckDBPyConnection,
    gcat: Mapping[str, pl.DataFrame],
    say: Callable[[str], object] = lambda _: None,
) -> None:
    """Make the tables and fill them, and stop if the data breaks what the model says."""
    con.execute(checks.sql("mart.sql"))
    con.execute(checks.sql("comments.sql"))
    for table, rows in load(con, metadata, transform.frames(gcat)).items():
        say(f"{table:<26}{rows:>10,} rows")
    count, broken = checks.run(con)
    if broken:
        msg = "\n".join(["the data breaks what the model says:", *map(str, broken)])
        raise BuildError(msg)
    say(f"{count} checks, and all is well")
