# Findings

GCAT release 1.8.9, read on 28 December 2026.

## The ten answers

| Question | Answer |
|---|---|
| How many different objects? | 69,802 in 69,972 entries. 170 are flights of a ship that flew before |
| Which break-ups left the most fragments that are still in orbit? | Feng Yun 1C in 2007: 2,307 of the 3,533 in the catalogue. Then two stages of the Chang Zheng 6A, with 608 and 571, and between them Kosmos-2251 with 606 |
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
- **Most satellites come loose from something that isn't in the standard catalogue**, such as the adapter on the rocket. Those are in GCAT's auxiliary
  catalogue, which we don't read yet. So `came_from` is empty for about two in three satellites, and only `came_from_number` says what it was.
- **GCAT marks one ship that flew again**, though many did. We take the serial number of the Space Shuttle, Dragon and the X-37B from the name. Others, such as
  the SPAS platforms and three communications satellites that were brought back, still count more than once.
- **A break-up isn't in GCAT as such.** Fragments that came from the same object at the same moment are one break-up here. That includes pieces that only came
  off, which the vocabulary wouldn't call one.
- **The number with a launch code** is GCAT's own judgement of how much of a launch succeeded.
- **27 entries are left out**: 26 that GCAT itself says were never an object, and one without a type.

## What building this tells us about termloom and varda

| | What happened | What we did here | What the tool could do |
|---|---|---|---|
| E11 | varda said that a launch can't have a date: *happened on* belongs to an *occurrent*, and the file from termloom didn't say that a *Planned Act* is one. It left out the class between them | Repaired it in termloom | Have all broader outside classes in the digest |

Repaired in termloom after 0.23.0: E11.

**What went well.** varda found no other mistakes in how the tables use the ontology, and its 82 checks on the rows all pass. Five measures have no term yet: mass,
success share, perigee, apogee and inclination. They went to the vocabulary as requests.
