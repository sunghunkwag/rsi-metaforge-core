# Weight-space continual learning on two development streams

This is an exploratory integration check of the prediction learner. Freeze the following
protocol before inspecting scores. It starts a new mechanism study using the two unlocked
source categories. The earlier five two-domain studies remain one separate exploratory
family. No adoption, reserved task evaluation or new proof search is part of this run.

## Stream and separation

Run the repository's M4 forecasting and SRSD-Feynman regression adapters. Require both
roles to be released to source by the committed ledger. Use the kernel's deterministic
`split(env, 72, 36)` for each. The support and evaluation pools must be disjoint by
published group. Use the first half of both pools for panel A, the second for panel B.
Within a panel, partition each pool consecutively into six episodes of six support
instances and three fresh instances. Alternate the two environments, starting A with
forecasting and B with regression. Start each panel with empty state. Each arm carries
its own JSON-round-tripped state across both environments unless explicitly reset.
The two panels use distinct instances from the same published benchmarks.

The seed of step `s` (zero based) in panel `p` (A = 0, B = 1) is
`20261211 + 100*p + s`. Use the kernel's seeded relabel, acquire and apply streams.
Only support views expose targets. Fresh views expose observations and query inputs, and
only the adapter scores answers. Fresh scores never reach the optimizer or the memory.
Cost ceilings follow the kernel, with training capped at 40 times the total construction
units of the six support problems and application at four times the instance's units.

## Comparisons

Use the proposal loader for the latent learner. In all arms, use the incumbent d1 fields
with difference prediction enabled and raw attribute columns disabled. Run all five arms
on each episode, rotating their order by step to interleave CPU measurements.

* **full** carries the weight bank and policy across episodes.
* **meta_only** carries the policy and disables weight memory.
* **weights_only** carries weights and freezes the initially uniform action policy.
* **reset** starts the full learner cold for each episode.
* **ridge** uses the incumbent ridge learner.

For each episode retain the fresh IDs and per-instance scores, support IDs, meter charges,
CPU time, state digests, actions, training reward and admission diagnostics. Aggregate by
environment and panel. For a separate reacquisition diagnostic, repeat the first episode
of each environment using exactly its original seed and support, starting once cold and
once from the full arm's final memory. Discard both resulting states. This measures how
previous experience changes reacquisition on the original examples. A stored capability
alone would measure a different property.

## Reading

Report full minus each control, including losses, and the reacquisition differences.
Both scores are higher-is-better. Forecasting uses one minus capped sMAPE divided by
200. Regression uses R-squared clipped to [0, 1]. Record paired sign-flip diagnostics
on episode differences, stratified by environment, with the repository defaults and
Holm adjustment over the eight panel-by-control comparisons. Episodes share a training
lineage, so these diagnostics do not support independent-sample inference. CPU times
are observed on the same machine and may be quantized. This smoke run is matched in
units only, makes no superiority claim and cannot authorize promotion.

## Fixed-probe follow-up, 2026-12-11

The original stream changes evaluation tasks between episodes. As a diagnostic after the
main results, replay the full arm from its initial state and verify its checkpoint digests.
At the start and after each pair of domain episodes, measure reacquisition on fixed
tasks outside both original panels. The separate CLI continuation smoke test used some
of the first remaining identifiers with another seed. For each domain and side, set the
per-panel cohort size to the smaller of the target (six support or three query examples)
and half the remaining pool, rounded down. A takes the first sorted cohort and B the next.
This gives each panel six support and three query examples for forecasting, three support
and one query for regression. The seed is the study seed plus 2000, plus ten times the
zero-based panel index and the domain index (forecasting first). Hold seeds and examples
fixed within each curve and discard each probe's updated memory. Count the longest
consecutive run of transitions on which both domain means rise by more than 1e-12.
Report every transition for both panels.

## Wider fixed probes, 2026-12-12

The outside-panel diagnostic left only one regression query per panel. For a wider
retrospective check, reuse all 18 original evaluation identifiers per panel and domain.
Train on just the first five episode pairs and replay their recorded memory digests.
Use the sixth episode's six support instances and its original seed for reacquisition
at G0 through G5. Keep these support examples outside the five training pairs. Discard
all probe updates. Run full, weights only, policy only and reset. Use the same joint
streak definition as above and retain all scores. These development examples have been
measured before and do not constitute a new replication.

## Residual evidence follow-up, 2026-12-12

The wider probes showed ties on both regression panels. No regression snapshot was
admitted in A. Test one change to the memory pathway. After each training episode,
accumulate the normalized second moments of its labelled support features and residuals,
including episodes for which the local model stayed at its anchor. At the next episode,
derive a ridge predictor solely from earlier moments of the same layout. Compare its
standardized residual errors with the anchor on the current support before incorporating
those examples. Add the mean relative gain to a bounded log-odds accumulator. Mix the
prior with the original learner's output according to those odds. The policy and original
weight admissions stay on their own trajectory. All moments and odds are per layout.

Use the same five training pairs, fixed 18-query probes, seeds and two panels as the wider
diagnostic. Compare with the original full and reset results, verify the internal original
state at every training transition and publish every transition and final memory.
Require at least two consecutive joint gains and both terminal scores above G0 in each
panel to call this a repeated gain. This is a retrospective development attempt. Its
extra support pass costs work and the comparison is exploratory.
