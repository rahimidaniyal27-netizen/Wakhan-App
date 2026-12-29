#!/usr/bin/env bash
# WAKHAN Guard — mini app rev 37: the first page is the list of my groups, a group is a space of its own (summary, protection, admins, members, more), the admins are read every 5 seconds
# and their Telegram rights are switched one by one, the staff sees everybody who started the bot, the lists read themselves again.
# Touches only: mini.html, wmini.py, wmini_tr.py and a NEW folder wkart/ (pictures of the page). The games, the rules of the bot, the whisper bot and every
# data file stay as they are. Works on rev 32 to 36.
# Order: checks -> download (commit and sha256 fixed) -> everything is tried in a copy first, the new list of members runs there against the real database
# (read only) -> backup -> new files -> start -> the page, the pictures and a signed login over the public address must answer (the login is built on this
# server from the bot's own key, which is never printed; nothing is written into any chat) -> otherwise the files of before come back by themselves.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=fb653e47fff963ef0e73d2fc66f4ee520591b7dd
declare -A NEW=([wmini.py]=7b8cf56465dd9eef0f0323dfeb1aaeb8b816cd6339db129247b82114ac4be47a [mini.html]=a45287c3b58c01de7517719e55cbf29ced1afe91c251b503832cf82afb1af03e [wmini_tr.py]=137768dce0507bfb888da23715be6183e418f84e7dc8ea624c18405ba9d7bb4b [wkart-r34.tgz]=4bf6d2a98552f59a499585eb24c002b8d504a9769afaa213f7c112952d534100)
declare -A OLD=([wmini.py]="e9a2f78729f94eaf3daf430bc202cea897946f0f17b8233926ff4ef233d2c12f 7452767487cdf78bb44184c63c7ff8cc94c2a74fc86fd760fea476dcdd75fe54 c8a111c704fa942f6d051cf8d8d41905b8da12b4295eba5c62a6b0e32ca77c52 7fa08d8f1caca866549156984fd0ef19b171aa1ef32216fb258898fdbc4ef754 96c57826991c197708aa8884f049da45e95f8bc6a33f9a7942e1ba0d531765af" [mini.html]="753939360df90b55db974acaace08e1476eb763f795269410d1bf6ecd9579899 f026b9de2c044247709099464ad66d7875875a3f294d9fd19072abf0271e0b36 a64fb85c754b7bb4044f2b49452097791c5e38d548336312441d53b952c46f2a fd6984f079f9dbf0c98d72294966d8a4d5b34add6d46e892bbe10ddc3fccefa8 a11e44ec7334e9786e196993effd007f9c368584c988e35c92ed18143af64a24" [wmini_tr.py]="ae37a27a03fbd874e66c9f4798f23751f8d99eec6e8903071f86b853de1c9e04 a546c1e4e6557a71ff563b85447b5be978f9f908149a9a2a3ec87eceedd1e6fc 2cdeb3e1945b3ab2b4993a5e64f509fd2cc86360912a12eaa4b9cbf337b91516")      # rev 32, rev 33 and the first page of rev 34 (empty on the iPhone)
VART=a62b1ddec7          # version of the pictures (file VERSION in the archive)
ASUMS=b9952beb629aec3855eef58ddad1fb7b057a74680ae62290f6c7fabf3805f4f5        # sha256 of the list of all pictures inside the archive
DRAGON=110370      # bytes of wkart/dragon.webp
CODE="wmini_tr.py mini.html wmini.py"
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
[ -f "$APP/bot.py" ] && [ -f "$APP/web.py" ] && [ -f "$APP/wmini.py" ] && [ -f "$APP/mini.html" ] && [ -f "$APP/wmini_tr.py" ] && [ -f "$APP/wpanel.py" ] && [ -d "$APP/wkgames" ] && [ -f "$APP/data/wakhan.db" ] && [ -x "$PY" ] || { say "${R}FAIL this is not the guard bot with mini app 32 to 35; nothing changed${N}"; exit 1; }
for f in $CODE; do [ ! -L "$APP/$f" ] || { say "${R}FAIL $f is a link; nothing changed${N}"; exit 1; }; done
[ ! -L "$APP/wkart" ] || { say "${R}FAIL wkart is a link; nothing changed${N}"; exit 1; }
OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
say "host=$(hostname) bot=$(systemctl is-active $SVC) ram_free_mb=$(free -m | awk '/Mem:/{print $7}')"
art_ok(){ [ "$(cat "$1/VERSION" 2>/dev/null)" = "$VART" ] && [ "$(sha "$1/SUMS")" = "$ASUMS" ] && (cd "$1" && sha256sum -c --quiet SUMS) >/dev/null 2>&1; }
done_all=1; for f in $CODE; do [ "$(sha "$APP/$f")" = "${NEW[$f]}" ] || done_all=0; done; art_ok "$APP/wkart" || done_all=0
if [ $done_all = 1 ]; then
  live(){ [ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/gs/art/$VART/dragon.webp" 2>/dev/null)" = 200 ]; }      # only the new wmini.py knows the pictures
  if systemctl is-active --quiet "$SVC" && ! live; then      # the files were put in place but the bot still runs the code of before (the run was cut off before the restart)
    systemctl restart "$SVC"; for i in $(seq 1 45); do sleep 2; live && break; done
    if live; then say "${G}MINI37_LIVE${N} the files were already in place; the bot was restarted"; exit 0; fi
    say "${R}FAIL the files are in place but the bot does not serve them — look at: journalctl -u $SVC -n 30${N}"; exit 1
  fi
  if systemctl is-active --quiet "$SVC"; then say "${G}MINI37_LIVE already installed${N}"; exit 0; fi
  say "${R}FAIL the files are in place but the bot is not running — look at: journalctl -u $SVC -n 30${N}"; exit 1
fi
systemctl is-active --quiet "$SVC" || { say "${R}FAIL the bot is not running; nothing changed${N}"; exit 1; }
for f in $CODE; do
  c=$(sha "$APP/$f"); known=0; for h in ${OLD[$f]} ${NEW[$f]}; do [ "$c" = "$h" ] && known=1; done
  [ $known = 1 ] || { say "${R}FAIL $f on the server is not the version of mini app 32 to 36 (sha ${c:0:12}); nothing changed${N}"; exit 1; }
done
[ "$(df -Pm "$APP" | awk 'NR==2{print $4}')" -gt 100 ] || { say "${R}FAIL less than 100 MB free on the disk; nothing changed${N}"; exit 1; }

WORK=/var/tmp/wk-mini37
rm -rf /var/tmp/wk-mini37; mkdir -p "$WORK/dl" "$WORK/art" "$WORK/stage" || { say "FAIL work folder"; exit 1; }
for f in "${!NEW[@]}"; do
  curl --proto '=https' --tlsv1.2 -fsSL --max-time 180 -o "$WORK/dl/$f" "$RAW/$CODE_COMMIT/guardap/$f" && [ "$(sha "$WORK/dl/$f")" = "${NEW[$f]}" ] || { say "${R}FAIL download/sha $f; nothing changed${N}"; exit 1; }
done
tar -xzf "$WORK/dl/wkart-r34.tgz" -C "$WORK/art" --no-same-owner && [ -z "$(find "$WORK/art" ! -type f ! -type d -print -quit)" ] && [ "$(ls -A "$WORK/art")" = wkart ] && [ -z "$(find "$WORK/art/wkart" -mindepth 1 ! -name '*.webp' ! -name VERSION ! -name SUMS -print -quit)" ] && art_ok "$WORK/art/wkart" \
  || { say "${R}FAIL the archive of the pictures is not complete; nothing changed${N}"; exit 1; }
# ---- everything is tried in a copy first (nothing in $APP is touched yet)
cp -a "$APP"/*.py "$WORK/stage/" && for f in $CODE; do cp "$WORK/dl/$f" "$WORK/stage/$f" || exit 1; done && cp -a "$WORK/art/wkart" "$WORK/stage/wkart" || { say "FAIL staging copy; nothing changed"; exit 1; }
chown -R "$OWN" "$WORK"
PF=$(cd "$WORK/stage" && sudo -u "$U" env WK_APP="$APP" WK_VART="$VART" timeout 180 "$PY" - <<'PYF' 2>&1 | tee "$WORK/pf.log" | grep -E '^PF'
import py_compile, sys, os, re, json, types, sqlite3, asyncio
for f in ("wmini.py", "wmini_tr.py"):
    py_compile.compile(f, doraise=True)
print("PF compile=OK")
sys.path.insert(0, ".")
import wmini, wmini_tr
V = os.environ["WK_VART"]
print("PF rev=" + ("OK" if wmini.MINI_REV == 37 else "FAIL %s" % wmini.MINI_REV))
src = open("wmini.py", encoding="utf-8").read()
print("PF api=" + ("OK" if all(callable(getattr(wmini, a, None)) for a in ("api_members", "api_member", "api_group", "api_admins", "api_staff_people", "_pic_v", "_seen_person", "_start_seen", "_queue_counts", "_queue_n", "_member_count", "_adm_roles", "_warn_map", "_is_vip", "game_file", "_game_version", "install"))
                   and 'add_get("/wk/api/s/g/{cid}/members", api_members)' in src and 'add_get("/wk/api/s/g/{cid}/admins", api_admins)' in src and 'add_get("/wk/api/s/staff/people", api_staff_people)' in src and 'GAMES_V["art"] = _game_version("art")' in src else "FAIL"))
print("PF art=" + ("OK" if wmini._game_version("art") == V and os.path.basename(wmini.ART_DIR) == "wkart" and open("wkart/dragon.webp", "rb").read(12)[8:] == b"WEBP" and len([f for f in os.listdir("wkart") if f.endswith(".webp")]) >= 50 else "FAIL %s" % wmini._game_version("art")))
ui = wmini.UI
print("PF languages=" + ("OK" if all(set(ui) <= set(wmini_tr.UI[l]) and all(wmini_tr.UI[l][k] for k in ui) for l in ("ps", "en")) and wmini_tr.label("امروز", "en") == "Today" and wmini_tr.label("ضد پورن", "en") == "Anti-porn" else "FAIL"))
html = open("mini.html", encoding="utf-8").read()
miss = sorted(k for k in set(re.findall(r"""\bT\(\s*["']([a-z0-9_]+)["']""", html)) if k not in ui and not k.endswith("_") and k not in ("d", "m"))
print("PF texts=" + ("OK" if not miss else "FAIL %s" % miss[:5]))
need = ("<title>Wakhan Panel</title>", "function drawGroups", "function drawSummary", "function drawAdmins", "function openPeople", "function liveTick", 'id="gnav"', 'id="t-staff"', "function drawProtect", "function drawMembers", "function drawMore", "function openSection", "wk_g34_", '"X-Init-Data": init', "TG.close()", "function setLang", "function visionStats", "function drawMe", "function drawShop", "function openRoom", "/wk/gs/art/", "requestFullscreen")
print("PF html=" + ("OK" if all(x in html for x in need) and 'type="time"' not in html and len(html) > 200000 and "function setHead(" in html and not re.search(r"(?m)^(async )?function (head|css|style)\(|^(const|let) (head|css|style)\b", html) else "FAIL %s" % [x for x in need if x not in html][:3]))
# the new list of members and the counts of the home page against the real database, read only; the bot and Telegram are stand-ins
try:
    db = sqlite3.connect("file:%s/data/wakhan.db?mode=ro" % os.environ["WK_APP"], uri=True, timeout=20); db.row_factory = sqlite3.Row
    class Ctx:
        def __enter__(s): return db
        def __exit__(s, *a): return False
    for m in ("wstats", "wlog", "wexceptions"):
        sys.modules[m] = types.ModuleType(m)
    sys.modules["wstats"].flush = lambda: None; sys.modules["wlog"]._name = lambda c, u: ""; sys.modules["wexceptions"].special = lambda c, u: False
    wmini.B = types.SimpleNamespace(db=lambda: Ctx(), log=types.SimpleNamespace(warning=lambda *a: None, info=lambda *a: None))
    row = db.execute("select chat_id from groups order by paid_until desc limit 1").fetchone()
    cid = int(row[0]) if row else 0
    async def roles(c): return {}
    async def count(c): return 0
    async def user(req): return {"id": 1}
    async def grp(req, u): return {"s": {}}, cid
    wmini._adm_roles, wmini._member_count, wmini._user, wmini._group, wmini._user_pic = roles, count, user, grp, (lambda u: "")
    q = wmini._queue_counts(cid)
    R = lambda **k: types.SimpleNamespace(query=k, match_info={"cid": str(cid)})
    d = json.loads(asyncio.run(wmini.api_members(R())).text); d2 = json.loads(asyncio.run(wmini.api_members(R(f="warned", q="a"))).text); d3 = json.loads(asyncio.run(wmini.api_members(R(q="100%_"))).text)
    okm = sorted(q) == ["cases", "joins", "reports", "vision"] and all(isinstance(v, int) for v in q.values()) and all(isinstance(x.get("rows"), list) and isinstance(x.get("top"), list) for x in (d, d2, d3)) and len(d["rows"]) <= 30 \
        and all(set(r) >= {"uid", "name", "m7", "warns", "role", "vip"} for r in d["rows"])
    seen = db.execute("select count(*) from wk_seen where chat_id=?", (cid,)).fetchone()[0] if cid else 0
    print("PF members=" + ("OK" if okm and (len(d["rows"]) > 0 or seen == 0) else "FAIL") + " rows=%d top=%d warned=%d seen=%d queue=%s" % (len(d["rows"]), len(d["top"]), d["warned"], seen, "/".join(str(q[k]) for k in ("joins", "reports", "vision", "cases"))))
except Exception as e:
    print("PF members=FAIL %s %s" % (type(e).__name__, str(e)[:80]))
PYF
)
PF=$(sed -E "$RED" <<< "$PF")
for k in compile rev api art languages texts html members; do
  grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL ($k) — nothing changed${N}"; while IFS= read -r l; do say "  $l"; done < <(grep -E "^PF $k=" <<< "$PF" | cut -c1-200); while IFS= read -r l; do say "  $l"; done < <(grep -v '^PF' "$WORK/pf.log" | tail -3 | sed -E "$RED" | cut -c1-160); exit 1; }
done
say "preflight: OK ($(grep -E '^PF members=' <<< "$PF" | cut -c12-120))"

# ---- backup, then the new files; from here on every failure and every interrupt puts the files of before back
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-mini37-$TS"
bk_ok=1; mkdir -p "$BK" || bk_ok=0
for f in $CODE; do cp -a "$APP/$f" "$BK/" && [ -s "$BK/$f" ] && [ "$(sha "$BK/$f")" = "$(sha "$APP/$f")" ] || bk_ok=0; done
[ $bk_ok = 1 ] || { say "${R}FAIL backup; nothing changed${N}"; exit 1; }
ART_IN=0; ART_WAS=$(cat "$APP/wkart/VERSION" 2>/dev/null)
restore(){
  trap '' INT TERM
  for f in $CODE; do [ -s "$BK/$f" ] && cp -a "$BK/$f" "$APP/.$f.old37" && mv -f "$APP/.$f.old37" "$APP/$f"; done
  rm -rf /home/ubuntu/wakhan/.wkart.new37
  if [ $ART_IN = 1 ] && [ -d "$APP/wkart" ]; then mkdir -p "$BK/taken-out" && mv "$APP/wkart" "$BK/taken-out/wkart"; ART_IN=0; fi
  [ -d "$BK/wkart-was" ] && [ ! -e "$APP/wkart" ] && mv "$BK/wkart-was" "$APP/wkart"
  return 0
}
put(){ local t="$APP/.$1.new37"; cp "$WORK/dl/$1" "$t" && chown --reference="$APP/$1" "$t" && chmod --reference="$APP/$1" "$t" && mv -f "$t" "$APP/$1" && [ "$(sha "$APP/$1")" = "${NEW[$1]}" ]; }
trap 'restore; systemctl restart "$SVC"; say "${R}INTERRUPTED -> rollback${N} backup=$BK"; exit 1' INT TERM
inst_ok=1
rm -rf /home/ubuntu/wakhan/.wkart.new37; cp -a "$WORK/art/wkart" "$APP/.wkart.new37" && chown -R --reference="$APP/bot.py" "$APP/.wkart.new37" && chmod -R u=rwX,go=rX "$APP/.wkart.new37" && art_ok "$APP/.wkart.new37" || inst_ok=0
if [ $inst_ok = 1 ]; then
  trap '' INT TERM      # the two moves of the folder are not interrupted: it is either still the one of before or noted as new
  if [ -d "$APP/wkart" ]; then mv "$APP/wkart" "$BK/wkart-was" || inst_ok=0; fi
  [ $inst_ok = 1 ] && ART_IN=1 && mv "$APP/.wkart.new37" "$APP/wkart" || inst_ok=0
  trap 'restore; systemctl restart "$SVC"; say "${R}INTERRUPTED -> rollback${N} backup=$BK"; exit 1' INT TERM
fi
for f in $CODE; do [ $inst_ok = 1 ] && { put "$f" || inst_ok=0; }; done
[ $inst_ok = 1 ] && art_ok "$APP/wkart" || { restore; trap - INT TERM; say "${R}FAIL install; the files of before are back (the bot was not restarted)${N}"; exit 1; }
systemctl stop "$SVC"; sleep 2      # the journal counts whole seconds: no line of the version before may be counted
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemctl start "$SVC"
newlog(){ journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null; }
ok=0
for i in $(seq 1 60); do
  sleep 2
  J=$(newlog)
  grep -q "Run polling for bot" <<< "$J" && ok=1 && break
  systemctl is-active --quiet "$SVC" || break
done
sleep 6
J=$(newlog)
TB=$(grep -c Traceback <<< "$J")
MR=$(grep -c "mini app rev 37 at /wk/s" <<< "$J")
GA=$(grep -c "games ready: art=$VART " <<< "$J")
GF=$(grep -c "mini: games: " <<< "$J")      # a game that did not load
H1=$(curl -s --max-time 10 "http://127.0.0.1:$PORT/wk/s" 2>/dev/null | grep -c "wk_g34_")
H3=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/api/s/me" 2>/dev/null || echo 000)
A1=$(curl -s -o /dev/null -w '%{http_code}/%{size_download}' --max-time 10 "http://127.0.0.1:$PORT/wk/gs/art/$VART/dragon.webp" 2>/dev/null || echo 000)
A2=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/gs/art/$VART/nothing.webp" 2>/dev/null || echo 000)
LG=""
if [ $ok = 1 ]; then
LG=$(cd "$APP" && sudo -u "$U" env WK_VART="$VART" timeout 240 "$PY" - <<'PYL' 2>/dev/null | grep -E '^L[GX]'
import os, re, json, time, hmac, hashlib, urllib.parse, urllib.request, urllib.error
env = {}
for line in open(".env", encoding="utf-8", errors="replace"):
    m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$", line)
    if m: env[m.group(1)] = m.group(2).strip().strip("'\"").strip()
tok, own = env.get("BOT_TOKEN", ""), int(env.get("OWNER_ID") or 0)
def signed(age=20):
    d = {"auth_date": str(int(time.time()) - age), "user": json.dumps({"id": own, "first_name": "check"})}
    k = hmac.new(b"WebAppData", tok.encode(), hashlib.sha256).digest()
    d["hash"] = hmac.new(k, "\n".join("%s=%s" % (x, d[x]) for x in sorted(d)).encode(), hashlib.sha256).hexdigest()
    return urllib.parse.urlencode(d)
def get(path, init=None):
    r = urllib.request.Request("https://sub.kabulcafe.uk" + path, headers=dict({"User-Agent": "Mozilla/5.0"}, **({"X-Init-Data": init} if init else {})))
    try:
        with urllib.request.urlopen(r, timeout=15) as x:
            b = x.read()
            try: return x.status, json.loads(b.decode())
            except Exception: return x.status, b
    except urllib.error.HTTPError as e: return e.code, {}
    except Exception: return 0, {}
i = signed()
a, me = get("/wk/api/s/me", i)
me = me if isinstance(me, dict) else {}
gs = me.get("groups") or []
n = get("/wk/api/s/me")[0]; f = get("/wk/api/s/me", i[:-4] + "0000")[0]
art = (me.get("gv") or {}).get("art") == os.environ["WK_VART"]
pg, page = get("/wk/")
new = isinstance(page, bytes) and b"wk_g34_" in page and b"Wakhan Panel" in page
pa, pic = get("/wk/gs/art/%s/shield.webp" % os.environ["WK_VART"])
ok = a == 200 and isinstance(me.get("groups"), list) and isinstance(me.get("ui"), dict) and "t_more" in me["ui"] and (n, f) == (401, 401) and art and new and pa == 200 and isinstance(pic, bytes) and pic[8:12] == b"WEBP"
b = mb = ma = mn = mc = st = qn = -1; rows = top = 0; keys = lv = "-"
if gs:
    for one in gs[:3]:      # the first of my groups that answers (a group the bot has just left does not count against the new page)
        cid = one["id"]
        b, g = get("/wk/api/s/g/%s" % cid, i); g = g if isinstance(g, dict) else {}
        if b == 200: break
    keys = "OK" if isinstance(g.get("queue"), dict) and sorted(g["queue"]) == ["cases", "joins", "reports", "vision"] and isinstance(g.get("members"), int) and isinstance(g.get("sections"), list) else "FAIL"
    mb, d = get("/wk/api/s/g/%s/members" % cid, i); d = d if isinstance(d, dict) else {}
    rows, top = len(d.get("rows") or []), len(d.get("top") or [])
    ma = get("/wk/api/s/g/%s/members?f=admins" % cid, i)[0]; mn = get("/wk/api/s/g/%s/members" % cid)[0]
    if d.get("rows"):
        mc, card = get("/wk/api/s/g/%s/member?uid=%s" % (cid, d["rows"][0]["uid"]), i); lv = "OK" if isinstance(card, dict) and isinstance(card.get("lvl"), dict) and "last" in card and "vip" in card else "FAIL"
    st = get("/wk/api/s/g/%s/stats?days=7" % cid, i)[0]; qn = get("/wk/api/s/g/%s/queue" % cid, i)[0]
    aa, ad = get("/wk/api/s/g/%s/admins" % cid, i); ad = ad if isinstance(ad, dict) else {}; an = get("/wk/api/s/g/%s/admins" % cid)[0]
    pa_, pp = get("/wk/api/s/staff/people", i); pp = pp if isinstance(pp, dict) else {}; pn = get("/wk/api/s/staff/people")[0]
    live = aa == 200 and isinstance(ad.get("admins"), list) and len(ad["admins"]) >= 1 and len(ad.get("tgr") or []) == 7 and isinstance(ad.get("bot"), dict) and an == 401 and pa_ == 200 and isinstance(pp.get("rows"), list) and pp.get("total", 0) >= 1 and pn == 401 \
        and all(isinstance(x.get("queue"), dict) for x in gs[:3])
    ok = ok and live; print("LX admins=%s/%d people=%s/%s without=%s/%s list_counts=%s" % (aa, len(ad.get("admins") or []), pa_, pp.get("total"), an, pn, "OK" if all(isinstance(x.get("queue"), dict) for x in gs[:3]) else "FAIL"))
    ok = ok and b == 200 and keys == "OK" and mb == 200 and isinstance(d.get("rows"), list) and isinstance(d.get("top"), list) and ma == 200 and mn == 401 and (not d.get("rows") or (mc == 200 and lv == "OK")) and st == 200 and qn == 200
print("LG login=%s me=%s groups=%d page=%s/%s pictures=%s/%s | group=%s fields=%s members=%s rows=%d top=%d admins=%s card=%s/%s stats=%s queue=%s | without=%s/%s forged=%s" % ("OK" if ok else "FAIL", a, len(gs), pg, "new" if new else "old", "OK" if art else "FAIL", pa, b, keys, mb, rows, top, ma, mc, lv, st, qn, n, mn, f))
PYL
)
fi
J=$(newlog); TB=$(grep -c Traceback <<< "$J")
while IFS= read -r l; do say "$l"; done <<< "${LG:-LG login=FAIL (no answer)}"
LOK=0; grep -q "LG login=OK" <<< "$LG" && LOK=1
say "journal: polling=$ok tracebacks=$TB mini37=$MR pictures=$GA games_not_loaded=$GF page=$H1 api_noauth=$H3 picture=$A1 no_picture=$A2"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$MR" = 1 ] && [ "$GA" = 1 ] && [ "$GF" = 0 ] && [ "$H1" -ge 1 ] && [ "$H3" = 401 ] && [ "$A1" = "200/$DRAGON" ] && [ "$A2" = 404 ] && [ "$LOK" = 1 ]; then
  trap - INT TERM
  say "${G}MINI37_LIVE${N} backup=$BK"
  say "${Y}بعدی: مینی‌اپ را کامل ببند و دوباره از چت ربات باز کن${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <(grep -E "Error|Traceback|mini: |mini app|games" <<< "$J" | tail -8 | sed -E "$RED" | cut -c1-160)
  systemctl stop "$SVC"; restore; systemctl start "$SVC"; trap - INT TERM; sleep 10
  good=1; for f in $CODE; do [ "$(sha "$APP/$f")" = "$(sha "$BK/$f")" ] || good=0; done
  [ -e "$BK/wkart-was" ] && good=0; [ "$(cat "$APP/wkart/VERSION" 2>/dev/null)" = "$ART_WAS" ] || good=0
  systemctl is-active --quiet "$SVC" || good=0
  if [ $good = 1 ]; then say "rollback=$(systemctl is-active $SVC) (the version before is back)"; else say "${R}ROLLBACK_FAILED backup=$BK${N}"; fi
  exit 1
fi
