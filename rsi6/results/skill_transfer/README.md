# A learned rule for weighing predictors

Two independently trained policies improved on both fixed tasks at G3 → G4 → G5 → G6.
All four mean scores finished above G0. The three transitions met the predeclared
minimum step sizes. The adjusted tests supported the forecasting gains. The joint
statistical criterion failed because the regression gains were uncertain.

We committed the [plan](PLAN.md), code and test definitions locally at `4f8d027`,
then [all checkpoints and panel identifiers](policies.json) at `2a9b9e8` before the first
scoring call. The [record](scores.json) includes every item score for every arm and
generation, CPU measurements and the 64-comparison Holm family. Both datasets were
available on disk. Only the training tasks entered the update function. This is a
development experiment with a fixed expert library.

## Complete trajectories

Higher scores are better. Each panel contains 2,048 M4 series. A has 20 SRSD-Feynman
evaluation laws and B has 19. The two panels share no series or laws. We used new
observations and test inputs from laws in the earlier regression benchmark.

| Generation | A forecasting | A regression | B forecasting | B regression |
| --- | ---: | ---: | ---: | ---: |
| G0 | 0.933329 | 0.691965 | 0.933046 | 0.761013 |
| G1 | 0.933490 | 0.695053 | 0.933170 | 0.760144 |
| G2 | 0.933671 | 0.698114 | 0.933239 | 0.760531 |
| G3 | 0.933780 | 0.699387 | 0.933320 | 0.760377 |
| G4 | 0.933911 | 0.701384 | 0.933396 | 0.761978 |
| G5 | 0.933976 | 0.702174 | 0.933489 | 0.762320 |
| G6 | 0.934050 | 0.703017 | 0.933596 | 0.766975 |

The B regression mean fell at G1 and G3. From G0 to G6, individual forecasting scores
rose on 1,307 series and fell on 741 in A, with 1,273 gains and 775 losses in B. A had
15 improved laws, two ties and three losses. B had 14 improved laws, one tie and four
losses. Both forecasting endpoint tests had adjusted p = 0.0032 and both regression
endpoint tests had adjusted p = 1.0. The unit of replication is a series or a law.
Intervals of the same series and rows of the same law do not count as separate tasks.

## Frozen-policy check on additional inputs

After the initial reading, we fixed [the exact G3 through G6 interval and new
inputs](CONFIRMATION.md) locally at `e060e15`. We used the same trained checkpoints,
4,096 additional M4 series and separate observations and queries for the same 39 laws.
The three specified transitions cleared the minimum gains in all four cells. The full
seven-checkpoint trajectory also rose at every transition in this second measurement.
[All item scores and controls](confirmation.json)

| Generation | A forecasting | A regression | B forecasting | B regression |
| --- | ---: | ---: | ---: | ---: |
| G0 | 0.935819 | 0.653848 | 0.933997 | 0.712514 |
| G1 | 0.935958 | 0.655291 | 0.934165 | 0.713557 |
| G2 | 0.936113 | 0.658003 | 0.934250 | 0.714039 |
| G3 | 0.936205 | 0.658937 | 0.934359 | 0.715283 |
| G4 | 0.936321 | 0.659577 | 0.934465 | 0.716529 |
| G5 | 0.936379 | 0.660880 | 0.934592 | 0.717522 |
| G6 | 0.936443 | 0.662238 | 0.934741 | 0.719928 |

The original B regression streak survived 18 of 19 single-law omissions. One omission
changed the G4 to G5 gain to −0.000060. The other original cells and all four cells in
the new-input check retained the G3 to G6 increases under every single-item omission.
This sensitivity check was added after the first measurement. The reported means include
every eligible case.

With Holm correction over the combined 116 comparisons, the forecasting endpoint
gains had adjusted p = 0.0058 in every panel and reading. Regression endpoint gains
had adjusted p = 1.0 throughout. On the repeat, separate learning again scored higher
on regression, by 0.001872 in A and 0.004719 in B. The repeated score increases describe
these 39 laws. No additional independent laws entered the second measurement.

## Where the gains came from

The policy starts with a softmax over each predictor's relative performance on three
observation-only backtests. Every training wave updates four shared coefficients on
backtest evidence and a separate bias for each predictor. It evaluates all actions on
labelled training queries and computes the policy gradient by summing over those actions.
The next wave reads the resulting weights. No input specifies a generation number.
[Policy and continuation API](../../learner/skill_transfer.py) · [Expert library](../../learner/skill_experts.py)

| G6 control | A forecasting | A regression | B forecasting | B regression |
| --- | ---: | ---: | ---: | ---: |
| Full policy | 0.934050 | 0.703017 | 0.933596 | 0.766975 |
| Learn each domain separately | 0.933624 | 0.707045 | 0.933238 | 0.771648 |
| Reset each wave | 0.933424 | 0.693333 | 0.933190 | 0.765501 |
| Reverse the rewards | 0.932437 | 0.672659 | 0.932287 | 0.746389 |
| Batch refit | 0.934057 | 0.703203 | 0.933590 | 0.765751 |
| Uniform average | 0.932398 | 0.672856 | 0.932288 | 0.743550 |
| Last or nearest observation | 0.928234 | 0.558746 | 0.929865 | 0.653559 |

Sharing gradients improved the forecast score relative to learning each domain separately
by 0.000426 in A and 0.000359 in B. Regression was lower by 0.004028 and 0.004673.
Sharing also halves the weight on the domain's own gradient. The batch refit edged ahead
in A and finished behind in B. These controls leave the stronger claims of beneficial
transfer in both directions and accelerated self-improvement unsupported.

Identical context fits were cached. Each learned arm incurs 7.33 and 7.50 CPU seconds
of shared training work in A and B, plus its own updates. Scoring a checkpoint uses
the same observation fits for each policy, 10.98 seconds in A and 12.09 in B across
both domains. Windows CPU timing sometimes rounded a short update to zero. The batch
arm revisits the training prefix and reset discards earlier batches. Training budgets
vary, and the comparison establishes no compute advantage.

## Reproduction

Use Python with NumPy and set `OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=1`.
The original run used Python 3.12.14 and NumPy 2.5.5 on Windows. From the repository root:

```sh
python -m rsi6.fetch forecasting
python -m rsi6.fetch regression
python -m unittest rsi6.tests.test_skill_experts rsi6.tests.test_skill_transfer rsi6.tests.test_transfer_panels rsi6.tests.test_transfer_reading rsi6.tests.test_transfer_confirmation
python -m rsi6.experiments.dev_skill_transfer fit --out replay-policies.json
python -m rsi6.experiments.dev_skill_transfer score --frozen replay-policies.json --out replay-scores.json
python -m rsi6.experiments.confirm_skill_transfer --out replay-confirmation.json
```

The confirmation command always reads the archived policies and primary scores. To rescore
the original examples with the archived policies, omit `--frozen` from the score command.
Compare states and scores separately from
CPU readings and their enclosing digests. To continue a policy in a new process, supply
new labelled training tasks to `learn`. Each task contains context inputs, context targets,
query inputs, training query targets and an ordered flag. The predictor takes only context
and query inputs. The evaluation cases in this study must stay outside further training.

```python
import json
from pathlib import Path
from rsi6.learner import skill_transfer

archive = json.loads(Path("rsi6/results/skill_transfer/policies.json").read_bytes())
state = archive["panels"]["A"]["states"]["full"][-1]
next_state = skill_transfer.learn(state, training_tasks)
prediction = skill_transfer.predict(next_state, x, y, q, ordered=True)
```
