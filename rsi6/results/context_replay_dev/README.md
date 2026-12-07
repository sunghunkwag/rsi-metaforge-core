# Contextual premise replay on development theorems

The [plan](PLAN.md) was committed locally before scoring. All three arms proved
the same 3 of 32 auxiliary-scheme theorems after the common warm-up proved 8 of
24 S2 theorems. Both predictions missed. The online contextual and global arms
spent 87,549 units each, and the frozen contextual arm spent 87,556. Each
verified proof could affect only later attempts in the online arms.

This pilot tests one premise-ordering intervention under a 3,000-unit cap.
It supplies no measured reason to adopt it. One short prefix of one
development section and three successes give little resolution. The registered
chain, ledger, and adoption gates are independent of this experiment.

With the repository's pinned set.mm installed, run:

```sh
python -m rsi6.experiments.dev_context_replay --out new_run.json
python -m unittest rsi6.tests.test_context_replay
```

[Raw rows, proof steps, units and CPU seconds](run.json)
