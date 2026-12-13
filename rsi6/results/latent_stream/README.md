# Continual learning in a low-dimensional weight space

This development experiment asks whether carrying predictor weights and a learned update policy helps on the next task. It takes one idea from Theta, fitting in a low-dimensional space of weights, and implements it in NumPy for MetaForge's predictors. [Theta research](https://weightspacelabs.ai/theta/) · [Upstream training notebook at the inspected revision](https://github.com/weightspacelabs/theta/blob/7953fb4206bb00522661e397c56a4da22c9bd74d/notebooks/train.ipynb) · [Source notes](UPSTREAM.md)

The learner keeps the 32 most recent admitted weight snapshots. For a compatible feature layout it builds a basis of up to four directions by SVD. One possible update fits the current residual in that basis, preserving the predictor's weights outside it. Over three support shards, a softmax controller chooses among ridge, damped ridge, recall and latent correction. Changes in held-out support error reward the controller through discounted REINFORCE. The controller carries across layouts. Weight recall requires compatible coordinates. A separate validation check governs admission of each new snapshot. [Learner implementation](../../learner/proposed/latent_stream.py)

## Results on two task orders

Each panel alternated six public M4 forecasting episodes and six SRSD regression episodes. Panel A started with forecasting and panel B with regression. Each episode used six support examples and three fresh evaluation examples. The panels used disjoint task identifiers. Higher is better on both metrics, forecasting skill (one minus capped sMAPE divided by 200) and clipped regression R². [Experiment plan](PLAN.md) · [Recorded results and checkpoints](run.json)

| Panel | Domain | Full memory | Policy only | Weights only | Reset both | Ridge |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| A | Forecasting | 0.909783 | 0.907500 | 0.909783 | 0.907500 | 0.907614 |
| A | Regression | 0.434082 | 0.434082 | 0.434082 | 0.434082 | 0.422530 |
| B | Forecasting | 0.948573 | 0.945142 | 0.948573 | 0.945142 | 0.950019 |
| B | Regression | 0.357595 | 0.351849 | 0.352596 | 0.351849 | 0.368677 |

Across 24 episodes, the full learner admitted eight weight snapshots. Four admitted updates used recall or latent correction. The learned controller selected a different action sequence from the frozen uniform controller on two episodes in A and three in B. Averaging the two domains equally, full memory gained 0.001141 over reset in A and 0.004588 in B. Its gain over weights alone was zero in A and 0.002499 in B.

Reacquiring the first task of each domain with the final memory changed forecasting and regression scores by −0.003851 and 0 in A, and +0.000224 and −0.008741 in B, relative to starting empty. Two earlier tasks became harder to relearn. The full arm used 41,332 counted work units and 2.297 CPU seconds across the main episodes. Ridge used 26,636 units and 1.578 CPU seconds under the same ceilings. CPU readings use the host timer and exclude reacquisition probes.

All eight exploratory comparisons had Holm-adjusted p = 1.0. These small, sequential development panels show when the learner reused state. The results leave sustained improvement in both domains and generalization to other domains open.

### Did both domains improve from one generation to the next?

We treated one pair of episodes, one from each domain, as a generation. We replayed the 24 archived memory transitions and probed the learner at G0 through G6. Within each panel the examples and seed stayed fixed, and each probe's updates were discarded. Each panel had three forecasting queries and one regression query outside the original panels. The available regression pool limits the interpretation. [Follow-up protocol](PLAN.md#fixed-probe-follow-up-2026-12-11) · [Per-generation scores, differences and memory digests](generations.json)

On both panels, **zero of the six transitions improved both domains together**. Regression scores stayed constant at all seven checkpoints. Forecasting fell at three transitions on A and one on B and stayed constant at the other transitions. Carrying state and improving the two-domain stream average therefore did not establish repeated improvement on the same tasks.

We also repeated the measurement on all 18 original evaluation cases per domain and panel. We set aside the sixth pair of support batches for probing and trained on the first five pairs. We verified all 80 training transitions across the four arms. On A, forecasting rose from 0.860548 to 0.910126 at G1, with 14 cases improving and four declining, and stayed flat through G5. A regression and both B scores stayed flat. At every checkpoint the full learner matched weights alone, and the policy alone matched reset. This retrospective check reuses the development queries. [Wider probe](../../experiments/probe_latent_panels.py) · [All 18 scores per group](panels.json)

### Retaining evidence from rejected updates

The full learner admitted zero regression snapshots on A. A separate variant keeps a running sum of the feature and target products used by ridge regression for each compatible layout. The earlier sums supply a prior. It is scored against the anchor using the next episode's labelled support and mixed with the local predictor. The new support enters the sums for future episodes. The variant records no raw support rows. Its additional support pass used 34,568 training units in A and 34,426 in B over the ten episodes per panel, including the base learner. [Variant](../../learner/proposed/latent_evidence.py) · [Follow-up protocol](PLAN.md#residual-evidence-follow-up-2026-12-12) · [Scores, weights and checkpoints](evidence.json)

| Panel | Longest joint improvement streak | Forecasting G0 → G5 | Regression G0 → G5 |
| --- | ---: | ---: | ---: |
| A | 1 | 0.860548 → 0.911124 | 0.434082 → 0.276049 |
| B | 0 | 0.949368 → 0.948461 | 0.368677 → 0.313281 |

Only G1 to G2 on A improved both domains. The variant missed the two-step criterion on both panels. Although the regression prior's mixture weight fell to 0.156 on A and 0.242 on B, the terminal regression scores fell below the original learner by 0.158033 and 0.055396 respectively. The experiment leaves this variant opt-in. The 20 training transitions preserved the original learner's policy and admitted weights exactly.

## Reproduce and reuse

From the repository root, fetch both datasets, run the learner tests, then replay the experiment to a new file. [Experiment runner](../../experiments/dev_latent_stream.py)

```sh
python -m rsi6.fetch forecasting
python -m rsi6.fetch regression
python -m unittest rsi6.tests.test_latent_stream rsi6.tests.test_latent_resume rsi6.tests.test_latent_generations rsi6.tests.test_latent_panels rsi6.tests.test_latent_evidence rsi6.tests.test_latent_evidence_probe
python -m rsi6.experiments.dev_latent_stream --out replay.json
python -m rsi6.experiments.probe_latent_generations --out generations-replay.json
python -m rsi6.experiments.probe_latent_panels --out panels-replay.json
python -m rsi6.experiments.probe_latent_evidence --out evidence-replay.json
```

For opt-in use through the standard learner path, call `plug.install()` and pass `plug.version("latent_stream") | {"predict.diff": 1, "predict.attrs": 0}` to `designs.make`. Each call to `learner.acquire(training_views, rng, previous_memory)` returns a capability, updated memory and a report. Use the capability with `learner.apply` for prediction. Pass the updated memory to the next acquisition to continue learning. The JSON at `panels.A.checkpoint` or `panels.B.checkpoint` in the recorded run is a reusable memory argument.

To continue panel A with unused examples, run each command in its own process. The first resumes at episode 13 and the second uses that episode's output to start episode 14. Each output records the identifiers, predictions' scores and the next checkpoint. The runner reserves support and evaluation examples from both original panels and checks the learner source and dataset manifest before training. [Continuation runner](../../experiments/resume_latent_stream.py)

```sh
python -m rsi6.experiments.resume_latent_stream --checkpoint rsi6/results/latent_stream/run.json --panel A --domain forecasting --out episode13.json
python -m rsi6.experiments.resume_latent_stream --checkpoint episode13.json --domain regression --out episode14.json
```
