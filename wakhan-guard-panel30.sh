#!/usr/bin/env bash
# WAKHAN Guard — mini app rev 7 (panel 30): staff tab — «پرداخت‌ها» (the bot's orders: pending manual payments → approve = credit through
# wstaff.credit_change + order done + mark_approved + buyer notice; reject), credit from the groups list now goes through wstaff too
# (operation log + notifications), «دستیارها» (list / add by id or @username via wstaff.resolve_person / remove), revenue per currency from
# finished orders. Only wmini.py + mini.html change; web.py/bot.py untouched. Backup; auto rollback.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=44b3bb7a48a838efd38f4c48346954c17c2182c6
declare -A NEW=([wmini.py]=d20ec6ffdbcb67d258dafb60177d51fafd223c6c1f3d65a30b860a07802eb89e [mini.html]=f4932b8cdb7e22cb7594f45f4cb9cfb80777a90f1d60a9751a897823ce8ac237)
declare -A OLD=([wmini.py]=a11c476cea6441deadca2568cac8a911e3a9951538c1f659c568046af4cfe3d2 [mini.html]=593815bb265dadcc42b76ebb6876c8170d71754a2e283cd2209695a9280dd298)
FILES="wmini.py mini.html"
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
say "host=$(hostname) bot=$(systemctl is-active $SVC)"
[ -f "$APP/web.py" ] || { say "FAIL web.py not found in $APP"; exit 1; }
[ -f "$APP/wkid_fonts/Vazirmatn-Regular.ttf" ] && [ -f "$APP/wkid_fonts/Vazirmatn-Bold.ttf" ] || { say "FAIL wkid_fonts missing (install idcard first)"; exit 1; }
TMP=$(mktemp -d); trap 'rm -rf "$TMP"; finish' EXIT
sha(){ sha256sum < "$1" 2>/dev/null | cut -d' ' -f1; }
for f in "${!NEW[@]}"; do curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$TMP/$f" "$RAW/$CODE_COMMIT/guardap/$f" && [ "$(sha "$TMP/$f")" = "${NEW[$f]}" ] || { say "FAIL download/sha $f"; exit 1; }; done
done_all=1; for f in $FILES; do [ "$(sha "$APP/$f")" = "${NEW[$f]}" ] || done_all=0; done
grep -q WK_MINI_V1 "$APP/web.py" || { say "${R}FAIL web.py has no mini hook — run panel 24 first${N}"; exit 1; }
[ $done_all = 1 ] && { say "${G}PANEL30_LIVE already installed${N}"; exit 0; }
for f in $FILES; do c=$(sha "$APP/$f"); [ "$c" = "${OLD[$f]}" ] || [ "$c" = "${NEW[$f]}" ] || { say "${R}FAIL $f on the server is not the rev 29 version — run panel 29 first; nothing changed${N}"; exit 1; }; done
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && for f in $FILES; do cp "$TMP/$f" "$TMP/stage/"; done && cp -a "$APP/wkid_fonts" "$TMP/stage/"
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" env WK_APP="$APP" timeout 120 "$PY" - <<'PYF' 2>&1 | grep -E '^PF'
import py_compile, sys, asyncio, os
for f in ("bot.py", "web.py", "wpanel.py", "wmini.py", "wi18n.py"):
    py_compile.compile(f, doraise=True)
sys.path.insert(0, ".")
import wpanel, wmini
print("PF compile=OK")
print("PF rev=" + ("OK" if wpanel.PANEL_REV == 24 and wmini.MINI_REV == 7 else "FAIL"))
from aiohttp import web
import types, logging
fakeB = types.SimpleNamespace(log=logging.getLogger("pf"), OWNER=1, WEBAPP_URL="https://sub.kabulcafe.uk/wk/")
app = web.Application()
wmini.install(app, {"check_init": lambda raw: None, "B": fakeB, "__file__": "web.py"})
paths = sorted({r.resource.canonical for r in app.router.routes() if r.resource is not None})
need = ["/wk/s", "/wk/api/s/me", "/wk/api/s/g/{cid}", "/wk/api/s/g/{cid}/set", "/wk/api/s/g/{cid}/admin", "/wk/api/s/g/{cid}/free", "/wk/api/s/g/{cid}/reply", "/wk/api/s/help", "/wk/api/s/g/{cid}/timeline", "/wk/api/s/g/{cid}/queue", "/wk/api/s/g/{cid}/member", "/wk/api/s/g/{cid}/stats", "/wk/api/s/g/{cid}/backup", "/wk/api/s/g/{cid}/welcome", "/wk/api/s/staff/overview", "/wk/api/s/staff/groups", "/wk/api/s/staff/bcast", "/wk/api/s/staff/health", "/wk/api/s/staff/orders", "/wk/api/s/staff/assistants", "/wk/font/{name}"]
print("PF routes=" + ("OK" if all(p in paths for p in need) else "FAIL " + ",".join(paths)))
import os
print("PF html=" + ("OK" if os.path.isfile(wmini.HTML) and "Wakhan Panel" in open(wmini.HTML, encoding="utf-8").read() else "FAIL"))
import wreply, wlog, wjoin, wreport, wbetray, wrank
print("PF modules=" + ("OK" if all(hasattr(m, a) for m, a in ((wreply, "rows"), (wlog, "line"), (wlog, "_name"), (wjoin, "_approve"), (wjoin, "_decline"), (wjoin, "_row"), (wjoin, "_set"),
      (wreport, "_row"), (wreport, "_store"), (wreport, "refresh"), (wreport, "_link"), (wreport, "MUTE_SECS"), (wbetray, "_case_get"), (wbetray, "_case_state"), (wbetray, "_case_done"), (wbetray, "_events"), (wbetray, "_ALLOW"), (wbetray, "ALLOW_MIN"), (wbetray, "WIN_15"), (wrank, "_demote"), (wpanel, "_listed"), (wpanel, "_forget"), (wpanel, "_uname"))) else "FAIL"))
import sqlite3 as _sq
_c = _sq.connect("file:%s/data/wakhan.db?mode=ro" % os.environ.get("WK_APP", "/home/ubuntu/wakhan"), uri=True)
_t = {r[0] for r in _c.execute("select name from sqlite_master where type='table'")}
print("PF tables=" + ("OK" if {"logs", "wk_seen", "wk_join", "wk_report", "wk_abm_case", "wk_abm_ev", "wk_restrict", "wk_stat_user"} <= _t else "FAIL " + ",".join(sorted({"logs", "wk_seen", "wk_join", "wk_report", "wk_abm_case", "wk_abm_ev", "wk_restrict", "wk_stat_user"} - _t))))
print("PF wbetray=" + ("OK" if all(hasattr(wbetray, a) for a in ("snapshot", "_diff", "_restore_item", "_last_backup")) else "FAIL"))
_src = open("bot.py", encoding="utf-8").read()
import inspect as _ins
try:
    import wstaff as _ws
    _ok = all(callable(getattr(_ws, a, None)) for a in ("credit_change", "assistants", "set_assistant", "notify_operation", "notification", "mark_approved", "resolve_person"))
    _sig = str(_ins.signature(_ws.credit_change))
    print("PF wstaff=" + ("OK" if _ok and _sig.startswith("(actor, cid, days, operation_id") else "FAIL " + _sig))
except Exception as _e:
    print("PF wstaff=FAIL %s" % type(_e).__name__)
_lines = _src.splitlines()
for _i, _l in enumerate(_lines):
    if _l.startswith("async def sched_loop"):
        for _j in range(_i, min(_i + 30, len(_lines))):
            print("PF schedloop|%s" % _lines[_j].rstrip()[:170])
        break
_seen = 0
for _i, _l in enumerate(_lines):
    if 'cmd == "sched"' in _l and "return bool" not in _lines[_i + 1]:
        for _j in range(_i, min(_i + 22, len(_lines))):
            print("PF schedcmd|%s" % _lines[_j].rstrip()[:170])
        _seen += 1
        if _seen >= 1:
            break
hp = wmini._help_items()
print("PF help=" + ("OK" if len(hp) == 8 and sum(1 for x in hp for it in x["items"] if it.get("c")) >= 60 else "FAIL"))
print("PF url=" + wmini.app_url())
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "PF compile=OK" <<< "$PF" && grep -q "PF rev=OK" <<< "$PF" && grep -q "PF routes=OK" <<< "$PF" && grep -q "PF html=OK" <<< "$PF" && grep -q "PF modules=OK" <<< "$PF" && grep -q "PF help=OK" <<< "$PF" && grep -q "PF tables=OK" <<< "$PF" && grep -q "PF wstaff=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-panel30-$TS"; mkdir -p "$BK"; for f in $FILES; do [ -f "$APP/$f" ] && cp -a "$APP/$f" "$BK/"; done
for f in $FILES; do install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/$f" "$APP/$f"; done
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemctl restart "$SVC"
ok=0
for i in $(seq 1 45); do
  sleep 2
  J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)
  grep -q "Run polling for bot" <<< "$J" && ok=1 && break
  systemctl is-active --quiet "$SVC" || break
done
sleep 5
J=$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)
TB=$(grep -c Traceback <<< "$J")
PW=$(grep -c "panel:\|rank:\|betray:\|join:\|shield:\|i18n:\|wmini:" <<< "$J")
PR=$(grep -c "panel rev 24 ready" <<< "$J")
MR=$(grep -c "mini app rev 7 at /wk/s" <<< "$J")
H1=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/s" 2>/dev/null || echo 000)
H2=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/font/Vazirmatn-Regular.ttf" 2>/dev/null || echo 000)
H3=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/api/s/me" 2>/dev/null || echo 000)
HO=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/" 2>/dev/null || echo 000)
HP=$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 "https://sub.kabulcafe.uk/wk/s" 2>/dev/null || echo 000)
say "http: page=$H1 font=$H2 api_noauth=$H3 old_page=$HO public=$HP"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$PW" = 0 ] && [ "$PR" = 1 ] && [ "$MR" = 1 ] && [ "$H1" = 200 ] && [ "$H2" = 200 ] && [ "$H3" = 401 ]; then
  say "${G}PANEL30_LIVE${N} backup=$BK"
  say "${Y}NEXT: close and reopen the app → «ستاد» → «پرداخت‌ها» and «دستیارها»${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N} (polling=$ok tracebacks=$TB module_errors=$PW ready=$PR mini=$MR)"
  grep -E "Error|Traceback|panel|wmini|mini app|web" <<< "$J" | tail -6 | sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
  for f in $FILES; do if [ -f "$BK/$f" ]; then cp -a "$BK/$f" "$APP/"; else rm -f "$APP/$f"; fi; done; systemctl restart "$SVC"; sleep 8
  say "rollback=$(systemctl is-active $SVC) (old files restored)"
  exit 1
fi
