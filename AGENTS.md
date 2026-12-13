# Rules for every agent working in this repository

These rules hold for every agent and every session, whichever tool runs it. The Owner's
instructions are recorded in `rsi6/OWNER_DIRECTIVE.md`; where these rules and a later instruction
there differ, the later instruction holds.

## 1. Language

Everything committed is in English: code, comments, documentation, commit messages, pull request
titles and bodies, and plans and readings of experiments.

## 2. Identity

Commit as `Intelligence Research Project` with the GitHub noreply address:

```sh
git config user.name "Intelligence Research Project"
git config user.email "sunghunkwag@users.noreply.github.com"
```

No personal email address and no personal name in any commit, file or published page. The `CI`
workflow refuses commits dated from 2026-12-07 on whose author or committer email is not a GitHub
noreply address.

## 3. No attribution lines

No `Co-Authored-By` trailers for AI tools and no "Generated with ..." lines in commits or pull
requests.

## 4. Branches, pull requests and the README

Work on a branch and open a pull request; `main` changes only by merging a reviewed pull request.
When work is merged into `main`, the root `README.md` is updated in the same pull request so that
it describes the repository as it then is.

Exception, by the Owner's choice of 2026-12-11 (`rsi6/OWNER_DIRECTIVE.md`, instruction 34): the
scheduled research runs commit directly to `main`. They fetch the latest `main` before every push
and integrate it without force-pushing; they never rewrite history, delete branches, or delete or
rewrite earlier experiment folders or results; and the root `README.md` is updated in the same
commit as the work it describes.

## 5. Records

A plan, the reading of its run, and the code and outputs the reading rests on are committed
together. A plan or note may not cite an outcome whose code and outputs are not in the repository:
such an outcome is void until they are committed (see `rsi6/results/two_domain/README.md`).

## 6. Decision rules and verification

Registrations from 2026-12-07 on follow `rsi6/RESEARCH_PLAN.md`, section 14: paired exact tests
(`rsi6/experiments/paired.py`), Holm's correction across the comparisons that decide one claim,
CPU measured for every arm and a CPU-matched control where per-unit costs differ, and replication
on a disjoint panel before a development reading is called a result. Every proof a registered
count rests on must be accepted by both Metamath checkers (`rsi6/kernel/metamath.py` and
`rsi6/experiments/independent_check.py`).

## 7. Direction of the work

* The goal is a domain-independent mechanism that improves its own capability-acquisition
  mechanism (`rsi6/OWNER_DIRECTIVE.md`). Integer and list tasks are out of scope.
* The proof form (`set.mm`) was closed as a line of work on 2026-12-01 (instructions 28 and 29)
  and is reopened by instruction 34 (2026-12-11) for Track A; its registered records stay.
* The active lines, by instruction 34:
  * **Track A, the proof form** (`rsi6/`), opened by instruction 34 as lemma invention: after each
    generation the system invents lemmas from its own kernel-accepted proofs, both Metamath checkers
    accept each one, and the next generation's model learns to use them; the invention step is
    written against an interface that does not mention Metamath, so that it can later run in a
    second form. That first mechanism was abandoned on 2026-12-13 after its original attempt and
    three fixes failed their gates (`rsi6/results/lemma_invention_4_20261213/README.md`). Its second
    mechanism, started the same day as change C requires, is **countermodels the system invents for
    its own library**: interpretations of every constructor, found with no semantics given, in which
    every statement of the library is valid, used by the chain's search to drop goals they refute
    (`rsi6/learner/countermodels.py`, which names no domain; `rsi6/results/countermodels_20261213/`).
  * **Track B, latent-space reasoning around one backbone** (`latent/`, outside the package): a
    TRM-style tiny recursive network; each run adds exactly one technique and compares it with the
    backbone at equal compute.
* A line is abandoned only after its original attempt and three fixes have all failed their
  gates; after a failure the mechanism is not switched, the failure is diagnosed and one fix is
  pre-registered (instruction 34, change C).
* Process L (`rsi6/results/process_l_20261201/`) is not continued by the scheduled runs; its records
  stay.
* The sealed targets (`facility`, `genassign`, `routing`, `satisfiability`) and the reserves
  (`tour`, `colouring`) stay sealed until the conditions in
  `rsi6/results/sealed_readiness_20261207/README.md` hold (the Owner's decision of 2026-12-07).

## 8. Tests and CI

The `rsi6` package imports no model or network library (`torch`, `transformers`, `anthropic`,
`openai`, `requests`, `urllib`, `socket`, `http.client`; `rsi6/tests/test_kernel.py`). A study
that needs one lives under `studies/` or `latent/`, outside the package.

Every test module that is added is registered in `.github/workflows/rsi6-tests.yml`. A
`unittest` module without a `__main__` block is run with `python -m unittest <module>`; running it
with `python -m <module>` would run nothing and still succeed.
