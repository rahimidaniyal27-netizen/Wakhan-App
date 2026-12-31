#!/usr/bin/env bash
# WAKHAN Guard — films (Hyper Vision rev 8, anti-porn rev 3): up to 96 pictures of a film are looked at small, the most suspicious moments go to the real check first;
# a film is only removed when two moments and (for Hyper Vision) an online model agree. No new model, no new key, nothing is stored.
# Touches only: wkhyper.py, wkvision.py, and new: wkfilm.py. The database and everything else stay as they are.
# Order: checks -> download (commit and sha256 fixed) -> a made-up film is really checked in a copy first -> backup -> new files -> start -> the start lines, both models, the page
# and a signed login must be there -> otherwise the files of before come back by themselves.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=b6e2bcd116796b7295d7d41e578ba7499b821482
declare -A NEW=([wkfilm.py]=e6825bf98a906a6d8e1c3c3f90dc4166af22969e9c555a23e1ffe99fd1772b92 [wkvision.py]=c71939c18021d993594be914a9ae6b856bd2c864930daf0cad3456c3432c1eb7 [wkhyper.py]=724a32b6ed94f17fb8414cb61935332f165e2a3d3f2c2ba7547b590c44648fe1)
declare -A OLD=([wkvision.py]="1b31d5485bd09f4eaaccfa952b486d912ca13aea94b43fc59195af050a4d92ad" [wkhyper.py]="0adc08aee0a192748c5817cd01534e197df15afd439f1b1f81b707106447dd02")
CODE="wkfilm.py wkvision.py wkhyper.py"
FRESH="wkfilm.py"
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
for f in bot.py web.py wmini.py mini.html wmini_tr.py wpanel.py wkx.py wtools.py wtrust.py whelp.py wlog.py nsfw.py wkvision.py wexceptions.py wcare.py models/siglip2v.onnx models/siglip2so.onnx data/wakhan.db; do [ -f "$APP/$f" ] || { say "${R}FAIL $f is not there; nothing changed${N}"; exit 1; }; done
[ -x "$PY" ] || { say "${R}FAIL no python of the bot; nothing changed${N}"; exit 1; }
for f in $CODE; do [ ! -L "$APP/$f" ] || { say "${R}FAIL $f is a link; nothing changed${N}"; exit 1; }; done
OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
say "host=$(hostname) bot=$(systemctl is-active $SVC) ram_free_mb=$(free -m | awk '/Mem:/{print $7}')"
all=1; for f in $CODE; do [ "$(sha "$APP/$f")" = "${NEW[$f]}" ] || all=0; done
if [ $all = 1 ]; then
  systemctl restart "$SVC"; sleep 25
  if systemctl is-active --quiet "$SVC"; then say "${G}HYPER8_LIVE already installed${N} (restarted)"; exit 0; fi
  say "${R}FAIL the files are in place but the bot is not running — look at: journalctl -u $SVC -n 30${N}"; exit 1
fi
systemctl is-active --quiet "$SVC" || { say "${R}FAIL the bot is not running; nothing changed${N}"; exit 1; }
for f in wkhyper.py wkvision.py; do
  c=$(sha "$APP/$f"); known=0; for h in ${OLD[$f]} ${NEW[$f]}; do [ "$c" = "$h" ] && known=1; done
  [ $known = 1 ] || { say "${R}FAIL $f is not the expected version (sha ${c:0:12}); nothing changed${N}"; exit 1; }
done
for f in $FRESH; do [ -e "$APP/$f" ] || continue; c=$(sha "$APP/$f"); known=0; for h in ${OLD[$f]:-} ${NEW[$f]}; do [ "$c" = "$h" ] && known=1; done; [ $known = 1 ] || { say "${R}FAIL there is another $f; nothing changed${N}"; exit 1; }; done
[ "$(df -Pm "$APP" | awk 'NR==2{print $4}')" -gt 150 ] || { say "${R}FAIL less than 150 MB free on the disk; nothing changed${N}"; exit 1; }

WORK=/var/tmp/wk-hyper8
rm -rf /var/tmp/wk-hyper8; mkdir -p "$WORK/dl" "$WORK/stage" || { say "FAIL work folder"; exit 1; }
for f in "${!NEW[@]}"; do
  curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$WORK/dl/$f" "$RAW/$CODE_COMMIT/guardap/$f" && [ "$(sha "$WORK/dl/$f")" = "${NEW[$f]}" ] || { say "${R}FAIL download/sha $f; nothing changed${N}"; exit 1; }
done
cp -a "$APP"/*.py "$WORK/stage/" || { say "FAIL staging copy; nothing changed"; exit 1; }
for f in "${!NEW[@]}"; do cp "$WORK/dl/$f" "$WORK/stage/$f" || { say "FAIL staging copy; nothing changed"; exit 1; }; done
chown -R "$OWN" "$WORK"
cp "$APP"/hv_text6.npz "$APP"/hv_text6_so.npz "$APP"/hv_heads7.npz "$WORK/stage/" && chown "$OWN" "$WORK"/stage/*.npz && ln -s "$APP/models" "$WORK/stage/models" || { say "FAIL staging copy; nothing changed"; exit 1; }
PF=$(cd "$WORK/stage" && sudo -u "$U" env WK_APP="$APP" timeout 400 "$PY" - <<'PYF' 2>&1 | tee "$WORK/pf.log" | grep -E '^PF'
import py_compile, sys, os, time, subprocess, asyncio
for f in ("wkhyper.py", "wkvision.py", "wkfilm.py"): py_compile.compile(f, doraise=True)
print("PF compile=OK")
sys.path.insert(0, ".")
import wkhyper as H, wkvision as V, wkfilm as F, nsfw, wmedia_review as R
print("PF rev=" + ("OK" if H.HYPER_REV == 8 and V.VISION_REV == 3 and F.REV == 1 and callable(R.frames) and callable(nsfw.scan_order) and callable(nsfw.classify_images) else "FAIL"))
a, b = H.ready(), V.ready(); print("PF models=" + ("OK" if a and b else "FAIL %s %s" % (a, b)))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=25:duration=200", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "t.mp4"], timeout=120)
if not os.path.exists("t.mp4") or os.path.getsize("t.mp4") < 1000: subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=25:duration=200", "t.mp4"], timeout=200)
F.install(); t = time.time(); L = R.frames("t.mp4", "video", 3); dt = time.time() - t
print("PF film=" + ("OK" if len(L) >= 8 and F.STATS["films"] == 1 and all(x[:2] == b"\xff\xd8" for x in L) else "FAIL %d %s" % (len(L or ()), F.STATS))); print("PFI a film of 200 s: %d pictures chosen in %.0f s" % (len(L), dt))
t = time.time(); s = nsfw.classify_images(list(L), "video", 3); print("PF calm=" + ("OK" if not nsfw.verdict(s, 3)[0] else "FAIL a test picture counts as bad")); print("PFI and checked in %.0f s" % (time.time() - t))
sys.stdout.flush(); os._exit(0)
PYF
)
PF=$(sed -E "$RED" <<< "$PF")
for k in compile rev models film calm; do
  grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL ($k) — nothing changed${N}"; while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <({ grep -E "^PF $k=" <<< "$PF"; grep -v '^PF' "$WORK/pf.log" | tail -5; } | sed -E "$RED" | cut -c1-200); exit 1; }
done
say "preflight: OK"
while IFS= read -r l; do say "$l"; done < <(grep '^PFI' <<< "$PF" | cut -c5-200)

# ---- backup, then the new files; from here on every failure and every interrupt puts the files of before back
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-hyper8-$TS"
bk_ok=1; mkdir -p "$BK" || bk_ok=0
for f in $CODE; do [ -e "$APP/$f" ] || continue; cp -a "$APP/$f" "$BK/" && [ -s "$BK/$f" ] && [ "$(sha "$BK/$f")" = "$(sha "$APP/$f")" ] || bk_ok=0; done
[ $bk_ok = 1 ] || { say "${R}FAIL backup; nothing changed${N}"; exit 1; }
restore(){
  trap '' INT TERM
  mkdir -p "$BK/taken-out"
  for f in wkhyper.py wkvision.py $FRESH; do
    if [ -s "$BK/$f" ]; then cp -a "$BK/$f" "$APP/.$f.oldc1" && mv -f "$APP/.$f.oldc1" "$APP/$f"
    elif [ -f "$APP/$f" ]; then mv -f "$APP/$f" "$BK/taken-out/$f"; fi
  done
  return 0
}
put(){ local t="$APP/.$1.newc1"; cp "$WORK/stage/$1" "$t" && chown "$OWN" "$t" && chmod --reference="$APP/bot.py" "$t" && mv -f "$t" "$APP/$1" && [ "$(sha "$APP/$1")" = "$(sha "$WORK/stage/$1")" ]; }
trap 'restore; systemctl restart "$SVC"; say "${R}INTERRUPTED -> rollback${N} backup=$BK"; exit 1' INT TERM
inst_ok=1
for f in $CODE; do [ $inst_ok = 1 ] && { put "$f" || inst_ok=0; }; done
[ $inst_ok = 1 ] || { restore; trap - INT TERM; say "${R}FAIL install; the files of before are back (the bot was not restarted)${N}"; exit 1; }
systemctl stop "$SVC"; sleep 2      # the journal counts whole seconds: no line of the version before may be counted
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemctl start "$SVC"
newlog(){ journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null; }
ok=0
for i in $(seq 1 60); do sleep 2; J=$(newlog); grep -q "Run polling for bot" <<< "$J" && ok=1 && break; systemctl is-active --quiet "$SVC" || break; done
for i in $(seq 1 60); do J=$(newlog); grep -qE "second opinion ready|second opinion unavailable" <<< "$J" && break; sleep 2; done
sleep 25; J=$(newlog)
TB=$(grep -c Traceback <<< "$J")
ER=$(grep -cE "hyper (install|media_of|wrap|tables)|hyper vision unavailable|second opinion unavailable|hyper heads unavailable|films install|vision models unavailable" <<< "$J"); GK=$(grep -c "commands rev 4 ready" <<< "$J")
HV=$(grep -c "hyper vision ready (siglip2 base/16-256, 360 prompts, rev 8)" <<< "$J"); SO=$(grep -c "second opinion ready" <<< "$J"); FI=$(grep -c "films ready (rev 1)" <<< "$J"); HD=$(grep -c "hyper heads ready" <<< "$J"); MM=$(grep -cE "hyper media: [12]$" <<< "$J")
MR=$(grep -c "mini app rev 43 at /wk/s" <<< "$J")
H1=$(curl -s --max-time 10 "http://127.0.0.1:$PORT/wk/s" 2>/dev/null | grep -c 'id="hrow"')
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
a, me = get("/wk/api/s/me"); b, hp = get("/wk/api/s/shop")
has = isinstance(hp.get("groups"), list) and isinstance(hp.get("table"), dict)
print("LG login=%s me=%s shop=%s my_groups=%d" % ("OK" if (a, b) == (200, 200) and has else "FAIL", a, b, len(hp.get("groups") or [])))
PYL
)
say "journal: polling=$ok tracebacks=$TB commands=$GK module_errors=$ER mini43=$MR hyper8=$HV films=$FI heads=$HD big_model=$SO more_media=$MM page=$H1"
say "${LG:-LG login=FAIL (no answer)}"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$GK" -ge 1 ] && [ "$ER" = 0 ] && [ "$HV" -ge 1 ] && [ "$SO" -ge 1 ] && [ "$HD" -ge 1 ] && [ "$FI" -ge 1 ] && [ "$MR" = 1 ] && [ "$H1" -ge 1 ] && grep -q "LG login=OK" <<< "$LG"; then
  trap - INT TERM
  say "${G}HYPER8_LIVE${N} backup=$BK"
  say "${Y}بعدی: از یک عضو عادی بخواه یک فیلم معمولی بفرستد؛ باید بماند${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <(grep -E "Error|Traceback|commands|hyper|panel:|mini" <<< "$J" | tail -10 | sed -E "$RED" | cut -c1-180)
  systemctl stop "$SVC"; restore; systemctl start "$SVC"; trap - INT TERM; sleep 10
  good=1; for f in $CODE; do if [ -s "$BK/$f" ]; then [ "$(sha "$APP/$f")" = "$(sha "$BK/$f")" ] || good=0; else [ ! -e "$APP/$f" ] || good=0; fi; done
  systemctl is-active --quiet "$SVC" || good=0
  if [ $good = 1 ]; then say "rollback=$(systemctl is-active $SVC) (the version before is back)"; else say "${R}ROLLBACK_FAILED backup=$BK${N}"; fi
  exit 1
fi
