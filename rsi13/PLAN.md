# RSI-13: is it the frame that holds it back? The registered test

Written on 2026-12-24, 3:05 (KST), after the development recorded in [`results/development/README.md`](results/development/README.md) and before any run of this plan. The code that runs it is the code of the commit that adds this
file; the runs are made from that commit. It answers instruction 49 of `rsi6/OWNER_DIRECTIVE.md`. The gates are those of instruction 35, the decision rules those of `rsi6/RESEARCH_PLAN.md`, section 14.

## What is tested

RSI-12 improved what it improves itself with, three rounds in a row in two of eight chains, and came to rest at 62% of the sealed quantities. Its README said why: the kinds of things that it can do with a question were the session's, and it cannot add one. RSI-13
opens the frame at this place. **Whatever the system finds out becomes something that it can do from then on:** see that a question is this again, whatever its variables are called. What it can do is then no longer a list that the session wrote; it grows with
everything that it finds out, from nothing to some twenty thousand such acts. [`README.md`](README.md) says how that works.

A **mind** is what finds quantities out: a tongue, a library of rules, what it expects of every act, and now its memory. An **improver** is a mind that explores, 21 settings by which it explores and learns, and its notes about changes of these settings. At level g improver g
starts from mind g and everything known so far, and makes mind g + 1 and improver g + 1. **Round g** is this pair of questions:

* **R2(g)**: is improver g, which improver g - 1 made by its own edit to itself, a better improver than improver g - 1?
* **R1(g + 1)**: is the best that improver g made, mind g + 1, a better mind than mind g?

There are four kinds of chains. They differ in nothing else, neither in units nor in tries, seeds or panels:

| | in the whole world of life | in a sixteenth of it |
| --- | --- | --- |
| **remembers what it finds out** | `open` | `open-small` |
| **does not** | `closed` | `closed-small` |

**The hypotheses.**

1. **Recursive self-improvement, by gate R3**: three rounds in a row hold along one chain.
2. **The frame held it back.** With the same units the open system finds out more than the closed one.
3. **Now it is the world that holds it back.** What the open system comes to is higher in the whole world than in the small one, and by more than for the closed system.
4. **It comes to rest again.** What a round brings, for what it takes, falls below what would be needed for the growth to feed itself.

Hypothesis 3 has a history. In development the session gave a grown mind, instead of its own memory, the forms of all parts of all published formulas of the world of life, which the system never gets. That brought it one point. So the open system seems to have taken from its world nearly all that a memory can take from it.

## The world

The same as in RSI-12 ([`../rsi12/data/SOURCES.md`](../rsi12/data/SOURCES.md)). 6,878 distinct quantities of the 691 curated models of BioModels are open. Three quarters of them by model (5,173) are the *world of life*: only there does the system explore. The *small world* is a sixteenth of it, whole models drawn by lot. On the
1,705 others the system looks at the minds that it made, and the examiner judges tries.

The panels of the gates are **sealed**: 7,994 quantities of 586 models that are not curated, in nine parts by model. Parts 0 to 5 are panel S1 (5,330 quantities), parts 6 to 8 panel S2 (2,664), the same for all chains and levels. They have been read once before, by the programs of RSI-12's registered run; what the session knows of them are the shares in
that run's reading. Nobody has read a formula of them, no search was run on them since, and `world.sealed` refuses them without `RSI13_REGISTERED=1`. None of them is the same function as a curated one, but many are relatives: 40,298 quantities had been left out because they were the same. A memory
of wholes lives on that, and the plan says so: what is tested is whether a system gets further that keeps what it finds, in a world where things come back.

A quantity counts as found out if the answer gives its value at 126 or more of 128 fresh points to one part in 100,000 (of the value, or of a hundredth of its usual size where it is smaller than that). A *unit* is one elementary operation on a list of 16 values; asking for 16 values costs 64 units, beginning a search 2,048, and to look something up in the
memory is paid like everything else: 16 values for each place whose print is needed, and one unit for every operation of a form that is tried. A unit takes about 0.1 microseconds. The purse is 100,000 units a quantity.

## The runs (fixed)

[`runs/registered.json`](runs/registered.json) names all numbers. The runs are made on GitHub-hosted runners by `.github/workflows/rsi13-runs.yml`, started by pushing this commit as the branch `rsi13/run-registered`. A job that fails for a reason outside the code is run again with the same arguments. If the code fails, the run is void
and the repair, with a failing test first, is recorded here before the next one. After this commit the session changes neither minds nor improvers.

**Chains.** Eight open and eight closed ones, seeds 101 to 108; four of each in the small world, seeds 101 to 104. Five levels: at level g = 0 to 4 every try explores with 2, 10, 40, 150 and 700 million units. A level has 96 tries: 32 *at work*, with the settings of the improver, and 64 *on itself*, with settings drawn near them.
The improver looks at every new mind with the purse of the exams, on 30, 60, 200, 300 and 300 quantities, and once more, on 60, 100, 150, 150 and 150 others, at the best eight; the best one is kept.

**The tries of R2**, for the open chains. From the snapshot of level g (its mind and archive), at g = 1 to 4, 96 fresh tries each, all judged by the examiner on the same 1,250 quantities:

| Side | Improver | Units a try |
| --- | --- | --- |
| `new` | improver g | those of the level |
| `old` | improver g - 1 | the same |
| `more` | improver g - 1 | those, and a 96th of all units that level g - 1 took, tries and looks: what making improver g cost |
| `again` (levels 1 to 3) | improver g, other seeds | those of the level |
| `by lot` (levels 1 to 3) | improver g - 1 after a change of the same size by lot: as many rules more and as many forms more, of the same shapes with their symbols dealt out by lot; the settings as far away in a direction drawn by lot | those of the level |

**One generation** (`once`), for g = 2 to 5, for the open chains: the improver of birth gets everything that the chain had spent by level g, tries and looks, for a single level: 96 tries, looked at in the same way and paid for in the same way. It has a memory too.

**Exams.** Every mind of every chain on all sealed parts, and on the laws of physics and dynamics, with 100,000 and with 1,000,000 units a quantity.

## The gates (fixed; `read.py`)

* **R1(g)** holds if mind g finds out at least one point (1%) more of S1 than mind g - 1, and at least one point more than `once`, both by the paired exact test, corrected; and if both comparisons come out again on S2, at least one point and p at most 0.05. If the first side took more than 1.1 times the computing time, the second side's purse is raised by
  that ratio before they are compared.
* **R2(g)** holds if a larger share of the tries of `new` beats the parent, mind g, than of the tries of `old`, and than of the tries of `more`, both by Fisher's exact test, corrected. A try beats the parent if it finds out at least so many quantities more among the 1,250 as half of the chain's own 32 tries at work on that level do, and never fewer than
  12.5 (one point). That bar is known before any try of the gate is made.
* **R3** holds in a chain if three rounds in a row hold. There are four, so rounds 1 to 3 or rounds 2 to 4. **Recursive self-improvement is claimed if R3 holds in at least two of the eight open chains**, the rule of RSI-12's plan, and how many it is will be said with it.
* **Hypothesis 2** is claimed if the last mind of the open chain is better than the last one of the closed chain with the same seed, by at least one point and corrected on S1, and by at least one point and p at most 0.05 on S2, in all eight pairs.
* **Hypothesis 3** is claimed if in at least three of the four seeds with chains in the small world two things hold: the last mind of the open chain in the whole world is better than that of the open chain in the small one, and the difference is larger than the same difference for the closed chains. For the second, every quantity gets
  (open - open-small) - (closed - closed-small), with 1 for found out and 0 for not, and the test asks how likely a sum so far from 0 is if each of these could as well have had the other sign. Both corrected on S1 and at 0.05 on S2, both by at least one point.

**Correction.** All tests are two-sided. The 144 deciding tests (in each open chain and round two for R2 and two for R1 on S1; one a pair for hypothesis 2; two a seed for hypothesis 3) form one family with the 121 deciding tests of the protocols RSI-7 to RSI-12, each of which counts as if it stood before these: Holm's
procedure at 0.05, so the smallest p has to be below 0.0002. S2 is a second hurdle and no second chance, so it is not corrected. Beside every test on quantities stands one in which whole models, not single quantities, are the witnesses; it does not decide.

**Can the gates fail?** R1 is also run on mind g against itself under another seed and on mind g - 1 after a change by lot, R2 on `again` against `new` and on `by lot` against `old`. How often they pass is reported with the gates. If a gate passes one of its two nulls in more than a tenth of the cases at the level that the
smallest p has to reach, that gate is void.

**Coming to rest** (hypothesis 4). The efficiency of a mind is how many units it takes until it has found out 30% of all sealed quantities, compared with the mind of birth. For every round, r is the growth of the efficiency over the growth of all effective units spent so far, both in logarithms; a unit counts as many times as the explorer is more efficient than
at birth. With r at 1 or above, rounds of the same size would come faster and faster by themselves. That is a take-off, and it is claimed if the mean of the last two r is at least 1 in every open chain.

**Reported without a decision:** the open and closed chains beside the 62.3% to which RSI-12 came on the same quantities with the same purse (there with 123 million units along the chain, here with 902); every mind at both purses, by the number of variables, in physics as well; the units and the time of every level; what the chains found, how often each
form was known again, and what they changed about themselves.

## What the system did not make itself

The session made, with the open quantities in view: everything that RSI-12's plan names in this place, and now the memory: that a whole is kept as a form, what its print is, how places are told apart, that a form is looked up before anything else is tried. It also decided what an improver wants a mind to be: one that finds out as many
quantities as possible with the purse of the exams. What the system makes is every form in its memory, every rule in its library, every concept and every cost in its tongue, what it expects of every act, and the changes of its own settings. So the *number* of things that it can do is its own now; the *kinds* are still the session's.

## Predictions

From the rehearsals c and d (twelve open chains on open quantities, [`results/development/README.md`](results/development/README.md)) and from what came after them: the way in which a mind is made was mended at two places, so the system of this plan has not been rehearsed as such, and level 4 is larger than it was there.
Points are points of 100 at the purse of 100,000 units.

* **R3 holds in two to five of the eight open chains**, so hypothesis 1 holds, most often by rounds 2 to 4.
* R2 holds in at least six chains in rounds 2 and 4 and in at least five in round 3, but only in three to six in round 1. Where it fails, it is against `more`: at the first levels, units bring as much as a better improver.
* R1(2) fails against `once` in two to six chains, because one long generation has a memory too. R1(3) and R1(4) hold in at least six chains each, R1(5) in three to six: by then there is little left to learn.
* The mind of birth finds out 22 to 33%, mind 1 40 to 52, mind 2 57 to 68, mind 3 67 to 77, mind 4 71 to 81 and mind 5 73 to 84% (means of the open chains). One long generation with everything that a chain spends ends 2 to 8 points behind mind 5.
* The closed chains end at 62 to 71%. **The open system is ahead in all eight pairs**, by 5 to 14 points in the mean, so hypothesis 2 holds.
* In the small world the open system ends at 60 to 71%, 6 to 17 points lower than in the whole one; the closed one loses 0 to 8 points. **Hypothesis 3 holds**, in three or four of the four seeds.
* **No take-off**: r is 0.5 to 1.2 in the first round, where the first rules are found, and below 0.25 in the three others.
* The nulls: `again` never passes; a change by lot passes in at most two of the 24 cases of R2 and in at most three of the 40 of R1.
* In physics nothing is gained by all of it: 77% at birth, 68 to 82% with every later mind.
* Of the answers that minds give, fewer than one in 500 is wrong.

## What will not be claimed

That R3 holds says that three improvers in a row, each made by the one before, were better improvers than the one that made them, in this world and this frame. It is no intelligence explosion: hypothesis 4 expects the opposite. That the open system finds out more in a world where pieces come back says nothing about a world where they do not;
physics is reported for that reason, and no gate rests on it. The quantities were written down by people, the values are exact, and the system may ask for any point. The sizes of levels, and how an improver looks at its minds, were chosen on open quantities so that the gates have a chance to hold; at other sizes they would not.

## Record of the runs

* **The first run is void** (2026-12-24, 3:05 to 4:00 KST, commit `3852b04`, workflow run 51402170501). The code failed: the chain `open-small` 102 ended at level 0 because a study within a study shared a row of the record with it ([`results/development/README.md`](results/development/README.md)). The run was stopped before any
  exam had begun, so no sealed quantity was read. The tests `test_a_trial_within_a_trial` and `test_a_study_within_a_study` failed first, then the core was repaired. Nothing else was changed: hypotheses, sizes, seeds, gates and predictions are those from before the first run. The repair changes what the open chains learn from; the predictions do not know that.
* **The second run** (2026-12-24, 4:08 to 7:17 KST, commit `ff559a8`, workflow run 51414950067): all 89 jobs came to their end. Its outputs, their reading and its re-check are in [`results/registered/`](results/registered/). By the rules of this plan:
  * **Hypothesis 1 is not claimed: gate R1 is void.** All comparisons of three rounds in a row hold in five of eight chains, but a change by lot passes R1 in 9 of 40 cases, more than a tenth (seven of the nine at level 1, where the mind before knows no rule at all). The program that read the run had left this rule out and printed the claim; the session found
    that when it held the reading against this plan. Since then `read.py` applies the rule and `recheck.py` counts it again, each with a test that failed first. A second protocol, [`PLAN_2.md`](PLAN_2.md), tests hypothesis 1 with new chains.
  * **Hypothesis 2 holds**: the open system is ahead in all eight pairs, by 3.1 points on S1 and 3.3 on S2.
  * **Hypothesis 3 does not**: in two of four seeds, where three were asked for.
  * **Hypothesis 4** came as expected: r is 0.58, 0.12, 0.09 and 0.03; no take-off.
