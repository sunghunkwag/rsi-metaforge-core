# Design z in the proof form: plan, fixed before the runs (2026-11-29)

Development only. Design z is design y's improver used only where the record represents the kinds
it judges (`rsi6/learner/design_z.py`; driver `rsi6/experiments/dev_proof_z.py`; tests
`rsi6/tests/test_design_z.py`; reader `rsi6/experiments/read_proof_z.py`). Instruction 23.

## Why this change

* Design x (`../design_x_20261129/README.md`): the second half holds at 20,000 units and not at
  100,000, where its third model proves 3 fewer test theorems than its second.
* Design y (`../design_y_20261129/`), which judges observers across the kinds of the record and
  removes what does not carry: on generation 2's record its later kind was the equivalence section
  represented by 36 of its 190 theorems — the ones that do not depend on the gate. Judged on their
  110 events, the improver removed seven of the first model's thirteen observers, the two it had
  found strongest among them, and the second model it made proved 567 test theorems at 20,000
  units against the first model's 574. Design y's second half fails at its first part; its
  remaining runs (generation 3 and its tests) are still running and are reported with it.
* So a kind the record barely reaches is not a sample of that kind. Design z: **a kind counts when
  the record has proved at least half of the train part's theorems of that kind** (and holds at
  least 50 of its events). With two kinds that count or more, the improver is design y's over those
  kinds; otherwise it is design x's. The half is a round number, chosen after design y's reading;
  the records it is applied to are known (below), and that is said here before the runs.

## What this makes of the chain, said before the runs

* Generation 1's record covers one kind (153 of 202, 2 of 190, 0 of 458): M1 is design x's.
* Generation 2's record covers one kind (199 of 202, 36 of 190 — under half — and 0): M2 is design
  x's. That design x's improver makes exactly design x's M2 from the rerun of generation 2's search
  was checked before this plan (the states are equal). So T2 is design x's: 586 and 648.
* Generation 3 is searched with M2 as its record stores it: design x's third search. It was started
  again before this plan to keep its events (as design y's reruns), and had not finished when this
  plan was committed. In design x's run its record covered all three kinds (201 of 202, 112 of 190,
  359 of 458). If the rerun does too, M3 is made by design y's rule over three kinds: prequential,
  the equivalence section predicted from the first, the conjunction section from both, observers
  added while they gain more than 2 nats and removed while removing them gains.
* Control Q: design x's, as in design y's plan (its record covers one kind): MQ is M1, TQ is T1.

## What was looked at before this plan was fixed

Everything of designs w, x and y that existed when it was committed: design x's tests at both
budgets, design y's second model and its test at 20,000 units. **Design z's first two models are
design x's, chosen knowing that they pass the first two parts of the second half** (T2 − T1 = +12
and +20). The one model this plan has not seen tested is M3. What the reading below can say that
is new is about M3 against M2 and against the control. The test part has now been read by design
w, design x and design y: this is a development reading with forking paths behind it, and it is
not evidence a registered test would be.

## The runs

* `python -m rsi6.experiments.dev_proof_z train --out rsi6/runs/dev-proof-z-chain.json --reuse 1=... --reuse 2=... --reuse 3=...`
  (each search taken from its rerun only if it was searched with the model this chain hands on).
* T3 at 20,000 and 100,000 units, as design x's tests, to `rsi6/runs/dev-proof-z-test-M3-<budget>.json`.

### How it is read

Design x's rules, at each budget (769 test theorems): validity; first half (T1 at least 16 above
T0, more gained than lost); second half: T2 at least 8 above T1 with more gained than lost, T3 not
below T2, T3 at least 8 above TQ with more gained than lost — **at both budgets**. T0, the prover
of the form, T1, T2 and TQ are design x's records; the reader refuses to read if design z's M1 or
M2 is not design x's.

### What is expected, said beforehand

* M3: design y's rule over three well-represented kinds. `../design_y_20261129/scripts/diag_kinds.out`
  says that in design x's third record M2's 21 observers carry to a held-out section as well as or
  better than M3's 30; design z's M3 is expected to keep most of M2's observers, add fewer than
  design x did, and be fitted on three times the events.
* Whether T3 is at least T2 at both budgets is the reading. It is not known: design x's M3 was
  10 above at 20,000 units and 3 below at 100,000, with some 45 theorems changing hands each time;
  a model that differs from design x's M3 by a few observers may land on either side.

## What a reading that holds would and would not say

That a chain of three models, the third made by an improver that judges by the kinds its record
represents, each at least as good as the last on sections none of them read, at two budgets, and
better than one generation with the chain's compute — in development, after three designs read the
same test part, with the first two models chosen knowing their tests. It would be a reason to ask
for a registered test on sections no search has read (the Owner's decision), not a result.
