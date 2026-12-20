#!/usr/bin/env bash
# WAKHAN Guard — read-only speed test of the anti-porn models (changes nothing, no restart).
set -u
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "BENCH $(date -u +%FT%TZ) host=$(hostname) load=$(cut -d' ' -f1-3 /proc/loadavg) build=$(systemctl is-active wk-tgapi-build 2>/dev/null) tgapi=$(systemctl is-active telegram-bot-api 2>/dev/null)"
cd "$APP" && sudo -u ubuntu timeout 300 "$APP/venv/bin/python" - <<'PY' 2>&1 | grep -E '^B '
import io, os, tempfile, time, numpy as np
from PIL import Image
import wkvision
t = time.time(); wkvision.ready(); print(f"B load+warm={time.time()-t:.1f}s")
d = tempfile.mkdtemp(); p = os.path.join(d, "s.jpg")
Image.fromarray(np.full((640, 480, 3), (224, 172, 140), np.uint8)).save(p)
im = wkvision._rgb(p)
def bench(name, fn, n=5):
    fn(); t = time.time()
    for _ in range(n): fn()
    print(f"B {name}={(time.time()-t)/n*1000:.0f}ms")
bench("marqo", lambda: wkvision._S["marqo"].run(None, {"x": wkvision._prep_marqo(im)}))
bench("eva_int8", lambda: wkvision._S["eva8"].run(None, {"x": wkvision._prep_eva(im)}), 3)
bench("eva_full", lambda: wkvision._S["eva"].run(None, {"x": wkvision._prep_eva(im)}), 3)
bench("nudenet640", lambda: wkvision._S["big"].detect(p), 3)
import nsfw
fr = []
for i in range(16):
    b = io.BytesIO(); Image.fromarray(np.full((480, 360, 3), (224 - i, 172, 140), np.uint8)).save(b, "JPEG"); fr.append(b.getvalue())
t = time.time(); nsfw.classify_images(fr, "video", 3); print(f"B video16_worst_case={time.time()-t:.1f}s")
b = io.BytesIO(); Image.fromarray(np.full((480, 360, 3), (40, 90, 160), np.uint8)).save(b, "JPEG")
t = time.time(); nsfw.classify_images([b.getvalue()], "photo", 2); print(f"B normal_photo={(time.time()-t)*1000:.0f}ms")
PY
echo "BENCH_DONE"
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
