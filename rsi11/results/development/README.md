# How RSI-11 came about

2026-12-22 and 23 (KST). This is the record of the development, on the open half of the laws only. Numbers without a file in this folder were read on a screen and are
kept as history; nothing in [`PLAN.md`](../../PLAN.md) rests on them. What the plan rests on is the rehearsal ([`rehearsal/`](rehearsal/)), whose outputs are here and whose
code is the commit named there.

1. **Machines that invent their parts (given up).** The first idea was a world of small walking machines, built by a builder that learns which parts to build. After
   10,000 machines the builder that learnt was worse than at the start (0.41 to 0.27 of what could be reached), while plain reuse of whole solutions gave 0.98. Nothing of it
   is in the tree.
2. **Laws from tables.** A search for one sentence that gives the whole table, from both ends: expressions from inside, what is left of the quantity from outside, and a look-up
   that finds lists which are straight lines in each other. It finds what a search from one end finds with a thousandth of the work.
3. **A tongue learnt from its own sentences** raised what is found among 93 laws left out (physics, dynamics, benchmark formulas) from 31 to 48, as many as a tongue taught
   from the published formulas (47). The growth ended after two rounds. Operations of its own, tables turned into other tables, and a small network that was to guess
   the symbols of a law from its table after 16,000 imagined laws brought nothing there.
4. **Experiments.** Asking for the quantity with some variables held still took the search from 46 to 99 of 185 laws at once, with the rule for putting the parts together written
   by the session (the step `open`, now the arm `ready`), and to 120 with a learnt tongue. The system found this step by blind changes on its first day. Then nothing
   more happened, and learning once was as good as learning day after day: there was one thing to find, and it had been put there.
5. **The rule for the parts became the system's to find.** Now a step only gives the parts as words, and how the whole hangs together with them is a sentence like any other. In
   the small world this found less than the ready-made rule (103 against 120).
6. **A larger world.** The rate laws of BioModels: 1,760 different laws in place of some 270, most of them out of reach at first. There the rule the system finds overtook the
   ready-made one in a fixed way of asking (548 against 485 of 906 with 100,000 units a law), it made up to 17 operations of its own, among them the ones with which it puts
   parts together, such as `(1 - A)*B + C` and `(A - B)*C + D`, and it went on growing for several rounds.
7. **How it looks for a better way.** Racing whole ways against each other found little. Trying single steps and putting a way together from what each achieved was better, but good steps
   were refused, because a step that asks for parts pays only once the tongue has learnt what to do with parts. Now a way is judged by what it makes of the system after learning
   with it, and many more steps are tried, on laws that were not found. With that a life goes on growing for its eight to ten days.
8. **Prices.** At first asking was almost free, and a grown mind seemed to need 170 units where it needs 10,000 in time. Asking for a list now costs 128 units and beginning a search
   2,048, as measured.

## The rehearsal

Six lives of ten days with all arms on the open half, run on hosted machines from commit `cf25b8f` (plan: `rsi11/runs/rehearsal.json`), read by `python -m rsi11.read
rsi11/results/development/rehearsal` ([`rehearsal/reading.json`](rehearsal/reading.json)). Its arm `once` spent only half the units of `self`, because it was given as many trials and not as
many units; the plan's version goes on until it has spent as many. One life of it, made on the session's machine, found 110 of 181 rate laws where the weaker one had found 107.

**A wrong turn.** For about an hour the session tried the same loop on integer sequences, where it works well, before it went back to the Owner's directive, which excludes
integer and list work (instruction 15, `AGENTS.md`, section 7). That code was taken out of the tree before anything was committed, and no number of it is used.
