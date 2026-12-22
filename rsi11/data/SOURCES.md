# The laws

`laws.json` holds 2,155 published equations with the ranges of their variables. It is built by

```sh
python -m rsi11.data.build PMLB_CHECKOUT DSO_CHECKOUT BIOMODELS_CHECKOUT
```

from three repositories at these commits, and a second build gives the same file:

| Field | Source | Commit | Terms |
| --- | --- | --- | --- |
| `physics` (119), `dynamics` (14) | [Penn Machine Learning Benchmarks](https://github.com/EpistasisLab/pmlb), `datasets/feynman_*` and `datasets/strogatz_*`: the AI Feynman data base (Udrescu and Tegmark, 2020) and the Strogatz equations (La Cava et al., 2016) | `7c1f4bdc0013` | MIT |
| `formulas` (268) | [deep symbolic optimization](https://github.com/dso-org/deep-symbolic-optimization), `dso/dso/task/regression/benchmarks.csv`: benchmarks gathered by Petersen et al. (2021) | `8348d5b08d1e` | BSD 3-Clause |
| `biology` (1,760) | [the curated models of BioModels](https://github.com/sys-bio/temp-biomodels), `final/BIOMD*/BIOMD*_url.xml`, 697 models: every kinetic law, assignment rule and rate rule that could be read, each form once | `6a09daf46af1` | CC0 1.0 |

`biology.py` says how the rate laws are read. The models give no ranges for their quantities that would fit every law; every variable of a rate law lies between 0.5 and 3 here. For
the dynamics no ranges are published either; theirs are those that are usual among the physics, 1 to 5.

A law belongs to the half `open` or `sealed` by a hash of its field and name (`build.half`).
