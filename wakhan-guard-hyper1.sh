#!/usr/bin/env bash
# WAKHAN Guard — «هایپر ویژن» v1 (panel 25 / mini app rev 11): local SigLIP2 zero-shot categories (gore, violence, child abuse,
# animal abuse, drugs-not-tobacco, weapon, hate symbols, self-harm; child escalation) next to the anti-porn models.
# Installs wkhyper.py + model (siglip2v.onnx from Hugging Face, sha256-pinned) + prompt embeddings, updates wpanel/wmini/mini.html/wlog,
# patches bot.media_pipeline (WK_HYPER_V1). Backup first; automatic rollback of every code file on any failure.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=4253725ddd57cd952a834c8a73f85c12c8548f0e
MODEL_URL=https://huggingface.co/onnx-community/siglip2-base-patch16-256-ONNX/resolve/main/onnx/vision_model.onnx
SHA_MODEL=f5cb16728a704703f05516ded628397e11dbca4de2eb5db04b0c0bcee988aa7a
SIZE_MODEL=371992072
declare -A NEW=([wkhyper.py]=8ce0498c9b180f367d6d6837b9d452e60d9c0cbf50518644309d7aab38d04788 [wpanel.py]=4dfb1f9b43cebeccf063ca2ae49ce5e2ed225b2e3da7f9dc875833b6306924e1 [wmini.py]=d88f0662107912a2b809f72be5ae32e05ef9614d0a1a6093c324fd60207e8a36 [mini.html]=166472bd88eb0ecc8c428b8d090103856034116883e4154cb39416a3d318c79a [wlog.py]=20e224f6508eaa5c4f638efb34cd3ff17d542e1bdb5f958534bd0d81ee18164c [patch_hyper.py]=bb5504ac9a60ec57e4f45fa04ef4f6585548c00d154779e548cc4bbb58caee33 [models/hv_text.npz]=85d00a571f0f0a18fc4df78eb0ac421ac117cc0a0f4a787c074e82272bd37017)
declare -A OLD=([wpanel.py]=0f89f1eb264cece04109be65be1c3377c197c49b5b41bbb9f3c4cb88736e502f [wmini.py]=2eaeb474dbc02c2644c5f1ffd39cce4ec922f2448dd1687343355e3f4f8e2971 [mini.html]=55535ea96f5194865930f6d7fc0dba79a40ea52211d25000ff4dbabdec85b904 [wlog.py]=511178c3e69617eafa48c1713b9c888f59f337954215ecfbd84f675f146bade5)
CODE="wkhyper.py wpanel.py wmini.py mini.html wlog.py"
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
say "host=$(hostname) bot=$(systemctl is-active $SVC) cores=$(nproc) free_disk=$(df -h "$APP" | awk 'NR==2{print $4}')"
[ -f "$APP/web.py" ] && [ -f "$APP/bot.py" ] && [ -f "$APP/wkvision.py" ] && [ -f "$APP/nsfw.py" ] && [ -f "$APP/wexceptions.py" ] || { say "FAIL app files missing in $APP"; exit 1; }
grep -q WK_MINI_V1 "$APP/web.py" || { say "${R}FAIL web.py has no mini hook — run panel 24 first${N}"; exit 1; }
[ "$(df --output=avail -B1 "$APP" | tail -1)" -gt 1200000000 ] || { say "${R}FAIL less than 1.2 GB free on disk${N}"; exit 1; }
TMP=$(mktemp -d); trap 'rm -rf "$TMP"; finish' EXIT
sha(){ sha256sum < "$1" 2>/dev/null | cut -d' ' -f1; }
mkdir -p "$TMP/models"
for f in "${!NEW[@]}"; do curl --proto '=https' --tlsv1.2 -fsSL --max-time 180 -o "$TMP/$f" "$RAW/$CODE_COMMIT/guardap/$f" && [ "$(sha "$TMP/$f")" = "${NEW[$f]}" ] || { say "FAIL download/sha $f"; exit 1; }; done
# ---- model (355 MB) straight from Hugging Face, kept when already present and intact
MD="$APP/models"; mkdir -p "$MD"
if ! { [ -f "$MD/siglip2v.onnx" ] && [ "$(stat -c %s "$MD/siglip2v.onnx")" = "$SIZE_MODEL" ] && [ "$(sha "$MD/siglip2v.onnx")" = "$SHA_MODEL" ]; }; then
  rm -f "$MD/siglip2v.onnx.part"
  for try in 1 2 3; do
    curl --proto '=https' --tlsv1.2 -fsSL --max-time 1500 -C - -o "$MD/siglip2v.onnx.part" "$MODEL_URL" && break
    sleep 5
  done
  [ "$(sha "$MD/siglip2v.onnx.part")" = "$SHA_MODEL" ] || { say "${R}FAIL model download/sha (siglip2v.onnx) — nothing changed${N}"; rm -f "$MD/siglip2v.onnx.part"; exit 1; }
  mv -f "$MD/siglip2v.onnx.part" "$MD/siglip2v.onnx"
  say "model=downloaded"
else
  say "model=already present"
fi
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/models/hv_text.npz" "$MD/hv_text.npz"
chown "$OWN" "$MD/siglip2v.onnx"; chmod 644 "$MD/siglip2v.onnx"
done_all=1; for f in $CODE; do [ "$(sha "$APP/$f")" = "${NEW[$f]}" ] || done_all=0; done
grep -q WK_HYPER_V1 "$APP/bot.py" || done_all=0
[ $done_all = 1 ] && { say "${G}HYPER1_LIVE already installed${N}"; exit 0; }
for f in wpanel.py wmini.py mini.html wlog.py; do c=$(sha "$APP/$f"); [ "$c" = "${OLD[$f]}" ] || [ "$c" = "${NEW[$f]}" ] || { say "${R}FAIL $f on the server is not the expected (panel 33) version; nothing changed${N}"; exit 1; }; done
# ---- stage: copy of the app with the new files, bot.py patched there first
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && for f in $CODE patch_hyper.py; do cp "$TMP/$f" "$TMP/stage/"; done && cp -a "$APP/wkid_fonts" "$TMP/stage/" && ln -s "$MD" "$TMP/stage/models"
chown -R "$OWN" "$TMP"
PATCHED=$(cd "$TMP/stage" && sudo -u "$U" "$PY" patch_hyper.py bot.py 2>&1 | tail -1)
say "patch=$PATCHED"
grep -q "^PATCH_OK" <<< "$PATCHED" || { say "${R}PREFLIGHT_FAIL (bot.py patch) — nothing changed${N}"; exit 1; }
PF=$(cd "$TMP/stage" && sudo -u "$U" env WK_APP="$APP" timeout 240 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, sys, os, time
for f in ("bot.py", "web.py", "wpanel.py", "wmini.py", "wlog.py", "wkhyper.py"):
    py_compile.compile(f, doraise=True)
print("PF compile=OK")
sys.path.insert(0, ".")
src = open("bot.py", encoding="utf-8").read()
print("PF hook=" + ("OK" if src.count("WK_HYPER_V1") == 1 and "_hyper(),return_exceptions=True" in src else "FAIL"))
import wpanel, wmini, wkhyper, wlog
print("PF rev=" + ("OK" if wpanel.PANEL_REV == 25 and wmini.MINI_REV == 11 and wkhyper.HYPER_REV == 1 else "FAIL %s/%s/%s" % (wpanel.PANEL_REV, wmini.MINI_REV, wkhyper.HYPER_REV)))
import wexceptions as E, nsfw, wmedia_review, wbetray, wkvision
need = [(E, "REMOVED"), (E, "may_enforce"), (E, "signature"), (E, "media_keys"), (E, "current"), (nsfw, "CACHE"), (nsfw, "REVISION"), (nsfw, "check"),
        (nsfw, "classify_images"), (wmedia_review, "trace"), (wbetray, "alert"), (wkvision, "enrich"), (wkvision, "begin"), (wkvision, "verdict"), (wlog, "line")]
print("PF deps=" + ("OK" if all(hasattr(m, a) for m, a in need) else "FAIL " + ",".join(a for m, a in need if not hasattr(m, a))))
print("PF cb=" + ("OK" if 'startswith("wp:Y:")' in open("wpanel.py", encoding="utf-8").read() and "wkhyper.install(app" in open("wpanel.py", encoding="utf-8").read() else "FAIL"))
from aiohttp import web
import types, logging
fakeB = types.SimpleNamespace(log=logging.getLogger("pf"), OWNER=1, WEBAPP_URL="https://sub.kabulcafe.uk/wk/")
app = web.Application()
wmini.install(app, {"check_init": lambda raw: None, "B": fakeB, "__file__": "web.py"})
paths = sorted({r.resource.canonical for r in app.router.routes() if r.resource is not None})
req = ["/wk/s", "/wk/api/s/me", "/wk/api/s/g/{cid}", "/wk/api/s/g/{cid}/set", "/wk/api/s/g/{cid}/queue", "/wk/api/s/help", "/wk/api/s/g/{cid}/timeline", "/wk/api/s/staff/overview"]
print("PF routes=" + ("OK" if all(p in paths for p in req) else "FAIL"))
print("PF html=" + ("OK" if os.path.isfile(wmini.HTML) and "Wakhan Panel" in open(wmini.HTML, encoding="utf-8").read() and "q_vision" in open(wmini.HTML, encoding="utf-8").read() else "FAIL"))
secs = [k for k, _t, _i, _it in wmini.MODEL]
print("PF model_section=" + ("OK" if "hyper" in secs and secs.index("hyper") == 2 else "FAIL"))
t0 = time.time(); ok = wkhyper.ready(); t1 = time.time()
print("PF vision=" + ("OK load=%.1fs" % (t1 - t0) if ok else "FAIL"))
if ok:
    import numpy as np
    from PIL import Image
    im = Image.fromarray((np.random.default_rng(0).random((320, 240, 3)) * 255).astype("uint8")); im.save("pf.jpg")
    t2 = time.time(); d = wkhyper.analyse("pf.jpg"); ms = (time.time() - t2) * 1000
    t3 = time.time(); d = wkhyper.analyse("pf.jpg"); ms2 = (time.time() - t3) * 1000
    print("PF frame_ms=%.0f/%.0f gore=%.2f drugs=%.2f prompts=%d" % (ms, ms2, d["gore"], d["drugs"], len(wkhyper._S["txt"][0])))
    wkhyper.begin(); e = wkhyper.enrich("pf.jpg", {"X": 0.1})
    print("PF enrich=" + ("OK" if "__HV_gore__" in e and all(isinstance(v, float) for k, v in e.items() if k.startswith("__HV_")) else "FAIL"))
    v = wkhyper.verdict({"__HV_gore__": .95, "__HV_child__": 0.0, "__HV_topi__": 0.0}, {})
    print("PF verdict=" + ("OK" if v and v["cat"] == "gore" and v["action"] == "delete" else "FAIL"))
import sqlite3 as _sq
_c = _sq.connect("file:%s/data/wakhan.db?mode=ro" % os.environ.get("WK_APP", "/home/ubuntu/wakhan"), uri=True)
_t = {r[0] for r in _c.execute("select name from sqlite_master where type='table'")}
print("PF tables=" + ("OK" if {"logs", "wk_review", "wakhan_clean_media"} <= _t else "FAIL " + ",".join(sorted({"logs", "wk_review", "wakhan_clean_media"} - _t))) + (" labels=%s" % ("yes" if "wakhan_moderation_labels" in _t else "no")))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
for k in compile hook rev deps cb routes html model_section enrich verdict; do grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL ($k) — nothing changed${N}"; exit 1; }; done
grep -q "PF vision=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL (vision model does not load) — nothing changed${N}"; exit 1; }
grep -q "PF tables=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL (tables) — nothing changed${N}"; exit 1; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-hyper1-$TS"; mkdir -p "$BK"; for f in $CODE bot.py; do [ -f "$APP/$f" ] && cp -a "$APP/$f" "$BK/"; done
for f in $CODE patch_hyper.py; do install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/$f" "$APP/$f"; done
install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/bot.py" "$APP/bot.py"
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemctl restart "$SVC"
ok=0
for i in $(seq 1 45); do
  sleep 2
  J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)
  grep -q "Run polling for bot" <<< "$J" && ok=1 && break
  systemctl is-active --quiet "$SVC" || break
done
sleep 12
J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)
TB=$(grep -c Traceback <<< "$J")
PW=$(grep -c "panel:\|rank:\|betray:\|join:\|shield:\|i18n:\|wmini:\|hyper install\|hyper wrap\|hyper tables\|hyper: missing" <<< "$J")
PR=$(grep -c "panel rev 25 ready" <<< "$J")
MR=$(grep -c "mini app rev 11 at /wk/s" <<< "$J")
HV=$(grep -c "hyper vision ready" <<< "$J")
HU=$(grep -c "hyper vision unavailable" <<< "$J")
H1=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/s" 2>/dev/null || echo 000)
H3=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/api/s/me" 2>/dev/null || echo 000)
HP=$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "https://sub.kabulcafe.uk/wk/s" 2>/dev/null || echo 000)
say "http: page=$H1 api_noauth=$H3 public=$HP"
say "journal: polling=$ok tracebacks=$TB module_errors=$PW panel25=$PR mini11=$MR hyper_ready=$HV hyper_unavailable=$HU"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$PW" = 0 ] && [ "$PR" = 1 ] && [ "$MR" = 1 ] && [ "$HV" = 1 ] && [ "$HU" = 0 ] && [ "$H1" = 200 ] && [ "$H3" = 401 ]; then
  say "${G}HYPER1_LIVE${N} backup=$BK"
  say "${Y}NEXT: in the mini app, «محافظت» → «هایپر ویژن»; send a test photo of a cigarette (must stay) and a gore/weapon test to a test group${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  grep -E "Error|Traceback|hyper|panel|wmini|mini app" <<< "$J" | tail -8 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  for f in $CODE bot.py; do if [ -f "$BK/$f" ]; then cp -a "$BK/$f" "$APP/"; else rm -f "$APP/$f"; fi; done; rm -f "$APP/patch_hyper.py"; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored; the model file stays in models/ and is harmless)"
  exit 1
fi
