# Track R, run 6 (2026-12-16, 19:53 KST; 10:53 UTC): R1's null calibration read; meta-generation 1 screened; the path R2 needs built; R2's null calibration and meta-generation 2 launched

**Phase on `main`: 0, finished for R1 and still open for R2.** R1's null calibration is read: R1 fails on both nulls and
no comparison is void, so the gate can fail and is not void; R1 may now be used. Meta-generation 1 of main's line is
screened: **0 of 13 candidates beat their parent by more than m = 8** (0 of 12 internal edits, 0 of 1 language-model
edit; best gain +5). The harness had no path by which an improver edits itself, so R2 could not be used at all; this
run built it (fixed machinery, with tests), registered R2's null calibration and launched it together with
meta-generation 2 (72 proposals of I0 and of one self-edited I0, 67 builders to screen). No gate decided anything, no
sealed panel was read, no designer intervention was made, no bug was fixed.

## 1. Collected: plan `track-r-main-mg1` (workflow run 49675739338)

All six jobs succeeded (queued 2026-12-15 23:38 UTC, last job done 2026-12-16 01:37 UTC). The 15 outputs (two R1 nulls,
13 screens) are under [`raw/track-r-main-mg1/`](raw/track-r-main-mg1/) with the run's record (`run.json`); one file
over 1 MB is stored gzip-compressed. **Both Metamath checkers accept every proof of every output: 12,575 proofs, none
refused by the kernel's checker or by the independent checker** ([`check_mg1.txt`](check_mg1.txt), in a process that
loads no version). A check of the check ([`check_of_check_mg1.txt`](check_of_check_mg1.txt)): the longest test proof of
one output is accepted as found and refused by both checkers with its last step dropped or its steps reversed.

## 2. R1's null calibration (reading)

R1's procedure as fixed in run 5 (ledger record 2 of main's chain), on the development panel's 504 theorems (no sealed
panel spent), three generations from M6, the arms interleaved in one job. Reading:
[`reading_mg1.json`](reading_mg1.json) by [`read_mg1.py`](read_mg1.py).

| Null | F | B0 | QF | F against B0 (compared runs) | F against QF (compared runs) | R1 |
| --- | --- | --- | --- | --- | --- | --- |
| (i) F = B0 under another fold salt (`50218011910df255`) | 316 (1,677 CPU s) | 314 (1,649) | 314 (1,859) | as run (B0 within 10%): +6 / -4, McNemar p = 0.754, Holm 1.0 | as run: +7 / -5, p = 0.774, Holm 1.0 | **fails** |
| (ii) F = B0 with one random internal edit, seed 20261214 (`0bfd117f069a763c`: `curriculum.retry_failed` 5,000) | 314 (1,767) | 314 (1,541) | 316 (1,955) | B0 raised once (1.1 times its units: 1,754 CPU s, 315 proved): +0 / -1, p = 1.0, Holm 1.0 | as run (F within 10% of QF): +5 / -7, p = 0.774, Holm 1.0 | **fails** |

No comparison is void. **The gate can fail, and it is not void** (it would be void if (i) held; registration
`gates.null_calibration.R1`). R1's null calibration on main's line is done: R1 may be used, by the qualification rule
(ledger record 9922). Recorded in ledger record 4 of main's chain.

## 3. Meta-generation 1 of main's line, screened

B0's screened count (the parent of every candidate) is 160 of 252 (its eight fold salts: 156 to 165, mean 160.6).

| Candidate | Origin | Edit of B0 | Screened (of 252) | Gain | CPU s |
| --- | --- | --- | --- | --- | --- |
| `20034098b463c78f` | internal | `data.passes` 1 -> 2 | 165 | +5 | 743 |
| `230a64a3325e47c9` | internal | `curriculum.units` 20,000 -> 10,000 | 165 | +5 | 441 |
| `480a8919c0d53e79` | internal | `spending.floor` 0.5 -> 1.0 | 165 | +5 | 1,054 |
| `4db41ae536210fb6` | internal | abstraction of `new` [0, 1, 1] | 164 | +4 | 1,162 |
| `0b428d3da3f49a06` | internal | `observers.gain` 2 -> 1 | 161 | +1 | 732 |
| `250c3a8e38e1fec5` | internal | `curriculum.order` -> unproved_first | 161 | +1 | 995 |
| `a4f3f58efc25c712` | internal | `spending.floor` 0.5 -> 0.25 | 161 | +1 | 1,028 |
| `74fa6535758110e6` | language model | cumulative record; curriculum "new_first" | 161 | +1 | 720 |
| `f11608a1ec54f16a` | internal | abstraction of `fit2` | 160 | 0 | 745 |
| `3e544c599f8f541f` | internal | abstraction of `hsize` | 160 | 0 | 1,030 |
| `0496166e756db0ba` | internal | `curriculum.units` 20,000 -> 40,000 | 160 | 0 | 2,330 |
| `b5c0cf78b2deb808` | internal | `observers.gain` 2 -> 8 | 160 | 0 | 1,156 |
| `9b40dc555ea1db8e` | internal | `spending.step` 1.0 -> 0.5 | 157 | -3 | 792 |

**0 of 13 beat their parent by more than m = 8**, over all candidates and over internal edits only (0 of 12); the best
gain is +5 (three internal edits), the mean gain +1.5 (internal +1.6, the language-model candidate +1). Measured from
the mean of B0's salts instead of its one screen, the mean gain is about +0.9: nothing here is distinguishable from
fold-salt noise. CPU varies by job machine (the four screens of job `screen-0` took 441 to 745 CPU seconds, those of
`screen-2` 792 to 2,330), so CPU is compared only within a job. On main's line this is **the first consecutive
meta-generation without a candidate that beats its parent** (the stop rule needs six). Entered in the archive as
screen records 32 to 44.

## 4. Machinery built: the path R2 needs (fixed machinery; not a change of B or I)

R2 compares an improver I' made by I's own edit to itself with I. I0 has a `self_edit`, but nothing in the harness
called it, so no I' could exist; nor could two improvers propose from one archive snapshot, and R2's decision had no
code. Built this run, in the fixed machinery:

* `rsi6/improver/meta.py`: `self_edit` (an improver's own `self_edit` run in the sandboxed child; the new version, its
  source with a new `GENOME` block, stored as a version of I and archived with its edit and parent); `propose_arm` (one
  proposal of an improver from a pinned snapshot, the archive's first N records, every child returned with its parent
  in that proposal, a child proposed before or equal to a builder screened before counted with its one screen);
  `screening_plan` (each builder once, jobs balanced by a rough predicted cost that no gate reads).
* `rsi6/improver/gates.py`: `fisher_greater` (one-sided Fisher's exact test) and `r2` (R2's first part: Fisher tests
  of I' against I and against the control, Holm at a family-wise 0.05, I' above I under every meta-seed, equal numbers
  of candidates (at least 24) and meta-seeds (at least two), or void).
* `rsi6/improver/read.py`: `r2_arms` and `r2_null`, the code that will read R2's null calibration (every proposal
  against its own parent's screened count in the snapshot; an arm's meta-compute is its proposals' CPU plus one screen
  of each distinct builder it proposed; `gates.r2` for each null arm against arm I; the control as registered). It was
  written and committed while the plan ran, before any of its outputs existed, and its digest is in ledger record 8.
* Tests: `rsi6.tests.test_improver.R2Machinery` (four tests, under a second): the Fisher tail equals the
  hypergeometric one and `r2` holds only when both tests, every seed and equal arms hold; a repeated proposal from the
  same snapshot returns the same children and enters nothing new; the null reading reads each proposal against its
  own parent and calls the gate void when (i) holds; a self-edit changes only the improver's genome and passes the
  audit. Track R's 26 tests pass here (50 seconds).

This is new machinery, not a bug fix, and no earlier reading is affected. It changes no version of B or I. (The
reading code and its test were added after the local run of the test workflow in section 10; that run covers the rest.)

## 5. Registered and launched: R2's null calibration with meta-generation 2

Registered in ledger record 5 of main's chain before any of its candidates was screened, and amended in record 6 (two
details, still before any screening). Every arm proposes from the archive's first 45 records (through meta-generation
1's screens), so the builders, their screens and the incumbent are the same for every arm:

| Arm | Improver | Meta-seeds | Proposals | New builders |
| --- | --- | --- | --- | --- |
| I | I0 (`ca054502e2e6c79d`) | 20261217, 20261218 | 24 | 24 |
| null (i): I' = I0 under other meta-seeds | I0 | 20261219, 20261220 | 24 | 22 (one repeats an earlier proposal; one equals `a4f3f58efc25c712`, screened in meta-generation 1, and is counted with that screen) |
| null (ii): I' = I0 with one random edit of its own genome | I0' (`04fb338fca0d5a4e`) | 20261221, 20261222 | 24 | 21 (three repeat earlier proposals) |

I0' was drawn by I0's own `self_edit` with `random.Random(20261214)` (the seed of R1's registered random edit): it
doubles the weight of the data component among I0's operators (`ops.data` 1.0 -> 2.0). It is archived with origin
`calibration` and is never continued as an improver. The first proposal of arm I (meta-seed 20261217) was made in this
run before the registration, as an ordinary meta-generation from the same 45 records; no screen of any candidate
existed then or exists now, and `propose_arm` reproduces it exactly. Each proposal is read against its own parent.

**Decision (registered):** for (i) and for (ii) against arm I, `gates.r2`; control C is I0 given I''s measured
meta-compute (CPU-seconds of proposing and screening): I0 itself if I' spent no more, otherwise I0's further
candidates under meta-seed 20261223 from the same snapshot, screened in a later plan only if I''s test against I alone
has p <= 0.05. **R2 is void if the first part of (i) holds.** If the first part of (ii) holds, its best candidate's R1 is
run on the development panel's 504 theorems, not on a sealed panel. Both readings are reported.

**Meta-generation 2 of main's line** is the same set: the 48 proposals of I0 and the 24 of I0', all one-field edits
(the genomes of I0 and I0' make one edit per child), from seven parents the two improvers chose by screened score and
novelty, three per proposal (`20034098b463c78f`, `480a8919c0d53e79`, the language-model version `74fa6535758110e6`,
`0b428d3da3f49a06`, `230a64a3325e47c9`, `b5c0cf78b2deb808` and `250c3a8e38e1fec5`). The edit model again had **0 events** (no screened child has
beaten its parent), so every proposal is unranked exploration. Children of the language-model version are internal
edits of a parent written by a language model: a claim "over internal edits only" counts a lineage only if it has no
language-model ancestor.

**No language-model candidate this meta-generation:** R2's arms are internal proposals, and this run's time went to
building the path R2 needs.

**Plan [`track-r-main-mg2`](../../../runs/track-r-main-mg2.json)**, pushed to `rsi6/run-track-r-main-mg2` (workflow
run [49788606691](https://github.com/sunghunkwag/rsi-metaforge-core/actions/runs/49788606691), head `2752fa8`; queued at 11:43 UTC; recorded in record 7 of main's ledger chain with the plan's digest and the digests of `rsi6/improver/*.py`): the 67 builders, six jobs of 11 or 12 balanced by predicted cost (about 3.7 hours each on the
slowest hosted machine of the last plan, under the five-hour limit; a cut job still uploads the screens it finished).
Proposals and their parents: [`r2_null_proposals.json`](r2_null_proposals.json).

**A caveat on the stop rule.** It counts meta-generations, whatever their size. If no edit had any effect, a single
candidate would beat its parent by more than 8 about 1 to 2.5% of the time (1 of 70 on the other line), so a
meta-generation of 13 candidates misses with probability about 0.7 to 0.85, and one of 67 only about 0.2 to 0.4.
Meta-generation 2 is therefore unlikely to count as a miss even if no edit does anything; the filter on a lucky screen
is the qualification rule (R1's paired procedure on the development panel's 504 theorems), not the stop rule.

## 6. The archive (main's line)

113 records: the 19 shared ones; 13 versions of meta-generation 1 and their 13 screens (records 19 to 44); then 67
builders and one improver (I0') of meta-generation 2, unscreened. No screened child has beaten its parent; the incumbent (highest
screened count, earliest among equals) is `20034098b463c78f`, 165 of 252.

## 7. Gates

* R1: null calibration done (section 2); not yet used on a candidate (none qualifies).
* R2: null calibration running (section 5); not usable until it is read.
* R3: not used. No sealed panel was read.

## 8. Designer interventions and bug fixes

None. The machinery of section 4 is new fixed machinery, recorded with its digests in ledger records 5 and 6.

## 9. Literature

[`LITERATURE.md`](LITERATURE.md): nothing dated 2026-12-14 or later could be verified; three leads to check next run;
one earlier paper not recorded before (arXiv 2612.16674: candidates accepted against their parent item by item, through
a gate calibrated to measured noise).

## 10. Tests

See [`tests.json`](tests.json), written by run 5's [`run_test_steps.py`](../run05_20261216/run_test_steps.py) with this
commit's code (20.7 minutes in all). **Job `proof` (set.mm only): 25 of 25 passed**, Track R's tests among them (25
tests, the three new ones included; 60 seconds). **Job `tests`: 37 of 42 passed**, Track R's tests among them; the other
five stop on one cause, as in runs 2 to 5: the published data of the partitioning family cannot be fetched from this
machine's network, which fails the fetching step and the four steps that load every environment at import (the kernel
contract, the adapter checks, designs q and r). None of the five touches the changed code. The check of `test_kernel`
that no module of the package names an import of a model or network library was run here by hand, as that test runs
it: it passes. **Job `torch`** (outside Track R) needs PyTorch, which this machine does not have, and was skipped. The
five steps this machine cannot run are left to the hosted test run of this commit.

**The hosted test run** of `4260ef2` (this run's last code commit; workflow run 49789693304; the runs of `2752fa8` and
`78404f7` were superseded by it under the workflow's concurrency rule) **passed all three of its jobs**: the kernel,
adapter and design tests (the five steps this machine cannot run among them), the proof-form tests (Track R's 26 tests
among them) and the PyTorch job. CI passed on every commit of this run.

## 11. What this run does not show

Nothing here is a result about the hypothesis. R1 failing on two nulls shows that the gate can fail, not that any
builder passes it. No candidate on main's line has beaten its parent by more than the noise margin. R2's null
calibration has not been read, and no improver other than I0 (and the calibration version I0') exists. The second
line's records are not read and are not compared with.

## Reproduce

```sh
python -m rsi6.fetch setmm
python -m rsi6.improver.check $(find rsi6/results/track_r/run06_20261216/raw -name 'screen_*' -o -name 'null_*')
python -I rsi6/results/track_r/run06_20261216/read_mg1.py /tmp/reading_mg1.json
python -m unittest rsi6.tests.test_improver.R2Machinery
```
