# Findings

GCAT release 1.8.9, read on 28 December 2026.

## The ten answers

All counts are of the standard catalogue.

| Question | Answer |
|---|---|
| How many different objects? | 71,633 in 71,805 entries. 172 are flights of a ship that flew before |
| Which break-ups left the most fragments that are still in orbit? | Feng Yun 1C in 2007: 2,308 of the 3,549 in both catalogues. Then two stages of the Chang Zheng 6A, with 608 and 571, and between them Kosmos-2251 with 606 |
| Which ships were docked to Mir on 1 January 1990? | Soyuz TM-8 and Progress M-2 |
| Which phases did Progress 29 go through? | Three: a free flight, docked to Kvant from 23 April to 11 May 1987, and a free flight of less than a day |
| Which launch brought a given object? | Every entry has one. For 684 the piece designation names another launch |
| Which share of the launches was a success, for each type? | Falcon 9: 99.7% of 714. Soyuz-U: 97.0% of 633. Chang Zheng 2D: all 105 |
| How many launches from each site? | Plesetsk 1,688, Baikonur 1,559, Cape Canaveral 1,110 |
| Which satellites are in orbit and don't work? | 3,309, beside 17,310 that do and 1 that nobody knows |
| How many objects in each orbit type? | Low Earth orbit 29,717, of which 45% is debris. Geosynchronous 1,791 (69%), medium 1,496 (88%), highly elliptical 1,280 (95%), transfer 962 (99%). GCAT has no orbit yet for 55 |
| Which satellites have outlived their owner? | 66 |

The counts of what is in orbit, of Falcon 9 and of Baikonur were made a second time from the files themselves, with other queries. They are the same.

## What to know about the data

- **`satcat` only has the first phase of an object.** The later ones are in `ecat`. Without them, a ship that docked never leaves.
- **The standard catalogue is in two files.** `satcat.tsv` ends at number 69,999, and the later objects are in `satcat100k.tsv`. Without that one, what is in orbit "now"
  is half a year old, and nothing says so. The build now stops if GCAT has a later phase of an object that is in no list. Eight successful launches of 2015 to
  2025, and four of 2026, have no object in the standard catalogue.
- **Five O3b mPOWER satellites were launched after their owner ended.** GCAT says that O3b ended on 2 April 2025 and still gives it as the owner. So the 66 satellites
  that outlived their owner are partly a matter of GCAT's bookkeeping.
- **We know what 29,424 of the 29,459 satellites came loose from.** For that you need the auxiliary catalogue: without it, it is about one in three. Most came from a
  rocket stage. For the rest `came_from_number` is all we have.
- **A ship docks to a part of a station**, and that isn't always a module. Dragon docks to an adapter. `station` says which station it is.
- **330 entries, 329 of them in the auxiliary catalogue,** have a code in `launch_designation` that is no launch.
- **One part, A09429, has two phases without an end.** Only the last one counts as current.
- **One owner has a typing error**, `AFSSd2` for `AFSSD2`. So we compare those codes in capitals.
- **GCAT marks one ship that flew again**, though many did. We take the serial number of the Space Shuttle, Dragon and the X-37B from the name. Others, such as
  the SPAS platforms and three communications satellites that were brought back, still count more than once.
- **A break-up isn't in GCAT as such.** Fragments that came from the same object at the same moment are one break-up here. That includes pieces that only came
  off, which the vocabulary wouldn't call one.
- **The number with a launch code** is GCAT's own judgement of how much of a launch succeeded.
- **Entries without a type, or that GCAT itself says were never an object, are left out**: 29 in the standard and 68 in the auxiliary catalogue.

## What building this tells us about termloom and varda

| | What happened | What we did here | What the tool could do |
|---|---|---|---|
| E11 | varda said that a launch can't have a date: *happened on* belongs to an *occurrent*, and the file from termloom didn't say that a *Planned Act* is one. It left out the class between them | Repaired it in termloom | Have all broader outside classes in the digest |

Repaired in termloom after 0.23.0: E11.

**What went well.** varda found no other mistakes in how the tables use the ontology, and its 84 checks on the rows all pass.

**Requests work in both directions.** Five measures had no term: mass, success share, perigee, apogee and inclination. The vocabulary got them as requests,
answered each with a term, and varda offered those five back to the right columns. They are in use now.

## What is missing, and since when

Asked with `space-object-mart --missing` (varda 0.11) on 31 December 2026. Nothing was missing that we can't explain:

- **The mass is empty for 99.9% of the fragments** in the standard catalogue and for 52% of the components. Of all 31,672 satellites in both catalogues, 34 have no mass.
- **The outcome isn't known for 10,652 launches**, one in seven. All of them stayed below orbit: 8,740 suborbital ones, mostly small Soviet and American sounding
  rockets, 1,450 missiles, and 462 others. Every launch to orbit has an outcome, so the answer about reliable rockets misses nothing.

| | What happened | What we did here | What the tool could do |
|---|---|---|---|
| E12 | varda's question which codes came or went lists nearly every code: a code that wasn't used in the first year counts as one that came, and the first year is 1942 or 1957 | Read past it | Over so many years, only show the codes that stopped, or that began in the last few years |
