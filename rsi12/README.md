# RSI-12: a system that improves what it improves itself with

**The registered test is planned and not yet read.** [`PLAN.md`](PLAN.md) was committed before its runs.

* [`PLAN.md`](PLAN.md): what was tested, the gates and the predictions, committed before the runs.
* [`results/registered/`](results/registered/): the outputs of the registered runs, their reading and its re-check.
* [`results/development/README.md`](results/development/README.md): how it came about, with what failed.
* [`data/SOURCES.md`](data/SOURCES.md): where the quantities come from, and who has seen what.

## What it does

It is given a quantity that it can ask for: it names values for the variables and is told the value. It has to find out what the quantity is made of, an expression that gives the value everywhere. The quantities are the rates at which
the substances of published models of living cells change, written out in full, with 2 to 300 variables. Nobody shows it a formula, a name or a unit, and nobody tells it how to go about it.

**The mind** (`engine.py`, `core/inquire.c`). A *question* is the quantity, or what is left of it. There are three things to do with a question:

* *say*: look for a sentence, an expression in all of its variables, that gives it. That is the search of RSI-11, two-ended and in the order of a tongue that was learnt. It works for few variables;
* *look*: change one variable, and look for something made of the quantity, of one variable `x` and of the quantity with `x` held at a place (0, 1, 2 or without bound) that **stays the same**. If there is such a thing, call it G, the quantity is `h(G, x, held)`, and
  the question has fallen apart into questions about G and about the quantity with `x` held, which have fewer variables. The expression is a **rule**, and it can be kept. A second kind of look finds *joins*, two variables that matter only
  together;
* *use a rule* that is known already: try whether it holds here for one of the variables. That takes a few values where a look takes a search.

At birth a mind knows no rule and expects the same of every act. What it learns is which rules there are, and for a question of every size, and of every way in which it can have come about, how much of the toil each act saves for what it takes. The first rules are found by accident, in
small questions. `G*x`, `G + Q[0]` and `G*x + Q[0]` are among them, then powers, saturation curves and rules that nobody writes down. With each of them larger quantities come within reach, and those teach more rules.

**The improver** (`chain.py`, `learn.py`, `improver.py`). It is the same mind, turned on its own improvement: it explores the world of life, and out of the *archive* of what it met, a new mind is made. How it explores and how it learns from the archive is up to 20 settings: how long to stay with a
question, how often to study rules out of turn, how far to trust thin evidence, how many rules to keep, and so on. In every level it makes 96 minds. For 64 of them it also changes its own settings a little, and it notes how good the mind was that
came out. The best mind explores from then on. From all its notes, older ones at half the weight, it works out which changes of its settings paid (a ridge regression over all 20) and takes one step in that direction. So each level leaves a mind
**and the next improver**, and the next improver is made by the one before out of itself.

**The gates** (`rsi6/OWNER_DIRECTIVE.md`, instruction 35; `PLAN.md` says how they are read here). A round holds if the new improver is shown to be a better improver than the one that made it, also when the old one gets everything on top that the change took, and if the best mind that it makes is then shown to
be better than the mind before and than one long generation with the whole budget, on quantities that nobody had seen. Three rounds in a row are gate R3, the only thing that this repository calls recursive self-improvement.
