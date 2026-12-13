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

## The self-application link

The same `build` that turns the search's accepted proofs into the next premise-ranking model also turns the archive's
(edit, measured outcome) records into the model that ranks the improver's next candidate edits: `I.edit_events` makes
one event per parent and meta-generation (its screened children's edit primitives, and which child gained most), and a
builder's `build` fits the same conditional logit on them under the edit schema `I.EDIT_SCHEMA`. A better builder is
then also a better ranker of edits; R2 tests whether that, or any other change of I, makes better next modifications.
