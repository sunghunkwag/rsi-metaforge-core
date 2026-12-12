# Track A, attempt 3: lemmas generalized to the most general statement of their steps (reading, 2026-12-12)

Development. The plan (`PLAN.md`) and its code were committed with `FROZEN.sha256` in commit `581faec` (pushed at
11:39:48 UTC), before the invention stages ran; the stages' outputs were committed with `FROZEN_INVENTION.sha256` in
commit `13b9549` (11:43 UTC), before any arm ran on the panel. Both hash lists still verify. The invention stages ran
from 11:39:54 to 11:41:40 UTC and the arms from 11:43:23 to 12:08:09 UTC on one machine with two cores (`run.sh`; two
workers, one process each; `raw/timeline.txt`). Raw records are in `raw/`; every number below is in `reading.json`,
`selection.json` or `pool.json`, written by `python -m rsi6.experiments.dev_lemma_invention_3 read | select | pool`.

## Verdict

**The gate is not passed** (attempt 3 of at most 4). The fix did what it was aimed at: the lemmas are more general and
are used more, on the train part and on the panel, and with the model held fixed they add theorems only through proofs
that cite them. But on the 504 theorems of the development panel the chain with them proves 323 against 318 without
them (16 gained, 11 lost, exact McNemar p 0.44, Holm-adjusted 1.0), 7 of the 16 gains cite a lemma, and the random
fragments generalized the same way prove 317. Clauses (a), (b) and (c) fail; (d) and (e) hold. By instruction 34 the
mechanism is kept; the next run of this line diagnoses from these records and makes the last fix the line allows
(attempt 4 of at most 4); if that fails too, the line is abandoned.

| Clause | Needed | Found | Holds |
| --- | --- | --- | --- |
| (a) L against I | at least +5, more gained than lost, Holm p < 0.05 (family of 6) | +5 (16 / 11), p 0.442, Holm 1.0 | no |
| (b) L against R | more, more gained than lost, Holm p < 0.05 (family of 6) | +6 (16 / 10), p 0.327, Holm 1.0 | no |
| (c) gain from the lemmas | at least half of L's gains over I cite a lemma | 7 of 16 | no |
| (d) CPU per unit, L over I | at most 1.15 | 0.955 (no matched control needed) | yes |
| (e) both checkers | every lemma and every accepted proof | 683 + 31 + 31 lemmas; 2,572 proofs, none refused | yes |

The family (section 14.2) holds the three attempts' six comparisons: attempt 1's L against I (p 0.839) and L against R
(p 0.115), attempt 2's (p 0.791 and 0.0043) and this attempt's two. Holm's procedure leaves only attempt 2's L against
R below 0.05 (adjusted 0.026); it is not a comparison of this attempt and decides nothing here.

## The invention stages (train part only)

* **Pool** (`pool.json`): the 195 accepted proofs of the sixth generation have 837 fragment shapes of 2 to 4 steps; the
  most general statement of a shape is strictly more general than attempt 2's anti-unified one for 560 of them (every
  anti-unified statement is an instance of the general one: checked for all 837). 128 give a statement the library
  already has and 11 have more than 3 premises; the other 698 give 683 distinct statements, the candidates (525 of them
  strictly more general than attempt 2's statement of the same shape), all placed inside the train part and accepted by
  both checkers.
* **Trial** (`raw/validation.json`): with M6 frozen and every candidate in arm H's library, one pass over the 354 train
  theorems proves 299 (the pass without candidates, attempt 1's arm H: 290; attempt 2's trial: 293; 12 gained, 3 lost)
  in 1.23 million units (1.47 without) and 100.7 CPU s. 138 of its proofs cite a candidate (attempt 2: 120), and 45
  candidates are cited on a theorem they were not made from (attempt 2: 23).
* **Selection** (`selection.json`, `lemmas_L.json`): 31 candidates have utility (one 5, one 3, six 2, twenty-three 1;
  attempt 2 kept 16). 22 of the 31 are strictly more general than attempt 2's statement of their shape; 28 come from a
  shape seen in one proof only. None equals a panel theorem. Arm R's 31 random fragments have the same sizes and are
  generalized the same way (`lemmas_R.json`).

## The arms

| Arm | Generation 7: proved of 354 | units | CPU s | events | observers | proofs citing a lemma | Panel: proved of 504 | units | CPU s | proofs citing a lemma |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| L, kept lemmas | 217 | 2,800,693 | 204.8 | 620 | 31 | 68 | **323** | 4,065,340 | 284.5 | 15 |
| I, incumbent | 192 | 3,385,404 | 254.9 | 602 | 31 | 0 | **318** | 4,248,839 | 311.4 | 0 |
| R, random fragments | 195 | 3,310,607 | 246.6 | 583 | 33 | 32 | 317 | 4,213,846 | 313.1 | 4 |
| H, set.mm's lemmas (arm C) | 290 | 1,469,758 | 107.1 | 889 | 35 | 0 | 326 | 3,873,165 | 285.8 | 0 |
| T0, nothing learned | | | | | | | 71 | 9,017,028 | 92.0 | 0 |
| IL, M7I with the kept lemmas | (I's) | | | | | | 323 | 4,126,301 | 303.5 | 16 |

Every arm spent 20,000 units a theorem in generation 7 and on the panel. CPU per unit on the panel: L 0.070 ms, I
0.073, R 0.074, H 0.074, IL 0.074, T0 0.010. By section (auxiliary axiom schemes, 379 / uniqueness, 125): L 261 / 62,
I 256 / 62, R 256 / 61, H 264 / 62, IL 262 / 61, T0 59 / 12. Arms I, H and T0 reproduce attempt 1's records byte for
byte (rows and proofs); L's test run twice gives byte-identical rows and proofs.

Reported, deciding nothing: **IL against I, +5 (7 / 2, p 0.18)**; L against IL, 0 (9 / 9); L against H, -3 (9 / 12,
p 0.66); R against I, -1 (7 / 8); H against I, +8 (10 / 2, p 0.039 before any correction); L against attempt 1's L, +3
(16 / 13) and against attempt 2's, +3 (10 / 7). L and I against T0, +252 and +247 (matched in units only: a unit with a
model costs about seven times one with nothing learned).

## How the kept lemmas were used

* **In generation 7** (train part, model M6 fixed): the reach rose from 192 to 217 (30 gained, 5 lost; attempt 2: 211,
  20 / 1); 12 of the 30 gains cite a lemma (attempt 2: 7 of 20), and 10 of those 12 are theorems whose trial proofs
  selected that very lemma. 68 proofs cite a lemma (79 citations, 26 of them on a lemma's own source theorems); 27 of
  the 31 lemmas are used.
* **On the panel**: 15 of L's 323 proofs cite a kept lemma (attempt 2: 5 of 320; 8 lemmas used, `klem27` in 4 proofs,
  `klem24` and `klem26` in 3), 8 of them on theorems the incumbent also proves. 7 of L's 16 gains over I cite one
  (`cbvex`, `cbvexv1`, `drex1`, `drex1v`, `drnf1`, `equsex`, `nf5r`). With the incumbent's model (arm IL) the same
  lemmas gain exactly these 7 theorems, each through a proof that cites one, and lose 2 (`eu6lem`, `sbex`): **with the
  model held fixed, every gain comes from a cited lemma**. Five of the seven are proved through lemmas that are strictly
  more general than attempt 2's statements of their shapes (`klem7`, `klem24`, `klem26`, `klem27`), for example
  `( ph -> ( -. A. x -. ps <-> -. A. y -. ch ) ) => ( ph -> ( E. x ps <-> E. y ch ) )`, which turns any equivalence of
  negated universals into one of existentials and serves `drex1` and `drex1v`.
* On the 307 theorems L and I both prove, L uses fewer units on 153 and more on 113 (7 of the 153 cite a lemma).
* **The random fragments** (R), generalized the same way, were cited in 32 train proofs and 4 panel proofs, and are level
  with the incumbent (317 against 318).

## What the records say about why it failed

1. **The lemmas now work where they apply, but they apply to few panel theorems.** With the model fixed (IL) the gain
   is +7 / -2, every gain cites a lemma, and the 7 theorems sit in four families of the auxiliary axiom schemes (change
   of bound variable, distinctors, `equsex`, `nf5r`). Eight of the 31 lemmas are used on the panel; the other 23,
   invented from proofs of Tarski's system S2, find no use there. An effect of +5 to +7 cannot reach Holm's threshold in
   a family of six (this attempt's smaller p would have to be below 0.0083: about 11 gained against 1 lost, or 13
   against 2, or better).
2. **The model the generation hands on adds variation of its own.** L and IL hold the same lemmas and differ only by the
   model (M7L, made from generation 7's proofs with lemmas, against M7I): they prove the same number, 323, but differ on
   18 theorems (9 / 9). L's 9 gains over I without a lemma and its 11 losses are this variation; it is as large as the
   lemmas' effect.
3. **More use on the train part did not become a better model.** Generation 7 with the lemmas reached 217 (M6 fixed),
   and the model made from those proofs gives 323, the same as the incumbent's model with the same lemmas.

For the next run (attempt 4 of at most 4, the last the line allows), by instruction 34: one fix aimed at a cause these
records show, with the gate, the metric and the panel unchanged and all three attempts counted in the family (eight
comparisons). Finding 1 points at the reach of the lemma set on the panel's sections (8 of 31 used, 7 theorems
helped); finding 2 at the model that the generation with lemmas hands on. The plan of attempt 4 fixes one of these, or
another diagnosed cause, before its runs.

## What this run shows and does not show

* It shows that stating each invented lemma as the most general statement of its own steps, instead of the instances it
  was seen in, changes what is kept and how it is used: twice as many candidates earn a utility (31 against 16), the
  generation's reach with the model fixed rises to 217 (attempt 2: 211; without lemmas 192), and on the panel three
  times as many proofs cite a lemma (15 against 5). With the model held fixed, the lemmas gain 7 panel theorems and lose
  2, and all 7 gains cite a lemma (p 0.18).
* It does not show that invented lemmas help the chain on theorems no lemma or model was made from: the chain's
  comparison with the incumbent is +5 (16 / 11, p 0.44) at equal units and measured CPU, below the gate, and the lemmas
  account for 7 of its 16 gains.
* Nothing about the recursion half or a second form; neither was run. Development, one run of each deterministic arm,
  one panel.
