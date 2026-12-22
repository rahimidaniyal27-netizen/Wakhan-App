#!/bin/bash
# Read-only. Starts a small temporary monitor (max 3 h, gone after a reboot) and prints a 60 s result. Run again any time.
S=wakhan-musicbot; U=wakhan-soundmon; D=/run/wkmon; L=/opt/wakhan-musicbot/logs/musicbot.log
[ "$(id -u)" = 0 ] || { echo "need sudo"; exit 1; }
mkdir -p $D; install -m 644 "$(dirname "$0")/soundmon.py" $D/soundmon.py
P=$(systemctl show $S -p MainPID --value)
O=$(systemctl show $U -p ActiveState --value 2>/dev/null)
if [ "$O" != active ] || [ "$(cat $D/pid 2>/dev/null)" != "$P" ]; then
  systemctl stop $U 2>/dev/null; systemctl reset-failed $U 2>/dev/null
  systemd-run --quiet --unit=$U -p RuntimeMaxSec=3h -p Nice=10 -p MemoryMax=80M python3 -I $D/soundmon.py run "$P" $D/data.jsonl && echo "$P" > $D/pid
fi
T=$(date +%s); echo "60 ثانیه صبر کن... (آهنگ باید در حال پخش باشد)"; sleep 61
echo; printf '\e[1;33m▼▼▼ از اینجا کپی کن ▼▼▼\e[0m\n'
echo "SOUND1 $(date -u +%H:%MZ) mon=$(systemctl is-active $U) load=$(cut -d' ' -f1 /proc/loadavg) steal=$(vmstat 1 3 | tail -1 | awk '{print $17}')"
/opt/wakhan-musicbot/venv4/bin/python -c 'from importlib.metadata import version as v;print("engine",v("ntgcalls"),v("py-tgcalls"))' 2>&1 | tail -1
python3 -I $D/soundmon.py show $D/data.jsonl "$T"
echo "udp_err: $(awk '/^Udp:/{n++; if(n==2) print "in_err="$4" rcvbuf="$6" sndbuf="$7}' /proc/net/snmp)"
echo "log:"; tail -n 1500 $L 2>/dev/null | grep -aE "play chat=|play timeout|play failed|stream ended|end event|rejoin|connection|lock waited|WARNING|ERROR" | tail -n 14 | sed -E 's/-100[0-9]{6,}/CHAT/g; s#https?://[^ ]+#URL#g' | cut -c1-170
printf '\e[1;33m▲▲▲ تا اینجا ▲▲▲\e[0m\n'
