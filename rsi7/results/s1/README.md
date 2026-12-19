# RSI-7, S1: the records and the reading

The protocol of [`rsi7/PLAN_S1.md`](../../PLAN_S1.md), run on 2026-12-19 from a checkout of commit
c0074da (its plan and code). A structural proposal made by the working session (a language model;
recorded as a designer intervention): the extended frame samples one more direction, along the slow
path of the mean, with a gain of two more numbers (173 in all).

* `loop_base_seed101.json` to `106`, `loop_ext_seed101.json` to `106`: six more generations of the
  recursive arm from the registered test's designed-start rules after generation 8, in the same
  frame (`base`) and in the extended frame (`ext`); both see the same problems and seeds.
* `panel_0.json`, `panel_1.json`: the sealed panel of `PLAN.md` (the same instances and seeds; its
  second reading) with the rules `base`, `ext`, `carry` (the rule carried into the extended frame
  before any search) and `src` (the rule both started from).
* `reading_s1.json`: the reading (`rsi7/experiments/reading_s1.py`, committed in 90e9c2d before the
  panel was run); the tables below are `python -m rsi7.experiments.tables reading_s1.json`, unedited.

**Outcome: S1a does not hold.** In the extended frame the loop went on improving on the problems
it is improved on: after six generations the monitor's train-family score is -3.522 on average
against -3.347 in the same frame (every extended loop below every same-frame loop), and -1.222
against -1.189 on the two development families. On the sealed panel the extended rule is no better
than the same-frame rule (-0.006, p 0.33; 1 of 6 loops positive): better on bent cigar, Schaffer F7
and Weierstrass, worse on attractive sector, Zakharov and Lotka-Volterra fitting. S1b holds, and so
does the same comparison for the same-frame rule (+0.113), so it says nothing for the extension.
Six more generations in the same frame changed nothing on the panel (-0.001, p 0.73): the first
frame is exhausted after eight.

What it shows: a structural proposal from outside the loop restarted improvement on the train
families, and the gain did not carry to kinds of problem the loop never saw. The adoption gate
validates on fresh problems of the train families; it cannot see this.

A meta-loop took 130 CPU-seconds in the same frame and 133 in the extended one; a rule's pass over
the panel 26 CPU-seconds in either frame.

### S1: one more direction to sample along

| Reading | advantage | items: p (Holm) | loops with the sign | loops: exact p | holds |
| --- | --- | --- | --- | --- | --- |
| S1a: the extended frame against the same frame, after six more generations each | -0.0062 | 0.3255 (0.3255; n 616) | 1 of 6 positive | 0.0625 | no |
| S1b: the extended frame's rule against separable CMA-ES itself | +0.1046 | < 0.0001 (< 0.0001; n 616) | 6 of 6 positive | 0.0312 | **yes** |
| the rule carried into the extended frame, before any search, against the rule it came from | -0.0077 | 0.2260 (n 616) | 0 of 6 positive | 0.0312 | not a test of the plan |
| six more generations in the same frame against the rule they started from | -0.0010 | 0.7304 (n 616) | 2 of 6 positive | 0.7812 | not a test of the plan |
| the same frame's rule after six more generations against separable CMA-ES itself | +0.1125 | < 0.0001 (n 616) | 6 of 6 positive | 0.0312 | not a test of the plan |

By kind (advantage; positive favours the first rule named):

| Reading | analytic | combinatorial | control | learning | model_fit |
| --- | --- | --- | --- | --- | --- |
| S1a | -0.002 | -0.021 | +0.000 | +0.008 | -0.017 |
| S1b | +0.383 | +0.018 | +0.071 | +0.046 | +0.004 |
| carry_over | -0.001 | -0.029 | -0.009 | +0.014 | -0.013 |
| base_vs_source | +0.014 | -0.011 | -0.008 | +0.001 | -0.000 |
| base_vs_sepcma | +0.394 | +0.039 | +0.071 | +0.039 | +0.021 |

Monitor score on the train families after the sixth generation, loop by loop (lower is better):

| Frame | loop 1 | loop 2 | loop 3 | loop 4 | loop 5 | loop 6 | adopted (per loop) | CPU-seconds (mean) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| same frame (171 numbers) | -3.360 | -3.299 | -3.388 | -3.365 | -3.369 | -3.302 | [1, 1, 1, 1, 2, 1] | 130 |
| extended frame (173 numbers) | -3.481 | -3.530 | -3.545 | -3.617 | -3.476 | -3.483 | [2, 1, 2, 2, 2, 2] | 133 |

### S1: the panel, rule by rule

| Rule | analytic_score | combinatorial | control | learning | model_fit |
| --- | --- | --- | --- | --- | --- |
| base1 | -3.407 | 0.918 | 0.818 | 0.939 | 0.985 |
| ext1 | -3.417 | 0.893 | 0.824 | 0.949 | 0.967 |
| carry1 | -3.483 | 0.878 | 0.807 | 0.955 | 0.972 |
| src1 | -3.405 | 0.929 | 0.866 | 0.937 | 0.985 |
| base2 | -3.339 | 0.901 | 0.832 | 0.943 | 0.985 |
| ext2 | -3.380 | 0.908 | 0.841 | 0.943 | 0.969 |
| carry2 | -3.469 | 0.868 | 0.818 | 0.946 | 0.973 |
| src2 | -3.430 | 0.923 | 0.831 | 0.936 | 0.985 |
| base3 | -3.469 | 0.913 | 0.791 | 0.941 | 0.985 |
| ext3 | -3.503 | 0.865 | 0.804 | 0.958 | 0.968 |
| carry3 | -3.463 | 0.898 | 0.796 | 0.960 | 0.967 |
| src3 | -3.444 | 0.915 | 0.797 | 0.943 | 0.985 |
| base4 | -3.443 | 0.911 | 0.843 | 0.931 | 0.984 |
| ext4 | -3.429 | 0.921 | 0.807 | 0.941 | 0.970 |
| carry4 | -3.468 | 0.922 | 0.812 | 0.950 | 0.968 |
| src4 | -3.412 | 0.898 | 0.821 | 0.946 | 0.984 |
| base5 | -3.434 | 0.915 | 0.812 | 0.939 | 0.985 |
| ext5 | -3.453 | 0.870 | 0.841 | 0.955 | 0.969 |
| carry5 | -3.460 | 0.881 | 0.817 | 0.957 | 0.978 |
| src5 | -3.382 | 0.921 | 0.823 | 0.933 | 0.986 |
| base6 | -3.381 | 0.906 | 0.811 | 0.948 | 0.986 |
| ext6 | -3.435 | 0.882 | 0.791 | 0.940 | 0.968 |
| carry6 | -3.450 | 0.909 | 0.853 | 0.951 | 0.974 |
| src6 | -3.447 | 0.944 | 0.816 | 0.942 | 0.986 |
| hand:sepcma | -2.943 | 0.872 | 0.747 | 0.902 | 0.964 |
| hand:snes | -2.190 | 0.836 | 0.824 | 0.910 | 0.987 |
| hand:hill | -1.270 | 0.840 | 0.808 | 0.617 | 0.976 |
| hand:openai | -1.096 | 0.716 | 0.669 | 0.844 | 0.642 |
