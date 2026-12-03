# Design u, a chain that remembers what its proofs used: what the runs show (2026-12-01)

Development only. The plan is `PLAN.md`, committed before the runs. Design m's walk with one more
candidate primitive, `used`: in how many of the chain's own proofs so far a statement was a step.
Runs on GitHub-hosted runners (workflow run 46566422582); records
`rsi6/runs/dev-proof-u-chain.json`, `dev-proof-u-control.json`; reading `reading.json`
(`python -m rsi6.experiments.read_proof_u`), which gives all 2983 proofs to the kernel's checker
again. All are accepted.

## By the plan's rules

**The first half holds and the second half holds. Going on still does not help, and the memory does
not help.** Two of the four rules fail; this design is not the upgrade.

First sight at 20,000 units:

| section | theorems | nothing learned | control | design m | **design u** | design u's model frozen after S2 | design p's M3 |
|---|---|---|---|---|---|---|---|
| Tarski's system S2 | 354 | | 231 | 250 | **257** | | |
| auxiliary axiom schemes | 379 | 59 | 231 | 274 | **275** | | 248 |
| uniqueness and unique existence | 125 | 12 | 59 | 66 | **68** | 67 | 58 |
| start of set theory | 157 | 36 | 121 | 124 | **128** | 124 | 122 |

* **First half** (needed 8, 3, 4 over nothing learned): +216, +56, +92, nothing lost. Holds.
* **Moving on helps** (needed 3 and 4 over the chain's own model frozen after S2, sign test at 5%):
  on uniqueness +1 (4 gained, 3 lost); on the start of set theory +4 (5 gained, 1 lost, sign test
  0.11). **Fails on both**, as in design m.
* **Second half** (needed 4, 2, 2 over the control): +44 (54 gained, 10 lost), +9 (16 gained, 7
  lost), +7 (10 gained, 3 lost). Holds, and here each of the three differences also passes a sign
  test at 5%.
* **The memory helps** (needed 4, 2, 2 over design m): +1 (11 gained, 10 lost), +2 (6 gained, 4
  lost), +4 (5 gained, 1 lost). **Fails** on the largest section; the two small ones pass by what
  the rule asks and no more.

## Beside the rules

* **The memory was used, and it changed little.** `used` entered the model at the first chance:
  five of the 25 observers of the model after S2 hold it (`fit3|used`, `age|used`, `used|depth`,
  `hyps|used`, `csize|used`), nine of the 37 at the end; the control's model chose it too. The
  chain's memory came to hold 704 statements, led by `bitri` and `syl` (59 proofs each), `ax-mp`
  (53), `nfv` (39), `albii` and `ax-gen` (37). The search then proves about the same theorems:
  against design m it gains 22 and loses 15 over the three later sections.
* With 100,000 units the frozen models prove 81 of 125 on uniqueness (design m 77, M3 68) and 130
  of 157 at the start of set theory (design m 129, M3 125).
* Units: 15.5 million for the walk (design m 17.4 million; the control 57.3 million). The chain
  holds 795 proofs at the end (design m 763).
* The walk took 113 minutes on a hosted runner, 83 of them in the improver, which starts from
  nothing after every block over a grammar of 110 observers. The kernel refused 19,001 proofs the
  typed search found before it accepted one.

## What it says

* Two things a walking chain could plausibly have lacked have now been given to it, one at a
  time: later sections to learn from (design m) and a memory of which statements its proofs lean
  on (design u). Neither moves what it proves at first sight by more than a few theorems in a
  hundred, and in neither does the chain that went on beat itself stopped after the first section.
* What is left unproved is therefore not short of examples or of knowing the library's
  workhorses. The chain's own proofs average three and a half steps of the search. Five times the
  units buy 15 more of the 282 theorems of the two last sections (27 more of 504 for design p's
  M3). What the search cannot reach are longer proofs, and a model that makes each step a little
  cheaper does not bring them in.
* The second half keeps showing, here more clearly than in design m: a search that uses its model
  makes a better next model than one that does not, for a quarter of the units.

## What is not claimed

Development; the third design read on the same later sections (661 theorems; five frozen models,
then design m); two of the sections are small; one run; matched in units, not CPU. Nothing is
registered and no section was opened. The registered walk the plan would have called for is **not**
called for: the rule it rested on failed. Nothing here is evidence about artificial general
intelligence.

## What a next attempt would have to change

Not the data and not this kind of memory. The candidates that the records point at are in the
search itself: what it does with a proof too long to find in one attempt (lemmas of its own that
shorten later proofs; subgoals closed in failed attempts, which are proofs too and are thrown
away today), and how a step is priced when the model can see one step ahead. Each is a different
mechanism and needs its own plan.
