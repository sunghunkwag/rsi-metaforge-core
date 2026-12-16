# Literature check, Track R run 6 (2026-12-16, about 11:00 UTC; at most ten minutes)

A sub-agent of this session searched the web (seventeen queries: recursive self-improvement and self-improving agents
in December 2026; follow-ups of the Darwin Gödel Machine, AlphaEvolve, ShinkaEvolve and Hyperagents; expert iteration,
library learning and lemma invention in formal theorem proving; Metamath) and checked each item it reports against its
source page. **No item dated 2026-12-14 or later could be verified.** What follows is in our own words; nothing here
changed a version of B or I, a gate or a reading.

**Leads not verified** (seen only in listings or mirrors, or their arXiv pages could not be fetched in time; their
content and dates are unknown, so nothing rests on them; to be checked next run): "RSI-Drift: Do Recursively
Self-Improving Agents Evolve in the Right Direction When the World Changes?" (arXiv 2612.21771); "Evaluating Recursive
Self-Improvement for Agent Token Efficiency" (arXiv 2612.22689); "RoboRSIBench: Benchmarking Recursive Self-Improvement
in Embodied Agents" (arXiv 2612.25122).

**One earlier item not recorded by runs 1 to 5**, checked on its arXiv page (abstract only; the paper itself was not
read):

* **"Better at Tasks, Better at Self-Improvement? Controlling Collateral Regressions in Recursive Self-Improvement via
  Error Books"** (Y. Li and others; arXiv 2612.16674, first version 2026-12-11). An audit of a Hyperagents-style system
  on a grading benchmark: the evolved agent fixed the items it targeted, but lost items its parent had solved, so its
  net change on held-out items was negative. The remedy compares parent and candidate item by item and accepts a
  candidate only through a gate calibrated to measured noise; a meta level evolves the improvers and tests them on
  parents they have not seen. **Bearing on Track R:** both halves touch this run. Track R's screening reads a
  candidate by its count against its parent's and a margin calibrated on fold-salt noise (m = 8), which is the
  aggregate version of that gate, and the qualification rule then reads R1's procedure item by item (paired McNemar)
  on the development panel's 504 theorems. Testing an improver on parents it has not seen is a different design from
  R2's, which compares I' with I from one archive snapshot.

Also seen, dated before the window by a listing site (not by its arXiv page) and only loosely related: "ASGM: Agent
System Gödel Machine" (arXiv 2612.12732), which evolves a whole multi-agent system, roles and coordination included.
Already recorded and not repeated: "Waiting for Gödel" (arXiv 2612.06167; runs 1 to 5) and the matched-budget
comparison of expert iteration and GRPO (arXiv 2612.08936; Track A's runs).

Sources: <https://arxiv.org/abs/2612.16674>.
