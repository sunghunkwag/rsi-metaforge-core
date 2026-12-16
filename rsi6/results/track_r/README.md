# Track R: the recursive improver (instruction 35)

The active line from 2026-12-14 (KST). The decision, its definitions and its gates are recorded in
`rsi6/OWNER_DIRECTIVE.md`, instruction 35; the rules for agents in `AGENTS.md`, section 7.

## Where it stands

**Now (after run 6):** on main's line R1's null calibration is read (R1 fails on both nulls, none void: the gate can fail and is not void); meta-generation 1 is screened (0 of 13 beat their parent by more than m = 8); the path R2 needs is built, and R2's null calibration runs together with meta-generation 2 in plan `track-r-main-mg2` ("After run 6" below).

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
| 3 (2026-12-14, 22:53 UTC) | [`run03_20261215/`](run03_20261215/README.md) | no Owner decision recorded, so again nothing written to Track R's records; #82's meta-generation 4 collected and read independently (0 of 14 beat their parent by more than m; every proof passes both checkers); what the screening signal can resolve, from all 64 screened outputs; #82 still merges cleanly |
| 4 (2026-12-15, 10:53 UTC) | [`run04_20261215/`](run04_20261215/README.md) | still no decision, so nothing written to the archive or the ledger; #82's meta-generation 5 read independently (0 of 14 beat their parent by more than m: a third consecutive miss on that line; 16,387 proofs pass both checkers); a review of #81 and #82; bug fix of the sandbox's read boundary, failing tests first |
| 5 (2026-12-15, 22:53 UTC) | [`run05_20261216/`](run05_20261216/README.md) | first run under instruction 36: main's line begins its own archive (`archive_main.jsonl`) and ledger chain (`rsi6/ledger/track_r_main.jsonl`); run 4's sandbox fix recorded; bug fix of R1's procedure (its three defects), failing tests first; plan `track-r-main-mg1` launched: R1's null calibration redone and meta-generation 1 (12 internal candidates of I0, 1 language-model candidate) screened |
| 6 (2026-12-16, 10:53 UTC) | [`run06_20261216/`](run06_20261216/README.md) | plan `track-r-main-mg1` collected (12,575 proofs pass both checkers); R1's null calibration read: R1 fails on both nulls, none void, so R1 may be used; meta-generation 1: 0 of 13 beat their parent by more than m (best +5); the path R2 needs built (an improver's self-edit stored as a version of I, proposals from a pinned snapshot, Fisher's test and R2's first part), R2's null calibration registered and launched with meta-generation 2 (72 proposals, 67 builders) in plan `track-r-main-mg2` |

**After run 2 (2026-12-14, 16:02 UTC).** Run 1's plan is collected: both of R1's null calibrations fail R1, but
neither ran by the registered procedure (`main`'s `gates.r1` runs its arms in sequence, compares a cheaper F unmatched,
and never checks a twentieth matching step), so R1's null calibration on `main` is outstanding and no gate may be used
on `main` until those defects are fixed. A parallel line in draft pull requests #81 and #82, not merged, has repaired
them and run three meta-generations from the same snapshot; to keep the append-only records from forking, run 2
launched no meta-generation and asks the Owner how the two lines join ([`run02_20261215/README.md`](run02_20261215/README.md)).

**After run 3 (2026-12-14, 22:53 UTC).** No decision is recorded yet, so run 3 also wrote nothing to the archive,
ledger, surface or harness and launched nothing. It collected #82's meta-generation 4 (left uncollected by that line)
and read it from committed copies: **0 of 14 candidates beat their parent by more than m = 8** (0 of 12 internal edits;
best 172 of 252, +3), and both checkers accept all 13,683 proofs. Over all 64 outputs screened so far (eight salts of
B0, 56 candidates of both proposers) it describes, without a claim, why screening has found so little: gains over
parents are distributed as fold-salt noise (1 of 56 beat its parent by more than 8, where 1.0 is expected if no edit
had any effect); the one builder that did led the matched B0 by 10 on the theorems it was screened on and by 4 on the
other half of the development panel; the best lineages need 178 to 180 of 252 when everything any builder has proved is
181; and a single screen resolves gains of about 8 or more, against effects of a few theorems. On #82's line,
meta-generations 3 and 4 are two consecutive misses of the six that stop generation
([`run03_20261215/README.md`](run03_20261215/README.md)). During run 3 that line resumed: it collected meta-generation 4
(its records equal run 3's reading) and launched meta-generation 5 on a hosted runner.

**After run 4 (2026-12-15, 10:53 UTC).** Still no decision, so nothing was written to the archive or the ledger and
nothing launched. #82's meta-generation 5 (finished on its hosted runner, not collected by that line) was read from
committed copies: **0 of 14 candidates beat their parent by more than m = 8** (0 of 12 internal edits; best 172 of 252,
best gain +4), every output agrees with what its job logged when writing it, and both checkers accept all 16,387 proofs.
On #82's line meta-generations 3 to 5 are three consecutive misses of the six that stop generation. Over 70 candidates
one has beaten its parent by more than 8, where 1.25 would be expected if no edit had any effect; the mean gain over
parents is about zero in every meta-generation. A read-only review of #81 and #82 found their internal stream to be
I0's own (it replays exactly) and their records to extend `main`'s without rewriting them, and four gaps in how the
language-model stream is recorded (one proposer re-prompted after its output was seen; briefs, parents and admission
checks not recorded by I). **Bug fix (fixed machinery; failing tests first):** the sandbox let a version read the
repository's git store and the earlier outputs of its own screening job, write outside its run directory through
`os.open`, and use NumPy's file functions past the audit; all are refused now, no stored version used any of them, and
no reading changes. Its ledger record waits for the lines to join, so that the ledger does not fork
([`run04_20261215/README.md`](run04_20261215/README.md)).

**After instruction 36 (2026-12-15, about 12:30 UTC): "No merge until it succeeds."** #81 and #82 are not merged unless
their line succeeds by the gates; the scheduled runs stop waiting and continue on `main` alone: R1's three defects fixed
with failing tests first, R1's null calibration redone, then one meta-generation per run. `main`'s line writes its new
records to an archive and a ledger chain of its own (beginning with the 19 archive records both lines share, and
anchored at shared ledger record 9923), never to `archive.jsonl` or `rsi6/ledger/main.jsonl`, so that the other line
stays mergeable; the first record of that chain is the deferred bug-fix record of run 4's sandbox fix
([`rsi6/OWNER_DIRECTIVE.md`](../../OWNER_DIRECTIVE.md), instruction 36).

**After run 5 (2026-12-15, 22:53 UTC): main's line starts.** Main's records now go to
[`archive_main.jsonl`](archive_main.jsonl) (the 19 shared records, byte for byte, then main's own) and to the ledger
chain [`rsi6/ledger/track_r_main.jsonl`](../../ledger/track_r_main.jsonl), whose record 0 names shared ledger record
9923 (`bd21a5e3...`); record 1 is run 4's deferred bug-fix record of the sandbox; record 2 the bug fix of R1's
procedure made in this run with failing tests first (its arms now run interleaved generation by generation; the
cheaper arm of a comparison is raised whichever it is, F included; a match at the twentieth step is compared); record
3 the launch of plan `track-r-main-mg1`. That plan redoes R1's null calibration with the fixed procedure (F = B0 under
another fold salt; F = the registered random edit of B0) and screens meta-generation 1 of main's line: 12 internal
candidates I0 proposed from main's archive (meta-seed 20261216; its edit model had no events yet, so all are
unranked) and one language-model candidate (a cumulative training record and a curriculum that tries theorems the
record says least about first), admitted after an audit, an API check and a smoke run beside B0. No gate used; no
sealed panel read ([`run05_20261216/README.md`](run05_20261216/README.md)).

**After run 6 (2026-12-16, 10:53 UTC).** Plan `track-r-main-mg1` is collected; both checkers accept all 12,575 proofs.
**R1's null calibration:** (i) F = B0 under another fold salt: 316 against B0's 314 and QF's 314, McNemar p = 0.754 and
0.774 (Holm 1.0); (ii) F = the registered random edit: 314 against 315 (B0 raised once to match CPU) and 316, p = 1.0 and
0.774; R1 fails on both and no comparison is void, so the gate can fail and is not void, and R1 may be used.
**Meta-generation 1:** 0 of 13 candidates beat B0 (160) by more than 8 (0 of 12 internal; best 165, +5; mean gain +1.5,
about +0.9 from the mean of B0's salts): the first consecutive miss on main's line. **New machinery:** nothing in the
harness called an improver's `self_edit`, so R2 could not be used; `meta.self_edit`, `meta.propose_arm`,
`meta.screening_plan`, `gates.fisher_greater` and `gates.r2` are built with tests (`R2Machinery`). **Registered and
launched** (main's ledger records 5 and 6): R2's null calibration from the archive's first 45 records: arm I = I0 under
meta-seeds 20261217-18, null (i) = I0 under 20261219-20, null (ii) = I0' (I0's own random self-edit, `ops.data` 1.0 ->
2.0) under 20261221-22, 24 proposals each; the same 72 proposals are meta-generation 2 of main's line (67 builders to
screen, all one-field edits, unranked: the edit model still has no events), running as plan `track-r-main-mg2`
(workflow run 49788606691; record 7). No gate decided anything; no sealed panel read; no designer intervention
([`run06_20261216/README.md`](run06_20261216/README.md)).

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
