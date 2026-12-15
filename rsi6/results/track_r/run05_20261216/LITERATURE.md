# Literature check, Track R run 5 (2026-12-15, about 23:13 UTC; at most ten minutes)

Queries (web search, 2026-12-15 UTC): recursive self-improvement of agents (December 2026); follow-ups of the Darwin
Gödel Machine; expert iteration and library learning in formal theorem proving (2026). No item dated after run 4
(2026-12-15, about 11:20 UTC) turned up. Of what did, five were already recorded by runs 1 to 4 ("Waiting for Gödel",
arXiv 2612.06167; "What Improves, Who Drives It", arXiv 2611.37168; "Recursive self-improvement of AI research
agents", arXiv 2609.26457; "Recursa", arXiv 2611.04035; the Darwin Gödel Machine, arXiv 2505.22954). One not recorded
before bears directly on gate R2 and was read at its source (the first 100,000 characters of the PDF, and Meta's
publication page); what follows is in our own words. Nothing here changed a version of B or I, a gate or a reading.

* **Hyperagents** (Zhang, Zhao, Yang, Foerster, Clune, Jiang, Devlin and Shavrina; arXiv 2603.19461, first listed in
  March 2026, the version read dated 2026-11-03). A task agent and the meta agent that modifies it are one editable
  program, so the procedure that makes modifications can itself be modified ("metacognitive self-modification"); it
  extends the Darwin Gödel Machine's open-ended archive (DGM-H). It measures the meta level separately from the task
  level: improvement@k holds a meta agent fixed and measures how much it improves task agents within k steps. A meta
  agent evolved in other domains and moved to grading Olympiad mathematics reached an improvement@50 of 0.630 (95%
  interval 0.540 to 0.630), against 0.0 for the initial meta agent and 0.0 for agents moved from the original DGM;
  moving the meta agent alone gave 0.620. On the task level it reports, for example, paper review from 0.0 to 0.710 on
  its test set, above a static baseline of 0.630; on Polyglot coding the original DGM stayed ahead (0.307 against
  0.267 on the full benchmark). The paper says these are finite benchmark results and not evidence of unbounded
  self-improvement. **Bearing on Track R:** improvement@k is the same kind of quantity as R2's (the fraction of an
  improver's candidates that beat their parent, I' against I from the same snapshot at equal meta-compute); the paper
  compares meta agents by transferring them to a new domain, where R2 compares them on the same builder and archive
  with a paired control given equal meta-compute and Fisher's test over meta-seeds. Its meta-level gains came from
  added machinery (persistent memory, performance tracking), not from turning knobs of a fixed procedure: in Track R's
  terms, from edits to I's code rather than to I's genome, which only the language-model proposer can make.

Searched without finding new work relied on: expert iteration and library learning in Metamath or Lean (the results
were older items, for example arXiv 2202.01344, 2410.15700, 2407.10040, 2605.22885 and 2604.26311, the last recorded
by Track A's runs; none was read this run).

Sources: <https://arxiv.org/pdf/2603.19461>, <https://ai.meta.com/research/publications/hyperagents>.
