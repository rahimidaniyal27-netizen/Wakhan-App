#!/usr/bin/env bash
# WAKHAN Guard — «سپر 2.1»: anti-tabchi 2.1 — ads rendered as pictures (the OCR text wkvision already reads is scored like a typed ad,
# handed over by wkhyper.branch) and edited messages (bot.guard_edit → wtabchi.on_edited, patch_tabchi2.py, marker WK_TABCHI_V2);
# hyper rev 4, mini app rev 14 («تبلیغ روی عکس» toggle). Changes wkhyper.py, wmini.py, wtabchi.py, wkvision.py and one hook line in bot.py.
# Backup first; automatic rollback of every file (bot.py included) on any failure.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=65a3e34e1d0b602b78103b1416b44e9e0767a011
declare -A NEW=([wkhyper.py]=1e0a4b6fd025243071770152abf6508c6800da753a3ef4c67d8f628bb04f83eb [wmini.py]=9ac2c55e8ce5f7e00e5ae80beef3162d07f22ba894bf4707d8037872db1bc3d7 [wtabchi.py]=0842b2bf44dc0f7105bff7efc37dfa5b3fb415e1031286372312ad8e309e10af [wkvision.py]=8abb72ca4ac53eea9a20dc6e1c683eb7f465cd49b0df3727059ed5e9397a12a3 [patch_tabchi2.py]=126d9db524164d855d7b45e966cd0a62da2859b75bc9dd1b5bb3a6f1a90f8996)
declare -A OLD=([wkhyper.py]=8c0b369c2e826975bead20aa26fd867f0ce81f2dadb4e1adbcc7ae5fc4f2c1fd [wmini.py]=52a6953e9fb175a8fe9b423067e2998d370a1bc21d55e64d45596249a01e7ce0 [wtabchi.py]=5ab0dc23b23c2e660be5886c083e2d7230b1d41b486f0b653e33a160747c1806 [wkvision.py]=6856b0b705849986f6d3bdf0e767863c3b1ad12a69cb88b5401e604020ba44ca)
CODE="wkhyper.py wmini.py wtabchi.py wkvision.py"
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
RED='s/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g; s/AIza[0-9A-Za-z_-]{20,}/<redacted>/g; s/AQ\.[0-9A-Za-z_.-]{20,}/<redacted>/g; s/([?&](key|token)=)[^& ]+/\1<redacted>/g'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
sha(){ sha256sum "$1" 2>/dev/null | cut -d' ' -f1; }
MD="$APP/models"
say "host=$(hostname) bot=$(systemctl is-active $SVC) ram_free_mb=$(free -m | awk '/Mem:/{print $7}')"
[ -f "$APP/wkhyper.py" ] && [ -f "$MD/siglip2so.onnx" ] && [ -f "$APP/wtabchi.py" ] && [ -f "$APP/wkvision.py" ] && grep -q WK_TABCHI_V1 "$APP/bot.py" || { say "${R}FAIL shield 2 / tabchi 1 are not installed — run shield2 first${N}"; exit 1; }
done_all=1; for f in $CODE; do [ "$(sha "$APP/$f")" = "${NEW[$f]}" ] || done_all=0; done
grep -q WK_TABCHI_V2 "$APP/bot.py" || done_all=0
if [ $done_all = 1 ]; then
  if systemctl is-active --quiet "$SVC"; then say "${G}SHIELD21_LIVE already installed${N}"; exit 0; fi
  say "${R}FAIL files are in place but the service is not active — check: journalctl -u $SVC -n 30${N}"; exit 1
fi
for f in $CODE; do c=$(sha "$APP/$f"); [ "$c" = "${OLD[$f]}" ] || [ "$c" = "${NEW[$f]}" ] || { say "${R}FAIL $f on the server is not the expected (shield 2) version (sha ${c:0:12}); nothing changed${N}"; exit 1; }; done
TMP=$(mktemp -d); trap 'rm -rf "$TMP"; finish' EXIT
for f in "${!NEW[@]}"; do curl --proto '=https' --tlsv1.2 -fsSL --max-time 180 -o "$TMP/$f" "$RAW/$CODE_COMMIT/guardap/$f" && [ "$(sha "$TMP/$f")" = "${NEW[$f]}" ] || { say "FAIL download/sha $f"; exit 1; }; done
# ---- preflight in a staging copy (nothing in $APP touched yet)
mkdir -p "$TMP/stage/models" && cp -a "$APP"/*.py "$TMP/stage/" && for f in $CODE patch_tabchi2.py; do cp "$TMP/$f" "$TMP/stage/"; done
cp -a "$APP/wkid_fonts" "$TMP/stage/" 2>/dev/null || true
for m in siglip2v.onnx siglip2so.onnx hv_text.npz hv_text_so400m.npz; do ln -s "$MD/$m" "$TMP/stage/models/$m"; done
chown -R "$OWN" "$TMP"
PATCHED=$(cd "$TMP/stage" && sudo -u "$U" "$PY" patch_tabchi2.py bot.py 2>&1 | tail -1)
say "patch=$PATCHED"
grep -q "^TB2_OK" <<< "$PATCHED" || { say "${R}PREFLIGHT_FAIL (bot.py hook) — nothing changed${N}"; exit 1; }
PF=$(cd "$TMP/stage" && sudo -u "$U" env WK_APP="$APP" timeout 400 "$PY" - <<'PYF' 2>&1 | tee "$TMP/pf.log" | grep -E '^PF'
import py_compile, sys, os, time, io, asyncio
for f in ("bot.py", "wkhyper.py", "wmini.py", "wtabchi.py", "wkvision.py", "wpanel.py", "wlog.py"):
    py_compile.compile(f, doraise=True)
print("PF compile=OK")
sys.path.insert(0, ".")
import wkhyper, wmini, wpanel, wtabchi, wkvision, wkocr
print("PF rev=" + ("OK" if wkhyper.HYPER_REV == 4 and wmini.MINI_REV == 14 and wpanel.PANEL_REV == 25 and wtabchi.VERSION == "tabchi-v2.1" else "FAIL %s/%s/%s/%s" % (wkhyper.HYPER_REV, wmini.MINI_REV, wpanel.PANEL_REV, wtabchi.VERSION)))
src_bot = open("bot.py", encoding="utf-8").read()
print("PF hook=" + ("OK" if src_bot.count("WK_TABCHI_V2") == 1 and "_wtb.on_edited(m, g)" in src_bot else "FAIL"))
print("PF ocr=" + ("OK" if callable(getattr(wtabchi, "image_text", None)) and callable(getattr(wtabchi, "on_edited", None)) and "__OCRTEXT__" in open("wkvision.py", encoding="utf-8").read() and "__OCRTEXT__" in open("wkhyper.py", encoding="utf-8").read() and isinstance(wkvision._read_text(b"not an image"), tuple) else "FAIL"))
print("PF tesseract=%s" % ("yes" if wkocr.available() else "no (the picture-ad layer stays idle until tesseract is installed)"))
need = ("confirm", "gemini_vote", "sightengine_vote", "_se_score", "stats", "auto_guard", "second_opinion", "decide", "pending")
print("PF hv_api=" + ("OK" if all(callable(getattr(wkhyper, a, None)) for a in need) else "FAIL"))
tneed = ("lols_check", "_reputation", "_refbot", "_custom_emoji", "_media_key", "_act_on_hot", "join", "on_member", "on_new_members", "on_message")
print("PF tb_api=" + ("OK" if all(callable(getattr(wtabchi, a, None)) for a in tneed) else "FAIL"))
import wai, wspecialist, wexceptions as E, nsfw, wmedia_review
deps = [(wai, "_call"), (wai, "media_ready"), (wai, "_json"), (wspecialist, "ready"), (wspecialist, "reserve"), (wspecialist, "USER"), (wspecialist, "SECRET"),
        (E, "may_enforce"), (nsfw, "read_images"), (nsfw, "scan_order"), (wmedia_review, "trace")]
print("PF deps=" + ("OK" if all(hasattr(m, a) for m, a in deps) else "FAIL " + ",".join(a for m, a in deps if not hasattr(m, a))))
src = open("wkhyper.py", encoding="utf-8").read()
print("PF voters=" + ("OK" if "VOTES_NEEDED = 2" in src and "wai._call(parts, as_json=True" in src and "api.sightengine.com/1.0/check.json" in src else "FAIL"))
# wtabchi unit checks (no network, no bot)
import types, re
wtabchi.APP = {"ME": {"id": 1, "username": "WakhanGuardBot"}}
M = types.SimpleNamespace
m = M(entities=[M(type="custom_emoji", url=None)] * 10, caption_entities=[])
print("PF tb_emoji=" + ("OK" if wtabchi._custom_emoji(m) == 10 else "FAIL"))
m2 = M(entities=[], caption_entities=[])
print("PF tb_refbot=" + ("OK" if wtabchi._refbot(m2, "x https://t.me/SomeBot?start=ref") and not wtabchi._refbot(m2, "https://t.me/WakhanGuardBot?start=log_1") and not wtabchi._refbot(m2, "https://t.me/joinchat/abc") else "FAIL"))
print("PF tb_points=" + ("OK" if wtabchi.POINTS.get("lols") == 100 and wtabchi.POINTS.get("hot") == 60 and all(k in wtabchi.REASON for k in ("lols", "folder", "machine", "hot", "emoji")) else "FAIL"))
# live reputation probe from this server (keyless): id 1 must answer ok/banned=false
async def probe():
    wtabchi.LOLS_STATE["off_until"] = 0
    b, f = await wtabchi.lols_check(1)
    return b, f, wtabchi.LOLS_STATE["errors"]
try:
    b, f, errs = asyncio.run(probe())
    print("PF lols=" + ("OK banned=%s factor=%.0f" % (b, f) if errs == 0 and b is False else "FAIL errors=%d" % errs))
except Exception as exc:
    print("PF lols=FAIL %s" % type(exc).__name__)
# mini app
from aiohttp import web
import logging
fakeB = types.SimpleNamespace(log=logging.getLogger("pf"), OWNER=1, WEBAPP_URL="https://sub.kabulcafe.uk/wk/")
app = web.Application()
wmini.install(app, {"check_init": lambda raw: None, "B": fakeB, "__file__": "web.py"})
paths = sorted({r.resource.canonical for r in app.router.routes() if r.resource is not None})
req = ["/wk/s", "/wk/api/s/me", "/wk/api/s/g/{cid}", "/wk/api/s/g/{cid}/set", "/wk/api/s/g/{cid}/queue", "/wk/api/s/help"]
print("PF routes=" + ("OK" if all(p in paths for p in req) else "FAIL"))
keys = [it[0] for _k, _t, _i, items in wmini.MODEL for it in items]
print("PF model=" + ("OK" if all(k in keys for k in ("hv_stats", "tb_lols", "tb_folder", "tb_nobots", "tb_selfpromo", "tb_emoji", "tb_ocr", "tabchi_mode")) else "FAIL"))
html = open(wmini.HTML, encoding="utf-8").read()
print("PF html=" + ("OK" if "function visionStats" in html and "Wakhan Panel" in html and "q_vision" in html else "FAIL"))
import sqlite3 as _sq
_c = _sq.connect("file:%s/data/wakhan.db?mode=ro" % os.environ.get("WK_APP", "/home/ubuntu/wakhan"), uri=True)
_t = {r[0] for r in _c.execute("select name from sqlite_master where type='table'")}
print("PF tables=" + ("OK" if {"logs", "wk_review", "wk_tb_black", "wk_hv_mem"} <= _t else "FAIL " + ",".join(sorted({"logs", "wk_review", "wk_tb_black", "wk_hv_mem"} - _t))))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
for k in compile rev hook ocr hv_api tb_api deps voters tb_emoji tb_refbot tb_points routes model html tables; do
  grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL ($k) — nothing changed${N}"; while IFS= read -r l; do say "  $l"; done < <(grep -v '^PF' "$TMP/pf.log" | tail -3 | sed -E "$RED" | cut -c1-160); exit 1; }
done
grep -q "PF lols=OK" <<< "$PF" || say "${Y}note: lols.bot not reachable from here right now — the layer stays harmless (fail-open) and retries by itself${N}"
# ---- install: verified backup, new files, restart, verify, roll back on failure or interrupt
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-shield21-$TS"
bk_ok=1; mkdir -p "$BK" || bk_ok=0
for f in $CODE bot.py; do cp -a "$APP/$f" "$BK/" || bk_ok=0; done
for f in $CODE bot.py; do [ "$(sha "$BK/$f")" = "$(sha "$APP/$f")" ] || bk_ok=0; done
[ $bk_ok = 1 ] || { say "${R}FAIL backup; nothing changed${N}"; exit 1; }
rollback(){ for f in $CODE bot.py; do cp -a "$BK/$f" "$APP/$f"; chown "$OWN" "$APP/$f"; done; }
trap 'rollback; systemctl restart "$SVC"; say "${R}INTERRUPTED -> rollback${N} backup=$BK"; exit 1' INT TERM
inst_ok=1
for f in $CODE patch_tabchi2.py bot.py; do install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/$f" "$APP/$f" || inst_ok=0; done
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
for i in $(seq 1 60); do journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -E "second opinion (ready|unavailable)|hyper vision unavailable" >/dev/null && break; sleep 2; done; sleep 5
J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)
TB=$(grep -c Traceback <<< "$J")
PW=$(grep -c "panel:\|wmini:\|hyper install\|hyper wrap\|hyper tables\|hyper: missing\|tabchi:" <<< "$J")
HV=$(grep -c "hyper vision ready (siglip2 base/16-256, 304 prompts, rev 4)" <<< "$J")
SO=$(grep -c "second opinion ready" <<< "$J")
MR=$(grep -c "mini app rev 14 at /wk/s" <<< "$J")
HU=$(grep -c "hyper vision unavailable\|second opinion unavailable" <<< "$J")
H1=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/s" 2>/dev/null || echo 000)
H3=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/api/s/me" 2>/dev/null || echo 000)
say "journal: polling=$ok tracebacks=$TB module_errors=$PW hyper4_ready=$HV second_opinion_ready=$SO mini14=$MR unavailable=$HU page=$H1 api_noauth=$H3"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$PW" = 0 ] && [ "$HV" = 1 ] && [ "$SO" = 1 ] && [ "$MR" = 1 ] && [ "$HU" = 0 ] && [ "$H1" = 200 ] && [ "$H3" = 401 ]; then
  trap - INT TERM
  say "${G}SHIELD21_LIVE${N} backup=$BK"
  say "${Y}بعدی: چیزی برای تنظیم نیست. آزمایش: یک عکس با متن تبلیغی از اکانت تست؛ یک پیام عادی که بعد به تبلیغ ویرایش شود${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do say "  $l"; done < <(grep -E "Error|Traceback|hyper|wmini|mini app|tabchi" <<< "$J" | tail -8 | sed -E "$RED" | cut -c1-160)
  rollback; trap - INT TERM; systemctl restart "$SVC"; sleep 8
  rm -f "$APP/patch_tabchi2.py"
  good=1; for f in $CODE bot.py; do [ "$(sha "$APP/$f")" = "$(sha "$BK/$f")" ] || good=0; done
  if [ $good = 1 ]; then say "rollback=$(systemctl is-active $SVC) (shield 2 restored, bot.py included)"; else say "${R}ROLLBACK_FAILED backup=$BK${N}"; fi
  exit 1
fi
