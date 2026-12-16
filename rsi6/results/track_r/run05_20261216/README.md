# Track R, run 5 (2026-12-16, 07:53 KST; 2026-12-15, 22:53 UTC): main's line starts; R1's procedure fixed; R1's null calibration and meta-generation 1 launched

**Phase on `main`: 0 is finished except for R1's null calibration, which is running; meta-generation 1 of main's line
is running beside it (exploration). No gate was used. No sealed panel was read. No designer intervention was made. Two
bug fixes of the fixed machinery are recorded: run 4's fix of the sandbox (deferred there) and this run's fix of R1's
procedure, with failing tests first.** This is the first run under instruction 36 ("No merge until it succeeds",
`rsi6/OWNER_DIRECTIVE.md`): the scheduled runs continue Track R on `main` alone and no longer read the outputs of the
second line (draft pull requests #81 and #82).

## 1. Main's line keeps records of its own (instruction 36)

* **Archive:** [`rsi6/results/track_r/archive_main.jsonl`](../archive_main.jsonl). Its first 19 lines are the 19
  records both lines share, copied byte for byte from `rsi6/results/track_r/archive.jsonl` (so its hash chain is
  theirs: head `37170aad...`, sha256 of the 19 lines `9721d4d5...`); main's line appends after them. `archive.PATH` now
  names this file, so `meta.propose`, `meta.add_lm` and `read.score` write it by default.
* **Ledger chain:** [`rsi6/ledger/track_r_main.jsonl`](../../../ledger/track_r_main.jsonl), the ledger's format
  (`rsi6/kernel/ledger.py`). Record 0 names the shared ledger record it is anchored at: `rsi6/ledger/main.jsonl`,
  record 9923, hash `bd21a5e3b1b7aad9b4f8a01c4250f5b452fb42037bdd558d81c148eaede1b675` (the screening margin m = 8).
  Records 1 and 2 are the two bug fixes below; record 3 records the launch of this run's plan.
* **The shared files are not appended to:** `archive.jsonl` keeps its 19 records and `main.jsonl` its 9,924; a new
  test checks both, the byte-for-byte prefix and the anchor (`rsi6.tests.test_improver.MainLine`).
* Main's plans are named `track-r-main-...` so that they never collide with the second line's `track-r-mg<n>`.

## 2. Bug fix: R1's procedure (fixed machinery), with failing tests first

Run 2 confirmed three departures of `main`'s R1 procedure (`rsi6/improver/gates.py`) from its registration
(`rsi6/registry/track_r.json`, `gates.R1.compute`). Instruction 36 orders them fixed on `main` with failing tests
first. This run wrote its own fix (the second line's repair was not read).

**Tests first.** Four tests in a new class `R1Procedure` of `rsi6/tests/test_improver.py` (already registered in the
test workflow) run R1's procedure with stubs for the harness's passes, builds and tests, in which each arm's CPU is a
function of its builder and of the scale of its units:

| Test | Defect | On `3f92027` | After the fix |
| --- | --- | --- | --- |
| `test_a_the_arms_run_interleaved_generation_by_generation` | (a) the arms ran one after another | fails | passes |
| `test_b_when_f_is_the_cheaper_arm_f_s_units_are_raised` | (b) when F was the cheaper arm, the opponent was compared as run | fails | passes |
| `test_c_a_match_at_the_twentieth_step_is_compared_not_void` | (c) the run at the twentieth step was never checked against the band | fails | passes |
| `test_d_a_comparison_that_never_lands_in_the_band_is_void` | (guard of the void rule, which the old code had) | errors (no `compared` field in the old record) | passes |

The outputs are [`tests_before_fix.txt`](tests_before_fix.txt) (3 failures, 1 error, with the old `gates.py`) and
[`tests_after_fix.txt`](tests_after_fix.txt) (4 passed).

**The fix.** The three arms (F, B0 and QF) are objects that advance one pass at a time: pass 1 of every arm, then pass
2 of every arm that has one, and so on, then every arm's test. For each comparison (F against B0, F against QF), when
the cheaper arm's CPU lies within 10% of the other arm's, the two are compared as run; otherwise the cheaper arm,
whichever it is (F included), is run again with its units (per attempt, allowance and test) raised by 1.1 a step, and
the first run within 10% of the other arm's CPU is compared; a step that overshoots the band, or twenty steps without
landing, make the comparison void. The controls one reading needs are interleaved with each other, generation by
generation. The record now shows, for each comparison, which arm was raised, every step tried, how the control ended
and the scale, CPU and count of both compared runs. The band is measured against the arm that is not raised, as
`rsi6/RESEARCH_PLAN.md` section 14, rule 3 says ("within +-10% of the other arm's"); when the opponent is the cheaper
arm this is F's CPU, as before.

**A run on the real harness** (not a reading; only that the fixed procedure runs end to end): F = the registered null
edit (`0bfd117f`) against B0, both at 400 units a theorem, two generations, a 24-theorem slice of the development panel.
The arms ran interleaved (F 36.6, B0 30.0, QF 29.4 CPU seconds); both opponents were outside the band and were raised
together; B0 landed at its second step (1.21 times its units, 34.0 CPU seconds), QF went on alone (its CPU fell from
32.5 to 31.3 between steps 1 and 2 at these tiny budgets) and landed at its third (2.662 times the base units, 34.2);
the record was written (265 seconds in all). See [`r1_smoke.py`](r1_smoke.py) and its output
[`r1_smoke.txt`](r1_smoke.txt).

**What it affects.** R1's two null calibrations of plan `track-r-p0-calibration` (workflow run 49178056959), already
void as calibrations by run 2's reading; both are redone with the fixed procedure in this run's plan. No gate had been
used on `main`. Ledger record 2 of main's chain records the fix, its tests and the digest of the fixed `gates.py`.

## 3. Bug fix recorded: run 4's fix of the sandbox's read boundary

Run 4 fixed the sandbox (a version could read the repository's git store and the outputs of builders screened before
it in the same job, write outside its run directory through `os.open`, and pass the audit with NumPy's file functions),
with failing tests first, and deferred its ledger record so that the shared ledger would not fork. Instruction 36 makes
it the first record of main's chain after the anchor: record 1, with the digest of `sandbox.py` (unchanged since
`eb01662`). No reading was affected.

## 4. Launched: plan `track-r-main-mg1` (R1's null calibration and meta-generation 1)

[`rsi6/runs/track-r-main-mg1.json`](../../../runs/track-r-main-mg1.json), pushed to `rsi6/run-track-r-main-mg1`
(workflow run [49675739338](https://github.com/sunghunkwag/rsi-metaforge-core/actions/runs/49675739338), head `a79e764`; queued at 23:38 UTC; recorded in record 3 of main's ledger chain with the plan's digest, every candidate, the meta-seed and the digests of `rsi6/improver/*.py`). Six jobs; CPU is compared only within a job:

| Job | What |
| --- | --- |
| `null-salt` | R1's procedure on the development panel's 504 theorems: F = B0 under another fold salt (`50218011910df255`) against B0 and QF, three generations from M6 |
| `null-edit` | the same with F = B0 with one random internal edit drawn by I0's operators without ranking, seed 20261214 (`0bfd117f069a763c`: `curriculum.retry_failed` 5,000) |
| `screen-0` to `screen-2` | the 12 internal candidates, four a job, by the registered screening protocol (two generations from M6 at 20,000 units a train theorem, then every second theorem of the development panel, 252, at 20,000 units) |
| `screen-lm` | the language-model candidate alone, so that a failure of its code cannot stop the screening of the others |

R1's null calibration is read in the next run. **R1 is void if its first null (F = B0 under another salt) holds.** No
candidate can reach R1 before then: by the qualification rule (ledger record 9922) a candidate must first beat its
parent and B0 by more than m at screening, which the next run reads.

## 5. Meta-generation 1 of main's line

**Proposed by I0** (`ca054502e2e6c79d`), meta-seed 20261216, from main's archive (B0 screened 160 of 252; the
calibration versions are never parents), with `python -m rsi6.improver.meta propose` in its sandboxed child. The
archive holds no screened child yet, so I0's edit model (the self-application link: B0's `build` fitted on the
archive's edit events) had **0 events**: all 12 candidates are unranked exploration. Each is one edit of B0's genome:

| Candidate | Edit |
| --- | --- |
| `20034098b463c78f` | `data.passes` 1 -> 2 |
| `3e544c599f8f541f` | `observers.abstractions` + `hsize` merged as [0, 1, 1, 2] |
| `0496166e756db0ba` | `curriculum.units` 20,000 -> 40,000 |
| `230a64a3325e47c9` | `curriculum.units` 20,000 -> 10,000 |
| `a4f3f58efc25c712` | `spending.floor` 0.5 -> 0.25 |
| `9b40dc555ea1db8e` | `spending.step` 1.0 -> 0.5 |
| `0b428d3da3f49a06` | `observers.gain` 2.0 -> 1.0 |
| `480a8919c0d53e79` | `spending.floor` 0.5 -> 1.0 |
| `b5c0cf78b2deb808` | `observers.gain` 2.0 -> 8.0 |
| `f11608a1ec54f16a` | `observers.abstractions` + `fit2` merged as [0, 1, 2, 3, 3, 4] |
| `250c3a8e38e1fec5` | `curriculum.order` database -> unproved_first |
| `4db41ae536210fb6` | `observers.abstractions` + `new` merged as [0, 1, 1] |

**One language-model candidate**, `74fa6535758110e6` (origin `lm`, parent B0). A sub-agent of this session was
prompted once with [`lm/prompt_1.md`](lm/prompt_1.md): I0's `BRIEF` verbatim, then the harness's context (the parent's
source file as the only file it might read; the archive's view; what the module must keep; that it may test its module
only on inputs it makes up, never on set.mm or a panel). It was not re-prompted after its output was seen. Its module
is [`lm/builder_1.py`](lm/builder_1.py) and its three sentences [`lm/note_1.txt`](lm/note_1.txt): the training record
becomes cumulative (every pass's proofs, one proof per theorem, the latest pass's) instead of the latest pass alone, and
a new curriculum order spends the allowance first on theorems no pass has attempted, then on those that failed least
often, last on theorems already proved. **Admission** ([`admission.py`](admission.py),
[`lm/admission_1.json`](lm/admission_1.json)): the audit finds nothing; the four functions are present; a smoke run in
the sandbox beside B0 (two generations at the allowance of 12 train theorems, then every 42nd theorem of the
development panel at 5,000 units) runs, at 0.91 times B0's CPU. The smoke run's counts are not a screening.

So meta-generation 1 has 13 candidates: 12 internal, 1 language-model. Every candidate's origin, parent, edits and diff
digest are in the archive; the meta-compute of proposing was negligible (I0's child: about 0.1 seconds).

## 6. The archive (main's line)

32 records: the 19 shared ones (B0, I0, the eight fold salts of B0 and the two null versions, which are never parents,
and the eight calibration screens), then 13 `version` records of meta-generation 1. No screen of a candidate yet.

## 7. Gates

None used. R1's null calibration is running (section 4); R2's has not been run (it needs an edit of I by I).

## 8. Literature

[`LITERATURE.md`](LITERATURE.md): nothing dated after run 4; one item not recorded before bears on R2 (Hyperagents,
arXiv 2603.19461: a meta agent's improvement@k, the gain it produces in task agents, measured apart from the task
level).

## 9. Tests

Every run step of the test workflow (`.github/workflows/rsi6-tests.yml`) was run in order on this machine with this
commit's code ([`run_test_steps.py`](run_test_steps.py), [`tests.json`](tests.json)). **Job `proof` (set.mm only): 25
of 25 passed**, Track R's tests among them (41.0 seconds; 22 tests, the five new ones included). **Job `tests`: 37 of 42
passed**, Track R's tests among them; the other five stop on one cause, as in runs 2 to 4: the published data of the
partitioning family (an arXiv e-print) cannot be fetched from this machine's network, which fails the fetching step and
the four steps that load every environment at import (the kernel contract, the adapter checks, designs q and r). None
of the five touches the changed code; the check of `test_kernel` that no module of the package imports a model or
network library was run here by hand over the tree: none does. **Job `torch`** (Track B and a study, outside Track R)
needs PyTorch, which this machine does not have; the version of `run_test_steps.py` that wrote `tests.json` ran it
anyway and took its install step for NumPy's check, so its six entries there say nothing (the script now skips such a
job). Everything is left to the hosted test run of this commit.

**A slip, caught by the hosted test run of `a8f272f`** (workflow run 49675860064): the check of `test_kernel` that no module of the package names an import of a model or network library failed on `run_test_steps.py`, whose skip of the PyTorch job (added after the local run of that check) imported PyTorch by name. It now looks the library up without importing it; the check passes here. It touched no code of Track R and none the plan runs (the plan's own tests, `rsi6.tests.test_improver`, passed on all six of its runners). The hosted test run of the fix, `5efa0e7` (workflow run 49676721343), passed all three of its jobs (the kernel, adapter and design tests, the five steps this machine cannot run among them; the proof-form tests; the PyTorch job).

## 10. What this run does not show

Nothing here is a result about the hypothesis. No candidate has been screened; the null calibration that decides
whether R1 can fail has not been read; no improver other than I0 exists on main's line. The second line's records are
not read and are not compared with.

## Reproduce

```sh
python -m rsi6.fetch setmm
git show 3f92027:rsi6/improver/gates.py > rsi6/improver/gates.py      # the old procedure
python -m unittest rsi6.tests.test_improver.R1Procedure                # 3 failures, 1 error
git checkout rsi6/improver/gates.py                                    # the fixed procedure
python -m unittest rsi6.tests.test_improver                            # every Track R test passes
PYTHONPATH=. python rsi6/results/track_r/run05_20261216/admission.py \
  rsi6/results/track_r/run05_20261216/lm/builder_1.py /tmp/admission_1.json
```
