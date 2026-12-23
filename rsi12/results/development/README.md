# How RSI-12 came about, with what failed

Everything here was made on the curated quantities, which were open to the working session. None of it is a result. The times are Korean time on 2026-12-23. The numbers of the prototype come from a program outside the
repository that no longer exists in that form; the numbers of the labs and rehearsals come from hosted runs of this branch, whose outputs GitHub keeps for 90 days (run numbers below).

## The idea

RSI-11 came to rest because its steps were the session's: it could learn which of them pay, but not make one. Here the finder of laws is turned on its own questions. If something made of the quantity, of one
variable and of the quantity with that variable held at a place stays the same when a variable changes, then the quantity is `h(G, x, parts)` with `G` what stays the same, and the question has fallen apart into questions with
fewer variables. The search that finds laws finds such things as well: what stays the same is an expression in which the quantity stands once. So a step is no longer given; it is found, kept and used again.

## The prototype, 10:00 to 12:50

| What | What came of it |
| --- | --- |
| Rules written by hand, to see how far the frame reaches | 80% of the quantities with 4 to 10 variables without any search |
| Rules found by the system, order of acts learnt from what they had saved | 28% to 60%, then 78% of the quantities at a purse of 1,000,000, within 10 to 25 seconds of computing. No wrong claims among 300 |
| More experience | made it **worse**: the library filled with needless rules (100 rules: 43%, 10 rules: 64%). Cure: studies, in which every known rule is tried on one variable of a question drawn by lot, and a library chosen from them by what a rule adds to the others |
| One order of rules for questions of all sizes | a rule that is good for small ones spoilt the large ones. Now one for every size |
| Statistics gathered while following the mind's own order | whole generations moved together, up or down. Cure: rules, sentences and looks are tried out of turn on questions drawn by lot |
| A hundred times the experience at a larger purse | collapse from 85% to 31%: the rule `x/(1 + G)` holds wherever `G*x` holds, leaves an ugly question, and stood first. Cure: what a rule leaves is valued by how questions that came about in that way went |
| Units shared out among the parts of a question | nothing gained; dropped |
| A second choice when a part cannot be found out, answers remembered within an inquiry, nothing asked twice for money, habits by where a question came from | 62% to 72% at the same purse |
| My own rules put into the library | nothing gained: its own were as good |

After all of this the growth ended at the same height whatever the experience: not the experience but the learner was the limit. So the improver was given the settings of its own learner to change.

## The labs (hosted runs, 13:15 to 14:00)

* **Levels without a change of settings** (run 51243697458, three seeds, from 2,000,000 units, three times as many at every level): 14.8, 43.8, 53.4, 62.6, 66.3, 69.3% of 800 open quantities at a purse of 300,000. New explorers were better than old ones at every
  level, but less and less so. Doubling instead of tripling made neighbours too alike to tell apart; settings inherited as the mean of the best quarter, at three widths, were not steadier than none.
* **One setting at a time**: how much the area under the purse curve moves if one of the 20 settings is moved by one unit (thousandths; a single try varies by 11 to 16):

  | Setting | Level 1 | 2 | 3 | 4 |
  | --- | --- | --- | --- | --- |
  | `doubt` down | +21 | +26 | +9 | +7 |
  | `curious` up | +18 | +12 | +5 | +7 |
  | `purse` down | +15 | +9 | +1 | +5 |
  | `near_size` up | +13 | +13 | -15 | |
  | `small` up | +13 | +5 | +5 | |
  | `wait` down | +3 | +10 | +5 | +5 |

  There is something to gain, several settings share it, and no single try shows it. Hence notes on all tries and a regression over them (`improver.py`). The session knew this table when it wrote the
  improver; the improver does not have it. It starts from the first guesses of the session, which were left where they were.
* **Joins**, two variables that matter only together, were added as a second kind of thing to find. They bring the early levels forward and leave the height at the end as it was.

## The rehearsals (hosted runs; seeds that the registered run does not use)

* **a** (run 51250796657): the self-made changes of the settings go the same way in all four chains. But from the third level on minds got worse. The cause was a fault in the core: in a study the first rule of a family
  paid for finding out which variables matter, and the others looked it up for nothing, so needless variants such as `(1 + G)*x + Q[0]` seemed three to five times cheaper than the plain rule and took its place. The failing test was
  written first (`test_a_study_charges_a_rule_as_if_it_were_alone`).
* **b** (run 51254681595), after the repair: minds no longer get worse; they come to rest after four levels at 60 to 64% with 100,000 units. The second mind of a chain is hardly better than one long generation,
  because at the first levels looking at the tries took more than making them. At a purse of 100,000 the differences between levels are larger than at 300,000.
* **d** (run 51260148790): cheaper looks, twice as many tries on itself, and the long generation pays for its own looks. New improvers were better than old ones at levels 1 to 3 in all four chains, and minds 2 and 3 better than those before and than one long generation;
  but mind 4 was only 1.6 to 4.1 points better than mind 3, because by then the chain was nearly at rest. The share of tries that beat the parent *by a significant margin* reached 95% for the old improver too when it was given more units, where growth is fast, so that it could not tell
  the two apart there; hence the bar at what half of the chain's own tries reach.
* **e** (run 51267056657): smaller levels, six chains. The first round no longer pays for itself: mind 2 was not better than one long generation in two chains of six, and improver 0 with everything on top was as good as improver 1 in two. The null by lot stopped its jobs with an error (repaired, test first).
* **f** (run 51271269814): still smaller levels, looks at small quantities only at the first two, and the three rounds later in the chain. Worse: with noisier notes the first change of itself brought nothing in two chains, and the last round fell into the rest. (The null by lot failed once more, for another reason; repaired, test first.)
  What decides about the first round is how good the notes are; what a chain has reached depends more on how often it has changed itself than on the units.
* **g** (run 51273864496, commit `9386883`): the looks of d, more tries on itself, a small level 2, so that three rounds lie between birth and rest. By the rules of the plan and at the size of its panels, about two of the six chains would pass all three rounds. Two of the others fail because one long generation was as good as
  mind 2, and two because the old improver with everything on top was as good as the new one: where level 2 is small, it has 2.6 times the units. In d, with a larger level 2, R2 held at all three levels in all four chains.

Rehearsal c was not run. The sizes of the plan lie between those of d and g; they were not rehearsed as such. The sizes of the levels, the looks, the bar of R2 and the place of the three rounds were chosen on these runs, that is, on open quantities, and so that the gates have a chance to hold; the
plan says so. The sealed quantities had no part in it. [`rehearsals.json`](rehearsals.json) has the numbers of d, e and g, chain by chain.

| At a purse of 100,000 units | d (4 chains) | e (6) | g (6) |
| --- | --- | --- | --- |
| units of the levels 0 to 4, in millions | 2, 5, 12.5, 31, 78 | 1.5, 3.5, 8, 18, 42 | 2, 5, 6, 30, 60 |
| found out by the minds 0 to 5, % of 800 open quantities, mean | 5.6, 25.2, 44.1, 57.4, 60.2, 61.8 | 5.6, 25.5, 39.7, 54.6, 58.7, 60.7 | 5.6, 26.6, 44.1, 55.8, 60.0, 61.8 |
| found out by one generation with as much as levels 0-1, 0-2, 0-3, 0-4 took, mean | 36.3, 40.5, 48.8, 50.0 | 34.1, 40.8, 44.3, 51.3 | 37.5, 41.8, 48.1, 52.5 |

Going back to quantities that had failed (30, 60 or 90% of the exploring) was tried after rehearsal b and did not help: 0.328, 0.326 and 0.313 of the area against 0.337.
