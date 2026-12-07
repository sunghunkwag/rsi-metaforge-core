# Fifth study: two larger out-of-sample panels with frozen proof banks

The fourth study improved at every proof transition but its forecast error rose by 0.00269 between G2 and G3. Consequently its conditional confirmation was not triggered. This new exploratory protocol uses the previously unmeasured potential proof confirmation interval as panel A and an additional interval as B. Preserve the fourth study's negative result.

## Frozen proof component

Use the actual 192 training rows, their verified proofs, and the five ordered banks from relative.json without learning any further rule. Reconstruct the five banks and evaluate [1088,1344) and [1344,1600) of the historical typed propositional pool respectively. Keep the 3,000-match ceiling, normal-proof kernel, deterministic search and fixed M3 control and measure costs and retained certificates. These intervals are disjoint from all earlier paired proof test targets. Historical development exposure of the fixed proposer limits claims of blindness.

## Forecast candidates and controls

Hold the fourth study's forecast blend policies and one-step control fixed and replay them on both new panels as a comparator. The primary candidate learns corrections to its predecessor's forecasts. Take salted Yearly and Quarterly series at [1440,4512) per frequency, using four consecutive interleaved blocks of 768 per frequency, all disjoint from the fourth study. Starting at the last value, fit one update on each growing training prefix. Within each frequency, horizon step and leaf, estimate the median of (observed value minus incumbent forecast) divided by max(abs(last), 1e-8). Try a single leaf then one binary split on each of the four existing features at each prefix quartile (linear); left means <=. Require at least 32 training cases in each participating leaf of each frequency. Add half the estimated residual times the scale to the incumbent. Select a strict improvement in mean per-series sMAPE over the prefix, keeping the first tie in ascending feature and cut order. Fit only on training targets. Also train the best single full-prefix update with a half or full step, and a four-update batch control given the whole training pool at every update; report fixed experts. Freeze the policies before opening either evaluation panel.

For testing, use [4512,6560) and [6560,8608) respectively in each frequency, 4,096 test series per panel, from the same four pinned competition files. Report both methods and all controls regardless of outcomes, plus by-frequency scores and replayable outcome digests. Do not use either test to choose a method, generation or hyperparameter.

## Decision

For each panel, pair its proof trajectory with the primary residual learner. Require strictly increasing held-out proof count and strictly decreasing mean sMAPE for the same two consecutive transitions after G1, plus a G4 improvement over G0 in both. Require both disjoint panels to pass for a replicated milestone. Report the unchanged blend comparator under the same rule separately. Shared training lineage and public historical data limit interpretation; neither panel establishes acceleration or general intelligence. After these two panels, report this study and all prior attempts, including any failure. An additional confirmation of a redesigned learner would require a different, newly designated proof corpus.
