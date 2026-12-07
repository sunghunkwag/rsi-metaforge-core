# Four ideas, tried (2026-12-07)

Development, by instruction 32 of the Owner (`rsi6/OWNER_DIRECTIVE.md`): four ideas of the working
session, the third with most weight. The plan (`PLAN.md`) fixed every measurement and its reading
before the measurement was made: section A (idea 3) before any of its runs, sections B to D
(ideas 1, 2 and 4) while section A's runs were running and before any of theirs. Nothing here is
registered, nothing was written to a ledger, and no reserve or sealed target was touched. Every
run is `rsi6.kernel.run.measure` unchanged, with the registrations' run budget, on GitHub-hosted
runners (Python 3.13.18, NumPy 2.5.3, four cores), in alternating blocks on one runner per job.

**In one paragraph.** None of the four ideas, in the first form built here, passed the reading its
plan fixed. The nearest is idea 3. In the loop, the self-model that was refitted on its own checks
chose final changes of the learner that beat the same model left frozen by +0.020 on seeds neither
had seen (Holm-adjusted p 0.020). But its error in predicting its own outcomes did not fall
(0.020, 0.022, 0.028 over the three generations), a picker with no model did as well (+0.027
against +0.020, not different), and on three kinds no model was fitted on, neither the learner that
simulates itself (against `d1`: +0.005 and +0.020 on the panels of P3.1, -0.013 and -0.017 on
those of P3.3) nor its corrected model (against the uncorrected one: +0.013 and +0.013, p 0.26 and
0.22) passed. Ideas 1 and 2 acquired much less than `d1` (on the unseen kinds, views -0.081 and
-0.083, the goal-free engine -0.101 and -0.114). The chains of idea 4 did not differ from no
inheritance, along the chain (narrow +0.006, wide +0.010, both not significant) or on the unseen
kinds (-0.0005 and -0.0000). Process L's incumbent `g1a_s2`, a learner a language model
wrote, is +0.037 and +0.039 above `d1` on the same unseen kinds: nothing built here comes near it.

## Idea 3: the learner that simulates itself

**What it knows about itself, before any run** (development, on data the session had seen).

* `rsi6/selfsim/simulate.py` replays, from the sizes of the training problems alone, how the first
  design spends its counted budget. Against the rounds of learning the 11,360 runs of the two
  single-field scans of 2026-11-22 actually took: Pearson r 0.997 over all cells of category and
  change, 0.94 to 1.00 per category. The learner can say exactly how many rounds a change of itself
  will buy, without running.
* The self-model S0 (gain and CPU parts, `rsi6/selfsim/s0.json`), each category left out in turn
  (14 held-out cells of category and scan): its best-predicted change realized +0.042 on the
  held-out category against +0.033 for the scans' own estimator (the mean change on the other
  categories), its three best +0.030 against +0.022; the CPU part flagged 78 % of the changes that
  cost more than 1.15 times the CPU (1.7 % false alarms). The most useful change for the score,
  a short list of one, costs 1.8 to 2.9 times the CPU on five of seven categories: the CPU part
  is what keeps the learner from buying its gains with computing time.

**P3.1: the learner that simulates itself (`ss0`) on kinds the model was never fitted on**
(`readings/p31_reading.json`; hosted run 47819476058). Mean change of the acquired score over 3
kinds and 16 seeds, its 10 % point, a sign-flip test with the kinds as groups, the CPU ratio:

| | deciding seeds (790001-790016) | confirmation seeds (790101-790116) |
| --- | ---: | ---: |
| `ss0` against `d1` | +0.0052 (10 % point -0.0067), p 0.57, CPU 1.02 | +0.0200 (+0.0084), p 0.044, CPU 0.98 |
| `g1a_s2` against `d1` (reference) | +0.0372 (+0.0274), p < 0.001, CPU 0.93 | +0.0393 (+0.0290), p < 0.001, CPU 0.87 |

**Not supported** by the plan's rule (p 0.57 on the deciding panel). On these kinds `ss0` takes
`model.pop` 8 with the template `abs_dsoft` on `quadratic` and `clique` (the simulated rounds go
from about 6 to about 12) and two templates on `projects` (`records/p33_choices.json`).

**P3.2: the loop** (`readings/p32_reading.json`; hosted run 47819469042, 1,168 runs, none in
error). Four kinds of the scans, three generations of 12 seeds, then each arm's final pick on 16
seeds no arm had seen. Mean over the four kinds of the realized change of each arm's pick against
`d1`, beside what the arm expected:

| | A, refitted on its own checks | B, S0 frozen | C, no model |
| --- | --- | --- | --- |
| generation 1 | -0.008 (expected +0.012) | -0.008 (+0.012) | +0.002 (+0.013) |
| generation 2 | -0.003 (+0.019) | +0.003 (+0.018) | +0.031 (+0.019) |
| generation 3 | -0.005 (+0.018) | +0.004 (+0.025) | +0.012 (+0.040) |
| **final pick, 16 new seeds** | **+0.020** | -0.000 | +0.027 |
| mean absolute error of the pick's expectation, generations 1 to 3 | 0.020, 0.022, 0.028 | 0.020, 0.015, 0.020 | 0.013, 0.016, 0.028 |

* (R1) A against B on the final stage: +0.020, p 0.0098, Holm-adjusted 0.020: **A is above B.**
  A against C: -0.007, p 0.29: not different.
* (R2) A's error grew from generation 1 to 3; B's stayed where it was.
* (R3) The CPU part misjudged one change: picks on `binpacking` with `model.pop` 8 (alone or with
  others; A's in generations 1 and 3, B's in every stage) cost 1.19 to 1.36 times the CPU of `d1`
  where 1.05 to 1.10 was expected. Every other pick was within 1.10, A's final picks within 1.05:
  A's final gain was not bought with computing time.
* **The plan's verdict: the self-correction does not help** in the sense fixed beforehand (A above
  B *and* A's error falling while B's does not). What A gained over B came with its measurements:
  its final picks differ from B's (`assess.strict` 0, `feat.template2` `dsoft*progress`,
  `assess.holdback` 0.4), and C, which uses those measurements with no model at all, did as well.

**P3.3: does what A learned about itself carry to unseen kinds?** (`readings/p33_reading.json`;
hosted run 47833650119). `ssa` is `ss0` with A's final self-model (its global part):

| | deciding seeds (791001-791016) | confirmation seeds (791101-791116) |
| --- | ---: | ---: |
| `ssa` against `ss0` | +0.0127 (10 % point +0.0003), p 0.26, CPU 0.95 | +0.0126 (-0.0001), p 0.22, CPU 0.98 |
| `ssa` against `d1` | -0.0003, p 0.98 | -0.0040, p 0.62 |
| `ss0` against `d1` | -0.0130, p 0.12 | -0.0165, p 0.064 |

**Not supported.** On all three kinds `ssa` takes `assess.holdback` 0.4 with the template
`dsoft*progress` (A's own lesson from the loop). Over the four panels of P3.1 and P3.3, `ss0`
against `d1` is +0.005, +0.020, -0.013, -0.017: no effect that survives a second panel.

## Ideas 1 and 2: the learner that grows its ways of looking, and the goal-free engine

P1.1, kinds no part of the study was fitted on (`readings/p11_reading.json`; hosted run
47822708901), and P1.2, the train kinds (`readings/p12_reading.json`; hosted run 47833555743, 8
seeds, described only):

| against `d1` | P1.1 deciding (792001-792016) | P1.1 confirmation (792101-792116) | P1.2 train kinds |
| --- | ---: | ---: | ---: |
| views | -0.081, p < 0.001, CPU 1.03 | -0.083, p < 0.001, CPU 0.94 | -0.031, CPU 0.96 |
| goal-free | -0.101, p < 0.001, CPU 1.13 | -0.114, p < 0.001, CPU 1.09 | -0.052, CPU 1.05 |

**Neither is supported.** Both answer exactly as `d1` does without a capability (checked on every
pair), so the whole difference is in what they acquire. The views learner acquired almost nothing
on `clique` (gain +0.001 against +0.10 for `d1`) and less on `quadratic` (+0.06 against +0.20); on
the train kinds it gained where `d1` gains nothing (`knapsack`, +0.045) and lost elsewhere. An
evolutionary search over expressions gets about as many rounds as `d1`'s population search and
starts from `d1`'s own way of looking; in that budget it found less than `d1`'s search over weights,
which also learns how to order the variables. The goal-free engine's predictor almost never beat
the starting way of answering on its held-back problems (gain 0 on most runs): predicting the cost
to go from the chosen option's descriptors did not give a better choice than the immediate change.

## Idea 4: inheritance through a narrow channel

**P4.1, the chains** (`readings/p41_reading.json`; hosted run 47833555743, job `chains`). Mean
acquired score by generation, four replicates (generations 0 to 3: `quadassign`, `knapsack`,
`binpacking`, `jobshop`; 4 to 7 the same again):

| channel | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| none | 0.397 | 0.883 | 0.932 | 0.844 | 0.398 | 0.878 | 0.938 | 0.840 |
| narrow (2 views of at most 17 operations) | 0.397 | 0.883 | 0.938 | 0.800 | 0.416 | 0.886 | 0.935 | 0.842 |
| wide (up to 32 views) | 0.397 | 0.883 | 0.938 | 0.800 | 0.432 | 0.885 | 0.943 | 0.835 |

Over the second pass (generations 4 to 7, 16 pairs of the same seeds), narrow against none
+0.006 (p 0.26), wide against none +0.010 (p 0.11); Holm-adjusted 0.26 and 0.22: **neither
channel differs from no inheritance.** On the same seeds the views learner without inheritance is
0.025 below `d1`.

**P4.2, the chains' libraries on the unseen kinds** (`readings/p42_reading.json`; hosted run
47836254837, 336 runs, none in error). Every chain's final library (narrow: 2 views each; wide: 3
to 6) handed to the view-growing learner on `quadratic`, `projects`, `clique`, 8 seeds, against the
empty library on the same kind and seed (24 pairs per channel):

| | mean acquired | against the empty library |
| --- | ---: | ---: |
| `d1` | 0.875 | |
| views, empty library | 0.793 | |
| views, the narrow channel's libraries | 0.792 | -0.0005, p 0.95 |
| views, the wide channel's libraries | 0.793 | -0.0000, p 1.00 |

Narrow against wide -0.0005 (p 0.85); Holm-adjusted 1.00 for all three. **Inheritance does not
help at all here, narrow or wide.** What the chains handed on was found on four train kinds and
does nothing on kinds whose descriptors differ; the view-growing learner stays 0.08 below `d1`
whatever it is handed.

## What this is and what it is not

* Development on few kinds and seeds, with learners built in one evening on top of one
  hand-written design. A negative reading here says that these first forms do not work at this
  budget; it does not say that the ideas cannot.
* The one positive comparison (A above B in the loop) is the shape the recursion's second half
  needs, an improver improving from its own verifications, in its smallest form. It did not come
  with better self-prediction, a model-free picker matched it, and it did not carry to unseen kinds.
* What did carry across kinds in this repository so far is process L's learner written by a
  language model; none of the four mechanisms here reaches it.

## Files

* `PLAN.md`: the plan, sections A to D, as committed before the runs.
* `records/`: what the hosted runs wrote, unchanged (`p31_*`, `p11_*`, `p33_*`, `p12_train.json`:
  `dev_llm_eval`; `p32_loop.json`: the loop; `p41_chains.json`, `p42_libraries.json`: the chains and
  their libraries; `p33_choices.json`: what `ss0` and `ssa` choose on the unseen kinds).
* `readings/`: the readings the plan fixes, written by `rsi6/experiments/read_ideas.py`.
* Code: `rsi6/selfsim/` (simulation, self-model, fit, the learner, export of A's model, the choices),
  `rsi6/learner/ideas/` (`ss0`, `ssa`, `views`, `goalfree`), `rsi6/experiments/dev_selfsim_loop.py`,
  `rsi6/experiments/dev_views_chain.py`; tests `rsi6/tests/test_selfsim.py`, `rsi6/tests/test_ideas.py`.

To read again from the records:

```
python -m rsi6.experiments.read_ideas pair --decide records/p31_decide.json --confirm records/p31_confirm.json \
    --a d1 --b ss0 --categories quadratic,projects,clique --out p31.json
python -m rsi6.experiments.read_ideas loop --loop records/p32_loop.json --out p32.json
python -m rsi6.experiments.read_ideas chains --chains records/p41_chains.json --out p41.json
python -m rsi6.experiments.read_ideas libraries --libraries records/p42_libraries.json --out p42.json
```

Hosted runs: 47819476058 (P3.1), 47819469042 (P3.2), 47822708901 (P1.1), 47833555743 (P1.2,
P4.1), 47833650119 (P3.3 and the choices), 47836254837 (P4.2).
