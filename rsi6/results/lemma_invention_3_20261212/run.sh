#!/bin/sh
# Track A, attempt 3: the arms of PLAN.md on two workers (one process each), from the repository root.
# Needs set.mm (python -m rsi6.fetch setmm) and the invention stages' outputs (lemmas_L.json, lemmas_R.json), which
# are committed before the arms run.
set -e
export PYTHONPATH="$PWD" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
D=rsi6/results/lemma_invention_3_20261212
M="python -m rsi6.experiments.dev_lemma_invention_3"
mkdir -p "$D/raw"
(
  $M gen --arm I && $M test --arm I && $M gen --arm L && $M test --arm L && $M test --arm T0 && $M test --arm IL
) > "$D/raw/worker_A.txt" 2>&1 &
A=$!
(
  $M gen --arm R && $M test --arm R && $M gen --arm H && $M test --arm H &&
  while [ ! -f "$D/raw/gen_L.json" ]; do sleep 20; done &&
  $M test --arm L --replay
) > "$D/raw/worker_B.txt" 2>&1 &
B=$!
wait $A
wait $B
