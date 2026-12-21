# RSI-8: the improver is what gets improved

Opened by instructions 39 and 40 of `rsi6/OWNER_DIRECTIVE.md` (2026-12-21 UTC). Built on RSI-7's
engine and C core (`rsi7/`); it adds no mechanism to the core.

**Status: the registered test is fixed in [`PLAN.md`](PLAN.md); its runs and reading follow in later
commits. Nothing is claimed until the reading is committed.**

RSI-7's loop improved a search rule as a solver, and its registered reading showed that the rule did
not become a better improver. Here the object that is improved is the improver itself: a rule of
the same 171 numbers, scored on small fixed jobs of improving solver rules, that searches for its
own successor on that criterion (`loop2.py`). Two swap tests decide the claim (`PLAN.md`): the
improver after six generations against the improver it started from, given the same improving jobs
on families no search or gate saw (A1), and the same two as searchers for the next improver, given
the same improver to improve (B1).

| File | What it holds |
| --- | --- |
| `episodes.py` | a level-1 episode (one small job of improving a solver rule) and the paired measure of two improvers' products |
| `loop2.py` | a level-2 search for a better improver, its gate, the loop and its arms |
| `tern.py` | the ternary frame: connections -1, 0 or +1 with a gain a unit (the reference of instruction 40) |
| `experiments/run_loops.py`, `swap.py`, `reading.py` | the loops, the two swap tests and the registered reading |
| `results/run_queue.py` | the commands of the registered test, as they are run |
| `results/development/` | what was tried before the plan was fixed, on train and development families only |
| `tests/test_core.py` | `python -m unittest rsi8.tests.test_core` |
