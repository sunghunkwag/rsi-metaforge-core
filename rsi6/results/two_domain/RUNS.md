# Historical two-domain runs, December 4–6, 2026

The local runs used the successive plan commits `33e335c`, `018535b`, `84c858d`, `2aaf493` and `30be193` on top of `2d97ac9`. The experiment code and outputs were still in the working directory when those plans were published. This record recovers those files. The five studies form one exploratory sequence, with later designs informed by earlier results. [Status and research limitations](README.md)

Each study freezes five generations and scores every generation on the same targets within that study. The two measurements are kernel-verified Metamath proofs (higher is better) and mean per-series sMAPE on the M4 competition horizon (lower is better). Strict improvement must occur at the same two consecutive transitions in both domains, and both G4 scores must improve on G0. A tie in either domain breaks a streak.

| Study and held-out panel | G0 | G1 | G2 | G3 | G4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Shared selector · set theory, proofs / 109 | 76 | 77 | 77 | 77 | 77 |
| Shared selector · hourly/weekly, sMAPE on 128 series | 26.672 | 12.325 | 11.710 | 11.600 | 11.536 |
| New experts · uniqueness, proofs / 77 | 31 | 31 | 31 | 31 | 31 |
| New experts · next hourly/weekly cohort, sMAPE on 128 series | 23.860 | 13.312 | 13.044 | 13.131 | 11.796 |
| Literal proof patterns · propositional calculus, proofs / 256 | 0 | 0 | 0 | 0 | 0 |
| Literal-pattern study · yearly/quarterly, sMAPE on 128 series | 14.566 | 12.900 | 12.436 | 12.695 | 13.008 |
| Relative proof patterns · propositional calculus, proofs / 384 | 0 | 14 | 20 | 24 | 29 |
| Partial forecast updates · yearly/quarterly, sMAPE on 512 series | 12.431 | 11.349 | 11.065 | 11.068 | 10.997 |

Among the first three studies, only the primary selector improved in both domains on the same transition, G0 to G1. With relative proof patterns, the proof count rose at every transition, while forecast error rose slightly at G3. All four forecast runs finished ahead of their respective fixed actions.

## One selection algorithm in two domains

In each domain, G0 deploys action zero. After each training block, the learner can append one rule that overrides the incumbent action on all inputs or one side of a threshold. It chooses the rule on the growing training prefix. Each deployed target runs one action selected from four observable features. The proof and forecast policies are fitted independently. Their shared component is the learning algorithm. [Selector](../../learner/conditional_policy.py) · [Primary protocol](PLAN.md)

**Set theory and hourly/weekly forecasts.** The proof selector learns from 48 earlier targets and reuses kernel-checked traces for five proof-search experts at 3,000 units per target. G1 adds a proof of `nelneq2`. Later generations gain and lose individual proofs while the total stays at 77. Always running each expert would solve 76, 76, 74, 78 and 78 of 109, and the union of their successes contains 81 theorems. G4 finishes one proof behind the best fixed expert. The hourly/weekly selector learns on 192 series. Its G4 score of 11.536 beats the best fixed forecast, seasonal naive at 14.468. The 109 set-theory targets had already been used in other development studies. [Paired scores, decisions and target changes](shared.json) · [Fixed proof traces](../proof_portfolio/record.json) · [M4 action losses](forecast.json)

**Uniqueness and a second hourly/weekly cohort.** Five independent, full-budget provers solve 31, 14, 6, 9 and 20 of 77 targets at 1,200 units each. The deployable actions use full-budget M3, or a 400-unit M3 prefix and an 800-unit specialist restart on failure. Those actions solve 31, 28, 27, 28 and 28. Their union contains exactly the original 31 M3 successes. Even a selector with the answers could gain no proof here. The fitted proof policies all keep M3 and use 60,543 total units each. Routing scores come from deterministic recorded prefixes. The fresh forecast cohort reaches 11.796 at G4 against 14.357 for seasonal naive, the best fixed action. The M4 score worsens at G3. [Follow-up protocol](FOLLOWUP.md) · [Paired scores and controls](followup.json) · [Full proof traces](diverse-proofs.json) · [M4 action losses](forecast-followup.json)

## Reusing verified proof patterns

The third study changes the mathematical learner. It extracts trees of up to four logical rule applications from verified training proofs, replaces local hypotheses with holes and keeps rule labels literal. A generation tries its parent's bank on each of 48 new theorems. M3 may spend the remaining training budget to supply additional certified examples. The next generation appends patterns only when the block is complete. The 256 later evaluation theorems receive only the pattern search, with a separate fixed M3 control at the same 3,000-unit ceiling. The forecast learner uses the original rule selector on yearly and quarterly series. This study requires consecutive gains starting at G1 or later because G0 has an empty pattern bank. [Protocol](SKELETON_PLAN.md) · [Bank implementation](../../learner/proof_skeletons.py)

The bank grew from 0 to 112, 214, 309 and 387 patterns. It produced one training proof in the fourth block. M3 provided the other 143 training certificates. On the later 256 theorems the bank solved zero at every generation while consuming 0, 36,086, 58,276, 73,124 and 91,473 units. Fixed M3 solved 206 at a cost of 247,480 units. The forecasting side had its lowest error at G2, 12.436. The G4 value of 13.008 still beats the best fixed forecast action at 14.216. The study records one instance of training reuse and no measured transfer to these later theorems. [Training and per-target proof records](skeletons.json) · [Independent proof replay](skeleton-audit.json) · [M4 action losses](forecast-year-quarter.json) · [Joint score and forecast decisions](skeleton-pair.json)

## Resolving proof rules by position and blending forecasts

In the fourth study, a verified proof can also teach a pattern such as “use the most recent assertion with two essential hypotheses.” For the sixteen closest eligible assertions of a given arity, the pattern records the position of the premise and resolves it against each target's own earlier statements. It keeps a literal copy and retains distant rule labels. Each parent bank trains on the same 48-theorem blocks as in the preceding study. The evaluation moves to a different set of 384 later theorems, so the two panels cannot isolate the effect of the representation alone. [Fourth protocol](RELATIVE_PLAN.md)

The five banks contained 0, 171, 320, 439 and 553 patterns. In the four training blocks the parent bank solved 0, 4, 6 and 1 theorems before M3 fallback. On evaluation, successive generations added 14, 6, 4 and 5 certificates and retained every earlier success with the same proof and cost. Total charged work across the panel rose from 0 to 63,847, 106,083, 130,215 and 163,668 under the 3,000-unit per-target limit. Fixed M3 solved 266 at a cost of 450,721 units. The G4 bank and M3 shared 28 successes, the bank alone proved `biadanii`, and M3 alone proved 238. This establishes cumulative growth within the bank against its own baseline. [Training, certificates and matched M3 controls](relative.json) · [Replay audit](relative-audit.json)

The forecasting learner trained on 1,536 series, then evaluated its frozen generations on a separate 512. Each stage can blend the current forecast with an existing expert for a feature-defined subset. G4 scored 10.997, ahead of both the best fixed expert (11.700) and a single blend fitted on all training series (11.124). Between G2 and G3, error **increased** from 11.065234 to 11.067928, a change of 0.002694. The eligible joint transitions were therefore gain, miss, gain. G0 to G1 was excluded under the protocol, and the conditional replication did not trigger. [M4 policy, controls and per-series losses](forecast-blends.json)

## Fifth study on two disjoint panels

The fifth study reused the four frozen relative-rule updates and the empty initial bank. Each panel contained 256 later theorems and 4,096 M4 series, split equally between Yearly and Quarterly. Panel A used the previously unmeasured theorem interval reserved for the fourth study's conditional check. Both forecast panels used fresh intervals. The new forecast learner fitted one median residual correction on each growing prefix of 6,144 training series. The earlier blend policies were also scored unchanged. [Protocol](RESIDUAL_PLAN.md) · [Frozen forecast policies](residual-policies.json) · [Forecast scores, per-frequency results and digests](residual-panels.json)

| Panel and measurement | G0 | G1 | G2 | G3 | G4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| A · proofs / 256 | 0 | 1 | 3 | 4 | 6 |
| A · residual sMAPE | 14.280 | 13.092 | 12.767 | 12.664 | 12.633 |
| A · frozen blend sMAPE | 14.280 | 13.151 | 12.833 | 12.465 | 12.405 |
| B · proofs / 256 | 0 | 12 | 15 | 17 | 18 |
| B · residual sMAPE | 13.660 | 12.442 | 12.061 | 11.937 | 11.897 |
| B · frozen blend sMAPE | 13.660 | 12.482 | 12.213 | 11.996 | 11.922 |

The descriptive endpoint passed on both panels. Each eligible transition from G1 through G4 increased proof counts and reduced mean forecast error for each forecast method. Both panels share the same training lineage. The fixed procedure received more training data at each step. These curves leave open whether the ability to acquire new skills improved. The five exploratory attempts lack a family-adjusted significance test and CPU-matched controls. [Joint scores](frozen-pairs.json) · [Scorer](../../experiments/score_frozen_panels.py)

All previous successes retained their certificates and costs. Total bank work rose from 40,807 at G1 to 114,136 at G4 on A, and from 81,829 to 160,178 on B. At the same 3,000-unit ceiling, M3 spent 121,277 and 420,136 units and solved 231 and 135 theorems, respectively. Its successes included every G4 solution on both panels. [A records](frozen-proof-a.json) · [A audit](frozen-proof-a-audit.json) · [B records](frozen-proof-b.json) · [B audit](frozen-proof-b-audit.json)

The final residual learner beat the best fixed action (13.618 on A, 13.021 on B) and one correction fitted to all training series (12.686, 11.956). Giving all training data to every one of the four updates yielded slightly lower errors of 12.627 and 11.896. The earlier frozen blend beat its single-step controls (12.916, 12.212) on both panels.

## Do self-proved lemmas enable later proofs?

A separate intervention freezes the earlier background library, permits earlier axioms, then adds only lemmas proved by the preceding generations. It assigns each target up to 100 direct matches against the bank and spends the balance of its 1,000-unit allowance on M3. Four blocks of 32 training targets produce bank sizes of 0, 7, 8, 8 and 8. All five generations solve the same 2 of 64 subsequent auxiliary-scheme targets. No training or held-out proof cites an acquired lemma. Removing every directly cited learned lemma therefore yields zero nonempty deletion cases. The experiment supplies no estimate of the effect of deleting a used lemma. [Intervention protocol](PLAN.md) · [Proofs and deletion records](lemmas.json) · [Audit and dependency counts](lemma-audit.json)

## Connection to the earlier architecture

The parent branch implements a proof-specific recurrent controller inspired by Sakana AI's Continuous Memory Machine and Plastic CTM. Its short and long memory slots and activity-dependent matrix operate inside a theorem episode. On 32 historical targets, the trained controller found 21 proofs against 20 for frozen M3. All four controller ablations found the same 21 proofs. The studies above measure a different timescale by carrying policy rules or proof patterns across training cohorts. They use the specified expert traces or M3 and fit their own state. The evidence applies to these development panels and budgets. [Parent PR #73](https://github.com/sunghunkwag/rsi-metaforge-core/pull/73) · [Controller measurements](../../../studies/memory_plasticity/README.md) · [Analysis of the two Sakana implementations at pinned revisions](../../../studies/memory_plasticity/UPSTREAM.md)

## Reproduction

Run from the repository root using Python 3.11 or later, NumPy and `curl`. Set `OPENBLAS_NUM_THREADS=1`. The forecasting builder fetches the required CSVs and verifies their SHA-256 hashes. Series are ordered by a fixed salted hash of their IDs. Features and forecast values use only observations available before the competition horizon. The tagged M4 data provenance and exact per-action losses are in each archived forecast file. [Forecast builder](../../experiments/cross_domain_forecasts.py) · [M4 competition data](https://github.com/Mcompetitions/M4-methods)

The following POSIX shell commands use archived proof records. The first two selectors verify their stored certificates and rebuild the M4 traces. The fourth and fifth joint scorer checks the original proof cohorts, training lineage, witnesses, retained costs and archived summaries. It reconstructs the M4 training and evaluation outputs and checks the outcome digests. The original search runners are preserved for provenance. New proof search requires an explicit owner instruction under [the repository rules](../../../AGENTS.md).

```sh
export OPENBLAS_NUM_THREADS=1
python -m rsi6.fetch setmm
src=rsi6/results/two_domain
out=$(mktemp -d)
python -m rsi6.experiments.dev_two_domain --forecast "$src/forecast.json" --out "$out/shared.json"
python -m rsi6.experiments.dev_diverse_acquisition --proof "$src/diverse-proofs.json" --forecast "$src/forecast-followup.json" --out "$out/followup.json"
python -m rsi6.experiments.score_frozen_panels --directory "$src" --out "$out/frozen-pairs.json"
python -m unittest rsi6.tests.test_conditional_policy rsi6.tests.test_lemma_join rsi6.tests.test_proof_skeletons
python -m unittest rsi6.tests.test_forecast_blends rsi6.tests.test_residual_curriculum rsi6.tests.test_frozen_panels
```

To regenerate the forecast traces separately, run these commands in the same shell.

```sh
python -m rsi6.experiments.cross_domain_forecasts --out "$out/forecast.json"
python -m rsi6.experiments.cross_domain_forecasts --offset 160 --out "$out/forecast-followup.json"
python -m rsi6.experiments.cross_domain_forecasts --slow-frequencies --out "$out/forecast-year-quarter.json"
python -m rsi6.experiments.dev_forecast_blends --out "$out/forecast-blends.json"
python -m rsi6.experiments.dev_residual_curriculum fit --fourth "$out/forecast-blends.json" --out "$out/residual-policies.json"
python -m rsi6.experiments.dev_residual_curriculum score --frozen "$out/residual-policies.json" --panel both --out "$out/residual-panels.json"
```
