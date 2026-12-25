#!/usr/bin/env bash
# reset.sh 23|24|25 : put sim/app into that state; also removes sim/extra
S=/home/claude/rig/sim
case "$1" in 23|24|25) ;; *) echo "usage: reset.sh 23|24|25"; exit 2;; esac
bash $S/srv.sh stop; rm -f $S/extra
exec /home/claude/rig/venv/bin/python -B /home/claude/rig/build.py sim/app "$1"
