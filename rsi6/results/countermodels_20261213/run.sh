#!/bin/sh
# Track A, mechanism 2, attempt 1: the arms in the order PLAN.md fixes, on one worker (about forty minutes).
set -e
cd "$(dirname "$0")/../../.."
export PYTHONPATH="$PWD" OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
sha256sum --check rsi6/results/countermodels_20261213/FROZEN.sha256
OUT=rsi6/results/countermodels_20261213/raw
mkdir -p $OUT
M="python -m rsi6.experiments.dev_countermodels"
{
  date -u +"start %Y-%m-%dT%H:%M:%SZ"
  $M gen --arm I
  $M gen --arm S
  $M test --arm I
  $M test --arm S
  $M test --arm IS
  $M test --arm R
  $M test --arm T0
  $M test --arm S --replay
  date -u +"end %Y-%m-%dT%H:%M:%SZ"
} > $OUT/worker.txt 2>&1
