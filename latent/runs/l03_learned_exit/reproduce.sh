#!/bin/sh
# L03 from scratch: about 1,200 CPU-seconds, on two worker processes (two cores) about 12 minutes, then the replay.
#   pip install numpy==2.5.3 torch==2.15.0
set -e
cd "$(dirname "$0")/../../.."
export PYTHONPATH="$PWD" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
sha256sum --check latent/runs/l03_learned_exit/FROZEN.sha256
python -m latent.data.prosqa                                   # ProsQA from the pinned commit, checked
python -m unittest latent.tests.test_latent latent.tests.test_exit
mkdir -p latent/runs/l03_learned_exit/raw
M="python -m latent.runs.l03_learned_exit.run"
$M worker 0 2 > latent/runs/l03_learned_exit/raw/worker_0.txt 2>&1 &
$M worker 1 2 > latent/runs/l03_learned_exit/raw/worker_1.txt 2>&1 &
wait
$M replay                                                      # BX, seed 6, again: byte-identical
python -m latent.runs.l03_learned_exit.read                    # raw/reading.json
