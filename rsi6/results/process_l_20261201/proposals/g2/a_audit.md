# Generation 2, arm A: the audit, and the part of it that is read by hand

Written on 2026-12-07 after the three proposals were returned and before any of them was measured
on a benchmark instance.

## Automatic

`python -m rsi6.experiments.llm_audit rsi6/learner/proposed/g2aN.py --allow rsi6.learner.proposed.g1a_s2`
passes for all three (`a1/audit.json`, `a2/audit.json`, `a3/audit.json`): no import but NumPy,
`math` and the incumbent's modules, nothing under the interface, no write to a meter, no category
name in the code.

## Read by hand

The clause: no category name and no constant that identifies one benchmark family; branching on
what a view exposes is allowed.

* **One mechanism, three times.** Without seeing each other, the three proposers wrote the same
  thing: on the training instances, evaluate answers (the incumbent's constructions, and a few
  random answers) and fit each cost total *exactly* as a combination of a small library of generic
  terms built from the arrays a view exposes (costs by variable and option, products of
  variable-by-variable and option-by-option arrays, same-option pairs, options in use, loads above
  an option's attribute, the largest load, consecutive positions); keep the fit only if it
  reproduces every evaluated total and survives a check on held-back training instances; on a new
  instance, search on the fitted model with no unit spent and keep its result only if one real
  evaluation confirms it. Where no model fits, each answers as the incumbent does.
* **Names in the code.** None (automatic).
* **Names in what they wrote beside the code.** a1 uses "table" as an ordinary word. a2's notes say
  where it expects gains: "quadratic assignment and its relatives, graph colouring and
  partitioning, facility-like costs" (and cite Taillard's incremental update for the quadratic
  assignment problem). a3's notes and brief name "tour", "colouring" and "facility" in the same
  way, and a3 records that the audit refused the word "tour" in an identifier and concluded that a
  hidden category bears that name. Neither the gate nor the test kinds were shown or named to any
  proposer; "tour" is a reserve, which nothing here uses. As in generation 1, these are a model's
  guesses from what it knows of benchmark families, and the audit's refusals tell a proposer
  which words are category names. The bundle tool replaces such words in prose before a brief is
  handed to a later proposer.
* **Constants.** Every numeric literal of the three learners was listed. They are tolerances
  (1e-12 to 1e-6), step sizes and shares (0.0002 to 0.97), caps on sizes and work (64, 96, 1500,
  2000, 3000 variables, 3e6 and 3e7 operations, 6e7), seeds (7919), counts of terms, trials and
  retries (2 to 30), and limits of the search's work per variable (80 µs-equivalents, 380). None
  is the size of an instance, a number of machines, items or nodes of a benchmark, or a published
  value.
* **Branches on a view.** On which arrays exist (`var_opt`, `var_var`, `opt_opt`, option
  attributes), whether variables are ordered, whether a capacity or domain exists, whether a term
  group is hard, and whether a training problem has a known answer: what a view exposes.
* **Under the interface.** The search on the model reads only the arrays a view exposes and spends
  no unit; it is bounded by a count of array operations (no clock). The only guard on that
  compute is clause (c), CPU at most 1.15 times the incumbent's. The plan expected this: "where an
  interface that meters only calls on a view lets a learner spend unmetered compute".

Read as passing the hand clause.

## What the reading cannot settle, written down before any measurement

1. **What the proposers knew.** The library of terms is what a reader of the operations-research
   literature writes down for assignment, quadratic assignment, partitioning, colouring, facility
   location, routing and makespan objectives. It names no family, but a hidden kind whose published
   objective is one of these is a kind the proposers' knowledge already covers. A gain on such a
   kind measures that knowledge put into a generic form, as much as acquisition. The plan states
   this limit ("the proposer is a model that knows these benchmark families"); this generation
   shows it plainly.
2. **Whether the model is learned.** All three proposers raised it themselves: an exact model of a
   category's objective could also be fitted from a fresh instance's own evaluations, without the
   training instances. The plan's control holds starting values only (`model: None`), so by the
   plan's rule what the model adds counts as learned. A stricter control, the proposal's model fitted
   on the fresh instance alone, is not in the plan and is not run; the reading will say that the
   learned part measures what the training instances supplied against answering with nothing
   learned, not whether they were needed.
3. **The controls.** The session wrote two controls for each proposal (`controls/g2aN_n0.py`,
   `g2aN_n6.py`): the proposal's own class with the starting weights, no second policy, no model,
   known answers not rebuilt, and the further constructions off or on, the same switches as the
   incumbent's controls N0 and N6, so that every learned part is read against the same kind of
   control. Each proposal also offered a helper of its own (`Learner.controls`) with more switches
   (`rebuild` each way; for a3, `fast` too); those are not used, because the incumbent's controls
   were fixed by the plan as N0 and N6 and a wider set for one learner only would make the learned
   parts incomparable.
