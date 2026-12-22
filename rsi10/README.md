# RSI-10: a learner that writes its own frame

Opened on 2026-12-22 by instruction 44 of [`rsi6/OWNER_DIRECTIVE.md`](../rsi6/OWNER_DIRECTIVE.md) ("after analysing why RSI-9
failed, attempt RSI-10"). RSI-9's system, a learner of byte streams made of short programs that writes its own next
programs, passed its registered test and stopped growing after four days: its learner was full and what was left lay in a
frame it could not change, in a world whose floor was near (`rsi9/README.md`, "Why there was no take-off"). RSI-10 is the
same system with the frame its own to write (up to 63 slots and 8 selectors, and *refiners*, lines that correct the final
prediction under a context they compute), in a world of streams four times as long.

## The result in brief

The registered test ([`PLAN.md`](PLAN.md)) was started on 2026-12-22 and has not been read yet. What the development and the rehearsal showed is in [`results/development/README.md`](results/development/README.md).

## Layout

| Path | What it is |
| --- | --- |
| `PLAN.md` | the registered test, fixed before its runs |
| `core/ulm.c`, `engine.py` | RSI-9's core and engine with the frame: 63 slots, 8 selectors, refiners; `Frame`, `OPEN`, `CLOSED` |
| `life.py`, `exam.py`, `world.py` | RSI-9's life with the frame and the arm `fixed`; the longer streams (`world.joined`, `world.window`) |
| `language.py` | words a life could make for its author: tried and left out (`results/development/README.md`, 2) |
| `experiments/` | lives, exams, the reading (with G1, G2 and T), tables and figure, the independent recheck |
| `runs/` | which seeds, days and pool a run on GitHub's runners takes (`.github/workflows/rsi10-runs.yml`) |
| `results/registered/` | the records, tables and figure of the registered test |
| `results/development/` | what was tried before it, what was left out, and why |
| `tests/` | `python -m unittest rsi10.tests.test_core` |

## Reproduce

Python 3.13, `numpy==2.5.3` and gcc. The streams are RSI-9's (`rsi9/data/streams.npz`).

```sh
python -m unittest rsi10.tests.test_core
python -m rsi10.experiments.run_lives --out lives --arms self fixed frozen hand --seeds 33 34 --days 64
python -m rsi10.experiments.exams awake  --lives lives --seed 33 --neutral 34 --pool sealed --out exams/awake_33_0.json
python -m rsi10.experiments.exams asleep --lives lives --seed 33 --neutral 34 --pool sealed --out exams/asleep_33.json
python -m rsi10.experiments.reading --root rsi10/results/registered --seeds $(seq 33 48) \
    --earlier rsi9/results/registered/reading.json rsi9/results/repaired/reading.json --out reading.json
python rsi10/experiments/recheck.py rsi10/results/registered $(seq -s, 33 48)
```

A life of 64 days takes about an hour on one core. Pushing a branch named `rsi10/run-<name>` with a file
`rsi10/runs/<name>.json` makes GitHub's runners do all of it.
