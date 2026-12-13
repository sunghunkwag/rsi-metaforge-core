#!/bin/sh
# L05 from scratch: about 900 CPU-seconds for the nine jobs on one worker process (one core; Track A's run used the other
# on 2026-12-13), the compute condition per seed, then the replay; about 25 to 30 minutes of wall time.
#   pip install numpy==2.5.3 torch==2.15.0
set -e
cd "$(dirname "$0")/../../.."
export PYTHONPATH="$PWD" OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
sha256sum --check latent/runs/l05_exit_sharp_label/FROZEN.sha256
python -m latent.data.prosqa                                   # ProsQA from the pinned commit, checked
python -m unittest latent.tests.test_latent latent.tests.test_exit latent.tests.test_exit_deep latent.tests.test_exit_sharp
mkdir -p latent/runs/l05_exit_sharp_label/raw
M="python -m latent.runs.l05_exit_sharp_label.run"
R=latent/runs/l05_exit_sharp_label/raw
date -u +"start %Y-%m-%dT%H:%M:%SZ" > $R/timeline.txt
$M worker 0 1 > $R/worker_0.txt 2>&1
date -u +"jobs done %Y-%m-%dT%H:%M:%SZ" >> $R/timeline.txt
$M matched 6 > $R/matched_6.txt 2>&1
$M matched 7 > $R/matched_7.txt 2>&1
$M matched 8 > $R/matched_8.txt 2>&1
$M replay > $R/replay.txt 2>&1                                  # BX, seed 6, again: byte-identical
date -u +"end %Y-%m-%dT%H:%M:%SZ" >> $R/timeline.txt
python -m latent.runs.l05_exit_sharp_label.read                # raw/reading.json
