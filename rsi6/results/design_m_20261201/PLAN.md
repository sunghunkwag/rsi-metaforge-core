# Design m, a train part that moves on: plan, fixed before the runs (2026-12-01)

Development only, on sections already in development. Instruction 27 (`rsi6/OWNER_DIRECTIVE.md`)
asks for the next upgrade. The chain of amendment 7 learns from one train part, 354 theorems of
predicate calculus, and is frozen everywhere else. Its further generations are being run unchanged
(`../generations_20261201/PLAN.md`). This plan asks a different question with the same search, the
same model and the same improver: what a chain does when it **learns from what it meets as it
goes**, so that what it knows when it meets a theorem was made from everything before that theorem.
Driver `rsi6/experiments/dev_proof_m.py`; tests `rsi6/tests/test_design_m.py`.

## What was looked at before this plan was fixed

* **Where proofs come from in the records** (design p, amendment 7). Of the 124 train theorems the
  third generation proved, 88 were found within 100 units of the attempt, 106 within 1,000, 121
  within 20,000. On the 504 development theorems M3 proves 306 with 20,000 units and 333 with
  100,000: five times the units, 27 more. One more generation of the chain gave 42, then 29. On the
  1178 registered theorems: 37 more for five times the units, 83 and 37 for a generation. Units
  buy little; a better model buys more. And every proof of every generation came from a first
  attempt: the bank's retries (half to two thirds of a generation's units) proved nothing.
* **Where the frozen models stand** (20,000 units; nothing learned, M1, M2, M3): on the auxiliary
  axiom schemes (379) 59, 189, 226, 248; on uniqueness (125) 12, 46, 51, 58; on the start of set
  theory (157) 36, 117, 122, 122. On the registered theorems M3 proves 83% of the alternative
  axiom systems and 56% of set theory. The room is where the chain never learned.
* **A probe that failed, kept** (`scripts/probe_cycles.py`, its output beside it): on the train
  part, attempts of 1,000 units with the model made again after every pass. Proved after each
  pass: 22, 30, 34, 35, 36, 37, 38, 38, then 47 after one pass at 2,000 units, 52, 53, 58, for 4.1
  million units. The 22 cheap proofs gave 24 events: they are one-step proofs, and a model made
  from them does not reach the deeper ones. Short cycles on a fixed train part do not compound.
  That idea is dropped; what the deeper proofs teach is kept by giving every attempt 20,000 units.
* The driver's tests: walks over the first 90 statements of S2 with small blocks and 3,000 units;
  and 18 theorems of the development test attempted with M3, which reproduce the recorded rows of
  M3's test (the same library, the same search). **No walk over the development sections was run
  before this plan was committed.**

## The mechanism

Design x's typed search, its model (a conditional logit over observers chosen from a grammar of
95), its improver (`design_x.make`), all unchanged. A chain holds every proof it has found and the
model made from them.

* **Sections in the database's order**: Tarski's system S2 (354 theorems), the auxiliary axiom
  schemes (379), uniqueness and unique existence (125), the start of set theory (157). The kept
  sections between them are not attempted and are in no library, as in design p's tests.
* **First sight.** A section is taken in blocks of 50 theorems. Every theorem of a block gets one
  attempt of 20,000 units with the model frozen; its library is every earlier statement (arm C).
  **What is proved at first sight is the measurement**: when a theorem is first met, no model has
  learned from it or from anything after it.
* **Learning.** After a block the model is made again from every proof the chain holds (the
  improver starts from nothing each time: the record is cumulative, so the form is chosen from
  all of it).
* **Coming back.** At the end of a section its theorems not yet proved get one more attempt with
  the model as it then is, and the model is made again; a second time if the first proved
  something.
* It starts with nothing learned.

## The runs

* **Chain**: the walk above.
* **Control**: the same walk for a search that never uses what it learned. A block's theorems get
  one attempt with nothing learned and 60,000 units (what the chain may spend on a theorem), and
  a model is made from those proofs. Before that, the model made from its earlier proofs is tested
  on the block, frozen, with 20,000 units: the control's first sight. Its models differ from the
  chain's only in which search found the proofs they were made from.
* **Frozen tests after the chain**, to separate what moving on adds: the chain's model as it was
  after S2, on uniqueness and on the start of set theory, at 20,000 units; its model after the
  auxiliary schemes, on the start of set theory, at 20,000; and at 100,000 units the model before
  uniqueness on uniqueness and the model before set theory on set theory.
* One run of each on GitHub-hosted runners (`rsi6/runs/dev-proof-m.json`), four workers: an
  attempt depends on nothing another attempt of its pass does, and the tests check that workers
  and a cut walk change no row.

### How it is read

First sight at 20,000 units; n is the section's number of theorems; "gained" and "lost" are
theorems one proves and the other does not.

* **Validity.** Every proof accepted by the checker alone.
* **First half** (what is learned helps on what was never met): on each of the three later
  sections the chain's first sight is at least ceil(2% of n) above nothing learned (59, 12, 36 in
  the records), with more gained than lost.
* **Moving on helps**: on uniqueness and on the start of set theory, the chain's first sight is at
  least ceil(2% of n) above the same chain's model frozen after S2, with more gained than lost and
  a one-sided sign test of gained against lost at 5%. Both sections.
* **Second half** (a search that uses its model makes a better next model): on each of the three
  later sections the chain's first sight is at least ceil(1% of n) above the control's first
  sight, with more gained than lost.
* Reported beside, not as rules: the chain against design p's M3 on the same theorems (248, 58,
  122 at 20,000; 265, 68, 125 at 100,000), which spent 106 million units on S2 alone; first sight
  block by block; units; what coming back adds; observers and events as the record grows.

### What is expected, said beforehand

* The first half: yes, as everywhere so far.
* On the auxiliary schemes the chain meets the first block with a model made in one pass over S2
  at 20,000 units with every earlier statement as library. Whether that is as good as design p's
  third generation (248) is not known; the later blocks have learned from the earlier ones.
* Moving on: a gain on uniqueness is likely (M3 proves 58 of 125 there and has seen nothing like
  it); on the start of set theory M3 already proves 122 of 157 and a gain that passes the sign
  test is less likely. That both pass is about even.
* The second half: about even. The control's search goes three times deeper with nothing learned,
  and in design p a model made that way was 10% to 20% below the chain's.
* The sections are small (125 and 157). A reading here can only say whether the walk is worth a
  registered run.

## What a reading that holds would and would not say

That on four development sections a chain that keeps learning does better at first sight than the
same chain stopped early, and than a chain whose search ignores its model. It would be the case for
a registered walk over sections of `set.mm` not yet read, with first sight as the registered
measurement and the frozen M3 and the search with nothing learned beside it: every section opened
would be a test first and a train part after. **Opening them is the Owner's decision**; a draft
would follow. It would not be a registered result, and nothing in it is evidence about artificial
general intelligence or about a process without limit.
