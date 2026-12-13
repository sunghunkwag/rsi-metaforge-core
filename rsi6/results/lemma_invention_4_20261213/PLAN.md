# Track A, attempt 4: the next generation's model can tell an invented lemma from a given statement (plan, 2026-12-13)

Development. Written, with its code, and committed with `FROZEN.sha256` **before any arm runs**. The invention stages
are not run again: this attempt reads attempt 3's kept lemmas and random fragments where they are, pinned by attempt 3's
`FROZEN_INVENTION.sha256` (commit `13b9549`, before attempt 3's arms ran; checked by the driver). Instruction 34
(`rsi6/OWNER_DIRECTIVE.md`) asks for this line; the decision rules are `rsi6/RESEARCH_PLAN.md`, section 14. Nothing
here is written to the ledger (a development reading).

## Which attempt, and what it fixes

**Attempt 4 of at most 4** of the lemma-invention line (the original attempt and three fixes; instruction 34, change
C): the last fix the line allows. It fixes **attempt 3** (`rsi6/results/lemma_invention_3_20261212/`), whose gate failed
on 2026-12-12: on the 504 theorems of the development panel the chain with 31 generalized lemmas kept by their measured
use proved 323 against 318 without them (16 gained, 11 lost, exact McNemar p 0.44), 7 of the 16 gains cite a lemma, and
the random fragments generalized the same way proved 317. Attempts 1 (lemmas chosen by compression) and 2 (lemmas kept by
their measured use) failed before it (320 against 318 each). If this attempt fails, the line is abandoned and its README
says why.

### The diagnosis, from attempt 3's committed raw results

Attempt 3's README named two candidate causes: the reach of the lemma set on the panel's sections, and the variation of
the model made from the generation with lemmas. Its records (`reading.json`, `raw/test_L.json`, `raw/test_IL.json`,
`raw/gen_L.json`, `raw/gen_I.json`) show that the second has a cause of its own, upstream of the variation:

1. **The model made from proofs that cite lemmas does not use lemmas more.** Generation 7 with the lemmas cited them in
   68 of its 217 proofs (79 citations), and the model made from those proofs (M7L) was handed on. On the panel, M7L with
   the lemmas cites one in 15 proofs; the incumbent's model (M7I), made from a generation that never saw a lemma, cites
   one in 16 with the same lemmas (arm IL). Learning from 79 lemma choices left the use of lemmas where it was.
2. **It cannot, by construction.** Design x's model (`rsi6/learner/design_x.py`) scores a candidate by observers of
   relations between the goal and the candidate (shape agreement, hypotheses, open variables, recency, size; never a
   name). No primitive sees whether a candidate is a lemma the system invented or a statement it was given, so the only
   way the improver can fit the record's lemma choices is by moving the weights of the generic observers, which also
   order every other candidate of every other goal.
3. **That movement is the variation.** M7L and M7I differ in one of their 31 observers (generation 7 added
   `csize|fit3` for L and `fit3|gopen` for I) and, on the 30 they share, by up to 1.27 in a weight (`raw/gen_L.json` and `raw/gen_I.json`, `model_state`); with the same lemmas on the panel
   they differ on 18 theorems, 9 each way (L against IL), as many as the lemmas move with the model held fixed (IL
   against I: 7 gained, 2 lost, every gain through a cited lemma).

**The cause this fix aims at** is 2, behind 1 and 3: the proofs that cite lemmas are a record of when the system's own
lemmas are worth trying, and the model cannot hold that record, because it cannot tell an invented lemma from any
other statement. Instruction 34 asks that the next generation's model learn to use the invented lemmas; in attempts 1
to 3 it had no way to.

## The fix (one change: one more primitive the model may observe)

**Design xi** (`rsi6/learner/design_xi.py`) is design x with one more candidate primitive, `inv`: 1 when the candidate
is one of the invented steps the search is handed, 0 otherwise. It describes the candidate's provenance (made by the
system from its own verified solutions, or given), not its name, section or form; it means the same in any form whose
library can hold invented steps. The grammar keeps design x's rule (one candidate primitive, two, or one with a goal
primitive) over eleven candidate primitives instead of ten: 110 observers instead of 95, 15 of which hold `inv`.
Whether any of them enters the model is decided by design x's improver, unchanged: starting from M6's observers, it adds
the observer that most raises the held-out likelihood (two folds by theorem) of the generation's own accepted proofs
while the rise exceeds 2 nats, then chooses the penalty the same way. When no event of a record had an invented
candidate on offer, design xi's improver is design x's improver itself.

The change applies to the arms whose library holds invented steps, **L** (the kept lemmas) and **R** (the random
fragments, so that clause (b) compares like with like): their generation 7 records `inv` in every event, their improver
may choose observers of `inv`, and their test's search computes `inv` for the model it hands on. M6, which guides
generation 7 in every arm, holds no observer of `inv`, so **the search of generation 7 is attempt 3's, theorem for
theorem** (this is checked: arm L's and arm R's generation must reproduce attempt 3's rows and proofs byte for byte,
and `rsi6/tests/test_invention_aware.py` checks it on twelve train theorems). The only difference from attempt 3 is
therefore the model handed on (M7L and M7R) and what it does on the panel. Arms I, H, T0 and IL use design x's code,
unchanged.

Everything else is attempt 3's: the corpus, the candidates, the trial, the utility, the selection, the 31 kept lemmas
(`lemmas_L.json` of attempt 3, sha256 `77235cb9...be8`) and the 31 random fragments (`lemmas_R.json`, sha256
`f5054cd4...413`), generation 7, design x's improver, the test, the panel, the metric and the gate. The code of attempts 1
to 3 is not changed; attempt 4 adds `rsi6/learner/design_xi.py`, the driver `rsi6/experiments/dev_lemma_invention_4.py`
with its reading `read_lemma_invention_4.py`, and `rsi6/tests/test_invention_aware.py` (registered in
`.github/workflows/rsi6-tests.yml`).

Data hygiene is attempt 3's: the lemmas come only from the system's own accepted proofs of train theorems; the model
learns only from generation 7's accepted proofs of train theorems; nothing of the panel is read before the test.

## Arms (every arm starts from the same M6 and spends the same units)

| Arm | Generation 7 (train part, 354 theorems) | Test (development panel) |
| --- | --- | --- |
| **L**, kept lemmas, design xi | the chain's library plus attempt 3's 31 kept lemmas as they come; events record `inv` | M7L (design xi's improver), test library plus the kept lemmas |
| **I**, the incumbent | the same, no lemmas (attempts 1 to 3's arm I, re-run; design x) | M7I, test library |
| **R**, random fragments, design xi | the same with attempt 3's 31 random fragments (same sizes, generalized the same way); events record `inv` | M7R (design xi's improver), test library plus the fragments |
| **H**, human lemmas | arm C of design w: every earlier statement of the train part, proved or not (re-run) | M7H, test library |
| **T0**, nothing learned | (none) | no model, test library |
| **IL** (reported, decides nothing) | (arm I's) | M7I, test library plus the kept lemmas: the lemmas with the model held fixed (attempt 3's IL, re-run) |

* Generation 7: one attempt per theorem in database order at **20,000 units**; the model it hands on is made from its
  accepted proofs, starting from M6's observers.
* Test: the **development panel**, one attempt per theorem at **20,000 units**, the library every earlier statement
  except the kept propositional section's, plus the arm's lemmas for L, R and IL.
* The search, the improver and the selection are deterministic: one run of each arm. Arms I, H and T0 must reproduce
  attempt 1's records byte for byte; arms L's and R's generation and arm IL's test must reproduce attempt 3's; arm L's
  test is run twice (the replay check: rows and proofs byte-identical).

**Panel** (unchanged): attempt 1's development panel, `rsi6/results/lemma_invention_20261211/panel_dev.json`, 504
theorems of the auxiliary axiom schemes (379) and uniqueness (125), sha256
`b5a5760024bcec1f07b4afb1cdb173553684dad545b14ab96f647e36942352ee` (checked by the driver before use). The replication
panel of attempt 1 (589 theorems of amendment 7's registered test) stays untouched: it is used only after a pass.

## Metric and gate (attempt 1's, unchanged)

Primary metric: theorems of the development panel proved (an accepted proof), arm by arm, paired by theorem.

**The gate passes only if all of these hold:**

* **(a)** L proves at least 5 more panel theorems than I (1% of 504), gains more than it loses, and the exact McNemar
  test of L against I has a Holm-adjusted p below 0.05;
* **(b)** L proves more than R, gains more than it loses, and the Holm-adjusted McNemar p of L against R is below 0.05;
* **(c)** at least half of the theorems L proves and I does not are proved by proofs that cite a kept lemma;
* **(d)** compute: L's CPU per unit on the test is within a factor 1.15 of I's; if not, a CPU-matched control of I is
  run as section 14.3 fixes (I's test budget raised in steps of 10% until its measured CPU lies within +-10% of L's;
  the first run inside that band is scored) and L must also prove at least 5 more than it with exact McNemar p below
  0.05; if no run lands in the band, the comparison is void;
* **(e)** validity: every lemma and every accepted proof that a count rests on is accepted by both checkers.

**Family and attempts.** This is the fourth protocol of the line; three came before it. By section 14.2 the family is
all four attempts' comparisons: {attempt 1: L vs I (p 0.8388), L vs R (p 0.1153); attempt 2: L vs I (p 0.7905), L vs R
(p 0.0043); attempt 3: L vs I (p 0.4421), L vs R (p 0.3269); attempt 4: L vs I, L vs R}, corrected together by Holm's
procedure at family-wise level 0.05. With eight comparisons, this attempt's L against I needs p below 0.00625 if it is
the smallest of the eight, or below 0.00714 if attempt 2's 0.0043 is smaller: for example 12 gained against 1 lost
(p 0.0034), 14 against 2 (0.0042), 18 against 4 (0.0043) or 20 against 5 (0.0041) pass; 13 against 2 (0.0074) does
not. **If the gate fails, the line is abandoned** (its original attempt and three fixes have failed), the line's README
says why, and the next run of Track A starts a new mechanism that no earlier run in either repository used and that its
literature scan does not find already published (instruction 34, change C).

**Reported beside the gate (decides nothing):** the observers of `inv` the improver chose for M7L and M7R, with their
weights and held-out gains, and how many of generation 7's events had an invented step on offer and chose one; IL
against I (the lemmas with the model held fixed) and L against IL (what the model that can tell the lemmas apart adds);
L against attempts 1's, 2's and 3's L; L against H and T0; R and H against I; counts by section; how many accepted panel
proofs cite a lemma (attempt 3: 15 for L, 16 for IL), how often each lemma is used, how much of the gain comes from
proofs that cite one; units on the theorems L and I both prove; units and CPU per arm on the same machine; whether the
arms reproduce the earlier records they must.

## Compute

Two cores, about half an hour. No invention stage runs. Two workers run the arms interleaved, one process each
(`run.sh`):

* worker A: generation I, test I, generation L, test L, test T0, test IL;
* worker B: generation R, test R, generation H, test H, then a second run of test L (the replay check).

From attempt 3's measured CPU (generation 107 to 255 s, test 92 to 313 s; worker A 1,476 s) the arms take about 25
minutes of wall time. Design xi's improver tries 110 observers where design x's tries 95 (its CPU is measured and
reported; attempt 3's improver took 3.5 to 12.3 s). CPU is measured (process time) for every arm.

## What this run does not test

* **The recursion half** (lemmas made from proofs that used lemmas, over generations, against one generation given the
  chain's whole budget): the step after a pass and its replication (instruction 34, item A.5).
* A second form of the package: only after a pass and replication here.
* The sealed targets and reserves stay sealed. No section of `set.mm` past the development sections is opened.

## What is expected, said beforehand

The gate is more likely to fail than to pass. For it: in generation 7's record (620 events) the 68 proofs that cite a
lemma choose one at least 79 times, which a single observer of `inv` (for example `inv` with the shape agreement
`fit2`) can fit far better than shifts of the generic weights (attempt 3's improver added one generic observer, at a
held-out gain of 2.7 nats), so the improver is likely to choose one; the model would then try a fitting lemma first, where M7L tried it
by its generic properties, and the generic weights would move less. Against it: the lemmas' reach on the panel's sections
is unchanged (8 of 31 used in attempt 3, 7 theorems gained with the model fixed), so even a model that uses every
applicable lemma well has few theorems to gain, while the gate needs about 12 gained against 1 lost or better; and a
model that has learned to prefer lemmas on the train part, where they were made, may try them too eagerly on the
panel's sections, where they apply less often, and lose theorems by it. If the improver chooses no observer of `inv`,
M7L is attempt 3's M7L and the gate fails as attempt 3's did; that is reported as it is.

## Novelty

* **Which run it fixes and which attempt it is**: attempt 3 of this line (`rsi6/results/lemma_invention_3_20261212/`,
  gate failed); this is attempt 4 of at most 4, the last fix. **Diagnosed cause**: the model the generation hands on
  cannot tell an invented lemma from a given statement, so the generation's 79 lemma choices did not make it use lemmas
  more on the panel (15 proofs cite one against 16 with the incumbent's model) and moved its generic weights instead
  (9 panel theorems gained and 9 lost against the incumbent's model with the same lemmas).
* **Earlier approaches of the line**: attempt 1 added lemmas chosen by compression; attempt 2 kept lemmas by their
  measured use on other train theorems; attempt 3 stated each as the most general statement of its own steps. In all
  three the next model learned from the proofs that cite lemmas with design x's primitives, none of which sees
  provenance. Before the line: designs w and x and their chain (amendments 7 and 8) learn which candidates to try and add
  no statement; the proof-search studies of 2026-12-02 to 12-04 reused whole proofs.
* **Closest published work** (`LITERATURE.md`): Kaliszyk, Urban and Vyskočil (2015) retrain learned premise selectors
  after adding lemmas mined from proofs, with the lemmas absent from the dependencies, linked to the axioms, or linked to
  the theorems whose proofs they came from; their selectors see each premise by name and symbols, so a lemma is always
  told apart. DreamCoder (Ellis et al., 2021) trains its recognition model on solutions rewritten in the grown library,
  where each library routine is a distinct primitive. Here the ranker is name-free (relations between goal and
  candidate), its observers are chosen by the system from its own record, and the fix gives it one provenance feature
  rather than identities.
* **What is new here**, as far as the scan of 2026-12-13 could check: a provenance primitive (invented by the system or
  given) in a name-free premise ranker whose observers are chosen by held-out likelihood of the system's own proofs, so
  whether and how invented lemmas get weights of their own is decided by the generation's record, inside an
  expert-iteration chain whose lemmas are invented from its own kernel-accepted proofs; with the generation's search held
  identical (checked byte for byte), the evaluation isolates what the model handed on does with the lemmas, against the
  incumbent, random fragments, set.mm's own lemmas and the search with nothing learned, at equal units and measured CPU.

## Reproduce

```sh
python -m rsi6.fetch setmm
export PYTHONPATH=$PWD OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m rsi6.tests.test_invention_aware
sh rsi6/results/lemma_invention_4_20261213/run.sh            # the arms, two workers
python -m rsi6.experiments.dev_lemma_invention_4 read        # reading.json
```
