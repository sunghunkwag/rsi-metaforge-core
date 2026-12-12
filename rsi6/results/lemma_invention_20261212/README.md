# Track A, attempt 2: lemmas kept by their measured use (reading, 2026-12-12)

Development. The plan (`PLAN.md`) and its code were committed with `FROZEN.sha256` in commit `ab13da9` (pushed at
00:02 UTC), before the invention stages ran; the stages' outputs were committed with `FROZEN_INVENTION.sha256` in
commit `34f8780` (00:05 UTC), before any arm ran on the panel. Both hash lists still verify. The invention stages ran
from 00:02:31 to 00:04:43 UTC and the arms from 00:05:07 to 00:28:13 UTC on one machine with two cores (`run.sh`; two
workers, one process each; `raw/timeline.txt`). Raw records are in `raw/`; every number below is in `reading.json`,
`selection.json` or `pool.json`, written by `python -m rsi6.experiments.dev_lemma_invention_2 read | select | pool`.

## Verdict

**The gate is not passed** (attempt 2 of at most 4). The fix did what it was aimed at in the place it was measured:
of 694 candidate lemmas made from the chain's own proofs, the 16 kept were each cited, in the trial, in a proof of a
train theorem they were not made from and that the search without them did not prove or proved more expensively. But
on the 504 theorems of the development panel the chain with them proves 320 against 318 without them (8 gained, 6
lost, exact McNemar p 0.79, Holm-adjusted 1.0), only 5 of its 320 proofs cite one of them, and with the model held
fixed they add one theorem (arm IL, 319). Clauses (a) and (c) fail; (b), (d) and (e) hold. By instruction 34 the
mechanism is kept; the next run of this line diagnoses from these records and makes one more pre-registered fix
(attempt 3 of at most 4).

| Clause | Needed | Found | Holds |
| --- | --- | --- | --- |
| (a) L against I | at least +5, more gained than lost, Holm p < 0.05 (family of 4) | +2 (8 / 6), p 0.791, Holm 1.0 | no |
| (b) L against R | more, more gained than lost, Holm p < 0.05 (family of 4) | +14 (18 / 4), p 0.0043, Holm 0.0174 | yes |
| (c) gain from the lemmas | at least half of L's gains over I cite a lemma | 2 of 8 | no |
| (d) CPU per unit, L over I | at most 1.15 | 0.985 (no matched control needed) | yes |
| (e) both checkers | every lemma and every accepted proof | 694 + 16 + 16 lemmas; 2,546 proofs, none refused | yes |

The family (section 14.2) holds both attempts' comparisons: attempt 1's L against I (p 0.839) and L against R
(p 0.115), and this attempt's two; Holm's procedure adjusts this attempt's p of L against R from 0.0043 to 0.0174.

## The invention stages (train part only)

* **Pool** (`pool.json`): the 195 accepted proofs of the sixth generation have 837 fragment shapes of 2 to 4 steps;
  131 give a statement the library already has and 11 have more than 3 premises; the other 694 are candidates (651
  of them from a shape seen in one proof only), all placed inside the train part and accepted by both checkers.
* **Trial** (`raw/validation.json`): with M6 frozen and every candidate in arm H's library, one pass over the 354
  train theorems proves 293 (the same pass without candidates, attempt 1's committed arm H: 290; 8 gained, 5 lost) in
  1.34 million units (1.47 without) and 88.8 CPU s. 120 of its proofs cite a candidate, but only 23 candidates are
  cited on a theorem they were not made from.
* **Selection** (`selection.json`, `lemmas_L.json`): 16 candidates have utility (one 3, two 2, thirteen 1): 20
  theorem-credits in all, from 16 distinct train theorems. 13 of the 16 come from a shape seen in one proof only.
  They include `( ( E. x ph -> A. x ph ) <-> F/ x ph )` (the definition of `F/` turned around), `( -. ph <-> ps ) =>
  ( -. E. x ph <-> A. x ps )` and `( ps -> ph ) => ( -. ph -> A. x -. ps )` (the one with utility 3). None equals a
  panel theorem. Arm R's 16 random fragments have the same sizes (`lemmas_R.json`).

## The arms

| Arm | Generation 7: proved of 354 | units | CPU s | events | observers | proofs citing a lemma | Panel: proved of 504 | units | CPU s | proofs citing a lemma |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| L, kept lemmas | 211 | 2,983,913 | 204.0 | 655 | 30 | 44 | **320** | 4,163,149 | 273.0 | 5 |
| I, incumbent | 192 | 3,385,404 | 238.9 | 602 | 31 | 0 | **318** | 4,248,839 | 282.7 | 0 |
| R, random fragments | 193 | 3,362,595 | 231.9 | 601 | 33 | 16 | 306 | 4,409,417 | 298.7 | 2 |
| H, set.mm's lemmas (arm C) | 290 | 1,469,758 | 96.7 | 889 | 35 | 0 | 326 | 3,873,165 | 260.9 | 0 |
| T0, nothing learned | | | | | | | 71 | 9,017,028 | 85.4 | 0 |
| IL, M7I with the kept lemmas | (I's) | | | | | | 319 | 4,220,893 | 287.3 | 5 |

Every arm spent 20,000 units a theorem in generation 7 and on the panel. CPU per unit on the panel: L 0.066 ms, I
0.067, R 0.068, H 0.067, IL 0.068, T0 0.009. By section (auxiliary axiom schemes, 379 / uniqueness, 125): L 257 / 63,
I 256 / 62, R 245 / 61, H 264 / 62, IL 256 / 63, T0 59 / 12. Arms I, H and T0 reproduce attempt 1's records byte for
byte (rows and proofs), on another machine; L's test run twice gives byte-identical rows and proofs.

Reported, deciding nothing: IL against I, +1 (2 / 1, p 1.0); L against IL, +1 (6 / 5, p 1.0); L against H, -6
(3 / 9, p 0.15); R against I, -12 (4 / 16, p 0.012 before any correction); H against I, +8 (10 / 2, p 0.039 before any
correction); L against attempt 1's L, 0 (9 / 9). L and I against T0, +249 and +247 (matched in units only: a unit
with a model costs about seven times one with nothing learned).

## How the kept lemmas were used

* **In generation 7** (train part, model M6 fixed): the reach rose from 192 to 211 (20 gained, 1 lost), but only 7 of
  the 20 gains cite a lemma, and 5 of those 7 are theorems whose trial proofs selected that very lemma; 2 (`19.29r`,
  `spimw`) are new. The other 13 gains cite nothing: adding 16 statements reorders the search's candidates and moves
  theorems at the budget's edge. 44 proofs cite a lemma (49 citations; 13 on a lemma's own source theorems, 15 on the
  theorems that selected it); 15 of the 16 lemmas are used.
* **On the panel**: 5 of L's 320 proofs cite a kept lemma (4 lemmas: `jlem6` twice, `jlem13`, `jlem15`, `jlem16`), 3
  of them on theorems the incumbent also proves; 2 of L's 8 gains over I cite one (`exmoeu`, `nf5r`). With the
  incumbent's model (IL) 5 proofs cite a kept lemma, and IL gains 2 theorems (both citing one) for 1 lost. On the 312 theorems L and I
  both prove, L uses fewer units on 138 and more on 132 (2 of the 138 cite a lemma).
* **The random fragments** (R) were cited in 16 train proofs and 2 panel proofs, and cost the panel 12 theorems
  against the incumbent: through the model their generation made, not through their use.

## What the records say about why it failed

1. **The selection selects, but on too little.** Even with every candidate in the library, the search cited only 23
   of 694 on a theorem they were not made from; 16 earned a utility, mostly from a single theorem. What they help is
   mostly what selected them (5 of their 7 cited gains in generation 7).
2. **The kept lemmas do not reach the panel's sections.** They come from proofs of Tarski's system S2; the panel
   (auxiliary axiom schemes, uniqueness) needs other steps. 5 of 320 proofs cite one; with the model fixed they add
   one theorem.
3. **The frontier moves more than the lemmas do.** Adding 16 statements moved 20 train theorems, 13 of them without
   a citation; 16 random fragments cost 12 panel theorems; L and I differ on 14 panel theorems, and on 12 of them no lemma is
   involved (6 gains found without one, 6 losses). Any effect of a few theorems is below this variation; it is why arm IL (the model held fixed) is the
   cleanest reading of what lemmas do, and there they do +1.
4. **A larger generation did not make a better model.** Generation 7 with the lemmas reached 211 and its model proves
   320 on the panel; the incumbent's, from 192, proves 318 with the same lemmas in its library (IL 319). Arm H, whose
   generation reached 290, gives 326.

For the next run (attempt 3 of at most 4), by instruction 34: one fix aimed at a cause these records show, with the
gate, the metric and the panel unchanged and both attempts counted in the family. Cause 1 points at the candidates
themselves: 13 of the 16 kept lemmas are a single instance renamed, so they keep the instance's own subformulas and
apply where that instance did. A candidate generalized to the most general statement its steps allow (as
explanation-based generalization does), so that it applies wherever its steps would, is the natural candidate; the
plan of attempt 3 fixes this or another diagnosed cause before its runs.

## What this run shows and does not show

* It shows that choosing lemmas by their cited use on other train theorems, instead of by compressing the proofs they
  came from, changes which lemmas are kept and what they do on the train part (generation 7: 211 against 192 with the
  model fixed, against attempt 1's 193), and that this is mostly not their own doing (13 of 20 gains cite nothing).
* It does not show that invented lemmas help on theorems no lemma or model was made from: on the panel, at equal units
  and measured CPU, the difference from the incumbent is +2 (p 0.79), the lemmas are cited 5 times, and with the model
  fixed they add one theorem.
* L's lead over R (+14, Holm p 0.017) is not the lemmas' doing: R falls 12 below the incumbent, and L is level with it.
* Nothing about the recursion half or a second form; neither was run. Development, one run of each deterministic arm,
  one panel.
