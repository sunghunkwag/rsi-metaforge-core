# Track R: the recursive improver (instruction 35)

The active line from 2026-12-14 (KST). The decision, its definitions and its gates are recorded in
`rsi6/OWNER_DIRECTIVE.md`, instruction 35; the rules for agents in `AGENTS.md`, section 7.

## Where it stands

**Phase 0 (machinery), after run 1.** Built: the sealed panels, the modifiable surface (B0 and I0), the sandboxed
runner, the archive, the self-application link, the gates' registration (ledger record 9920), the rule for when a
candidate qualifies for a sealed panel (record 9922), the two-checker re-verification and the path for launching and
collecting runs; the starting point is reproduced exactly through the new harness, here and on a hosted runner. Two
bugs of the harness were fixed with failing tests first (record 9921). The screening protocol is calibrated: B0 screens
160 of 252 and seven other fold salts of it 156 to 165, so **m = 8** (record 9923). Still running from the plan
`track-r-p0-calibration`: R1's null calibration. No candidate has been generated, no gate used, no sealed panel read.

| Run | Folder | What |
| --- | --- | --- |
| 1 (2026-12-13, 22:53 UTC) | [`run01_20261214/`](run01_20261214/README.md) | phase 0: decision, panels, surface, sandbox, archive, registration, reproduction; screening calibrated (m = 8); R1's null calibration running |
| 2 (2026-12-14, 16:02 UTC) | [`run02_20261215/`](run02_20261215/README.md) | a second Track R line found in draft pull requests #81 and #82; nothing written to the archive, ledger, surface or harness; run 1's nulls collected (void as calibrations: `main`'s R1 procedure departs from its registration in three ways); #82's development reading recomputed |

**After run 2 (2026-12-14, 16:02 UTC).** Run 1's plan is collected: both of R1's null calibrations fail R1, but
neither ran by the registered procedure (`main`'s `gates.r1` runs its arms in sequence, compares a cheaper F unmatched,
and never checks a twentieth matching step), so R1's null calibration on `main` is outstanding and no gate may be used
on `main` until those defects are fixed. A parallel line in draft pull requests #81 and #82, not merged, has repaired
them and run three meta-generations from the same snapshot; to keep the append-only records from forking, run 2
launched no meta-generation and asks the Owner how the two lines join ([`run02_20261215/README.md`](run02_20261215/README.md)).

## Phase 0, run 1 (2026-12-13, 22:53 UTC): machinery

* **Sealed panels pinned** (`rsi6/improver/panels.py`, `rsi6/registry/track_r_panels.json`). No theorem of the
  region already read is unused: the pool (1,620 theorems; development), the kept propositional section (158),
  "Other axiomatizations related to classical predicate calculus" (45) and set theory from "Elementary properties of
  class abstractions" (975) were the registered test of amendments 7 and 8 (1,178 in all), Tarski's system S2 (354) is
  the chain's train part, the auxiliary axiom schemes and uniqueness (504) the development panel, and the start of ZF
  set theory (157) the class check of 2026-11-30. So both panels come from sections no search has read, each the next
  whole sections in order until it holds at least 300 theorems the typed search can read:
  * **S1**: "Subclasses and subsets, proper subclasses and subsets" (144) and "Basic operations on classes" (225):
    369 theorems, sha256 `ed6665620c5295c7a9f960773d57981f2054a2cf5c0d6ef6546ffce1dfb7a211`;
  * **S2**: "The empty set" (202), "The conditional operator for classes" (57), "The weak deduction theorem for set
    theory" (16) and "Power classes" (25): 300 theorems, sha256
    `1e0c5dee9edbeef20a45d173aa1b89a3325ac978ae2c2e181f03031380310369`.

  A single next section ("Subclasses and subsets", 144 theorems) is far below the "about 300" the directive names as
  enough, which is why each panel takes whole sections until it reaches 300; the reading is recorded here and in the
  registration.
