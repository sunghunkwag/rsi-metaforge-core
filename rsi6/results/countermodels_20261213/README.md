# Track A, mechanism 2, attempt 1: countermodels the system invents for its own library (reading, 2026-12-13)

Development. The plan (`PLAN.md`), its code and the invention stage's outputs (`interpretations.json`, `random.json`)
were committed with `FROZEN.sha256` in commit `7c566ce` (pushed at 12:24 UTC on 2026-12-13) before any arm ran; the hash
list verified at the start of the run. The arms ran from 12:24:34 to 12:55:31 UTC on one worker, one process, in the
order the plan fixes (`run.sh`, `raw/worker.txt`); Track B's run used the other core until 12:48. Raw records are in
`raw/`; every number below is in `reading.json`, written by `python -m rsi6.experiments.dev_countermodels read`.

## Verdict

**The gate is not passed** (attempt 1 of at most 4 of the line). With the filter the chain proves **320 of the 504 panel
theorems against the incumbent's 318**: 2 gained (`nfeud2`, `qexmid`), **none lost**, exact McNemar p 0.5 (Holm 1.0 in
the family of two). Clauses (a) and (b) fail; (c), (d) and (e) hold. The filter is sound and dominant, and small: on the
318 theorems both arms prove, the proofs are the same, proof for proof, and the filtered search uses fewer units on 192
of them and more on none (1.9% fewer units in all); but only two theorems move. By instruction 34 (change C) the
mechanism is kept, and the next run of the line diagnoses these records and makes one fix (attempt 2 of at most 4).

| Clause | Needed | Found | Holds |
| --- | --- | --- | --- |
| (a) S against I | at least +5, more gained than lost, Holm p < 0.05 (family of 2) | +2 (2 / 0), p 0.5, Holm 1.0 | no |
| (b) IS against I | more gained than lost, Holm p < 0.05 | +2 (2 / 0), p 0.5, Holm 1.0 | no |
| (c) gains with a dropped goal | at least half of S's gains over I | 2 of 2 (629 and 847 goals dropped) | yes |
| (d) CPU per unit, S over I | at most 1.15 | 0.980 (no matched control needed) | yes |
| (e) both checkers | every accepted proof | 1,418 proofs (all arms and both generations), none refused | yes |

## The arms

| Arm | Generation 7: proved of 354 | units | CPU s | goals dropped | Panel: proved of 504 | units | CPU s | ms per unit | goals dropped (theorems) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| S, the chain with the filter | 192 | 3,361,940 | 256.0 | 130,232 | **320** | 4,167,382 | 304.3 | 0.0730 | 111,770 (389) |
| I, incumbent | 192 | 3,385,404 | 251.6 | 0 | **318** | 4,248,839 | 316.6 | 0.0745 | 0 |
| IS, the filter with M7I | (I's) | | | | 320 | 4,167,382 | 300.0 | 0.0720 | 111,770 (389) |
| R, random interpretations | (I's) | | | | 5 | 661,581 | 18.5 | 0.0279 | 287,014 |
| T0, nothing learned | | | | | 71 | 9,017,028 | 87.6 | 0.0097 | 0 |

Every arm spent 20,000 units a theorem in generation 7 and on the panel. By section (auxiliary axiom schemes, 379 /
uniqueness, 125): S 257 / 63, I 256 / 62. `qexmid` (`E. x ( ph -> A. x ph )`) is in the auxiliary axiom schemes and
`nfeud2` (`( ph -> F/ x E! y ps )`) in uniqueness; the incumbent exhausts its 20,000 units on both, the filtered search
proves them after 17,763 and 14,087.

**Checks.** Arms I and T0 reproduce attempt 4's records (rows and proofs), and generation 7 of arm I reproduces attempt
4's rows and its model; arm S's test run twice gives byte-identical rows and proofs.

## What the filter did

* **The interpretations.** The search for tables found eight interpretations of 22 constructors in which all 2,001
  statements of the pool and the train part are valid (1,081 tables tried, 0.04 CPU-seconds). In all of them the
  connectives have their classical truth tables, `A.`, `E.` and `[ y / x ]` leave a formula's value unchanged, and `F/`
  is always true: the semantics of a world with one individual, which is all an interpretation with one value for
  individuals can be once the library's quantifier axioms must hold. They differ only in the table of `e.`. During the
  test none was dropped: they were checked 20,048 times against the 2,508 statements that joined the library, and each
  was extended by the definitions of the two constructors new to the panel's sections (`E*` by `df-mo`, `E!` by `df-eu`).
* **On the train part it changed nothing that the chain learns from.** Generation 7 with the filter dropped 130,232 goals,
  used 0.7% fewer units and proved the same 192 theorems with the same proofs; the model it hands on is therefore the
  incumbent's model, observer for observer and weight for weight. S and IS are the same arm on the panel (identical rows
  and proofs).
* **On the panel it is used in most searches and decides two.** The filter dropped at least one goal in the search of 389
  of the 504 theorems (283 of 379 in the auxiliary axiom schemes, 106 of 125 in uniqueness), 111,770 goals in all; the
  units it saved are 1.9% of the incumbent's. The goals it refutes are false under the one-individual reading
  (propositionally false once quantifiers are read as doing nothing), and they sit where the search has few bits left,
  so dropping them saves little; the goals that make the panel's theorems hard are true in that reading.
* **The random control shows what an unchecked semantics does.** Eight interpretations with random tables, never checked
  against the library, refute nearly every goal (287,014 dropped) and leave 5 panel theorems: soundness, which the
  invented interpretations have by construction, is what keeps the filter from discarding provable goals.

## Diagnosis, for the next run of this line (attempt 2 of at most 4)

1. **The interpretations cannot see quantifiers.** With one value for individuals, the library's own axioms (`A. x ph ->
   ph`, generalization, `ph -> A. x ph` with its distinct-variable condition dropped) force `A.` to leave every value
   unchanged, `=` to be true and `F/` to be true. The panel's sections are about exactly these (non-freeness,
   substitution, existence and uniqueness), so the goals that are false because of how quantifiers work are true in every
   interpretation the system can now find.
2. **What it can refute is cheap.** The refuted goals are propositionally false subgoals deep in a proof, where the
   cost-bounded search already gives up quickly: 111,770 goals dropped saved 1.9% of the units.

The cause a fix would aim at is 1: interpretations in which a formula's value can depend on the individuals, which
needs more than one value for individuals and the theorem's distinct-variable conditions used rather than dropped, so
that the library no longer forces every quantifier to be the identity. The gate, the metric and the panel stay.

## What this run shows and does not show

* It shows that a system given only the statements of its library, and nothing about what its symbols mean, finds
  interpretations in which the whole library is valid (here, classical logic over one individual), keeps them valid as
  the library grows, and that the search they filter never loses a theorem, finds the same proofs with fewer units, and
  proves two panel theorems the incumbent does not, at equal units and 0.98 of its CPU per unit.
* It does not show a gain the gate accepts, any effect through the chain's learning (the generation's proofs, and so the
  model, are unchanged), the recursion half, or a second form. Development, one run of each deterministic arm, one
  panel; the replication panel stays untouched.
