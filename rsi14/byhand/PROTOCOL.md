# The step by hand: what is measured, and how it is decided

Ordered by the owner (rsi6/OWNER_DIRECTIVE.md, Instruction 51): *Before building, play the perfect system yourself: open three shut kinds, one after the other. For each, measure what the system's own search would pay to find that change, with and
without the changes before it. If one opening does not make the next one cheaper to find, report that and stop: there is no leap in this frame.* A kind is **shut** if the rested chain finds none of it with 100 times the usual 100,000 units; **open**
when at least half of it is found with the usual units. Kinds that one and the same change opens count as one. If the world holds fewer than three shut kinds, the world is widened, not the rule.

This is the third version, written at 14:50 UTC on 2027-01-01. The first (e9318aa) was attacked by three reviewers who did not know of each other; the second (e27ca91) by a fourth who read their reports and it. What was known when the third was
written: the prices from nothing of all three kinds (about 1e10 to 2e11 units, by a core that has been repaired since), what the right programs cost in bits after every opening and in every setting (results/price_bits.json), and one trial of a price
after an opening (a total after a course, kept "own, once": 1.3e12). No other price after an opening had been measured. The run that had been started under the second version was stopped before its first one.

What the third version changes, and why:

* **What opens was measured before anything is priced** (results/openings.jsonl): every form on the whole of its kind, both chains. This showed a fault of the session's: "until z stays" was worked out badly for bodies that add something to z
  (32% of the levels found with `z + (w - F(z))`, 51% with `z * w / F(z)`). Repaired (core/change.c, `until_adds`): 54% and 52%. Only a form that opens half by itself counts as right (table below).
* **Course* and total* count as one kind** in what is decided ("follow": both take a rate for ever smaller h and add up small steps of it). The count by the letter (each change opens nothing of the other kind) is told beside it.
* **The setting *open* decides**: what was found is kept as a new symbol with the place of F open, and all symbols cost the same. That is what the order's BUILD says. In the settings *own* the price hangs on how often a program stands in the record and on
  what else stands there; they are told without a vote.
* **The best piece in hindsight**: of all pieces of what was found before, the one that makes the next kind cheapest, as the only new symbol. No way of keeping does better with one symbol: that is the perfect maker of symbols.
* **The other road to a level**, the one in the order's own example: raise the highest power of Q that a relation may hold, and add the symbol "the value at which this expression is nothing" (UNTIL z stays: `z + E(z)`). See below.
* Eight questions of every kind instead of three or four, the same in all arms, by lot from those of the 24 smallest on which most forms are found.
* Prices are also told in lives of a chain (500 million units) and in hours of a core.

## The kinds

Two chains that had come to rest (wide_1 after 552 million units, wide_2 after 852 million), up to 100 questions of every kind, 10,000,000 units each (results/shut_wide_*.json.xz). Nothing at all was found of

| kind | what is asked | shut |
| --- | --- | --- |
| level* | where does a substance settle, if the old symbols cannot say it (a polynomial of degree three or more, or powers that are no whole numbers) | 0 of 151, twice |
| course* | how much is there a time t after there was a, if the old symbols cannot say it | 0 of 100, twice |
| total* | how much goes through a process while the substance runs from a to b, if the old symbols cannot say it | 0 of 73, twice |

A change is a pair: an **act** makes a simpler question G out of the question F, a **symbol** says F's answer out of G's. By hand:

| kind | act | symbol |
| --- | --- | --- |
| level* | UNTIL z stays, from 1: `z + (w - F(z))`, or `z * w / F(z)`: the inflow at which the level is w | the same on G |
| course* | for ever smaller h: `(F(h) - v) / h`: how fast it starts | FOR the time w, from v: `z + h * G(z)` |
| total* | for ever smaller h: `F(v + h) / h`: how much goes through at v | FROM v TO w, from 0: `z + h * G(s)` |

None of the three opens anything of the other two kinds (0 of 480 tries; made again and saved later the same day, results/across.jsonl): by the letter of the rule they are three kinds. But course* and total* are near relatives, and count as one here.

**What the forms open**, percent of the whole kind found with 100,000 units (body first, in reading order; `g` is the answer with the other variable put at what follows):

| kind | form | wide_1 | wide_2 | both |
| --- | --- | --- | --- | --- |
| level | UNTIL 1 * z / w f z | 52.5 | 51.5 | 52.0 |
| level | UNTIL w * z / w f z | 52.1 | 51.4 | 51.8 |
| level | UNTIL 1 * z / f z w | 47.9 | 47.2 | 47.5 |
| level | UNTIL w * z / f z w | 46.8 | 47.0 | 46.9 |
| level | UNTIL 1 + z - w f z | 53.0 | 55.0 | 54.0 |
| level | UNTIL w + z - w f z | 54.8 | 55.7 | 55.2 |
| level | UNTIL 1 + z - f z w | 52.8 | 55.0 | 53.9 |
| level | UNTIL w + z - f z w | 51.2 | 52.8 | 52.0 |
| level | UNTIL 1 + z * h - w f z | 49.9 | 51.6 | 50.8 |
| level | UNTIL w + z * h - w f z | 52.8 | 53.0 | 52.9 |
| level | UNTIL 1 + z * h - f z w | 49.7 | 50.3 | 50.0 |
| level | UNTIL w + z * h - f z w | 49.7 | 52.3 | 51.0 |
| total | LIM / - f + w h f w h, FROM..TO from 0 + z * h f s | 46.6 | 51.6 | 49.1 |
| course | LIM / - f h v h, FOR from v + z * h g z | 57.3 | 60.0 | 58.6 |
| course | LIM / - v f h h, FOR from v - z * h g z | 58.2 | 60.3 | 59.2 |
| course | LIM / - f h f 0 h, FOR from v + z * h g z | 50.0 | 52.2 | 51.1 |
| course | LIM / - f 0 f h h, FOR from v - z * h g z | 50.5 | 52.4 | 51.5 |
| total | LIM / f + v h h, FROM..TO from 0 + z * h g s | 49.8 | 56.2 | 53.0 |
| total | LIM / f - v h h, FROM..TO from 0 - z * h g s | 49.8 | 56.6 | 53.2 |
| level | UNTIL 0 + z - w f z | 32.2 | 33.4 | 32.8 |
| level | UNTIL 0 + z - f z w | 5.1 | 6.1 | 5.6 |

So for a level `z + (w - F)` and `z + (F - w)`, also with a step h, and `z * w / F` count, from 1, 2, pi, w and v; `z * F / w` and all that start at nothing do not. All forms of a course and of a total in the lists count.

**The other road to a level.** In a relation between terms f(x) * Q^b the power b may be 0, 1 or 2, a set holds up to ten terms, a relation that closes up to seven. If b may be 3, most levels that are polynomials (87 of the 151) have such a relation, and
what is missing is a way to say Q out of it: "the value at which this expression is nothing", UNTIL z stays: `z + E(z)`, six symbols instead of eight, and it is tried on the relation, which costs little, and not as an act on the question. It counts as a
change of its own kind of price if with it at least half of the polynomial levels are found with the usual units. Price: every limit that the order names raised by one step (powers of Q, terms, sets, values, functions of x), each tried with the purse of one
try, and then the symbols, from cheap to dear, on each relation that closes. What it leaves behind in the setting *open* is the symbol `z + (.)`.

## What the session gives and the search does not find

The language (below); four ways of running a loop; that a limit "for ever smaller h" and a loop with ever more steps are extrapolated; that "until z stays" is found by the false position and between two values, whatever the body; that an act asks F at
another value of one variable; that an act is dropped if what it makes no longer answers to a variable that the act does not name (a symbol could not bring it back); the purse for a try. All arms share them.

    F(e)      the question, or the answer to G, with one variable put at e          w  the value of that variable      v  the value of a second one
    z  the running value      s  the clock      h  a small step      0 1 2 pi      + - * / neg inv sq sqrt exp log sin cos tanh asin
    ways of running, always on top: LIM, for ever smaller h | UNTIL z stays, from a start | FOR w, from a start | FROM v TO w, from a start

24 symbols and the four ways. Programs that are the same function are one program (core/change.c, byhand/programs.c).

**Only programs with a loop or a true limit are looked for** (added at 14:00 UTC, still before any price was measured, after all programs of four symbols had been tried to see that the search works): a program without one, as an act, holds a variable at
a number or takes the question at a few places, and as a symbol it puts these together again. That is what the rules of the system do already, and it cannot say what the old symbols cannot say. Three quarters of what was "answered" in that trial were
questions with a variable held at 0, 1 or 2. A body with h that has a value at h = 0 is no limit and left out for the same reason.

## The search, as it is really run (core/price.c)

Eight stuck questions of the kind, by lot from those of the 24 smallest on which at least half of the forms are found with the purse of one try (results/price_forms.json); the price is worked out for each. Programs from cheap to dear, in the order of what it costs to write them; every program with every choice of the variables that it names. A try of an act: 16 values of G (every value of
F that is asked for is paid), the tests above, then an inquiry into G with 12,500 units. When one is answered: programs as symbols on that answer, from cheap to dear, until one gives back the 16 values of F; if none does up to the cost at which the
search for acts stands, the search goes on. A pair counts as the change if with it at least half of the kind is found with the usual units.

price(i | S) = the units of all tries up to the right pair, when the changes of the kinds S were found before. Of programs that cost the same the order is by lot: the mean over the lot is worked out and not drawn.

Many acts are answered and still wrong: the question held at a place is simpler, but the answer does not come back from it. The system cannot know that before it has looked for a symbol in vain. So every answered act before the right one is charged with
symbols too. A symbol is tried roughly first (a few steps, off by less than a hundredth) and then to the end. The program of an act is itself tried as a symbol as soon as the act is answered.

**The order, exactly** (written down at 14:12 UTC, when the code had been tried on one case, a total after a course in the setting *own, once*, 1.3e12 units): cost by cost. At each cost first the new acts of that cost, each answered one with the symbols that
cost less; then the symbols of that cost on everything that was answered so far. If the right act was met at a lower cost and only its symbol is waited for, the symbols of that cost come first. The same in all arms; it is the cheaper of the two orders in each case.

**What is run and what is counted.** All programs of up to six symbols are really tried on one question of every kind (4,743 programs, about 27,000 tries each). For a price, the lists of the language are made in full, and programs drawn by lot from them are
really tried, as acts with every choice of variables, and as symbols on the wrong answers that came out; units and shares from the tries, numbers from the lists. Where a list up to the right pair is too long to be made (25 million functions), the price is a
lower bound: what the programs cost that are certainly cheaper than the right pair. The right pairs are looked up in the lists, in every spelling and in the forms that say the same (f and -f of a rate; every program that stays where F(z) = w). Each form has been tried on all 24 questions.

## How what was found is kept

Which of the right pairs was found before is by lot too: up to four histories, all combinations of the two forms of a course and of a total, each with another form of a level; the middle of them counts.

* **open** (this decides): every program found is kept as a symbol whose part that holds F is open ("z + h * (.)", "((.) - v) / h"); all symbols cost the same.
* **best piece** (the most that one symbol can do): see above.
* **own**: the rule by which the system learns its tongue now (rsi11/tongue.py), on a record of the programs of the changes that were found, each three times, as the system enters a sentence that it found again and again (rsi14/learn.py). Pairs of
  symbols that shorten the record become new symbols with open places; the costs are read off the record. Also each once, and each twelve times (rules are entered 2 to 12 times). *Open* and *own* together.

Without anything found before, all symbols cost the same in every setting.

## How it is decided

The order is the one that the search itself takes: first what is cheapest from nothing, on whichever road; then always what is cheapest given that. The other order is priced too and told.

**A. Does one opening make the next one cheaper to find?** "Next" is the next kind by the strict count: after a level a course or a total, after a course or a total a level. Yes, if in the setting *open* it costs at most a third of what it costs from
nothing, in the middle of the eight questions and in at least six of them, and if programs by lot, as long and with the same way of running, in the place of those that were found, do as well in at most one of 20 draws. No, if it costs more than a third; the
no is firm if the best piece in hindsight does not reach a third either, or does not reach it more often than the best piece of programs by lot. Is the next kind still shut when its turn comes (0 found with 10,000,000 units, with the changes before it in
place, and with a change inside a change allowed)?

**B. Could the perfect system pass?** PASS asks that each kind is opened *for fewer units than the one before*. Is price(first) > price(second, given the first), and so on, in the order that the search takes?

* A no: one opening does not make the next one cheaper. It is reported and RSI-14 stops, as ordered.
* A yes, B no: the next one is cheaper than it was, but not cheaper than the one before. The perfect system cannot pass. Nothing is built, and that is reported as it is.
* Both yes: this world holds two kinds by the strict count, so it is widened first, by a rule that is fixed beforehand, until it holds a third one; then the plan.
* Yes only with the piece chosen in hindsight, or only in the other order: told to the owner as it is; nothing is built before the answer.

Expected by the one who writes this: about one symbol is saved, whatever was opened before, so the next one is three to ten times cheaper in the setting *open* and about as dear as before or dearer in *own*; B fails, because the cheapest kind comes first and
the next one costs a thousand times more on the other road, or about the same on this one.

## A correction of how a price is worked out (15:45 UTC, when twelve prices after an opening had been seen)

Nothing above is changed: not the kinds, not the settings, not the order, not the rule. What is changed is the arithmetic from the tries to a price.

* **The fault.** Of all programs up to the right pair a sample was tried, and one rate (units a program, and how often a program is answered and wrong) was taken for all of them. But 18 of 19 of them cost as much as the right pair, and the short ones
  are answered more often. Where the search never comes to the long ones, as from nothing with the symbols first, the price came out too low, and "after" against "from nothing" too high. So the fault leaned towards *no*.
* **The repair** (byhand/price.py, `price`, `orders`): the programs that are cheaper than the right pair and those that cost the same are two classes, each tried by lot by itself, as acts and as symbols. Of several right acts that were answered each
  is charged with symbols. Both orders of search are worked out; the cheaper one counts in every arm, as written above. rsi14/tests/test_byhand.py plays the search out step by step on small cases and finds the mean of what it pays at the formula.
* **What had been seen by then**, by the first arithmetic (results/arms_one_rate.jsonl, results/first_prices.json), as times of the price from nothing: after the other road a level 0.08, a course 1.06, a total 2.29; after a course a level 0.48, a total
  2.5; after a total a level 0.37, a course 0.14. None of these numbers is used.
* **Draws.** What is tried is drawn by lot three times where it decides (from nothing; after the other road), once elsewhere. Every question against itself: the middle over the draws, then over the histories; then the middle of the eight questions.
* **Two pieces in hindsight**, told without a vote: a pair is two programs, and the one best piece shortens but one of them, so it is no bound for a system that keeps more than one. The setting *two pieces* keeps the two that help the next kind most,
  chosen with its right pair in view.
* The arms (byhand/arms.json, 67 of them) run on GitHub-hosted runners from the commit that holds this text, one arm a job (.github/workflows/rsi14-byhand.yml), with the rested chain wide_2.
* **A second run** (16:10 UTC, when 35 of the 67 arms had been seen; byhand/arms_2.json, the same commit): more draws where it decides, because two draws of the same price differ by up to 3.5 times (a total from nothing: 4.9e10 and 1.4e10); and the
  settings without a vote for every step along the order that the search takes, because how what was found is kept turned out to matter more than the one writing this had thought: a level after a course costs 0.4 of its price from nothing in the
  setting *open* and 0.01 with the right two pieces. *Open* decides, as before.
* **A third run: wrong answers are counted, not drawn** (16:47 UTC, when 93 of the 119 arms had been seen; byhand/counted.py, byhand/arms_3.json). Three reviewers attacked the arithmetic, the other road and the verdict while the first two runs went on.
  The one of the arithmetic found why two draws differ so much. A price hangs on how many acts are answered and wrong, because each is charged with a billion units of symbols. They are rare, and most draws of 200 to 1,500 programs hold none. The middle
  over three draws is then too low, and most of all from nothing, where a wrong answer costs most: the fault leans towards *no*. How the draws are put together moved the number across the line: after the other road a course cost 2.1 times its price from
  nothing by the rule above, 1.1 with the draws pooled on every question, 0.38 with wrong answers pooled over the eight questions too; a total 1.4, 0.61 and 0.51.
  In the third run every limit and every loop in which F stands still ("until z stays: F(0) - z") is tried on every question; nearly all wrong answers are of these two sorts. Loops in which F moves are still tried by lot. The formula of a price, the
  order, the settings and the eight questions are the same.
  **This count decides A**, in the setting *open*, for the list of programs as it stands (*all*), instead of the draws. Three more prices come out of the same tries and are told beside it: without the loops in which F stands still (*real loops*: they
  hold the question at a place, which is the reason given above for leaving out programs without a loop, and came into the list by a fault of the session's); with the same simpler question charged with symbols only once (*asked once*); and both. If these
  do not lie on the same side of a third as *all*, that is told, and the answer to A is not called firm. B stays as it is.
  What had been seen of this count when it was written down: two totals after the other road (1.5e10 and 1.6e11 units) and one from nothing (1.3e10).
* **The third step, counted the same way** (17:01 UTC; byhand/arms_4.json). By the letter of the order level, course and total are three kinds, and it asks for the price of each with and without those before it. So the last one is counted too: a course after
  the other road and a total, and a total after the other road and a course. It has no vote, because the two are near relatives and count as one kind in what is decided. Of the third run one arm was in by then (a course after the other road, one question:
  3.4e11 units). Also tried by then, on the computer of the session: the symbol of the other road as the search finds it, instead of the session's routine for a root (byhand/powers.py); whether any relation at all closes for a course or a total
  (byhand/relations.py); and what an act must cost at the very least (byhand/floor.py).

## Said after the outcome (18:00 UTC), when the write-up had been reviewed

No rule is changed by this.

* The times told above for four changes lay two to five minutes after the commits that brought them; they are corrected to the commits.
* A life of a chain: the registered tests of RSI-13 gave a chain 902 million units along its way, not 500.
* In the third run every limit and every loop in which F stands still was tried for a course and a total. For a level, which has no vote there, those as dear as the right one were drawn by lot (18 to 38 percent of them).
* Both rested chains carry the two kinds of acts that the lab of this line had added (rsi14/lab): relations between terms, whose highest power the other road raises, and relations between questions. They belong to what the session gives.
* Six totals were taken out of the kind after the census and before any price: the old symbols can say them, and the rule had sorted them wrongly. Four of them had been found; results/shut_wide.jsonl still counts them.
* A third kind was looked for before any price was known: 573 courses under an inflow that fades (rsi14/data/dose.json.xz). The change that the session made for them by hand opened none of 200 and was dropped.
* Told above without an output that was kept: the trial of all programs of up to six symbols and what three quarters of its answers were; the 32 and 51 percent before the repair of "until z stays"; the trial price of a total after a course, 1.3e12; and the trial of the change for the third kind. Nothing is decided by them.
* The prices of the other road hold a flat charge of 200,000 units for the trial of what was found, which is not said above, beside the 50,000 for the four other limits. The prices on the questions hold none.
