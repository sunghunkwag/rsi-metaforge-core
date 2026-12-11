# Track A, attempt 1: lemma invention in the proof form (plan, 2026-12-11)

Development. Written, with its code, the invented lemmas, the random-fragment control and both panels, and committed
with `FROZEN.sha256` before any arm below is run. Instruction 34 (`rsi6/OWNER_DIRECTIVE.md`) asks for this line;
the decision rules are `rsi6/RESEARCH_PLAN.md`, section 14. Nothing here is written to the ledger (a development
reading; a registration would follow a replicated pass).

## The question

Design x's chain (amendments 7 and 8) learns which candidate to try and never adds a statement to its library. Its
gains shrank to +8, +1 and +10 after the third generation. Can the system, after a generation, invent lemmas from
its own accepted proofs, so that the next generation, learning to use them, proves more theorems it has never
seen than the same generation without them, at equal compute, and because of them?

## The mechanism

* **Corpus**: the 195 proofs the chain's sixth generation found and the kernel accepted in its train part (Tarski's
  system S2; `rsi6/results/generations_20261201/proofs_chain.json`, model M6). Nothing else: no human proof and no
  proof of any theorem of either panel is read by the invention.
* **Invention** (`rsi6/learner/invention.py`, which names no domain; the proof form's adapter is
  `rsi6/learner/invention_mm.py`): every fragment of 2 to 4 steps of every proof tree; shapes that occur in at least
  2 distinct proofs; their instances anti-unified into the most general statement they share, variables renamed
  canonically; a lemma's premises are the fragment's holes and its conclusion the fragment's root. Admissible: at
  most 3 premises, conclusion not a premise, not equal (up to names and premise order) to a statement of the pool or
  the train part. Greedy compression: next is the shape saving the most steps in proofs not already covered by the
  chosen lemmas; at most 32. The run found **28** (`lemmas_L.json`).
* **Checking**: each lemma is written as a `set.mm` statement in a scope of its own (its premises as `$e`, the
  distinct-variable conditions its steps need as `$d`, its proof in normal form) and placed after the top-level
  statement or block holding the latest assertion its proof uses (never before the S2 header), and both Metamath
  checkers (`rsi6/kernel/metamath.py`, `rsi6/experiments/independent_check.py`) accept its proof. All 28 are
  accepted by both; none equals the statement of a panel theorem.
* **The next generation learns to use them**: generation 7 goes once through the train part with M6 frozen and the
  lemmas in its library as they come (an assertion is usable only after it in the database); design x's improver
  makes M7 from this generation's accepted proofs, starting from M6's observers, as the chain did. Names never
  enter the model; it learns how candidates like the lemmas relate to goals.

## Arms (every arm starts from the same M6 and spends the same units)

| Arm | Generation 7 (train part, 354 theorems) | Test (development panel) |
| --- | --- | --- |
| **L**, invented lemmas | library: pool, axioms as they come, own proofs, the 28 lemmas as they come | M7L, test library plus the 28 lemmas |
| **I**, the incumbent | the same, no lemmas | M7I, test library |
| **R**, random fragments | the same with 28 random fragments of the same proofs, one per lemma and of its size, of shapes L did not choose, each made a lemma the same way (one instance, canonical names), seed 20261211 (`lemmas_R.json`; all accepted by both checkers) | M7R, test library plus the 28 fragments |
| **H**, human lemmas | arm C of design w: every earlier statement of the train part, proved or not, in place of the invented lemmas | M7H, test library |
| **T0**, nothing learned | (none) | no model, test library |

* Generation 7: one attempt per theorem in database order at **20,000 units** (not the chain's bank of 100,000 a
  theorem with retries: set by the hour this run has, and the same for every arm).
* Test: the **development panel**, one attempt per theorem at **20,000 units**, the library every earlier statement
  except the kept propositional section's (design p's test rule), plus the arm's lemmas for L and R.
* The search, the improver and the invention are deterministic: one run of each arm.

## Panels (fixed and hash-pinned before any arm runs)

* **Development panel** (`panel_dev.json`, sha256 `b5a5760024bcec1f07b4afb1cdb173553684dad545b14ab96f647e36942352ee`):
  the 504 theorems of the auxiliary axiom schemes (379) and uniqueness (125) that the typed search can read: design
  p's development test part. No model and no lemma was made from them; earlier designs (p, g) were tested on them,
  never trained. The size is the whole section pair, which fits the hour at 20,000 units.
* **Replication panel** (`panel_replication.json`, sha256
  `c6afe3d9a467df87a3d527ed53ac10e7721062bedef73b419923c5e5dc6cb96e`): 589 of the 1,178 theorems of amendment 7's
  registered test, drawn by `random.Random(20261211).sample`, kept in the order of the source; the other 589 are
  reserved. Disjoint from the development panel and from the train part. Not touched by this run. If this run's
  gate passes, the next run replicates on it (section 14.4) at 20,000 units and at half and double that budget. (Its
  158-theorem propositional part lies before the train part in the database, so lemmas cannot serve there; only the
  model differs on those theorems.)

## Metric and gate

Primary metric: theorems of the development panel proved (an accepted proof), arm by arm, paired by theorem.

**The gate passes only if all of these hold:**

* **(a)** L proves at least 5 more panel theorems than I (1% of 504), gains more than it loses, and the exact
  McNemar test of L against I has a Holm-adjusted p below 0.05;
* **(b)** L proves more than R, gains more than it loses, and the Holm-adjusted McNemar p of L against R is below 0.05
  (the family of (a) and (b) is corrected together by Holm's procedure);
* **(c)** at least half of the theorems L proves and I does not are proved by proofs that cite an invented lemma
  (otherwise the gain is not the lemmas' doing);
* **(d)** compute: L's CPU per unit on the test is within a factor 1.15 of I's; if not, a CPU-matched control of I is
  run as section 14.3 fixes (I's test budget raised in steps of 10% until its measured CPU lies within +-10% of L's;
  the first run inside that band is scored) and L must also prove at least 5 more than it with exact McNemar p below
  0.05; if no run lands in the band, the comparison is void;
* **(e)** validity: every lemma and every accepted proof that a count rests on is accepted by both checkers.

**Family and attempts.** This is attempt 1 of the lemma-invention line: no earlier protocol in its sequence. The
family is {L vs I, L vs R}. A failed gate is followed, by instruction 34, by a diagnosis from these raw results and
one pre-registered fix that keeps this gate, this metric and these panels and counts this attempt in its family.

**Reported beside the gate (decides nothing):** L against H, T0 and the chain's committed test of M6 on the same
panel (318 of 504 at 20,000 units, `rsi6/runs/dev-proof-g-test-M6-20000.json`); I, R and H against T0 and each
other; counts by section; generation 7's proved, units, CPU, events and observers per arm; how many accepted proofs
cite a lemma (panel and generation), how often each lemma is used, how much of the gain comes from proofs that cite
one; units and CPU per arm on the same machine.

## Compute

Two cores, about an hour. Two workers run the arms interleaved, one process each:

* worker A: generation I, test I, generation L, test L, test T0;
* worker B: generation R, test R, generation H, test H, then a second run of test L (the replay check: rows and
  proofs must be byte-identical).

From a timing probe on 60 train theorems (9.7 CPU s for 108,463 units; no panel theorem touched) and the chain's
committed test of M6 (571 CPU s on a hosted runner), a generation is expected to take 5 to 8 CPU minutes and a test
6 to 10. CPU is measured (process time) for every arm.

## What this run does not test

* **The recursion half.** Whether invention compounds (lemmas made from proofs that used lemmas; a second
  generation of invention against one generation given the chain's whole budget) needs at least two generations
  of invention. That is the step after a pass and its replication (instruction 34, item A.5), not this run.
* A second form of the package: only after a pass and replication here.
* The sealed targets and reserves stay sealed. No section of `set.mm` past the development sections is opened by this
  run (the replication panel is only listed).

## What is expected, said beforehand

The gate is more likely to fail than to pass. The corpus is small (195 proofs, median two steps), the lemmas are 28
composites of two to four steps, and the test library already holds every human statement of the train part, so the
lemmas compete with the very statements they were derived through. Library learning often fails by non-reuse
(Berlot-Attwell et al.); a gain in L that does not come from proofs citing the lemmas fails (c). If (a) fails, the
diagnosis will look first at reuse (are the lemmas tried and chosen on the panel?) and at the price a larger library
puts on every goal.

## Novelty

* **Earlier approaches of this line** (the proof form): designs w and x and their chain (amendments 7 and 8) learn
  which candidates to try from their own proofs and never add a statement; the proof-search studies of 2026-12-02 to
  12-04 reused whole proofs: the template bank rebinding complete proof programs solved 0 of 389 later theorems, and
  the capsule libraries of each proof's premises gained none; premise filters, inherited updates, specialist routing
  and a memory controller did not improve beyond the variation of small panels.
* **Closest published work** (`LITERATURE.md`): REFACTOR (arXiv 2402.17032) extracts theorems from `set.mm` proofs
  with a learned extractor trained on human proofs, in one round; DreamCoder and Peano have the same loop over
  programs and tactics; Kaliszyk and Urban feed mined lemmas to learned premise selection, once.
* **What is new here**, as far as the search of 2026-12-11 could check: the lemmas come from recurrence in the
  system's own kernel-accepted proofs (not human proofs, not a learned extractor), generalized by anti-unification,
  accepted by two independent checkers, placed where the database's order makes them usable, inside an expert-
  iteration chain whose next model learns from proofs that used them; the invention step is written against an
  interface that does not mention Metamath; and the evaluation separates reuse from gain, with a matched
  random-fragment control and a human-lemma arm at equal units and measured CPU.

## Reproduce

```sh
python -m rsi6.fetch setmm
export PYTHONPATH=$PWD OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m rsi6.experiments.dev_lemma_invention invent          # lemmas_L.json, lemmas_R.json, panel_dev.json
sh rsi6/results/lemma_invention_20261211/run.sh               # the arms, two workers
python -m rsi6.experiments.dev_lemma_invention read            # reading.json
```
