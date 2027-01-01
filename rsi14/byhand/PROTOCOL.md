# The step by hand: what is measured, and how it is decided

Ordered by the owner (rsi6/OWNER_DIRECTIVE.md, Instruction 51): *Before building, play the perfect system yourself: open three shut kinds, one after the other. For each, measure what the system's own search would pay to find that change, with and
without the changes before it. If one opening does not make the next one cheaper to find, report that and stop: there is no leap in this frame.* A kind is **shut** if the rested chain finds none of it with 100 times the usual 100,000 units; **open**
when at least half of it is found with the usual units. Kinds that one and the same change opens count as one. If the world holds fewer than three shut kinds, the world is widened, not the rule.

This is the second version. The first (e9318aa) was attacked by three reviewers who did not know of each other, before any price was measured. All three said that with it neither a yes nor a no would be believable. What changed after them: the search is
really run wherever it can be; found programs are kept with open places, by the system's own rule; the order of the openings is not chosen but follows from the prices; a margin; programs by lot as a control; what was given by the session is named. The
reviewers counted programs themselves, by other rules than the ones below, so what comes out is not wholly unknown to the one who writes this: after one opening a kind that is its near relative was cheaper in their counts, a kind that is not was
between 2 times dearer and 40,000 times cheaper, depending on how what was found is kept. That is why this is fixed here first.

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

None of the three opens anything of the other two kinds (0 of 480 tries): by the letter of the rule they are three kinds. But course* and total* are near relatives: a loop "follow" whose start, end and rate are all open could say both, and the
reviewers would count them as one. Both counts are reported.

## What the session gives and the search does not find

The language (below); four ways of running a loop; that a limit "for ever smaller h" and a loop with ever more steps are extrapolated; that "until z stays" goes by the secant and not over to the other side of nothing at one go; that an act asks F at
another value of one variable; that an act is dropped if what it makes no longer answers to a variable that the act does not name (a symbol could not bring it back); the purse for a try. All arms share them.

    F(e)      the question, or the answer to G, with one variable put at e          w  the value of that variable      v  the value of a second one
    z  the running value      s  the clock      h  a small step      0 1 2 pi      + - * / neg inv sq sqrt exp log sin cos tanh asin
    ways of running, always on top: LIM, for ever smaller h | UNTIL z stays, from a start | FOR w, from a start | FROM v TO w, from a start

24 symbols and the four ways. Programs that are the same function are one program (core/change.c, byhand/programs.c).

**Only programs with a loop or a true limit are looked for** (added at 14:00 UTC, still before any price was measured, after all programs of four symbols had been tried to see that the search works): a program without one, as an act, holds a variable at
a number or takes the question at a few places, and as a symbol it puts these together again. That is what the rules of the system do already, and it cannot say what the old symbols cannot say. Three quarters of what was "answered" in that trial were
questions with a variable held at 0, 1 or 2. A body with h that has a value at h = 0 is no limit and left out for the same reason.

## The search, as it is really run (core/price.c)

One stuck question, drawn by lot from the 24 smallest of its kind on which the right pair is found with the purse of one try (16, 16 and 17 of the 24: results/price_forms.json; if it were another one, the next question would have to be taken, in all arms alike). Programs from cheap to dear, in the order of what it costs to write them; every program with every choice of the variables that it names. A try of an act: 16 values of G (every value of
F that is asked for is paid), the tests above, then an inquiry into G with 12,500 units. When one is answered: programs as symbols on that answer, from cheap to dear, until one gives back the 16 values of F; if none does up to the cost at which the
search for acts stands, the search goes on. A pair counts as the change if with it at least half of the kind is found with the usual units.

price(i | S) = the units of all tries up to the right pair, when the changes of the kinds S were found before. Of programs that cost the same the order is by lot: the mean over the lot is worked out and not drawn.

Many acts are answered and still wrong: the question held at a place is simpler, but the answer does not come back from it. The system cannot know that before it has looked for a symbol in vain. So every answered act before the right one is charged with
symbols too. A symbol is tried roughly first (a few steps, off by less than a hundredth) and then to the end. The program of an act is itself tried as a symbol as soon as the act is answered.

**The order, exactly** (written down at 14:14 UTC, when the code had been tried on one case, a total after a course in the setting *own, once*, 1.3e12 units): cost by cost. At each cost first the new acts of that cost, each answered one with the symbols that
cost less; then the symbols of that cost on everything that was answered so far. If the right act was met at a lower cost and only its symbol is waited for, the symbols of that cost come first. The same in all arms; it is the cheaper of the two orders in each case.

**What is run and what is counted.** All programs of up to six symbols are really tried on one question of every kind (4,743 programs, about 27,000 tries each). For a price, the lists of the language are made in full, and programs drawn by lot from them are
really tried, as acts with every choice of variables, and as symbols on the wrong answers that came out; units and shares from the tries, numbers from the lists. Where a list up to the right pair is too long to be made (25 million functions), the price is a
lower bound: what the programs cost that are certainly cheaper than the right pair. The right pairs are looked up in the lists, in every spelling and in the forms that say the same (f and -f of a rate; every program that stays where F(z) = w). Each form has been tried on all 24 questions.

## How what was found is kept

Which of the right pairs was found before is by lot too. Four histories are priced: all four combinations of the two forms of a course and of a total, each with another of the 20 forms of a level; the middle of the four decides.

* **own** (this decides): the rule by which the system learns its tongue now (rsi11/tongue.py), on a record of the programs of the changes that were found, each three times, as the system enters a sentence that it found again and again
  (rsi14/learn.py). Pairs of symbols that shorten the record become new symbols with open places; the costs are read off the record.
* own, each program once; own, each twelve times (rules are entered 2 to 12 times).
* **open**: every program found is kept as a symbol whose part that holds F is open ("the value at which *this expression* stays"); all symbols cost the same.
* open and own together.

Without anything found before, all symbols cost the same in every setting.

## How it is decided

The order: first the kind whose change is cheapest from nothing; then always the one that is cheapest given those before. Is the next kind still shut when its turn comes? (0 found with the changes before it in place.)

1. **One opening makes the next one cheaper**, if in the setting *own* the second costs at most a third of what it costs from nothing, and the third as well, and the same holds in at least three of the five settings; and if programs by lot, as long and with the
   same way of running, in the place of those found, make them that much cheaper in at most one of 20 draws.
2. **It does not**, if in the setting *own* the second or the third costs more than a third of what it costs from nothing, and this holds in at least three of the five settings. Then it is reported and RSI-14 stops, as ordered.
3. Anything else is undecided and goes to the owner as it is.

And since the system itself would have to pass: PASS asks that each kind is opened *for fewer units than the one before*. So is price(1) > price(2 | 1) > price(3 | 1, 2)? If the perfect system cannot do that, nothing is built, and that is reported too.

Expected by the one who writes this: total* much cheaper after course*; level* cheaper in the settings *open* and *own*, because its act can use `z + h * (.)`; the prices not falling from each to the next. The weak point is the third.
