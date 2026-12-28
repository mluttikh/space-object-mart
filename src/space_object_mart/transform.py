"""Turn the files of GCAT into the rows of the tables."""

from __future__ import annotations

from typing import TYPE_CHECKING

import polars as pl

from .source import SourceError, day, precision

if TYPE_CHECKING:
    from collections.abc import Mapping

_NUMBER = r"^([A-Z]\d+)"
#: A status says how a phase ended. In these the object was attached to something, or inside it.
ATTACHED = (
    "UDK", "REL", "AO", "AO IN", "AR", "AR IN", "AL", "AL IN", "AS", "NA", "ATT", "TFR",
    "TFR E", "TFR IN", "DSA", "DSA IN", "EVA DP", "EVA RP",
)  # fmt: skip
#: Without an end the phase still goes on, and a status says how. O, OX and AO are only that.
ENDS = {
    "R": "decayed", "AR": "decayed", "AR IN": "decayed", "S": "decayed", "AS": "decayed",
    "D": "deorbited", "L": "landed", "LF": "landed", "AL": "landed", "AL IN": "landed",
    "DK": "docked", "GRP": "docked", "UDK": "undocked", "REL": "released",
    "E": "exploded", "C": "collided", "N": "renamed", "NA": "renamed", "LEASE": "renamed",
    "ATT": "moved", "TFR": "moved", "TFR E": "moved", "TFR IN": "moved",
    "EVA DP": "moved", "EVA RP": "moved", "DSO": "left", "DSA": "left", "DSA IN": "left",
    "REFLT": "flew_again", "ERR": "error",
}  # fmt: skip
#: Ships that fly again, by what GCAT calls their type, and what of the name is their number.
_AGAIN = {
    "STS OV": r"^(OV-\d+)",
    "Dragon": r"^(Dragon C\d+)",
    "Dragon CM": r"^(Dragon C\d+)",
    "X-37": r"^(X-37B No\. \d+)",
}


def frames(gcat: Mapping[str, pl.DataFrame]) -> dict[str, pl.DataFrame]:
    """Make a frame for each table."""
    objects = _objects_of(gcat)
    entries = _entries(objects, pl.concat([gcat["psatcat"], gcat["psatcat100k"]]))
    phases = _phases(objects, gcat["ecat"], entries)
    out = {
        "dim_space_object": _objects(entries),
        "fct_catalogue_entry": entries.select(
            "catalogue_number", "catalogue", "object", "separated_on", "came_from",
            "stopped_working_on", "went_silent_on", "launch_designation", "piece_designation",
            "came_from_number", "break_up_code", "working_state", "mass",
        ),
        "fct_break_up": _break_ups(entries),
        "fct_phase": phases.drop("owner"),
        "fct_phase_owner": _owners(phases, gcat["orgs"]),
        "dim_organization": _under_one_code(
            gcat["orgs"], "code", "organization", pl.coalesce("ename", "name", "shortname")
        ),
        "dim_launch_site": _under_one_code(
            gcat["sites"], "site", "site", pl.coalesce("ename", "name", "shortname")
        ).drop("ended_on").join(
            gcat["sites"].select(site_code="site", short_name=pl.coalesce("shortname", "site")),
            on="site_code", how="left", maintain_order="left",
        ),
        "dim_launch_vehicle_type": gcat["lv"].sort("line").group_by("lv_name", maintain_order=True)
        .agg(pl.col("lv_family").drop_nulls().first())
        .select(
            vehicle_type_name="lv_name",
            vehicle_family=pl.col("lv_family").fill_null("Unknown"),
        ),
        "fct_launch": _launches(gcat["launch"], gcat["sites"]),
    }  # fmt: skip
    return {**out, "dim_date": _dates(out)}


def _number(column: str) -> pl.Expr:
    return pl.col(column).str.extract(_NUMBER)


def _objects_of(gcat: Mapping[str, pl.DataFrame]) -> pl.DataFrame:
    """Put the two lists of objects together, without what GCAT says was never an object."""
    both = pl.concat([
        gcat["satcat"].with_columns(catalogue=pl.lit("standard")),
        gcat["satcat100k"].with_columns(catalogue=pl.lit("standard")),
        gcat["auxcat"].with_columns(catalogue=pl.lit("auxiliary")),
    ])  # fmt: skip
    # A later phase of an object that isn't in a list means that a list isn't complete.
    later = gcat["ecat"].filter(pl.col("jcat").str.starts_with("S"))["jcat"]
    if lost := sorted(set(later) - set(both["jcat"])):
        msg = f"ecat has {len(lost)} objects that are in no list, such as {lost[0]}"
        raise SourceError(msg)
    return (
        both.drop("line")
        .with_row_index("line")
        .filter(pl.col("type").str.slice(0, 1).is_in(["P", "C", "R", "D"]))
    )


def _entries(listed: pl.DataFrame, psatcat: pl.DataFrame) -> pl.DataFrame:
    kind = pl.col("type").str.slice(0, 1)
    number = pl.coalesce(
        pl.when((pl.col("bus") == bus) & (kind == "P")).then(pl.col("plname").str.extract(pattern))
        for bus, pattern in _AGAIN.items()
    )
    satellites = psatcat.select(
        "jcat", "top",
        stopped_working_on=day("top"), went_silent_on=day("tdate"),
    )  # fmt: skip
    frame = listed.join(satellites, on="jcat", how="left", maintain_order="left")
    frame = frame.with_columns(serial=number, kind=kind).with_columns(
        object=pl.when(pl.col("serial").is_null())
        .then("jcat")
        .otherwise(pl.col("jcat").first().over("serial", order_by="line")),
        came_from_number=_number("parent"),
    )
    objects = frame.select(came_from_number="jcat", came_from="object")
    frame = frame.join(objects, on="came_from_number", how="left", maintain_order="left")
    mass = pl.col("mass").cast(pl.Float64)
    return frame.with_columns(
        catalogue_number="jcat",
        launch_designation="launch_tag",
        piece_designation="piece",
        separated_on=day("sdate"),
        mass=pl.when(mass > 0).then(mass),
        break_up_code=pl.when(kind == "D").then(
            pl.concat_str("came_from_number", pl.col("sdate").str.strip_chars("?"), separator=" ")
        ),
        working_state=pl.when(kind != "P").then(pl.lit("never"))
        .when(pl.col("top") == "*").then(pl.lit("working"))
        .when(pl.col("stopped_working_on").is_not_null()).then(pl.lit("stopped"))
        .otherwise(pl.lit("unknown")),
    )  # fmt: skip


def _objects(entries: pl.DataFrame) -> pl.DataFrame:
    return entries.group_by("object", maintain_order=True).agg(
        pl.coalesce("serial", "name", "jcat").first().alias("object_name"),
        pl.col("kind").first().alias("object_kind"),
        (pl.col("type").str.slice(1, 1) == "H").any().alias("has_crew_space"),
        _is_module().any().alias("is_station_module"),
    ).rename({"object": "object_code"})  # fmt: skip


def _is_module() -> pl.Expr:
    return (pl.col("type").str.slice(0, 1) == "P") & (pl.col("type").str.slice(5, 1) == "M")


def _phases(listed: pl.DataFrame, ecat: pl.DataFrame, entries: pl.DataFrame) -> pl.DataFrame:
    same = [c for c in listed.columns if c in ecat.columns]
    # The main list has the first phase of everything, and the other one the later phases.
    # A row of type PA says again what another row says, for a second owner.
    rows = pl.concat([
        listed.select(same).with_columns(later=pl.lit(False)),
        ecat.select(same).with_columns(later=pl.lit(True)).filter(
            pl.col("jcat").is_in(entries["jcat"].implode())
            & (pl.col("type").str.slice(0, 2) != "PA")
        ),
    ]).sort("jcat", "later", "line")  # fmt: skip
    status = pl.col("status").str.strip_chars("?")
    ends = pl.col("ddate").is_not_null()
    objects = entries.select("jcat", "object")
    parents = entries.select(parent_number="jcat", parent_object="object")
    rows = rows.with_columns(
        phase_number=pl.int_range(1, pl.len() + 1).over("jcat"),
        is_attached=status.is_in(ATTACHED).fill_null(False),
        parent_number=_number("parent"),
    ).join(objects, on="jcat", how="left", maintain_order="left").join(
        parents, on="parent_number", how="left", maintain_order="left"
    )  # fmt: skip
    if strange := set(rows.filter(ends)["status"].str.strip_chars("?")) - set(ENDS) - {"OX"}:
        msg = f"these statuses are new: {sorted(map(str, strange))}"
        raise SourceError(msg)
    rows = rows.with_columns(attached_to=pl.when("is_attached").then("parent_object"))
    stations = _stations(entries, rows)
    return rows.join(stations, on="attached_to", how="left", maintain_order="left").select(
        "object", "attached_to", "station", "phase_number", "is_attached", "owner",
        phase_code=pl.concat_str("jcat", "phase_number", separator="-"),
        catalogue_number="jcat",
        began_on=day("sdate"),
        ended_on=day("ddate"),
        is_current=~ends & (pl.col("phase_number") == pl.len().over("jcat")),
        ended_with=pl.when(ends).then(status.replace_strict(ENDS, default=None)),
        orbit_type=pl.col("oporbit").str.split("/").list.first(),
        began_known_to=precision("sdate"),
        ended_known_to=precision("ddate"),
        perigee=pl.col("perigee").cast(pl.Float64).round().cast(pl.Int32),
        apogee=_apogee(),
        inclination=pl.col("inc").cast(pl.Float64),
    )  # fmt: skip


def _apogee() -> pl.Expr:
    return pl.col("apogee").cast(pl.Float64, strict=False).round().cast(pl.Int32, strict=False)


def _stations(entries: pl.DataFrame, phases: pl.DataFrame) -> pl.DataFrame:
    """Give each module, and each part of a station, the first module of its station.

    Modules that were ever joined are one station. A part, such as a docking adapter, belongs to
    the station of what it was attached to.
    """
    modules = (
        entries.filter(_is_module())
        .sort("separated_on", "line", nulls_last=True)["object"]
        .unique(maintain_order=True)
        .to_list()
    )
    age = {m: i for i, m in enumerate(modules)}
    first = {m: m for m in modules}

    def top(m: str) -> str:
        while first[m] != m:
            m = first[m]
        return m

    parts = entries.filter(pl.col("type").str.slice(5, 1) == "C")["object"].to_list()
    joined = (
        phases.filter(
            pl.col("object").is_in([*modules, *parts]), pl.col("attached_to").is_not_null()
        )
        .select("object", "attached_to")
        .unique(maintain_order=True)
        .rows()
    )
    for a, b in joined:
        if a in age and b in age:
            one, other = sorted((top(a), top(b)), key=age.__getitem__)
            first[other] = one
    station = {m: top(m) for m in modules}
    # A part can be attached to another part, so go on until there is nothing new.
    while new := {a: station[b] for a, b in joined if a not in station and b in station}:
        station |= new
    return pl.DataFrame(
        {"attached_to": list(station), "station": list(station.values())},
        schema={"attached_to": pl.String, "station": pl.String},
    )


def _owners(phases: pl.DataFrame, orgs: pl.DataFrame) -> pl.DataFrame:
    return (
        phases.filter(pl.col("owner").is_not_null())
        .select(
            "phase_code",
            code=pl.col("owner").str.to_uppercase().str.replace_all(r"\?", "").str.split("/"),
        )
        .explode("code")
        .join(orgs.select("code", owner="ucode"), on="code", how="left", maintain_order="left")
        .select("phase_code", "owner")
        .unique(maintain_order=True)
    )


def _under_one_code(rows: pl.DataFrame, code: str, prefix: str, name: pl.Expr) -> pl.DataFrame:
    """Make one row of all the names that an organization or a site had."""
    rows = rows.with_columns(
        name_=name.fill_null(pl.col(code)),
        ended=day("tstop"),
        began=day("tstart"),
    ).sort("ucode", pl.col("ended").fill_null(pl.date(9999, 1, 1)), "began", "line")
    return rows.group_by("ucode", maintain_order=True).agg(
        pl.col("name_").last().alias(f"{prefix}_name"),
        pl.col("name_").unique(maintain_order=True).alias("all"),
        pl.col("statecode").last().alias("state_code"),
        pl.when(pl.col("ended").is_not_null().all()).then(pl.col("ended").max()).alias("ended_on"),
    ).with_columns(
        other_names=pl.col("all").list.set_difference(pl.concat_list(f"{prefix}_name"))
        .list.join(" | ").replace("", None),
    ).drop("all").rename({"ucode": f"{prefix}_code"})  # fmt: skip


def _break_ups(entries: pl.DataFrame) -> pl.DataFrame:
    return (
        entries.filter(pl.col("break_up_code").is_not_null())
        .group_by("break_up_code", maintain_order=True)
        .agg(
            pl.col("came_from").first().alias("object"),
            pl.col("separated_on").first().alias("happened_on"),
            precision("sdate").first().alias("happened_known_to"),
            pl.len().alias("number_of_fragments"),
        )
    )


def _launches(launch: pl.DataFrame, sites: pl.DataFrame) -> pl.DataFrame:
    letter = pl.col("launchcode").str.slice(1, 1)
    share = pl.col("launchcode").str.slice(2).replace("", None).cast(pl.Float64) / 100
    kind = pl.col("launchcode").str.slice(0, 1)
    codes = sites.select(launch_site="site", site="ucode")
    return (
        # Z isn't a launch. With E and A the rocket never left the ground.
        launch.filter(kind != "Z", ~letter.is_in(["E", "A", "Z"]))
        .join(codes, on="launch_site", how="left", maintain_order="left")
        .select(
            "site",
            launch_designation="launch_tag",
            launched_on=day("launch_date"),
            launched_known_to=precision("launch_date"),
            vehicle_type="lv_type",
            vehicle_number=pl.concat_str("lv_type", "launch_tag", separator=" / "),
            launch_kind=kind,
            launch_outcome=letter,
            success_share=pl.coalesce(
                share, letter.replace_strict({"S": 1.0, "F": 0.0}, default=None)
            ),
        )
    )


def _dates(tables: Mapping[str, pl.DataFrame]) -> pl.DataFrame:
    """Make a row for each day from the first to the last date that a fact has."""
    days = pl.concat(
        f[c].cast(pl.Date).drop_nulls().alias("day")
        for name, f in tables.items() if name.startswith("fct_")
        for c in f.columns if f.schema[c] == pl.Date
    )  # fmt: skip
    first, last = pl.lit(days.min()), pl.lit(days.max())
    return pl.select(calendar_date=pl.date_range(first, last, "1d")).with_columns(
        calendar_year=pl.col("calendar_date").dt.year(),
        calendar_month=pl.col("calendar_date").dt.strftime("%Y-%m"),
        day_of_week=pl.col("calendar_date").dt.strftime("%A"),
        is_weekend=pl.col("calendar_date").dt.weekday() > 5,  # noqa: PLR2004
        date_key=pl.col("calendar_date").dt.strftime("%Y%m%d").cast(pl.Int32),
    )
