#!/usr/bin/env bash
# WAKHAN Guard — read-only scan before «Hyper Vision»: how nsfw.py / wkvision run today, how media and edited messages
# reach the detector, which models and libraries exist, CPU/RAM/disk headroom. Reads code, database and logs read-only;
# changes nothing; prints no secrets.
set -uo pipefail
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
[ "$(hostname)" = afg-vpn-vcn ] || { echo "FAIL wrong server"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U' "$APP/bot.py")
echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
echo "S7 host=$(hostname) cores=$(nproc) ram_mb=$(free -m | awk '/Mem:/{print $2"/"$7}') disk_avail=$(df -h "$APP" | awk 'NR==2{print $4}')"
echo "S7 ffmpeg=$( (ffmpeg -version 2>/dev/null || echo missing) | head -1 | cut -c1-60)"
echo "S7 hf_reach=$(curl -sS -o /dev/null -w '%{http_code}' --max-time 10 https://huggingface.co/api/models/openai/clip-vit-base-patch32 2>/dev/null || echo err)"
ls -l "$APP/models" 2>/dev/null | awk 'NR>1{printf "S7 model %s %.1fMB\n",$9,$5/1048576}'
find "$APP" -maxdepth 3 -name '*.onnx' -not -path "$APP/models/*" -printf 'S7 onnx_elsewhere %p %.1fMB\n' 2>/dev/null | head -8 | sed "s/ \([0-9.]*\)MB/ \1MB/"
cd "$APP" && sudo -u "$OWN" timeout 90 "$PY" - <<'PYF' 2>&1 | grep -E '^S7' | cut -c1-230
import sys, re, ast, sqlite3, time, os, importlib
sys.path.insert(0, ".")
RED = re.compile(r"\d{6,}:[A-Za-z0-9_-]{20,}|[A-Za-z0-9+_-]{40,}")
def out(*a):
    s = " ".join(str(x) for x in a).replace("\n", " ")
    print("S7 " + RED.sub("<redacted>", s)[:225])
out("py", sys.version.split()[0])
for m in ("onnxruntime", "numpy", "PIL", "cv2", "torch", "transformers", "tokenizers", "open_clip", "nudenet", "imagehash", "rapidocr_onnxruntime"):
    try:
        mod = importlib.import_module(m)
        v = getattr(mod, "__version__", "?")
        extra = ""
        if m == "onnxruntime":
            try:
                extra = " providers=" + ",".join(mod.get_available_providers())
            except Exception:
                pass
        out("lib", m, v, extra)
    except Exception as e:
        out("lib", m, "missing")
# ---- nsfw.py static view (no import, no model load)
try:
    src = open("nsfw.py", encoding="utf-8").read()
    tree = ast.parse(src)
    for n in tree.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            nm = n.targets[0].id
            if nm in ("REVISION", "LEVELS", "MAX_FRAMES", "FRAMES", "FRAME_LIMIT", "BUDGET") or re.search(r"LEVEL|THRESH|LIMIT|FRAME|VIOL|GORE|BLOOD|MAX_|BUDGET|TIMEOUT", nm):
                out("nsfw.const", nm, "=", ast.get_source_segment(src, n.value)[:150])
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = [a.arg for a in n.args.args]
            doc = (ast.get_docstring(n) or "").split("\n")[0][:70]
            out("nsfw.def", ("async " if isinstance(n, ast.AsyncFunctionDef) else "") + n.name + "(" + ",".join(args) + ")", "|", doc)
    lines = src.split("\n")
    for key in ("graphic_violence", "violence", "gore", "blood"):
        hits = [i for i, l in enumerate(lines) if key in l.lower()]
        out("nsfw.grep", key, "lines=", len(hits), "first=", hits[:8])
        for i in hits[:4]:
            out("nsfw.line", i + 1, "|", lines[i].strip()[:170])
    fr = [i + 1 for i, l in enumerate(lines) if re.search(r"ffmpeg|frames?\b|\.webm|\.tgs|animation|sticker|video_note|edit", l)]
    out("nsfw.media_lines", len(fr), fr[:30])
    for i in fr[:14]:
        out("nsfw.m", i, "|", lines[i - 1].strip()[:170])
except Exception as e:
    out("nsfw.err", e)
# ---- bot.py static view
try:
    src = open("bot.py", encoding="utf-8").read()
    lines = src.split("\n")
    out("bot.lines", len(lines))
    call = [i + 1 for i, l in enumerate(lines) if re.search(r"\bnsfw\.", l)]
    out("bot.nsfw_calls", len(call), call[:40])
    for i in call[:24]:
        out("bot.c", i, "|", lines[i - 1].strip()[:170])
    ed = [i + 1 for i, l in enumerate(lines) if re.search(r"edited|edit_date", l)]
    out("bot.edited_lines", len(ed), ed[:25])
    for i in ed[:12]:
        out("bot.e", i, "|", lines[i - 1].strip()[:170])
    au = [i + 1 for i, l in enumerate(lines) if "allowed_updates" in l]
    out("bot.allowed_updates", au[:5])
    for i in au[:4]:
        for j in range(i - 1, min(i + 4, len(lines))):
            out("bot.au", j + 1, "|", lines[j].strip()[:170])
    gv = [i + 1 for i, l in enumerate(lines) if "graphic_violence" in l]
    out("bot.graphic_violence_lines", len(gv), gv[:20])
    for i in gv[:10]:
        for j in range(max(0, i - 2), min(i + 2, len(lines))):
            out("bot.gv", j + 1, "|", lines[j].strip()[:170])
    h = [i + 1 for i, l in enumerate(lines) if re.search(r"F\.(photo|video|sticker|animation|document|video_note)\b", l)]
    out("bot.media_handlers", len(h), h[:30])
    for i in h[:12]:
        out("bot.h", i, "|", lines[i - 1].strip()[:170])
    pp = [i + 1 for i, l in enumerate(lines) if re.search(r"get_user_profile_photos|profile_photo|getUserProfilePhotos", l)]
    out("bot.profile_photo_lines", len(pp), pp[:12])
    dl = [i + 1 for i, l in enumerate(lines) if re.search(r"download\(|download_file|getFile|get_file\(", l)]
    out("bot.download_lines", len(dl), dl[:15])
    for i in dl[:6]:
        out("bot.d", i, "|", lines[i - 1].strip()[:170])
except Exception as e:
    out("bot.err", e)
# ---- every module: edited-message handling, vision users
for f in sorted(x for x in os.listdir(".") if x.endswith(".py")):
    try:
        s = open(f, encoding="utf-8").read()
    except Exception:
        continue
    ne = len(re.findall(r"edited_message|edited_channel_post|\.edit_date|F\.edited", s))
    nv = len(re.findall(r"wkvision|nsfw\.|classify_images", s))
    if ne or nv:
        out("mod", f, "edited_refs=%d vision_refs=%d" % (ne, nv))
# ---- database (read-only): tables, media log volume
try:
    c = sqlite3.connect("file:data/wakhan.db?mode=ro", uri=True)
    tabs = [r[0] for r in c.execute("select name from sqlite_master where type='table' order by name")]
    out("db.tables", len(tabs), ",".join(tabs)[:200])
    out("db.tables2", ",".join(tabs)[200:420])
    out("db.groups", c.execute("select count(*) from groups").fetchone()[0], "paid_now=", c.execute("select count(*) from groups where paid_until>?", (int(time.time()),)).fetchone()[0])
    for t in tabs:
        if re.search(r"log|event|fp|finger|hash|review|vision|media", t):
            cols = [r[1] for r in c.execute("pragma table_info(%s)" % t)]
            cnt = c.execute("select count(*) from %s" % t).fetchone()[0]
            out("db.t", t, cnt, ",".join(cols)[:150])
            kcol = next((k for k in ("kind", "action", "what", "type", "reason") if k in cols), None)
            tcol = next((k for k in ("ts", "time", "created", "at") if k in cols), None)
            if kcol and tcol and cnt:
                try:
                    rows = c.execute("select %s, count(*) from %s where %s>=? group by 1 order by 2 desc limit 14" % (kcol, t, tcol), (int(time.time()) - 7 * 86400,)).fetchall()
                    out("db.k7d", t, ";".join("%s:%d" % (str(r[0])[:28], r[1]) for r in rows))
                except Exception as e:
                    out("db.k7d_err", t, e)
except Exception as e:
    out("db.err", e)
print("S7 end")
PYF
echo "S7 journal_vision_24h=$(sudo journalctl -u wakhan-guard --since '-24h' --no-pager 2>/dev/null | grep -ci 'vision\|nsfw')"
sudo journalctl -u wakhan-guard --since '-3d' --no-pager 2>/dev/null | grep -i 'wakhan.vision\|vision:' | tail -6 | sed -E 's/[0-9]{6,}:[A-Za-z0-9_-]{20,}/<redacted>/g' | cut -c1-200 | sed 's/^/S7 j| /'
echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
