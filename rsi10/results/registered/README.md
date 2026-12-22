# RSI-10: the registered test

Written by `rsi10/experiments/report.py` from the records of the exams: 16 lives an arm, 64 days, 22 streams.
An advantage is 100 times the mean logarithm of the ratio of the code lengths of the unseen parts (the last quarter of each stream); positive favours the first side.

## The readings that decide

| Reading | What it says if it holds | Advantage | Kinds in favour | p over kinds | after Holm | Lives in favour | p over lives | CPU | Holds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **A1** | it acquires never-met kinds better than at birth | +10.49% | 21 of 22 | < 0.0001 | 0.0006 | 16 of 16 | < 0.0001 | 0.94 | **yes** |
| **B1** | awake, the author of the last day beats the author of birth | +5.02% | 22 of 22 | < 0.0001 | 0.0001 | 16 of 16 | < 0.0001 | 1.04 | **yes** |
| **B2** | asleep, the author of the last day beats the author of birth | +1.18% | 21 of 22 | < 0.0001 | 0.0001 | 16 of 16 | < 0.0001 | 1.10 | **yes** |
| **C1** | a life with the learner of the day as author beats one with the learner of birth | +2.54% | 21 of 22 | 0.0002 | 0.0012 | 16 of 16 | < 0.0001 | 1.05 | **yes** |
| **G1** | a life that writes its frame beats the same life in RSI-9's frame | +0.53% | 18 of 22 | 0.6857 | 0.6857 | 10 of 16 | 0.1306 | 0.93 | no |

By the plan's rule the claim (A1, B1 and B2) **holds**; C1, that the recursion pays, **holds**; G1, that writing its frame pays, **does not hold**. Holm's correction runs over 22 comparisons, 17 of them of earlier protocols. The test of a take-off, T, **does not hold**: a day brought -0.0077% from day 16 to day 32 and +0.0048% from day 64 to day 128.

## The second family

| Reading | What it says if it holds | Advantage | Kinds in favour | p over kinds | after Holm | Lives in favour | p over lives | CPU | Holds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **C2** | a life with the learner of the day as author beats one with hand-written variation | +0.87% | 19 of 22 | 0.0002 | 0.0014 | 14 of 16 | 0.0003 | 1.06 | **yes** |
| **D1** | the improver goes on getting better with age | +0.10% a doubling | 16 of 22 | 0.1178 | 0.3534 | 12 of 16 | 0.0585 | 0.98 | no |
| **D2** | the system goes on getting better with age | +0.15% a doubling | 19 of 22 | 0.2774 | 0.5549 | 12 of 16 | 0.0038 | 0.98 | no |
| **D3** | its lead over the frozen system widens with age | -0.20% a doubling | 6 of 22 | 0.0254 | 0.1016 | 2 of 16 | 0.0067 | 1.05 | no |
| **E1** | its improver beats hand-written variation | +0.85% | 17 of 22 | 0.0194 | 0.0971 | 12 of 16 | 0.0024 | 1.04 | no |
| **E2** | its improver beats the frozen improver | +4.13% | 21 of 22 | < 0.0001 | 0.0004 | 16 of 16 | < 0.0001 | 1.04 | **yes** |
| **G2** | its lead over the same life in RSI-9's frame widens with age | -0.35% a doubling | 5 of 22 | 0.0053 | 0.0318 | 2 of 16 | 0.0003 | 0.93 | no |
| **T** | take-off: late in life it gains more a day than in its middle | +0.01% a day | 8 of 22 | 0.5386 | 0.5549 | 7 of 16 | 0.3555 | 1.00 | no |

## From age to age

What each doubling of the age added (%, mean over kinds and lives; p over kinds, not corrected).

| | day 4 to 8 | day 8 to 16 | day 16 to 32 | day 32 to 64 |
| --- | --- | --- | --- | --- |
| the system (D2) | +0.53 (p 0.0876) | -0.06 (p 0.7797) | +0.09 (p 0.3824) | +0.15 (p 0.1087) |
| its lead over the frozen system (D3) | -0.65 (p 0.0198) | -0.20 (p 0.1736) | -0.03 (p 0.7746) | -0.01 (p 0.9604) |
| its lead over the same life in RSI-9's frame (G2) | -0.08 (p 0.7918) | -0.49 (p 0.0871) | -0.54 (p 0.0361) | -0.15 (p 0.2686) |
| its improver, on one fixed learner (D1) | -0.13 (p 0.4143) | +0.45 (p 0.0012) | -0.01 (p 0.9633) | -0.03 (p 0.9030) |

How well its author foresees another life's useful lines (bits a line, the last 300 of that life's record after reading the rest):

| day 0 | day 4 | day 8 | day 16 | day 32 | day 64 | by hand |
| --- | --- | --- | --- | --- | --- | --- |
| 28.7 | 19.7 | 19.4 | 19.4 | 19.4 | 19.4 | 20.3 |

The author of day 64, after reading only the last 30: 23.8, 100: 22.7, 300: 21.1, 1000: 20.2, 3000: 19.7 lines.

## Every job

Bits a byte of the unseen parts, geometric mean over kinds and lives, before and after rewriting; tries in full, CPU seconds and modelled seconds a stream.

| Job | before | after | tries | CPU | modelled |
| --- | --- | --- | --- | --- | --- |
| birth | 4.3527 | 1.3216 | 51 | 4.42 | 5.92 |
| birth+ | 4.3527 | 1.2991 | 61 | 5.35 | 7.30 |
| system self 4 | 1.2899 | 1.1986 | 29 | 4.26 | 5.71 |
| system self 8 | 1.2311 | 1.1922 | 20 | 4.16 | 5.72 |
| system self 16 | 1.2301 | 1.1929 | 18 | 4.16 | 5.70 |
| system self 32 | 1.2276 | 1.1918 | 15 | 4.20 | 5.81 |
| system self 64 | 1.2236 | 1.1900 | 15 | 4.16 | 5.83 |
| system fixed 4 | 1.3076 | 1.2202 | 40 | 4.52 | 5.61 |
| system fixed 8 | 1.2950 | 1.2127 | 40 | 4.49 | 5.60 |
| system fixed 16 | 1.2931 | 1.2075 | 39 | 4.49 | 5.59 |
| system fixed 32 | 1.2892 | 1.1999 | 39 | 4.48 | 5.60 |
| system fixed 64 | 1.2876 | 1.1963 | 39 | 4.46 | 5.60 |
| system fixed 64+ | 1.2876 | 1.1906 | 50 | 5.43 | 6.93 |
| system frozen 4 | 1.3192 | 1.2404 | 38 | 4.12 | 5.54 |
| system frozen 8 | 1.2592 | 1.2258 | 31 | 4.07 | 5.50 |
| system frozen 16 | 1.2559 | 1.2241 | 30 | 4.01 | 5.49 |
| system frozen 32 | 1.2523 | 1.2226 | 28 | 4.02 | 5.50 |
| system frozen 64 | 1.2475 | 1.2206 | 24 | 3.98 | 5.53 |
| system frozen 64+ | 1.2475 | 1.2167 | 31 | 4.89 | 6.86 |
| system hand 64 | 1.2291 | 1.2004 | 16 | 3.92 | 5.68 |
| author last | 1.5622 | 1.1812 | 40 | 4.78 | 5.67 |
| author birth | 1.5622 | 1.2421 | 48 | 4.62 | 5.69 |
| author birth+ | 1.5622 | 1.2353 | 58 | 5.62 | 7.03 |
| improver self 0 | 1.5622 | 1.2494 | 47 | 4.62 | 5.75 |
| improver self 4 | 1.5622 | 1.1982 | 41 | 4.72 | 5.72 |
| improver self 8 | 1.5622 | 1.1998 | 39 | 4.72 | 5.74 |
| improver self 16 | 1.5622 | 1.1944 | 38 | 4.65 | 5.71 |
| improver self 32 | 1.5622 | 1.1944 | 38 | 4.63 | 5.72 |
| improver self 64 | 1.5622 | 1.1948 | 38 | 4.63 | 5.71 |
| improver fixed 64 | 1.5622 | 1.1887 | 39 | 4.73 | 5.88 |
| improver frozen 64 | 1.5622 | 1.2452 | 50 | 4.47 | 5.58 |
| improver hand 64 | 1.5622 | 1.2050 | 44 | 4.45 | 5.62 |

## Kind by kind

| Kind | A1 | B1 | B2 | C1 | G1 |
| --- | --- | --- | --- | --- | --- |
| prices_csv | +45.4 | +16.5 | +1.2 | +7.0 | +2.5 |
| dynamics_lorenz96 | +2.9 | +15.2 | -1.0 | +5.7 | -10.1 |
| elevation_int16 | +6.0 | +5.5 | +1.2 | +4.7 | -1.3 |
| sql_dump | +20.7 | +10.6 | +1.2 | +4.4 | +4.7 |
| genome_annotation | +15.3 | +5.7 | +1.8 | +4.1 | +1.0 |
| forms_labelled | +10.2 | +5.4 | +1.0 | +3.5 | +2.3 |
| train_whistle_pcm16 | +5.2 | +4.3 | +0.8 | +3.5 | -0.4 |
| mesh_obj | +11.4 | +3.5 | +1.5 | +3.5 | +2.2 |
| exoplanet_xml | +10.9 | +5.3 | +1.7 | +3.1 | +2.3 |
| code_lisp | +14.3 | +2.4 | +1.4 | +3.0 | +1.9 |
| verse_finnish | +12.2 | +2.1 | +1.1 | +2.8 | +1.0 |
| code_fortran | +10.8 | +3.7 | +1.5 | +2.3 | +1.8 |
| brain_scan_int16 | +33.8 | +5.1 | +2.9 | +2.3 | +8.6 |
| protein_structures | +7.3 | +4.7 | +2.1 | +2.2 | +0.4 |
| scripts_non_latin | +8.7 | +2.2 | +1.5 | +2.2 | +2.7 |
| coastlines_geojson | +5.8 | +1.9 | +0.4 | +2.0 | +1.3 |
| machine_code_arm64 | +4.4 | +2.7 | +0.6 | +1.4 | +2.1 |
| music_midi | +6.7 | +2.6 | +1.0 | +1.3 | +1.0 |
| eeg_int16 | +1.9 | +1.0 | +0.4 | +1.2 | +0.4 |
| webassembly | +7.6 | +2.8 | +0.6 | +1.2 | +4.2 |
| font_outlines | +3.4 | +1.4 | +0.2 | +0.9 | +1.8 |
| agent_log_maze | -14.1 | +5.6 | +2.9 | -6.6 | -18.7 |

## Life by life

| Reading | seed 33 | seed 34 | seed 35 | seed 36 | seed 37 | seed 38 | seed 39 | seed 40 | seed 41 | seed 42 | seed 43 | seed 44 | seed 45 | seed 46 | seed 47 | seed 48 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A1 | +10.7 | +11.9 | +12.6 | +10.3 | +12.8 | +10.0 | +8.1 | +8.2 | +10.8 | +13.0 | +9.1 | +11.0 | +11.2 | +9.3 | +9.1 | +9.7 |
| B1 | +3.6 | +5.1 | +6.0 | +4.1 | +5.0 | +4.8 | +4.6 | +6.6 | +4.8 | +4.8 | +5.1 | +5.1 | +5.3 | +6.4 | +4.3 | +4.8 |
| B2 | +1.0 | +1.5 | +1.3 | +1.5 | +1.5 | +0.7 | +0.9 | +0.8 | +1.2 | +0.3 | +1.5 | +1.2 | +1.5 | +1.5 | +1.0 | +1.5 |
| C1 | +5.5 | +2.1 | +2.4 | +2.9 | +3.4 | +1.9 | +1.4 | +2.0 | +2.6 | +3.4 | +0.8 | +1.8 | +2.6 | +3.3 | +2.4 | +2.3 |
| G1 | +0.5 | -0.7 | +2.3 | +0.9 | +1.6 | -0.6 | -0.7 | +1.2 | +1.0 | +1.9 | -1.6 | +2.1 | -0.1 | +2.0 | +0.5 | -1.9 |

## Other programs on the same halves

For scale only. These programs do not search and take milliseconds; the PAQ family, the strongest of this sort, was not measured.

| Program | bits a byte | the system, rewritten, against it | not rewritten |
| --- | --- | --- | --- |
| xz | 1.6076 | +30.1% (20 of 22 kinds) | +27.3% (20) |
| bzip2 | 1.8649 | +44.9% (21 of 22 kinds) | +42.1% (21) |
| brotli | 1.6870 | +34.9% (20 of 22 kinds) | +32.1% (20) |
| ppmd3 | 2.1845 | +60.7% (22 of 22 kinds) | +58.0% (22) |
| ppmd4 | 1.9969 | +51.8% (22 of 22 kinds) | +49.0% (22) |
| ppmd6 | 1.8620 | +44.8% (22 of 22 kinds) | +42.0% (22) |
| ppmd8 | 1.8006 | +41.4% (22 of 22 kinds) | +38.6% (22) |
| the best of them on every stream | 1.5017 | +23.3% (20 of 22 kinds) | +20.5% (20) |
| the learner written by hand | 1.5622 | +27.2% (22 of 22 kinds) | +24.4% (22) |

## Files beside this one

| File | What it holds |
| --- | --- |
| `awake_*.json.gz` | the exams awake, one row a job and a stream: seed and part in the name |
| `asleep_*.json.gz` | the exams asleep: every successor's bits on every stream |
| `others.json.gz` | the other programs and the learner written by hand on the same halves |
| `lives.json.gz` | of every life: the SHA-256 of its file, the learner after every sleep that changed it, what every day brought |
| `reading.json` | the registered reading (`experiments/reading.py`), by reading, kind and life |
| `recheck.txt` | the same readings by a program that shares no code with it (`experiments/recheck.py`) |
| `foresight.json` | how well the authors foresee another life's useful lines (`experiments/foresight.py`) |
| `after_reading.json` | comparisons that were not registered, made after the reading (`experiments/after_reading.py`) |
| `growth.png` | the figure |
