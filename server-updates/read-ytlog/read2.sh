#!/usr/bin/env bash
# WAKHAN — read only: the last player events from phones (data/ytlog.txt: page opened, ready, playing, error number).
# The first look missed the file because it did not follow links. No names, keys or addresses. Changes nothing.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
PID=$(systemctl show -p MainPID --value "$SVC" 2>/dev/null)
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
date '+now %H:%M:%S'
D=""; [ -n "$PID" ] && [ "$PID" != 0 ] && D=$(readlink -f "/proc/$PID/cwd/data" 2>/dev/null)
F=""; for f in "${D:+$D/ytlog.txt}" "$(readlink -f "$A/data")/ytlog.txt" "$A/ytlog.txt"; do [ -n "$f" ] && [ -f "$f" ] && { F=$f; break; }; done
if [ -z "$F" ]; then
  echo "ytlog.txt: not found (service folder data: $([ -n "$D" ] && [ -d "$D" ] && echo yes || echo no), owner $(stat -Lc '%U %a' "$A/data" 2>/dev/null), service user $(systemctl show -p User --value "$SVC" 2>/dev/null))"
else
  echo "ytlog.txt: $(stat -c 'changed %y, %s bytes, owner %U' "$F" | cut -c1-90)"
  echo "## by device: $(tail -n 400 "$F" | grep -o 'dev=[a-z]*' | sort | uniq -c | tr '\n' ' ')"
  echo "## errors: $(tail -n 400 "$F" | grep -oE ' (error|apierr|blocked|reject) .{0,20}' | sort | uniq -c | tr '\n' ' ')"
  echo "## last events:"; tail -n 70 "$F" | cut -c1-200
fi
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
