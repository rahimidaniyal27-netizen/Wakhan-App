#!/usr/bin/env bash
# WAKHAN Guard — Hyper Vision rev 7 and anti-porn rev 2 (mini app rev 43; works on rev 5 and on rev 6): better descriptions for both models, the big model looks at every hint, scores of related parts are summed,
# weapons and cruelty to animals are removed by default, step by step ban, 12 frames of a film, and media that never reached the models. No new model, no new key.
# Trained heads for weapons, violence and drugs beside the descriptions; the anti-porn models look at every picture, its parts and more frames.
# Touches only: wkhyper.py, wkvision.py, wmini.py, wmini_tr.py, and new: hv_text6.npz, hv_text6_so.npz, hv_heads7.npz. The database and the old files in models/ stay as they are.
# Order: checks -> download (commit and sha256 fixed) -> the real models are tried in a copy first -> backup -> new files -> start -> the start lines, both models, the page
# and a signed login must be there -> otherwise the files of before come back by themselves.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=e24ee0ac3207ea8f5824637c2ec2e73649d1b4ba
declare -A NEW=([hv_text6.npz]=71d47c51fcc85d75c4cf23c88c52ef5c03129b0a4484298460905103bba40b72 [hv_text6_so.npz]=0b9b04fbb6a9cb7dabdd96f5fd338d987fa905966c870c074c66f189e75a35fe [hv_heads7.npz]=c6367d3e6b2c2a2c67561ffc5fbdcf184b20cb44e5195e514f7d9604235fcf5e [wkhyper.py]=0adc08aee0a192748c5817cd01534e197df15afd439f1b1f81b707106447dd02 [wkvision.py]=1b31d5485bd09f4eaaccfa952b486d912ca13aea94b43fc59195af050a4d92ad [wmini_tr.py]=5c04b5acef9060df15fa8595948a56598fc7e635dfc37af283cf1c4621aaadf8 [wmini.py]=11b739a43a1a04b4e5c5136db32d9c32236f260a9e501e2511f53d9480fd4553)
declare -A OLD=([wkhyper.py]="de8bfab16ec777748004dd0b2197fa1f0b41ec3c826ce7deac18313775a54995 f39d0140ee25a2062b678dad927b8f7c3f1d495baf5bddafe18f063bdac0dfb6" [wkvision.py]="8abb72ca4ac53eea9a20dc6e1c683eb7f465cd49b0df3727059ed5e9397a12a3" [wmini_tr.py]="5c04b5acef9060df15fa8595948a56598fc7e635dfc37af283cf1c4621aaadf8 c580660aec8dd4d7417e8164114bcfc70d5d50fa94cfbde1226d6d20e26996ae" [wmini.py]="11b739a43a1a04b4e5c5136db32d9c32236f260a9e501e2511f53d9480fd4553 241bcf39dc7309e6a7cbbe2186a804efcd6ea21defb2b33116614810581e7fe5")
CODE="hv_text6.npz hv_text6_so.npz hv_heads7.npz wkhyper.py wkvision.py wmini_tr.py wmini.py"
FRESH="hv_text6.npz hv_text6_so.npz hv_heads7.npz"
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
  if systemctl is-active --quiet "$SVC"; then say "${G}HYPER7_LIVE already installed${N} (restarted)"; exit 0; fi
  say "${R}FAIL the files are in place but the bot is not running — look at: journalctl -u $SVC -n 30${N}"; exit 1
fi
systemctl is-active --quiet "$SVC" || { say "${R}FAIL the bot is not running; nothing changed${N}"; exit 1; }
for f in wkhyper.py wkvision.py wmini.py wmini_tr.py; do
  c=$(sha "$APP/$f"); known=0; for h in ${OLD[$f]} ${NEW[$f]}; do [ "$c" = "$h" ] && known=1; done
  [ $known = 1 ] || { say "${R}FAIL $f is not the expected version (sha ${c:0:12}); nothing changed${N}"; exit 1; }
done
for f in $FRESH; do [ -e "$APP/$f" ] || continue; c=$(sha "$APP/$f"); known=0; for h in ${OLD[$f]:-} ${NEW[$f]}; do [ "$c" = "$h" ] && known=1; done; [ $known = 1 ] || { say "${R}FAIL there is another $f; nothing changed${N}"; exit 1; }; done
[ "$(df -Pm "$APP" | awk 'NR==2{print $4}')" -gt 150 ] || { say "${R}FAIL less than 150 MB free on the disk; nothing changed${N}"; exit 1; }

WORK=/var/tmp/wk-hyper7
rm -rf /var/tmp/wk-hyper7; mkdir -p "$WORK/dl" "$WORK/stage" || { say "FAIL work folder"; exit 1; }
for f in "${!NEW[@]}"; do
  curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$WORK/dl/$f" "$RAW/$CODE_COMMIT/guardap/$f" && [ "$(sha "$WORK/dl/$f")" = "${NEW[$f]}" ] || { say "${R}FAIL download/sha $f; nothing changed${N}"; exit 1; }
done
cp -a "$APP"/*.py "$WORK/stage/" || { say "FAIL staging copy; nothing changed"; exit 1; }
for f in "${!NEW[@]}"; do cp "$WORK/dl/$f" "$WORK/stage/$f" || { say "FAIL staging copy; nothing changed"; exit 1; }; done
chown -R "$OWN" "$WORK"
ln -s "$APP/models" "$WORK/stage/models" || { say "FAIL staging copy; nothing changed"; exit 1; }
PF=$(cd "$WORK/stage" && sudo -u "$U" env WK_APP="$APP" timeout 400 "$PY" - <<'PYF' 2>&1 | tee "$WORK/pf.log" | grep -E '^PF'
import py_compile, sys, os, re, asyncio, io, time, types, urllib.request
for f in ("wkhyper.py", "wkvision.py", "wmini.py", "wmini_tr.py"): py_compile.compile(f, doraise=True)
print("PF compile=OK")
sys.path.insert(0, ".")
import wmini, wkhyper as H, wkvision as V, nsfw
print("PF rev=" + ("OK" if wmini.MINI_REV == 43 and H.HYPER_REV == 7 and V.VISION_REV == 2 and len(H._heads()) == 6 and callable(nsfw.scan_order) and asyncio.iscoroutinefunction(nsfw.read_images) else "FAIL"))
from PIL import Image, ImageDraw
im = Image.new("RGB", (640, 480), (120, 170, 220)); d = ImageDraw.Draw(im); d.rectangle((0, 330, 640, 480), fill=(70, 130, 60)); d.ellipse((480, 40, 560, 120), fill=(250, 220, 90)); im.save("t.jpg"); raw = open("t.jpg", "rb").read()
a, b = H.ready(), H.ready_so()
print("PF models=" + ("OK" if a and b else "FAIL base=%s big=%s" % (a, b)))
if a and b:
    t = time.time(); [H.analyse("t.jpg") for _ in range(4)]; t1 = (time.time() - t) / 4; t = time.time(); o = [H.analyse_so(raw) for _ in range(3)][0]; t2 = (time.time() - t) / 3
    t = time.time(); v = V.ready(); V.begin(); e = V.enrich("t.jpg", {}); t3 = time.time(); V.begin(); V.enrich("t.jpg", {}); print("PF vision=" + ("OK" if v and not V.frame_hits(e, 3) and V.STATS["errors"] == 0 else "FAIL ready=%s %s" % (v, V.STATS))); print("PFI anti-porn, one picture: %d ms" % ((time.time() - t3) * 1000))
    print("PF calm=" + ("OK" if max(o[c] for c in H.ORDER) < .5 and max(o["p_" + c] for c in H.HEADED) < .5 else "FAIL a plain landscape counts as bad")); print("PFI one picture: first model %d ms, big model %d ms" % (t1 * 1000, t2 * 1000))
try:
    import wexceptions as E
    N = types.SimpleNamespace; th = N(file_id="t", file_unique_id="ut", file_size=1)
    m = N(photo=None, sticker=None, animation=None, video=None, video_note=None, document=None, story=None, text=None, caption=None, entities=None, caption_entities=None, audio=N(file_id="a", file_unique_id="ua", thumbnail=th), message_id=1, chat=N(id=-1), from_user=N(id=1), sender_chat=None, via_bot=None, external_reply=None, paid_media=None)
    print("PFI keys for a song cover: %s" % (E.media_keys(m),))
except Exception as e: print("PFI keys for a song cover: %s" % type(e).__name__)
try:
    env = dict(l.rstrip("\n").split("=", 1) for l in open(os.environ["WK_APP"] + "/.env", encoding="utf-8") if "=" in l and not l.startswith("#")); ks = [k.strip() for k in re.split(r"[,; ]+", env.get("AI_KEY", "").strip("\"' ")) if k.strip()]; L = []
    for k in ks[:5]:
        try: L.append(str(urllib.request.urlopen(urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=1", headers={"x-goog-api-key": k}), timeout=20).status))
        except Exception as e: L.append(str(getattr(e, "code", type(e).__name__)))
    print("PFI Gemini key answers (200 = works): %s" % (" ".join(L) or "no key"))
except Exception as e: print("PFI Gemini key: %s" % type(e).__name__)
sys.stdout.flush(); os._exit(0)
PYF
)
PF=$(sed -E "$RED" <<< "$PF")
for k in compile rev models vision calm; do
  grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL ($k) — nothing changed${N}"; while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <({ grep -E "^PF $k=" <<< "$PF"; grep -v '^PF' "$WORK/pf.log" | tail -5; } | sed -E "$RED" | cut -c1-200); exit 1; }
done
say "preflight: OK"
while IFS= read -r l; do say "$l"; done < <(grep '^PFI' <<< "$PF" | cut -c5-200)

# ---- backup, then the new files; from here on every failure and every interrupt puts the files of before back
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-hyper7-$TS"
bk_ok=1; mkdir -p "$BK" || bk_ok=0
for f in $CODE; do [ -e "$APP/$f" ] || continue; cp -a "$APP/$f" "$BK/" && [ -s "$BK/$f" ] && [ "$(sha "$BK/$f")" = "$(sha "$APP/$f")" ] || bk_ok=0; done
[ $bk_ok = 1 ] || { say "${R}FAIL backup; nothing changed${N}"; exit 1; }
restore(){
  trap '' INT TERM
  mkdir -p "$BK/taken-out"
  for f in wkhyper.py wkvision.py wmini.py wmini_tr.py $FRESH; do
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
ER=$(grep -cE "hyper (install|media_of|wrap|tables)|hyper vision unavailable|second opinion unavailable|hyper heads unavailable|vision models unavailable" <<< "$J"); GK=$(grep -c "commands rev 4 ready" <<< "$J")
HV=$(grep -c "hyper vision ready (siglip2 base/16-256, 360 prompts, rev 7)" <<< "$J"); SO=$(grep -c "second opinion ready" <<< "$J"); HD=$(grep -c "hyper heads ready" <<< "$J"); MM=$(grep -cE "hyper media: [12]$" <<< "$J")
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
say "journal: polling=$ok tracebacks=$TB commands=$GK module_errors=$ER mini43=$MR hyper7=$HV heads=$HD big_model=$SO more_media=$MM page=$H1"
say "${LG:-LG login=FAIL (no answer)}"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$GK" -ge 1 ] && [ "$ER" = 0 ] && [ "$HV" -ge 1 ] && [ "$SO" -ge 1 ] && [ "$HD" -ge 1 ] && [ "$MR" = 1 ] && [ "$H1" -ge 1 ] && grep -q "LG login=OK" <<< "$LG"; then
  trap - INT TERM
  say "${G}HYPER7_LIVE${N} backup=$BK"
  say "${Y}بعدی: بنویس «نصب شد» تا بگویم چطور امتحانش کنی${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <(grep -E "Error|Traceback|commands|hyper|panel:|mini" <<< "$J" | tail -10 | sed -E "$RED" | cut -c1-180)
  systemctl stop "$SVC"; restore; systemctl start "$SVC"; trap - INT TERM; sleep 10
  good=1; for f in $CODE; do if [ -s "$BK/$f" ]; then [ "$(sha "$APP/$f")" = "$(sha "$BK/$f")" ] || good=0; else [ ! -e "$APP/$f" ] || good=0; fi; done
  systemctl is-active --quiet "$SVC" || good=0
  if [ $good = 1 ]; then say "rollback=$(systemctl is-active $SVC) (the version before is back)"; else say "${R}ROLLBACK_FAILED backup=$BK${N}"; fi
  exit 1
fi
