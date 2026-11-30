# The class check on the start of set theory (development; 2026-11-30, instruction 25)

The Owner moved the start of set theory to development to check the typed search on class
variables before a larger registered test: "Introduce the Axiom of Extensionality", "Class
abstractions", "Class equality", "Class membership" — 157 theorems, 129 of them with class
variables. `zf_check.py` runs one model, frozen, over them: one attempt per theorem, every earlier
statement as library except the kept sections', at 20,000 and 100,000 units. The models are design
x's from predicate calculus (`../design_p_20261129/`), made from S2 alone.

* Every human proof of the 157 is accepted by the checker; the typed search reads all of them.
* The search proves theorems with class variables, and the kernel accepts every proof it returns
  (it refuses many before: thousands per run with a model, as in predicate calculus).

| model | 20,000 units | of them with class variables (129) | 100,000 units |
| --- | ---: | ---: | ---: |
| nothing learned | 36 | 32 | 65 |
| M1 | 117 | 99 | 124 |
| M2 | 122 | 104 | 125 |
| M3 | 122 | 104 | 125 |
| MQ | 118 | 99 | 125 |

What the check says: class variables are handled. The models, made from predicate calculus alone,
carry to set theory by a wide margin (122 against 36 at 20,000 units). On these 157 theorems the
later models are level with each other: M2 and M3 prove the same number at both budgets, and MQ as
many as they at 100,000 units. This is development, not a criterion; it was looked at before the
registered test was registered, and the registration's predictions say what it implies for the
second half there.
