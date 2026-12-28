"""Fill any mart that varda describes, knowing nothing but its ``tables.py``.

There are no satellites in this file, on purpose. It reads what varda writes in each column's
``info``: the role of a column, the table it points to, and how a dimension keeps history.
varda describes the tables and stops there, so filling them is up to us.
"""

from __future__ import annotations

from graphlib import TopologicalSorter
from typing import TYPE_CHECKING

import polars as pl
import sqlalchemy as sa

if TYPE_CHECKING:
    from collections.abc import Mapping

    import duckdb

_TYPES: tuple[tuple[type, pl.DataType], ...] = (
    (sa.Boolean, pl.Boolean()),
    (sa.Integer, pl.Int32()),
    (sa.DateTime, pl.Datetime("us")),
    (sa.Date, pl.Date()),
    (sa.String, pl.String()),
)


class LoadError(Exception):
    """A frame doesn't fit its table."""


def load(
    con: duckdb.DuckDBPyConnection, metadata: sa.MetaData, frames: Mapping[str, pl.DataFrame]
) -> dict[str, int]:
    """Insert each frame into its table, and say how many rows each table got.

    A frame holds the table's columns by name. In place of a foreign key ``buyer_key`` it holds
    ``buyer``, with the natural key. If that has several columns, it holds each of them, as in
    ``lot.tender`` and ``lot.lot_number``. The tender of a lot is a link too, so ``lot.tender``
    holds the natural key of the tender. Surrogate keys may be left out: the rows are
    then numbered in the order of their natural key, so the same data gets the same keys.
    """
    tables = {t.name: t for t in metadata.tables.values()}
    if set(frames) != set(tables):
        msg = f"these tables and frames don't match: {sorted(set(frames) ^ set(tables))}"
        raise LoadError(msg)
    needs = {
        n: {c.info["referenced_table"] for c in _references(t)} - {n} for n, t in tables.items()
    }
    loaded: dict[str, pl.DataFrame] = {}
    counts = {}
    for name in TopologicalSorter(needs).static_order():
        table = tables[name]
        # A tree points to itself, so its rows are there as soon as they have their key.
        frame = loaded[name] = _numbered(table, _rows(table, frames[name], tables), tables)
        known = frame.select(n for n in _known_by(table, tables) if n not in table.columns)
        for column in _references(table):
            frame = _keyed(frame, table, column, tables, loaded)
        frame = _fitted(table, frame)
        loaded[name] = frame.hstack(known)
        con.register("frame", frame)
        con.execute(f'INSERT INTO "{table.schema}"."{name}" BY NAME SELECT * FROM frame')
        con.unregister("frame")
        counts[name] = frame.height
    return counts


def _with_role(table: sa.Table, role: str) -> list[str]:
    return [c.name for c in table.columns if c.info["role"] == role]


def _references(table: sa.Table) -> list[sa.Column]:
    return [c for c in table.columns if "referenced_table" in c.info]


def _known_by(table: sa.Table, tables: Mapping[str, sa.Table]) -> list[str]:
    """Name the columns in which a frame holds the natural key of its own rows.

    A link can be a part of it. Then it is what the other table's rows are known by.
    """
    linked = [
        held
        for c in table.columns
        if c.info.get("natural_key")
        for held in _held(_role(c), _known_by(tables[c.info["referenced_table"]], tables))
    ]
    return [*linked, *_with_role(table, "NATURAL_KEY")]


def _rows(table: sa.Table, frame: pl.DataFrame, tables: Mapping[str, sa.Table]) -> pl.DataFrame:
    """Give a frame without rows its columns, for it can't know them itself."""
    if frame.columns:
        return frame
    schema: dict[str, pl.DataType] = dict.fromkeys(_known_by(table, tables), pl.String())
    return pl.DataFrame(schema=schema | {c.name: _type(c) for c in table.columns})


def _numbered(table: sa.Table, frame: pl.DataFrame, tables: Mapping[str, sa.Table]) -> pl.DataFrame:
    """Give the rows a surrogate key, if the table has one that the frame leaves out."""
    for key in _with_role(table, "SURROGATE_KEY"):
        if key not in frame.columns:
            frame = frame.sort(_known_by(table, tables)).with_row_index(key, offset=1)
    return frame


def _role(column: sa.Column) -> str:
    return column.name.removesuffix("_key")


def _held(role: str, natural: list[str]) -> list[str]:
    """Name the columns in which a frame holds the natural key of a role."""
    return [role] if len(natural) == 1 else [f"{role}.{n}" for n in natural]


def _keyed(
    frame: pl.DataFrame,
    table: sa.Table,
    column: sa.Column,
    tables: Mapping[str, sa.Table],
    loaded: Mapping[str, pl.DataFrame],
) -> pl.DataFrame:
    """Replace a role's natural key by the key of the row that it names."""
    if column.name in frame.columns:
        return frame
    target = tables[column.info["referenced_table"]]
    natural = _known_by(target, tables)
    held = _held(_role(column), natural)
    if absent := [h for h in held if h not in frame.columns]:
        msg = f"{table.name}: the frame has neither {column.name} nor {', '.join(absent)}"
        raise LoadError(msg)
    rows = loaded[target.name].select(
        *(pl.col(n).alias(h) for n, h in zip(natural, held, strict=True)),
        pl.col(column.info["referenced_column"]).alias(column.name),
    )
    # A column with nothing in it has no type yet.
    frame = frame.with_columns(pl.col(h).cast(rows.schema[h]) for h in held)
    out = frame.join(rows, on=held, how="left", maintain_order="left")
    said = pl.any_horizontal(pl.col(h).is_not_null() for h in held)
    lost = out.filter(said & pl.col(column.name).is_null()).select(held).unique().sort(held)
    if lost.height:
        some = ", ".join(" ".join(map(str, row)) for row in lost.head(5).rows())
        msg = f"{table.name}: {target.name} has no row for {_role(column)} {some}"
        raise LoadError(f"{msg} ({lost.height} in all)")
    return out.drop(held)


def _fitted(table: sa.Table, frame: pl.DataFrame) -> pl.DataFrame:
    """Keep the table's columns, each in the type of the model, and refuse what doesn't fit.

    A column that nobody expects is a mistake in the transformation, and so is a missing one.
    """
    extra = set(frame.columns) - set(table.columns.keys())
    missing = set(table.columns.keys()) - set(frame.columns)
    if extra or missing:
        msg = f"{table.name}: the frame has extra {sorted(extra)} and lacks {sorted(missing)}"
        raise LoadError(msg)
    try:
        return frame.select(pl.col(c.name).cast(_type(c)) for c in table.columns)
    except pl.exceptions.PolarsError as exc:
        msg = f"{table.name}: {exc}"
        raise LoadError(msg) from exc


def _type(column: sa.Column) -> pl.DataType:
    kind = column.type
    if isinstance(kind, sa.Numeric) and not isinstance(kind, sa.Float):
        return pl.Decimal(kind.precision, kind.scale or 0)
    for sql, polars in _TYPES:
        if isinstance(kind, sql):
            return polars
    msg = f"{column.table.name}.{column.name}: no type for {kind!r} yet"
    raise LoadError(msg)
