# Branch heads of 2026-12-07

This branch keeps every branch of the repository as it was on 2026-12-07, before the branches
that `main` contains were deleted (instruction 31, `rsi6/OWNER_DIRECTIVE.md`). Tags could not be
pushed from the working session, so the heads are kept here instead:

* the commit of this branch has, as parents, the head of `consolidate/rsi6-main` (which `main`
  contains after pull request #74) and every branch head that `main` does not contain, so that no
  commit becomes unreachable;
* `heads.json` lists every branch with its head.

To restore a branch: `git push origin <head>:refs/heads/<name>` with the head from `heads.json`.
Pull request heads are also kept by GitHub under `refs/pull/<number>/head`.
