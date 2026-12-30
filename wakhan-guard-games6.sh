#!/usr/bin/env bash
# WAKHAN Guard — games 6 (with the page of the mini app, rev 40, without a second back button): the repaired card game (fiskot) and ludo for the mini app of today (rev 34 and later). Only the files of the games are exchanged:
# wludo wludot wmafia wfisk wchess wparty wparty_data wquiz wword (.py), wkludo/ and wkgames/. The bot and the data of the games
# (running tables, coins, results) stay as they are.
# Order: checks -> download (commit and sha256 fixed) -> in a copy invented people play a round of both games -> backup -> the folders are changed over ->
# start -> all six games must report their new version and give out their pages -> otherwise everything of before comes back by itself.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=b87757b64d5b0339aeb4829ecc3160b98dcc3f83
ARCH=21cb7ea4139f1da285347a536356fa5da45b9d92c643dcbe04ea07f479bf7ffb
SUMS=19a57837b66b763e808d96301ec85fbdbaecbdd0c71f08b3b03229a0a734cfac      # list of all files of the games, inside the archive
VLUDO=lb2aabd796; VMAFIA=m671a2a015; VFISK=fa0600dd21; VCHESS=ce9a2d1840; VQUIZ=q954890990; VWORD=w6cce2b467; VUI=u37e05b0ee
GAMES="wludo.py wludot.py wmafia.py wfisk.py wchess.py wparty.py wparty_data.py wquiz.py wword.py wkludo wkgames mini.html"
PAGES="5a4f8da1b9f30e6fa3d6093096a5ebb93981289ac3cb9380aee1cede1fbef917 f7677e5ac1af4d1650d0a7491ff626b405b6fbdfb7238cbd7ee0eb4cc2e7e717"      # the page that may be there: rev 40, or the new one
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
for f in bot.py web.py wmini.py mini.html data/wakhan.db; do [ -f "$APP/$f" ] || { say "${R}FAIL $f is not there; nothing changed${N}"; exit 1; }; done
REV=$(sed -n 's/^MINI_REV = \([0-9]*\)$/\1/p' "$APP/wmini.py"); [ "${REV:-0}" = 40 ] || { say "${R}FAIL mini app rev ${REV:-?} is not 40; nothing changed${N}"; exit 1; }
c=$(sha "$APP/mini.html"); [[ " $PAGES " == *" $c "* ]] || { say "${R}FAIL mini.html is not the expected version (sha ${c:0:12}); nothing changed${N}"; exit 1; }
for d in $GAMES; do [ ! -L "$APP/$d" ] || { say "${R}FAIL $d is a link; nothing changed${N}"; exit 1; }; done
OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
games_ok(){ [ "$(sha "$1/wkgames/SUMS")" = "$SUMS" ] && (cd "$1" && sha256sum -c --quiet wkgames/SUMS) >/dev/null 2>&1; }
vers(){ local k; for k in ludo fisk mafia chess quiz word; do printf '%s=%s ' "$k" "$(cat "$APP/wkgames/$k/VERSION" 2>/dev/null || echo -)"; done; }
say "host=$(hostname) bot=$(systemctl is-active $SVC) mini=$REV ram_free_mb=$(free -m | awk '/Mem:/{print $7}')"
say "games before: $(vers)"
if games_ok "$APP"; then
  systemctl restart "$SVC"; sleep 25
  if systemctl is-active --quiet "$SVC"; then say "${G}GAMES6_LIVE already installed${N} (restarted)"; exit 0; fi
  say "${R}FAIL the files are in place but the bot is not running — look at: journalctl -u $SVC -n 30${N}"; exit 1
fi
systemctl is-active --quiet "$SVC" || { say "${R}FAIL the bot is not running; nothing changed${N}"; exit 1; }
[ "$(df -Pm "$APP" | awk 'NR==2{print $4}')" -gt 300 ] || { say "${R}FAIL less than 300 MB free on the disk; nothing changed${N}"; exit 1; }

WORK=/var/tmp/wk-games6
rm -rf /var/tmp/wk-games6; mkdir -p "$WORK/games" "$WORK/stage/data" || { say "FAIL work folder"; exit 1; }
curl --proto '=https' --tlsv1.2 -fsSL --max-time 240 -o "$WORK/games.tgz" "$RAW/$CODE_COMMIT/guardap/wkgames-r38.tgz" && [ "$(sha "$WORK/games.tgz")" = "$ARCH" ] || { say "${R}FAIL download/sha of the games; nothing changed${N}"; exit 1; }
tar -xzf "$WORK/games.tgz" -C "$WORK/games" --no-same-owner && [ -z "$(find "$WORK/games" ! -type f ! -type d -print -quit)" ] && [ "$(ls -A "$WORK/games" | LC_ALL=C sort | tr '\n' ' ')" = "mini.html wchess.py wfisk.py wkgames wkludo wludo.py wludot.py wmafia.py wparty.py wparty_data.py wquiz.py wword.py " ] && games_ok "$WORK/games" || { say "${R}FAIL the archive is not complete; nothing changed${N}"; exit 1; }
cp -a "$APP"/*.py "$APP/mini.html" "$WORK/stage/" && for f in index.html games.js; do [ ! -f "$APP/$f" ] || cp -a "$APP/$f" "$WORK/stage/"; done && for d in $GAMES; do cp -a "$WORK/games/$d" "$WORK/stage/" || exit 1; done || { say "FAIL staging copy; nothing changed"; exit 1; }
cat > "$WORK/table.py" <<'PYT'

def table():
    """a little mafia table with invented people, asked for step by step (person, path, body) -> (status, answer): one opens the room, four come in by its code
    and sit down, the game starts, everybody looks at the own card; then all leave and the room has to be gone. The result: "" or what went wrong"""
    who, bad, seat = range(5), "", lambda a: (a.get("v") or {}).get("me")
    st, a = yield 0, "new", {}
    code = (a.get("v") or {}).get("code")
    if not code:
        return "new %s %s" % (st, a.get("err"))
    for k in who[1:]:
        st, a = yield k, "join", {"code": code}
        if a.get("ok") and seat(a) != k:
            st, a = yield k, "act", {"code": code, "a": {"do": "seat", "t": k}}
        if not a.get("ok") or seat(a) != k:
            bad = bad or "seat %d: %s %s" % (k, st, a.get("err"))
    if not bad:
        st, a = yield 0, "act", {"code": code, "a": {"do": "start"}}
        bad = "" if a.get("ok") else "start: %s %s" % (st, a.get("err"))
    for k in who if not bad else ():
        st, a = yield k, "state?code=%s&v=0" % code, None
        v = a.get("v") or {}; role = (v.get("mine") or {}).get("role")
        if v.get("phase") in (None, "lobby") or bool(role) != (v.get("me") is not None):
            bad = bad or "view of %d: %s %s %s role=%s" % (k, st, a.get("err"), v.get("phase"), bool(role))
    for k in who:
        yield k, "act", {"code": code, "a": {"do": "leave"}}
    st, a = yield 0, "join", {"code": code}
    if a.get("err") != "no_room":
        yield 0, "act", {"code": code, "a": {"do": "leave"}}
        bad = bad or "the room stays (%s %s)" % (st, a.get("err"))
    return bad
def table_fisk():
    """the card game: one opens, a second one comes in by the code, two robots. Both turn over their three cards the best hand names the
    trump, 5-4-4 cards are dealt, and one of the two plays a card out of 13. Yields (who, path, body)"""
    import time
    bad, done, seen = "", set(), set()
    st, a = yield 0, "new", {}
    code = (a.get("v") or {}).get("code")
    if not code:
        return "new %s %s" % (st, a.get("err"))
    st, a = yield 1, "join", {"code": code}
    for k in (0, 1):
        st, a = yield k, "act", {"code": code, "a": {"do": "seat", "t": k}}
        if not a.get("ok"):
            bad = bad or "seat %d: %s %s" % (k, st, a.get("err"))
    if not bad:
        st, a = yield 0, "act", {"code": code, "a": {"do": "start"}}
        bad = "" if a.get("ok") else "start: %s %s" % (st, a.get("err"))
    end, ver = time.time() + 75, 0
    while not bad and "play" not in done and time.time() < end:
        for k in (0, 1):
            st, a = yield k, "state?code=%s&v=%s&w=2" % (code, 0 if k else ver), None
            v = a.get("v") or {}
            ver = ver if k else v.get("ver", ver)
            seen.add(v.get("phase"))
            c = next((c for c in (v.get("mine") or {}).get("can", ()) if c["do"] in ("turn", "pick", "play")), None)
            if c and (c["do"] == "turn" or c["do"] not in done):
                if c["do"] == "play" and len(v["mine"].get("hand") or ()) != 13:
                    bad = bad or "%d cards" % len(v["mine"].get("hand") or ())
                st, a = yield k, "act", {"code": code, "a": {"do": c["do"], "t": c["t"][0]}}
                if a.get("ok"):
                    done.add(c["do"])
                else:
                    bad = bad or "%s: %s %s" % (c["do"], st, a.get("err"))
    if not bad and not {"turn", "play"} <= done:
        bad = "nobody could play %s %s" % (sorted(done), sorted(map(str, seen)))
    for k in (0, 1):
        yield k, "act", {"code": code, "a": {"do": "leave"}}
    st, a = yield 0, "join", {"code": code}
    if a.get("err") != "no_room":
        yield 0, "act", {"code": code, "a": {"do": "leave"}}
        bad = bad or "the room stays (%s %s)" % (st, a.get("err"))
    return bad
def table_chess():
    """the same for chess: one opens, a second one comes in by the code; both play one move, a move against the rules is refused, one resigns"""
    bad = ""
    st, a = yield 0, "new", {}
    code = (a.get("v") or {}).get("code")
    if not code:
        return "new %s %s" % (st, a.get("err"))
    st, a = yield 1, "join", {"code": code}
    for k, do in ((0, {"do": "seat", "t": 0}), (1, {"do": "seat", "t": 1}), (0, {"do": "start"}), (0, {"do": "move", "t": "e2e5"}), (0, {"do": "move", "t": "e2e4", "n": 0}), (0, {"do": "move", "t": "d2d4"}),
                  (1, {"do": "move", "t": "e7e5", "n": 1}), (1, {"do": "resign"})):
        st, a = yield k, "act", {"code": code, "a": do}
        if bool(a.get("ok")) == (do.get("t") in ("e2e5", "d2d4")):
            bad = bad or "%s %s: %s %s" % (do["do"], do.get("t", ""), st, a.get("err"))
    v = a.get("v") or {}
    if not bad and (v.get("phase"), v.get("win"), v.get("ply")) != ("over", 0, 2):
        bad = "end %s %s %s" % (v.get("phase"), v.get("win"), v.get("ply"))
    for k in (0, 1):
        yield k, "act", {"code": code, "a": {"do": "leave"}}
    st, a = yield 0, "join", {"code": code}
    if a.get("err") != "no_room":
        yield 0, "act", {"code": code, "a": {"do": "leave"}}
        bad = bad or "the room stays (%s %s)" % (st, a.get("err"))
    return bad
def _party(kind, opts, play):
    """the same for the quiz and the word game: one opens, a second one comes in by the code, both sit down, the game starts by itself after the count"""
    bad = ""
    st, a = yield 0, "new", {"opts": opts}
    code = (a.get("v") or {}).get("code")
    if not code:
        return "new %s %s" % (st, a.get("err"))
    st, a = yield 1, "join", {"code": code}
    for k, do in ((0, {"do": "seat", "t": 0}), (1, {"do": "seat", "t": 1}), (0, {"do": "start"})):
        st, a = yield k, "act", {"code": code, "a": do}
        if not a.get("ok"):
            bad = bad or "%s: %s %s" % (do["do"], st, a.get("err"))
    v = a.get("v") or {}
    for n in range(6 if not bad else 0):
        if (v.get("g") or {}).get("stage") != "ready":
            break
        st, a = yield 0, "state?code=%s&v=%s&w=5" % (code, v.get("ver", 0)), None
        v = a.get("v") or v
    if not bad:
        bad = yield from play(code, v)
    for k in (0, 1):
        yield k, "act", {"code": code, "a": {"do": "leave"}}
    st, a = yield 0, "join", {"code": code}
    if a.get("err") != "no_room":
        yield 0, "act", {"code": code, "a": {"do": "leave"}}
        bad = bad or "the room stays (%s %s)" % (st, a.get("err"))
    return bad
def table_quiz():
    def play(code, v):
        g = v.get("g") or {}
        if g.get("stage") != "ask" or len((g.get("q") or {}).get("o") or ()) != 4 or "right" in g or "pick" in g:
            return "no question (%s)" % g.get("stage")
        st, a = yield 0, "act", {"code": code, "a": {"do": "ans", "t": 0, "q": 0}}
        if not a.get("ok") or "right" in ((a.get("v") or {}).get("g") or {}):
            return "answer: %s %s" % (st, a.get("err"))
        st, a = yield 0, "act", {"code": code, "a": {"do": "ans", "t": 1, "q": 0}}
        if a.get("ok"):
            return "two answers"
        st, a = yield 1, "act", {"code": code, "a": {"do": "ans", "t": 1, "q": 0}}
        g = (a.get("v") or {}).get("g") or {}
        if not a.get("ok") or g.get("stage") != "show" or g.get("right") not in (0, 1, 2, 3):
            return "no result: %s %s %s" % (st, a.get("err"), g.get("stage"))
        if [x > 0 for x in g["score"][:2]] != [g["right"] == 0, g["right"] == 1] or g.get("pick", [])[:2] != [0, 1]:
            return "points %s for %s" % (g["score"][:2], g["right"])
        return ""
    return (yield from _party("quiz", {"n": 5, "secs": 10}, play))
def table_word():
    def play(code, v):
        g = v.get("g") or {}
        if g.get("stage") != "go" or g.get("lang") != "en" or "word" in g:
            return "no start (%s)" % g.get("stage")
        st, a = yield 0, "act", {"code": code, "a": {"do": "guess", "w": "ab"}}
        if a.get("ok"):
            return "a short word counts"
        st, a = yield 0, "act", {"code": code, "a": {"do": "guess", "w": "qqqqq", "n": 0}}
        v = a.get("v") or {}
        rows = (v.get("my") or {}).get("rows") or []
        if not a.get("ok") or len(rows) != 1 or rows[0][0] != "QQQQQ" or len(rows[0][1]) != 5 or set(rows[0][1]) - set("gyx") or "word" in (v.get("g") or {}):
            return "try: %s %s %s" % (st, a.get("err"), rows)
        st, a = yield 1, "state?code=%s&v=0" % code, None
        v = a.get("v") or {}
        if ((v.get("g") or {}).get("grid") or [[]])[0] != [rows[0][1]] or "QQQQQ" in str(v):
            return "the other one sees %s" % str((v.get("g") or {}).get("grid"))[:40]
        return ""
    return (yield from _party("word", {"lang": "en", "mins": 2}, play))
def table_ludo():
    """the table of the ludo: one opens it, a second one comes in by the code, both sit on a colour, the host starts. The match that appears is the app's own, of exactly these
    two with their colours; both phones take their places over, a roll is accepted; then both leave and the table is gone. Yields (who, path, body, "ld" table or "lg" match)"""
    bad = ""
    st, a = yield 0, "new", {}, "ld"
    code = (a.get("v") or {}).get("code")
    if not code:
        return "new %s %s" % (st, a.get("err"))
    st, a = yield 1, "join", {"code": code}, "ld"
    for k, do in ((0, {"do": "seat", "t": 1}), (1, {"do": "seat", "t": 2}), (1, {"do": "start"}), (0, {"do": "start"})):
        st, a = yield k, "act", {"code": code, "a": do}, "ld"
        if bool(a.get("ok")) != (do != {"do": "start"} or k == 0):
            bad = bad or "%s %d: %s %s" % (do["do"], k, st, a.get("err"))
    v = a.get("v") or {}
    mid = (v.get("my") or {}).get("mid")
    if not bad and not (isinstance(mid, str) and len(mid) == 32 and (v.get("g") or {}).get("sat") == [1, 2]):
        bad = "no match (%s)" % str(v.get("g"))[:40]
    inst, n, own = [os.urandom(16).hex() for k in (0, 1)], 0, os.urandom(12).hex()      # new numbers every time: the match service remembers used ones for days
    for k in (0, 1) if not bad else ():
        n += 1
        st, a = yield k, "%s/action" % mid, {"instance": inst[k], "action_id": own + "%08x" % n, "action": {"type": "resume"}}, "lg"
        if not a.get("ok"):
            bad = bad or "place %d: %s %s" % (k, st, a.get("err") or a.get("error"))
    for i in range(6 if not bad else 0):                                # the table says when the match runs
        if (v.get("g") or {}).get("stage") != "ready":
            break
        st, a = yield 0, "state?code=%s&v=%s&w=5" % (code, v.get("ver", 0)), None, "ld"
        v = a.get("v") or v
    if not bad and (v.get("g") or {}).get("stage") != "go":
        bad = "the match does not begin (%s)" % (v.get("g") or {}).get("stage")
    done = False
    for i in range(12 if not bad else 0):
        for k in (0, 1):
            st, a = yield k, "%s?instance=%s" % (mid, inst[k]), None, "lg"
            s = a.get("state") or {}
            if a.get("status") != "active" or s.get("colors") != [1, 2]:
                bad = bad or "match: %s %s %s" % (st, a.get("status") or a.get("err"), s.get("colors"))
            elif s.get("turn") == a.get("seat") and s.get("phase") == "roll":
                n += 1
                st, r = yield k, "%s/action" % mid, {"instance": inst[k], "action_id": own + "%08x" % n, "expected_version": a["version"], "action": {"type": "roll"}}, "lg"
                done = done or bool(r.get("ok"))
        if bad or done:
            break
        st, a = yield 0, "state?code=%s&v=%s&w=2" % (code, v.get("ver", 0)), None, "ld"
        v = a.get("v") or v
    if not bad and not done:
        bad = "nobody could roll"
    st, a = yield 1, "act", {"code": code, "a": {"do": "leave"}}, "ld"
    st, a = yield 0, "state?code=%s&v=0" % code, None, "ld"
    g = (a.get("v") or {}).get("g") or {}
    if not bad and ((a.get("v") or {}).get("phase") != "over" or g.get("win") != [1]):
        bad = "the one who stays does not win (%s %s)" % ((a.get("v") or {}).get("phase"), g.get("win"))
    yield 0, "act", {"code": code, "a": {"do": "leave"}}, "ld"
    st, a = yield 0, "join", {"code": code}, "ld"
    if a.get("err") != "no_room":
        yield 0, "act", {"code": code, "a": {"do": "leave"}}, "ld"
        bad = bad or "the room stays (%s %s)" % (st, a.get("err"))
    return bad
PYT
chown -R "$OWN" "$WORK"
PF=$(cd "$WORK/stage" && sudo -u "$U" timeout 400 "$PY" - "$VLUDO" "$VFISK" <<'PYF' 2>&1 | tee "$WORK/pf.log" | grep -E '^PF'
import py_compile, sys, os, types, logging, asyncio
for f in ("wludo.py", "wludot.py", "wmafia.py", "wfisk.py", "wchess.py", "wparty.py", "wparty_data.py", "wquiz.py", "wword.py", "wmini.py"):
    py_compile.compile(f, doraise=True)
print("PF compile=OK")
sys.path.insert(0, ".")
import wmini
from aiohttp import web
_in = ()      # the buttons in the group are not touched here
fakeB = types.SimpleNamespace(log=logging.getLogger("pf"), OWNER=1, WEBAPP_URL="https://sub.kabulcafe.uk/wk/", TOKEN="123456:TESTtokenTESTtokenTESTtokenTESTtoken")
app = web.Application()
wmini.install(app, {"check_init": lambda raw: {"id": 20 + int(raw[1]), "first_name": raw} if raw in ("m0", "m1", "m2", "m3", "m4") else None, "B": fakeB, "__file__": "web.py"})
v = wmini.GAMES_V
print("PF versions=" + ("OK" if v.get("ludo") == sys.argv[1] and v.get("fisk") == sys.argv[2] and {"mafia", "chess", "quiz", "word", "ui"} <= set(v) else "FAIL %s" % v))
exec(open("../table.py", encoding="utf-8").read())
def ludo():
    import json, wludo, wludot, wgames, web as wk
    if wludot.LINK is not wludo.G: return "the table is not joined to the game"
    if not wludo.HERE == os.path.abspath("."): return "folder"
    if "group" in _in:
        wgames.APP["ME"] = {"username": "x"}
        if wgames.ludo_url(-1005) != "https://t.me/x?startapp=ludog_m1005": return "group button"
    from aiohttp.test_utils import TestServer, TestClient
    async def go():
        small = web.Application(); small.router.add_get("/wk/gs/{k:[a-z]+}/{v}/{p:.+}", wmini.game_file); wludo.G.routes(small); wludot.install(small, dict(wmini.W, J=wk.J, ice_servers=wk.ice_servers, v_member=wk.v_member), os.path.abspath("data/try6.json"), link=wludo.G); c = TestClient(TestServer(small, host="127.0.0.1")); await c.start_server()
        try:
            for p, n in (("/wk/gs/ludo/v/index.html", 500), ("/wk/gs/ludo/v/app.js", 20000), ("/wk/gs/ludo/v/a/table.webp", 10000), ("/wk/gs/ludo/v/games-ui/index.html", 500), ("/wk/gs/ludo/v/host.js", 9000), ("/wk/gs/ui/v/logo_ludo.webp", 3000)):
                r = await c.get(p); b = await r.read()
                if r.status != 200 or len(b) < n: return "file %s %s/%d" % (p, r.status, len(b))
            for p in ("/wk/gs/ludo/v/..%2f..%2f..%2f.env", "/wk/gs/ludo/v/%2e%2e/%2e%2e/%2e%2e/bot.py"):
                if (await c.get(p)).status != 404: return "folder guard"
            if (await c.get("/wk/api/s/lg/home")).status != 401 or (await c.get("/wk/api/s/ld/rooms")).status != 401: return "without login"
            if b"table:tableMode" not in await (await c.get("/wk/gs/ludo/v/host.js")).read() or b"tsend('over')" not in await (await c.get("/wk/gs/ludo/v/games-ui/app.js")).read(): return "the app's page does not know the table"
            t = table_ludo(); q = next(t)
            while True:
                r = await c.request("GET" if q[2] is None else "POST", "/wk/api/s/%s/%s" % (q[3], q[1]), json=q[2], headers={"X-Init-Data": "m%d" % q[0]})
                try: q = t.send((r.status, await r.json()))
                except StopIteration as e: return e.value
        finally: await c.close()
    return asyncio.run(asyncio.wait_for(go(), 90))
def fisk():
    import wfisk, wgames, web as wk
    if "fisk" in _in:
        wgames.APP["ME"] = {"username": "x"}
        if wgames.fisk_url(-1005) != "https://t.me/x?startapp=fiskg_m1005" or not wgames.FISK_RX.match("بازی فیسکوت"): return "group button"
    from aiohttp.test_utils import TestServer, TestClient
    async def go():
        small = web.Application(); small.router.add_get("/wk/gs/{k:[a-z]+}/{v}/{p:.+}", wmini.game_file); wfisk.install(small, dict(wmini.W, J=wk.J, ice_servers=wk.ice_servers, v_member=wk.v_member), os.path.abspath("data/try2.json")); c = TestClient(TestServer(small, host="127.0.0.1")); await c.start_server()
        try:
            fs = [l.split(None, 1)[1].strip()[13:] for l in open("wkgames/SUMS", encoding="utf-8") if "  wkgames/fisk/" in l]
            if "index.html" not in fs: return "no page"
            for f in fs:
                r = await c.get("/wk/gs/fisk/v/" + f); b = await r.read()
                if (r.status, len(b)) != ((404, len(b)) if f == "VERSION" else (200, os.path.getsize("wkgames/fisk/" + f))): return "file %s %s/%d" % (f, r.status, len(b))
            for p in ("..%2f..%2f..%2f.env", "%2e%2e/%2e%2e/%2e%2e/bot.py", "..%2f..%2fmini.html"):
                if (await c.get("/wk/gs/fisk/v/" + p)).status != 404: return "folder guard"
            if (await c.get("/wk/api/s/fk/rooms")).status != 401: return "without login"
            t = table_fisk(); q = next(t)
            while True:
                r = await c.request("GET" if q[2] is None else "POST", "/wk/api/s/fk/" + q[1], json=q[2], headers={"X-Init-Data": "m%d" % q[0]})
                try: q = t.send((r.status, await r.json()))
                except StopIteration as e: return e.value
        finally: await c.close()
    return asyncio.run(asyncio.wait_for(go(), 110))
def one(n, f):
    try: r = f()
    except Exception as e: r = "%s %s" % (type(e).__name__, str(e)[:90])
    print("PF %s=%s" % (n, "OK" if not r else "FAIL " + r), flush=True)
from wkludo import ludo as L
one("pawns", lambda: "" if callable(getattr(L, "company", None)) else "own pawns together")
one("ludo", ludo)
one("cards", lambda: "" if len(os.listdir("wkgames/fisk/a/f")) == 52 else "card faces")
one("fisk", fisk)
sys.stdout.flush(); os._exit(0)
PYF
)
PF=$(sed -E "$RED" <<< "$PF")
for k in compile versions pawns ludo cards fisk; do
  grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL ($k) — nothing changed${N}"; while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <({ grep -E "^PF $k=" <<< "$PF"; grep -v '^PF' "$WORK/pf.log" | tail -4; } | sed -E "$RED" | cut -c1-200); exit 1; }
done
say "preflight: OK (a round of ludo and one of fiskot were played by invented people)"

# ---- backup, then the change-over; from here on every failure and every interrupt puts the games of before back
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-games6-$TS"
mkdir -p "$BK/was" "$BK/taken-out" "$BK/data" || { say "${R}FAIL backup folder; nothing changed${N}"; exit 1; }
for f in wkludo.db wkludo.db-wal wkludo.db-shm wmafia.json wfisk.json wchess.json wquiz.json wword.json wludot.json; do [ ! -e "$APP/data/$f" ] || cp -a "$APP/data/$f" "$BK/data/" || { say "${R}FAIL backup of $f; nothing changed${N}"; exit 1; }; done
NG="$APP/.games6.new"; [ ! -e "$NG" ] || mv "$NG" "$BK/left-over"
mkdir "$NG" && for d in $GAMES; do cp -a "$WORK/games/$d" "$NG/" || { say "${R}FAIL copy; nothing changed${N}"; exit 1; }; done && chown -R "$OWN" "$NG" && games_ok "$NG" || { say "${R}FAIL copy; nothing changed${N}"; exit 1; }
GIN=""
restore(){ trap '' INT TERM; for d in $GIN; do [ ! -e "$APP/$d" ] || mv "$APP/$d" "$BK/taken-out/$d"; [ ! -e "$BK/was/$d" ] || mv "$BK/was/$d" "$APP/$d"; done; GIN=""; [ ! -e "$NG" ] || mv "$NG" "$BK/not-used"; return 0; }
before=$( (cd "$APP" && for d in $GAMES; do [ ! -e "$d" ] || find "$d" -type f ! -path '*/__pycache__/*' -print0; done | LC_ALL=C sort -z | xargs -0 sha256sum) | sha256sum)
trap 'restore; systemctl restart "$SVC"; say "${R}INTERRUPTED -> rollback${N} backup=$BK"; exit 1' INT TERM
systemctl stop "$SVC"; sleep 2
trap '' INT TERM      # the few moves are not interrupted: a folder is either still the old one or noted as new
inst_ok=1
for d in $GAMES; do GIN="$GIN $d"; if [ -e "$APP/$d" ]; then mv "$APP/$d" "$BK/was/$d" || { inst_ok=0; break; }; fi; mv "$NG/$d" "$APP/$d" || { inst_ok=0; break; }; done
rmdir "$NG" 2>/dev/null
trap 'restore; systemctl restart "$SVC"; say "${R}INTERRUPTED -> rollback${N} backup=$BK"; exit 1' INT TERM
[ $inst_ok = 1 ] && games_ok "$APP" || { restore; systemctl start "$SVC"; trap - INT TERM; say "${R}FAIL install; the games of before are back${N}"; exit 1; }
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
systemctl start "$SVC"
newlog(){ journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null; }
ok=0
for i in $(seq 1 60); do sleep 2; J=$(newlog); grep -q "Run polling for bot" <<< "$J" && ok=1 && break; systemctl is-active --quiet "$SVC" || break; done
for i in $(seq 1 60); do J=$(newlog); grep -qE "hyper vision ready|hyper vision unavailable" <<< "$J" && break; sleep 2; done
sleep 6; J=$(newlog)
TB=$(grep -c Traceback <<< "$J"); GF=$(grep -c "wmini: games:\|games: \(ludo\|fisk\|mafia\|chess\|quiz\|word\) " <<< "$J")
GR=$(grep "games ready: " <<< "$J" | tail -1)" "; GK=0; [[ "$GR" == *"fisk=$VFISK "* && "$GR" == *"ludo=$VLUDO "* && "$GR" == *"mafia=$VMAFIA "* && "$GR" == *"chess=$VCHESS "* && "$GR" == *"quiz=$VQUIZ "* && "$GR" == *"word=$VWORD "* ]] && GK=1
code(){ curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT$1" 2>/dev/null || echo 000; }
P1=$(code "/wk/gs/fisk/$VFISK/index.html"); P2=$(code "/wk/gs/ludo/$VLUDO/index.html"); A1=$(code /wk/api/s/fk/rooms); A2=$(code /wk/api/s/ld/rooms); H1=$(code /wk/s)
say "journal: polling=$ok tracebacks=$TB games=$GK game_faults=$GF | page=$H1 fisk=$P1 ludo=$P2 without_login=$A1/$A2"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ $GK = 1 ] && [ "$GF" = 0 ] && [ "$H1" = 200 ] && [ "$P1" = 200 ] && [ "$P2" = 200 ] && [ "$A1" = 401 ] && [ "$A2" = 401 ]; then
  trap - INT TERM
  say "games now: $(vers)"
  say "${G}GAMES6_LIVE${N} backup=$BK"
  say "${Y}بعدی: مینی‌اپ را ببند و باز کن؛ در هر بازی فقط دکمهٔ برگشت تلگرام می‌ماند${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do [ -n "$l" ] && say "  $l"; done < <(grep -E "Error|Traceback|games" <<< "$J" | tail -8 | sed -E "$RED" | cut -c1-180)
  systemctl stop "$SVC"; restore; systemctl start "$SVC"; trap - INT TERM; sleep 10
  now=$( (cd "$APP" && for d in $GAMES; do [ ! -e "$d" ] || find "$d" -type f ! -path '*/__pycache__/*' -print0; done | LC_ALL=C sort -z | xargs -0 sha256sum) | sha256sum)
  if [ "$now" = "$before" ] && systemctl is-active --quiet "$SVC"; then say "rollback=active (the games of before are back)"; else say "${R}ROLLBACK_FAILED backup=$BK${N}"; fi
  exit 1
fi
