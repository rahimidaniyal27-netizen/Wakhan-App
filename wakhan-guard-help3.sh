#!/usr/bin/env bash
# WAKHAN Guard — help 3 (a tap copies the command): «راهنما» in the group and in the private chat in ten tidy sections, the commands grouped by what they do, one short line each.
# Touches only whelp.py. Nothing in the database, no other file, no other service. Works with mini app rev 40 and 41 (voice 1 installed or not).
# Order: checks -> download (commit and sha256 fixed) -> every page is made in a copy first -> backup -> new file -> start -> start lines, page and a signed
# login must be there -> otherwise the file of before comes back by itself.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=509ec07ad2568ba3528c24d399e6452a3334216d
NEW=b226c32d459ba450db48648ec9e607d8e18a18629092eb708da775ec55349780
OLD="b074d786908f4c1fa3725bfae651165690e3b30e68b95ce620c1fab799bf5dfc 636270d0fa9d8cf5db64e96ccb6b59c5e95390c133ce973fe2097c681b66e53c"
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
RED='s/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g; s/AIza[0-9A-Za-z_-]{20,}/<redacted>/g; s/([?&](key|token)=)[^& ]+/\1<redacted>/g'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
PY="$APP/venv/bin/python"
sha(){ sha256sum "$1" 2>/dev/null | cut -d' ' -f1; }
for f in bot.py whelp.py wkx.py wpanel.py wmini.py data/wakhan.db; do [ -f "$APP/$f" ] || { say "${R}FAIL $f is not there; nothing changed${N}"; exit 1; }; done
[ -x "$PY" ] || { say "${R}FAIL no python of the bot; nothing changed${N}"; exit 1; }
[ ! -L "$APP/whelp.py" ] || { say "${R}FAIL whelp.py is a link; nothing changed${N}"; exit 1; }
OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
RV=$(sed -n 's/^MINI_REV = \([0-9]*\).*/\1/p' "$APP/wmini.py" | head -1)
say "host=$(hostname) bot=$(systemctl is-active $SVC) mini_app=$RV voice1=$([ -f "$APP/wvoice.py" ] && echo yes || echo no)"
CUR=$(sha "$APP/whelp.py")
if [ "$CUR" = "$NEW" ]; then
  systemctl is-active --quiet "$SVC" || { systemctl restart "$SVC"; sleep 25; }
  if systemctl is-active --quiet "$SVC"; then say "${G}HELP3_LIVE already installed${N}"; exit 0; fi
  say "${R}FAIL the file is in place but the bot is not running — look at: journalctl -u $SVC -n 30${N}"; exit 1
fi
systemctl is-active --quiet "$SVC" || { say "${R}FAIL the bot is not running; nothing changed${N}"; exit 1; }
[[ " $OLD " == *" $CUR "* ]] || { say "${R}FAIL whelp.py is not the expected version (sha ${CUR:0:12}); nothing changed${N}"; exit 1; }
[ "$(df -Pm "$APP" | awk 'NR==2{print $4}')" -gt 100 ] || { say "${R}FAIL less than 100 MB free on the disk; nothing changed${N}"; exit 1; }

WORK=$(mktemp -d /var/tmp/wk-help3.XXXXXX) || { say "FAIL work folder; nothing changed"; exit 1; }
mkdir -p "$WORK/stage"
curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$WORK/whelp.py" "$RAW/$CODE_COMMIT/guardap/whelp.py" && [ "$(sha "$WORK/whelp.py")" = "$NEW" ] || { say "${R}FAIL download/sha; nothing changed${N}"; exit 1; }
cp -a "$APP"/*.py "$WORK/stage/" && cp "$WORK/whelp.py" "$WORK/stage/whelp.py" || { say "FAIL staging copy; nothing changed"; exit 1; }
chown -R "$OWN" "$WORK"
PF=$(cd "$WORK/stage" && sudo -u "$U" env WK_APP="$APP" timeout 180 "$PY" - <<'PYF' 2>&1 | tee "$WORK/pf.log" | grep -E '^PF'
import py_compile, sys, os, re, asyncio
py_compile.compile("whelp.py", doraise=True); print("PF compile=OK")
sys.path.insert(0, ".")
import wpanel as P, wkx as X, whelp as H, wmini
print("PF hooks=" + ("OK" if X.REV == 3 and asyncio.iscoroutinefunction(P.page_help) and asyncio.iscoroutinefunction(P.role_of) and str(wmini.app_url()).startswith("https://") else "FAIL"))
H.P = P; role = [None]; bad = []; n = 0
async def r(b, c, u): return role[0]
P.role_of = r; H.hook_help()
async def play():
    global n
    for role[0], want in (("creator", "mclprwtfes"), (None, "rwtfes")):
        t, k = await P.page_help(None, -5, 1)
        if [b["callback_data"][5:] for x in k["inline_keyboard"] for b in x if re.fullmatch(r"wp:h:[a-z]", b.get("callback_data", ""))].__len__() != len(want): bad.append("menu")
        for s in want:
            t, k = await P.page_help(None, -5, 1, s); n += 1
            if t.count("<b>") != t.count("</b>") or len(t) > 9000 or len(re.findall(r"<(?:b|i|code|tg-emoji)\b", t)) > 95: bad.append(s)
    role[0] = "creator"; t, k = await P.page_help(None, -5, 1, None, "سکوت")
    if "حذف سکوت" not in t: bad.append("search")
asyncio.run(play())
print("PF pages=" + ("OK n=%d" % n if not bad and n == 16 else "FAIL %s" % bad))
sys.stdout.flush(); os._exit(0)
PYF
)
PF=$(sed -E "$RED" <<< "$PF")
for k in compile hooks pages; do
  grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL ($k) — nothing changed${N}"; while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <({ grep -E "^PF $k=" <<< "$PF"; grep -v '^PF' "$WORK/pf.log" | tail -5; } | sed -E "$RED" | cut -c1-200); exit 1; }
done
say "preflight: OK (all pages were made in a copy)"

# ---- backup, then the new file; from here on every failure and every interrupt puts the file of before back
BK="$APP/backup-help3-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BK" && cp -a "$APP/whelp.py" "$BK/" && [ "$(sha "$BK/whelp.py")" = "$CUR" ] || { say "${R}FAIL backup; nothing changed${N}"; exit 1; }
restore(){ trap '' INT TERM; cp -a "$BK/whelp.py" "$APP/.whelp.py.old2" && mv -f "$APP/.whelp.py.old2" "$APP/whelp.py"; }
trap 'restore; systemctl restart "$SVC"; say "${R}INTERRUPTED -> rollback${N} backup=$BK"; exit 1' INT TERM
T="$APP/.whelp.py.new2"
cp "$WORK/whelp.py" "$T" && chown "$OWN" "$T" && chmod --reference="$APP/bot.py" "$T" && mv -f "$T" "$APP/whelp.py" && [ "$(sha "$APP/whelp.py")" = "$NEW" ] || { restore; trap - INT TERM; say "${R}FAIL install; the file of before is back (the bot was not restarted)${N}"; exit 1; }
systemctl stop "$SVC"; sleep 2      # the journal counts whole seconds: no line of the version before may be counted
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemctl start "$SVC"
newlog(){ journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null; }
ok=0
for i in $(seq 1 60); do sleep 2; J=$(newlog); grep -q "Run polling for bot" <<< "$J" && ok=1 && break; systemctl is-active --quiet "$SVC" || break; done
for i in $(seq 1 60); do J=$(newlog); grep -qE "hyper vision ready|hyper vision unavailable" <<< "$J" && break; sleep 2; done
sleep 25; J=$(newlog)
TB=$(grep -c Traceback <<< "$J")
CM=$(grep -c "commands rev 3 ready: wfun wtools wtrust whelp" <<< "$J")
ER=$(grep -cE "whelp (install|tick|text|pre|seen)|help topics|help pm" <<< "$J")
MR=$(grep -c "mini app rev $RV at /wk/s" <<< "$J")
LG=$(cd "$APP" && sudo -u "$U" timeout 60 "$PY" - "$PORT" <<'PYL' 2>/dev/null | grep '^LG'
import re, json, time, hmac, hashlib, sys, urllib.parse, urllib.request, urllib.error
env = {}
for line in open(".env", encoding="utf-8", errors="replace"):
    m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$", line)
    if m: env[m.group(1)] = m.group(2).strip().strip("'\"").strip()
d = {"auth_date": str(int(time.time()) - 20), "user": json.dumps({"id": int(env.get("OWNER_ID") or 0), "first_name": "check"})}
k = hmac.new(b"WebAppData", env.get("BOT_TOKEN", "").encode(), hashlib.sha256).digest()
d["hash"] = hmac.new(k, "\n".join("%s=%s" % (x, d[x]) for x in sorted(d)).encode(), hashlib.sha256).hexdigest()
def get(p):
    try:
        with urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:%s%s" % (sys.argv[1], p), headers={"X-Init-Data": urllib.parse.urlencode(d)}), timeout=20) as r: return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e: return e.code, {}
    except Exception: return 0, {}
a, me = get("/wk/api/s/me"); b, hp = get("/wk/api/s/help")
n = sum(len(t.get("items") or []) for t in hp.get("topics") or []); has = any(i.get("c") == "بیو" for t in hp.get("topics") or [] for i in t.get("items") or [])
print("LG login=%s me=%s help=%s commands=%d" % ("OK" if (a, b) == (200, 200) and has else "FAIL", a, b, n))
PYL
)
say "journal: polling=$ok tracebacks=$TB commands=$CM module_errors=$ER mini=$MR"
say "${LG:-LG login=FAIL (no answer)}"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$CM" -ge 1 ] && [ "$ER" = 0 ] && [ "$MR" -ge 1 ] && grep -q "LG login=OK" <<< "$LG"; then
  trap - INT TERM
  say "${G}HELP3_LIVE${N} backup=$BK"
  say "${Y}بعدی: در پیوی ربات بنویس: راهنما${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <(grep -E "Error|Traceback|help|commands|panel:|mini" <<< "$J" | tail -10 | sed -E "$RED" | cut -c1-180)
  systemctl stop "$SVC"; restore; systemctl start "$SVC"; trap - INT TERM; sleep 10
  if [ "$(sha "$APP/whelp.py")" = "$CUR" ] && systemctl is-active --quiet "$SVC"; then say "rollback=active (the version before is back)"; else say "${R}ROLLBACK_FAILED backup=$BK${N}"; fi
  exit 1
fi
