#!/bin/bash
# all looks of the older form into the store on the disk (those that are not there yet); at the lowest priority
S=/tmp/claude-0/s/727497978870/scratchpad; cd $S/one/here
PYTHONPATH=$S/ways/next55:$S/one OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 nice -n 19 /home/user/venv/bin/python -u -W ignore $S/one/shaken93.py $S/one/g93 $S/one/g67/looks/*.pkl
echo end
