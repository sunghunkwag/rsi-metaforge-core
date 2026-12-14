# Track R, run 1 (2026-12-13, 22:53 UTC; 2026-12-14, 07:53 KST): phase 0, the machinery

The first scheduled run under instruction 35. Nothing was left by the previous run: the fifth run of Track A and B
(2026-12-13, 10:53 UTC) ran its arms on its own worker and launched no plan, and no registration was left without
results. So this run recorded the decision and began phase 0.

**Phase: 0 (machinery). No candidate of I was generated. No gate was used. No sealed panel was read.**

## Done

1. **The decision** (instruction 35) recorded in `rsi6/OWNER_DIRECTIVE.md`, `AGENTS.md` section 7 amended (Track R
   active; Tracks A and B on hold, records kept; process L superseded; the discipline rules), the root README updated.
2. **Sealed panels pinned** (`rsi6/improver/panels.py`, `rsi6/registry/track_r_panels.json`): S1, 369 theorems of
   "Subclasses and subsets" and "Basic operations on classes" (sha256 `ed666562...`); S2, 300 theorems of "The empty
   set" through "Power classes" (sha256 `1e0c5dee...`). The inventory shows no unused theorem in the region already
   read (`../README.md`).
3. **The modifiable surface** (`rsi6/improver/`, see its README): B0 (`14800b2871168d6c`), design x's builder as a
   version whose `GENOME` an internal edit changes, and I0 (`ca054502e2e6c79d`), the starting improver (parents by
   screened score and novelty; one-field edits of B's genome over curriculum, spending, data selection and weighting,
   observers and their abstractions, and the objective; ranking by an edit model; edits of its own genome; the brief
   for language-model proposers).
4. **The sandboxed runner** (`sandbox.py`, `run.py`): a version's source is audited before it runs; in its process,
   writes outside the run directory, reads of the registry, ledger, records, data and plans, sockets, processes and
   native libraries are refused by audit hooks; the functions that count units and decide proofs are fingerprinted and
   checked after every call into a version.
5. **The archive** (`archive.py`, `rsi6/results/track_r/archive.jsonl`): append-only and hash-chained; B0 and I0
   entered as seeds, and the null calibration's nine versions as `calibration` (never parents).
6. **The self-application link**: `I0.edit_events` turns the archive into events and a builder's `build` fits the edit
   model on them; in a synthetic archive where one kind of edit pays, B0's model ranks every edit of that kind first
   (`rsi6/tests/test_improver.py`).
7. **The gates registered** before any candidate (`rsi6/registry/track_r.json`, ledger record 9920): R1, R2, R3, their
   null calibration, the acquisition protocol (3 generations from M6 at 20,000 units a train theorem; the test at
   20,000 units with every earlier statement in the library), and the screening protocol (2 generations; every second
   theorem of the development panel; a candidate beats its parent if it proves more than m more, m from the noise of
   eight fold salts of B0, to be recorded in the ledger before the first candidate).
8. **The starting point reproduced through the new harness** (this machine, `raw/local_reproduce.json`): B0 from M6,
   generation 7 on the train part at 20,000 units: **192 of 354, 602 events, the same model state; test 318 of 504**,
   every row and every proof identical to arm I of `rsi6/results/countermodels_20261213/`, with the same units
   (3,385,404 and 4,248,839). CPU 310 and 385 seconds (another machine than that run's 252 and 317; not compared).
   All 510 proofs pass both Metamath checkers again in a fresh process (`rsi6/improver/check.py`).
9. **The path for launching and collecting runs**: `rsi6/runs/track-r-p0-calibration.json` (below), `collect.py`, and
   `meta.py` (one meta-generation: the child process that runs the improver in the sandbox, the archive records and the
   screening plan it writes; `add_lm` enters a language-model proposer's version
   with origin `lm` after the audit). `meta.py` was run only by its test, on a temporary archive and store: no
   candidate of the archive exists.

## Collected in this run

* **`reproduce` (hosted runner, AMD EPYC 9V74, one CPU: `nproc` printed 1):** identical again: generation 7 192 of
  354 with 602 events and the same model, test 318 of 504, every row and proof as arm I of the countermodel run;
  CPU 361 seconds for the generation, 4.1 for the builder and 438 for the test (`raw/runner_partial/`). A hosted job
  has one CPU, so a screening job runs its builders one after another (`run.py screen --procs` is kept for machines
  with more; the plans use one process).

## When a candidate qualifies (ledger record 9922)

Registered before any candidate (`rsi6/registry/track_r_qualification.json`): a builder qualifies for an R1
confirmation on the sealed panels only if it beats its parent and B0 at screening by more than m **and** R1's
procedure holds for it on the development panel's 504 theorems (exploration, no claim). Each sealed panel is used
once, so a screening gain that is noise must not spend one.

* **`salts-a` and `salts-b`: the starting point at screening scale and the screening noise** (`raw/track-r-p0-calibration/`,
  read by `rsi6/improver/read.py` into `calibration_reading.json`). B0 and seven fold salts of it, each 2 generations
  from M6 and then every second theorem of the development panel at 20,000 units:

  | Builder | Fold salt | Generations 7, 8 (of 354) | Screened (of 252) |
  | --- | --- | --- | --- |
  | B0 `14800b2871168d6c` | none | 192, 193 | **160** |
  | `4cfef2b6745356f7` | salt-1 | 192, 205 | 163 |
  | `542c267f7d4973da` | salt-2 | 192, 193 | 157 |
  | `4068fceb3293920f` | salt-3 | 192, 205 | 163 |
  | `9bc2793bd5772887` | salt-4 | 192, 193 | 165 |
  | `c6334bdc3a256da9` | salt-5 | 192, 193 | 156 |
  | `c6879bd94811f924` | salt-6 | 192, 193 | 159 |
  | `eaaaf2e11c544189` | salt-7 | 192, 193 | 162 |

  The 28 pairwise differences run from 0 to 9; their 95th percentile by nearest rank, **m = 8**, is recorded in the
  ledger (record 9923) before any candidate. A candidate beats its parent at screening only if it proves more than 8
  more; to beat B0 it needs at least 169 of 252. All 4,389 proofs of the eight screens pass both checkers again.
  What the numbers show beside the margin: with B0 the chain's train pass is saturated (192, then 193 in generation 8
  under six of the eight salts), and the fold assignment of the model's selection alone moves the screened count by up
  to 9 theorems and, under two salts, generation 8's train count from 193 to 205.
* **`null-salt` and `null-edit`** were still running when this run ended; the next run collects them (`null-edit` is
  void by bug 1 below and is redone).

## Bug fixes (ledger record 9921)

Two bugs of the fixed harness, each shown by a test that failed on the code before the fix (commit `02d1685`) and
passes after:

1. **A retry saw later statements.** The retry phase of a generation (`curriculum.retry_failed`) handed the search the
   whole library of the pass, theorems later than the one retried included. The kernel refuses any proof that cites a
   later assertion, so nothing unsound was counted, but such a search wasted units on candidates it may not use.
   Affected: the job `null-edit` of the plan below, launched before the fix (its F retries failed theorems); **that
   reading is void and is redone** with the fixed harness in the next plan.
2. **An arm inherited another arm's record.** In R1's procedure an arm's first generation was handed the record of the
   arm run before it; a curriculum that reads the record would have used it. Affected: no reading (every curriculum
   run so far ignores the record).

## Launched (collected by the next run)

Plan `track-r-p0-calibration` on branch `rsi6/run-track-r-p0-calibration`, five jobs:

| Job | What |
| --- | --- |
| `reproduce` | the starting point at full scale on a hosted runner (the check of item 8 again, with that machine's CPU) |
| `salts-a`, `salts-b` | B0 and seven fold salts of it under the screening protocol: the starting point at screening scale and the noise from which m is fixed |
| `null-salt` | R1's procedure on the development panel's 504 theorems: F = B0 under another fold salt, against B0 and QF |
| `null-edit` | the same with F = B0 plus one random internal edit drawn by I0's operators without ranking (seed 20261214: `curriculum.retry_failed` 0 to 5,000); **void by bug 1**, to be redone |

## Next (run 2)

Collect `null-salt` and read R1's null calibration on it (R1 is void if it passes). Phase 0's screening is calibrated
(m = 8), so run 2 launches one plan with the first meta-generation (`meta.py propose` with I0, twelve candidates, five
jobs) and the redo of `null-edit` with the fixed harness (one job). Before R1 is first used: the confirmation's test on
a sealed panel as a parameter of `gates.r1` that leaves its development path unchanged. Before R2 is first used: R2's
null calibration (I0 against itself under another meta-seed, and against a random edit of its own genome).

## Literature

`LITERATURE.md`: the Darwin Gödel Machine and STOP for orientation, and two papers new since the previous runs,
"Waiting for Gödel" (evolved editors did not consistently beat their initial versions: the second half is the hard
part) and Recursa (the improver is never modified).
