# RSI-10: a learner that writes its own frame

Opened on 2026-12-22 by instruction 44 of [`rsi6/OWNER_DIRECTIVE.md`](../rsi6/OWNER_DIRECTIVE.md) ("after analysing why RSI-9
failed, attempt RSI-10"). RSI-9's system, a learner of byte streams made of short programs that writes its own next
programs, passed its registered test and stopped growing after four days: its learner was full and what was left lay in a
frame it could not change, in a world whose floor was near (`rsi9/README.md`, "Why there was no take-off"). RSI-10 is the
same system with the frame its own to write (up to 63 slots and 8 selectors, and *refiners*, lines that correct the final
prediction under a context they compute), in a world of streams four times as long.

## The result in brief

The registered test ([`PLAN.md`](PLAN.md)) ran on 2026-12-22 (UTC) on GitHub's runners: sixteen lives of 64 days in each of four
arms, examined on RSI-9's 22 sealed kinds as streams of 64 KB (48 KB given, the last 16 KB scored). Its first run was void (the
exam processes needed more memory than a runner has; repaired in the workflow, recorded in the plan) and the second, from commit
`7136ca1`, is the one read. Every number is in [`results/registered/README.md`](results/registered/README.md); a second program that
shares no code with the first gives the same readings ([`recheck.txt`](results/registered/recheck.txt)), and the lives of the void run
and of the read one are the same, bit for bit, apart from the CPU time measured.

**By the plan's rule the claim holds again (A1, B1 and B2), the recursion pays (C1), and for the first time the system's own writing is
ahead of hand-written variation (C2). Writing its frame does not pay once the system rewrites itself for the stream (G1), and there is
no take-off (T).** What did not hold comes first.

1. **G1 does not hold: +0.5% (10 of 16 lives, p 0.69).** Before rewriting for the stream the learner that wrote its frame is well
   ahead of the same life in RSI-9's frame (bits a byte 1.224 against 1.288, 5%); after it, 1.190 against 1.196. A learner of 63 slots
   affords 15 full tries in the computing in which one of 31 affords 39, and the rewriting makes up most of what size gave. Against the
   control with a quarter more computing the lead is +0.05%.
2. **There is no take-off.** The system had 9.8% over birth on day 4, 10.3% on day 8 and 10.5% on day 64: a day brought -0.008%
   over days 8 to 16 and +0.005% over days 32 to 64 (T, +0.01%, 7 of 16 lives). The learner filled its new room, 63 slots, on its
   eighth day in fifteen lives of sixteen, as RSI-9's filled 31 on its fourth. The system in RSI-9's frame kept growing more slowly
   and caught up (8.0% on day 4, 10.0% on day 64), so the lead over it shrank with age (G2, -0.35% a doubling, 2 of 16 lives).
3. **The author is complete by day 4 again.** A useful line of another life costs it 28.7 bits at birth, 19.7 on day 4 and 19.4 from
   day 8 on; D1 (+0.10% a doubling) and D2 (+0.15%) do not hold, and the lead over the frozen author does not widen (D3, -0.20%).
4. **A1 holds.** After its life the system acquires never-met kinds better than at birth: +10.5%, 21 of 22 kinds, 16 of 16 lives.
5. **B1 and B2 hold.** With everything else equal, its author of the last day makes better copies than its author of birth, +5.0%
   (22 of 22, 16 of 16), and better successors asleep, +1.2% (21 of 22, 16 of 16; +2.1% from a half-grown learner, +0.2% from a grown
   one).
6. **C1 holds** (+2.5% over the same life with an author that never changes, 21 of 22, 16 of 16), **and C2 holds**: the life that
   writes its own lines ends 0.9% ahead of one with hand-written variation (19 of 22 kinds, 14 of 16 lives), where RSI-9 was level.
   E1, the same for the improver alone, is +0.85% and misses its corrected threshold (p 0.097).

A1, B1 and C1 hold against the controls with a quarter more computing as well (+8.8, +4.5 and +2.2%). The predictions came true for
A1, B1, B2, E2, G1 (expected not to hold), the open readings C2, E1, D3 and G2, and T; C1 (+2.5% for +3 to +5.5) came out below its
range, and D1 and D2, predicted to hold, did not.

![Growth with age, and what the tests compare](results/registered/growth.png)

*a: per cent of bits saved against the same system at birth, on 22 never-met kinds, by age. Thin lines are lives (16 an arm), thick
lines their means; hand-written variation was examined on the last day only. b: the readings kind by kind (22 dots a row, each the
mean of sixteen lives); large marks are means.*

## What follows

RSI-10 asked whether the system grows on when the walls that stopped RSI-9 are moved: its size, which it now writes itself, and the
world's floor, by streams four times as long. **It filled the new room in eight days and stopped again.** Writing its frame bought a
better learner before rewriting and almost nothing after it, because a larger learner is dearer to rewrite at equal computing. Across
three registered tests (RSI-9's two and this) the pattern is the same: the loop runs, the system learns to rewrite itself in its first
days, and then grows only as fast as the room it is given, more slowly every day. None of the changes made so far (size, frame,
words, length of the streams, vectors exchanged in a council) turned an improvement into a larger next improvement. That is what a
take-off would need, and it is not here.

By the repository's rules none of this is called recursive self-improvement: one level was tested, the last day against birth.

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
