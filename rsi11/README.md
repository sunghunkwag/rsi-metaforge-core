# RSI-11: a system that finds laws of nature, and gets better at it by its own work

The registered test is running; its reading will be added here.

* [`PLAN.md`](PLAN.md): what was tested, the criteria and the predictions, committed before the runs.
* [`results/registered/`](results/registered/): the outputs of the registered runs and their reading.
* [`results/development/README.md`](results/development/README.md): how it came about, with what failed.

## How it works

A law is something the system can ask: it names values for the variables and is told the quantity. It says that it knows a law when it has a sentence, an expression in the
variables, that gives the quantity; it is then checked on rows that it has never seen. Nobody shows it a formula, a name or a unit.

* **The search** (`core/seek.c`) says sentences in the order of a *tongue*, cheapest first, from both ends. From inside it builds expressions and keeps their values on 32 rows; from
  outside it takes the quantity apart (if the law is `x * (...)`, what stands in the brackets is the quantity divided by x). The ends meet when one list is a straight line in
  the other, which one look-up settles, however many lists there are. What looks like a law is proved in double precision on 96 rows.
* **The tongue** (`tongue.py`) is a table of costs, what it takes to name each symbol in each place of another, and a list of *operations of its own*. After a day it is learnt anew from
  the sentences that held: a pair of symbols that keeps coming back becomes a new symbol if that shortens the whole record by more than its definition costs, and again, so
  that operations are made of operations.
* **The way** (`inquiry.py`) is a list of experiments. In one it holds some variables at a value, asks what the quantity is then, and may use the answers as words in a sentence. The words
  that a sentence mentions are the next questions; they have fewer variables. How a whole hangs together with its parts is said in the same tongue as the laws, so it has to be
  found, and what is found once becomes a habit.
* **A day** (`life.py`): inquire, learn the tongue, look for a better way. A new way is not judged by what it finds at once but by what it makes of the system: the system learns with it
  from some laws and is then tried on others. What was learnt is used the next day to find, to learn and to judge.

## Results

To be added after the registered runs.

## What it made

To be added after the registered runs.

## Limits

See the end of `PLAN.md`.

## Reproducing it

```sh
python -m unittest rsi11.tests.test_core                                       # the search, the tongue, inquiries, laws, lives
export RSI11_REGISTERED=1                                                      # the sealed laws are refused without it
python -m rsi11.run lives --seed 11 --plan rsi11/runs/registered.json --out out/seed_11     # one seed, all arms, with the exams (about 20 minutes on 4 cores)
python -m rsi11.run birth --plan rsi11/runs/registered.json --out out                       # the mind of birth with large purses
python -m rsi11.outside --plan rsi11/runs/registered.json --out out                         # the outside tool; needs pyoperon
python -m rsi11.passive out passive.json                                                    # the repository's earlier task; fetches its data
python -m rsi11.read out                                                                    # every number of the reading
```

On GitHub's runners: push a branch `rsi11/run-<name>` that holds `rsi11/runs/<name>.json` (`.github/workflows/rsi11-runs.yml`). A life follows from its seed and the plan; the count
of units is the same on every machine up to the last bit of NumPy's `exp` and `log`. A C compiler is needed (`gcc`), and nothing beside NumPy.
