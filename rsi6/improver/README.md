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
| `sandbox.py` | the static audit of a version's source (also the names a `from ... import` brings in, NumPy's file functions and the getters that reach attributes by a string); the runtime hooks (no writes outside the run directory, no reads of the registry, ledger, records, data, plans or git store, nor of anything in the run directory, where earlier builders of a job leave their outputs; no network, processes or native libraries); the integrity guard on the functions that count units and decide proofs |
| `chain.py` | the harness: a generation on the train part under a builder's curriculum and spending; the builder's `build`; a test on a panel |
| `gates.py` | the procedure of R1: the arms F, B0 and QF interleaved generation by generation in one job, CPU measured for every pass, build and test; where the cheaper arm of a comparison (whichever it is, F included) is more than 10% below the other's CPU, its units raised by 1.1 a step until it lands within 10% (the first run inside is compared; an overshoot or twenty steps without landing make the comparison void), the controls of one reading interleaved with each other; McNemar with Holm (fixed on 2026-12-16, run 5, failing tests first); R2's first part (`r2`: one-sided Fisher tests of I' against I and against the control, Holm, I' above I under every meta-seed, equal arms; run 6) |
| `archive.py` | the archive: append-only and hash-chained, a `version` record per version and a `screen` record per screening. Main's line (instruction 36) writes `rsi6/results/track_r/archive_main.jsonl` (begun with the 19 records it shares with the second line, byte for byte) and its ledger chain `rsi6/ledger/track_r_main.jsonl` (anchored at shared ledger record 9923), never `rsi6/results/track_r/archive.jsonl` or `rsi6/ledger/main.jsonl` |
| `run.py` | the runner a plan's jobs run: `reproduce`, `screen`, `null` |
| `collect.py` | collecting a plan's artifacts from GitHub's API into the records |
| `check.py` | every proof in a run's records checked again, in a process that loads no version, by both Metamath checkers |
| `meta.py` | one meta-generation (the improver run in a sandboxed child; children stored and archived; the screening plan); `add_lm` for a language-model proposer's version; for R2 (run 6): `self_edit` (an improver's own `self_edit` in the sandboxed child, the result stored as a version of I), `propose_arm` (a proposal from a pinned snapshot of the archive, each child with its parent, a repeated child counted again) and `screening_plan` (each builder once, jobs balanced by predicted cost) |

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
   <n> --seed <n> --plan track-r-main-mg<n>` (main's line names its plans `track-r-main-...`, so that they never
   collide with the second line's `track-r-mg<n>`); optionally language-model candidates, each written by a sub-agent
   prompted once (never re-prompted after its output is seen) from the improver's `BRIEF` and the harness's context,
   the prompt committed, admitted by an audit, an API check and a smoke run beside B0, and entered by `meta.add_lm`,
   in a screening job of its own; then record the launch in main's ledger chain, commit the versions, the archive and
   the plan, and push the plan to `rsi6/run-track-r-main-mg<n>` (one plan in flight; at most six jobs; about 22
   minutes per screened candidate on a hosted runner).
4. **Stop rule**: six consecutive meta-generations with no candidate beating its parent by more than m stop
   generation; the cause is diagnosed from the raw records and one registered designer intervention is made.
5. **A candidate that qualifies** (`rsi6/registry/track_r_qualification.json`, ledger record 9922: it beats its
   parent and B0 at screening by more than m, and R1's procedure holds for it on the development panel's 504
   theorems): register its R1 confirmation in the ledger (candidate, panels S1 and S2, code digests) before running
   it; the sealed panels are read only by that confirmation.
