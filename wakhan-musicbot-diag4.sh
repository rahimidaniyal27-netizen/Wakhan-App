#!/usr/bin/env bash
# Wakhan Music — READ-ONLY sound measurement. While a song plays it watches, second by second and at the same time:
#  * the bot's own voice packets (headers only): late, missing, reported lost by Telegram, round trip;
#  * the server: CPU steal, how long the bot's threads had to wait for the CPU, service throttling, who else was busy.
# Then it puts both side by side. Changes nothing, stores nothing (a temp folder is removed), prints no secrets.
set -uo pipefail
trap '' HUP
APP=/opt/wakhan-musicbot; SVC=wakhan-musicbot; SECS=${SECS:-90}
COMMIT=14057455f91f037b396ab093a1cbe88b4fc5e572
SHA=db216e7b2d866f718fa617ca2c6a10176c184a5aae8e44355b2a3598ba294a08
Y=$'\e[1;33m'; R=$'\e[1;31m'; N=$'\e[0m'
TMP=$(mktemp -d); MON=
out=(); say(){ out+=("$1"); }
finish(){ [ -n "$MON" ] && kill "$MON" 2>/dev/null; echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; rm -rf "$TMP"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ -L "$APP/current" ] && [ -x "$APP/venv4/bin/python" ] || { say "FAIL app layout — wrong server? host=$(hostname)"; exit 1; }
PID=$(systemctl show $SVC -p MainPID --value)
[ "${PID:-0}" -gt 0 ] 2>/dev/null || { say "${R}FAIL the bot is not running${N} ($(systemctl is-active $SVC))"; exit 1; }
curl --proto '=https' --tlsv1.2 -fsSL --max-time 60 -o "$TMP/soundmon.py" "https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App/$COMMIT/soundmon.py" \
  && echo "$SHA  $TMP/soundmon.py" | sha256sum -c --quiet - >/dev/null 2>&1 || { say "FAIL download/sha"; exit 1; }
cat > "$TMP/host.py" <<'PY'
import json, os, sys, time
pid, secs, path = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
HZ = os.sysconf("SC_CLK_TCK")
def cpu():
    return [int(x) for x in open("/proc/stat").readline().split()[1:9]]
def procs():
    r = {}
    for p in os.listdir("/proc"):
        if p.isdigit():
            try:
                s = open("/proc/%s/stat" % p).read()
                c = s[s.rindex(")") + 2:].split()
                r[int(p)] = (s[s.index("(") + 1:s.rindex(")")], int(c[11]) + int(c[12]), int(c[1]))
            except (OSError, ValueError, IndexError):
                pass
    return r
def wait(p):                                   # time the threads were ready to run but got no CPU (ns)
    r = {}
    try:
        for t in os.listdir("/proc/%d/task" % p):
            try:
                r[t] = int(open("/proc/%d/task/%s/schedstat" % (p, t)).read().split()[1])
            except (OSError, ValueError, IndexError):
                pass
    except OSError:
        pass
    return r
def cg():
    try:
        g = open("/proc/%d/cgroup" % pid).read().strip().splitlines()[-1].split(":", 2)[2]
        for l in open("/sys/fs/cgroup%s/cpu.stat" % g):
            if l.startswith("throttled_usec"):
                return int(l.split()[1])
    except (OSError, IndexError, ValueError):
        pass
    return 0
out = open(path, "w", buffering=1)
c, p, w, g, end = cpu(), procs(), wait(pid), cg(), time.time() + secs
while time.time() < end:
    time.sleep(1 - time.time() % 1)
    t = int(time.time()) - 1
    c2, p2, w2, g2 = cpu(), procs(), wait(pid), cg()
    d = [b - a for a, b in zip(c, c2)]; tot = max(1, sum(d))
    use = sorted(((v[1] - p[k][1]) * 100 // HZ, v[0], k) for k, v in p2.items() if k in p)
    kids = {pid} | {k for k, v in p2.items() if v[2] == pid}
    other = [(u, n) for u, n, k in reversed(use) if k not in kids and k != os.getpid() and u > 0][:2]
    out.write(json.dumps(dict(t=t, steal=100 * d[7] // tot, idle=100 * d[3] // tot, io=100 * d[4] // tot,
        bot=sum(u for u, n, k in use if k == pid), kids=sum(u for u, n, k in use if k in kids and k != pid),
        wait=max([(w2[k] - w[k]) // 1000000 for k in w2 if k in w] or [0]), thr=(g2 - g) // 1000,
        top=" ".join("%s:%d%%" % (n, u) for u, n in other))) + "\n")
    c, p, w, g = c2, p2, w2, g2
PY
cat > "$TMP/join.py" <<'PY'
import json, sys, time
def load(p):
    r = {}
    try:
        for l in open(p):
            try:
                x = json.loads(l); r[x["t"]] = x
            except (ValueError, KeyError):
                pass
    except OSError:
        pass
    return r
S, H = load(sys.argv[1]), load(sys.argv[2])
play = [t for t in S if S[t]["n"] >= 10]
if len(play) < 20:
    print("M4 RESULT=NO_SONG seconds_with_sound=%d of %d — a song must play in the voice chat during the measurement" % (len(play), len(H)))
    sys.exit()
play = sorted(play)[1:-1]
f = lambda k, T: sum(S[t][k] for t in T)
late = [t for t in play if S[t]["late"]]
net = [t for t in play if S[t]["nack"] or S[t]["lost"] or S[t]["rtt"] > 250]
print("M4 sound: sec=%d pkts/s=%d kbps=%d | late_seconds=%d maxgap=%dms missing=%d | net_seconds=%d nack=%d ping_lost=%d/%d rtt_max=%dms" % (
    len(play), f("n", play) / len(play), f("by", play) * 8 / 1000 / len(play), len(late), max(S[t]["gap"] for t in play), f("miss", play),
    len(net), f("nack", play), f("lost", play), f("req", play), max(S[t]["rtt"] for t in play)))
def avg(T):
    T = [t for t in T if t in H]
    if not T:
        return "none"
    a = lambda k: sum(H[t][k] for t in T) / len(T)
    return "n=%d steal=%.1f%% idle=%.0f%% io=%.1f%% bot=%.0f%% kids=%.0f%% wait=%.0fms throttled=%.0fms" % (len(T), a("steal"), a("idle"), a("io"), a("bot"), a("kids"), a("wait"), a("thr"))
print("M4 good seconds: " + avg([t for t in play if t not in late and t not in net]))
print("M4 late seconds: " + avg(late))
for t in sorted(late, key=lambda t: -S[t]["gap"])[:12]:
    h = H.get(t, {})
    print("M4 late %s gap=%dms steal=%s%% idle=%s%% io=%s%% bot=%s%% kids=%s%% wait=%sms thr=%sms top=%s" % ((time.strftime("%H:%M:%SZ", time.gmtime(t)), S[t]["gap"]) + tuple(h.get(k, "?") for k in ("steal", "idle", "io", "bot", "kids", "wait", "thr", "top"))))
for t in net[:8]:
    print("M4 net %s nack=%d ping_lost=%d rtt=%dms" % (time.strftime("%H:%M:%SZ", time.gmtime(t)), S[t]["nack"], S[t]["lost"], S[t]["rtt"]))
r = []
if len(late) * 50 >= len(play) or any(S[t]["gap"] > 150 for t in late):
    T = [t for t in late if t in H]
    m = lambda k, lim: sum(H[t][k] >= lim for t in T) * 2 >= max(1, len(T))
    r.append("SERVER_LATE(" + ("throttled-by-service-limit" if m("thr", 20) else "cpu-stolen-by-host" if m("steal", 5) else "cpu-busy" if m("wait", 40) else "inside-the-bot") + ")")
if len(net) * 50 >= len(play):
    r.append("NETWORK")
print("M4 RESULT=" + ("+".join(r) or "CLEAN — the server sends without holes"))
PY
say "M4 host=$(hostname) bot=$(systemctl is-active $SVC) release=$(basename "$(readlink -f "$APP/current")") cores=$(nproc) load=$(cut -d' ' -f1-3 /proc/loadavg) mem_avail=$(free -m | awk '/Mem:/{print $7}')MB swap_used=$(free -m | awk '/Swap:/{print $3}')MB"
say "M4 unit: $(systemctl show $SVC -p CPUQuotaPerSecUSec -p Nice -p MemoryMax -p MemoryCurrent -p NRestarts -p ActiveEnterTimestamp | tr '\n' ' ')"
say "M4 engine: $("$APP/venv4/bin/python" -I -c 'from importlib.metadata import version as v
for p in ("ntgcalls","py-tgcalls","kurigram","aiogram","yt-dlp"):
    try: print(p+"="+v(p),end=" ")
    except Exception: print(p+"=?",end=" ")' 2>/dev/null) ffmpeg=$(ffmpeg -version 2>/dev/null | head -1 | cut -d' ' -f3)"
echo "${Y}آهنگ باید همین حالا در ویسکال پخش باشد. $SECS ثانیه صبر کن و صفحه را نبند…${N}"
SINCE=$(date -u '+%Y-%m-%d %H:%M:%S'); U0=$(awk '/^Udp:/{n++; if(n==2) print $4+$6+$7}' /proc/net/snmp)
timeout $((SECS + 5)) python3 -I "$TMP/soundmon.py" run "$PID" "$TMP/s.jsonl" 2>"$TMP/err" & MON=$!
python3 -I "$TMP/host.py" "$PID" "$SECS" "$TMP/h.jsonl" 2>>"$TMP/err"
sleep 2; kill "$MON" 2>/dev/null; wait "$MON" 2>/dev/null; MON=
while IFS= read -r l; do say "$l"; done < <(python3 -I "$TMP/join.py" "$TMP/s.jsonl" "$TMP/h.jsonl" 2>&1 | tail -30 | cut -c1-230)
[ -s "$TMP/err" ] && say "M4 tool error: $(tail -1 "$TMP/err" | cut -c1-150)"
say "M4 same_pid=$([ "$(systemctl show $SVC -p MainPID --value)" = "$PID" ] && echo yes || echo NO) udp_errors_during=$(( $(awk '/^Udp:/{n++; if(n==2) print $4+$6+$7}' /proc/net/snmp) - U0 ))"
SL="$APP/logs/stall.log"; BL="$APP/logs/musicbot.log"
say "M4 freezes=$(grep -c 'LOOP STALL' "$SL" 2>/dev/null) last=$(date -u -r "$SL" '+%Y-%m-%d %H:%MZ' 2>/dev/null)"
if [ -f "$BL" ]; then
  c=""; for p in "play timeout" "play failed" "stream ended <3s" "end event missed" "chat lock waited" "downgraded" "died right after" "ERROR"; do c="$c [$p]=$(grep -cF -- "$p" "$BL")"; done
  say "M4 log since $(head -1 "$BL" | cut -c1-19):$c"
  while IFS= read -r l; do say "M4 l| $l"; done < <(tail -n 1500 "$BL" | grep -aE "play chat=|play timeout|play failed|stream ended|end event|lock waited|downgraded|WARNING|ERROR" | tail -n 12 | sed -E 's/[0-9]{6,}:[A-Za-z0-9_-]{20,}/<redacted>/g; s/-100[0-9]{6,}/CHAT/g; s#https?://[^ ]+#URL#g' | cut -c1-160)
fi
