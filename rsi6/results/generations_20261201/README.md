# Further generations of design x's chain: what the runs show (2026-12-01)

The plan is `PLAN.md`, committed before the runs. Records `rsi6/runs/dev-proof-g-*.json`; reading
`reading.json` (`python -m rsi6.experiments.read_proof_g`); proofs `proofs_*.json`, all accepted by
the kernel's checker again (531 of the chain, 159 of R, 36 of Q6). The registered test is
`../registered_proof_8_20261201/`.

## The train part

| | M1 | M2 | M3 | M4 | M5 | M6 | R | Q6 |
|---|---|---|---|---|---|---|---|---|
| proved of 354 | 36 | 75 | 124 | 152 | 184 | 195 | 159 | 36 |
| by a first attempt | 36 | 75 | 124 | 134 | 182 | 189 | 135 | 36 |
| events | 52 | 156 | 312 | 419 | 553 | 616 | 449 | 52 |
| observers | 12 | 18 | 24 | 27 | 29 | 30 | 28 | 12 |

* The chain goes on reaching further: 28, 32 and 11 more theorems in generations 4, 5 and 6.
* **R** (one generation handed M3 with three times the allowance) proves 159: 135 by first
  attempts, 6 by retries and 18 more once those were in its library.
* **Q6** (nothing learned, six times the allowance) proves the first generation's 36 theorems and
  no other, in 253 retries that prove nothing, and makes the first generation's very model.

## The development tests (504 theorems; not a gate)

| proved | T3 | T4 | T5 | T6 | TR | TQ6 (= T1) |
|---|---|---|---|---|---|---|
| 20,000 units | 306 | 310 | 314 | 318 | 305 | 235 |
| 100,000 units | 333 | 329 | 344 | 346 | 332 | 271 |

By the plan's rules (1% is 6): at 20,000 units all four hold (the sixth is 12 above the third, 13
above R). At 100,000 units **(a) fails**: the fourth generation is 4 below the third; (b), (c) and
(d) hold (+13, +75, +14). So in development the extension does not hold at both budgets; in the
registered test it does.

## Where the plan's expectations were wrong

* "R makes the model of generation 4 or one close to it, since retries have proved nothing": R's
  retries proved 6 theorems and its library then 18 more; it is another model.
* "The reach rises by less each time": it rose by 28, then 32, then 11.
* "The improver reaches its 40 observers at about the sixth generation": it has 30.
* "The extension is more likely to fail than to hold": by the registered rules it holds, narrowly.

## How it was run

A generation takes one to seven hours on a hosted runner, most of it in a few retries of 3.2
million units, and a runner stops a job at six. The chain's job was stopped during generation 4
after 420 attempts (workflow run 46553584552) and gone on with from its log of attempts (run
46599110929): the record of M4 says 420 of its 493 attempts came from the log.
`rsi6/tests/test_generations.py` checks that a resumed run gives the record, the events and the
model of a plain run, and the hosted log was replayed here without a mismatch before it was used.
