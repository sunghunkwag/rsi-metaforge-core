# RSI-9: the registered test with the repaired core (PLAN_2.md)

Written by `rsi9/experiments/report.py` from the records of the exams: 16 lives an arm, 128 days, 88 streams.
An advantage is 100 times the mean logarithm of the ratio of the code lengths of the unseen halves; positive favours the first side.

## The readings that decide

| Reading | What it says if it holds | Advantage | Kinds in favour | p over kinds | after Holm | Lives in favour | p over lives | CPU | Holds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **A1** | it acquires never-met kinds better than at birth | +9.36% | 22 of 22 | < 0.0001 | < 0.0001 | 16 of 16 | < 0.0001 | 1.12 | **yes** |
| **B1** | awake, the author of the last day beats the author of birth | +5.28% | 22 of 22 | < 0.0001 | < 0.0001 | 16 of 16 | < 0.0001 | 1.07 | **yes** |
| **B2** | asleep, the author of the last day beats the author of birth | +0.91% | 20 of 22 | 0.0011 | 0.0045 | 16 of 16 | < 0.0001 | 1.14 | **yes** |
| **C1** | a life with the learner of the day as author beats one with the learner of birth | +3.96% | 22 of 22 | < 0.0001 | < 0.0001 | 16 of 16 | < 0.0001 | 1.01 | **yes** |

By the plan's rule the claim (A1, B1 and B2) **holds**, and C1, that the recursion pays, **holds**. Holm's correction runs over 17 comparisons, thirteen of them of earlier protocols.

## The second family

| Reading | What it says if it holds | Advantage | Kinds in favour | p over kinds | after Holm | Lives in favour | p over lives | CPU | Holds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **C2** | a life with the learner of the day as author beats one with hand-written variation | -0.28% | 13 of 22 | 0.9587 | 1.0000 | 7 of 16 | 0.5776 | 0.95 | no |
| **C3** | a life with the learner of the day as author beats one with random programs | +6.07% | 22 of 22 | < 0.0001 | < 0.0001 | 16 of 16 | < 0.0001 | 1.10 | **yes** |
| **D1** | the improver goes on getting better with age | +0.25% a doubling | 20 of 22 | < 0.0001 | < 0.0001 | 16 of 16 | < 0.0001 | 1.02 | **yes** |
| **D2** | the system goes on getting better with age | +0.36% a doubling | 22 of 22 | < 0.0001 | < 0.0001 | 16 of 16 | < 0.0001 | 1.03 | **yes** |
| **D3** | its lead over the frozen system widens with age | +0.17% a doubling | 17 of 22 | 0.0064 | 0.0192 | 13 of 16 | 0.0016 | 1.01 | **yes** |
| **E1** | its improver beats hand-written variation | -0.40% | 14 of 22 | 0.9704 | 1.0000 | 5 of 16 | 0.3876 | 0.96 | no |
| **E2** | its improver beats the frozen improver | +4.37% | 22 of 22 | < 0.0001 | < 0.0001 | 16 of 16 | < 0.0001 | 1.03 | **yes** |
| **F1** | the council, parts that exchange vectors, beats trying lines one by one | +3.21% | 21 of 22 | < 0.0001 | < 0.0001 | 16 of 16 | < 0.0001 | 0.62 | **yes** |

## From age to age

What each doubling of the age added (%, mean over kinds and lives; p over kinds, not corrected).

| | day 4 to 8 | day 8 to 16 | day 16 to 32 | day 32 to 64 | day 64 to 128 |
| --- | --- | --- | --- | --- | --- |
| the system (D2) | +0.25 (p 0.0376) | +0.11 (p 0.0563) | +0.44 (p < 0.0001) | +0.53 (p < 0.0001) | +0.48 (p < 0.0001) |
| its lead over the frozen system (D3) | -0.24 (p 0.0802) | +0.12 (p 0.0707) | +0.22 (p 0.0083) | +0.35 (p 0.0032) | +0.30 (p 0.0374) |
| its improver, on one fixed learner (D1) | +0.11 (p 0.3901) | +0.09 (p 0.1976) | +0.33 (p 0.0015) | +0.48 (p 0.0112) | +0.12 (p 0.2220) |

How well its author foresees another life's useful lines (bits a line, the last 300 of that life's record after reading the rest):

| day 0 | day 4 | day 8 | day 16 | day 32 | day 64 | day 128 | by hand |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 25.2 | 16.5 | 16.5 | 16.5 | 16.5 | 16.5 | 16.5 | 16.9 |

The author of day 128, after reading only the last 30: 19.7, 100: 18.7, 300: 17.4, 1000: 16.9, 3000: 16.6 lines.

## Every job

Bits a byte of the unseen halves, geometric mean over kinds and lives, before and after rewriting; tries in full, CPU seconds and modelled seconds a stream.

| Job | before | after | tries | CPU | modelled |
| --- | --- | --- | --- | --- | --- |
| birth | 4.4840 | 1.5331 | 41 | 1.19 | 0.89 |
| birth+ | 4.4840 | 1.5153 | 50 | 1.46 | 1.09 |
| system self 4 | 1.4999 | 1.4216 | 26 | 1.29 | 0.85 |
| system self 8 | 1.4890 | 1.4180 | 27 | 1.30 | 0.84 |
| system self 16 | 1.4850 | 1.4164 | 28 | 1.31 | 0.84 |
| system self 32 | 1.4801 | 1.4102 | 28 | 1.32 | 0.84 |
| system self 64 | 1.4800 | 1.4028 | 28 | 1.33 | 0.84 |
| system self 128 | 1.4765 | 1.3961 | 28 | 1.33 | 0.84 |
| system frozen 4 | 1.5320 | 1.4679 | 34 | 1.26 | 0.83 |
| system frozen 8 | 1.5173 | 1.4608 | 34 | 1.29 | 0.83 |
| system frozen 16 | 1.5164 | 1.4609 | 34 | 1.30 | 0.83 |
| system frozen 32 | 1.5116 | 1.4576 | 34 | 1.30 | 0.83 |
| system frozen 64 | 1.5103 | 1.4550 | 33 | 1.31 | 0.83 |
| system frozen 128 | 1.5078 | 1.4524 | 33 | 1.32 | 0.83 |
| system frozen 128+ | 1.5078 | 1.4484 | 41 | 1.64 | 1.03 |
| system hand 128 | 1.4774 | 1.3922 | 34 | 1.40 | 0.84 |
| system soup 128 | 1.5191 | 1.4835 | 25 | 1.21 | 0.83 |
| author last | 1.7326 | 1.3871 | 36 | 1.28 | 0.85 |
| author birth | 1.7326 | 1.4624 | 41 | 1.20 | 0.85 |
| author birth+ | 1.7326 | 1.4566 | 50 | 1.49 | 1.05 |
| improver self 0 | 1.7326 | 1.4699 | 39 | 1.17 | 0.85 |
| improver self 4 | 1.7326 | 1.4202 | 32 | 1.23 | 0.86 |
| improver self 8 | 1.7326 | 1.4186 | 33 | 1.23 | 0.86 |
| improver self 16 | 1.7326 | 1.4173 | 34 | 1.24 | 0.85 |
| improver self 32 | 1.7326 | 1.4127 | 34 | 1.25 | 0.85 |
| improver self 64 | 1.7326 | 1.4059 | 34 | 1.25 | 0.86 |
| improver self 128 | 1.7326 | 1.4043 | 34 | 1.26 | 0.86 |
| one by one, improver self 128 | 1.7326 | 1.4501 | 149 | 2.02 | 0.85 |
| improver frozen 128 | 1.7326 | 1.4670 | 43 | 1.23 | 0.84 |
| improver hand 128 | 1.7326 | 1.3987 | 43 | 1.32 | 0.85 |
| improver soup 128 | 1.7326 | 1.5097 | 35 | 1.13 | 0.85 |

## Kind by kind

| Kind | A1 | B1 | B2 | C1 |
| --- | --- | --- | --- | --- |
| dynamics_lorenz96 | +13.5 | +21.6 | -2.8 | +14.6 |
| elevation_int16 | +10.2 | +7.7 | +1.5 | +7.3 |
| train_whistle_pcm16 | +9.7 | +6.0 | +0.8 | +6.9 |
| mesh_obj | +20.2 | +5.5 | +1.0 | +6.8 |
| brain_scan_int16 | +8.0 | +6.6 | +1.0 | +6.5 |
| agent_log_maze | +7.8 | +16.9 | +2.7 | +4.7 |
| scripts_non_latin | +10.7 | +2.3 | +1.4 | +3.9 |
| sql_dump | +12.4 | +4.8 | +1.5 | +3.9 |
| protein_structures | +8.4 | +5.5 | +2.6 | +3.9 |
| prices_csv | +12.2 | +5.5 | +1.6 | +3.4 |
| code_fortran | +10.4 | +5.0 | +1.3 | +2.9 |
| code_lisp | +12.8 | +2.9 | +1.3 | +2.9 |
| forms_labelled | +7.5 | +2.6 | +0.6 | +2.7 |
| genome_annotation | +13.8 | +4.6 | +1.6 | +2.7 |
| machine_code_arm64 | +6.5 | +3.6 | +0.4 | +2.5 |
| exoplanet_xml | +11.2 | +3.0 | +1.6 | +2.3 |
| coastlines_geojson | +5.5 | +1.8 | +0.1 | +2.2 |
| music_midi | +6.3 | +3.0 | +0.1 | +2.0 |
| verse_finnish | +7.1 | +1.2 | +0.8 | +2.0 |
| eeg_int16 | +2.7 | +1.7 | +0.7 | +1.7 |
| webassembly | +5.9 | +3.2 | +0.2 | +0.7 |
| font_outlines | +3.3 | +1.3 | -0.0 | +0.5 |

## Life by life

| Reading | seed 17 | seed 18 | seed 19 | seed 20 | seed 21 | seed 22 | seed 23 | seed 24 | seed 25 | seed 26 | seed 27 | seed 28 | seed 29 | seed 30 | seed 31 | seed 32 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A1 | +9.1 | +10.0 | +8.2 | +9.7 | +8.5 | +8.1 | +7.5 | +9.7 | +8.5 | +8.8 | +9.1 | +10.8 | +9.1 | +13.5 | +10.3 | +8.9 |
| B1 | +6.3 | +5.1 | +4.6 | +4.7 | +5.9 | +5.3 | +5.7 | +5.1 | +5.2 | +4.8 | +4.7 | +5.6 | +4.8 | +4.8 | +4.6 | +7.4 |
| B2 | +0.9 | +1.1 | +1.0 | +0.8 | +0.8 | +0.8 | +1.3 | +0.5 | +0.5 | +1.5 | +0.4 | +1.4 | +0.2 | +0.9 | +0.7 | +1.5 |
| C1 | +3.6 | +4.1 | +3.2 | +3.2 | +3.2 | +3.6 | +3.3 | +4.2 | +2.6 | +2.9 | +3.2 | +5.8 | +4.5 | +7.9 | +4.5 | +3.4 |

## Other programs on the same halves

For scale only. These programs do not search and take milliseconds; the PAQ family, the strongest of this sort, was not measured.

| Program | bits a byte | the system, rewritten, against it | not rewritten |
| --- | --- | --- | --- |
| xz | 1.8985 | +30.7% (21 of 22 kinds) | +25.1% (21) |
| bzip2 | 1.9677 | +34.3% (21 of 22 kinds) | +28.7% (21) |
| brotli | 1.8878 | +30.2% (21 of 22 kinds) | +24.6% (21) |
| ppmd3 | 2.2370 | +47.1% (22 of 22 kinds) | +41.5% (22) |
| ppmd4 | 2.0805 | +39.9% (22 of 22 kinds) | +34.3% (22) |
| ppmd6 | 1.9772 | +34.8% (22 of 22 kinds) | +29.2% (22) |
| ppmd8 | 1.9251 | +32.1% (22 of 22 kinds) | +26.5% (21) |
| the best of them on every stream | 1.7403 | +22.0% (21 of 22 kinds) | +16.4% (20) |
| the learner written by hand | 1.7326 | +21.6% (22 of 22 kinds) | +16.0% (22) |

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
