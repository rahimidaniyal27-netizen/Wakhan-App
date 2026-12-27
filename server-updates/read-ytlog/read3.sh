#!/usr/bin/env bash
# WAKHAN — read only: why a song chosen in a room does not start. Shows (1) how the server writes the player log,
# (2) how the room «load» command stores the video, (3) the service's own error lines of the last 20 minutes,
# (4) the newest player events. No keys, tokens or addresses are printed. Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=${WK_SVC:-wakhan-app}
Y='\033[1;33m'; N='\033[0m'
hide(){ grep -viE 'secret|passw|token|api[_-]?key|private|authorization' | sed -E 's/wka1\.[A-Za-z0-9_.-]+/wka1…/g; s/([0-9]{1,3}\.){3}[0-9]{1,3}/ip/g; s/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+/mail/g' | cut -c1-230; }
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
date -u '+now %H:%M:%S'
echo "## 1 player log writer"
for f in $(grep -lsE "ytlog|/wk/yt/log" "$A"/*.py 2>/dev/null | head -3); do echo "# $(basename "$f")"; grep -nE -A14 "def .*(yt_?log|ytlog)" "$f" | head -45 | hide; done
echo "## 2 room load command"
for f in $(grep -lsE "['\"]load['\"]" "$A"/*.py 2>/dev/null | head -4); do echo "# $(basename "$f")"; grep -nE -B2 -A9 "==\s*['\"]load['\"]" "$f" | head -40 | hide; done
echo "## 3 service lines, last 20 minutes"
journalctl -u "$SVC" --since "-20 min" --no-pager -o cat 2>/dev/null | grep -E "Traceback|Error|Exception|error|/api/c/|salon/queue|/api/media" | tail -40 | hide
echo "## 4 newest player events"
PID=$(systemctl show -p MainPID --value "$SVC" 2>/dev/null); D=""; [ -n "$PID" ] && [ "$PID" != 0 ] && D=$(readlink -f "/proc/$PID/cwd/data" 2>/dev/null)
for f in "${D:+$D/ytlog.txt}" "$(readlink -f "$A/data" 2>/dev/null)/ytlog.txt" "$A/ytlog.txt"; do [ -n "$f" ] && [ -f "$f" ] && { tail -n 30 "$f" | cut -c1-200; break; }; done
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
