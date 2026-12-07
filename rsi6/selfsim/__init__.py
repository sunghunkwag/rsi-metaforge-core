"""Self-simulation: a model the learner keeps of itself (study of 2026-12-07, idea 3).

``simulate`` replays, without running anything, how the first design's acquisition spends its
counted budget on a set of training problems under a given version (how many rounds of learning
the budget allows, how many candidate policies are tried per descriptor). ``model`` fits, on the
records of earlier runs, what a change of the version does to the acquired score, from those
simulated quantities and from the change itself. See ``rsi6/results/ideas_20261207/PLAN.md``.
"""
