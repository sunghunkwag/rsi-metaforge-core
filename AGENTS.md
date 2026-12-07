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
* The proof form (`set.mm`) was closed as a line of work on 2026-12-01 (instructions 28 and 29);
  its registered records stay. New work in it needs an explicit instruction from the Owner.
* The active line is process L: a language model, run as sub-agents of the working session,
  proposes modifications of the learner in the heterogeneous environments
  (`rsi6/results/process_l_20261201/PLAN.md`).
* The sealed targets (`facility`, `genassign`, `routing`, `satisfiability`) and the reserves
  (`tour`, `colouring`) stay sealed until the conditions in
  `rsi6/results/sealed_readiness_20261207/README.md` hold (the Owner's decision of 2026-12-07).

## 8. Tests and CI

The `rsi6` package imports no model or network library (`torch`, `transformers`, `anthropic`,
`openai`, `requests`, `urllib`, `socket`, `http.client`; `rsi6/tests/test_kernel.py`). A study
that needs one lives under `studies/`, outside the package.

Every test module that is added is registered in `.github/workflows/rsi6-tests.yml`. A
`unittest` module without a `__main__` block is run with `python -m unittest <module>`; running it
with `python -m <module>` would run nothing and still succeed.
