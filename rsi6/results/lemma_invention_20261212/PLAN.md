# Track A, attempt 2: lemmas kept by their measured use (plan, 2026-12-12)

Development. Written, with its code, and committed with `FROZEN.sha256` **before the invention stages run** (the
pool, the trial on the train part, the selection) and before any arm runs on the panel. The invention stages touch
the train part only; their outputs are committed with a second hash list, `FROZEN_INVENTION.sha256`, before any arm
runs on the panel. Instruction 34 (`rsi6/OWNER_DIRECTIVE.md`) asks for this line; the decision rules are
`rsi6/RESEARCH_PLAN.md`, section 14. Nothing here is written to the ledger (a development reading).

## Which attempt, and what it fixes

**Attempt 2 of at most 4** of the lemma-invention line (the original attempt and three fixes; instruction 34, change C).
It fixes **attempt 1** (`rsi6/results/lemma_invention_20261211/`), whose gate failed on 2026-12-11: on the 504
theorems of the development panel the chain with 28 invented lemmas proved 320 against 318 without them (13 gained,
11 lost, exact McNemar p 0.84), 312 with random fragments, and 4 of its 13 gains cited a lemma.

### The diagnosis, from attempt 1's committed raw results

1. **With the model held fixed, the lemmas extended almost nothing.** Arms L and I of generation 7 both search with M6
   frozen and differ only by the 28 lemmas in the library: 193 against 192 of 354 train theorems (4 gained, 3 lost;
   `raw/gen_L.json`, `raw/gen_I.json`). Of the 53 citations of a lemma in generation 7, 35 were on a theorem the lemma
   was made from; 18 were on other theorems, by 9 of the 28 lemmas, and 2 on a theorem outside the sixth generation's
   corpus.
2. **The selection could not choose.** The rule kept shapes that recur in at least two of the 195 proofs, ranked by
   the steps they would have saved there. Only 36 shapes recurred; 7 equal statements already in the library and one
   fell below the fresh-support floor, so the rule took all 28 that were left (`lemmas_L.json`, `stats`). Nothing in
   it measured whether a lemma helps the search on a theorem it was not made from.
3. **What moves the frontier is not what is cited.** Arm R's 28 random fragments moved generation 7 to 201 (10 gained,
   1 lost) while being cited in only 1 of those 10 proofs: adding statements reorders the search's candidates and
   moves theorems at the budget's edge whether or not they are used. On the panel L and I differ on 24 theorems, 20
   of them without a lemma in the proof. A count of theorems proved is therefore not evidence that a lemma helped;
   a proof that cites it is.
4. **On the panel the lemmas were used where they were not needed.** 21 of L's 320 proofs cite a lemma, 17 of them
   on theorems the incumbent also proves; 10 of the 28 lemmas are used, one of them (`ilem13`) in 7 proofs.

**The cause this fix aims at** is 2, behind 1 and 4: lemmas were chosen by retrospective compression of proofs the
search had already found, so they shortcut what was already easy, mostly for the theorems they came from. This is
the utility problem of learned macro-operators (Minton, 1988; `LITERATURE.md`): what compresses past solutions need
not pay on new problems. The classical remedy is to measure each candidate's use on problems other than those it was
made from, and keep only those that pay.

## The fix (one change: how lemmas are chosen)

Everything else is attempt 1's: the corpus (the 195 proofs the chain's sixth generation found and the kernel accepted
in Tarski's system S2, model M6), the fragments (2 to 4 steps), their generalization (anti-unification of all
instances of a shape), the filters (at most 3 premises, conclusion not a premise, statement not in the library), the
placement after what a lemma's proof uses (never before S2's header, always inside the train part), both checkers,
generation 7, design x's improver, the test, the panel, the metric and the gate. The code of attempt 1 is not
changed; attempt 2 adds `rsi6/learner/invention_select.py` (domain-independent, like `invention.py`) and the driver
`rsi6/experiments/dev_lemma_invention_2.py` with its reading `read_lemma_invention_2.py`.

1. **Candidates** (`pool`). One per fragment shape of the 195 proofs, recurring or not, its instances generalized as
   in attempt 1, with attempt 1's filters; shapes that give the same statement give one candidate, whose sources are
   every proof any of them occurs in. Each is placed and written as a `set.mm` statement (label `plemK`) and checked by
   both checkers in one database text holding all of them (`pool.json`). Recurrence is no longer required: the
   selection below measures use instead of counting it.
2. **The trial** (`validate`): one pass over the 354 train theorems in database order, M6 frozen, one attempt a theorem
   at 20,000 units, the library being every earlier statement of the train part, proved or not, plus every accepted
   candidate as it comes in the database (`raw/validation.json`). The library is arm H's, which is the test's own rule
   (every earlier statement), so a candidate is judged where it will be used: beside the human statements it must
   improve on.
3. **Utility** (`utility`): the number of train theorems, other than the candidate's sources, whose proof in the trial
   cites the candidate and which the same pass without candidates did not prove, or proved with more units. The pass
   without candidates is attempt 1's committed generation of arm H (`rsi6/results/lemma_invention_20261211/raw/gen_H.json`:
   M6, the same library, the same allowance; deterministic, and re-run in this attempt as arm H, where it must
   reproduce byte for byte). A citation is required, by finding 3.
4. **Selection** (`select`): candidates with utility at least 1, larger utility first, then fewer premises, then shape
   text; at most 32 (attempt 1's cap). They are relabelled `jlemK` (`lemmas_L.json`, with each one's utility and the
   theorems that gave it) and checked again by both checkers in arm L's text. If no candidate has utility 1, arm L has
   no lemmas and the gate fails; that is reported as it is.

Data hygiene: the candidates come only from the system's own accepted proofs of train theorems; the trial reads train
theorems only (their statements as arm H does, no proof of any of them and nothing of the panel); no panel theorem,
statement or proof is read by any invention stage. Whether a kept lemma's statement equals a panel theorem's is
recorded (`equals_panel_theorem`), as in attempt 1, and reported.

## Arms (every arm starts from the same M6 and spends the same units)

| Arm | Generation 7 (train part, 354 theorems) | Test (development panel) |
| --- | --- | --- |
| **L**, kept lemmas | the chain's library (pool, axioms as they come, own proofs) plus the kept lemmas as they come | M7L, test library plus the kept lemmas |
| **I**, the incumbent | the same, no lemmas (attempt 1's arm I, re-run) | M7I, test library |
| **R**, random fragments | the same with as many random fragments of the same proofs, one per kept lemma and of its size, of shapes L did not keep, each made a lemma the same way (one instance, canonical names), seed 20261212 (`lemmas_R.json`, checked by both) | M7R, test library plus the fragments |
| **H**, human lemmas | arm C of design w: every earlier statement of the train part, proved or not (attempt 1's arm H, re-run) | M7H, test library |
| **T0**, nothing learned | (none) | no model, test library |
| **IL** (reported, decides nothing) | (arm I's) | M7I, test library plus the kept lemmas: the lemmas with the model held fixed |

* Generation 7: one attempt per theorem in database order at **20,000 units**; the model it hands on is made by design
  x's improver from its accepted proofs, starting from M6's observers (attempt 1's `stage_gen`, unchanged).
* Test: the **development panel**, one attempt per theorem at **20,000 units**, the library every earlier statement
  except the kept propositional section's, plus the arm's lemmas for L, R and IL (attempt 1's `stage_test`).
* The search, the improver and the selection are deterministic: one run of each arm.

**Panel** (unchanged): attempt 1's development panel, `rsi6/results/lemma_invention_20261211/panel_dev.json`, 504
theorems of the auxiliary axiom schemes (379) and uniqueness (125), sha256
`b5a5760024bcec1f07b4afb1cdb173553684dad545b14ab96f647e36942352ee` (checked by the driver before use). The replication
panel of attempt 1 (589 of amendment 7's registered test, sha256 `c6afe3d9...6cb96e`) stays untouched: it is used only
after a pass.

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

**Family and attempts.** This is the second protocol of the line; one came before it. By section 14.2 the family is
both attempts' comparisons: {attempt 1: L vs I (p 0.8388), L vs R (p 0.1153); attempt 2: L vs I, L vs R}, corrected
together by Holm's procedure at family-wise level 0.05. With attempt 1's two p-values in the family, attempt 2's
smaller p must be below 0.0125 and its larger below 0.0167 (if both are below 0.1153) for (a) and (b) to hold. A
failed gate is followed by a diagnosis and one more fix (attempt 3 of at most 4), with this gate, this metric and
this panel.

**Reported beside the gate (decides nothing):** the invention stages (candidates, the trial's proved count, units and
CPU against the pass without candidates, utility of every candidate cited on another theorem, the kept lemmas and
their statements); IL against I (what the kept lemmas do with the model held fixed) and L against IL (what the model
made with them adds); L against H and T0; R and H against I; L against attempt 1's L; counts by section; generation
7's proved, units, CPU, events and observers per arm; how many accepted proofs cite a lemma (panel and generation),
how often each lemma is used, how many generation-7 citations fall on a lemma's own sources, how much of the gain
comes from proofs that cite one; units on the theorems L and I both prove; units and CPU per arm on the same machine;
whether arms I, H and T0 reproduce attempt 1's records byte for byte.

## Compute

Two cores, about an hour. The invention stages run first, on one core: the pool and its check (about a minute), the
trial (one pass like arm H's generation, which took 105 CPU s with no candidates; with every candidate in the library,
expected 2 to 6 CPU minutes), the selection with the random fragments and their checks (about a minute). Then two
workers run the arms interleaved, one process each (`run.sh`):

* worker A: generation I, test I, generation L, test L, test T0, test IL;
* worker B: generation R, test R, generation H, test H, then a second run of test L (the replay check: rows and proofs
  must be byte-identical).

From attempt 1's measured CPU (generation 105 to 272 s, test 101 to 339 s) the arms take about 26 minutes of wall
time. CPU is measured (process time) for every arm.

## What this run does not test

* **The recursion half** (lemmas made from proofs that used lemmas, over generations, against one generation given
  the chain's whole budget): the step after a pass and its replication (instruction 34, item A.5).
* A second form of the package: only after a pass and replication here.
* The sealed targets and reserves stay sealed. No section of `set.mm` past the development sections is opened.

## What is expected, said beforehand

The gate is more likely to fail than to pass. With attempt 1's two p-values in the family, (a) needs a split of
roughly 20 gained against 5 lost or better, and the model's own variation moved about 20 theorems in attempt 1. The
trial may find few candidates that pay beside the human statements (arm H's library already proves 290 of the 354 train
theorems), and those it finds may be specific to S2. A pass needs the kept lemmas to be cited in most of L's gains.
IL is run because it reads the lemmas' effect without the model's variation; if IL gains where L does not, the
next diagnosis looks at the model.

## Novelty

* **Which run it fixes and which attempt it is**: attempt 1 of this line (`rsi6/results/lemma_invention_20261211/`,
  gate failed); this is attempt 2 of at most 4. **Diagnosed cause**: selection by retrospective compression of the
  search's own proofs, which kept every recurring shape and measured nothing about use on other theorems (findings 1
  to 4 above).
* **Earlier approaches of the proof form**: designs w and x and their chain (amendments 7 and 8) learn which candidates
  to try and add no statement; the proof-search studies of 2026-12-02 to 12-04 reused whole proofs (the template
  bank solved 0 of 389 later theorems; the capsule libraries gained none); attempt 1 added lemmas chosen by
  compression.
* **Closest published work** (`LITERATURE.md`): keeping a macro only after testing it on the training problems it
  was not built from is old in planning (Newton, Levine, Fox and Long, ICAPS 2007; Minton's utility evaluation in
  PRODIGY, 1988; Botea et al.'s Macro-FF); in theorem proving, Rawson, Wernhard, Zombori and Bibel (2023) learn a
  lemma's utility from the drop in inference steps on the lemma's own target problem, and REFACTOR extracts theorems
  from `set.mm` proofs and filters them for validity only.
* **What is new here**, as far as the search of 2026-12-12 could check: lemmas invented from the system's own
  kernel-accepted proofs (not human proofs) are kept by their cited use on other training theorems under the test's
  own library rule, against a pass without them, inside an expert-iteration chain whose next model learns from proofs
  that use them; the selection is written against an interface that does not mention Metamath; and the evaluation
  separates the lemmas' effect from the model's (arm IL) at equal units and measured CPU, with a random-fragment
  control.

## Reproduce

```sh
python -m rsi6.fetch setmm
export PYTHONPATH=$PWD OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m rsi6.experiments.dev_lemma_invention_2 pool        # pool.json
python -m rsi6.experiments.dev_lemma_invention_2 validate    # raw/validation.json
python -m rsi6.experiments.dev_lemma_invention_2 select      # selection.json, lemmas_L.json, lemmas_R.json
sh rsi6/results/lemma_invention_20261212/run.sh              # the arms, two workers
python -m rsi6.experiments.dev_lemma_invention_2 read        # reading.json
```
