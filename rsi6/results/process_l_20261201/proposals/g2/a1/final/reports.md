<!-- Saved by the coordinator from proposer a1's final message: the proposer's environment refused
to write proposal/reports.md, so the proposer returned it as text. Content unchanged. -->

## Report 1: the only submission (generation 2, improver a1). It is final.

The new learner fits a model of the objective from the training instances and searches on it when it answers. On made-up instances this raises the learned part by +0.065 on average over 12 kinds, at 0.94 of the incumbent's CPU. `harness/audit.py` and `harness/smoke.py` both pass on `proposal/learner.py`, and `proposal/tools/stress.py` runs 81 settings with 0 failures.

**What is in `proposal/`**
- **`learner.py`**: a subclass of the incumbent `g1a_s2.Learner`.
  - The untrained answer and the prediction form are the incumbent's unchanged, so (a') cannot fail.
  - *Acquiring (assignment form):* before the weight search, it evaluates 4 random well-formed answers per training problem (4×n units each). It fits every cost group total exactly, with one set of coefficients for all training problems, as a sum of generic terms built only from the exposed arrays:
    - pairs of variables weighted by `var_var` against `opt_opt`, same option, all pairs, or single option pairs when there are at most 3 options;
    - `var_opt` sums and attribute products;
    - options in use, counted or weighted;
    - overloads of an option attribute;
    - consecutive positions and the closing pair for ordered variables.
  - The fit is accepted only if a search on the model, evaluated for real on 4 training problems, matches it. Where only the soft groups fit (limits held in no array), a partial soft-only model is kept.
  - The weight search is the incumbent's, copied so it plans with the units available before the fit and takes a factor of 0.75 on steps and units where a full model holds; that pays for the search. The fit uses its own generator seeded from the problem sizes, so the main generator's draws match the incumbent's.
  - *Answering with a model:* it makes the incumbent's own constructions and checks the model against their real totals. With a full model, an iterated descent on the model then replaces the random changes. It uses no units and is bounded by a work count, with no clock. Its moves are:
    - reassigning one variable, exchanging two, and reversing a stretch of positions where only consecutive positions cost;
    - where options in use cost, a tie-break that gathers load and a move that empties lightly used options.

    The result is evaluated for real and kept only if it matches the model and is better. With a partial model, changes that lower the soft cost are evaluated for real in random order.
  - Any mismatch, exception, missing term or oversized problem falls back to the incumbent's way.
- **`notes.md`**: what changed, the evidence, what did not work, what I expect, and the control of this learner.
- **`brief_next.md`**: the brief rewritten in full.
- **`tools/`**:
  - `bench.py` now compares against g1a_s2; `--control` computes the controls and the learned part; it has three new layouts (`cut`, `color`, `site`).
  - `modelcheck.py` is new: it checks every move's change against the model recomputed from scratch, with no mismatches on 9 layouts.
  - `stress.py`, `trace.py` and `equal.py` are adapted to the new learner.
- **`work/`**: development files and logs.

**Bench results** (made-up instances, learned part change against the incumbent, seeds 1–3):

| kind | change |
|---|---|
| quad | +0.203 |
| fix | +0.313 |
| route | +0.063 |
| sack | +0.051 |
| site | +0.051 |
| cut | +0.040 |
| color | +0.031 |
| tasks | +0.022 |
| bins | +0.006 |
| shop, series, plain | exactly 0 |

Every run of seeds 1–3 is at or above 0. On seeds 4–6 (final learner on bins, color and site; the identical earlier version on the other kinds) every kind's mean is at or above 0. One run of seeds 4–6 is negative: color seed 5 at −0.031, where the shortened weight search gave a different policy. Per-kind CPU ratio is 0.74 to 1.01.

**What the coordinator should know**
- **The control:** the capability is the incumbent's plus `model` (fitted; starting value none). Without `model`, `apply` is exactly the incumbent's, so this learner's control is the incumbent's control: starting weights, no `alts`, switches `learned`, `fast`/`shortlist`, `rebuild` and `extra` (0 or 6) each way. `Learner.controls(problems)` returns these capabilities. A model with zero coefficients is refused on every problem by the real-totals check, so that reading gives the same control.
- **For the hand reading:**
  - The model is fitted on training instances only.
  - A similar model could in principle be fitted from a fresh problem's own constructions; the learner does not do that, and you may want to judge whether this counts as learned.
  - No category names or family constants appear; everything branches on which arrays a view exposes.
- **`proposal/reports.md` is missing.** The environment refused to let me write a file of that name. This text is the report, word for word, and you may want to save it there.
- **CPU risk:** on a category whose kernel is cheap, the search on the model can cost more than the incumbent's answering. It is capped at about 1× an estimate of the incumbent's answering, and the shortened weight search paid for it on the bench. Real kernels are slower than the bench's, which makes the search relatively cheaper.
