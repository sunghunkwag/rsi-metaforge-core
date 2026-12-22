# RSI-9: a learner that writes its own next part

Opened on 2026-12-22 by instructions 41 to 43 of [`rsi6/OWNER_DIRECTIVE.md`](../rsi6/OWNER_DIRECTIVE.md). RSI-7
and RSI-8 improved a vector of 171 numbers. RSI-9 is a general learner of byte streams, which is anything that
can be put into a file, and it is made of short programs that are themselves strings of bytes. So the one thing
it can do, predict what comes next, is also how it writes its next parts and how it judges them. A change that makes
it a better learner makes it a better author of the next change; that is the loop under test.

## The result in brief

The registered test ([`PLAN.md`](PLAN.md)) was started on 2026-12-22 and has not been read yet. What the development showed is in
[`results/development/README.md`](results/development/README.md).

## What it is

**A learner** (`engine.py`, `core/ulm.c`) reads a stream bit by bit and learns from it, from nothing. It is a list
of *lines*. A line is a program in a language of 35 one-character instructions for a stack machine: digits, "the byte k
places back", arithmetic, comparison, its own last result, "what followed the last time". Every string is a program,
so nothing the learner writes can be malformed. A plain line is a *slot*: before every byte it computes a context, and
under that context it keeps statistics of what came next (`0b1b`: the last two bytes; `p4%`: the place in a record of
four bytes; `0bl`: what followed this byte last time). A line that begins with `!` is a *selector*: it chooses which
set of weights the slots' opinions are mixed with. A learner has at most 31 slots and 4 selectors. **At birth it is one
empty slot and one empty selector**: it knows no structure at all.

**Awake** (`life.wake`). In a stream it has not seen, the learner rewrites a copy of itself, with a fixed amount of
computing:

1. it reads its record (the lines that helped before) and its own lines, the way it reads any stream;
2. it writes lines it finds likely to come next, and judges them: a second copy of it has read the lines that did not
   help, and a line is preferred when the first copy finds it likely and the second does not;
3. **the council.** Sixty new lines a round and the learner's own hold opinions on every bit of the stream: vectors of
   32,768 numbers. They exchange only inner products of these vectors, weighed by what the learner said, how it erred and
   how much of each bit is still open. In those numbers lies, to second order, what every team that could be formed of
   them would save, so they settle at once who joins and who leaves, without anybody being tried;
4. the team they agree on is tried and taken if it saves more bits than it takes to name the new lines. The lines that
   were not taken stay in the council, and the next round begins.

What came into the copy and stayed goes into the record, with about as many of the lines that did not help.

**Asleep** (`life.sleep`). The learner rewrites itself, by the same steps, on fresh streams of all sixteen train kinds:
the lines of the day and newly written ones meet its own in one council. A new team is taken only when it also helps on
twelve gate kinds the learner is never awake in.

**The arms** differ in one thing, who writes the lines: the learner of the day (`self`), the learner of birth for ever
(`frozen`), hand-written variation of the record (`hand`), nobody (`soup`: random programs). All arms of a seed live
through the same streams with the same computing.

**Computing** is counted by a deterministic meter (`engine.Meter`), so that a large learner and a small one get
the same amount and every life can be repeated exactly; CPU time is measured beside it.

## The data

Fifty kinds of real data, four excerpts of 16 KB each: 16 train kinds, 12 gate kinds, 22 sealed kinds that only
the registered test read ([`data/SOURCES.md`](data/SOURCES.md) lists sources and terms).

## Layout

| Path | What it is |
| --- | --- |
| `PLAN.md` | the registered test, fixed before its runs |
| `core/ulm.c`, `engine.py` | the learner, the measuring of learners line by line, the council, the meter |
| `life.py`, `exam.py`, `world.py` | waking, sleeping, the record, the arms; the exam; the pools of data |
| `data/` | the streams, their sources, and the script that built them |
| `experiments/run_lives.py`, `experiments/exams.py`, `experiments/reading.py` | the lives, the exams, the reading |
| `experiments/foresight.py`, `experiments/report.py`, `experiments/pack.py` | how well an author foresees useful lines; tables and figure; packing of records |
| `experiments/meter.py` | what every operation costs beside what the meter counts for it |
| `runs/` | which seeds, days and pool a run on GitHub's runners takes (`.github/workflows/rsi9-runs.yml`) |
| `results/registered/` | the records, tables and figure of the registered test |
| `results/development/` | what was tried before it, what was left out, and why |
| `tests/` | the tests (`python -m unittest rsi9.tests.test_core`) |

## Reproduce

Python 3.13, `numpy==2.5.3` and gcc. The core is compiled on first use.

```sh
python -m unittest rsi9.tests.test_core
python -m rsi9.experiments.run_lives --out lives --arms self frozen hand soup --seeds 1 2 --days 128
python -m rsi9.experiments.exams awake  --lives lives --seed 1 --neutral 2 --pool sealed --out exams/awake_1_0.json
python -m rsi9.experiments.exams asleep --lives lives --seed 1 --neutral 2 --pool sealed --out exams/asleep_1.json
python -m rsi9.experiments.exams others --pool sealed --out exams/others.json          # needs brotli and pyppmd
python -m rsi9.experiments.reading --root exams --seeds 1 2 --out reading.json
```

A life of 128 days takes about half an hour on one core and the exams of one seed about an hour. A life follows from its
seed bit for bit, also on another machine. Pushing a branch named `rsi9/run-<name>` with a file
`rsi9/runs/<name>.json` makes GitHub's runners do all of it.
