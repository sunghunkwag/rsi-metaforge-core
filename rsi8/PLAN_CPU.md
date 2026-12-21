# RSI-8: a supplement to the registered reading. CPU measured with the improvers interleaved

Written on 2026-12-21 (UTC), after the registered reading (`results/registered/reading.json`, made
by the plan's code from the records of commits `27165c5` and `ac22ba8`) and before the run it
describes. It changes nothing in that reading.

**Why.** Rule 3 of section 14 asks for CPU measured with the arms interleaved. The level-1 swap
test of `PLAN.md` ran one improver after another, each over all 400 episodes, and the machine's
speed drifted while it ran: in the order of running, the CPU of an improver rose from between 51
and 60 seconds (the first seven, `m0` and the six `rec<s>`; six of them below 53) to between 52
and 69 seconds (the twelve `rec<s>` of generations 2 and 4), and in the second job from 51 to
between 61 and 71 (`hnd<s>`, run last). Every improver executes the same 171 numbers on the same episodes, so differences of
that size are not expected from the improvers themselves. Two readings were labelled "matched in
units only" on those figures: A_late (0.86; its two sides were measured early and late in one job)
and A4 (0.81; its sides were measured in different jobs). A4 does not hold on its tests either.
A_late does hold on both of its tests (advantage +0.068, item-level p below 0.0001, six loops of
six), so its verdict rests on the label alone. The session's mistake was in the plan: it let the
reading take CPU from figures that were not interleaved.

**What is run.** `rsi8/experiments/cpu_interleaved.py run`, on the first 100 episodes of the
level-1 swap (`--pool sealed --episodes 100 --key 1`), all 38 improvers of that test, in two
processes of one thread each (`--parts 2`). Every improver does an episode before the next episode
starts, in an order that rotates from episode to episode; each improver's CPU is added up. The
computation is the registered one, so the scores must equal the registered scores number for
number; `cpu_interleaved.py read` stops if they do not. It is not a further reading of the sealed
families: it produces no score that the records do not already hold.

**What it can and cannot change.** The registered reading stands as it was made, labels and
verdicts included: by the plan's rule A_late does not hold. The supplement is reported beside it:
for every level-1 comparison, the CPU of the first side over the second as measured interleaved.
Where that ratio lies within the factor 1.15, the README says that the registered label came from
the order of measurement; where it does not, the label is confirmed. Neither A1 nor B1, which
decide the claim, depends on this: A1's registered ratio is 1.04, and the level-2 swap already
interleaves its searchers cell by cell (B1's ratio is 0.98).
