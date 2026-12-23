# RSI-12: a system that improves what it improves itself with. The registered test

Written on 2026-12-23, 17:00 (KST), after the development recorded in [`results/development/README.md`](results/development/README.md) and before any run of this plan. The code that runs it is the code of the commit that adds
this file; the runs are made from that commit. It answers instruction 48 of `rsi6/OWNER_DIRECTIVE.md`. The gates are those of instruction 35, the decision rules those of `rsi6/RESEARCH_PLAN.md`, section 14.

## What is tested

RSI-11 found laws and got better at it, and it paid to learn with what was learnt. But its steps were the session's, it came to rest after a day, and nobody had asked whether it got better *at getting better*: gates R2 and
R3 of this repository were not run. RSI-12 asks exactly that, with a system that finds its own steps.

It is given nothing but the values of a quantity, at points that it chooses, and has to find out what the quantity is made of. The quantities are how fast the substances of published models of living cells change, written
out in full: 2 to 300 variables ([`data/SOURCES.md`](data/SOURCES.md)). [`README.md`](README.md) says how the system works. For this plan it is enough that

* a **mind** is what finds quantities out: a tongue, a library of rules by which it takes a question apart, and what it expects of every act. At birth it knows no rule;
* an **improver** is a mind that explores, 20 settings by which it explores and learns, and notes about its own changes of these settings. It makes minds, and it makes the next improver out of itself: the best mind that it has
  made explores next, and the settings move one step in the direction that its notes say has paid.

In the words of the gates, a mind is the builder B and an improver is I. `mind 0` and `improver 0` are those of birth. At level g improver g starts from mind g and everything known so far, and makes mind g + 1 and
improver g + 1. **Round g** is this pair of questions:

* **R2(g)**: is improver g, which improver g - 1 made by its own edit to itself, a better improver than improver g - 1?
* **R1(g + 1)**: is the best that improver g made, mind g + 1, a better mind than mind g?

**The hypotheses.**

1. **Recursive self-improvement, by gate R3**: three rounds in a row hold along one chain.
2. **It comes to rest.** What a round brings, for what it takes, falls below what would be needed for the growth to feed itself.

## The world

6,878 distinct quantities of the 691 curated models of BioModels are open. Three quarters of them by model (5,173) are the *world of life*: only there does the system explore. On 905 of the others the system looks at the
minds that it made and the examiner judges tries; 800 were the exam of the rehearsals. The panels of the gates are **sealed**: 7,994 quantities of 586 models that are not curated, none of which is the same function as a curated one, in nine
parts of 888 or 889 by model. They were gathered and built by programs that printed counts only; nobody has read them, no search was run on them, and `world.sealed` refuses them without `RSI12_REGISTERED=1`.

A quantity counts as found out if the answer gives its value at 126 or more of 128 fresh points to one part in 100,000 (of the value, or of a hundredth of its usual size where it is smaller than that). A *unit* is one elementary operation on a list of 16 values; asking for 16 values costs 64 units, beginning a search 2,048. A unit takes
about 0.1 microseconds. The purse is 100,000 units a quantity.

## The runs (fixed)

[`runs/registered.json`](runs/registered.json) names all numbers. The runs are made on GitHub-hosted runners by `.github/workflows/rsi12-runs.yml`, started by pushing this commit as the branch `rsi12/run-registered`. A job that
fails for a reason outside the code is run again with the same arguments. If the code fails, the run is void and the repair, with a failing test first, is recorded here before the next one. After this commit the session changes neither minds nor improvers.

**Eight chains** of five levels, seeds 101 to 108. At level g = 0 to 4 every try explores with 2, 6, 10, 45 and 60 million units. A level has 96 tries: 32 *at work*, with the settings of the improver, and 64 *on itself*, with settings drawn near them.
The improver looks at every new mind on 100 quantities at a purse of 50,000 and once more, on 150 others, at the best eight; the best one is kept.

**The tries of R2.** From the snapshot of level g (its mind and archive), at g = 1 to 4, 96 fresh tries each, all judged by the examiner on the same 400 quantities:

| Side | Improver | Units a try |
| --- | --- | --- |
| `new` | improver g | those of the level |
| `old` | improver g - 1 | the same |
| `more` | improver g - 1 | those, and a 96th of all units that level g - 1 took, tries and looks: what making improver g cost |
| `again` | improver g, other seeds | those of the level |
| `by lot` | improver g - 1 after a change of the same size by lot: as many rules more, of the same shapes with their symbols dealt out by lot and as much expected of them; the settings as far away in a direction drawn by lot | those of the level |

**One generation** (`once`), for g = 2 to 5: the improver of birth gets everything that the chain had spent by level g, tries and looks, for a single level: 96 tries, looked at in the same way and paid for in the same way.

**Exams.** For R1(2), R1(3) and R1(4): the mind, the mind before it and `once` on three sealed parts that no other level uses, two of them as panel S1 (1,776 quantities), one as S2 (888). Then every mind on all parts, and on the laws of physics and dynamics, with
100,000 and with 1,000,000 units a quantity.

**Beside them**, on sealed quantities: the minds that RSI-11 ended with (seeds 11, 12, 13; 400 quantities of at most ten variables) and Operon (200 quantities; tables of 256 rows, 500,000 evaluations).

## The gates (fixed; `read.py`)

* **R1(g)** holds if mind g finds out at least one point (1%) more of S1 than mind g - 1, and at least one point more than `once`, both by the paired exact test, corrected; and if both comparisons come out again on S2, at least one point and
  p at most 0.05. If the first side took more than 1.1 times the computing time, the second side's purse is raised by that ratio before they are compared.
* **R2(g)** holds if a larger share of the tries of `new` beats the parent, mind g, than of the tries of `old`, and than of the tries of `more`, both by Fisher's exact test, corrected. A try beats the parent if it finds out at least so many
  quantities more among the 400 as half of the chain's own 32 tries at work on that level do, and never fewer than 4 (one point). That bar is known before any try of the gate is made. (With "more than the parent" alone nearly every try
  passes while there is much to learn, whoever makes it, and nearly none does near the end.)
* **R3** holds in a chain if rounds 1, 2 and 3 hold: improvers 1, 2 and 3, each made by the one before, are each a better improver than the one that made it, and minds 2, 3 and 4, each the best that one of them made, are each better than the mind before. **Recursive self-improvement is claimed if R3 holds in at least two of the eight chains**, and how many it is will be said with it.

**Correction.** All tests are two-sided. The 96 deciding tests, in each chain and round two for R2 and two for R1 on S1, form one family with the 25 deciding tests of the protocols RSI-7 to RSI-11, each of which counts as if it stood before these: Holm's procedure at 0.05, so the
smallest p has to be below 0.0004. S2 is a second hurdle and no second chance, so it is not corrected. Beside every R1 stands a test in which whole models, not single quantities, are the witnesses; it does not decide.

**Can the gates fail?** Every gate is also run on what is no improvement: R1 on mind g against itself under another seed and on mind g - 1 after a change by lot, R2 on `again` against `new` and on `by lot` against `old`. How often they pass is reported with the gates. If a gate passes one of its two
nulls in more than a tenth of the cases at the level that the smallest p has to reach, that gate is void.

**Coming to rest** (hypothesis 2). The efficiency of a mind is how many units it takes until it has found out 30% of all sealed quantities, compared with the mind of birth. For every round, r is the growth of the efficiency over the growth of all effective units spent so far, both in logarithms; a unit counts as many
times as the explorer is more efficient than at birth. With r at 1 or above, rounds of the same size would come faster and faster by themselves. That is a take-off, and it is claimed if the mean of the last two r is at least 1 in every chain.

**Reported without a decision:** level 4 (is improver 4 still better than improver 3, and mind 5 than mind 4?); every mind at both purses, by the number of variables, in physics as well; the units and the time of every level; the rules, concepts and settings that the chains made; the other systems.

## What the system did not make itself

The session made, with the open quantities in view: the elementary symbols and the search (`rsi11`), the kinds of acts (say, look, use a rule) and the four places at which a variable can be held, the way in which a mind is made out of an archive and the names and
first values of its 20 settings, the form of the improver's notes and the rule by which it takes a step, the sizes of tries, looks and levels. What the system makes is every rule in its library, every concept and every cost in its
tongue, what it expects of every act, which looks it takes, and the changes of its own settings. The improver changes itself within this frame; it does not rewrite its program.

## Predictions

From the rehearsals d and g (ten chains on open quantities, [`results/development/README.md`](results/development/README.md)), between whose sizes those of this plan lie. Points are points of 100 at the purse of 100,000 units.

* **R3 holds in three to six of the eight chains**, so the claim holds. With two or fewer, or with seven or more, this prediction is wrong.
* R2 holds in at least six chains in each of the three rounds. Against `old` it hardly ever fails; where it fails it is against `more`, because there experience alone was as good as the change. At level 4 it holds in about half of the chains.
* Mind 1 finds out 20 to 32%, mind 2 is 12 to 22 points better than mind 1, mind 3 is 7 to 17 points better than mind 2, mind 4 is 1.5 to 6 points better than mind 3, and mind 5 is within 3 points of mind 4. The mind of birth finds out 4 to 9%, mind 5 between 57 and 66%.
* Against `once`: mind 2 between -3 and +13 points, and this comparison fails in one to three chains; mind 3 between +8 and +20; mind 4 between +6 and +17. One long generation with everything that a chain spends in five levels ends 6 to 15 points behind it.
* Where a chain fails R3, it is most often because mind 4 is too little better than mind 3 or mind 2 than `once`.
* **It comes to rest.** Mind 5 is 45 to 80 times as efficient as the mind of birth, but r is 0.3 to 0.6 for the first two rounds, 0.1 to 0.25 for the third and 0 to 0.2 for the fourth. No take-off.
* The nulls: `again` never passes; a change by lot passes in at most two of the 32 cases of R2 and the 24 of R1.
* In physics everything comes with the first level: 50% at birth, 67 to 74% with mind 1, and 67 to 77% with every later one.
* RSI-11's minds find out 45 to 60% of the quantities of at most ten variables with 100,000 units, mind 5 between 80 and 92%. Operon finds 2 to 10% of its 200 exactly.
* Of the answers that minds give, fewer than one in 500 is wrong.

## What will not be claimed

That R3 holds says that three improvers in a row, each made by the one before, were better improvers than the one that made them, in this world and this frame. It is no intelligence explosion: hypothesis 2 expects the opposite. The quantities were written down by people, the
values are exact, and the system may ask for any point; measurements have noise and nature does not answer every question. The sizes of levels and the place of the three rounds were chosen on open quantities so that the gates have a chance to hold; at other sizes, or two rounds later, they
would not (rehearsals e and f; hypothesis 2). The sealed quantities come from the same kind of models as the open ones and many are their relatives; they are other functions, not another science. Physics is the only field from outside, and no gate rests on it.

## Record of the runs

* **The registered run** (2026-12-23, 16:58 to 17:58 KST, commit `747486f`, workflow run 51281381595): every one of its 58 jobs ended well at the first attempt. Its outputs and its reading are in [`results/registered/`](results/registered/).
* **After the reading**, and without a number of the reading resting on them: the third part of `recheck.py` was rewritten, because Python refuses formulas with more than 200 brackets within each other; `pack.py` and `figure.py` were added.
* **What came out**: [`README.md`](README.md). R3 holds in two of the eight chains, so the claim holds by the rule above; the prediction of three to six chains was wrong.
