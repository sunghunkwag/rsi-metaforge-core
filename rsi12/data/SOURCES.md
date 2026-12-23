# The quantities

A *quantity* is the net rate at which one substance of a published model changes, or another quantity that the model gives a formula for, written out in full: the sum over all processes that make or
use the substance, with the rate laws, rules and functions of the model put in (`build.py`). Its variables are the symbols of the model and its numbers, except whole numbers up to ten and one half;
every variable lies between 0.5 and 3. Of quantities that are the same function up to the names of their variables, one is kept.

| File | From | Models | Quantities | Terms |
| --- | --- | --- | --- | --- |
| `curated.json.xz` | the curated models of [BioModels](https://github.com/sys-bio/temp-biomodels), commit `6a09daf46af1`, `final/*/*_url.xml` | 691 | 6,878 | CC0 1.0 |
| `uncurated.json.xz` | the models of BioModels that are **not** curated: the last bulk release on EMBL-EBI's [file server](https://ftp.ebi.ac.uk/pub/databases/biomodels/releases/), 2017-06-26, archive with SHA-256 `b6fba03e9441157196cf566b493b64f3e2d08a07294786c672c9518a4c110532` | 586 | 7,994, none of them in the first file | CC0 1.0 |

| Variables | 2-3 | 4-5 | 6-7 | 8-10 | 11-15 | 16-20 | 21-30 | 31-50 | 51-100 | 101-300 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| curated | 216 | 433 | 651 | 1,115 | 1,408 | 988 | 1,009 | 617 | 246 | 195 |
| uncurated | 336 | 717 | 900 | 1,278 | 1,610 | 913 | 876 | 717 | 483 | 164 |

Left out of the first file: 296 quantities with fewer than 2 or more than 300 variables, 221 without a value at one of 64 points, 13 with more than 4,000 symbols. Left out of the second: 40,298 that are the
same function as a curated one, 9,371 by the number of variables, 288 without a value somewhere, 83 by length, 5 that are always the same number. Of the 1,000 models of the release that are not
curated, 734 are smaller than 4 MB; those were read.

```sh
python -m rsi12.data.gather noncurated.zip                      # on a runner with the open network: .github/workflows/rsi12-gather.yml, branch rsi12/run-gather
python -m rsi12.data.build curated BIOMODELS_CHECKOUT
python -m rsi12.data.build uncurated noncurated.zip
```

A second build gives the same two files to the last byte.

**Who has seen what.** The formulas of the curated quantities were open to the working session. The uncurated ones are the sealed panels of the gates: while they were gathered and built only counts were
printed, the tables above among them, and `world.sealed` refuses them outside of a registered run.

The third pool, `physics`, is not in this folder: 133 equations of physics and dynamics with their published ranges, from `rsi11/data/laws.json` (see `rsi11/data/SOURCES.md`).
