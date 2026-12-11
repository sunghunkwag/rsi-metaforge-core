#!/bin/sh
# L01 from scratch: about 20 minutes on one CPU core.
#   pip install numpy==2.5.3 torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
set -e
cd "$(dirname "$0")/../../.."
export PYTHONPATH="$PWD" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
sha256sum --check latent/runs/l01_trm_backbone/FROZEN.sha256
python -m latent.data.prosqa                          # fetch ProsQA from the pinned commit, check hashes
python -m unittest latent.tests.test_latent
python -m latent.runs.l01_trm_backbone.run            # trains and evaluates every arm and seed
python -m latent.runs.l01_trm_backbone.run replay     # B, seed 0, again: must be byte-identical
python -m latent.runs.l01_trm_backbone.read           # the reading (raw/reading.json)
