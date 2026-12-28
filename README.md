# Space object mart

Satellites, rocket stages and debris: which launch brought them to space, who they belong to, and what became of them. Made from
[GCAT](https://planet4589.org/space/gcat), and described with [varda](https://mluttikh.github.io/varda/).

**Status: first version, up to about July 2026.** It has 69,972 entries of GCAT's standard catalogue, 12,036 of its auxiliary catalogue, and 76,046
launches. The objects with a number from 100,000 are in files of their own, which it doesn't read yet. The words, the classes and the
relations are in the Space Object Vocabulary, which is built on BFO and the Common Core Ontologies.

## Build it

```console
uv venv && uv pip install -e . --group dev
space-object-mart data/gcat-1.8.9-2026-12-28 --answers
```

The first argument is the folder with GCAT's files: `satcat`, `auxcat`, `ecat`, `psatcat`, `launch`, `lv`, `orgs` and `sites`, each as `.tsv`. You get
a [DuckDB](https://duckdb.org) file with these tables in the schema `mart`:

| | One row per |
|---|---|
| `fct_catalogue_entry` | object during one flight: its launch, its mass, and when it stopped working |
| `fct_phase` | period in which an object stays in the same state, such as docked |
| `fct_phase_owner` | owner of an object during a phase |
| `fct_break_up` | object that fell apart, with the number of its fragments |
| `fct_launch` | launch, also of the many that never meant to stay in space |

`--answers` also answers the ten questions of the vocabulary. Each answer says what it leaves out.

## Before you count

- **What is in orbit now** is a phase with `is_current`. An entry has at most one.
- **Choose a catalogue.** `catalogue = 'standard'` gives what others count too. The auxiliary one has parts without a number of their own.
- **An entry isn't an object.** Columbia flew 28 times, so it has 28 entries and one row in `dim_space_object`.
- **Take `launch_designation` for the launch**, not the piece designation. For 681 entries they differ.
- **A date can be a guess at the first day.** The columns that end with `_known_to` say whether the day, the month or only the year is known.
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
