# The step by hand: what is measured, and how it is decided (draft, before any price is measured)

Ordered by the owner (rsi6/OWNER_DIRECTIVE.md, Instruction 51): *Before building, play the perfect system yourself: open three shut kinds, one after the other. For each, measure what the system's own search would pay to find that change, with and without the changes before
it. If one opening does not make the next one cheaper to find, report that and stop: there is no leap in this frame.* A kind is **shut** if the rested chain finds none of it with 100 times the usual 100,000 units; it is **open** when at least half of it is found with the usual units.
Kinds that one and the same change opens count as one. If the world holds fewer than three shut kinds, the world is widened, not the rule.

## What is known already (results/kinds.jsonl)

Two rested chains, 2,642 open questions of the screen, 10,000,000 units each: exactly two kinds are shut, levels that are the root of a polynomial of degree three or more (0 of 82) and levels whose balance holds powers that are no whole numbers, exponentials or
logarithms (0 of 46). The old symbols cannot say either of them, and one and the same symbol ("the value at which this expression is nothing") can say both: one kind by the rule. They have 30 and 22 variables in the median; linear levels of that size are found in 55% of the cases with
the usual units, quadratic ones in 13%. So they could hardly be *opened* in the sense of the order, whatever is changed. The world has to be widened, with smaller questions too.

## The wider world

Every published rate law of the curated models (one process, 2 to 10 variables) in which a substance stands that the process uses up or makes. The substance sits in a vessel: it comes in at a constant rate u and flows out in proportion, k*A. So dA/dt = f(A) = u - k*A -+ v(A, ..).
Three questions that no model file answers, the three that every course of pharmacokinetics begins with:

* **level**: where does A settle?   * **course**: how much A is there a time t after there was a?   * **total**: how much goes through the process while A runs from a to b (the integral of v from a to b)?

Each has 3 to 14 variables. Whether the old symbols can say the answer is decided by rule from the formula (byhand/closed.py and its like for courses and totals), not from what the chain finds. The rested chains first live on in the wider world until they rest there. Then: which kinds are shut?
Expected: level*, course*, total* (the star: what the old symbols cannot say).

## What a change is

A question is taken apart when a simpler question G can be made of it and the answer can be said with G. So a change is a pair: an **act** (a program that makes G out of the question F) and a **symbol** (a program that says F's answer out of G's). Both are written in one language:

    F(e)            the question, or the answer to G, with the variable under study put at e
    w               the value of that variable          0 1 2       h  a small step (how small is a limit that can be raised)
    + - * / neg inv sq sqrt exp log                    the old symbols
    LOOP(start, body, end)    z := start; z := body, again and again; until z stays, or until s = h, 2h, .. has reached w
    every symbol that was added before, as one symbol

What I would write by hand:

| kind | act | symbol |
| --- | --- | --- |
| level* | the x at which the level is w: LOOP(1, z * sqrt(w / F(z)), stays) | the same program, on G |
| course* | the slope at the start: (F(h) - F(0)) / h | follow it: LOOP(F(0), z + h * G(z + h/2 * G(z)), t) |
| total* | the slope: (F(w + h) - F(w)) / h | add it up: LOOP(0, z + h * G(s + h/2), b) |

**Opened by hand** means: these acts and symbols are put into the core, every asked value inside a loop is paid for, and a panel of the kind is asked with the usual units: at least half found.

## The price

The system looks for a change as it looks for everything: programs from cheap to dear, the cost of a program being the sum of the bits of its symbols, each in its place (rsi11/tongue.py: at first all alike; then learnt from the programs that were found, with the formula that the system already uses). Programs that
give the same values as an earlier one are not tried again. A try costs units like everything else. An act is taken up when G answers to all other variables that the question answered to and is found out for at least two of eight stuck questions; a symbol when it gives back the 16 values of the
question. So price = units of all tries before the right act + units of all tries before the right symbol. Cheap programs are enumerated and really tried; where there are too many, they are counted, and the units of a try are measured on a sample.

For every kind i and every set S of the other kinds opened before: price(i | S). "With the changes before it" means that their symbols and acts are symbols of the language and that the costs were learnt from them.

## How it is decided

1. Fewer than three shut kinds that take different changes, also after widening: widen once more by the same rule (two substances instead of one), then report.
2. In the best order of three: price(2 | 1) must be less than price(2 | nothing), and price(3 | 1, 2) less than price(3 | nothing). If not: reported, and RSI-14 stops.
3. PASS also asks that each is opened *for fewer units than the one before*. If no order gives price(1) > price(2 | 1) > price(3 | 1, 2), the perfect system fails PASS: that is reported, and RSI-14 stops as well.
