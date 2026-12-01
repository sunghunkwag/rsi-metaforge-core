# Design u, a chain that remembers what its proofs used: plan, fixed before the runs (2026-12-01)

Development only, on sections already in development. Instruction 27. Learner
`rsi6/learner/design_u.py`; driver `rsi6/experiments/dev_proof_u.py`; tests
`rsi6/tests/test_design_u.py`.

## Why

Design m (`../design_m_20261201/`) let design x's chain learn from every section as it went. By its
plan the first half holds and the second half holds, and **going on did not help**: at first sight
the walking chain proved 66 of the 125 theorems of uniqueness where its own model frozen after the
first section proved 67 (5 gained, 6 lost), and 124 against 120 of the 157 at the start of set
theory (4 gained, none lost; a sign test of 0.06 where the plan asked 0.05). The chain held 291
proofs after its first section and 763 at the end, its model went from 21 observers to 32, and the
model was no better for it.

Design x's model sees relations between a goal and a candidate, and a name never enters it. It can
hold how proofs go in general; a few hundred proofs fill that. It has no place for which
statements a library's proofs lean on, and that is what a chain that walks on keeps meeting. This
plan gives it that place and nothing else.

## What was looked at before this plan was fixed

* Design m's reading and records, as above: first sight per section and per block, the frozen
  tests, the observers and proofs as the walk went.
* The driver's tests on the first 90 statements of S2 with small blocks and 3,000 units: the walk
  with design x gives design m's walk row for row; with nothing in memory and no `used` in the
  model the search gives design p's recorded rows for M3; the registered instances of design x and
  of the typed search are untouched. **No walk of design u over the development sections was run
  before this plan was committed.**

## The mechanism

Design m's walk, unchanged: first sight in blocks of 50 with 20,000 units, the model made again
after every block from every proof the chain holds, coming back at the end of a section up to
twice.

**One more candidate primitive, `used`**: in how many of the chain's own proofs so far the candidate
was a step (0, 1, 2-3, 4-7, 8-15, 16-31, 32 or more). The grammar becomes 110 observers; whether
`used` enters the model, alone or in a pair, is the improver's choice from the record, as for every
observer. An event keeps the value the search saw when the proof was found, so a proof does not
count toward its own choice. A frozen model keeps the memory it had when it was frozen. It is not a
name and carries nothing from outside: it is the chain's own experience with a statement.

## The runs

* **Chain**, **control** and the five **frozen tests** of design m's plan, with this learner. The
  control's own attempts are a search with nothing learned (60,000 units); they record the levels
  of `used` its memory gives, so that the model made from its proofs can choose `used` too.
* One run of each on GitHub-hosted runners (`rsi6/runs/dev-proof-u.json`).

### How it is read

Design m's three rules, unchanged (first sight at 20,000 units; thresholds 2%, 2% with a one-sided
sign test at 5%, 1% of a section's theorems), and one more:

* **First half**: on each later section, first sight at least ceil(2% of n) above nothing learned
  (59, 12, 36), more gained than lost.
* **Moving on helps**: on uniqueness and on the start of set theory, first sight at least ceil(2%
  of n) above this chain's own model frozen after S2 (with the memory it had then), more gained
  than lost, sign test at 5%. Both sections.
* **Second half**: on each later section, first sight at least ceil(1% of n) above the control's,
  more gained than lost.
* **The memory helps**: on each later section, first sight at least ceil(1% of n) above design m's
  (274, 66, 124), more gained than lost.
* Beside: whether and when `used` enters the model; the most used statements; design p's M3 on the
  same theorems (248, 58, 122); units.

### What is expected, said beforehand

* `used` enters the model early: in a library like this a few statements carry most proofs.
* First sight above design m's on the auxiliary schemes by a few theorems in a hundred. On the two
  small sections a gain of 2 that is not noise is hard to tell.
* Moving on: the frozen model now carries a memory of S2's proofs only, and the walking chain's
  holds the later sections' statements too, so a gain is more likely than in design m. That both
  small sections pass the sign test is again about even.
* **These sections have now been walked by design m.** A second design read on the same 661
  theorems is one more path through them. A reading that holds here is the case for a registered
  test and nothing more.

## What a reading that holds would and would not say

That on the development sections a chain with a memory of its own proofs gains from going on, where
one without did not. The registered test it would call for needs no section of `set.mm` opened: the
1178 theorems of amendments 7 and 8, walked once after amendment 8 is recorded, first sight read
against the frozen models' recorded rows. That walk would turn those theorems from test into train
part, which cannot be undone and is **the Owner's decision**. Nothing here is evidence about
artificial general intelligence or about a process without limit.
