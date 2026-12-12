#!/bin/sh
# L02 from scratch: about 2,750 CPU-seconds, on two worker processes (two cores) about 25 minutes.
#   pip install numpy==2.5.3 torch==2.15.0
set -e
cd "$(dirname "$0")/../../.."
export PYTHONPATH="$PWD" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
sha256sum --check latent/runs/l02_backbone_replication/FROZEN.sha256
python -m latent.data.prosqa                                   # ProsQA from the pinned commit, checked
python -m unittest latent.tests.test_latent
mkdir -p latent/runs/l02_backbone_replication/raw
M="python -m latent.runs.l02_backbone_replication.run"
$M worker 0 2 > latent/runs/l02_backbone_replication/raw/worker_0.txt 2>&1 &
$M worker 1 2 > latent/runs/l02_backbone_replication/raw/worker_1.txt 2>&1 &
wait
$M replay                                                      # B, seed 3, x1, again: byte-identical
python -m latent.runs.l02_backbone_replication.read            # raw/reading.json
