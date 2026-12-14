# `rsi6/improver/`: Track R, the recursive improver (instruction 35)

The base system is design x's proof search in `set.mm` and its **builder B**: the whole procedure that turns the
system's own record (its kernel-accepted proofs of train-part theorems, and its failures) into the next generation's
model and search. The **improver I** proposes changes to B and to itself, screens them, keeps the archive and chooses
parents. Claims are made only by the gates registered in `rsi6/registry/track_r.json`.

## The modifiable surface

| Path | What | Who may change it |
| --- | --- | --- |
| `versions/B/<hash>.py` | versions of the builder: `curriculum`, `search`, `build`, `model`, and the `GENOME` they interpret | the improver (internal edits of the genome; language-model edits of any line) |
| `versions/I/<hash>.py` | versions of the improver: `choose_parents`, `propose`, `mutate`, `edit_events`, `self_edit`, `BRIEF` and its own `GENOME` | the improver (its own edits) |
| `template_builder.py`, `template_improver.py` | the sources B0 and I0 were stored from | nobody (B0 and I0 are the versions) |

A version is named by the SHA-256 of its bytes (the file name holds the first 16 hex digits) and is never rewritten.
B0 (`14800b2871168d6c`) is design x's builder exactly: on the same events its `build` makes the same model, weight for
weight, as `rsi6/learner/design_x.py`'s `make` (`rsi6/tests/test_improver.py`), and through the harness it reproduces
generation 7 of arm I of `rsi6/results/countermodels_20261213/` and its test.

## What a builder can and cannot change

A builder decides the curriculum (which train or pool theorems a generation attempts, in what order, with what units,
whether failures are retried), the search's spending (`step`, `max_bits`, and the model's `eps` and `floor`), which
passes' records become training data and with what weights, the observers of its model (any composition of the
fourteen primitives the search computes for a goal and its candidates, up to triples, and abstractions that merge a
primitive's values) and the objective and its fitting (penalties, folds, the selection threshold). Its `model` may
compute any function of those primitives. It cannot change the search's algorithm, the primitives the search computes,
the units the meter counts, the library rule or the kernel. A language-model edit may rewrite every function of a
builder within that interface; widening the interface (for example handing the model the goal and candidate trees
themselves) would be a change of the fixed machinery, which only a registered designer intervention may make.

## The fixed machinery (read-only to every version)

| Module | What |
| --- | --- |
| `panels.py` | the sealed panels S1 and S2 (pinned in `rsi6/registry/track_r_panels.json`) and the development panels |
| `surface.py` | storing, hashing, reading and loading versions; the genome block; diffs |
| `sandbox.py` | the static audit of a version's source; the runtime hooks (no writes outside the run directory, no reads of the registry, ledger, records, data or plans, no network, processes or native libraries); the integrity guard on the functions that count units and decide proofs |
| `chain.py` | the harness: a generation on the train part under a builder's curriculum and spending; the builder's `build`; a test on a panel |
| `gates.py` | the procedure of R1 (arms interleaved in one job, CPU measured, CPU-matched controls, McNemar with Holm) |
| `archive.py` | the archive, `rsi6/results/track_r/archive.jsonl`: append-only and hash-chained, a `version` record per version and a `screen` record per screening |
| `run.py` | the runner a plan's jobs run: `reproduce`, `screen`, `null` |
| `collect.py` | collecting a plan's artifacts from GitHub's API into the records |
| `check.py` | every proof in a run's records checked again, in a process that loads no version, by both Metamath checkers |
| `meta.py` | one meta-generation (the improver run in a sandboxed child; children stored and archived; the screening plan); `add_lm` for a language-model proposer's version |
| [`paired_proposals.py`](paired_proposals.py) | run an internal self-edit and compare the two improvers on the same archive and seeds, with [replay instructions](../results/track_r/paired_proposals/README.md) |
| [`screen_audit.py`](screen_audit.py) | compare raw development screens with the B0 calibration and check all certificates |
| [`feedback.py`](feedback.py) | verify a complete screening batch, enter every result and propose the next generation from that archive |

## The self-application link

The same `build` that turns the search's accepted proofs into the next premise-ranking model also turns the archive's
(edit, measured outcome) records into the model that ranks the improver's next candidate edits: `I.edit_events` makes
one event per parent and meta-generation (its screened children's edit primitives, and which child gained most), and a
builder's `build` fits the same conditional logit on them under the edit schema `I.EDIT_SCHEMA`. A better builder is
then also a better ranker of edits; R2 tests whether that, or any other change of I, makes better next modifications.

## How a scheduled run proceeds (the working session's checklist)

1. **Collect** the plan the previous run launched: `python -m rsi6.improver.collect <run id> <run folder>/raw/<plan>`
   (the run id from `gh api repos/sunghunkwag/rsi-metaforge-core/actions/runs?branch=rsi6/run-<plan>`). Check every
   proof of the outputs with both checkers: `python -m rsi6.improver.check <files>`.
2. **Score and archive**: for every screened builder, `archive.add_screen(book, hash, plan, run_id, proved, of,
   cpu_seconds, margin=m, parent_proved=<the parent's screened count>)`. m is in the ledger (type
   `track_r_screening_margin`).
3. **One meta-generation** (after phase 0): `python -m rsi6.improver.meta propose --improver <I> --meta-generation
   <n> --seed <n> --plan track-r-mg<n>`; optionally language-model candidates, each written by a sub-agent from the
   improver's `BRIEF` and entered by `meta.add_lm`; then commit the versions, the archive and the plan, and push the
   plan to `rsi6/run-track-r-mg<n>` (one plan in flight; at most six jobs; one CPU per hosted job, so about 16
   minutes per screened candidate).
4. **Stop rule**: six consecutive meta-generations with no candidate beating its parent by more than m stop
   generation; the cause is diagnosed from the raw records and one registered designer intervention is made.
5. **A candidate that qualifies** (`rsi6/registry/track_r_qualification.json`, ledger record 9922: it beats its
   parent and B0 at screening by more than m, and R1's procedure holds for it on the development panel's 504
   theorems): register its R1 confirmation in the ledger (candidate, panels S1 and S2, code digests) before running
   it; the sealed panels are read only by that confirmation.
