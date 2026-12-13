# Conditional acquisition improved for five steps, then failed confirmation

**The five-step gain did not replicate.** Both domains improved together
on two development panels from G0 through G5. With the very same learned
rules, the B regression mean fell on every step of the reserved evaluation.
The joint effect-size, statistical, recurrence and transfer gates all failed.
This rule remains experimental. No production policy was replaced.

## What changed

The learner starts from the same four evidence weights and zero expert
biases every generation. It gets one gradient on the same held-out support.
The inherited update rule uses a matrix to rotate this gradient, with four
evidence coordinates from the other form. Four additional learned coefficients
let it favor different experts on different tasks using only observation
backtests. Each task keeps the original gradient length. Validation on the
opposite half of each training prefix supplies the derivative for the next
rule. No query responses from the evaluation panels enter this update.
The inputs to the adaptation step, predictor library and action count stay
fixed. Only the rule persists across cold starts. Training uses replay.

| Attempt | Change | Longest joint run | Positive endpoints |
|---|---|---:|---:|
| [Original](../update_rule/) | Learn a direction from the current wave | 0 | 2 of 4 |
| [Fix 1](../update_rule_fix1/) | Replay the whole prefix | 0 | 0 of 4 |
| [Fix 2](../update_rule_fix2/) | Remove dependence on expert identity | 1 | 4 of 4 |
| [Fix 3](PLAN.md) | Condition on local backtests | 5 | 4 of 4 |
| [Reserved evaluation](CONFIRMATION.md) | Freeze fix 3 and its exact G0 to G5 interval | 0 | 3 of 4 |

All repairs reused the development panel. This creates a risk of selecting
for those particular examples. We committed the final plan at 036c267,
[rule and probe checkpoints](rules.json) at f3d92fc before scoring, and the
[development scores](scores.json) and exact interval at 268a74a before
[confirmation](confirmation.json). The confirmation inputs were reserved at
620ec35. We made no further repair based on their outcomes.

## Development

Each panel has 1,024 M4 series. SRSD-Feynman has 20 medium laws in A and
19 in B. M4 measures 1 minus sMAPE/200 and regression measures R-squared
clipped to [0,1]. Higher is better. Each series or law counts once.

| G | A M4 | A SRSD | B M4 | B SRSD |
|---:|---:|---:|---:|---:|
| 0 | 0.933269757 | 0.687461420 | 0.934032227 | 0.700863830 |
| 1 | 0.933270132 | 0.688306620 | 0.934034328 | 0.702023353 |
| 2 | 0.933271860 | 0.688938008 | 0.934035767 | 0.703186936 |
| 3 | 0.933274231 | 0.689291991 | 0.934036943 | 0.704002401 |
| 4 | 0.933276838 | 0.689448234 | 0.934037275 | 0.704511796 |
| 5 | 0.933279480 | 0.689468089 | 0.934037561 | 0.704740620 |
| 6 | 0.933281233 | 0.689456574 | 0.934037790 | 0.704720099 |

The first four joint steps survive deleting any one series or law.
The fifth depends on A regression's law mix. Both regression means fell
at G6. Even the largest forecasting step was below the 0.00001 floor.
Of the four G6 versus G0 gains only A forecasting survived Holm correction
over all 356 comparisons, including earlier studies and confirmation
(adjusted p = .0178).

## Reserved evaluation

Each panel has 354 previously unused series. The same 39 laws and observation
rows were retained, with 128 previously unused queries per law. These are
new input samples of familiar laws. All four endpoint p-values adjusted to 1.

| G | A M4 | A SRSD | B M4 | B SRSD |
|---:|---:|---:|---:|---:|
| 0 | 0.936212430 | 0.659677003 | 0.931878983 | 0.712369623 |
| 1 | 0.936212960 | 0.660672049 | 0.931880122 | 0.712318608 |
| 2 | 0.936214284 | 0.661460373 | 0.931880574 | 0.712077651 |
| 3 | 0.936216144 | 0.661957311 | 0.931880614 | 0.711766367 |
| 4 | 0.936218041 | 0.662233004 | 0.931880628 | 0.711433288 |
| 5 | 0.936219769 | 0.662326562 | 0.931880602 | 0.711124189 |
| 6 | 0.936220811 | 0.662322241 | 0.931880584 | 0.710986889 |

On B regression, ten laws gained, two tied and seven lost. The largest
loss was on `medium/feynman-ii.37.1`. Its G6 minus G0 changed from
+.011506 on development to -.038292 on new queries. The corresponding
change for `medium/feynman-i.24.6` went from zero to -.024652.
The B mean would change sign on omitting the largest loss. All laws are
included. This sensitivity is a diagnostic and cannot rescue the result.

### What the controls say

G6 full minus each control on confirmation, in score units. The batch
arm accumulates updates evaluated at identity. The isolated arm learns
without foreign feedback. Neither comparison supported a consistent
advantage for the full rule. Simple averaging of evidence gradients
still scored higher on both M4 panels and used a different step length.

| Cell | Fixed (G0) | Batch | Isolated | Reset | Simple sharing |
|---|---:|---:|---:|---:|---:|
| A M4 | +.00000838 | -.00000137 | -.00000020 | +.00000357 | -.00003300 |
| A SRSD | +.00264524 | -.00022927 | -.00009634 | +.00155023 | +.00437426 |
| B M4 | +.00000160 | +.00000091 | +.00000013 | +.00000048 | -.00004918 |
| B SRSD | -.00138273 | +.00005195 | +.00005707 | -.00118408 | -.00055441 |

For this repair the maximum/minimum acquisition CPU ratio stayed below
1.002 in both readings, including the common work to compute the backtests.
The ratio for offline training across learned arms stayed below 1.003.
The two static references have no offline cost. End-to-end efficiency
against them is unestablished.

## Reproduction and use

See the [plan](PLAN.md) and [confirmation protocol](CONFIRMATION.md)
for commands and input hashes. The independent score checks share feature
generation but reconstruct the policies, softmax, score metrics and norms.
Across all four attempts and confirmation, 445,655 item scores agreed
within 6.67e-16. These include all controls and generations, not 445,655
independent observations.

```sh
python -m rsi6.experiments.audit_update_rule
python -m rsi6.experiments.audit_update_rule update_rule_fix1
python -m rsi6.experiments.audit_update_rule update_rule_fix2
python -m rsi6.experiments.audit_conditional
python -m rsi6.experiments.audit_conditional --confirmation
```

The [learner](../../learner/conditional_rule.py) accepts JSON checkpoints.
To use a frozen probe on a new forecasting task, supply observation times
and query times as one-column arrays and the history as a vector.

```python
import json
from pathlib import Path
from rsi6.learner import conditional_rule

record = json.loads(Path("rsi6/results/update_rule_fix3/rules.json").read_bytes())
probe = record["panels"]["A"]["states"]["full"][6]["True"]
forecast = conditional_rule.predict(probe, observation_times, history, query_times, True)
```

To continue the rule, load `record["panels"]["A"]["rules"]["full"][6]`.
Pass it to `conditional_rule.learn` with a labelled training prefix keyed
by the ordered flag. Build examples with `update_rule.example`, keeping
new probe support and evaluation tasks out of the prefix. Use
`conditional_rule.adapt` with `update_rule.support` on separate support
to generate cold probe states. Checkpoints contain the learned parameters.
Replay also requires the previous training examples.
