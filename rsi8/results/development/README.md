# RSI-8: what was tried before the registered test

Development of 2026-12-21 (UTC). Train and development families only (`episodes.TRAIN`,
`episodes.DEV`), development seeds (9000 and up). No sealed family was touched.

**Pilot 1 (the measure).** An improver's result on an episode was first measured as its product
against the episode's starting solver. On 60 train-family episodes the designed rule, separable
CMA-ES, SNES and RSI-7's final rule (designed start, seed 1, generation 8) all scored about -0.69
(a blank rule -0.23): against a blank start any competent product looks equally good, and the
measure cannot tell good improvers apart. The measure was changed to one product against another
on the same episode (`episodes.versus`).

**Pilot 2 (head to head; 80 train-family episodes; episodes of 120 candidates, 9 problems a
generation).** The designed rule against separable CMA-ES as improvers: +0.012 (standard error
0.023; no difference). SNES against separable CMA-ES: -0.007. A blank rule against the designed
rule: +0.741. **RSI-7's final rule against the designed rule: +0.168 (0.030): the rule RSI-7
improved is a clearly worse improver than the rule it started from**, which RSI-7's own improver
test showed only faintly (-0.008). Pairs differ with a standard deviation of about 0.21 an
episode, so a gate of 100 episodes sees differences above about 0.045.
A three-generation level-2 loop (seed 9601; 12 candidates, 2 episodes a generation, step 0.2, the
best of the mean and four elite recommended, gate of 60 + 40 episodes): both arms tried (`rec`,
`hand:sepcma`) adopted one of three candidates; candidates were better by 0.03 to 0.06 at the gate
and mostly failed it for want of power; the recommended candidate was nearly always an elite
sample picked on eight noisy episodes, and the one time the mean was picked it was significantly
worse (+0.064).

**Changes after pilot 2.** Cheaper episodes (80 candidates, 6 problems a generation, dimensions to
32: 0.095 CPU-seconds each) so that more of them can be afforded; 3 episodes a generation; the
search's mean recommended (no elite); gate of 150 + 100 episodes.

**Pilot 3 (seed 9602, four generations, the settings of the plan except the step).** Monitor: the
improver's products against those of separable CMA-ES on 60 train-family and 40 development-family
episodes (negative: a better improver than separable CMA-ES). Start: -0.009 and -0.038.

| Arm, step | adopted | gate differences of the four generations | monitor after generation 4 (train, development) |
| --- | --- | --- | --- |
| `rec`, 0.1 | 2 of 4 | -0.036, -0.039, +0.010, -0.001 | -0.117, -0.090 |
| `rec`, 0.2 | 2 of 4 | -0.069, -0.059, +0.019, +0.005 | -0.116, -0.128 |
| `tern`, 0.1 | 2 of 4 | -0.020, -0.056, +0.001, -0.041 | -0.069, -0.117 |
| `hand:sepcma`, 0.1 | 1 of 4 | +0.002, -0.050, +0.007, -0.019 | -0.048, -0.106 |

The level-2 loop does move the improver: after two adoptions it beats separable CMA-ES as an
improver by about 0.1. The gain came in the first two generations and then stopped in the
recursive arm. A level-2 generation costs about 75 CPU-seconds.

**Pilot 4 (seed 9602, four generations, step 0.2 for the two arms that pilot 3 ran at 0.1 only),**
so that no arm is registered at a step it was never run at.

| Arm, step | adopted | gate differences of the four generations | monitor after generation 4 (train, development) |
| --- | --- | --- | --- |
| `tern`, 0.2 | 2 of 4 | -0.034, -0.079, -0.025, +0.018 | -0.077, -0.116 |
| `hand:sepcma`, 0.2 | 2 of 4 | -0.039, -0.040, +0.055, -0.023 | -0.093, -0.188 |

At 0.2 every arm adopted its first two candidates and none after them, so the plan takes one
step, 0.2, for every arm. Of the six candidates of generations 3 and 4 at this step, none passed
the gate, and their differences lie on both sides of zero: with three episodes a candidate, a
level-2 search no longer finds what the gate can confirm (a difference of about 0.03). Whether an
improved improver gets past that is what the plan's second swap test (B1) and its late-gain
reading ask. The arm in which separable CMA-ES searches did about as well as the recursive arm on
this seed.

**A dry run of the whole pipeline** (loops, both swap tests, RSI-7's improver test, the panel and
the reading) at toy size, on development families and the development panel, to find faults in
the code before the plan was fixed. Its numbers mean nothing and are not kept.

Records: `pilot2/`, `p3_s010/`, `p3_s020/`, `p4_s020/` (pilot 2's records were made with the
episode size and settings of that time, which the files state).
