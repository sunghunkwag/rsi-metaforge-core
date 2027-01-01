#!/bin/bash
# the search for changes that leave a body what it is, in two processes
S=/tmp/claude-0/s/727497978870/scratchpad; M=$S/master; cd $S/one/here
A="$M/judged/ReacherHard-v1.pkl $M/judged/Walker2d-v3.pkl $M/new/parking-v0.pkl $M/judged/SafetyCarCircle1-v0.pkl $M/new/Pusher-v2.pkl $M/judged/SafetyRacecarButton0-v0.pkl $M/judged/SwimmerSwimmer6-v1.pkl $M/new/FetchReachDense-v4.pkl $M/judged/SafetyAntFadingEasy0-v0.pkl $M/judged/Hopper-v3.pkl $M/judged/PandaOpenCabinet-v1.pkl"
B="$M/new/ReacherEasy-v1.pkl $M/judged/WalkerRun-v1.pkl $M/new/parking-parked-v0.pkl $M/new/WalkerStand-v1.pkl $M/judged/SafetyAntVelocity-v1.pkl $M/new/QuadrupedWalk-v1.pkl $M/new/Reacher-v2.pkl $M/new/HalfCheetah-v5.pkl $M/judged/SafetyRacecarButton1-v0.pkl $M/judged/SwimmerSwimmer15-v1.pkl $M/judged/SafetyDoggoPush0-v0.pkl $M/new/PandaPickCubeCartesian-v1.pkl $M/judged/Mjlab-Velocity-Flat-Unitree-Go1-v0.pkl"
n=0; for L in "$A" "$B"; do n=$((n+1)); (NICE=-1 LONG=${LONG:-192} OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 setsid nohup /home/user/venv/bin/python -u -W ignore $S/one/even76.py $S/ways/next55 $S/one/even.pkl $L > $S/one/even_$n.log 2>&1 &); done
