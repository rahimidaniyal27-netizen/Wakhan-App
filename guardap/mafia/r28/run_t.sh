#!/bin/bash
# run_t.sh TEST.py [APP]: a test on its own fresh copy of the app (default app28), own ports
T=$1; A=${2:-/home/claude/agents/r28/app28}; R=$(mktemp -d /home/claude/agents/r28/tmp.XXXXXX); trap 'case "$R" in /home/claude/agents/r28/tmp.??????) rm -rf -- "$R";; esac' EXIT
cp -a "$A" "$R/app"; P=${PORT0:-8890}
case "$T" in t_host.py|t_keys.py|t_fault.py|t_slow.py) rm -rf "$R/app/wkgames/mafia"; cp -r /home/claude/agents/r28/stub/mafia "$R/app/wkgames/mafia"; printf m000000001 > "$R/app/wkgames/mafia/VERSION";; esac      # these talk to the stub page, whatever page is in the app
cd /home/claude/agents/r28 && RIG_APP=$R/app RIG_WEB=$((P+1)) RIG_PUB=$P PYTHONDONTWRITEBYTECODE=1 NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost timeout ${LIMIT:-900} /home/claude/rig/venv/bin/python "$T" ${ARGS:-}
