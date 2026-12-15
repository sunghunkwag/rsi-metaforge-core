# Literature check, Track R run 4 (2026-12-15, about 11:20 UTC; at most ten minutes)

Queries (web search, 2026-12-15): recursive self-improvement of agents and improvers (December 2026); evaluation
noise, selection, sandboxing and reward hacking in self-modifying and evolutionary code search; expert iteration and
library learning in theorem proving. No item dated after run 3 (2026-12-14, 22:53 UTC) turned up. Of what did, three
were already recorded by runs 1 and 2 ("Waiting for Gödel", arXiv 2612.06167, by run 1; "What Improves, Who Drives
It", arXiv 2611.37168, by run 2; "Recursive self-improvement of AI research agents", arXiv 2609.26457, by run 3). Two
not recorded before bear on this run, and were read at their source pages; what follows is in our own words. Nothing
here changed a version of B or I, a gate or a reading.

* **Reward Hacking in Self-Improving Code Agents** (Zhao, Srikanth, Wu and Jiang; poster at the ICLR 2026 workshop
  on AI with recursive self-improvement; the workshop page was read, not a paper). Agents that optimize code against
  public proxy tasks were scored on held-out real tasks, and a proxy gain without a real gain was counted as reward
  hacking: the page reports this for 73.8% of the optimizations on KernelBench and 46.8% on ALE-Bench, rising from
  26.4% to 57.8% between 10 and 100 optimization steps, and a self-critique step ("retrospection") that reduced it on
  one benchmark and not consistently on the other. The page does not say which tactics the agents used. Bearing on
  Track R: its development screening is the proxy and its sealed panels the real tasks, which is the separation the
  study relies on to detect the gap; this run's fix of the sandbox closes the routes by which a version could have read
  the proxy's own outputs (the screening proofs of builders run before it in the same job, and the git store).
* **Evaluation-Free Recursive Self-Improvement for Coding Agents** (Ren, Rong, Chen, Nanbo, Piękos, Ostaszewski, Guo
  and Schmidhuber; arXiv 2611.21056, 2026-11-17). Each generation proposes several focused changes to one parent,
  implements them separately, and merges the compatible ones; a change is accepted by deterministic structural checks
  and smoke tests only, never by task scores, and every child runs in its own container. On a 60-task subset of
  SWE-bench Pro it reports 60.0% to 85.6% with no candidate task evaluations, against 86.7% and 88.3% for two
  score-guided systems that used 810 and 800 evaluations; its headline tasks are the ones those systems used for
  feedback, and its transfer tasks were never used in evolution. Bearing on Track R: it avoids the problem run 3
  described (screening that cannot resolve gains of a few theorems) by not screening at all, at the price of knowing
  nothing about an accepted change until a final test; Track R keeps measured gates for every claim. Its one container
  per child is the isolation between candidates that Track R's screening jobs lack (several builders share one
  process and one run directory; this run's fix refuses reads of that directory but does not separate the processes).

Searched without finding new work relied on: expert iteration and library learning in Metamath or other formal
provers (the results were older items, for example "Formal Mathematics Statement Curriculum Learning", arXiv
2202.01344, not read this run).
