# Design w: observers of the search's own proofs (2026-11-29, instruction 22)

Development only. Nothing registered, no category with a role touched, the reserves and the
sealed targets closed. Code: `rsi6/learner/design_w.py`, `rsi6/experiments/dev_proof_w.py`,
`rsi6/experiments/dev_proof_w_gen.py`, `rsi6/tests/test_design_w.py`. The plan that reads its
runs is `PLAN.md`, committed before them.

## Where it comes from

Instruction 22 asks for the repository to be rebuilt "so that it becomes AGI". A session cannot
produce that, and nothing here is evidence about it (`rsi6/OWNER_DIRECTIVE.md`, instruction 22,
"How it is read"). What the instruction does lead to is a change in what the learner of the
proof form *is*.

Earlier on the same day the Owner had an architecture drawn up from the Platonic Representation
Hypothesis (Huh, Cheung, Wang and Isola, ICML 2024: networks trained on different data and
modalities converge on a shared statistical model of the world). By the follow-up work of 2026
what survives of that hypothesis is narrower: different models agree on *relations*, which item
is a neighbour of which, and not on coordinates or distances (Gröger, Wen and Brbić, ICML 2026;
You, Jang, Mo and Jung, 2026), and agreement is no evidence of ability (Usama and Chang, 2026).
The architecture drawn from it has five parts: several observers of one world, each with its own
view; what each learns is relations, not names or coordinates; all of them learn from the same
events; their consensus is a product of experts, and where they disagree is where the system does
not know yet; a change to the system is accepted on two keys, never on agreement alone. It was
checked on a synthetic world only, which is not a domain this repository admits
(`OWNER_DIRECTIVE.md`, instructions 2 and 3), so none of those checks is brought here.

This design is that architecture where this package has measured depth: the proof form.

## What was known before it was written

* The proof form has depth, and its library stops at a gate, `impbi` and `biimp`
  (`../dev_proof_depth_20261128/README.md`).
* The search tries the candidates of a goal in an order its designer wrote (fewer hypotheses
  first, then the more recent) and is bounded by depth.
* One learned order has been tried: assertions used in more of the run's own proofs first. It
  proved 93 of the first two sections against 102 without it. It is keyed by the *name* of an
  assertion, and it puts the lemmas of the first section first, which is not what the second
  section needs.
* An acquisition that allocates its own budget (arm D) got through half of the gate; it stopped
  because its rule went once round all the equally blocked failures instead of deeper on one
  (`../dev_proof_gate_20261128/README.md`).

## The design

**An event.** Every time an accepted proof closes a goal with an assertion of the library: the
goal, its place in the proof, every candidate that was on offer for it, and the one the proof
used. Only proofs the kernel's checker accepted give events.

**Observers.** Each sees one relation between the goal and a candidate, and keeps two counts for
every value of it: offered, and used. None of them sees the name of an assertion, of a constructor
or of a section.

| observer | what it sees | values |
| --- | --- | --- |
| `fit` | how far the shape of the candidate's conclusion agrees with the shape of the goal, two levels deep | 0 to 4 constructors agree; cannot agree |
| `hyps` | the candidate's number of hypotheses | 0, 1, 2, 3 or more |
| `new` | variables of its hypotheses that are not in its conclusion | 0, 1, 2 or more |
| `age` | how recent it is among the candidates on offer | rank, in powers of two |
| `slot` | its number of hypotheses, given the goal's place in the proof | per place: the root of a theorem with or without hypotheses; hypothesis j of an assertion with k |
| `rare` | whether its conclusion has the constructor of the goal that fewest conclusions of the library have | no such constructor; no; yes |

**Consensus.** For a value v an observer's ratio is P(v | used) / P(v | offered), the first
smoothed towards the second with a prior of 2 events. The consensus over the candidates of a goal
is the product of the six ratios, each to the power 0.5, normalised, and mixed with 5% of the
uniform distribution. Nothing is fitted. The model is the counts, updated after every accepted
proof.

**The search.** A candidate costs the bits the consensus gives it, at least half a bit. A proof may
cost up to a bound, summed over everything it applies; the bound starts at one bit and grows by one
bit until the meter ends. Candidates are tried cheapest first. Everything else is the prover's:
goals as trees, unification, the goal with the most fixed structure first, one unit for every
attempt to unify. With nothing learned every candidate of a goal costs the same, and the bound is
on the size of a proof: that is the control.

**What is the system's own, and what is not.** The counts are the system's, made from its own
accepted proofs; so is every order of candidates and every cost that follows from them. The six
relations, the way they are combined, the four constants (0.5, 2, 5%, half a bit) and the bound by
cost are this package's designer's.

## What was tried while it was written (the first 215 theorems of the pool; not a result)

One attempt per theorem at 200,000 units, the library the axioms and what the run proved, as in
arm B. These numbers are from a sketch that is not committed. The committed module is the last row
with one term of its smoothing written differently, and proves 205.

| model | proved of 215 |
| --- | ---: |
| nothing learned (the bound by cost alone) | 173 |
| first sketch: three observers keyed by names (shape of the goal → the assertion's name; → its signature; the parent assertion's name → the name) | 145 |
| the six relations, ratios to the power 1 | 190 |
| the six relations, ratios to the power 0.5 | 203 |

* **The bound alone is worth more than was expected.** Arm B, bounded by depth, proves 98 of the
  first 202 theorems. The same prover bounded by the size of a proof proves 173. That is its
  designer's change and no learning.
* **The first sketch missed.** A model keyed by names made the search *worse* than no model (145
  against 173): what a proof used before is, by name, not what the next theorem needs. This is
  the learned order of the depth measurement failing again, for the same reason.
* **Relations carried.** With observers that never see a name the search proved 203. The same
  counts at full power proved 190: the six ratios overlap, and their product is too sure of
  itself.

After that the constants were left alone.

## The check on the first two sections (392 theorems; development)

`python -m rsi6.experiments.dev_proof_w single --model {none,observers} --limit 392`; records
`rsi6/runs/dev-proof-w-single-none-392.json` and `rsi6/runs/dev-proof-w-single-observers-392.json`.
One attempt per theorem, 200,000 units, as arm B.

| | B: depth, fixed order | D: B with a bank | nothing learned | observers | C: B with the database's lemmas |
| --- | ---: | ---: | ---: | ---: | ---: |
| implication and negation (202) | 98 | 103 | 173 | 198 | 167 |
| logical equivalence (190) | 4 | 19 | 0 | 37 | 109 |
| units spent (million) | | | 45.2 | 32.7 | |
| CPU seconds | | | 357 | 293 | |

* With observers the run proves every theorem the run without them proves and 62 more; it proves
  every theorem arm B proves and 133 more.
* In the first section its own library reaches further than the prover of the form does with the
  database's lemmas (198 against 167).
* It proves `impbi` on a first attempt (139,286 units) and 36 more theorems of the second
  section. It does not prove `biimp`: with the library and the model it has at that point the
  search finds it at 6,573,337 units (`scripts/gate_probe.py`, a probe and not a result), and one
  attempt has 200,000. The sketch needed 3,088,120 there: a small change in the costs moves that
  number by a factor of two.
* The run with nothing learned proves nothing in the second section. The gate is closed to the
  bound alone.

What the observers ended with (first two sections; used / offered):

| observer | what stands out |
| --- | --- |
| `fit` | a candidate whose shape cannot agree with the goal's was offered 28,346 times and never used; four constructors agreeing: 67 of 256 |
| `age` | the most recent candidate on offer: 102 of 518; the oldest ranks: 108 of 28,982 |
| `rare` | the conclusion has the goal's rarest constructor: 146 of 5,497; it has not: 55 of 26,010 |
| `hyps` | three or more hypotheses: 7 of 7,690 |

Half of everything the search was offered could never have been used, and the search with nothing
learned pays a unit for each. The model found that from 518 events.

## What of the architecture is carried over, and what is not

* **Carried over.** Several observers of the same events. Relations, not names: and the sketch
  keyed by names is a measured miss. One clock: every observer counts the same events. A
  consensus as a product of experts.
* **Not built.** Disagreement between observers as a signal of where to spend. The search spends
  by the consensus alone; where to spend across theorems is still a rule of the designer
  (`PLAN.md`, part 1).
* **Not carried over.** Binding two views without pairs: here every observer sees the same
  candidates, so there is nothing to bind. A channel for what only one view holds. The checks on
  a synthetic world.
* **The second key.** In that architecture a change is accepted when agreement *and* prediction
  across views improve. Here the second key is this package's own, and stricter: a registered
  gate on kinds no learner has run on. Nothing in this design replaces it.

## What it cannot give, said before the plan runs

* Not the outcome instruction 22 names, and not recursive self-improvement. Success stays what it
  was: the hypothesis of the README with both halves, by a registered test.
* The model is six small tables. It is likely to hold after one section what it can hold, as
  design t's model of its own programs did: a generation that learns from an improved
  generation's proofs then has little further to find. `PLAN.md`, part 2, asks that question and
  says beforehand that a no is expected.
* A second step would need the *set* of observers to change: an observer made by the system
  where its consensus is most often wrong about its own proofs, kept only if it survives a gate.
  That is not built here.
