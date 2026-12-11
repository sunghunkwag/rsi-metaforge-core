# Track A, attempt 1: lemma invention in the proof form (reading, 2026-12-11)

Development. The plan (`PLAN.md`) and everything it rests on were committed with `FROZEN.sha256` (which still
verifies) in commit `ec83426`, pushed at 15:56 UTC, before any arm ran. The arms ran from 15:57 to 16:18 UTC on one
machine with two cores (`run.sh`; two workers, one process each). Raw records are in `raw/`; every number below is
in `reading.json`, written by `python -m rsi6.experiments.dev_lemma_invention read`.

## Verdict

**The gate is not passed.** The system invented 28 lemmas from its own 195 accepted proofs, both Metamath checkers
accepted every one, and the next generation used 23 of them in its proofs. But on the 504 theorems of the
development panel the chain with the lemmas proves 320 against 318 for the same chain without them (13 gained, 11
lost, exact McNemar p 0.84), and only 4 of its 13 gains come from proofs that cite a lemma. Clauses (a), (b) and (c)
fail; (d) and (e) hold. By instruction 34 the mechanism is not switched: the next run of this line diagnoses from
these records and makes one pre-registered fix (attempt 2 of at most 4).

| Clause | Needed | Found | Holds |
| --- | --- | --- | --- |
| (a) L against I | at least +5, more gained than lost, Holm p < 0.05 | +2 (13 / 11), p 0.839, Holm 0.839 | no |
| (b) L against R | more, more gained than lost, Holm p < 0.05 | +8 (14 / 6), p 0.115, Holm 0.231 | no |
| (c) gain from the lemmas | at least half of L's gains over I cite a lemma | 4 of 13 | no |
| (d) CPU per unit, L over I | at most 1.15 | 0.86 (no matched control needed) | yes |
| (e) both checkers | every lemma and every accepted proof | 28 + 28 lemmas; 2,223 proofs, none refused | yes |

## The arms

| Arm | Generation 7: proved of 354 | units | CPU s | events | observers | Panel: proved of 504 | units | CPU s | proofs citing a lemma |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| L, invented lemmas | 193 | 3,333,181 | 254.3 | 553 | 33 | **320** | 4,199,049 | 287.7 | 21 |
| I, incumbent | 192 | 3,385,404 | 271.8 | 602 | 31 | **318** | 4,248,839 | 339.2 | 0 |
| R, random fragments | 201 | 3,217,133 | 255.3 | 623 | 30 | 312 | 4,336,482 | 327.5 | 2 |
| H, set.mm's lemmas (arm C) | 290 | 1,469,758 | 105.3 | 889 | 35 | 326 | 3,873,165 | 282.0 | 0 |
| T0, nothing learned | | | | | | 71 | 9,017,028 | 100.9 | 0 |

Every arm spent 20,000 units a theorem on the panel and 20,000 a theorem in generation 7. CPU per unit on the panel:
L 0.069 ms, I 0.080, R 0.076, H 0.073, T0 0.011. The chain's own committed test of M6 on the same panel proves 318
(I against it: 4 gained, 4 lost).

By section (auxiliary axiom schemes, 379 / uniqueness, 125): L 255 / 65, I 256 / 62, R 251 / 61, H 264 / 62, T0 59 / 12.

Reported, deciding nothing: L against H, -6 (5 / 11, p 0.21); H against I, +8 (10 / 2, p 0.039 before any
correction; not in the family); R against I, -6 (5 / 11, p 0.21); L and I against T0, +249 and +247 (matched in
units only: a unit with a model costs about seven times one with nothing learned).

## How the lemmas were used

* **In generation 7** (train part): 47 accepted proofs cite a lemma, 23 of the 28 lemmas are used, but 44 of those 47
  theorems are also proved by the same generation without lemmas, and 35 of the 53 citations are on a theorem the
  lemma was made from. The lemmas let the search re-prove what it already proved; its reach moved by one theorem
  (193 against 192: four gained, three lost).
* **On the panel**: 21 of L's 320 proofs cite a lemma, 10 of the 28 lemmas are used, one of them (`ilem13`,
  `( ps <-> ph ) => ( A. x ph <-> A. x ps )`) in 7 proofs, the others in 1 to 3. Of the 21 theorems, 17 are also
  proved by I. A lemma sometimes makes a proof far cheaper (`ax6e` in 5 units against 2,156; `hbe1a` 22 against 3,533;
  `19.31` 56 against 2,702) and sometimes dearer (`19.36` 6,174 against 1,437; `19.17` 8,407 against 4,111).
* **Gains and losses**: of L's 13 gains over I, 4 cite a lemma (`alrot4`, `19.32`, `equsex`, `exmoeu`); the other 9
  are found without one, by a model made from a different record. All 11 losses are theorems where L ran out of its
  20,000 units; I had proved them with 3,190 to 19,983. On the theorems both prove, L uses fewer units on 132 and
  more on 136 (median 160 against 155).
* **The random fragments** (R) were cited in 25 train proofs and 2 panel proofs.

## What the records say about why it failed

1. **Non-reuse on new theorems.** Recurring subproofs of the train part are rarely the shortest way into a theorem
   of the panel: 21 of 320 proofs, and most of them for theorems the incumbent already proves.
2. **The lemmas did not extend the generation's reach.** Chosen by how much they compress proofs already found
   (retrospective compression), they mostly re-proved their own source theorems; the next model saw almost no
   proof it could not have seen without them. Arm H shows what a larger reach does: with every human statement of
   the train part in its library, generation 7 proved 290 of 354 and its model 326 of the panel (+8 on I).
3. **The model's variation is as large as the lemmas' effect.** L and I differ on 24 panel theorems, 20 of them
   without any lemma in the proof; R and H differ from I on 16 and 12. A different record of the same size moves
   that many theorems at the frontier of the budget, which hides an effect of a few theorems.

For the next run (attempt 2), by instruction 34: one fix aimed at cause 2, the one the records show most directly,
with the gate, the metric and both panels unchanged and this attempt counted in its family. The natural candidate
is to choose lemmas by whether they extend the reach on the train part (a lemma is kept only if, on train theorems
other than its sources, and above all on those the generation could not prove, it lets the search find proofs it
did not find), which uses train theorems only. The plan of attempt 2 fixes this before its runs.

## What this run shows and does not show

* It shows that the invention step works as a mechanism: from the system's own proofs, without a human proof or a
  language model, it makes 28 general statements that two independent checkers accept, places them where the
  database's order makes them usable, and the search does use them, on train theorems and on unseen ones.
* It does not show that invented lemmas help on theorems no lemma was made from: at equal units and measured CPU,
  the difference from the incumbent is within the variation of the model-making step, and the reuse is thin.
* It says nothing about the recursion half (lemmas built on lemmas over generations) and nothing about a second form;
  neither was run. Development, one run of each deterministic arm, one panel.
* The replay of arm L's test gave byte-identical rows and proofs.
