#!/usr/bin/env bash
# Wakhan Music — READ-ONLY stutter diagnosis («تپق»): versions, service limits, CPU steal/load, memory, the freeze log, the last
# playback problems in the bot log, the latency collection, concurrent calls, cache size, who eats the CPU. Changes nothing;
# prints no secrets and does not read secrets.env itself.
set -uo pipefail
APP=/opt/wakhan-musicbot
SVC=wakhan-musicbot
Y=$'\e[1;33m'; N=$'\e[0m'
VP="$APP/venv4/bin/python"; [ -x "$VP" ] || VP="$APP/venv/bin/python"
[ -d "$APP/current" ] || { echo "FAIL $APP/current missing — wrong server?"; exit 1; }
echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "D5 host=$(hostname) kernel=$(uname -r) cores=$(nproc) load=$(cut -d' ' -f1-3 /proc/loadavg) up=$(uptime -p | cut -c1-40)"
echo "D5 service=$(systemctl is-active $SVC) since=$(systemctl show $SVC -p ActiveEnterTimestamp --value | cut -c1-25) restarts=$(systemctl show $SVC -p NRestarts --value)"
echo "D5 release=$(basename "$(readlink -f "$APP/current")") python=$(basename "$(dirname "$(dirname "$VP")")") version=$(grep -rhoE "1\.0\.[0-9]+" "$APP/current/app/__init__.py" "$APP/current/app/config.py" "$APP/current/VERSION" 2>/dev/null | head -1)"
echo "D5 unit: $(systemctl show $SVC -p CPUQuotaPerSecUSec,Nice,MemoryMax,MemoryCurrent,TasksCurrent | tr '\n' ' ')"
echo "D5 mem: $(free -m | awk '/Mem:/{print "total="$2" used="$3" avail="$7}') swap: $(free -m | awk '/Swap:/{print "used="$3"/"$2}')"
echo "D5 disk: $(df -h "$APP" | awk 'NR==2{print $4" free of "$2}') cache=$(du -sh "$APP/cache" 2>/dev/null | cut -f1) downloads=$(du -sh "$APP/downloads" 2>/dev/null | cut -f1)"
# cpu steal (hypervisor took the core) and iowait over 5 s
read -r _ u1 n1 s1 i1 w1 q1 sq1 st1 _ < /proc/stat; sleep 5; read -r _ u2 n2 s2 i2 w2 q2 sq2 st2 _ < /proc/stat
tot=$(( (u2+n2+s2+i2+w2+q2+sq2+st2) - (u1+n1+s1+i1+w1+q1+sq1+st1) ))
echo "D5 cpu5s: busy=$(( 100*((u2-u1)+(n2-n1)+(s2-s1))/tot ))% iowait=$(( 100*(w2-w1)/tot ))% steal=$(( 100*(st2-st1)/tot ))%"
echo "D5 top-cpu: $(ps -eo pcpu,pmem,comm --sort=-pcpu | head -6 | tail -5 | awk '{printf "%s %s%%/%s%% · ", $3, $1, $2}')"
echo "D5 ffmpeg_procs=$(pgrep -c -x ffmpeg) python_procs=$(pgrep -c -f 'app.main') ytdlp_procs=$(pgrep -c -f yt-dlp)"
echo "D5 ffmpeg=$(ffmpeg -version 2>/dev/null | head -1 | cut -d' ' -f3)"
CG=/sys/fs/cgroup$(systemctl show $SVC -p ControlGroup --value)
[ -f "$CG/cpu.stat" ] && echo "D5 throttle: $(grep -E 'nr_periods|nr_throttled|throttled_usec' "$CG/cpu.stat" | tr '\n' ' ') max=$(cat "$CG/cpu.max" 2>/dev/null) pressure=$(head -1 "$CG/cpu.pressure" 2>/dev/null)"
# the freeze log (loop stalls) and the bot log's playback problems
SL="$APP/logs/stall.log"
if [ -f "$SL" ]; then echo "D5 stall_log: stalls=$(grep -c 'LOOP STALL' "$SL") last=$(grep 'LOOP STALL' "$SL" | tail -1 | cut -c1-60)"; else echo "D5 stall_log: none"; fi
BL="$APP/logs/musicbot.log"
if [ -f "$BL" ]; then
  echo "D5 botlog: lines=$(wc -l < "$BL") since=$(head -1 "$BL" | cut -c1-19)"
  for pat in "stream ended <3s" "play timeout" "play failed" "end event missed" "chat lock waited" "downgraded to 720p" "stream died right after" "live stream ended" "render failed" "file cleanup failed" "ERROR" "Traceback"; do
    echo "D5 n[$pat]=$(grep -cF -- "$pat" "$BL")"
  done
  grep -E "WARNING|ERROR|Traceback|play chat=|live stream ended|downgraded" "$BL" | tail -40 | sed -E 's/[0-9]{6,}:[A-Za-z0-9_-]{20,}/<redacted>/g; s#https?://[^ ]+#<url>#g' | cut -c1-170 | sed 's/^/D5 l| /'
else
  echo "D5 botlog: none"
fi
# versions + latency collection + concurrent calls (venv python, bot's own modules)
cd "$APP/current" && sudo -u wkmusic env WKMUSIC_BASE="$APP" timeout 60 "$VP" -u - <<'PY' 2>&1 | grep -E '^D5' | cut -c1-200
import asyncio, time, statistics, importlib
def ver(m):
    try:
        mod = importlib.import_module(m); return getattr(mod, "__version__", "?")
    except Exception as e:
        return "ERR " + type(e).__name__
print("D5 versions: pytgcalls=%s ntgcalls=%s pyrogram=%s aiogram=%s yt_dlp=%s pymongo=%s" % (ver("pytgcalls"), ver("ntgcalls"), ver("pyrogram"), ver("aiogram"), ver("yt_dlp"), ver("pymongo")))
try:
    from app import config as C
    from app.db import DB
    load = next(getattr(C, n) for n in ("load", "load_config", "get_config") if callable(getattr(C, n, None)))
    async def main():
        cfg = load(); d = DB(cfg.mongo_uri, cfg.mongo_db).db
        rows = [r async for r in d.latency.find({}, {"_id": 0, "ms": 1, "source": 1}).sort("ts", -1).limit(300)]
        ms = sorted(float(r["ms"]) for r in rows if r.get("ms") is not None)
        if ms:
            print("D5 start_latency n=%d median=%.0fms p90=%.0fms max=%.0fms" % (len(ms), statistics.median(ms), ms[int(len(ms) * .9) if len(ms) > 1 else 0], ms[-1]))
        print("D5 queues_saved=%d" % await d.queues.count_documents({}))
    asyncio.run(main())
except Exception as e:
    print("D5 mongo: ERR", type(e).__name__)
PY
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
