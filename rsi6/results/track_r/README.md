# Track R: the recursive improver (instruction 35)

The active line from 2026-12-14 (KST). The decision, its definitions and its gates are recorded in
`rsi6/OWNER_DIRECTIVE.md`, instruction 35; the rules for agents in `AGENTS.md`, section 7.

## Where it stands

**[Meta-generation 7](mg07_20261216/README.md)** tests eleven
novel internal edits and three external learning changes. One
internal draw reproduced an existing version. The proposal audit
now reports how many groups can train the edit ranker on the
original archive prefix.

**[Meta-generation 6](mg06_20261216/README.md) completed.** Two
builders tied at 173 of 252, one with internal builder ancestry and
one external proposal. They shared 171 solves. No new case was solved
across the archive. All 15 missed the parent margin, bringing the
streak to four. Ledger entries 9925 and 9926 record worker isolation
and proposer guidance.

**[Meta-generation 5](mg05_20261215/README.md) completed.** Four
internal lineages and one language-model proposal scored 172/252.
The largest gain over a parent was four. All 14 missed the required
gain of nine. This is the third consecutive miss. The union of all
solve sets grew by one case, while the best single score stayed flat.

**[Meta-generation 4](mg04_20261215/README.md) completed.** The best
of 14 edits scored 172 of 252. It gained three over its parent and
lost none. Neither it nor any other edit cleared the parent margin.
The consecutive miss count is two. One winning group is available
for training the edit ranker. All 48 costs tied across three pools.

**[Meta-generation 3](mg03_20261214/README.md) completed.** The
second-generation screening winner beat the CPU-matched baseline
329 to 315 on 504 development cases but tied the single-generation
control 329 to 329. It did not qualify for confirmation. None of the
14 new proposals gained nine over its parent. The highest score was
171 of 252 overall and 170 among internal edits.

**[Meta-generation 2](mg02_20261214/README.md) completed.** One of
twelve internal edits and neither language-model edit cleared both
margins. The internal builder scored 169 against 160 for its parent and
B0. This triggered the full development procedure. The second
builder at 169 improved on its parent by only two. The archive now
contains one eligible training event for the edit ranker.

**[Meta-generation 1](mg01_20261214/README.md) completed.** No proposal
cleared the margin. The best of twelve internal edits scored 167 of 252
against B0's 160. The two language-model proposals scored 160 and 158.
Both repaired development nulls failed as intended. No confirmation
panel has been used.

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
