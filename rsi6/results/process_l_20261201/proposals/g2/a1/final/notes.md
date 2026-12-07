# Notes of the improver of generation 2

The submission is `proposal/learner.py` (one submission; it is final). It passes
`harness/audit.py`, `harness/smoke.py` and `proposal/tools/stress.py`.

## What the learner does

It is a subclass of the incumbent (`rsi6.learner.proposed.g1a_s2.Learner`).

* **Untrained answers and the prediction form are the incumbent's, unchanged** (the calls go to
  the parent class). So (a') cannot fail, and on prediction categories the learned part is the
  incumbent's.
* **Assignment form, acquiring: a model of the objective.** Before the weight search, the
  learner draws 4 random well-formed answers per training problem (with a generator of its own,
  seeded from the problem sizes, so that the weight search draws exactly what the incumbent's
  draws), evaluates them (4 x n units per problem) and fits every cost group total (detail
  groups excluded) as a sum of *generic terms* computed from the exposed arrays only, with the
  same coefficients for every training problem, by a greedy pursuit that must meet every total
  exactly (relative 1e-7). The terms (`term_list`):
  * pairs: sum over i, j of `var_var[r][i, j] * O[a_i, a_j]` for O an `opt_opt` matrix, the
    identity ("same option"), all ones, and, with at most three options, every single pair of
    options;
  * sums of `var_opt[r][i, a_i]`, and of products of a variable attribute (or one) with an option
    attribute (or one, or with at most three options the indicator of each option);
  * options in use, counted or weighted by an option attribute;
  * overloads: per option, the part of the summed load (one, a variable attribute, or a
    `var_opt` matrix) above an option attribute;
  * where variables are ordered: consecutive positions `O[a_k, a_k+1]` and the closing pair
    `O[a_last, a_first]` for each `opt_opt` matrix.
  A model whose every cost group is met is checked by a search on it on the 4 smallest
  training problems from random answers, each result evaluated for real (it must meet the
  model). Where every soft group is met but a hard group is not (limits held in no exposed
  array), a *partial* model of the soft groups is kept, checked on fresh random answers.
  Where no term is computed from an exposed array (only counts), nothing is tried and nothing
  is spent.
* **The weight search** is the incumbent's, copied (`_search_policy`) only to take the units it
  plans with (those before the model) and a factor on its steps and units: 0.75 where a full
  model holds (this pays for the search on the model), 1 otherwise. Without a model, or with a
  partial one, it is the incumbent's search exactly (same draws, same plan; it can differ only
  where units bind, by the few units of the fit).
* **Assignment form, answering with a model** (`_apply_model`): the incumbent's own
  constructions (known answer, first and second policy, further constructions, with its rules for
  units), the model checked on their real totals (if it misses, the incumbent's random changes
  follow as before); then
  * full model: an iterated descent on the model, without units: best improvement over every
    reassignment of one variable, every exchange of two (at most 96 rows at a time), and where
    only consecutive positions cost every turning round of a stretch; lexicographic (hard, soft,
    and where options in use cost, minus the sum of squared loads as a tie-break that gathers
    load on fewer options); where options in use cost, after every descent the three least used
    options are each emptied in turn (every variable of the option to its best other option,
    one after the other), kept if the model says the cost falls; kicks of random moves (6 % of
    the variables) and descents while the
    work allows (`SEARCH` = 1 x an estimate of the incumbent's answering, counted in estimated
    microseconds, no clock) and until 12 kicks in a row found nothing better; skipped where one
    scan would take more than half of that; the result evaluated for real and kept only if the
    evaluation meets the model and is better;
  * partial model: changes of one or two variables that lower the soft cost under the model,
    evaluated for real in random order, the first that lowers the real cost made, until the
    units end or every such change has been tried (the incumbent's random changes, less those
    the model knows cannot help).
* Safety: no model above 3000 variables (or n*m above 3e6); any exception while fitting means
  no model; any exception in the search returns the best real answer; a model term missing on
  a new problem, or a model that misses a real total there, means the incumbent's way; where no
  construction can be finished, a random well-formed answer is the start.

## The control of this learner (for the coordinator)

The capability is the incumbent's (`weights`, `learned`, `fast`, `shortlist`, `alts`,
`rebuild`, `extra`) plus `model` (fitted from the training instances; starting value: none).
With no `model` key (or an empty `groups`), `apply` is exactly the incumbent's. So the control
is the incumbent's control: starting weights, no second policy, no model, with the switches
`learned`, `fast`/`shortlist`, `rebuild` and `extra` (0 or 6) tried each way.
`Learner.controls(problems)` returns these capabilities (it is what the bench uses).
A model with all coefficients at zero would be refused on every new problem by the check on
the real totals, so that reading of "starting values" gives the same control.

Note for the hand reading: the model is fitted on training instances only. A model like it could
in principle be fitted from a new problem's own constructions; this learner does not do that,
and its control has no model.

## Evidence (made-up instances; proposal/tools/bench.py, `--base --control`)

Learned part (acquired minus the best of untrained and controls, per kind, means over seeds),
change against the incumbent, seeds 1-3 / seeds 4-6:

| kind | layout | 1-3 | 4-6 | CPU ratio 1-3 |
|---|---|---|---|---|
| bins | options in use + overloads | +0.006 | +0.010 | 0.86 |
| shop | ordered, no arrays (no model) | 0 | 0 | 1.00 |
| quad | pairs | +0.203 | +0.185 | 0.92 |
| sack | soft only (partial model) | +0.051 | +0.010 | 1.01 |
| series, plain | prediction | 0 | 0 | ~1 |
| fix | known answers, var_opt, overloads | +0.313 | +0.314 | 0.74 |
| route | ordered, consecutive positions | +0.063 | +0.045 | 0.94 |
| tasks | var_opt, overloads, domain, capacities | +0.022 | +0.051 | 1.00 |
| cut | two options, pairs | +0.040 | +0.054 | 0.96 |
| color | pairs (same option, hard), options in use | +0.031 | +0.000 | 0.91 |
| site | var_opt + options in use weighted | +0.051 | +0.022 | 0.94 |

(Seeds 1-3: the final learner on all 12 kinds. Seeds 4-6: the final learner on bins, color and
site; on the other kinds version G, which answers them identically.)

Mean over the 12 kinds +0.065 (seeds 1-3); CPU total 0.94 of the incumbent's. Per seed, every
run of seeds 1-3 is at or above 0; of seeds 4-6 one is below (color seed 5, -0.031): the
shortened weight search gave a different policy there (with the full weight search color seeds
4-6 were +0.014, +0.010, 0.000, at CPU 1.06). The control is the same for both learners (same
code path without a model), so on the bench the change of the learned part equals the change
of the acquired score. `cut`, `color` and `site` are layouts I added to the bench (no train kind
has them).

## What did not work

* Partial models with the changes tried best gain first: -0.024 on sack (the largest soft gains
  are the ones that break the hidden limits). Random order: +0.05.
* Shortening the weight search also for partial models: slightly worse on small instances.
* One construction and a search instead of the incumbent's constructions: one seed of color
  lost 0.018 (the incumbent's further constructions found better starts).
* Answering with the starting weights beside the model (no weight search): site -0.10,
  route -0.01; the policy still matters where the search meets barriers.
* A search on the model without a tie-break: nothing on bins and color (plateaus of options in
  use); the gathering tie-break gives +0.006 to +0.03 there, emptying options adds about +0.01
  on site and nothing measurable on bins and color.
* The full weight search beside a full model (MODEL_STEPS = 1): better on color and site seeds
  4-6 (no seed below 0), but CPU 1.06 to 1.08 there instead of 0.88 to 0.94; I kept 0.75 for the
  margin on test (c).

## What I expect on unseen categories

* Categories whose cost groups are sums of the generic terms (pairs of variables and options,
  per-variable costs, options in use, overloads of an option attribute, consecutive positions):
  large gains of the learned part (+0.01 to +0.3 on the bench), CPU at or below the incumbent's.
* Categories where only the soft cost is such a sum: smaller gains (+0.01 to +0.05).
* Others (no informative arrays, max-type objectives, prediction): the incumbent exactly where
  the arrays give no terms; where terms exist but nothing fits, the same scores up to the few
  units the fitting takes (4 x n per training problem), CPU within noise.
* Risks: an adapter whose totals follow the terms only up to per-instance factors (no model
  then, no harm); CPU on categories with cheap kernels where the search costs more than the
  incumbent's answering (bounded by the work count, 1x an estimate of the incumbent's
  answering; the shortened weight search pays for it on the bench); the shortened weight search
  can cost a little on a seed where the search on the model adds little (two runs of 72).

## Work log

* Incumbent on the bench, seed 1, learned part: bins +0.041, shop +0.110, quad +0.113,
  sack +0.057, series +0.052, plain +0.263, fix -0.001, route +0.046, tasks +0.003.
* Version A (proposal/learner.py = proposal/work/learner_dev.py at this point): the incumbent's
  search unchanged; after it, a model fitted on 4 random answers per training problem (exact
  greedy pursuit over the term library), checked by a search on the model on the 4 smallest
  training problems and one real evaluation each. In apply: one construction under the policy
  (or the known answer), the model checked on it, an iterated descent on the model (reassign,
  exchange, turn round a stretch where only consecutive positions cost) for about the work of the
  incumbent's answering, the result evaluated and kept if the evaluation meets the model and is
  better. Bench (2 seeds), learned part change: quad +0.208, route +0.066, fix +0.317,
  tasks +0.012, bins 0, shop/sack/series/plain exactly 0. CPU ratio 0.92 to 1.18 where a
  model holds, 1.00 elsewhere. Smoke and stress pass.
* Version B (installed): the model is fitted FIRST, with a generator of its own seeded from the
  problem sizes (the main generator's draws stay the incumbent's), and the incumbent's weight
  search is a copy (`_search_policy`) planned with the units there were before the model, its
  construction steps scaled by MODEL_STEPS = 0.75 where a model holds. The search on a fresh
  problem stops after STALL = 12 kicks without a better answer. Bench added layouts `cut`
  (two options, pairs), `color` (pairs and options in use, hard clashes), `site` (var_opt and
  options in use weighted by an option attribute). Note: adding kinds to the bench changes the
  instances of every kind (the generator is seeded with the index of the kind in the sorted
  list), so logs before and after are not comparable.
  Bench (2 seeds), learned part change: quad +0.195, route +0.058, fix +0.312, tasks +0.028,
  cut +0.044, site +0.043; bins, color, shop, sack, series, plain exactly 0. CPU ratio
  0.77 to 1.07 (the trimmed weight search pays for the search on the model).
  With the starting weights instead of the learned ones beside the model (TRY_PRIOR), site
  falls by 0.10 and route by 0.01: the policy still matters where the search meets barriers.
* Version C (installed): where options in use cost (a U term), moves that change neither the
  hard nor the soft cost are ordered by how much they gather the load (of the first overload
  term, else the count) on fewer options: minus the sum of squared loads is a third level of
  the lexicographic choice. Bench (2 seeds): bins +0.0066, color +0.030, site +0.042 learned
  part (bins and color were 0 before). The deltas of every move kind were checked against
  recomputed model values on all eight assignment layouts (proposal/work/test_search.py): no
  mismatch.
* Version D: the search on the model starts from the best of the incumbent's own constructions
  (known answer, first and second policy, further constructions under changed weights, with
  the incumbent's rules for units) and replaces only its random changes. Fixes the one losing
  seed of `color` (0.9148 -> 0.9525 against the incumbent's 0.9331): there the incumbent's
  further constructions found better starts than one construction and the search.
* Version E (installed): where a model holds, the weight search is also capped at
  MODEL_STEPS of the units (on ordered problems units bind before steps). route CPU ratio
  1.35 -> 1.01, learned part unchanged. Bench (3 seeds) learned part change: quad +0.203,
  route +0.063, fix +0.313, tasks +0.022, cut +0.040, color +0.027, site +0.038, bins +0.006,
  shop/sack/series/plain exactly 0; every seed of every kind >= 0. CPU about 0.94 overall.
* Version F (in work/learner_dev.py, being benched): partial models. Where every soft group is
  fitted exactly but a hard group is not (limits that no exposed array holds), the model of the
  soft groups is kept (checked on fresh random answers) and a new problem is answered by the
  incumbent's constructions, then changes of one or two variables that lower the soft cost
  under the model, evaluated for real in random order, the first that lowers the real cost made
  (the incumbent's random changes, less those the model knows cannot help). First try ordered
  the changes by their gain: worse than the incumbent (-0.024 on sack), because the largest
  gains are the ones that break the hidden limits; random order: +0.052 on sack (3 seeds).
  The weight search is not shortened for a partial model (smoke `selection` was slightly worse
  with it shortened).
* Version F installed (with size guards: no model above 3000 variables or n*m above 3e6; any
  exception while fitting means no model; exceptions in the search return the best real
  answer). Bench, 3 seeds, 12 kinds, learned part change: bins +0.006, shop 0, quad +0.203,
  sack +0.051, series 0, plain 0, fix +0.313, route +0.063, tasks +0.022, cut +0.040,
  color +0.027, site +0.038 (mean +0.064); no seed of any kind below 0; CPU total 0.93 of the
  incumbent's (per kind 0.75 to 1.01). Smoke, stress, audit pass.
* Version G (installed): the search is skipped where one scan would take more than half of its
  work; where no construction can be finished, a random well-formed answer is the start.
  Bench seeds 4-6 (12 kinds): see the table above. `proposal/tools/modelcheck.py` checks every
  move's change against the recomputed model on 9 layouts: no mismatch; measured CPU over the
  work count 0.77 to 1.19.
* Version H (installed, final): where options in use cost, after every descent the three least
  used options are each emptied in turn (`Walk.empty`, single-row deltas `Walk.row`, checked
  equal to the full scan on 8 layouts), kept if the model says the cost falls. 6 seeds:
  bins +0.008, color +0.015, site +0.037 (G: +0.008, +0.014, +0.025). Full bench seeds 1-3:
  the table above. Smoke, stress (81 settings, 0 failures), audit pass.

## What to return: status

* `proposal/learner.py`: version H, final.
* `proposal/notes.md`, `proposal/brief_next.md`, `proposal/tools/` (bench.py changed,
  modelcheck.py new, stress/trace/equal adapted to the new learner): written.
* `proposal/reports.md`: this environment refused to let me write a file of that name (it
  takes report files from an agent to be findings that belong in the returned text). The one
  report is the text I returned to the coordinator, word for word.
