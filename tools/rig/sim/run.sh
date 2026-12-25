#!/usr/bin/env bash
# run.sh INSTALLER : rehearse it against sim/app (run reset.sh REV first)
S=/home/claude/rig/sim
[ -f "$1" ] || { echo "usage: run.sh INSTALLER"; exit 2; }
[ -f $S/app/bot.py ] || { echo "no sim/app: run reset.sh 23|24|25"; exit 2; }
sed -e "s#^APP=/home/ubuntu/wakhan#APP=$S/app#" -e "s#/home/ubuntu/wakhan#$S/app#g" \
    -e 's#https://sub\.kabulcafe\.uk#http://127.0.0.1:8798#g' -e 's#http://127\.0\.0\.1:\$PORT#http://127.0.0.1:8799#g' "$1" > $S/installer.sim.sh
grep -q "^APP=$S/app" $S/installer.sim.sh || { echo "refusing: no 'APP=/home/ubuntu/wakhan' line in this installer"; exit 2; }
export PATH="$S/bin:$PATH" TMPDIR=$S/tmp NO_PROXY="127.0.0.1,localhost,$NO_PROXY" no_proxy="127.0.0.1,localhost,$no_proxy" PYTHONDONTWRITEBYTECODE=1
: > $S/j.log; : > $S/j.err
trap 'bash $S/srv.sh stop' EXIT
bash $S/srv.sh start || exit 1
bash $S/installer.sim.sh
