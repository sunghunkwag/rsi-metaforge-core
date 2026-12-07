## Log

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
