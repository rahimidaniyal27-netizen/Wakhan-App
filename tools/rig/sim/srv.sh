#!/usr/bin/env bash
# srv.sh start|stop : the rig server for sim/app (only ever kills the pid it started itself)
S=/home/claude/rig/sim
stop(){
  [ -f $S/server.pid ] || return 0
  P=$(cat $S/server.pid)
  if grep -qa "rig/serve.py" /proc/$P/cmdline 2>/dev/null; then kill $P; for i in $(seq 1 50); do kill -0 $P 2>/dev/null || break; sleep 0.2; done; kill -9 $P 2>/dev/null; fi
  : > $S/server.pid
}
start(){
  stop
  if curl -s --noproxy '*' -o /dev/null --max-time 2 http://127.0.0.1:8798/ || curl -s --noproxy '*' -o /dev/null --max-time 2 http://127.0.0.1:8799/; then echo "ports 8798/8799 are used by someone else" >&2; return 1; fi
  RIG_APP=$S/app setsid /home/claude/rig/venv/bin/python /home/claude/rig/serve.py > $S/server.log 2>&1 < /dev/null &
  echo $! > $S/server.pid
  for i in $(seq 1 100); do
    grep -q "^rig up" $S/server.log && return 0
    kill -0 $(cat $S/server.pid) 2>/dev/null || break
    sleep 0.3
  done
  echo "server did not start:" >&2; tail -5 $S/server.log >&2; return 1
}
case "$1" in start) start;; stop) stop;; *) echo "usage: srv.sh start|stop"; exit 2;; esac
