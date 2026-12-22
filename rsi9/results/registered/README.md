# RSI-9: the first registered test

**These runs were made with a core that has a defect**: an author of more than 24 slots lost its place in its record when it was asked or wrote. It touched the arm `self` from its fourth day on and `author last`, always the first side of a comparison. By the plan's own words the run is void as a test of the system the plan describes; it is repeated with the repair ([`PLAN_2.md`](../../PLAN_2.md)). The numbers below stand as measurements of the system with the defect.

Written by `rsi9/experiments/report.py` from the records of the exams: 16 lives an arm, 128 days, 88 streams.
An advantage is 100 times the mean logarithm of the ratio of the code lengths of the unseen halves; positive favours the first side.

## The readings that decide

| Reading | What it says if it holds | Advantage | Kinds in favour | p over kinds | after Holm | Lives in favour | p over lives | CPU | Holds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **A1** | it acquires never-met kinds better than at birth | +8.78% | 22 of 22 | < 0.0001 | < 0.0001 | 16 of 16 | < 0.0001 | 1.13 | **yes** |
| **B1** | awake, the author of the last day beats the author of birth | +4.65% | 22 of 22 | < 0.0001 | < 0.0001 | 16 of 16 | < 0.0001 | 1.07 | **yes** |
| **B2** | asleep, the author of the last day beats the author of birth | +0.80% | 21 of 22 | < 0.0001 | 0.0001 | 16 of 16 | < 0.0001 | 1.11 | **yes** |
| **C1** | a life with the learner of the day as author beats one with the learner of birth | +3.09% | 22 of 22 | < 0.0001 | < 0.0001 | 16 of 16 | < 0.0001 | 1.01 | **yes** |

By the plan's rule the claim (A1, B1 and B2) **holds**, and C1, that the recursion pays, **holds**. Holm's correction runs over 13 comparisons, nine of them of earlier protocols.

## The second family

| Reading | What it says if it holds | Advantage | Kinds in favour | p over kinds | after Holm | Lives in favour | p over lives | CPU | Holds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **C2** | a life with the learner of the day as author beats one with hand-written variation | -0.79% | 7 of 22 | 0.4525 | 0.8479 | 1 of 16 | 0.0008 | 0.94 | no |
| **C3** | a life with the learner of the day as author beats one with random programs | +5.08% | 21 of 22 | < 0.0001 | < 0.0001 | 16 of 16 | < 0.0001 | 1.09 | **yes** |
| **D1** | the improver goes on getting better with age | +0.19% a doubling | 17 of 22 | 0.0004 | 0.0018 | 14 of 16 | 0.0003 | 1.02 | **yes** |
| **D2** | the system goes on getting better with age | +0.30% a doubling | 22 of 22 | < 0.0001 | < 0.0001 | 16 of 16 | < 0.0001 | 1.02 | **yes** |
| **D3** | its lead over the frozen system widens with age | +0.07% a doubling | 8 of 22 | 0.4071 | 0.8479 | 9 of 16 | 0.1569 | 1.01 | no |
| **E1** | its improver beats hand-written variation | -0.88% | 6 of 22 | 0.2826 | 0.8479 | 2 of 16 | 0.0006 | 0.94 | no |
| **E2** | its improver beats the frozen improver | +3.68% | 22 of 22 | < 0.0001 | < 0.0001 | 16 of 16 | < 0.0001 | 1.02 | **yes** |
| **F1** | the council, parts that exchange vectors, beats trying lines one by one | +3.13% | 20 of 22 | < 0.0001 | < 0.0001 | 16 of 16 | < 0.0001 | 0.60 | **yes** |

## From age to age

What each doubling of the age added (%, mean over kinds and lives; p over kinds, not corrected).

| | day 4 to 8 | day 8 to 16 | day 16 to 32 | day 32 to 64 | day 64 to 128 |
| --- | --- | --- | --- | --- | --- |
| the system (D2) | +0.36 (p 0.0002) | +0.21 (p 0.0009) | +0.33 (p 0.0027) | +0.27 (p 0.0036) | +0.36 (p < 0.0001) |
| its lead over the frozen system (D3) | -0.21 (p 0.0841) | +0.09 (p 0.2701) | +0.16 (p 0.3731) | +0.01 (p 0.9214) | +0.26 (p 0.0522) |
| its improver, on one fixed learner (D1) | +0.09 (p 0.2637) | +0.31 (p < 0.0001) | +0.22 (p 0.0374) | +0.01 (p 0.8952) | +0.33 (p 0.0014) |

How well its author foresees another life's useful lines (bits a line, the last 300 of that life's record after reading the rest):

| day 0 | day 4 | day 8 | day 16 | day 32 | day 64 | day 128 | by hand |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 25.2 | 16.6 | 16.5 | 16.6 | 16.5 | 16.5 | 16.5 | 17.0 |

The author of day 128, after reading only the last 30: 19.7, 100: 18.7, 300: 17.4, 1000: 16.9, 3000: 16.7 lines.

## Every job

Bits a byte of the unseen halves, geometric mean over kinds and lives, before and after rewriting; tries in full, CPU seconds and modelled seconds a stream.

| Job | before | after | tries | CPU | modelled |
| --- | --- | --- | --- | --- | --- |
| birth | 4.4840 | 1.5361 | 41 | 1.18 | 0.89 |
| birth+ | 4.4840 | 1.5178 | 50 | 1.45 | 1.09 |
| system self 4 | 1.5029 | 1.4285 | 26 | 1.30 | 0.85 |
| system self 8 | 1.4895 | 1.4234 | 27 | 1.33 | 0.84 |
| system self 16 | 1.4883 | 1.4204 | 27 | 1.33 | 0.84 |
| system self 32 | 1.4853 | 1.4157 | 27 | 1.33 | 0.85 |
| system self 64 | 1.4846 | 1.4120 | 27 | 1.33 | 0.85 |
| system self 128 | 1.4811 | 1.4070 | 27 | 1.33 | 0.85 |
| system frozen 4 | 1.5331 | 1.4687 | 35 | 1.26 | 0.83 |
| system frozen 8 | 1.5191 | 1.4603 | 34 | 1.28 | 0.83 |
| system frozen 16 | 1.5140 | 1.4587 | 34 | 1.29 | 0.83 |
| system frozen 32 | 1.5098 | 1.4562 | 34 | 1.30 | 0.83 |
| system frozen 64 | 1.5035 | 1.4525 | 33 | 1.32 | 0.83 |
| system frozen 128 | 1.5009 | 1.4511 | 33 | 1.32 | 0.83 |
| system frozen 128+ | 1.5009 | 1.4474 | 41 | 1.63 | 1.03 |
| system hand 128 | 1.4831 | 1.3959 | 34 | 1.42 | 0.84 |
| system soup 128 | 1.5170 | 1.4803 | 25 | 1.22 | 0.83 |
| author last | 1.7326 | 1.3971 | 35 | 1.28 | 0.85 |
| author birth | 1.7326 | 1.4636 | 41 | 1.20 | 0.85 |
| author birth+ | 1.7326 | 1.4572 | 50 | 1.49 | 1.05 |
| improver self 0 | 1.7326 | 1.4693 | 39 | 1.17 | 0.85 |
| improver self 4 | 1.7326 | 1.4279 | 32 | 1.23 | 0.86 |
| improver self 8 | 1.7326 | 1.4266 | 32 | 1.23 | 0.86 |
| improver self 16 | 1.7326 | 1.4222 | 33 | 1.24 | 0.86 |
| improver self 32 | 1.7326 | 1.4191 | 33 | 1.24 | 0.86 |
| improver self 64 | 1.7326 | 1.4189 | 33 | 1.24 | 0.86 |
| improver self 128 | 1.7326 | 1.4142 | 33 | 1.25 | 0.86 |
| one by one, improver self 128 | 1.7326 | 1.4591 | 151 | 2.07 | 0.85 |
| improver frozen 128 | 1.7326 | 1.4672 | 43 | 1.22 | 0.84 |
| improver hand 128 | 1.7326 | 1.4019 | 43 | 1.33 | 0.85 |
| improver soup 128 | 1.7326 | 1.5069 | 35 | 1.13 | 0.85 |

## Kind by kind

| Kind | A1 | B1 | B2 | C1 |
| --- | --- | --- | --- | --- |
| dynamics_lorenz96 | +10.8 | +15.5 | -0.8 | +12.1 |
| elevation_int16 | +9.8 | +6.9 | +1.2 | +7.0 |
| brain_scan_int16 | +7.4 | +5.7 | +0.8 | +6.4 |
| train_whistle_pcm16 | +8.8 | +5.3 | +0.6 | +6.4 |
| mesh_obj | +22.6 | +4.1 | +1.2 | +4.6 |
| protein_structures | +7.6 | +4.7 | +1.7 | +3.1 |
| sql_dump | +12.8 | +4.7 | +1.4 | +2.9 |
| code_fortran | +10.5 | +4.4 | +1.0 | +2.6 |
| prices_csv | +10.2 | +5.2 | +1.2 | +2.6 |
| genome_annotation | +14.1 | +4.5 | +1.1 | +2.5 |
| music_midi | +7.0 | +2.9 | +0.6 | +2.2 |
| code_lisp | +11.5 | +2.4 | +0.9 | +2.2 |
| exoplanet_xml | +10.5 | +3.2 | +1.0 | +2.1 |
| scripts_non_latin | +9.5 | +2.5 | +1.0 | +2.1 |
| machine_code_arm64 | +6.3 | +2.5 | +0.3 | +2.1 |
| agent_log_maze | +6.2 | +17.5 | +1.9 | +1.7 |
| verse_finnish | +7.0 | +1.1 | +0.7 | +1.4 |
| coastlines_geojson | +4.7 | +1.8 | +0.4 | +1.4 |
| eeg_int16 | +2.4 | +1.5 | +0.6 | +1.2 |
| forms_labelled | +4.6 | +2.6 | +0.7 | +0.5 |
| webassembly | +5.4 | +2.5 | +0.3 | +0.5 |
| font_outlines | +3.3 | +0.9 | +0.0 | +0.3 |

## Life by life

| Reading | seed 1 | seed 2 | seed 3 | seed 4 | seed 5 | seed 6 | seed 7 | seed 8 | seed 9 | seed 10 | seed 11 | seed 12 | seed 13 | seed 14 | seed 15 | seed 16 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A1 | +10.1 | +7.9 | +9.7 | +8.0 | +9.1 | +10.9 | +7.8 | +7.9 | +8.4 | +8.2 | +8.1 | +9.8 | +9.1 | +7.9 | +8.0 | +9.8 |
| B1 | +4.6 | +6.2 | +6.2 | +4.9 | +4.3 | +3.3 | +3.1 | +3.5 | +3.2 | +4.6 | +6.9 | +4.1 | +4.8 | +4.4 | +4.8 | +5.6 |
| B2 | +0.4 | +1.4 | +0.7 | +0.7 | +1.1 | +0.4 | +0.5 | +0.5 | +1.2 | +0.2 | +0.3 | +1.4 | +0.8 | +1.1 | +1.1 | +1.0 |
| C1 | +4.1 | +3.1 | +3.8 | +2.5 | +2.7 | +4.3 | +3.1 | +2.8 | +2.6 | +3.4 | +2.8 | +4.1 | +3.2 | +1.8 | +2.4 | +2.9 |

## Other programs on the same halves

For scale only. These programs do not search and take milliseconds; the PAQ family, the strongest of this sort, was not measured.

| Program | bits a byte | the system, rewritten, against it | not rewritten |
| --- | --- | --- | --- |
| xz | 1.8985 | +30.0% (21 of 22 kinds) | +24.8% (21) |
| bzip2 | 1.9677 | +33.5% (21 of 22 kinds) | +28.4% (21) |
| brotli | 1.8878 | +29.4% (21 of 22 kinds) | +24.3% (21) |
| ppmd3 | 2.2370 | +46.4% (22 of 22 kinds) | +41.2% (22) |
| ppmd4 | 2.0805 | +39.1% (22 of 22 kinds) | +34.0% (22) |
| ppmd6 | 1.9772 | +34.0% (22 of 22 kinds) | +28.9% (22) |
| ppmd8 | 1.9251 | +31.4% (22 of 22 kinds) | +26.2% (21) |
| the best of them on every stream | 1.7403 | +21.3% (21 of 22 kinds) | +16.1% (20) |
| the learner written by hand | 1.7326 | +20.8% (22 of 22 kinds) | +15.7% (22) |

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
