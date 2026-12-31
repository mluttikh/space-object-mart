# Space object mart

Satellites, rocket stages and debris: which launch brought them to space, who they belong to, and what became of them. Made from
[GCAT](https://planet4589.org/space/gcat), and described with [varda](https://mluttikh.github.io/varda/).

**Status: first version, up to 27 December 2026.** It has 71,805 entries of GCAT's standard catalogue, 12,036 of its auxiliary catalogue, and 76,046
launches. The words, the classes and the relations are in the
[Space Object Vocabulary](https://github.com/mluttikh/space-object-vocabulary), which is built on BFO and the Common Core Ontologies.
An AI helped to write those definitions and the descriptions of the tables, and nobody who works with space objects has checked them yet.

## Build it

First get GCAT's ten files, about 44 MB:

```bash
mkdir -p data/gcat
for f in cat/satcat cat/satcat100k cat/auxcat cat/ecat cat/psatcat cat/psatcat100k launch/launch tables/lv tables/orgs tables/sites; do
  curl -L --output-dir data/gcat -O "https://planet4589.org/space/gcat/tsv/$f.tsv"
done
```

Then build the database:

```bash
uv venv && uv pip install -e . --group dev
uv run --no-sync space-object-mart data/gcat --answers
```

GCAT only offers its newest files, so your figures will be a little higher than those in [FINDINGS.md](FINDINGS.md). You get
a [DuckDB](https://duckdb.org) file with these tables in the schema `mart`:

| | One row per |
|---|---|
| `fct_catalogue_entry` | object during one flight: its launch, its mass, and when it stopped working |
| `fct_phase` | period in which an object stays in the same state, such as docked |
| `fct_phase_owner` | owner of an object during a phase |
| `fct_break_up` | object that fell apart, with the number of its fragments |
| `fct_launch` | launch, also of the many that never meant to stay in space |

`--answers` also answers the ten questions of the vocabulary. Each answer says what it leaves out.
`--missing` says how much of each column is empty in each year, and which codes came or went.

## Before you count

- **What is in orbit now** is a phase with `is_current`. An entry has at most one.
- **Choose a catalogue.** `catalogue = 'standard'` gives what others count too. The auxiliary one has parts without a number of their own.
- **An entry isn't an object.** Columbia flew 28 times, so it has 28 entries and one row in `dim_space_object`.
- **Take `launch_designation` for the launch**, not the piece designation. For 684 entries they differ.
- **A date can be a guess at the first day.** The columns that end with `_known_to` say whether the day, the month or only the year is known.
- **A sum of `mass` leaves out nearly all fragments**, because GCAT has no mass for them.
- **A satellite can belong to two organizations.** Then it has two rows in `fct_phase_owner`.

[FINDINGS.md](FINDINGS.md) has all we know about the data.

## Where the data comes from

Data from GCAT (J. McDowell, planet4589.org/space/gcat), under CC BY 4.0: release 1.8.9, read on 28 December 2026. The files are in
`data/`, which isn't in the repository. GCAT is updated often, so a figure is only right with the date of the files beside it.

The code is under the [MIT license](LICENSE).

## Work on it

```console
varda check     # say what is wrong
varda serve     # the website, in your browser
varda edit      # write tables in a form
varda generate  # after a change in tables/ or codes/
pytest
```
