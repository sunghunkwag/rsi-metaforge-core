# Brief for the improver (brief 0)

You are the improver of a learner. Work only inside this folder. Do not read anything outside it,
do not use the network or the web, and do not ask anyone questions: decide and write down what you
decided.

## The learner and how it is measured

One learner, the same code every time, enters a category of problems it has never met. It is given
up to 16 training instances and a budget of **units** (`acquire`), and returns a capability: any
plain JSON it likes. It is then given 24 fresh instances, each twice: once with `None` in place of
the capability (**untrained**) and once with the capability (**acquired**), each with a small
budget (`apply`). Scores are in [0, 1] against published references. The **gain** is acquired minus
untrained. `interface/problem.py` is the whole interface: read it first. Only calls on a view are
metered; the arrays a view exposes are free to compute on, and CPU time is measured beside the
units.

`incumbent/` holds the learner now in use. `record/` holds what it did on five categories (the
train kinds): per instance, untrained and acquired scores, units and CPU. `harness/` runs any
learner on made-up instances shaped like those five kinds (`python harness/smoke.py <file>`), and
`harness/audit.py <file>` runs the automatic part of the audit below.

## What counts

Your learner will be judged on **categories you are not shown**, of both kinds of view. Against
the incumbent, at the same unit budgets:

* the acquired score and the gain must both rise by at least 0.005 on average;
* the untrained score must not fall by more than 0.005;
* CPU must stay within 1.15 times the incumbent's.

So a better default answer is not enough: what the learner **acquires** from the training
instances has to add more than it does now. And code that is tuned to the five train kinds will
not carry: nothing you write may depend on recognising a benchmark family.

## Rules (a proposal that breaks one is refused before it is scored)

* One Python module, `proposal/learner.py`, with the same entry points as the incumbent.
* Imports: NumPy, `math`, and the incumbent's own modules (`incumbent/INCUMBENT.md` lists them), so that your
  learner can be a subclass of the incumbent. No files, no time, no system or network calls.
* Nothing under the interface: no attribute whose name starts with an underscore on anything but
  your own objects, and no writing to a meter.
* No category names, and no constant that identifies one benchmark family. Branching on what a
  view exposes is fine.
* The same inputs and random generator give the same outputs. A capability and a report are plain
  JSON. An answer must be well formed by the view's own check. Never let the budget run out
  inside your code without handling it.

## How the work goes

The benchmark data are not on this machine, so you cannot measure a learner on real instances
yourself. `harness/smoke.py` only shows that your code runs, stays inside its budgets and repeats
itself. You have **three submissions**. When you stop and report, whatever is in
`proposal/learner.py` is measured on the five train kinds on another machine, and you are sent the
result: scores per category and per instance against the incumbent, units, CPU, errors. After the
second result your third submission is final. Say in each report which submission it is. A
submission that fails `harness/audit.py` is sent back without being measured and still counts.

## What to return

* `proposal/learner.py`.
* `proposal/notes.md`: what you changed, the evidence in the record that led you to it, what you
  tried that did not work, and what you expect on unseen categories.
* `proposal/brief_next.md`: this brief as you would hand it to the next improver, rewritten in
  full, with whatever you learned about how to do this job; and any tools you made, under
  `proposal/tools/`. The next improver may be handed your brief and tools instead of this one.
