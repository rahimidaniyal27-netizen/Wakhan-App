#!/usr/bin/env bash
# WAKHAN Guard — «هایپر ویژن» v2 (hyper 2, mini app rev 12):
#   * a second opinion (SigLIP2 so400m, 1.6 GB from Hugging Face, sha256-pinned) before ANY automatic removal — no agreement, no removal;
#   * a memory of admin decisions (wk_hv_mem): a picture marked «سالم است» / «اشتباه بود» is never raised again in that group,
#     a picture confirmed bad is removed at once next time;
#   * caption/text fusion, crops (tiles) for the review level only, clearer card buttons (پاک کن / سالم است);
#   * prompt bank 304 for both models (cartoon/meme drug use).
# Changes wkhyper.py, wmini.py and model files only. Backup first; automatic rollback on any failure (model files stay; harmless).
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=254cf7b3a263bdc5d63c13ead517d5cd85193a30
MODEL_URL=https://huggingface.co/onnx-community/siglip2-so400m-patch16-256-ONNX/resolve/main/onnx/vision_model.onnx
SHA_MODEL=2415065fbb48adfbc675ce65d8ed8eec057a8317fcdb2144032e84f645e59709
SIZE_MODEL=1712134973
declare -A NEW=([wkhyper.py]=9297d8f4e967ea7572fde91606cbc8b49bde984976f94c47256895acd5f6c396 [wmini.py]=3b7c0c901984171c9237204cd6e3bef6ad3f6c4f61edbccdba8cb6edd667a865 [models/hv_text_so400m.npz]=4d9fa1074ca00910ac5595cb23aeac4e2ba583cb4a581b9d93578d9538baf421 [models/hv_text.npz]=77abc40abab3c93860c38bea2a7c6b6632cc94256477525b3015b5c483ffd4ff)
OLD_WKHYPER=8ce0498c9b180f367d6d6837b9d452e60d9c0cbf50518644309d7aab38d04788
OLD_WMINI=d88f0662107912a2b809f72be5ae32e05ef9614d0a1a6093c324fd60207e8a36
OLD_TXT_A=85d00a571f0f0a18fc4df78eb0ac421ac117cc0a0f4a787c074e82272bd37017   # hyper 1 bank (285)
OLD_TXT_B=77abc40abab3c93860c38bea2a7c6b6632cc94256477525b3015b5c483ffd4ff   # hyper 1c bank (304)
CODE="wkhyper.py wmini.py"
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
RED='s/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g; s/AIza[0-9A-Za-z_-]{20,}/<redacted>/g; s/([?&](key|token)=)[^& ]+/\1<redacted>/g'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
sha(){ sha256sum < "$1" 2>/dev/null | cut -d' ' -f1; }
MD="$APP/models"
say "host=$(hostname) bot=$(systemctl is-active $SVC) cores=$(nproc) free_disk=$(df -h "$APP" | awk 'NR==2{print $4}') ram_free_mb=$(free -m | awk '/Mem:/{print $7}')"
[ -f "$APP/wkhyper.py" ] && [ -f "$MD/siglip2v.onnx" ] && [ -f "$MD/hv_text.npz" ] && grep -q WK_HYPER_V1 "$APP/bot.py" || { say "${R}FAIL hyper 1 is not installed — run hyper1 first${N}"; exit 1; }
done_all=1; for f in $CODE; do [ "$(sha "$APP/$f")" = "${NEW[$f]}" ] || done_all=0; done
[ "$(sha "$MD/hv_text_so400m.npz")" = "${NEW[models/hv_text_so400m.npz]}" ] || done_all=0
[ "$(sha "$MD/hv_text.npz")" = "${NEW[models/hv_text.npz]}" ] || done_all=0
if [ $done_all = 1 ] && [ -f "$MD/siglip2so.onnx" ]; then
  if systemctl is-active --quiet "$SVC"; then say "${G}HYPER2_LIVE already installed${N}"; exit 0; fi
  say "${R}FAIL hyper 2 files are in place but the service is not active — check: journalctl -u $SVC -n 30${N}"; exit 1
fi
[ "$(sha "$APP/wkhyper.py")" = "$OLD_WKHYPER" ] || { say "${R}FAIL wkhyper.py on the server is not the hyper 1 version; nothing changed${N}"; exit 1; }
[ "$(sha "$APP/wmini.py")" = "$OLD_WMINI" ] || { say "${R}FAIL wmini.py on the server is not the mini app rev 11 version; nothing changed${N}"; exit 1; }
T=$(sha "$MD/hv_text.npz"); [ "$T" = "$OLD_TXT_A" ] || [ "$T" = "$OLD_TXT_B" ] || { say "${R}FAIL models/hv_text.npz on the server is not a hyper 1 / 1c bank; nothing changed${N}"; exit 1; }
[ "$(df --output=avail -B1 "$APP" | tail -1)" -gt 4000000000 ] || { say "${R}FAIL less than 4 GB free on disk${N}"; exit 1; }
[ "$(free -m | awk '/Mem:/{print $7}')" -gt 4000 ] || { say "${R}FAIL less than 4 GB RAM free${N}"; exit 1; }
TMP=$(mktemp -d); trap 'rm -rf "$TMP"; finish' EXIT
mkdir -p "$TMP/models"
for f in "${!NEW[@]}"; do curl --proto '=https' --tlsv1.2 -fsSL --max-time 180 -o "$TMP/$f" "$RAW/$CODE_COMMIT/guardap/$f" && [ "$(sha "$TMP/$f")" = "${NEW[$f]}" ] || { say "FAIL download/sha $f"; exit 1; }; done
# ---- the big model (1.6 GB) straight from Hugging Face; resumable; kept when already present and intact
if ! { [ -f "$MD/siglip2so.onnx" ] && [ "$(stat -c %s "$MD/siglip2so.onnx")" = "$SIZE_MODEL" ] && [ "$(sha "$MD/siglip2so.onnx")" = "$SHA_MODEL" ]; }; then
  say "دانلود مدلِ نظر دوم (1.6 گیگابایت) — چند دقیقه طول می‌کشد و صفحه ساکت می‌ماند"
  for try in 1 2 3 4; do
    curl --proto '=https' --tlsv1.2 -fsSL --max-time 3000 -C - -o "$MD/siglip2so.onnx.part" "$MODEL_URL" && break
    sleep 8
  done
  [ "$(sha "$MD/siglip2so.onnx.part")" = "$SHA_MODEL" ] || { [ "$(stat -c %s "$MD/siglip2so.onnx.part" 2>/dev/null || echo 0)" -ge "$SIZE_MODEL" ] && rm -f "$MD/siglip2so.onnx.part"; say "${R}FAIL model download/sha (siglip2so.onnx) — nothing changed (run the same command again; the download resumes)${N}"; exit 1; }
  mv -f "$MD/siglip2so.onnx.part" "$MD/siglip2so.onnx"
  say "model=downloaded"
else
  say "model=already present"
fi
chown "$OWN" "$MD/siglip2so.onnx"; chmod 644 "$MD/siglip2so.onnx"
# ---- preflight: the new code with both models, in a staging copy (nothing in $APP touched yet)
mkdir -p "$TMP/stage/models" && cp -a "$APP"/*.py "$TMP/stage/" && for f in $CODE; do cp "$TMP/$f" "$TMP/stage/"; done
cp -a "$APP/wkid_fonts" "$TMP/stage/" 2>/dev/null || true
ln -s "$MD/siglip2v.onnx" "$TMP/stage/models/siglip2v.onnx"; ln -s "$MD/siglip2so.onnx" "$TMP/stage/models/siglip2so.onnx"
cp "$TMP/models/hv_text.npz" "$TMP/stage/models/"; cp "$TMP/models/hv_text_so400m.npz" "$TMP/stage/models/"
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" env WK_APP="$APP" timeout 400 "$PY" - <<'PYF' 2>&1 | tee "$TMP/pf.log" | grep -E '^PF'
import py_compile, sys, os, time, io
for f in ("wkhyper.py", "wmini.py", "wpanel.py", "wlog.py"):
    py_compile.compile(f, doraise=True)
print("PF compile=OK")
sys.path.insert(0, ".")
import wkhyper, wmini, wpanel
print("PF rev=" + ("OK" if wkhyper.HYPER_REV == 2 and wmini.MINI_REV == 12 and wpanel.PANEL_REV == 25 else "FAIL %s/%s/%s" % (wkhyper.HYPER_REV, wmini.MINI_REV, wpanel.PANEL_REV)))
need = ("ready_so", "analyse_so", "second_opinion", "mem_add", "mem_lookup", "memory_says", "text_boost", "frame_embs", "_remember", "branch", "decide", "pending", "on_callback")
print("PF api=" + ("OK" if all(callable(getattr(wkhyper, a, None)) for a in need) else "FAIL"))
import wexceptions as E, nsfw, wmedia_review, wbetray, wkvision
deps = [(E, "REMOVED"), (E, "may_enforce"), (E, "signature"), (E, "media_keys"), (E, "current"), (nsfw, "CACHE"), (nsfw, "REVISION"), (nsfw, "check"),
        (nsfw, "read_images"), (nsfw, "scan_order"), (wmedia_review, "trace"), (wbetray, "alert"), (wkvision, "enrich"), (wkvision, "begin")]
print("PF deps=" + ("OK" if all(hasattr(m, a) for m, a in deps) else "FAIL " + ",".join(a for m, a in deps if not hasattr(m, a))))
import numpy as np
zb = np.load("models/hv_text.npz"); zs = np.load("models/hv_text_so400m.npz")
print("PF banks=" + ("OK" if len(zb["names"]) == 304 and len(zs["names"]) == 304 and list(zb["names"]) == list(zs["names"]) and zs["vecs"].shape == (304, 1152) else "FAIL"))
t0 = time.time(); ok1 = wkhyper.ready(); t1 = time.time(); ok2 = wkhyper.ready_so(); t2 = time.time()
print("PF vision=" + ("OK base=%.1fs so400m=%.1fs" % (t1 - t0, t2 - t1) if ok1 and ok2 else "FAIL base=%s so=%s" % (ok1, ok2)))
if ok1 and ok2:
    from PIL import Image
    im = Image.fromarray((np.random.default_rng(0).random((320, 240, 3)) * 255).astype("uint8")); im.save("pf.jpg")
    b = io.BytesIO(); im.save(b, "JPEG")
    t3 = time.time(); d = wkhyper.analyse("pf.jpg", tiles=True); ms = (time.time() - t3) * 1000
    t4 = time.time(); ds = wkhyper.analyse_so(b.getvalue()); ms2 = (time.time() - t4) * 1000
    t5 = time.time(); ds = wkhyper.analyse_so(b.getvalue()); ms3 = (time.time() - t5) * 1000
    print("PF frame_ms base=%.0f so400m=%.0f/%.0f noise: gore=%.2f drugs=%.2f so_gore=%.2f" % (ms, ms2, ms3, d["gore"], d["drugs"], ds["gore"]))
    print("PF noise_clean=" + ("OK" if max(d[c] for c in wkhyper.CATS) < .5 and max(ds[c] for c in wkhyper.CATS) < .5 else "FAIL"))
    print("PF text=" + ("OK" if wkhyper.text_boost("فروش تریاک پیوی") == ("drugs",) and wkhyper.text_boost("عکس قدیمی") == () else "FAIL"))
    v = wkhyper.verdict({"__HV_gore__": .95, "__HV_child__": 0.0, "__HV_topi__": 0.0}, {})
    print("PF verdict=" + ("OK" if v and v["cat"] == "gore" and v["action"] == "delete" and v.get("sure") is False else "FAIL"))
    v2 = wkhyper.verdict({"__HV_drugs__": .40, "__HV_t_drugs__": .95, "__HV_child__": 0.0, "__HV_topi__": 0.0}, {})
    print("PF tiles_review_only=" + ("OK" if v2 and v2["action"] == "review" else "FAIL %s" % (v2,)))
    v3 = wkhyper.verdict({"__HV_drugs__": .95, "__HV_tobacco__": .40, "__HV_child__": 0.0, "__HV_topi__": 0.0}, {})
    print("PF tobacco_guard=" + ("OK" if not v3 or v3["action"] != "delete" else "FAIL"))
    print("PF buttons=" + ("OK" if "سالم است" in open("wkhyper.py", encoding="utf-8").read() and '"v_ok": "سالم است"' in open("wmini.py", encoding="utf-8").read() else "FAIL"))
from aiohttp import web
import types, logging
fakeB = types.SimpleNamespace(log=logging.getLogger("pf"), OWNER=1, WEBAPP_URL="https://sub.kabulcafe.uk/wk/")
app = web.Application()
wmini.install(app, {"check_init": lambda raw: None, "B": fakeB, "__file__": "web.py"})
paths = sorted({r.resource.canonical for r in app.router.routes() if r.resource is not None})
req = ["/wk/s", "/wk/api/s/me", "/wk/api/s/g/{cid}", "/wk/api/s/g/{cid}/set", "/wk/api/s/g/{cid}/queue", "/wk/api/s/help"]
print("PF routes=" + ("OK" if all(p in paths for p in req) else "FAIL"))
import sqlite3 as _sq
_c = _sq.connect("file:%s/data/wakhan.db?mode=ro" % os.environ.get("WK_APP", "/home/ubuntu/wakhan"), uri=True)
_t = {r[0] for r in _c.execute("select name from sqlite_master where type='table'")}
print("PF tables=" + ("OK" if {"logs", "wk_review", "wakhan_clean_media"} <= _t else "FAIL " + ",".join(sorted({"logs", "wk_review", "wakhan_clean_media"} - _t))))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
for k in compile rev api deps banks vision noise_clean text verdict tiles_review_only tobacco_guard buttons routes tables; do
  grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL ($k) — nothing changed${N}"; while IFS= read -r l; do say "  $l"; done < <(grep -v '^PF' "$TMP/pf.log" | tail -3 | sed -E "$RED" | cut -c1-160); exit 1; }
done
# ---- install: verified backup, new files, restart, verify both models + mini app, roll back on failure or interrupt
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-hyper2-$TS"
mkdir -p "$BK" && for f in $CODE; do cp -a "$APP/$f" "$BK/"; done && cp -a "$MD/hv_text.npz" "$BK/hv_text.npz" \
  && [ "$(sha "$BK/wkhyper.py")" = "$OLD_WKHYPER" ] && [ "$(sha "$BK/wmini.py")" = "$OLD_WMINI" ] && [ "$(sha "$BK/hv_text.npz")" = "$T" ] || { say "${R}FAIL backup; nothing changed${N}"; exit 1; }
rollback(){ for f in $CODE; do cp -a "$BK/$f" "$APP/$f"; done; cp -a "$BK/hv_text.npz" "$MD/hv_text.npz"; rm -f "$MD/hv_text_so400m.npz"; chown "$OWN" "$APP/wkhyper.py" "$APP/wmini.py" "$MD/hv_text.npz"; }
trap 'rollback; systemctl restart "$SVC"; say "${R}INTERRUPTED -> rollback${N} backup=$BK"; exit 1' INT TERM
inst_ok=1
for f in $CODE; do install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/$f" "$APP/$f" || inst_ok=0; done
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/models/hv_text.npz" "$MD/hv_text.npz" || inst_ok=0
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/models/hv_text_so400m.npz" "$MD/hv_text_so400m.npz" || inst_ok=0
[ $inst_ok = 1 ] || { rollback; say "${R}FAIL install; old files restored${N}"; exit 1; }
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemctl restart "$SVC"
ok=0
for i in $(seq 1 45); do
  sleep 2
  J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)
  grep -q "Run polling for bot" <<< "$J" && ok=1 && break
  systemctl is-active --quiet "$SVC" || break
done
# both models warm up in a background thread: wait for their journal lines (the big one takes a few seconds)
for i in $(seq 1 60); do journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -E "second opinion (ready|unavailable)|hyper vision unavailable" >/dev/null && break; sleep 2; done; sleep 5
J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)
TB=$(grep -c Traceback <<< "$J")
PW=$(grep -c "panel:\|wmini:\|hyper install\|hyper wrap\|hyper tables\|hyper: missing" <<< "$J")
HV=$(grep -c "hyper vision ready (siglip2 base/16-256, 304 prompts, rev 2)" <<< "$J")
SO=$(grep -c "second opinion ready" <<< "$J")
MR=$(grep -c "mini app rev 12 at /wk/s" <<< "$J")
HU=$(grep -c "hyper vision unavailable\|second opinion unavailable" <<< "$J")
H1=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/s" 2>/dev/null || echo 000)
H3=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/api/s/me" 2>/dev/null || echo 000)
say "journal: polling=$ok tracebacks=$TB module_errors=$PW hyper2_ready=$HV second_opinion_ready=$SO mini12=$MR unavailable=$HU page=$H1 api_noauth=$H3 ram_free_mb=$(free -m | awk '/Mem:/{print $7}')"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$PW" = 0 ] && [ "$HV" = 1 ] && [ "$SO" = 1 ] && [ "$MR" = 1 ] && [ "$HU" = 0 ] && [ "$H1" = 200 ] && [ "$H3" = 401 ]; then
  trap - INT TERM
  say "${G}HYPER2_LIVE${N} backup=$BK"
  say "${Y}بعدی: چیزی برای تنظیم نیست. آزمایش: کارتون کوکائین ← پاک (هر دو مدل موافق)؛ اسلحه ← کارت خاکستری؛ «سالم است» روی کارت = آن عکس دیگر در این گروپ گزارش نمی‌شود${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do say "  $l"; done < <(grep -E "Error|Traceback|hyper|wmini|mini app" <<< "$J" | tail -8 | sed -E "$RED" | cut -c1-160)
  rollback; trap - INT TERM; systemctl restart "$SVC"; sleep 8
  if [ "$(sha "$APP/wkhyper.py")" = "$OLD_WKHYPER" ] && [ "$(sha "$APP/wmini.py")" = "$OLD_WMINI" ] && [ "$(sha "$MD/hv_text.npz")" = "$T" ]; then say "rollback=$(systemctl is-active $SVC) (hyper 1 restored; the big model file stays in models/ and is harmless)"; else say "${R}ROLLBACK_FAILED backup=$BK${N}"; fi
  exit 1
fi
