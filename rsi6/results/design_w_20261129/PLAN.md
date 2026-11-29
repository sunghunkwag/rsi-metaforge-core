# Design w in the proof form: plan, fixed before the runs (2026-11-29)

Development only, like `../dev_proof_depth_20261128/`: the same pool (the propositional calculus
of `set.mm` at the pinned commit), the same checker, nothing outside the pool read by a search.
The design is in `DESIGN.md`.

## What was looked at before this plan was fixed

* The first 215 theorems of the pool while the design was written, and the first 392 (the first
  two sections) with the committed module (`DESIGN.md`). The first two sections are therefore
  development for this design. What the readings below can say that is new is about what comes
  after them.
* A probe of `biimp` (`scripts/gate_probe.py`, output beside it): with one attempt per theorem at
  200,000 units before it, the search of design w finds `impbi` at 139,286 units and `biimp` at
  6,573,337. The sketch the design was written with needed 3,088,120 for `biimp`.
* A timing probe: thirty theorems deep in the pool (the 1201st to the 1230th), with the library of
  arm C and a model frozen after the first two sections, to size part 2. It printed units and
  seconds only. The units give its outcome away all the same: with the model the thirty together
  took 11,004 units, with nothing learned 600,030 at 20,000 each (every one of them failed), with
  the prover of the form 29,129.
* A smoke test of the driver of part 2 at 2,000 units: on the train part generation 2 proved 115
  theorems and generation 1 proved 70. The train part is not what part 2 reads.

## Part 1. Through the gate, at arm D's total

`python -m rsi6.experiments.dev_proof_w bank --model <m> --out <file>`

The way to spend is arm D's (`../dev_proof_gate_20261128/PLAN.md`): every theorem brings
200,000 units; a first attempt has 100,000; what is left goes to a bank; after ten first attempts
in a row have failed, one failed theorem is tried again with four times its last units, using only
what is earlier in the database; a retry that proves a theorem is followed by one more attempt, at
100,000 units, of the failures after it; nothing is spent that the bank does not hold. Its choice
of the retry is changed, for the reason arm D's account gives ("the rule went through them one by
one ... instead of going deeper on any one of them"):

* arm D: the most blocked failure; among equals the one tried with the fewest units; made only if
  the bank covers it;
* here: the most blocked failure among those whose retry the bank covers; among equals the
  earliest in the database.

Arms, the whole pool (1619 readable theorems):

* **WD**: `--model observers`. Design w: the model starts empty and learns from every accepted
  proof, whichever attempt found it.
* **W0D**: `--model none`. The same search with nothing learned, the same way to spend. The
  control for what is learned.

And on the first two sections only (`--limit 392`), because that is where the gate is:

* **D2**: `--model depth`. The prover of the form unchanged, the same way to spend. The control for
  the changed choice of the retry alone.

References, from their records: B (103), D (122), C (953).

### How it is read

* **Validity.** Every proof accepted by the checker; the total spent within the allowance.
* **The gate.** The arm proves `impbi` and `biimp`.
* **What the gate opens** (arm D's rule, unchanged). The arm proves at least 100 theorems after
  the first section that B does not.
* **What is learned.** WD proves at least 81 theorems (5% of the pool) more than W0D, and of the
  theorems where the two differ WD proves more than it loses.
* Reported beside it: proved per section against B, D, W0D and C; units and CPU seconds; every
  retry above 400,000 units and what it bought; where the arm stops; for D2, whether the changed
  choice alone gets the prover of the form through the gate.

### What is expected, said beforehand

* WD: the gate holds, but not by much. In the probe `biimp` needed 6.6 million units; the third
  retry of one failure has 6.4 million and the fourth 25.6 million, which the bank should hold by
  then. The number moved by a factor of two between the sketch and the module, so it can move
  again in this run, where first attempts have 100,000 units and the model has seen other proofs.
  Whether what the gate opens holds is not known: each later section begins with a definition,
  and each may be a gate of its own.
* W0D: `impbi` at most. With nothing learned the second section was closed at 200,000 units.
* D2: not known. `biimp` needs 3.8 million units with arm B's library; the question is whether
  the bank and the changed choice bring a third retry to it.
* A risk of the changed choice: it goes deeper on the earliest of the equally blocked failures
  whether or not any budget opens it. If the bank is sunk into one such failure, that is what
  the run shows, and it is reported as that.

## Part 2. Does what the model learns carry, and does it compound?

`python -m rsi6.experiments.dev_proof_w_gen {train,control,test}`

The two halves of the hypothesis of the README, asked in development of this model.

* **Train part**: the first section of the pool (the 202 theorems before "Logical equivalence").
  **Test part**: the rest of the pool (1417 readable theorems, in sections whose connectives the
  train part does not contain). No model is made from the test part.
* **A generation** searches the train part with the model it is handed, frozen, one attempt per
  theorem at 50,000 units, its library the axioms and what it proved itself. The model it hands
  on is made from its own accepted proofs and nothing else.
  Generation 1 searches with nothing learned and makes M1. Generation 2 searches with M1 and
  makes M2. Generation 3 searches with M2 and makes M3.
* **Control Q**: generation 1 with 150,000 units per theorem, the budget of the three generations
  together; it makes MQ. Nothing is handed from generation to generation (directive, section 5,
  item 5).
* **A test** runs a frozen model over the test part, one attempt per theorem at 20,000 units, with
  the library of arm C: the axioms and every earlier theorem of the database, statements only.
  What is measured is the search with its model on sections it never read, not a library it
  built. T0 (nothing learned), T1, T2, T3 (M1, M2, M3), TQ (MQ). Beside them, as a reference and
  not a competitor, the prover of the form with the same library and budget (Tdepth).
* The search is deterministic: one run of each. The budgets (50,000 and 20,000) are set by run
  time on two cores, not tuned on these arms.

### How it is read

* **Validity.** Every proof accepted by the checker.
* **First half (development).** T1 proves at least 29 test theorems (2%) more than T0, and of the
  theorems where the two differ T1 proves more than it loses.
* **Second half (development).** T2 proves at least 15 test theorems (1%) more than T1, with more
  gained than lost; T3 is not below T2; and T3 proves at least 15 more than TQ, with more gained
  than lost.
* Reported beside it: proved and units per generation on the train part; proved, units and CPU
  seconds per test; Tdepth; how far apart M1, M2, M3 and MQ are as models (the largest difference
  between the ratios of any observer).

### What is expected, said beforehand

* The first half holds, by a wide margin: the timing probe already showed it on thirty theorems.
  It will also show that T0 is a weak control when the library is large (with nothing learned a
  candidate among a thousand costs ten bits), which is why Tdepth is reported beside it.
* The second half does not hold. The model is six small tables; generation 2 proves more of the
  train part than generation 1 and so sees more events, but the ratios it ends with are expected
  to be close to M1's, and T2 close to T1. If so, it is the finding of design t again in this
  form: one step holds what this model can know.

## What a reading that holds would and would not say

Part 1: that a search which learns from its own accepted proofs which relations between a goal
and a candidate matter, and is bounded by what that makes of a proof's cost, gets its own library
through the gate at the total budget of arm B, where the fixed order did not. The way to spend
across theorems is still a rule of this package's designer.

Part 2, first half: that what this model learns on one section raises what the same search
acquires on sections with connectives it never saw, at the same units. It would be a development
reading on one pool, one split and one run of each; and a model that is frozen for the test is
not yet a learner that modifies itself there.

Neither is recursive self-improvement, neither is a registered result, and nothing in them is
evidence about artificial general intelligence. A registered test needs sections of `set.mm` no
search has read, which the database has in plenty beyond this pool; registering one is the
Owner's decision.
