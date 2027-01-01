# the one hand's own practice ; argv: DIR INIT MANY ; env as own70.py
S=/tmp/claude-0/s/727497978870/scratchpad; cd $S/one/here; export LIQUID_MIND_DATA=/home/user/rsi-metaforge-core/runs/liquid_mind/data OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1; rm -f $1/stop; [ -e $1/init.pkl ] || cp $2 $1/init.pkl
for i in $(seq 1 ${3:-1}); do (setsid nohup /home/user/venv/bin/python -u -W ignore $S/one/${OWN:-own71}.py $S/ways/next55 $1 $1/init.pkl >> $1/log$i.txt 2>&1 &); sleep 2; done
