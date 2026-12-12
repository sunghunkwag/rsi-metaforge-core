#!/bin/sh
# Track A, attempt 4: the arms of PLAN.md on two workers (one process each), from the repository root.
# Needs set.mm (python -m rsi6.fetch setmm). The invention stages are attempt 3's: its lemmas_L.json and lemmas_R.json,
# pinned by its FROZEN_INVENTION.sha256 (checked by the driver), are read where they are.
set -e
export PYTHONPATH="$PWD" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
D=rsi6/results/lemma_invention_4_20261213
M="python -m rsi6.experiments.dev_lemma_invention_4"
mkdir -p "$D/raw"
echo "arms start $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$D/raw/timeline.txt"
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
echo "arms done $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$D/raw/timeline.txt"
