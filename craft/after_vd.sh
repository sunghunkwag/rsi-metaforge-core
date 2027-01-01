# waits until the visits of vd are through, then lives those of ve with the mended rule
S=/tmp/claude-0/s/727497978870/scratchpad; cd $S/craft/here; export LIQUID_MIND_DATA=/home/user/rsi-metaforge-core/runs/liquid_mind/data OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
while ps -eo args | grep -a "craft/vd " | grep -v grep > /dev/null; do sleep 3; done
cp $S/one/k3/net.pkl $S/craft/net_j.pkl
for i in 1 2; do (FROM=4 VISITS=3 WAYS="quick seldom teacherseldom" setsid nohup /home/user/venv/bin/python -u -W ignore $S/craft/visit85.py $S/ways/loops86 $S/craft/net_j.pkl $S/craft/ve ReacherHard-v1 MetaWorld/LeverPull-v3 WalkerStand-v1 MetaWorld/CoffeePush-v3 QuadrupedWalk-v1 MetaWorld/ButtonPressTopdownWall-v3 Hopper-v3 Walker2d-v3 WalkerRun-v1 MetaWorld/CoffeeButton-v3 PandaOpenCabinet-v1 MetaWorld/PlateSlideSide-v3 > $S/craft/ve_$i.log 2>&1 &); sleep 1; done
echo started
