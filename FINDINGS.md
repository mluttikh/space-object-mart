# Findings

GCAT release 1.8.9, read on 28 December 2026.

## The ten answers

**What is in orbit "now" stands for about July 2026.** `satcat.tsv` ends at number 69,999. The later objects are in `satcat100k.tsv`, which we don't read yet. So
144 successful launches of 2026, nearly all since July, have no objects here. Only the answers about launches are complete.

All counts are of the standard catalogue.

| Question | Answer |
|---|---|
| How many different objects? | 69,802 in 69,972 entries. 170 are flights of a ship that flew before |
| Which break-ups left the most fragments that are still in orbit? | Feng Yun 1C in 2007: 2,307 of the 3,548 in both catalogues. Then two stages of the Chang Zheng 6A, with 608 and 571, and between them Kosmos-2251 with 606 |
| Which ships were docked to Mir on 1 January 1990? | Soyuz TM-8 and Progress M-2 |
| Which phases did Progress 29 go through? | Three: a free flight, docked to Kvant from 23 April to 11 May 1987, and a free flight of less than a day |
| Which launch brought a given object? | Every entry has one. For 681 the piece designation names another launch |
| Which share of the launches was a success, for each type? | Falcon 9: 99.7% of 714. Soyuz-U: 97.0% of 633. Chang Zheng 2D: all 105 |
| How many launches from each site? | Plesetsk 1,688, Baikonur 1,559, Cape Canaveral 1,110 |
| Which satellites are in orbit and don't work? | 3,307, beside 15,716 that do and 1 that nobody knows |
| How many objects in each orbit type? | Low Earth orbit 28,019, of which 47% is debris. Geosynchronous 1,771 (69%), medium 1,486 (88%), highly elliptical 1,272 (96%), transfer 958 (99%) |
| Which satellites have outlived their owner? | 63 |

The counts of what is in orbit, of Falcon 9 and of Baikonur were made a second time from the files themselves, with other queries. They are the same.

## What to know about the data

- **`satcat` only has the first phase of an object.** The later ones are in `ecat`. Without them, a ship that docked never leaves.
- **We know what 27,804 of the 27,852 satellites came loose from.** For that you need the auxiliary catalogue: without it, it was 9,834. Most came from a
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
- **Entries without a type, or that GCAT itself says were never an object, are left out**: 27 in the standard and 68 in the auxiliary catalogue.

## What building this tells us about termloom and varda

| | What happened | What we did here | What the tool could do |
|---|---|---|---|
| E11 | varda said that a launch can't have a date: *happened on* belongs to an *occurrent*, and the file from termloom didn't say that a *Planned Act* is one. It left out the class between them | Repaired it in termloom | Have all broader outside classes in the digest |

Repaired in termloom after 0.23.0: E11.

**What went well.** varda found no other mistakes in how the tables use the ontology, and its 84 checks on the rows all pass.

**Requests work in both directions.** Five measures had no term: mass, success share, perigee, apogee and inclination. The vocabulary got them as requests,
answered each with a term, and varda offered those five back to the right columns. They are in use now.
