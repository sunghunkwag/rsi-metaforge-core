# Track A, attempt 4: the next model can tell an invented lemma from a given statement (reading, 2026-12-13)

Development. The plan (`PLAN.md`) and its code were committed with `FROZEN.sha256` in commit `c23593c` (pushed at
23:30:24 UTC on 2026-12-12) before any arm ran; the hash list still verifies. No invention stage ran: the kept lemmas and
random fragments are attempt 3's, pinned by its `FROZEN_INVENTION.sha256` and checked by the driver. The arms ran from
23:30:27 to 00:07:47 UTC on one machine with two cores (`run.sh`; two workers, one process each; `raw/timeline.txt`).
This machine was slower than attempt 3's: the same deterministic runs took about 1.45 times the CPU-seconds (generation
I 370.7 s against 254.9 s), on both arms alike. Raw records are in `raw/`; every number below is in `reading.json`,
written by `python -m rsi6.experiments.dev_lemma_invention_4 read`.

## Verdict

**The gate is not passed** (attempt 4 of at most 4, the last fix the line allows). The improver did choose an observer of
the new primitive, first of all its additions, and the chain with it proves **328 of the 504 panel theorems against the
incumbent's 318** (18 gained, 8 lost), the most any attempt of the line reached. But the exact McNemar p is 0.076
(Holm-adjusted 0.45 in the family of the four attempts' eight comparisons), L against the random fragments is +12 (18 /
6, p 0.023, Holm 0.16), and only 7 of the 18 gains come from proofs that cite a lemma: the same 7 theorems as attempt 3,
through the same lemmas. The other 11 gains, and all 8 losses, cite none. Clauses (a), (b) and (c) fail; (d) and (e)
hold. **By instruction 34 (change C) the line is abandoned**: its original attempt and three fixes have all failed their
gates. Why, and what the line leaves, are below.

| Clause | Needed | Found | Holds |
| --- | --- | --- | --- |
| (a) L against I | at least +5, more gained than lost, Holm p < 0.05 (family of 8) | +10 (18 / 8), p 0.0755, Holm 0.453 | no |
| (b) L against R | more, more gained than lost, Holm p < 0.05 (family of 8) | +12 (18 / 6), p 0.0227, Holm 0.159 | no |
| (c) gain from the lemmas | at least half of L's gains over I cite a lemma | 7 of 18 | no |
| (d) CPU per unit, L over I | at most 1.15 | 1.011 (no matched control needed) | yes |
| (e) both checkers | every lemma and every accepted proof | 31 + 31 lemmas; 2,576 proofs, none refused | yes |

The family (section 14.2) holds the four attempts' eight comparisons. Holm's procedure rejects only attempt 2's L against
R (p 0.0043, adjusted 0.035), which decides nothing here; this attempt's two comparisons come next (adjusted 0.159 and
0.453).

## What the model did with the primitive

* **The improver chose it first.** Starting from M6's 30 observers, design xi's improver added `hsize|inv` (held-out gain
  2.88 nats on generation 7's record), then `csize|fit3` (2.33) and `fit3|new` (2.14): M7L has 33 observers (attempt 3's
  M7L: 31). Its weights put an invented lemma ahead of a given statement when the lemma's hypotheses are larger than its
  conclusion (+0.48 against -0.55) and behind one when they are smaller (-0.36 against +0.80). For arm R the improver
  added `inv|depth` first (3.40 nats), then three generic observers (M7R: 34).
* **The search of generation 7 was attempt 3's** (rows and proofs byte-identical for L and R): 217 of 354 for L, with 80
  of its 620 events choosing an invented step and 68 proofs citing one (79 citations, 26 on a lemma's own sources).
* **On the panel the primitive changed nothing about the lemmas' use.** 15 of L's 328 proofs cite a lemma (attempt 3:
  15; IL, the incumbent's model with the same lemmas: 16), 8 lemmas are used (`klem27` in 4 proofs, `klem24` and `klem26`
  in 3), and the 7 gains through a lemma are attempt 3's 7 (`cbvex`, `cbvexv1`, `drex1`, `drex1v`, `drnf1`, `equsex`,
  `nf5r`). L against IL: 11 gained, 6 lost, **none of the 11 citing a lemma**. The +10 over the incumbent is the 7 lemma
  gains plus a different draw of the model's variation (11 uncited gains, 8 losses), which this time fell in L's favour.

## The arms

| Arm | Generation 7: proved of 354 | units | CPU s | events | observers | proofs citing a lemma | Panel: proved of 504 | units | CPU s | proofs citing a lemma |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| L, kept lemmas, design xi | 217 | 2,800,693 | 289.1 | 620 | 33 | 68 | **328** | 4,042,060 | 414.3 | 15 |
| I, incumbent | 192 | 3,385,404 | 370.7 | 602 | 31 | 0 | **318** | 4,248,839 | 430.6 | 0 |
| R, random fragments, design xi | 195 | 3,310,607 | 364.1 | 583 | 34 | 32 | 316 | 4,195,389 | 445.1 | 5 |
| H, set.mm's lemmas (arm C) | 290 | 1,469,758 | 153.7 | 889 | 35 | 0 | 326 | 3,873,165 | 414.6 | 0 |
| T0, nothing learned | | | | | | | 71 | 9,017,028 | 142.6 | 0 |
| IL, M7I with the kept lemmas | (I's) | | | | | | 323 | 4,126,301 | 505.4 | 16 |

Every arm spent 20,000 units a theorem in generation 7 and on the panel. CPU per unit on the panel: L 0.1025 ms, I
0.1013, R 0.1061, H 0.1070, IL 0.1225, T0 0.0158 (IL ran last, alone on its worker after the others had finished; its
CPU is not part of the gate). By section (auxiliary axiom schemes, 379 / uniqueness, 125): L 264 / 64, I 256 / 62, R 256 /
60, H 264 / 62, IL 262 / 61, T0 59 / 12. **Checks:** arms I, H and T0 reproduce attempt 1's records byte for byte; arms
L's and R's generation 7 and arm IL's test reproduce attempt 3's; L's test run twice gives byte-identical rows and
proofs.

Reported, deciding nothing: L against attempt 3's L, +5 (7 / 2, p 0.18); against attempt 2's, +8 (14 / 6); against
attempt 1's, +8 (19 / 11). L against H, +2 (12 / 10); H against I, +8 (10 / 2, p 0.039 before any correction); R against
I, -2 (5 / 7); IL against I, +5 (7 / 2, p 0.18), exactly attempt 3's. On the 310 theorems L and I both prove, L uses fewer
units on 159 and more on 115 (7 of the 159 cite a lemma). L and I against T0: +257 and +247 (matched in units only).

## Why the line is abandoned

Instruction 34 (change C) abandons a line when its original attempt and three fixes have all failed their gates. They
have, on one panel and one gate fixed by attempt 1:

| Attempt | What it changed | Panel, L / I | Gained / lost | p (L vs I) | Proofs citing a lemma | Gains through a lemma |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 (2026-12-11) | 28 lemmas by compression of the chain's own proofs | 320 / 318 | 13 / 11 | 0.84 | 21 | 4 of 13 |
| 2 (2026-12-12) | 16 lemmas kept by their measured use on other train theorems | 320 / 318 | 8 / 6 | 0.79 | 5 | 2 of 8 |
| 3 (2026-12-12) | each lemma stated as the most general statement of its steps | 323 / 318 | 16 / 11 | 0.44 | 15 | 7 of 16 |
| 4 (2026-12-13) | the next model can tell an invented lemma from a given statement | 328 / 318 | 18 / 8 | 0.076 | 15 | 7 of 18 |

What the four attempts show together:

1. **The invented lemmas help where they apply, and they apply to few panel theorems.** With the model held fixed they
   gain 7 panel theorems and lose 2, every gain through a cited lemma (attempts 3 and 4, the same 7 theorems in four
   families of the auxiliary axiom schemes). No change to how lemmas are chosen (compression, measured use), stated
   (most specific, most general) or weighed by the next model (a provenance primitive) moved that number past 7. The
   lemmas come from 195 short proofs (median three steps) of Tarski's system S2; most of them (23 of 31 in attempts 3
   and 4) are never used on the panel's sections, which need statements about substitution, distinctors and
   uniqueness that S2's proofs do not contain.
2. **Every other difference is the variation of the retrained model.** Whenever the library changes, the model the
   generation hands on moves 15 to 18 panel theorems (against the incumbent's model with the same lemmas: 9 / 9 in
   attempt 3, 11 / 6 in attempt 4), with or without lemmas (random fragments: -12 in attempt 2, -1 and -2 in attempts 3
   and 4). That is as large as the lemmas' effect, so a comparison of the chain with and
   without lemmas is decided by the draw, and the gate (at least half of the gains through a lemma, and p below about
   0.007 in the family) cannot be met by 7 gains.
3. **Set.mm's own lemmas of the train part do about as well** (arm H: 326, +8 over I, p 0.039 before correction): the
   limit is what statements of S2 can do for these sections, not only how the system invents them.

What the line leaves, as development readings on one panel (not results; not replicated): a domain-independent
invention step (`rsi6/learner/invention.py`, `invention_select.py`, `invention_general.py`) whose every lemma both
Metamath checkers accept; a measured, reproducible lemma effect with the model fixed (+7 / -2); and the finding that
explanation-based generalization tripled the lemmas' use on the panel (5 to 15 proofs) without moving the count.

**What the next run of Track A does**, by instruction 34: it starts a new mechanism that no earlier run in either
repository used and that its literature scan does not find already published, with its own plan, gate and panels.
These records (the panels, the arms, the chain's code) stay as they are.

## What this run shows and does not show

* It shows that design x's improver, given a primitive that tells invented lemmas from given statements, chooses an
  observer of it first (2.9 nats of held-out likelihood on generation 7's record), and that the model made with it
  still uses the lemmas on the panel exactly as the model without it did (15 proofs; the same 7 gains).
* It shows the chain with that model at 328 against the incumbent's 318 at equal units and measured CPU (1.01 per
  unit), with 11 of its 18 gains citing no lemma: not a gain attributable to the lemmas, and not significant in the
  line's family.
* It does not show that invented lemmas help the chain on theorems no lemma or model was made from; nothing about the
  recursion half or a second form, which were never reached. Development, one run of each deterministic arm, one panel.
