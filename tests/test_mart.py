"""The mart, built from a few made-up lines in the form of GCAT's files."""

from __future__ import annotations

import datetime as dt

import duckdb
import polars as pl
import pytest

from space_object_mart import answers, build, source
from space_object_mart.schema.tables import metadata

SATCAT = """#JCAT	Launch_Tag	Piece	Type	Name	PLName	Bus	Parent	SDate	DDate	Status	Owner	Mass	Perigee	Apogee	Inc	OpOrbit
S1	1981-001	1981-001A	PP H M	Mir	-	-	R9	1981 Apr 12	-	O	AA	100	300	310	51.6	LLEO/I
S2	1981-002	1981-002A	PH H-S	Ship 1	OV-102	STS OV	A7	1981 May  2 1200	1981 May 5	DK	AA/B2	50	300	310	51.6	LLEO/I
S3	1982-001	1982-001A	PH H-S	Ship 2	OV-102	STS OV	A8	1982 Feb	1982 Feb?	L	AA	0	300	310	51.6	LLEO/I
S4	1982-001	1981-001Z	P	Small	-	-	S3*	1982 Feb	-	O	C	1	-20	Inf	51.6	LEO/I
S5	1981-001	1981-001B	D  W	Bit 1	-	-	S4	1983 Q3?	-	O	-	-	500	510	51.6	LEO/I
S6	1981-001	1981-001C	D  W	Bit 2	-	-	S4	1983 Q3?	1990s?	R	-	-	500	510	51.6	LEO/I
S7	1981-001	1981-001D	Z	Ghost	-	-	S4	1983	1983	ERR	-	-	500	510	51.6	LEO/I"""
SATCAT100K = (
    SATCAT.split("\n", maxsplit=1)[0]
    + """
S100001	1982-001	1982-001B	P	Late	-	-	R4	1982 Feb	-	O	B2	2	-	-	-	-"""
)
AUXCAT = (
    SATCAT.split("\n", maxsplit=1)[0]
    + """
A7	1981-002	1981-002	CX	Adapter	-	-	R3	1981 May  2	-	AO	-	5	300	310	51.6	LLEO/I
A2	1981-002	1981-002	CXTH C	Ring	-	-	A1	1981 May  5	-	AO	AA	5	300	310	51.6	LLEO/I
A1	1981-002	1981-002	PXTH M	Port	-	-	S2	1981 May  5	-	AO	AA	5	300	310	51.6	LLEO/I"""
)
SAME = "JCAT	Type	Parent	SDate	DDate	Status	Owner	Perigee	Apogee	Inc	OpOrbit"
ECAT = f"""#{SAME}
A1	PXTH M	S1	1981 May  6	-	AO	AA	300	310	51.6	LLEO/I
S2	PH H-S	S1  AL	1981 May  5	1981 May  9	UDK	AA	300	310	51.6	LLEO/I
S2	PH H-S	S1	1981 May  9	1981 May 10	L	AA	300	310	51.6	LLEO/I
S2	PA	S1	1981 May  9	1981 May 10	L	C	300	310	51.6	LLEO/I
A9	PH H-S	S1	1981 May  9	1981 May 10	L	C	300	310	51.6	LLEO/I"""
FILES = {
    "satcat": SATCAT,
    "satcat100k": SATCAT100K,
    "auxcat": AUXCAT,
    "psatcat100k": "#JCAT	TOp	TDate\nS100001	*	*",
    "ecat": ECAT,
    "psatcat": "#JCAT	TOp	TDate\nS1	*	*\nS4	1984 Dec	1984 Dec 31",
    "launch": """#Launch_Tag	Launch_Date	LV_Type	Launch_Site	LaunchCode
1981-001	1981 Apr 12	Big	OLD	OS
1981-002	1981 May  2	Big	NEW	OF40
1982-001	1982 Feb  1	Big	NEW?	DS
1982-X	1982 Feb  1	Big	NEW	OE""",
    "lv": "#LV_Name	LV_Family\nBig	Bigs\nBig	Bigs",
    "orgs": """#Code	UCode	StateCode	TStart	TStop	ShortName	Name	EName
AA	AA	US	1950	1960	Aa	First name	-
AA2	AA	US	1960	*	Aa	Second name	-
B2	B2	US	1950	-	B	Bee	-
C	C	US	1950	1983 Mar	C	Cee	-""",
    "sites": """#Site	UCode	StateCode	TStart	TStop	ShortName	Name	EName
OLD	NEW	SU	1950	1980	Port	Old port	-
NEW	NEW	SU	1980	*	Port	New port	-""",
}


@pytest.fixture(scope="module")
def con(tmp_path_factory):
    folder = tmp_path_factory.mktemp("gcat")
    for name, text in FILES.items():
        (folder / f"{name}.tsv").write_text(text)
    path = build.build(folder, folder / "test.duckdb")
    with duckdb.connect(str(path), read_only=True) as con:
        yield con


def rows(con, query):
    return con.execute(query).fetchall()


def test_every_table_has_its_rows(con):
    counts = {n: con.execute(f"SELECT count(*) FROM {n}").fetchone()[0] for n in metadata.tables}
    assert counts["mart.fct_catalogue_entry"] == 10
    assert counts["mart.dim_space_object"] == 9
    assert counts["mart.fct_phase"] == 13
    assert counts["mart.fct_launch"] == 3


def test_a_ship_that_flew_twice_is_one_object(con):
    found = rows(
        con,
        """SELECT object_name, count(*) FROM mart.fct_catalogue_entry e
        JOIN mart.dim_space_object o ON o.space_object_key = e.object_key
        GROUP BY 1 HAVING count(*) > 1""",
    )
    assert found == [("OV-102", 2)]


def test_a_docked_phase_says_to_what_and_to_which_station(con):
    found = rows(
        con,
        """SELECT p.phase_code, a.object_name, s.object_name, p.ended_with
        FROM mart.fct_phase p LEFT JOIN mart.dim_space_object a ON a.space_object_key = attached_to_key
        LEFT JOIN mart.dim_space_object s ON s.space_object_key = station_key
        WHERE p.catalogue_number = 'S2' ORDER BY 1""",
    )
    assert found == [
        ("S2-1", None, None, "docked"),
        ("S2-2", "Mir", "Mir", "undocked"),
        ("S2-3", None, None, "landed"),
    ]


def test_owners(con):
    found = rows(
        con,
        """SELECT phase_code, organization_name, ended_on FROM mart.fct_phase_owner
        JOIN mart.dim_organization ON organization_key = owner_key
        WHERE phase_code IN ('S2-1', 'S4-1') ORDER BY 1, 2""",
    )
    assert found == [
        ("S2-1", "Bee", None),
        ("S2-1", "Second name", None),
        ("S4-1", "Cee", dt.date(1983, 3, 1)),
    ]


def test_fragments_share_a_break_up(con):
    found = rows(
        con,
        """SELECT break_up_code, object_name, calendar_date, happened_known_to,
        number_of_fragments FROM mart.fct_break_up
        JOIN mart.dim_space_object ON space_object_key = object_key
        JOIN mart.dim_date ON date_key = happened_on_key""",
    )
    assert found == [("S4 1983 Q3", "Small", dt.date(1983, 7, 1), "quarter", 2)]


def test_launches(con):
    found = rows(
        con,
        """SELECT launch_designation, launch_kind, launch_outcome, success_share::FLOAT,
        site_name, other_names FROM mart.fct_launch
        LEFT JOIN mart.dim_launch_site ON launch_site_key = site_key ORDER BY 1""",
    )
    assert [(a, b, c, round(d, 2), e) for a, b, c, d, e, _ in found] == [
        ("1981-001", "O", "S", 1.0, "New port"),
        ("1981-002", "O", "F", 0.4, "New port"),
        ("1982-001", "D", "S", 1.0, None),
    ]
    assert found[0][5] == "Old port"


def test_the_answers(con):
    found = {
        q.text.split()[0:3][-1] + str(i): answers.ask(con, q)[1]
        for i, q in enumerate(answers.QUESTIONS)
    }
    everything = list(found.values())
    assert everything[0] == [(7, 6, 1)]
    assert everything[1] == [("Small", dt.date(1983, 7, 1), 1, 2)]
    assert [r[0] for r in everything[4]] == ["S4"]
    assert everything[7] == [("working", 2), ("stopped", 1)]
    assert everything[8] == [("Low Earth orbit", 3, 0.667), (None, 1, 0.0)]
    assert everything[9] == [("Small", "Cee", dt.date(1983, 3, 1))]


@pytest.mark.parametrize(("text", "first", "known"), [
    ("2007 Jan 11 2228", dt.date(2007, 1, 11), "day"),
    ("1958 Jan  4?", dt.date(1958, 1, 4), "day"),
    ("2016 DEc 14", dt.date(2016, 12, 14), "day"),
    ("1965 Oct", dt.date(1965, 10, 1), "month"),
    ("2024 Dec ?", dt.date(2024, 12, 1), "month"),
    ("1962 Q3?", dt.date(1962, 7, 1), "quarter"),
    ("1981?", dt.date(1981, 1, 1), "year"),
    ("1980s?", dt.date(1980, 1, 1), "decade"),
    ("*", None, None), ("?", None, None), (None, None, None),
])  # fmt: skip
def test_dates(text, first, known):
    frame = pl.DataFrame({"d": [text]}, schema={"d": pl.String})
    found = frame.select(source.day("d").alias("day"), source.precision("d").alias("known"))
    assert found.row(0) == (first, known)


def test_a_new_status_stops_the_build(tmp_path):
    for name, text in FILES.items():
        (tmp_path / f"{name}.tsv").write_text(text.replace("	DK	", "	WARP	"))
    with pytest.raises(source.SourceError, match="WARP"):
        build.build(tmp_path, tmp_path / "test.duckdb")


def test_a_missing_file(tmp_path):
    with pytest.raises(source.SourceError, match=r"satcat\.tsv"):
        source.read(tmp_path)


def test_where_an_object_came_from(con):
    found = rows(
        con,
        """SELECT catalogue_number, catalogue, came_from_number, object_name
        FROM mart.fct_catalogue_entry
        LEFT JOIN mart.dim_space_object ON space_object_key = came_from_key
        WHERE catalogue_number IN ('S2', 'S4', 'A7') ORDER BY 1""",
    )
    assert found == [
        ("A7", "auxiliary", "R3", None),
        ("S2", "standard", "A7", "Adapter"),
        ("S4", "standard", "S3", "OV-102"),
    ]


def test_a_station_has_the_name_of_its_first_module(con):
    found = rows(
        con,
        """SELECT DISTINCT a.object_name, s.object_name FROM mart.fct_phase
        JOIN mart.dim_space_object a ON a.space_object_key = attached_to_key
        JOIN mart.dim_space_object s ON s.space_object_key = station_key""",
    )
    assert sorted(found) == [("Mir", "Mir"), ("Port", "Mir")]


def test_a_list_that_is_not_complete_stops_the_build(tmp_path):
    for name, text in FILES.items():
        (tmp_path / f"{name}.tsv").write_text(text)
    lines = FILES["ecat"].split("\n")
    more = [*lines, lines[1].replace("A1", "S100002", 1)]
    (tmp_path / "ecat.tsv").write_text("\n".join(more))
    with pytest.raises(source.SourceError, match="S100002"):
        build.build(tmp_path, tmp_path / "test.duckdb")
