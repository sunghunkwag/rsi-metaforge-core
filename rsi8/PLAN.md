# RSI-8: the improver is what gets improved. The registered test

Written on 2026-12-21 (UTC), after the development recorded in
[`results/development/README.md`](results/development/README.md) and before any run of this plan.
The code that runs it is the code of the commit that adds this file; the runs are made from a
checkout of that commit. Instructions 39 and 40 of `rsi6/OWNER_DIRECTIVE.md` are what it answers.
The decision rules are those of `rsi6/RESEARCH_PLAN.md`, section 14.

## What is tested

RSI-7 selected a search rule for solving problems. Its registered result: the rule got better at
solving problems it never met, and it did not get better at improving rules. From the designed
start the later rule was slightly worse as an improver than the rule it came from (R2 -0.0082),
and a loop that replaces one incumbent solver by a better solver has no path by which a good
*improver* is selected.

RSI-8 selects for the missing thing. The object that is improved is an improver: a rule of the
same 171 numbers, used to search for better solver rules. It is scored on that job, in small fixed
jobs ("level-1 episodes": a solver rule to improve, six problems a generation from three families,
80 candidate solvers in 8 generations, the product scored on 30 fresh problems). A search for a
better improver ("level 2") scores a candidate by its products against the incumbent improver's
products on the same episodes. In the arm `rec` the rule that runs this search is the improver
itself: it searches for its own successor, on the criterion of being a better improver. A
candidate replaces the incumbent only through a gate on 250 fresh episodes, 100 of them on
families no level-2 search sees.

**The claim under test: the improver improves itself as an improver.** Two parts:

* **A1, the mechanism got better at its job.** After six generations the improver of the arm `rec`
  hands on better solvers than the improver it started from, when both are given the same jobs
  (the same solvers to improve, problems, random numbers and budget) on families that no search
  and no gate saw.
* **B1, the mechanism got better at producing its own successor.** Given the same improver to
  improve and the same budget, the improver after six generations hands on a better improver
  than the starting improver hands on.

Both are swap tests: the improvers compared differ in themselves and in nothing else. **The claim
holds when A1 and B1 both hold.** They are the two halves of the repository's hypothesis at the
level of the mechanism: A1 is what RSI-7 could not show for a competent rule, and B1 is the same
question one level up, which no published system has answered under a swap test (the literature
search made for instruction 39).

## The runs (fixed)

Level-2 loops: loop seeds 1 to 6, six generations, arms `rec` (the current improver searches),
`tern` (the same in the ternary frame of `tern.py`: connections -1, 0 or +1 with a gain a unit; the
reference of instruction 40), `fix_init` (the starting improver searches at every generation) and
`hand:sepcma` (separable CMA-ES searches): 24 loops. All start from the designed rule of RSI-7
(`engine.theta_init(0)`; in the ternary frame the rule that computes the same function). Settings
are the defaults of `rsi8/loop2.py` and `rsi8/episodes.py` at this commit, the same for every arm:
a level-2 search of 12 candidates and 10 generations, 3 episodes a generation (the same for every
candidate), starting step 0.2, the search's mean recommended; gate on 150 fresh episodes on the
train families and 100 on the development families (there are two of them, so an episode there
has two families and four problems a generation), at 0.05 (the mean of the two tiers' means
significant and in the candidate's favour, and the development tier's own mean in its favour).
Arms of a seed see the same episodes and random numbers; a generation is 390 episode runs of
search and 500 of gate in every arm.

    python -m rsi8.experiments.run_loops --out loops --seeds S --arms rec tern fix_init hand:sepcma --generations 6

Then, with `m0` the starting improver and `rec<s>`, `tern<s>`, `fix<s>`, `hnd<s>` the improver of
loop seed s after generation 6 ([`results/run_queue.py`](results/run_queue.py) holds the commands):

* **Level-1 swap** (`swap l1 --pool sealed --episodes 400 --key 1`): `m0`, separable CMA-ES, the 24
  final improvers and `rec<s>` after generations 2 and 4, on the same 400 episodes on the sealed
  analytic families of RSI-7 (without Weierstrass, as in RSI-7's improver test).
* **Level-2 swap** (`swap l2 --pool sealed --episodes 150 --seeds 1 2 3 4 5 6`): searchers `m0`,
  separable CMA-ES and `rec<s>`; three improver artifacts (the designed rule; a degraded copy of
  it; the rule RSI-7's designed-start loop of seed 1 held after generation 8, a competent solver
  and a poor improver); 18 cells of artifact and seed. In a cell every searcher makes one level-2
  search from the artifact with the loop's settings on train-family episodes (the same episodes
  and random numbers for every searcher), and what it hands on is scored on the cell's 150 fresh
  sealed-family episodes.
* **Full size** (`rsi7.experiments.improver_test --objective sealed --seeds 1 2`, RSI-7's own
  improver test with its two artifacts): `m0`, separable CMA-ES, `rec<s>`, `tern<s>`. A meta-step of
  960 candidate solvers on 56 problems of dimensions up to 128: twelve times the budget and four
  times the dimension the improvers were selected at.
* **The products on unseen kinds**: the solvers handed on in the full-size test from the designed
  artifact (test seed 1) by `m0`, separable CMA-ES, `rec<s>` and `tern<s>`, on new instances
  (`--instances-key 85`) of RSI-7's sealed panel (8 analytic families x 60 problems, 17 categories
  x 8 instances). The kinds were read by RSI-7; these instances were not.

## The readings (fixed; `rsi8/experiments/reading.py`)

An advantage is minus the mean of the first improver's products against the second's (the
squashed difference of scores in family-scale units, as in RSI-7); positive favours the first.

| Reading | First | Second | Data | Items of the item-level test |
| --- | --- | --- | --- | --- |
| **A1** | `rec<s>` | `m0` | level-1 swap | 400 episodes, averaged over the six loops |
| **B1** | `rec<s>` as searcher | `m0` as searcher | level-2 swap | 18 cells, averaged over the six loops (exact test) |
| A1b | `rec<s>` | separable CMA-ES | level-1 swap | as A1 |
| A3, A4 | `rec<s>` | `fix<s>`, `hnd<s>` | level-1 swap | as A1 |
| A_late | `rec<s>` after generation 6 | `rec<s>` after generation 2 | level-1 swap | as A1 |
| A_tern, A_tern_rec | `tern<s>` | `m0`, `rec<s>` | level-1 swap | as A1 |
| B1b | `rec<s>` as searcher | separable CMA-ES as searcher | level-2 swap | as B1 |
| C1, C1b, C_tern | `rec<s>`, `rec<s>`, `tern<s>` | `m0`, separable CMA-ES, `m0` | full size | as RSI-7's R2: loop x artifact x seed |
| D1, D1b, D_tern | products of `rec<s>`, `rec<s>`, `tern<s>` | products of `m0`, separable CMA-ES, `m0` | panel | as RSI-7's R1: problems and instances, kinds weighted alike |

At level 2 the item is the cell, not the episode: what is replicated is a search, and the 150
episodes of a cell score one search's product.

**Decision rule.** A reading holds when its advantage is positive, its item-level two-sided
sign-flip test, corrected by Holm's procedure within its family, is at most 0.05, the exact
sign-flip test over the six loops is at most 0.05 (which needs all six loops on the same side; a
loop whose improver never changed counts for neither side), and the CPU measured for its two sides
in the same run differs by no more than the factor 1.15 (rule 3; otherwise the reading is labelled
"matched in units only" and does not hold).

**Families (rule 2).** This is the fourth protocol in the sequence that tests the hypothesis with
this engine, after RSI-7's first protocol, S1 and S2. The family that decides the claim holds A1
and B1 and the seven item-level tests of the hypothesis in those protocols, with their p-values as
registered (R1 and R2 of the first protocol for the designed and for the blank start, S1a, R1' and
R2'): Holm's correction over nine. The other readings of the table form a second family of
thirteen. The recursive arm's advantage over `m0` after generations 2, 4 and 6 is reported as a
course, without a decision; A_late is the test of whether the gain goes on after generation 2.

## What the system did not make itself

By the rule of `AGENTS.md`, section 7, a change of the frame that the system did not make is
recorded with who proposed it. Both changes of RSI-8 are of that kind. The level-2 loop (an
improver scored on small improving jobs, searched by itself, gated on fresh jobs) was designed by
the working session after RSI-7's reading and the literature search of instruction 39; the
improver did not invent the criterion it is selected on. The ternary frame was proposed by the
Owner's reference of instruction 40 and built by the working session. `rsi7/core/srs.c` is not
changed: every rule of RSI-8, ternary ones included, is executed as the same 171 numbers by the
same core. Two drivers of RSI-7 gained an option each (`improver_test --products`, `heldout
--instances-key`); with the options left out they do what they did.

## Predictions

A1 holds, with an advantage between 0.05 and 0.15, and A1b with it (in development the improver
came to beat separable CMA-ES as an improver by about 0.1 within two generations). A3 and A4 do
not hold: as in RSI-7, who runs the search will matter little, and the frozen and hand-written
searchers will produce improvers about as good. A_late does not hold: in development the gain came
in the first two generations and then stopped. **B1 is open and the session expects it not to
hold**: one level-2 search moves an improver by a few hundredths, and a difference between two
searchers is a fraction of that. If B1's advantage is positive and below about 0.02, eighteen
cells cannot show it. C1 is open (the full-size job is far from what the improvers were selected
on). D1 is not expected to hold: one step from the designed solver leaves little room. The ternary
arm is expected to improve its improver (A_tern) and not to beat the continuous arm (A_tern_rec).

## What will not be claimed

Whatever the outcome, this is a test at the level of one mechanism and one kind of job: improvers
of 171 numbers, jobs of 80 candidates. A1 without B1 is "the mechanism was improved, by a loop it
runs itself", not "the recursion pays". A1 and B1 without A_late is a gain that was made once and
did not go on. Nothing here is open-ended. The sealed analytic families were test material of
RSI-7's readings and are test material here again, never material of a search or a gate. The
ternary arm takes the form of the connections from the model the Owner referred to; it is not
that model, and nothing here is a claim about language models or neuromorphic hardware.
