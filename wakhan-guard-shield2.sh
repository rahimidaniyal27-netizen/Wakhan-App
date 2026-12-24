#!/usr/bin/env bash
# WAKHAN Guard — «سپر 2»: Hyper Vision 2b (rev 3: three voters on grey cases — so400m / Gemini via wai / Sightengine classes —,
# shadow stats, auto-guard to review after 3 wrong removals, 7-day stats block) + anti-tabchi v2.0 (lols.bot reputation at the door,
# shared-folder joins, bots added by members removed, referral bot links, custom-emoji spam, machine-speed posting, hot ads) + mini app rev 13.
# Changes wkhyper.py, wmini.py, mini.html, wtabchi.py only (no models, no bot.py). Backup first; automatic rollback on any failure.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=e7662d580d4f989f68a2ec4c5350bd1071d3827e
declare -A NEW=([wkhyper.py]=8c0b369c2e826975bead20aa26fd867f0ce81f2dadb4e1adbcc7ae5fc4f2c1fd [wmini.py]=52a6953e9fb175a8fe9b423067e2998d370a1bc21d55e64d45596249a01e7ce0 [mini.html]=dc781dd5e357d09804e277758148dcea3f27429eaf903d13f9a3cd1dc1091fb6 [wtabchi.py]=5ab0dc23b23c2e660be5886c083e2d7230b1d41b486f0b653e33a160747c1806)
declare -A OLD=([wkhyper.py]=9297d8f4e967ea7572fde91606cbc8b49bde984976f94c47256895acd5f6c396 [wmini.py]=3b7c0c901984171c9237204cd6e3bef6ad3f6c4f61edbccdba8cb6edd667a865 [mini.html]=166472bd88eb0ecc8c428b8d090103856034116883e4154cb39416a3d318c79a [wtabchi.py]=6660634bab77af35d249d6f478872906829a098d284aa1afa0769770e17a8cea)
CODE="wkhyper.py wmini.py mini.html wtabchi.py"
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
[ -f "$APP/wkhyper.py" ] && [ -f "$MD/siglip2so.onnx" ] && [ -f "$MD/hv_text_so400m.npz" ] && [ -f "$APP/wtabchi.py" ] && grep -q WK_TABCHI_V1 "$APP/bot.py" || { say "${R}FAIL hyper 2 / tabchi 1 are not installed — run hyper2 first${N}"; exit 1; }
done_all=1; for f in $CODE; do [ "$(sha "$APP/$f")" = "${NEW[$f]}" ] || done_all=0; done
if [ $done_all = 1 ]; then
  if systemctl is-active --quiet "$SVC"; then say "${G}SHIELD2_LIVE already installed${N}"; exit 0; fi
  say "${R}FAIL files are in place but the service is not active — check: journalctl -u $SVC -n 30${N}"; exit 1
fi
for f in $CODE; do c=$(sha "$APP/$f"); [ "$c" = "${OLD[$f]}" ] || [ "$c" = "${NEW[$f]}" ] || { say "${R}FAIL $f on the server is not the expected (hyper 2 / tabchi 1.1) version; nothing changed${N}"; exit 1; }; done
TMP=$(mktemp -d); trap 'rm -rf "$TMP"; finish' EXIT
for f in "${!NEW[@]}"; do curl --proto '=https' --tlsv1.2 -fsSL --max-time 180 -o "$TMP/$f" "$RAW/$CODE_COMMIT/guardap/$f" && [ "$(sha "$TMP/$f")" = "${NEW[$f]}" ] || { say "FAIL download/sha $f"; exit 1; }; done
# ---- preflight in a staging copy (nothing in $APP touched yet)
mkdir -p "$TMP/stage/models" && cp -a "$APP"/*.py "$TMP/stage/" && for f in $CODE; do cp "$TMP/$f" "$TMP/stage/"; done
cp -a "$APP/wkid_fonts" "$TMP/stage/" 2>/dev/null || true
for m in siglip2v.onnx siglip2so.onnx hv_text.npz hv_text_so400m.npz; do ln -s "$MD/$m" "$TMP/stage/models/$m"; done
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" env WK_APP="$APP" timeout 400 "$PY" - <<'PYF' 2>&1 | tee "$TMP/pf.log" | grep -E '^PF'
import py_compile, sys, os, time, io, asyncio
for f in ("wkhyper.py", "wmini.py", "wtabchi.py", "wpanel.py", "wlog.py"):
    py_compile.compile(f, doraise=True)
print("PF compile=OK")
sys.path.insert(0, ".")
import wkhyper, wmini, wpanel, wtabchi
print("PF rev=" + ("OK" if wkhyper.HYPER_REV == 3 and wmini.MINI_REV == 13 and wpanel.PANEL_REV == 25 and wtabchi.VERSION == "tabchi-v2.0" else "FAIL %s/%s/%s/%s" % (wkhyper.HYPER_REV, wmini.MINI_REV, wpanel.PANEL_REV, wtabchi.VERSION)))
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
print("PF model=" + ("OK" if all(k in keys for k in ("hv_stats", "tb_lols", "tb_folder", "tb_nobots", "tb_selfpromo", "tb_emoji", "tabchi_mode")) else "FAIL"))
html = open(wmini.HTML, encoding="utf-8").read()
print("PF html=" + ("OK" if "function visionStats" in html and "Wakhan Panel" in html and "q_vision" in html else "FAIL"))
import sqlite3 as _sq
_c = _sq.connect("file:%s/data/wakhan.db?mode=ro" % os.environ.get("WK_APP", "/home/ubuntu/wakhan"), uri=True)
_t = {r[0] for r in _c.execute("select name from sqlite_master where type='table'")}
print("PF tables=" + ("OK" if {"logs", "wk_review", "wk_tb_black", "wk_hv_mem"} <= _t else "FAIL " + ",".join(sorted({"logs", "wk_review", "wk_tb_black", "wk_hv_mem"} - _t))))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
for k in compile rev hv_api tb_api deps voters tb_emoji tb_refbot tb_points routes model html tables; do
  grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL ($k) — nothing changed${N}"; while IFS= read -r l; do say "  $l"; done < <(grep -v '^PF' "$TMP/pf.log" | tail -3 | sed -E "$RED" | cut -c1-160); exit 1; }
done
grep -q "PF lols=OK" <<< "$PF" || say "${Y}note: lols.bot not reachable from here right now — the layer stays harmless (fail-open) and retries by itself${N}"
# ---- install: verified backup, new files, restart, verify, roll back on failure or interrupt
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-shield2-$TS"
bk_ok=1; mkdir -p "$BK" || bk_ok=0
for f in $CODE; do cp -a "$APP/$f" "$BK/" || bk_ok=0; done
for f in $CODE; do [ "$(sha "$BK/$f")" = "$(sha "$APP/$f")" ] || bk_ok=0; done
[ $bk_ok = 1 ] || { say "${R}FAIL backup; nothing changed${N}"; exit 1; }
rollback(){ for f in $CODE; do cp -a "$BK/$f" "$APP/$f"; chown "$OWN" "$APP/$f"; done; }
trap 'rollback; systemctl restart "$SVC"; say "${R}INTERRUPTED -> rollback${N} backup=$BK"; exit 1' INT TERM
inst_ok=1
for f in $CODE; do install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/$f" "$APP/$f" || inst_ok=0; done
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
HV=$(grep -c "hyper vision ready (siglip2 base/16-256, 304 prompts, rev 3)" <<< "$J")
SO=$(grep -c "second opinion ready" <<< "$J")
MR=$(grep -c "mini app rev 13 at /wk/s" <<< "$J")
HU=$(grep -c "hyper vision unavailable\|second opinion unavailable" <<< "$J")
H1=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/s" 2>/dev/null || echo 000)
H3=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/api/s/me" 2>/dev/null || echo 000)
say "journal: polling=$ok tracebacks=$TB module_errors=$PW hyper3_ready=$HV second_opinion_ready=$SO mini13=$MR unavailable=$HU page=$H1 api_noauth=$H3"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$PW" = 0 ] && [ "$HV" = 1 ] && [ "$SO" = 1 ] && [ "$MR" = 1 ] && [ "$HU" = 0 ] && [ "$H1" = 200 ] && [ "$H3" = 401 ]; then
  trap - INT TERM
  say "${G}SHIELD2_LIVE${N} backup=$BK"
  say "${Y}بعدی: چیزی برای تنظیم نیست. مینی‌اپ ← ورود اعضا: گزینه‌های تازهٔ ضد تبچی؛ مینی‌اپ ← هایپر ویژن: کارنامهٔ 7 روز${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do say "  $l"; done < <(grep -E "Error|Traceback|hyper|wmini|mini app|tabchi" <<< "$J" | tail -8 | sed -E "$RED" | cut -c1-160)
  rollback; trap - INT TERM; systemctl restart "$SVC"; sleep 8
  good=1; for f in $CODE; do [ "$(sha "$APP/$f")" = "$(sha "$BK/$f")" ] || good=0; done
  if [ $good = 1 ]; then say "rollback=$(systemctl is-active $SVC) (hyper 2 / tabchi 1.1 restored)"; else say "${R}ROLLBACK_FAILED backup=$BK${N}"; fi
  exit 1
fi
