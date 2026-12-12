# Track A, attempt 3: lemmas generalized to the most general statement of their steps (plan, 2026-12-12)

Development. Written, with its code, and committed with `FROZEN.sha256` **before the invention stages run** (the pool,
the trial on the train part, the selection) and before any arm runs on the panel. The invention stages touch the train
part only; their outputs are committed with a second hash list, `FROZEN_INVENTION.sha256`, before any arm runs on the
panel. Instruction 34 (`rsi6/OWNER_DIRECTIVE.md`) asks for this line; the decision rules are `rsi6/RESEARCH_PLAN.md`,
section 14. Nothing here is written to the ledger (a development reading).

## Which attempt, and what it fixes

**Attempt 3 of at most 4** of the lemma-invention line (the original attempt and three fixes; instruction 34, change C).
It fixes **attempt 2** (`rsi6/results/lemma_invention_20261212/`), whose gate failed on 2026-12-12: on the 504
theorems of the development panel the chain with 16 lemmas kept by their measured use proved 320 against 318 without
them (8 gained, 6 lost, exact McNemar p 0.79), and 5 of its 320 proofs cited a kept lemma. Attempt 1
(`rsi6/results/lemma_invention_20261211/`, lemmas chosen by compression) failed before it (320 against 318, p 0.84).

### The diagnosis, from attempt 2's committed raw results

1. **The candidates were single instances.** Of attempt 2's 694 accepted candidates (`pool.json`), 651 came from a
   fragment shape seen in one of the 195 proofs; anti-unification of one instance (`invention.antiunify`) keeps every
   subterm that instance carried, so such a candidate is that piece of that proof with its variables renamed. 13 of the
   16 kept lemmas are of this kind (`selection.json`), for example `( ps -> ph ) => ( -. ph -> A. x -. ps )`.
2. **Candidates mostly re-proved where they came from.** In the trial (`raw/validation.json`) the 694 candidates were
   cited 166 times: 129 times in a proof of one of the candidate's own source theorems and 37 times elsewhere.
3. **The more general candidates were the ones reused.** The 43 candidates from shapes that recur (anti-unified over
   several instances, so more general than any one of them) were cited on another theorem in 3 cases of 43 (7.0%) and
   earned a utility in 3 (7.0%); the 651 single-instance candidates in 20 (3.1%) and 13 (2.0%). The numbers are small,
   but they point the same way as findings 1 and 2.
4. **On the panel the kept lemmas were not applicable.** 5 of the 320 proofs cite one; with the model held fixed (arm
   IL) they add one theorem. The panel's sections (auxiliary axiom schemes, uniqueness) do not contain the specific
   subformulas of proofs of Tarski's system S2.

**The cause this fix aims at** is 1, behind 2 to 4: a candidate is as specific as the instances it was seen in, so it
applies where those instances' subterms recur, which is mostly where it came from. The fragment's own steps allow a
far more general statement. Attempt 2's README named this cause as the leading one and the remedy below as the natural
one; this plan fixes it before any stage runs.

## The fix (one change: how a fragment becomes a lemma)

Everything else is attempt 2's (and so attempt 1's): the corpus (the 195 proofs the chain's sixth generation found and
the kernel accepted in Tarski's system S2, model M6), the fragments (2 to 4 steps), the filters (at most 3 premises,
conclusion not a premise, statement not in the library), the placement after what a lemma's proof uses (never before
S2's header, always inside the train part), both checkers, the trial, the utility, the selection (utility at least 1,
at most 32), generation 7, design x's improver, the test, the panel, the metric and the gate. The code of attempts 1
and 2 is not changed; attempt 3 adds `rsi6/learner/invention_general.py` (domain-independent) and the driver
`rsi6/experiments/dev_lemma_invention_3.py` with its reading `read_lemma_invention_3.py`, both copies of attempt 2's with
the generalization replaced.

**The generalization** (explanation-based generalization: Mitchell, Keller and Kedar-Cabelli, 1986; the procedure of
Mooney and Bennett, 1986; `LITERATURE.md`). For one fragment of a shape:

1. every step's operation (an assertion of `set.mm`) is instantiated with fresh variables, one per parameter, of the
   parameter's sort (`wff`, `setvar`, `class`), so each step is the assertion's own schema;
2. the only constraints are the fragment's wiring: wherever a step fills a premise of its parent, the step's result
   equals that premise; the equations are solved by syntactic unification with the occurs check, and variables of
   different sorts are never identified;
3. the most general unifier gives the lemma: its premises are the holes' terms, its conclusion the root's result, its
   proof the fragment's assertions with the unified parameters; variables are renamed canonically by sort, as before.
   The distinct-variable conditions the steps need are computed from the generalized parameters and declared in the
   lemma (`invention_mm.needed_dvs`, unchanged).

The statement depends on the shape alone; every instance of the shape is a substitution instance of it (checked for
every shape of the corpus by the driver, and in `rsi6/tests/test_invention_general.py`). In development on the train
part (the corpus only), 560 of the 837 fragment shapes give a statement strictly more general than attempt 2's, and
the pool has 683 candidates (attempt 2: 694).

1. **Candidates** (`pool`): one per fragment shape, its most general statement, with the filters; shapes that give the
   same statement give one candidate, whose sources are every proof any of them occurs in (as in attempt 2). Each is
   placed, written as a `set.mm` statement (label `qlemK`) and checked by both checkers in one database text
   (`pool.json`, which also records for every candidate the statement attempt 2's generalization made of its shape and
   whether this one is strictly more general).
2. **The trial** (`validate`): attempt 2's, unchanged: one pass over the 354 train theorems in database order, M6 frozen,
   one attempt a theorem at 20,000 units, the library arm H's (every earlier statement of the train part) plus every
   accepted candidate as it comes (`raw/validation.json`).
3. **Utility** (`utility`): attempt 2's, unchanged: the train theorems, other than the candidate's sources, whose trial
   proof cites the candidate and which attempt 1's committed pass without candidates (`gen_H.json`) did not prove or
   proved with more units.
4. **Selection** (`select`): attempt 2's, unchanged: utility at least 1, larger first, then fewer premises, then shape
   text; at most 32; relabelled `klemK` (`lemmas_L.json`) and checked again by both checkers in arm L's text. If none
   has utility 1, arm L has no lemmas and the gate fails; that is reported as it is.

Data hygiene: the candidates come only from the system's own accepted proofs of train theorems; the trial reads train
theorems only (their statements as arm H does, no proof of any of them and nothing of the panel); no panel theorem,
statement or proof is read by any invention stage. Whether a kept lemma's statement equals a panel theorem's is
recorded (`equals_panel_theorem`) and reported.

## Arms (every arm starts from the same M6 and spends the same units)

| Arm | Generation 7 (train part, 354 theorems) | Test (development panel) |
| --- | --- | --- |
| **L**, kept lemmas | the chain's library (pool, axioms as they come, own proofs) plus the kept lemmas as they come | M7L, test library plus the kept lemmas |
| **I**, the incumbent | the same, no lemmas (attempts 1 and 2's arm I, re-run) | M7I, test library |
| **R**, random fragments | the same with as many random fragments of the same proofs, one per kept lemma and of its size, of shapes L did not keep, **generalized the same way** (`invention_general.random_fragments`), seed 20261213 (`lemmas_R.json`, checked by both) | M7R, test library plus the fragments |
| **H**, human lemmas | arm C of design w: every earlier statement of the train part, proved or not (re-run) | M7H, test library |
| **T0**, nothing learned | (none) | no model, test library |
| **IL** (reported, decides nothing) | (arm I's) | M7I, test library plus the kept lemmas: the lemmas with the model held fixed |

* Generation 7: one attempt per theorem in database order at **20,000 units**; the model it hands on is made by design
  x's improver from its accepted proofs, starting from M6's observers (unchanged).
* Test: the **development panel**, one attempt per theorem at **20,000 units**, the library every earlier statement
  except the kept propositional section's, plus the arm's lemmas for L, R and IL (unchanged).
* The search, the improver and the selection are deterministic: one run of each arm. Arms I, H and T0 must reproduce
  attempt 1's records byte for byte; arm L's test is run twice (the replay check).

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

**Family and attempts.** This is the third protocol of the line; two came before it. By section 14.2 the family is all
three attempts' comparisons: {attempt 1: L vs I (p 0.8388), L vs R (p 0.1153); attempt 2: L vs I (p 0.7905), L vs R
(p 0.0043); attempt 3: L vs I, L vs R}, corrected together by Holm's procedure at family-wise level 0.05. With six
comparisons in the family, a comparison of this attempt that is the smallest of the six needs p below 0.0083 for its
Holm-adjusted p to fall below 0.05. A failed gate is followed by a diagnosis and the last fix the line allows (attempt
4 of at most 4), with this gate, this metric and this panel; if attempt 4 fails too, the line is abandoned and its
README says why (instruction 34, change C).

**Reported beside the gate (decides nothing):** the invention stages (candidates; how many are strictly more general
than attempt 2's statement of the same shape; the trial's proved count, units and CPU against the pass without
candidates; utility of every candidate cited on another theorem; the kept lemmas, their statements and how many are
strictly more general); IL against I (what the kept lemmas do with the model held fixed) and L against IL (what the
model made with them adds); L against H and T0; R and H against I; L against attempts 1's and 2's L; counts by section;
generation 7's proved, units, CPU, events and observers per arm; how many accepted proofs cite a lemma (panel and
generation), how often each lemma is used, how many generation-7 citations fall on a lemma's own sources, how much of
the gain comes from proofs that cite one; units on the theorems L and I both prove; units and CPU per arm on the same
machine; whether arms I, H and T0 reproduce attempt 1's records byte for byte.

## Compute

Two cores, about an hour. The invention stages run first, on one core: the pool and its check (about a minute), the
trial (one pass like arm H's generation, which took 89 CPU s with attempt 2's 694 candidates; expected 1 to 5 CPU
minutes), the selection with the random fragments and their checks (about a minute). Then two workers run the arms
interleaved, one process each (`run.sh`):

* worker A: generation I, test I, generation L, test L, test T0, test IL;
* worker B: generation R, test R, generation H, test H, then a second run of test L (the replay check: rows and proofs
  must be byte-identical).

From attempt 2's measured CPU (generation 97 to 239 s, test 85 to 299 s) the arms take about 25 minutes of wall time.
CPU is measured (process time) for every arm.

## What this run does not test

* **The recursion half** (lemmas made from proofs that used lemmas, over generations, against one generation given the
  chain's whole budget): the step after a pass and its replication (instruction 34, item A.5).
* A second form of the package: only after a pass and replication here.
* The sealed targets and reserves stay sealed. No section of `set.mm` past the development sections is opened.

## What is expected, said beforehand

The gate is more likely to fail than to pass. The generalization should make more candidates applicable, so the trial
should cite more of them on theorems they were not made from than attempt 2's 23; whether that reaches the panel is
open. Against a pass: with four earlier p-values in the family, (a) needs roughly 20 gained against 5 lost or better;
the model's own variation moves 10 to 20 panel theorems whenever the library changes (attempt 2's random fragments cost
12); and more general statements also widen the search (they unify with more goals), which the units cap. O'Rorke's
replication of the Logic Theorist (`LITERATURE.md`) found generalized lemmas worth a few theorems at a tight budget.
Arm IL reads the lemmas' effect with the model held fixed; if IL gains where L does not, the next diagnosis looks at
the model.

## Novelty

* **Which run it fixes and which attempt it is**: attempt 2 of this line (`rsi6/results/lemma_invention_20261212/`,
  gate failed); this is attempt 3 of at most 4. **Diagnosed cause**: candidates as specific as the single instances
  they came from (651 of 694; 13 of 16 kept), so that they were cited mostly on their own sources (129 of 166 trial
  citations) and almost never on the panel (5 of 320 proofs).
* **Earlier approaches of the proof form**: designs w and x and their chain (amendments 7 and 8) learn which candidates
  to try and add no statement; the proof-search studies of 2026-12-02 to 12-04 reused whole proofs (the template bank
  solved 0 of 389 later theorems; the capsule libraries gained none); attempt 1 added lemmas chosen by compression;
  attempt 2 kept lemmas by their measured use. Attempts 1 and 2 stated each lemma by anti-unifying its instances.
* **Closest published work** (`LITERATURE.md`): Rawson, Wernhard, Zombori and Bibel (2023) take most-general lemmas from
  a system's own proofs on condensed-detachment problems and learn which to keep from the measured change in proof
  effort; Wernhard and Zombori (2025) state lemmas of `set.mm`'s human proofs by their most general theorems and keep
  them by compression; explanation-based generalization itself is from 1986 (Mitchell, Keller and Kedar-Cabelli;
  Mooney and Bennett), and O'Rorke (1989) measured it on Principia's propositional theorems.
* **What is new here**, as far as the search of 2026-12-12 could check: the most general statements are made from
  fragments of the system's own kernel-accepted proofs inside an expert-iteration chain whose next model learns from
  proofs that use them; they are kept by their cited use on other training theorems under the test's own library rule;
  the generalization and the selection are written against an interface that does not mention Metamath; and the
  evaluation separates the lemmas' effect from the model's (arm IL) at equal units and measured CPU, against random
  fragments generalized the same way.

## Reproduce

```sh
python -m rsi6.fetch setmm
export PYTHONPATH=$PWD OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m rsi6.experiments.dev_lemma_invention_3 pool        # pool.json
python -m rsi6.experiments.dev_lemma_invention_3 validate    # raw/validation.json
python -m rsi6.experiments.dev_lemma_invention_3 select      # selection.json, lemmas_L.json, lemmas_R.json
sh rsi6/results/lemma_invention_3_20261212/run.sh            # the arms, two workers
python -m rsi6.experiments.dev_lemma_invention_3 read        # reading.json
```
