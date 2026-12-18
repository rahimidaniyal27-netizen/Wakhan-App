#!/usr/bin/env bash
# READ-ONLY probe: (1) what audio-bitrate controls ntgcalls / py-tgcalls expose, (2) why video resolve fails.
# Changes nothing. No secrets printed.
APP=/opt/wakhan-musicbot
Y=$'\e[1;33m'; N=$'\e[0m'
cd "$APP/current" || exit 1
R=$(sudo -u wkmusic env WKMUSIC_BASE="$APP" timeout 150 "$APP/venv/bin/python" -u - <<'PY' 2>&1 | grep -v "^WARNING: \[youtube\]" | tail -45
import inspect, pathlib, re, time
import ntgcalls, pytgcalls
print("ntgcalls", getattr(ntgcalls, "__version__", "?"), "pytgcalls", getattr(pytgcalls, "__version__", "?"))
# 1) everything in ntgcalls that mentions bitrate / opus / audio description
for name in sorted(dir(ntgcalls)):
    obj = getattr(ntgcalls, name)
    low = name.lower()
    if any(k in low for k in ("audio", "bitrate", "opus", "media", "description")):
        attrs = [a for a in dir(obj) if not a.startswith("_")]
        print(f"NT {name}: {', '.join(attrs)[:230]}")
    if inspect.isclass(obj):
        for a in dir(obj):
            if "bitrate" in a.lower() or "opus" in a.lower():
                print(f"NT* {name}.{a}")
try:
    print("NT AudioDescription init:", ntgcalls.AudioDescription.__init__.__doc__[:300].replace("\n", " "))
except Exception as e:
    print("NT AudioDescription doc ERR", type(e).__name__)
# 2) py-tgcalls source lines that build the audio description / mention bitrate
root = pathlib.Path(pytgcalls.__file__).parent
for p in sorted(root.rglob("*.py")):
    try:
        txt = p.read_text(errors="ignore").splitlines()
    except OSError:
        continue
    for i, line in enumerate(txt, 1):
        if re.search(r"bitrate|AudioDescription\(", line):
            print(f"PY {p.relative_to(root)}:{i}: {line.strip()[:150]}")
# 3) video resolve inside the bot code
from app.sources import youtube as yt
A = pathlib.Path("/opt/wakhan-musicbot")
yt.configure(A / "data/youtube-cookies.txt", "", A / "cache/yt-dlp")
import concurrent.futures as cf
ex = cf.ThreadPoolExecutor(1)
for q, kind in (("Ahmad Zahir Laili Jan", "audio"), ("Ahmad Zahir Laili Jan", "video"), ("شایع", "audio"), ("شایع", "video")):
    t = time.time()
    fut = ex.submit(yt._extract, q, kind, str(A / "bin/deno"))
    try:
        r = fut.result(timeout=30)
        print(f"Y {kind} {q[:12]}: OK {time.time()-t:.1f}s h={r.height if r else '-'} dur={r.duration if r else '-'}")
    except cf.TimeoutError:
        print(f"Y {kind} {q[:12]}: HANG >30s")
        break
    except Exception as e:
        print(f"Y {kind} {q[:12]}: ERR {time.time()-t:.1f}s {type(e).__name__}: {str(e).splitlines()[0][:160]}")
import os; os._exit(0)
PY
)
echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "$R"
grep -E "resolve attempt|fetch|play failed|play timeout" "$APP/logs/musicbot.log" | tail -5 | cut -c12-170
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
