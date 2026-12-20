#!/usr/bin/env bash
# WAKHAN Guard — read-only look at the anti-porn side of the live bot (Oracle server), before the upgrade.
# Changes nothing, installs nothing, restarts nothing. Prints no token or key.
set -u
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
say(){ printf '%s\n' "$*"; }
say "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
say "APSCAN $(date -u +%FT%TZ) host=$(hostname) arch=$(uname -m) cores=$(nproc) ram_free=$(free -m | awk '/Mem:/{print $7}')MB disk_free=$(df -h / | awk 'NR==2{print $4}')"
say "cpu=$(lscpu 2>/dev/null | awk -F: '/Model name/{gsub(/^ +/,"",$2);print $2; exit}') flags_dotprod=$(grep -m1 -oE 'asimddp' /proc/cpuinfo || echo no)"
PY="$APP/venv/bin/python"
say "venv_python=$($PY -V 2>&1) service=$(systemctl is-active wakhan-guard) rss=$(( $(systemctl show -p MemoryCurrent --value wakhan-guard 2>/dev/null || echo 0) / 1048576 ))MB"
say "packages:"
$PY -m pip list 2>/dev/null | grep -iE '^(nudenet|onnxruntime|onnx |torch|torchvision|timm|transformers|opencv|pillow|numpy|rlottie|imagehash|aiogram|aiohttp|huggingface)' | awk '{print "  "$1"="$2}'
say "models_on_disk:"
find "$APP" /home/ubuntu/.cache /root/.cache -maxdepth 6 -type f \( -name '*.onnx' -o -name '*.pt' -o -name '*.safetensors' -o -name '*.pth' \) 2>/dev/null \
  | grep -v site-packages | head -10 | while read -r f; do say "  $f $(( $(stat -c %s "$f") / 1048576 ))MB"; done
$PY - <<'PY' 2>/dev/null
import nudenet, os
d = os.path.dirname(nudenet.__file__)
print("  nudenet_pkg_models: " + ", ".join(f"{f}({os.path.getsize(os.path.join(d, f)) // 1048576}MB)" for f in os.listdir(d) if f.endswith(".onnx")))
PY
say "settings (anti-porn related, all groups):"
python3 - "$APP/data/wakhan.db" <<'PY'
import json, sqlite3, sys, collections, time
c = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
rows = c.execute("select chat_id, settings, paid_until, porn_until from groups").fetchall()
lv, act, on, paid = collections.Counter(), collections.Counter(), 0, 0
for cid, s, pu, ppu in rows:
    try: s = json.loads(s or "{}")
    except Exception: s = {}
    lv[s.get("porn_level", 3)] += 1; act[s.get("porn_action", "delete")] += 1; on += bool(s.get("porn", 1))
    paid += (ppu or 0) > time.time()
print(f"  groups={len(rows)} porn_on={on} porn_paid_now={paid} levels={dict(lv)} actions={dict(act)}")
since = int(time.time()) - 7 * 86400
k = c.execute("select kind, count(*) from logs where ts>=? group by kind order by 2 desc limit 25", (since,)).fetchall()
print("  logs_7d: " + " ".join(f"{a}={b}" for a, b in k))
print(f"  bad_media_cache={c.execute('select count(*) from bad_media').fetchone()[0]}")
PY
say "journal (last 7 days, anti-porn lines, counts only):"
journalctl -u wakhan-guard --since "7 days ago" --no-pager -o cat 2>/dev/null | grep -iE 'nsfw|porn|sightengine|specialist|classif|unknown' \
  | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g; s/[0-9]{5,}/N/g; s/[A-Za-z0-9_-]{30,}/X/g' | cut -c1-90 | sort | uniq -c | sort -rn | head -15
say "errors_7d=$(journalctl -u wakhan-guard --since '7 days ago' --no-pager -o cat 2>/dev/null | grep -cE 'Traceback|ERROR')"
say "speed test (one synthetic image, current model):"
cd "$APP" && timeout 120 $PY - <<'PY' 2>&1 | tail -3
import time, numpy as np, cv2, tempfile, os
img = (np.random.rand(720, 720, 3) * 255).astype("uint8")
p = os.path.join(tempfile.mkdtemp(), "t.jpg"); cv2.imwrite(p, img)
t = time.time()
from nudenet import NudeDetector
d = NudeDetector(); t1 = time.time()
for _ in range(5): d.detect(p)
print(f"  load={t1 - t:.2f}s per_image={(time.time() - t1) / 5 * 1000:.0f}ms")
PY
say "APSCAN_DONE"
say "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
