#!/bin/sh
# L04 from scratch: about 900 CPU-seconds for the nine jobs on two worker processes (two cores), the compute condition
# per seed, then the replay; about 15 to 25 minutes of wall time.
#   pip install numpy==2.5.3 torch==2.15.0
set -e
cd "$(dirname "$0")/../../.."
export PYTHONPATH="$PWD" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
sha256sum --check latent/runs/l04_exit_gate_training/FROZEN.sha256
python -m latent.data.prosqa                                   # ProsQA from the pinned commit, checked
python -m unittest latent.tests.test_latent latent.tests.test_exit latent.tests.test_exit_deep
mkdir -p latent/runs/l04_exit_gate_training/raw
M="python -m latent.runs.l04_exit_gate_training.run"
$M worker 0 2 > latent/runs/l04_exit_gate_training/raw/worker_0.txt 2>&1 &
$M worker 1 2 > latent/runs/l04_exit_gate_training/raw/worker_1.txt 2>&1 &
wait
$M matched 6 > latent/runs/l04_exit_gate_training/raw/matched_6.txt 2>&1 &
$M matched 7 > latent/runs/l04_exit_gate_training/raw/matched_7.txt 2>&1 &
wait
$M matched 8 > latent/runs/l04_exit_gate_training/raw/matched_8.txt 2>&1 &
$M replay > latent/runs/l04_exit_gate_training/raw/replay.txt 2>&1 &   # BX, seed 6, again: byte-identical
wait
python -m latent.runs.l04_exit_gate_training.read              # raw/reading.json
