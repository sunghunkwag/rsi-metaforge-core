# Does a learned induction rule build a better successor?

**The joint test failed.** After 12 generations, the proof search solved exactly
the same five theorems as the founder. The two classification losses improved
in aggregate, with reversals between panels and generations. Neither the
initial test nor its continuation had even one transition that improved all
three primary measures on both panels. The required streak was two.

This development diagnostic started from the Track A training archive on
`924e5bf`. It ran separately from [Track R](../track_r/README.md). It does
not change B or I, qualify a candidate or use any confirmation panel.

## What changed inside the learner

The [tree inducer](../../learner/recursive_induction.py) uses a program to
rank possible splits. When it learns a task, a split separates task examples.
When it learns its own successor, a split separates observations of which
decisions generalized in five-fold feedback. In both cases the *current*
program makes the decisions. The interpreter, twelve split statistics,
maximum depth of four and acceptance test stay fixed. A child cannot
invent new primitives or change the evaluator.

The two proof sources supplied 175 and 1,016 machine proofs checked by
both Metamath checkers. Of the latter, 1,007 had enough alternatives.
There were 720 training theorems and 13,184 observed candidate splits
in the full arm. The 12 training waves produced three admissions.
The other nine consumed their examples and kept the old program.

| Wave | Who built the proposed rule | Branches admitted | Validation loss before → after | Founder on identical evidence | Retention loss before → after |
| --- | --- | ---: | ---: | ---: | ---: |
| G4 | Founder | 14 | .093750 → .057639 | .057639, admitted | .072917 → .032022 |
| G8 | G4 | 7 | .189275 → .111741 | .111272, admitted | .032022 → .029442 |
| G12 | G8 | 11 | .031844 → .031657 | .034963, rejected | .029442 → .029170 |

Each row uses different validation theorems. Compare within a row.
G8 and G12 both changed the structure relative to using the founder
on the same feedback. At G8 the founder produced a slightly better
proposal. At G12 the learned builder alone passed the training check.
The rejected fork kept G8. This fork tests the last update, while
the ordinary control always uses the original builder to learn a rule.

## What the programs could do

Pooled counts and mean losses at equal work units are descriptive.
Lower loss is better. The scored endpoints are paired per panel.
A proof requires two independent verifications under the 1,000-unit limit.
Each classifier starts fresh on that panel's support examples.
No proof-specific parameters carry into the classifiers.

| Program | Verified / 114 | Wine Brier loss | Correct / 89 | Iris Brier loss | Correct / 74 | Proof guide MSE / 153 cases |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Founder | 5 | .404494 | 71 | .250000 | 65 | .176627 |
| G4 | 2 | .255618 | 74 | .225788 | 64 | .130438 |
| G8 | 5 | .410112 | 65 | .195946 | 66 | .176627 |
| G12 | 5 | .225194 | 72 | .174174 | 67 | .162972 |
| Last fork on identical evidence | 5 | .410112 | 65 | .195946 | 66 | .176627 |
| Ordinary | 5 | .493134 | 60 | .198949 | 66 | .229137 |
| Reset | 5 | .404494 | 71 | .250000 | 65 | .176627 |
| Accumulated examples | 5 | .404494 | 71 | .250000 | 65 | .176627 |

* G12 and the founder solved the same two theorems on A and three on B.
  All 109 remaining G12 searches exhausted the budget. The meter records
  a failed charge as unit 1,001. Training predicts an archived root choice
  against eight alternatives. Solving a theorem also requires finding a
  complete chain of subgoals. The G4 guide had the lowest pooled error
  among these programs and the fewest complete proofs. This is evidence
  against using that error alone to select a better search.
* G12 versus the last fork tied on Wine loss in A and improved in B.
  Iris loss worsened in A and improved in B. No primary comparison
  survived Holm correction over 158 tests. The sole adjusted finding
  was guide A against ordinary (adjusted p = .00790). The direction
  reversed on B. Guide scores cannot establish a new proof.
* CPU matching left 15 of the first 54 and 34 of the later 104
  comparisons unmatched. This includes G12 versus the last fork for
  proof B, Wine B and Iris A. They support no efficiency claim.
  The full arm used 0.531 and 1.766 CPU seconds for fitting, excluding
  source preparation and downstream evaluation. Each cached evaluation
  is charged the original cost. Raw timings and extra runs are in the
  two score files.
* The 114 later targets are development cases. The current library
  and filter were built from the prefix, with no later witnesses.
  The [historical generator](../../experiments/dev_countermodels.py)
  had used the statements of the whole training section when inventing
  its filters. The prefix witnesses can therefore carry indirect
  information about later statements. The continuation reuses the
  same probes. Independent confirmation would require new cases.

## Records and replay

The [plan](PLAN.md) preceded the first [fit](fit.json). The
[extension](CONTINUATION.md) followed the first admission and preceded
the [second fit](continuation.json). Both fits were frozen before reading
the [initial outcomes](scores.json) and [later outcomes](late_scores.json).
A separate CPU-independent replay reproduced all states, proposals,
gate losses and tape digests and the [export](session.json) exactly.

The [audit](audit.json) checks the 48 decisions and counterfactual
lineage, rechecks the saved certificates, rebuilds classifiers and guide
predictions, and recalculates both statistical readings. It does not
repeat the timed searches. The original run used Python 3.12.14,
NumPy 2.5.5 and the data files from scikit-learn 1.9.1 with one BLAS
thread. From the repository root, with those dependencies installed, run

```sh
python -m rsi6.fetch setmm
python -m rsi6.experiments.audit_induction
python -m rsi6.experiments.dev_recursive_induction score --out repeat-early.json
python -m rsi6.experiments.continue_induction score --out repeat-late.json
```

The two optional score commands use the committed fits and insist on
unused destinations. The continuation references the original first
scores. Timings and matches can vary. For a fresh fit, run the same
modules with `fit` in place of `score` and new filenames. The continuation
is anchored to the committed G4 digest, including its original timings.

To fit a model on another supervised task, load the exported program
and call [`session.acquire`](../../learner/induction_session.py) with
finite feature matrices `x` and `q` of the same width and scalar or
one-hot target rows `y`.

```python
import json
from pathlib import Path
from rsi6.learner import induction_session as session

record = json.loads(Path("rsi6/results/recursive_induction/session.json").read_bytes())
predictions = session.acquire(record, x, y, q)
```

For a further local generation, the [resume command](../../experiments/resume_induction.py)
reconstructs the proof retention set. Each of the JSON objects `train`
and `validation` maps new task IDs to `{"support": [X, y], "query": [Q, t]}`.
Targets must lie in [0, 1]. The caller must keep observations disjoint.
The session detects repeated IDs and exact episode digests. It cannot
detect all forms of partial overlap. Continue from the resulting record
even when a proposal was rejected.

```sh
python -m rsi6.experiments.resume_induction --resume rsi6/results/recursive_induction/session.json --tasks new.json --out g13.json
```
