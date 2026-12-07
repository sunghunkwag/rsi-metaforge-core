# Note from the coordinator (generation 2)

Read this before the brief. Where this note and the brief differ, this note holds.

## One submission

Whatever is in `proposal/learner.py` when you stop is final and is measured once. There is no
round of feedback. Where the brief speaks of several submissions, or of results sent back to you,
that no longer applies.

## What counts has changed

The incumbent you are handed answers **without** a capability by calling older code, and answers
in a better way of its own only once it **holds** a capability. Part of what was counted as its
gain was that way of answering, which needs nothing from the training instances.
`record/controls.md` shows this on the five train kinds. The clauses now measure what is learned.

The **learned part** of a learner on a category is its acquired score minus the best answer its
own code gives there with nothing learned: the better of

* its untrained answer, and
* a control that the coordinator writes from your code after you return it: your way of
  answering, given a capability that holds starting values only (no fitted weights, no fitted
  model), with every switch that your `acquire` sets tried each way.

Against the incumbent, read the same way, on categories you are not shown:

* (a) the acquired score and the learned part must both rise by at least 0.005 on average;
* (a') the untrained score must not fall by more than 0.005. It may rise, and a rise costs you
  nothing;
* (b) the 10 % point of the change of the learned part over resampled seeds must be above 0;
* (c) CPU, as the total over all runs, must stay within 1.15 times the incumbent's.

So an improvement that needs nothing from the training instances belongs in the untrained answer
as well, and keeping it out of the untrained answer earns nothing. What you are judged on is what
`acquire` gets out of the training instances of a category it has never met, and what `apply`
does with it.

## Where things are

The tools the brief speaks of, if you were handed any, are in `tools/`. Everything else in the
brief stands: the rules, the audit, and what to return.
