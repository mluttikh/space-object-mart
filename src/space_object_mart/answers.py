"""The ten questions that the vocabulary has to help answer, asked of the rows."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import duckdb


@dataclass(frozen=True)
class Question:
    """A question of the vocabulary, its query, and what the answer leaves out."""

    text: str
    query: str
    note: str


#: What is in orbit now. An entry has at most one phase that still goes on.
_NOW = "mart.fct_phase p JOIN mart.fct_catalogue_entry e USING (catalogue_number)"

QUESTIONS = (
    Question(
        "How many different space objects are there in the catalogue,"
        " when one that flew twice counts once?",
        """
        SELECT count(*) AS entries, count(DISTINCT object_key) AS objects,
            count(*) - count(DISTINCT object_key) AS flights_of_a_ship_that_flew_before
        FROM mart.fct_catalogue_entry WHERE catalogue = 'standard'
        """,
        "Only the Space Shuttle, Dragon and the X-37B are known by a serial number here.",
    ),
    Question(
        "Which break-ups left the most fragments that are still in orbit?",
        f"""
        SELECT coalesce(o.object_name, b.break_up_code) AS broke_up, d.calendar_date AS on_day,
            count(*) AS still_in_orbit, any_value(b.number_of_fragments) AS catalogued
        FROM {_NOW}
        JOIN mart.fct_break_up b USING (break_up_code)
        LEFT JOIN mart.dim_space_object o ON o.space_object_key = b.object_key
        LEFT JOIN mart.dim_date d ON d.date_key = b.happened_on_key
        WHERE p.is_current
            AND e.catalogue = 'standard'
        GROUP BY ALL ORDER BY still_in_orbit DESC, broke_up LIMIT 10
        """,
        "Only fragments that are large enough to follow.",
    ),
    Question(
        "Which spacecraft were docked to Mir on 1 January 1990?",
        """
        SELECT o.object_name AS object, a.object_name AS docked_to, b.calendar_date AS from_day,
            u.calendar_date AS until_day
        FROM mart.fct_phase p
        JOIN mart.dim_space_object o ON o.space_object_key = p.object_key
        JOIN mart.dim_space_object a ON a.space_object_key = p.attached_to_key
        JOIN mart.dim_space_object s ON s.space_object_key = p.station_key
        JOIN mart.dim_date b ON b.date_key = p.began_on_key
        LEFT JOIN mart.dim_date u ON u.date_key = p.ended_on_key
        WHERE s.object_name = 'Mir' AND o.object_kind = 'P' AND NOT o.is_station_module
            AND b.calendar_date <= DATE '1990-01-01'
            AND (u.calendar_date IS NULL OR u.calendar_date >= DATE '1990-01-01')
        ORDER BY object
        """,
        "Without the station's own modules, and what was attached inside or outside for good.",
    ),
    Question(
        "Which phases did Progress 29 go through, from its launch until now?",
        """
        SELECT p.phase_number, b.calendar_date AS from_day, u.calendar_date AS until_day,
            a.object_name AS attached_to, p.ended_with
        FROM mart.fct_phase p
        JOIN mart.dim_space_object o ON o.space_object_key = p.object_key
        LEFT JOIN mart.dim_space_object a ON a.space_object_key = p.attached_to_key
        LEFT JOIN mart.dim_date b ON b.date_key = p.began_on_key
        LEFT JOIN mart.dim_date u ON u.date_key = p.ended_on_key
        WHERE o.object_name = 'Progress-29' ORDER BY p.phase_number
        """,
        "Any other object: put its name or its number in the query.",
    ),
    Question(
        "Which launch brought a given space object to space?",
        """
        SELECT e.catalogue_number, o.object_name AS object, e.piece_designation,
            e.launch_designation AS brought_by, l.vehicle_number AS rocket
        FROM mart.fct_catalogue_entry e
        JOIN mart.dim_space_object o ON o.space_object_key = e.object_key
        JOIN mart.fct_launch l USING (launch_designation)
        WHERE e.catalogue = 'standard'
            AND NOT starts_with(e.piece_designation, e.launch_designation)
        ORDER BY length(e.catalogue_number) DESC, e.catalogue_number DESC
        """,
        "Only the objects whose piece designation names another launch. For all the others the two"
        " are the same.",
    ),
    Question(
        "For each launch vehicle type, which share of the orbital launches had success"
        " as their outcome?",
        """
        SELECT v.vehicle_type_name AS vehicle_type, count(*) AS launches,
            round(avg((l.launch_outcome = 'S')::INTEGER), 3) AS success_share
        FROM mart.fct_launch l
        JOIN mart.dim_launch_vehicle_type v ON v.launch_vehicle_type_key = l.vehicle_type_key
        WHERE l.launch_kind IN ('O', 'D') AND l.launch_outcome <> 'U'
        GROUP BY ALL HAVING count(*) >= 100 ORDER BY success_share DESC, launches DESC
        """,
        "Types with 100 launches or more. Orbital and deep space together.",
    ),
    Question(
        "How many orbital launches started from each launch site, whatever its name was"
        " at the time?",
        """
        SELECT s.short_name AS site, s.site_code, count(*) AS launches
        FROM mart.fct_launch l JOIN mart.dim_launch_site s ON s.launch_site_key = l.site_key
        WHERE l.launch_kind IN ('O', 'D') GROUP BY ALL ORDER BY launches DESC, s.site_code
        """,
        "Orbital and deep space together.",
    ),
    Question(
        "Which satellites are still in orbit, although they don't work any more?",
        f"""
        SELECT e.working_state, count(*) AS satellites
        FROM {_NOW} JOIN mart.dim_space_object o ON o.space_object_key = e.object_key
        WHERE p.is_current
            AND e.catalogue = 'standard' AND o.object_kind = 'P'
        GROUP BY ALL ORDER BY satellites DESC
        """,
        "How many, because the list is long.",
    ),
    Question(
        "How many space objects are there now in each orbit type, and which share of them is"
        " space debris?",
        f"""
        SELECT CASE WHEN p.orbit_type IN ('LLEO', 'LEO') THEN 'Low Earth orbit'
            ELSE p.orbit_type END AS orbit_type, count(*) AS objects,
            round(avg((e.working_state IN ('never', 'stopped'))::INTEGER), 3) AS debris_share
        FROM {_NOW} WHERE p.is_current
            AND e.catalogue = 'standard' GROUP BY ALL ORDER BY objects DESC
        """,
        "A satellite of which nobody knows whether it works doesn't count as debris.",
    ),
    Question(
        "Which satellites are still in orbit, although their owner doesn't exist any more?",
        f"""
        SELECT o.object_name AS satellite, string_agg(g.organization_name, ' and ') AS owner,
            max(g.ended_on) AS owner_ended_on
        FROM {_NOW}
        JOIN mart.dim_space_object o ON o.space_object_key = p.object_key
        JOIN mart.fct_phase_owner w USING (phase_code)
        JOIN mart.dim_organization g ON g.organization_key = w.owner_key
        WHERE p.is_current
            AND e.catalogue = 'standard' AND o.object_kind = 'P'
        GROUP BY p.phase_code, o.object_name HAVING count(g.ended_on) = count(*)
        ORDER BY owner_ended_on, satellite
        """,
        "Of a satellite with more owners, all of them have ended. An owner that went on under"
        " another name hasn't ended.",
    ),
)


def ask(
    con: duckdb.DuckDBPyConnection, question: Question
) -> tuple[list[str], list[tuple[Any, ...]]]:
    """Ask a question, and give the names of the columns and the rows."""
    found = con.execute(question.query)
    return [c[0] for c in found.description or ()], found.fetchall()
