# Design x: observers the search chooses for itself, and generations that reach further (2026-11-29)

Development only, like design w (`../design_w_20261129/`). The module is
`rsi6/learner/design_x.py`, the driver `rsi6/experiments/dev_proof_x.py`, the tests
`rsi6/tests/test_design_x.py`.

## What design w left

Design w learns, from the search's own accepted proofs, which relations between a goal and a
candidate the proofs used: six observers, each a table of counts, combined by a product with a
weight its designer wrote. Learned on the first section, it carries to sections whose connectives
it never saw (the first half of the hypothesis, in development). A model made by a search that
used the first model proved 5 theorems more where 15 were needed: the second half was not there.
Its plan had said why it expected that: the six tables hold after one pass what they can hold.

Two things were the designer's and not the system's: which observers exist and how they combine,
and what data a generation can reach. Design x changes both.

## The model: a conditional logit over observers the improver chooses

**Primitives** are relations, never names of assertions, constructors or sections:

| Primitive | What it sees on a candidate |
| --- | --- |
| `fit2`, `fit3` | constructors on which the shape of its conclusion agrees with the goal's, to depth 2 and 3; or that they cannot agree |
| `hyps` | its hypotheses (capped at 3) |
| `new` | variables of its hypotheses not in its conclusion (capped at 2) |
| `age` | how recent it is among the candidates on offer (log2 of the rank) |
| `rare` | whether its conclusion has the goal's rarest constructor (rarest in the library) |
| `csize`, `dsize` | constructors of its conclusion to depth 3; that against the goal's (−3 to +3) |
| `hsize` | whether its largest hypothesis is smaller than, as large as, or larger than its conclusion |
| `same` | whether a hypothesis has its conclusion's shape |
| `slot`, `depth`, `gopen`, `gsize` | of the goal: its place in the proof, its depth, whether it has open variables, its size |

**Observers** are one candidate primitive, two, or one with a goal primitive: 95 in all. A
candidate's score is the sum over the model's observers of a weight for the value each sees; its
probability is the softmax of the scores over the candidates of the goal (a conditional logit).
The weights maximise the likelihood of the choices the accepted proofs made, minus an L2 penalty.

**The improver** makes a model from a record of accepted proofs. Starting from the observers of the
model it was handed, it adds, one at a time, the observer of the grammar that most raises the
likelihood of the record *held out* (two folds by theorem, each fitted on the other), while the
rise is more than 2 nats; then it picks the penalty (0.25, 1 or 4) the same way and fits all the
weights on the whole record. Which observers a model has, and how strongly it trusts them, is
therefore decided by the search's own record and not by the designer; a record with more and
harder proofs can carry more observers.

**The search** is design w's, with these costs: a candidate costs `-log2` of its probability
(mixed 5% with the uniform distribution; at least half a bit), a proof may cost up to a bound, the
bound grows one bit at a time. A model with no observers gives every candidate of a goal the same
cost: the same search with nothing learned.

## The generations: what a model is made from

In design w's part 2 every generation searched the first section only; the second generation
proved 192 of its 202 theorems where the first proved 138, and the extra proofs were more of the
same. A probe for this design (`PLAN.md`) found that a model made from proofs that lie *past the
gate* of `impbi` and `biimp` (which only a search with a model reaches with its own library) is
better on a third section than one made from the first section alone.

So a generation here goes through a train part of three sections (850 theorems) with its own
library and the model it was handed, frozen, by arm D's way to spend as design w changed it. How
far it gets — whether it passes the gate, how much of the equivalence and conjunction sections it
proves — depends on that model, and the next model is made from what it reached. That is the route
by which a better mechanism could make a better next one: by reaching proofs a worse one cannot.

## What is carried over and what is not

* From design w: the search, its bound, its cost floor, its units, the bank, the checker, and the
  name-free rule for what a model may see.
* Not carried over: the six fixed tables and their product; the train part of one section.
* Nothing in design x reads the name of an assertion or a constructor; the rarest constructor is
  found from the library's counts at the time of the search, as in design w.
* No integer, list or puzzle domain is added, no language model is called, and every proof is
  decided by the kernel's checker.
