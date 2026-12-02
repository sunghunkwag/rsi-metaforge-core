# Structural premise filtering with the frozen M3 model

Across 64 auxiliary-scheme development theorems the typed prover found 44 proofs and the filtered prover found 46. The Metamath kernel accepted every returned proof. Both additional proofs came from the first block. The second block missed the [prediction](PLAN.md) of at least one net gain in each block.

| Development targets | Baseline | Filtered | Gained | Lost | Meter reading, baseline | Meter reading, filtered |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1–32 | 22 | 24 | 2 | 0 | 33,557 | 31,143 |
| 33–64 | 22 | 22 | 0 | 0 | 36,844 | 36,774 |

The baseline exhausted the 3,000-unit budget on both `alrot3` and `excom`. The filtered prover found kernel-checked proofs at 2,300 and 1,326 units respectively. The existing meter increments before raising the budget exception, so exhausted searches record 3,001 and perform no work on that final charge.

| Execution order | Baseline CPU (s) | Filtered CPU (s) | Filtered / baseline |
| --- | ---: | ---: | ---: |
| Baseline first | 15.797 | 18.922 | 1.198 |
| Filtered first | 17.813 | 21.609 | 1.213 |

Every theorem's proof sequence and meter reading matched across execution orders within each arm. CPU includes library slicing, prover construction, search and kernel rechecking. It excludes loading the shared world and model. The additional work per unit includes structural filtering and exploring branches that the baseline exhausts its budget before reaching.

The new prover uses the existing depth-three fit code to skip incompatible constructors before attempting unification. Surviving premises retain their learned costs and original candidate indices. This pilot holds the model fixed and measures search coverage. Generalization to fresh sections and improvement across learning generations remain open.

## Reproduction

From the repository root, use the repository's Python dependencies, set `OPENBLAS_NUM_THREADS=1`, and choose new output paths.

```sh
python -m rsi6.fetch setmm
python -m rsi6.experiments.dev_shape_filter --out forward.json
python -m rsi6.experiments.dev_shape_filter --reverse --out reverse.json
```

The [forward](forward.json) and [reverse](reverse.json) records contain every target, meter reading and returned proof. The runner reads the frozen M3 state from `rsi6/runs/dev-proof-p-chain.json` and checks the corpus hash against its training record.
