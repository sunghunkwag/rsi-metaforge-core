# RSI-9: the test again, with the author repaired

Fixed and pushed on 2026-12-22, before its runs. [`PLAN.md`](PLAN.md) holds for everything that is not said here.

## Why

The first registered test was read on 2026-12-22 at 16:30 KST ([`results/registered/`](results/registered/README.md)). Half an
hour later, on re-reading the core in search of what in it is fixed, a defect was found.

*The defect.* While an author is asked how likely a line is, or writes one, nothing may stick: its states and its place in
the text are put aside before and put back afterwards. The structure they were put into (`Hold` in `core/ulm.c`) had room for 24
states, from the time when a learner had at most 15 slots and 4 selectors. It was not enlarged when a learner was allowed 31
slots. In an author of more than 16 slots the selectors' states came back in the place of four slots'; in one of more than 24
the place in the text was overwritten, so that after its first word it wrote and judged as if it stood somewhere else in its
record. The test "asking and writing change nothing" used small learners and did not see it. For the author of day 128 of the first
life, 200 useful lines of its own record cost 15.5 bits each when a fresh copy was asked about each, and 20.6 when one copy was asked
one after another; repaired, 15.5 both ways.

*Whom it touched.* Only authors of more than 16 slots: the learner of the day in the arm `self` (more than 16 slots after the second
day and more than 24 after the third, in all sixteen lives), and `author last` in the exams. The author of the arm `frozen` and the author of birth have one slot, `hand` and `soup`
have no author, and reading, mixing, the council and all measurements of code lengths do not use that structure. In every
deciding comparison the defect was on the first side only.

*What it means for the first test.* `PLAN.md` says: "If the code fails, the run is void and the repair is recorded here before
the next one." The code did not do what the plan describes, so the first run does not count as the test of the system the plan
describes, neither for what held nor for what did not. Its records and its reading stay where they are, as measurements of a system
whose grown author is damaged, and its four deciding p-values stay in the family.

*What it cost.* On the 28 development streams, with the grown learners and records of four lives of the first test
(`results/development/README.md`, 15):

| 0.8 modelled seconds a stream | the repaired author's advantage over the damaged one | kinds | lives |
| --- | --- | --- | --- |
| author of day 128, record of another life, one learner to rewrite (as in B1) | +0.80 +- 0.28% | 25 of 28 | 4 of 4 |
| the same with its own record (as in E1) | +0.98 +- 0.34% | 23 of 28 | 4 of 4 |
| rewriting itself (as in A1, C1, C2) | +0.42 +- 0.21% | 18 of 28 | 3 of 4 |

These are lives that were lived with the defect; what a life without it becomes is not known.

## What is different

1. **The core.** `Hold` has room for every slot and every selector, and for more entries of the associative memories. Nothing else
   in the system is changed. The new test `test_a_full_learner_keeps_its_place_too` fails on the old core and passes on the new. With
   `RSI9_CORE=registered` the old core is compiled as it was (the same machine code), and a test repeats five days of a life of the
   first run with it.
2. **The lives.** Sixteen new seeds, 17 to 32 ([`runs/repaired.json`](runs/repaired.json)). Nothing of the first run is used: all four arms
   are lived again, and all exams are made again, on GitHub-hosted runners from the commit of this plan (branch `rsi9/run-repaired`).
3. **The family.** Holm's correction for A1, B1, B2 and C1 runs over seventeen comparisons: these four, the same four of the first
   protocol, and the nine of the protocols before RSI-9 (`reading.py --earlier rsi9/results/registered/reading.json`).

Everything else is as in `PLAN.md`: arms, exams, amounts, readings, the decision rule, the second family of eight, what is reported
without a decision, and what will not be claimed. It is the second time the 22 sealed kinds are read. Nothing but the defect was
changed after the first time, and the defect was found in the code and not in the data.

## Predictions

* A1 +8 to +11%, B1 +4.5 to +7%, B2 +0.6 to +1.5%, C1 +3 to +5%; all four hold.
* C2 is open, -0.5 to +1%, and E1 is open, -0.3 to +1.2%: on the development streams the repaired author came out 0.4 to 0.8% ahead
  of hand-written variation with errors of 0.4 to 0.5. C3 +5 to +7%, E2 +4 to +6%, F1 +2 to +5%; these hold.
* D1 +0.2 to +0.6% and D2 +0.3 to +0.6% a doubling; both hold. D3 is open, 0 to +0.3%.
* No take-off: the steps from age to age do not grow.
