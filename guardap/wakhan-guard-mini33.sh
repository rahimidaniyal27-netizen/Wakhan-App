#!/usr/bin/env bash
# WAKHAN Guard — mini app rev 33, on top of rev 32: two games. Card game (wfisk.py, wkgames/fisk/): the cards of a real deck; before the first round everybody
# turns over three cards and the best hand names the trump; cards are dealt 5-4-4; the trump may be taken by chance from the next cards; the own hand is one
# overlapped row; seat and table are kept for ten minutes while people wait. Ludo (wludot.py, wkludo/ludo.py, wkgames/ludo/): of pawns on one square each can be
# tapped, own pawns may stand together everywhere and two or more are safe there; a new waiting page. In all six game pages one line of css: the sheet with the
# list of watchers was 50px high and showed nothing. wmini.py: the revision number only; mini.html, wmini_tr.py, wgames.py, games.js stay as they are.
# Everything is tried in a staging copy first (invented people play there); all files are saved before anything changes; automatic rollback on a failure or an
# interrupt; afterwards a real signed login over the public address must work and invented people must get a table of each game (logins built on this server from
# the bot's own key, which is never printed; nothing is written into any chat; the tables are taken away again). The games keep their own data files.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
PORT=10003
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=f1b19c3ac6cc0a82559f824ab6cac35ead5dfcfb
declare -A NEW=([wmini.py]=96c57826991c197708aa8884f049da45e95f8bc6a33f9a7942e1ba0d531765af [mini.html]=fd6984f079f9dbf0c98d72294966d8a4d5b34add6d46e892bbe10ddc3fccefa8 [wmini_tr.py]=a546c1e4e6557a71ff563b85447b5be978f9f908149a9a2a3ec87eceedd1e6fc [patch_fix7.py]=87b0ec11fd94be1e37ca46fba7ae7f61397c98ebce4d79f42b058807de973088 [wkgames-r33.tgz]=d450a64e5649e9a403b6b7fc16d03742d857766c1567302e55da94c2f645f5c6)
declare -A OLD=([wmini.py]=7fa08d8f1caca866549156984fd0ef19b171aa1ef32216fb258898fdbc4ef754 [mini.html]=fd6984f079f9dbf0c98d72294966d8a4d5b34add6d46e892bbe10ddc3fccefa8 [wmini_tr.py]=a546c1e4e6557a71ff563b85447b5be978f9f908149a9a2a3ec87eceedd1e6fc)      # rev 32
SUMS=e59d4354a0c7326134e6c050feabc76773f24dc490fc6624d6a4601344fa22dc      # list of all files of the games, inside the archive
VLUDO=la7bb79098; VMAFIA=m6ed48cae3; VFISK=fdf7c54e97; VCHESS=cd8a6c7feb; VQUIZ=q69c223c36; VWORD=wc28c0132e; VUI=u37e05b0ee
CODE="wmini.py mini.html wmini_tr.py"
PATCHED="web.py bot.py wmedia_review.py wexceptions.py wgames.py games.js wmenu.py"
GAMES="wludo.py wludot.py wmafia.py wfisk.py wchess.py wparty.py wparty_data.py wquiz.py wword.py wkludo wkgames"      # they stand beside the bot, only wmini.py calls them
ORDER="$PATCHED wmini_tr.py mini.html wmini.py"      # wmini.py last: it needs the new web.py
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
[ -f "$APP/wmini.py" ] && [ -f "$APP/wfisk.py" ] && [ -f "$APP/wchess.py" ] && [ -f "$APP/wquiz.py" ] && [ -f "$APP/wword.py" ] && [ -f "$APP/wludot.py" ] && [ -f "$APP/wpanel.py" ] && [ -f "$APP/mini.html" ] && grep -q WK_TABCHI_V2 "$APP/bot.py" && grep -q WK_COVER_V1 "$APP/bot.py" && grep -q WK_STARS_V1 "$APP/index.html" && grep -q WK_PC_V2 "$APP/index.html" || { say "${R}FAIL mini 32 is not installed — run mini32 first${N}"; exit 1; }
done_all=1; for f in $CODE; do [ "$(sha "$APP/$f")" = "${NEW[$f]}" ] || done_all=0; done; for f in pc_full pc_sweep _pc_rmfile; do grep -q "^def $f(" "$APP/web.py" || done_all=0; done
games_ok(){ [ "$(sha "$1/wkgames/SUMS")" = "$SUMS" ] && (cd "$1" && sha256sum -c --quiet wkgames/SUMS) >/dev/null 2>&1; }
games_ok "$APP" || done_all=0
if [ $done_all = 1 ]; then
  if systemctl is-active --quiet "$SVC"; then say "${G}MINI33_LIVE already installed${N}"; exit 0; fi
  say "${R}FAIL files are in place but the service is not active — check: journalctl -u $SVC -n 30${N}"; exit 1
fi
for f in $CODE; do c=$(sha "$APP/$f"); [ "$c" = "${OLD[$f]}" ] || [ "$c" = "${NEW[$f]}" ] || { say "${R}FAIL $f on the server is not the expected (mini 32) version (sha ${c:0:12}); nothing changed${N}"; exit 1; }; done
for f in $PATCHED; do [ -f "$APP/$f" ] && [ ! -L "$APP/$f" ] || { say "${R}FAIL $f is missing on the server; nothing changed${N}"; exit 1; }; done
WKT=$(mktemp -d /tmp/wkg33.XXXXXX) && [ -d "$WKT" ] || { say "FAIL temp folder"; exit 1; }
clean(){ case "$WKT" in /tmp/wkg33.??????) rm -rf -- "$WKT";; esac; }
trap 'clean; finish' EXIT
for f in "${!NEW[@]}"; do curl --proto '=https' --tlsv1.2 -fsSL --max-time 180 -o "$WKT/$f" "$RAW/$CODE_COMMIT/guardap/$f" && [ "$(sha "$WKT/$f")" = "${NEW[$f]}" ] || { say "FAIL download/sha $f"; exit 1; }; done
mkdir "$WKT/games" && tar -xzf "$WKT/wkgames-r33.tgz" -C "$WKT/games" --no-same-owner && [ -z "$(find "$WKT/games" ! -type f ! -type d -print -quit)" ] && [ "$(ls -A "$WKT/games" | sort | tr '\n' ' ')" = "wchess.py wfisk.py wkgames wkludo wludo.py wludot.py wmafia.py wparty.py wparty_data.py wquiz.py wword.py " ] && games_ok "$WKT/games" || { say "${R}FAIL the games archive is not complete; nothing changed${N}"; exit 1; }
[ "$(df -Pm "$APP" | awk 'NR==2{print $4}')" -gt 200 ] || { say "${R}FAIL less than 200 MB free on the disk; nothing changed${N}"; exit 1; }
for d in $GAMES; do [ ! -L "$APP/$d" ] || { say "${R}FAIL $d is a link; nothing changed${N}"; exit 1; }; done
# ---- preflight in a staging copy (nothing in $APP touched yet)
mkdir -p "$WKT/stage/models" && cp -a "$APP"/*.py "$APP/mini.html" "$APP/index.html" "$APP/games.js" "$WKT/stage/" && for d in $GAMES; do cp -a "$WKT/games/$d" "$WKT/stage/"; done && for f in $CODE; do cp "$WKT/$f" "$WKT/stage/"; done || { say "FAIL staging copy; nothing changed"; exit 1; }
declare -A WAS=(); for f in $PATCHED; do WAS[$f]=$(sha "$WKT/stage/$f"); [ -n "${WAS[$f]}" ] && [ "${WAS[$f]}" = "$(sha "$APP/$f")" ] || { say "FAIL staging copy of $f; nothing changed"; exit 1; }; done
CV=$("$PY" -I "$WKT/patch_fix7.py" "$WKT/stage" 2>&1 | tail -1 | sed -E "$RED"); CV=${CV:0:300}
case "$CV" in "FIX7_OK applied="*) say "fixes: ${CV#FIX7_OK }";; *) say "${R}FAIL the repairs do not fit the files on this server; nothing changed${N}"; say "  $CV"; exit 1;; esac
[ -d "$APP/wkid_fonts" ] && cp -a "$APP/wkid_fonts" "$WKT/stage/" || { say "${R}FAIL font folder is missing; nothing changed${N}"; exit 1; }
for m in siglip2v.onnx siglip2so.onnx hv_text.npz hv_text_so400m.npz; do ln -s "$MD/$m" "$WKT/stage/models/$m"; done
cat > "$WKT/table.py" <<'PYT'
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
chown -R "$OWN" "$WKT"
PF=$(cd "$WKT/stage" && sudo -u "$U" env WK_APP="$APP" WK_FIX="$CV" WK_LUDO="$VLUDO" WK_MAFIA="$VMAFIA" WK_FISK="$VFISK" WK_CHESS="$VCHESS" WK_QUIZ="$VQUIZ" WK_WORD="$VWORD" WK_UI="$VUI" timeout 480 "$PY" - <<'PYF' 2>&1 | tee "$WKT/pf.log" | grep -E '^PF'
import py_compile, sys, os, time
for f in ("wmini.py", "wmini_tr.py", "web.py", "wmedia_review.py", "wexceptions.py", "bot.py", "wowner.py", "wmenu.py", "wpanel.py", "wkhyper.py", "wtabchi.py", "wgames.py", "wludo.py", "wludot.py", "wmafia.py", "wfisk.py", "wchess.py", "wparty.py", "wparty_data.py", "wquiz.py", "wword.py"):
    py_compile.compile(f, doraise=True)
print("PF compile=OK")
sys.path.insert(0, ".")
import wmini, wpanel, wkhyper, wtabchi
print("PF rev=" + ("OK" if wmini.MINI_REV == 33 and wpanel.PANEL_REV == 26 and wkhyper.HYPER_REV == 4 and wtabchi.VERSION == "tabchi-v2.1" else "FAIL %s/%s/%s/%s" % (wmini.MINI_REV, wpanel.PANEL_REV, wkhyper.HYPER_REV, wtabchi.VERSION)))
print("PF api=" + ("OK" if all(callable(getattr(wmini, a, None)) for a in ("_session_token", "_session_user", "_why_401", "_user", "menu_for_chat", "_menu_for_chat")) and "menu_for_chat" in open("wpanel.py", encoding="utf-8").read() else "FAIL"))
from aiohttp import web
import types, logging, asyncio
fakeB = types.SimpleNamespace(log=logging.getLogger("pf"), OWNER=1, WEBAPP_URL="https://sub.kabulcafe.uk/wk/", TOKEN="123456:TESTtokenTESTtokenTESTtokenTESTtoken")
app = web.Application()
wmini.install(app, {"check_init": lambda raw: {"id": 7, "first_name": "T"} if raw == "ok" else {"id": 8, "first_name": "U"} if raw == "ok8" else {"id": 20 + int(raw[1]), "first_name": raw} if raw in ("m0", "m1", "m2", "m3", "m4") else None, "B": fakeB, "__file__": "web.py"})
paths = sorted({r.resource.canonical for r in app.router.routes() if r.resource is not None})
from multidict import MultiDict as MD
w = wmini._wants_old
print("PF front=" + ("OK" if app.middlewares[0] is wmini._front and not w(MD()) and not w(MD(p="groups")) and not w(MD(p="staff")) and not w(MD(tgWebAppStartParam="gm100123")) and not w(MD(p="arena")) and not w(MD(p="games")) and w(MD(old="1", p="arena", g="chess")) and not w(MD(tgWebAppStartParam="ludo_" + "a" * 22)) and not w(MD(tgWebAppStartParam="ludog_m1001234567")) and not w(MD(tgWebAppStartParam="ludo_ABC234")) and w(MD(tgWebAppStartParam="ludo_abc234")) and not w(MD(tgWebAppStartParam="mafia_ABC234")) and not w(MD(tgWebAppStartParam="fisk_ABC234")) and not w(MD(tgWebAppStartParam="fiskg_m1001234567")) and w(MD(tgWebAppStartParam="fisk_abc")) and not w(MD(tgWebAppStartParam="chess_ABC234")) and not w(MD(tgWebAppStartParam="chessg_m1001234567")) and not w(MD(tgWebAppStartParam="quiz_ABC234")) and not w(MD(tgWebAppStartParam="quizg_m1001234567")) and not w(MD(tgWebAppStartParam="word_ABC234")) and not w(MD(tgWebAppStartParam="wordg_m1001234567")) and w(MD(tgWebAppStartParam="quizx_ABC234")) and w(MD(tgWebAppStartParam="c12345")) and not w(MD(tgWebAppStartParam="mafiag_m1001234567")) and w(MD(tgWebAppStartParam="mafia_abc")) and not w(MD(p="games", tgWebAppStartParam="mafia_abc")) and not w(MD(p="plan")) and not w(MD(p="me")) and not w(MD(p="pc")) and w(MD(old="1")) and not w(MD(tgWebAppStartParam="p0123456789ab")) and w(MD(tgWebAppStartParam="p0123456789abc")) and w(MD(old="1", call="0123456789ab")) and w(MD(tgWebAppStartParam="clean_m5")) else "FAIL"))
req = ["/wk/s", "/wk/api/s/me", "/wk/api/s/g/{cid}", "/wk/api/s/g/{cid}/set", "/wk/api/s/g/{cid}/queue", "/wk/api/s/help"]
print("PF routes=" + ("OK" if all(p in paths for p in req) else "FAIL"))
tok = wmini._session_token({"id": 7, "first_name": "T"})
class R:
    def __init__(self, init, cookie):
        self.headers = {"X-Init": init}; self.query = {}; self.cookies = {"wk_s": cookie} if cookie else {}; self.path = "/wk/api/s/me"
async def t():
    a = await wmini._user(R("ok", None)); b = await wmini._user(R("stale", tok))
    try:
        await wmini._user(R("stale", tok[:-3] + "xyz")); bad = False
    except web.HTTPUnauthorized:
        bad = True
    try:
        await wmini._user(R("", None)); none = False
    except web.HTTPUnauthorized:
        none = True
    return a["id"] == 7 and b["id"] == 7 and bool(b.get("session")) and bad and none
async def t2():
    tk = await wmini._user(R("wks:" + tok, None))
    try:
        await wmini._user(R("wks:" + tok[:-3] + "xyz", None)); return False
    except web.HTTPUnauthorized:
        return tk["id"] == 7
print("PF saved_login=" + ("OK" if asyncio.run(t2()) else "FAIL"))
import wmini_tr, wi18n
html_ = open(wmini.HTML, encoding="utf-8").read()
print("PF languages=" + ("OK" if all(set(wmini.UI) <= set(wmini_tr.UI[l]) for l in ("ps", "en")) and all(hasattr(wi18n, a) for a in ("_template", "_fill", "_get", "_h", "FA_LETTERS", "PS_LETTERS")) and wmini_tr.label("ضد پورن", "en") == "Anti-porn" else "FAIL"))
print("PF fonts=" + ("OK" if all(open("wkid_fonts/" + f, "rb").read(4) == b"wOF2" for f in ("wk-r1.woff2", "wk-b1.woff2")) else "FAIL"))
wmini._COV[-5] = ("out", 1); wmini._COV[-6] = ("in", 1)
print("PF hidden_groups=" + ("OK" if not wmini.covered(-5) and wmini.covered(-6) and wmini.covered(-7) and "WK_COVER_V1" in open("bot.py", encoding="utf-8").read() and "/wk/gp/{cid}/{uid}/{sig}" in paths and hasattr(wpanel, "_ADMS") else "FAIL"))
import ast
_fn = {n.name for n in ast.parse(open("web.py", encoding="utf-8").read()).body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
print("PF shop=" + ("OK" if {"pricing", "quote", "methods_on", "porn_amount", "order", "receipt", "promo_check", "check_init", "sub_of"} <= _fn and "/wk/api/s/shop" in paths and "/wk/api/s/shop/{act}" in paths and "USD" not in wmini.SHOP_CUR and "XTR" in wmini.SHOP_CUR and "WK_STARS_V1" in open("index.html", encoding="utf-8").read() and "function pickGroup" in html_ else "FAIL"))
import wstats, wstaff
_b = ast.parse(open("bot.py", encoding="utf-8").read()).body
_bf = {n.name for n in _b if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}; _bv = {t.id for n in _b if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
print("PF profile=" + ("OK" if {"fulfill", "after_paid", "ulang", "title_of"} <= _bf and {"REJ", "TITLES"} <= _bv and callable(wstats.flush) and callable(wstats.now_local) and callable(wstaff.mark_approved)
      and {"/wk/api/s/profile", "/wk/api/s/profile/{cid}", "/wk/mp/{uid}/{sig}"} <= set(paths) and "function drawMe" in html_ and "WK_PC_V1" in open("index.html", encoding="utf-8").read() else "FAIL"))
_wb = ast.parse(open("web.py", encoding="utf-8").read()).body; _wv = {t.id for n in _wb if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
_names = _bf | _bv | {a.asname or a.name for n in _b if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
_miss = sorted(({"pc_room", "pc_is", "pc_bump", "pc_link", "ulang", "gt", "btn", "KM", "PCEV", "PCSEEN", "PCNOTE", "PC_MAX"} - _names) | ({"pc_leave", "pc_end", "pc_invite", "pc_cands", "_uname", "v_room"} - _fn) | ({"PC_DIR", "VROOMS"} - _wv)
               | ({"/wk/api/s/pc", "/wk/api/s/pc/{rid}", "/wk/api/s/pc/{rid}/send", "/wk/api/s/pc/{rid}/del", "/wk/api/s/pc/{rid}/away", "/wk/api/s/pc/{rid}/{act}", "/wk/pm/{rid}/{uid}/{name}/{sig}"} - set(paths))
               | {f for f in ("function openRoom", "function roomFit", "function drawPc") if f not in html_} | ({"WK_PC_V2"} - {m for m in ("WK_PC_V2",) if m in open("index.html", encoding="utf-8").read()}))
print("PF chats=" + ("OK" if not _miss else "FAIL %s" % _miss[:6]))
print("PF session=" + ("OK" if asyncio.run(t()) else "FAIL"))
# the repairs: the new functions are there and do their work in this staging copy (own little database, nothing of the bot is touched)
_in = {u for p in os.environ.get("WK_FIX", "").split() if p.startswith(("applied=", "already=")) for u in p.split("=", 1)[1].split(",")}
def fixes():
    import sqlite3, time, web as wk, wmedia_review as R, wexceptions as E
    NS = types.SimpleNamespace
    names = lambda f: {n.name for n in ast.parse(open(f, encoding="utf-8").read()).body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    miss = sorted({"pc_full", "pc_sweep", "_pc_rmfile", "_pc_sweeper"} - names("web.py")) + (["own_channel"] if "channel" in _in and "own_channel" not in names("wmedia_review.py") else [])
    if "chat" not in _in or miss or not 'W["pc_full"]' in open("wmini.py", encoding="utf-8").read(): return "names %s" % miss
    db = sqlite3.connect(":memory:"); db.row_factory = sqlite3.Row
    db.executescript("create table pcmsg(n integer primary key, id text, uid integer, name text, text text, ts integer);create table pchats(id text, closed integer default 0)")
    wk.B = NS(db=lambda: db); rid = "0123456789ab"; box = os.path.join(wk.PC_DIR, rid)
    if not os.path.abspath(box).startswith(os.path.abspath(".") + os.sep): return "folder"
    os.makedirs(box); a, b = "a" * 20 + ".jpg", "b" * 20 + ".jpg"; now = int(time.time())
    for f in (a, b, "note.txt"): open(os.path.join(box, f), "w").write("x")
    db.execute("insert into pchats values(?,0)", (rid,)); db.executemany("insert into pcmsg(id,uid,name,text,ts) values(?,?,?,?,?)", [(rid, 5, "", "\x01img:" + a, now - 8 * 86400), (rid, 5, "", "\x01img:" + b, now)])
    wk._pc_rmfile(rid, "\x01img:../" + rid + "/note.txt"); wk.pc_sweep()
    if sorted(os.listdir(box)) != [b, "note.txt"] or db.execute("select count(*) from pcmsg").fetchone()[0] != 1: return "cleanup"
    if wk.pc_full(rid, 5, 10) or not wk.pc_full(rid, 5, 300 * 1024 * 1024): return "limit"
    async def go():
        if "channel" in _in:
            class Bt:
                async def get_chat(self, c): return NS(linked_chat_id=-7)
            if await R.own_channel(Bt(), -5) != -7: return "own_channel"
        if "queue" in _in:
            seen = set(); g = {"id": -5, "s": {"ai": 0}}
            async def pipe(b, m, g_, med): await asyncio.sleep(0); seen.add(m.message_id)
            async def no(*x): return False
            R.APP = {"group": lambda c: g, "active": lambda g_: True, "porn_on": lambda g_: True, "is_admin": no, "media_pipeline": pipe, "media_of": lambda m: None}
            for i in range(300):
                R.schedule(NS(chat=NS(id=-5, type="supergroup"), message_id=i, from_user=NS(id=9, is_bot=False), sender_chat=None, is_automatic_forward=False, bot=None, photo=[NS(file_unique_id=str(i))]), None, ("f", str(i), "photo"))
            for _ in range(500):
                if len(seen) == 300: break
                await asyncio.sleep(.01)
            if len(seen) != 300: return "waiting line %d" % len(seen)
        return ""
    return asyncio.run(go())
try: _f = fixes()
except Exception as e: _f = "%s %s" % (type(e).__name__, str(e)[:80])
print("PF fixes=" + ("OK" if not _f else "FAIL " + _f))
html = open(wmini.HTML, encoding="utf-8").read()
print("PF html=" + ("OK" if "Wakhan Panel" in html and "TG.close()" in html and '"X-Init-Data": init' in html and "function setLang" in html and 'type="time"' not in html and "function visionStats" in html else "FAIL"))
# the ludo: installed, served, and two invented people sit down at a table of our own and play the app's match (own little database and own file in this staging copy)
exec(open("../table.py", encoding="utf-8").read())
def ludo():
    import json, wludo, wludot, wgames, web as wk
    if wludot.LINK is not wludo.G: return "the table is not joined to the game"
    if wmini.GAMES_V != {"ludo": os.environ["WK_LUDO"], "mafia": os.environ["WK_MAFIA"], "fisk": os.environ["WK_FISK"], "chess": os.environ["WK_CHESS"], "quiz": os.environ["WK_QUIZ"], "word": os.environ["WK_WORD"], "ui": os.environ["WK_UI"]}: return "versions %s" % wmini.GAMES_V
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
def pairs():
    from wkludo import ludo as L
    return "" if callable(getattr(L, "company", None)) else "own pawns together"
try: _l = pairs() or ludo()
except Exception as e: _l = "%s %s" % (type(e).__name__, str(e)[:80])
print("PF ludo=" + ("OK" if not _l else "FAIL " + _l))
# the mafia: every file of its page is given out, and five invented people get a table (own file in this staging copy, the bot's own login check and helpers)
def mafia():
    import wmafia, wgames, web as wk
    if "mafia" in _in:
        wgames.APP["ME"] = {"username": "x"}
        if wgames.mafia_url(-1005) != "https://t.me/x?startapp=mafiag_m1005" or not wgames.MAFIA_RX.match("بازی مافیا"): return "group button"
    from aiohttp.test_utils import TestServer, TestClient
    async def go():
        small = web.Application(); small.router.add_get("/wk/gs/{k:[a-z]+}/{v}/{p:.+}", wmini.game_file); wmafia.install(small, dict(wmini.W, J=wk.J, ice_servers=wk.ice_servers, v_member=wk.v_member), os.path.abspath("data/try.json")); c = TestClient(TestServer(small, host="127.0.0.1")); await c.start_server()
        try:
            fs = [l.split(None, 1)[1].strip()[14:] for l in open("wkgames/SUMS", encoding="utf-8") if "  wkgames/mafia/" in l]
            if "index.html" not in fs: return "no page"
            for f in fs:
                r = await c.get("/wk/gs/mafia/v/" + f); b = await r.read()
                if (r.status, len(b)) != ((404, len(b)) if f == "VERSION" else (200, os.path.getsize("wkgames/mafia/" + f))): return "file %s %s/%d" % (f, r.status, len(b))
            for p in ("..%2f..%2f..%2f.env", "%2e%2e/%2e%2e/%2e%2e/bot.py", "..%2f..%2fmini.html"):
                if (await c.get("/wk/gs/mafia/v/" + p)).status != 404: return "folder guard"
            if (await c.get("/wk/api/s/mf/rooms")).status != 401: return "without login"
            t = table(); q = next(t)
            while True:
                r = await c.request("GET" if q[2] is None else "POST", "/wk/api/s/mf/" + q[1], json=q[2], headers={"X-Init-Data": "m%d" % q[0]})
                try: q = t.send((r.status, await r.json()))
                except StopIteration as e: return e.value
        finally: await c.close()
    return asyncio.run(asyncio.wait_for(go(), 60))
try: _l = mafia()
except Exception as e: _l = "%s %s" % (type(e).__name__, str(e)[:80])
print("PF mafia=" + ("OK" if not _l else "FAIL " + _l))
# the card game: the same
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
try: _l = fisk() if len(os.listdir("wkgames/fisk/a/f")) == 52 else "card faces"
except Exception as e: _l = "%s %s" % (type(e).__name__, str(e)[:80])
print("PF fisk=" + ("OK" if not _l else "FAIL " + _l))
# chess: the same
def chess():
    import wchess, wgames, web as wk
    if "chess" in _in:
        wgames.APP["ME"] = {"username": "x"}
        if wgames.chess_url(-1005) != "https://t.me/x?startapp=chessg_m1005" or not wgames.CHESS_RX.match("بازی شطرنج"): return "group button"
    from aiohttp.test_utils import TestServer, TestClient
    async def go():
        small = web.Application(); small.router.add_get("/wk/gs/{k:[a-z]+}/{v}/{p:.+}", wmini.game_file); wchess.install(small, dict(wmini.W, J=wk.J, ice_servers=wk.ice_servers, v_member=wk.v_member), os.path.abspath("data/try3.json")); c = TestClient(TestServer(small, host="127.0.0.1")); await c.start_server()
        try:
            fs = [l.split(None, 1)[1].strip()[14:] for l in open("wkgames/SUMS", encoding="utf-8") if "  wkgames/chess/" in l]
            if "index.html" not in fs: return "no page"
            for f in fs:
                r = await c.get("/wk/gs/chess/v/" + f); b = await r.read()
                if (r.status, len(b)) != ((404, len(b)) if f == "VERSION" else (200, os.path.getsize("wkgames/chess/" + f))): return "file %s %s/%d" % (f, r.status, len(b))
            for p in ("..%2f..%2f..%2f.env", "%2e%2e/%2e%2e/%2e%2e/bot.py", "..%2f..%2fmini.html"):
                if (await c.get("/wk/gs/chess/v/" + p)).status != 404: return "folder guard"
            if (await c.get("/wk/api/s/ch/rooms")).status != 401: return "without login"
            t = table_chess(); q = next(t)
            while True:
                r = await c.request("GET" if q[2] is None else "POST", "/wk/api/s/ch/" + q[1], json=q[2], headers={"X-Init-Data": "m%d" % q[0]})
                try: q = t.send((r.status, await r.json()))
                except StopIteration as e: return e.value
        finally: await c.close()
    return asyncio.run(asyncio.wait_for(go(), 60))
try: _l = chess()
except Exception as e: _l = "%s %s" % (type(e).__name__, str(e)[:80])
print("PF chess=" + ("OK" if not _l else "FAIL " + _l))
# quiz: the same
def quiz():
    import wquiz, wgames, web as wk
    if "party" in _in:
        wgames.APP["ME"] = {"username": "x"}
        if wgames.party_url("quiz", -1005) != "https://t.me/x?startapp=quizg_m1005" or not wgames.PWORD_RX.match("بازی کلمه‌یابی"): return "group button"
    from aiohttp.test_utils import TestServer, TestClient
    async def go():
        small = web.Application(); small.router.add_get("/wk/gs/{k:[a-z]+}/{v}/{p:.+}", wmini.game_file); wquiz.install(small, dict(wmini.W, J=wk.J, ice_servers=wk.ice_servers, v_member=wk.v_member), os.path.abspath("data/try4.json")); c = TestClient(TestServer(small, host="127.0.0.1")); await c.start_server()
        try:
            fs = [l.split(None, 1)[1].strip()[13:] for l in open("wkgames/SUMS", encoding="utf-8") if "  wkgames/quiz/" in l]
            if "index.html" not in fs: return "no page"
            for f in fs:
                r = await c.get("/wk/gs/quiz/v/" + f); b = await r.read()
                if (r.status, len(b)) != ((404, len(b)) if f == "VERSION" else (200, os.path.getsize("wkgames/quiz/" + f))): return "file %s %s/%d" % (f, r.status, len(b))
            for p in ("..%2f..%2f..%2f.env", "%2e%2e/%2e%2e/%2e%2e/bot.py", "..%2f..%2fmini.html"):
                if (await c.get("/wk/gs/quiz/v/" + p)).status != 404: return "folder guard"
            if (await c.get("/wk/api/s/qz/rooms")).status != 401: return "without login"
            t = table_quiz(); q = next(t)
            while True:
                r = await c.request("GET" if q[2] is None else "POST", "/wk/api/s/qz/" + q[1], json=q[2], headers={"X-Init-Data": "m%d" % q[0]})
                try: q = t.send((r.status, await r.json()))
                except StopIteration as e: return e.value
        finally: await c.close()
    return asyncio.run(asyncio.wait_for(go(), 60))
try: _l = quiz()
except Exception as e: _l = "%s %s" % (type(e).__name__, str(e)[:80])
print("PF quiz=" + ("OK" if not _l else "FAIL " + _l))
# word: the same
def word():
    import wword, wgames, web as wk
    if "party" in _in:
        wgames.APP["ME"] = {"username": "x"}
        if wgames.party_url("word", -1005) != "https://t.me/x?startapp=wordg_m1005" or not wgames.PWORD_RX.match("بازی کلمه‌یابی"): return "group button"
    from aiohttp.test_utils import TestServer, TestClient
    async def go():
        small = web.Application(); small.router.add_get("/wk/gs/{k:[a-z]+}/{v}/{p:.+}", wmini.game_file); wword.install(small, dict(wmini.W, J=wk.J, ice_servers=wk.ice_servers, v_member=wk.v_member), os.path.abspath("data/try5.json")); c = TestClient(TestServer(small, host="127.0.0.1")); await c.start_server()
        try:
            fs = [l.split(None, 1)[1].strip()[13:] for l in open("wkgames/SUMS", encoding="utf-8") if "  wkgames/word/" in l]
            if "index.html" not in fs: return "no page"
            for f in fs:
                r = await c.get("/wk/gs/word/v/" + f); b = await r.read()
                if (r.status, len(b)) != ((404, len(b)) if f == "VERSION" else (200, os.path.getsize("wkgames/word/" + f))): return "file %s %s/%d" % (f, r.status, len(b))
            for p in ("..%2f..%2f..%2f.env", "%2e%2e/%2e%2e/%2e%2e/bot.py", "..%2f..%2fmini.html"):
                if (await c.get("/wk/gs/word/v/" + p)).status != 404: return "folder guard"
            if (await c.get("/wk/api/s/wd/rooms")).status != 401: return "without login"
            t = table_word(); q = next(t)
            while True:
                r = await c.request("GET" if q[2] is None else "POST", "/wk/api/s/wd/" + q[1], json=q[2], headers={"X-Init-Data": "m%d" % q[0]})
                try: q = t.send((r.status, await r.json()))
                except StopIteration as e: return e.value
        finally: await c.close()
    return asyncio.run(asyncio.wait_for(go(), 60))
try: _l = word()
except Exception as e: _l = "%s %s" % (type(e).__name__, str(e)[:80])
print("PF word=" + ("OK" if not _l else "FAIL " + _l))
import sqlite3 as _sq
_c = _sq.connect("file:%s/data/wakhan.db?mode=ro" % os.environ.get("WK_APP", "/home/ubuntu/wakhan"), uri=True)
_t = {r[0] for r in _c.execute("select name from sqlite_master where type='table'")}
_need = {"orders": "uid cid days months cur amount method status ts porn", "xp": "xp msgs", "wk_stat_user": "chat_id user_id day n", "wk_seen": "joined username", "pcmem": "id uid name ts seen", "pcmsg": "n id uid name text ts", "pchats": "id cid owner ts closed", "pcinv": "id uid"}
_miss = [t for t, c in _need.items() if not set(c.split()) <= {r[1] for r in _c.execute("pragma table_info(%s)" % t)}]
print("PF tables=" + ("OK" if {"logs", "wk_review"} <= _t and not _miss else "FAIL %s" % _miss))
PYF
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
for k in compile rev api front routes saved_login languages fonts hidden_groups shop profile chats session fixes ludo mafia fisk chess quiz word html tables; do
  grep -q "PF $k=OK" <<< "$PF" || { say "${R}PREFLIGHT_FAIL ($k) — nothing changed${N}"; while IFS= read -r l; do say "  $l"; done < <(grep -v '^PF' "$WKT/pf.log" | tail -3 | sed -E "$RED" | cut -c1-160); exit 1; }
done
# ---- speed over the public address, before and after (same requests; the login is built here and never printed)
cat > "$WKT/speed.py" <<'PYS'
import re, sys, json, time, hmac, hashlib, urllib.parse, urllib.request
env = {}
for line in open(".env", encoding="utf-8", errors="replace"):
    m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$", line)
    if m: env[m.group(1)] = m.group(2).strip().strip("'\"").strip()
tok, own = env.get("BOT_TOKEN", ""), int(env.get("OWNER_ID") or 0)
d = {"auth_date": str(int(time.time()) - 20), "user": json.dumps({"id": own, "first_name": "check"})}
k = hmac.new(b"WebAppData", tok.encode(), hashlib.sha256).digest()
d["hash"] = hmac.new(k, "\n".join("%s=%s" % (x, d[x]) for x in sorted(d)).encode(), hashlib.sha256).hexdigest()
init = urllib.parse.urlencode(d)
def get(path, auth=True, enc=None):
    t = time.perf_counter()
    h = {"User-Agent": "Mozilla/5.0"}
    if auth: h["X-Init-Data"] = init
    if enc: h["Accept-Encoding"] = enc
    try:
        with urllib.request.urlopen(urllib.request.Request("https://sub.kabulcafe.uk" + path, headers=h), timeout=40) as r:
            b = r.read(); return int((time.perf_counter() - t) * 1000), b, r.headers.get("Content-Encoding") or "plain"
    except Exception: return -1, b"", "-"
a, b, _ = get("/wk/api/s/me")
try: gid = json.loads(b)["groups"][0]["id"]
except Exception: gid = None
m = sorted(get("/wk/api/s/me")[0] for _ in range(3))[1]
g = sorted(get("/wk/api/s/g/%s" % gid)[0] for _ in range(3))[1] if gid else -1
p, pb, pe = get("/wk/", False, "gzip, br")
print("SP %s: first_open=%dms home=%dms group=%dms page=%dms/%dKB/%s" % (sys.argv[1], a, m, g, p, len(pb) // 1024, pe))
PYS
chown "$OWN" "$WKT/speed.py"
speed(){ (cd "$APP" && sudo -u "$U" timeout 200 "$PY" "$WKT/speed.py" "$1" 2>/dev/null | grep '^SP' || echo "SP $1: no answer"); }
SPT=$(date '+%Y-%m-%d %H:%M:%S')
SP0=$(speed before)
OPID=$(systemctl show "$SVC" -p MainPID --value 2>/dev/null); [[ "$OPID" =~ ^[1-9][0-9]*$ ]] || OPID=none
newlog(){ journalctl -u "$SVC" --since "$SINCE" --no-pager -o short-unix 2>/dev/null | grep -vF "[$OPID]: " | sed -E 's/^[0-9.]+ [^ ]+ [^ ]+\[[0-9]+\]: //'; }      # what the new version wrote; last words of the old one (its process number) are left out
# ---- install: verified backup, new files, restart, verify, roll back on failure or interrupt
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-mini33-$TS"
bk_ok=1; mkdir -p "$BK" || bk_ok=0
for f in $ORDER; do cp -a "$APP/$f" "$BK/" && [ -s "$BK/$f" ] && [ "$(sha "$BK/$f")" = "$(sha "$APP/$f")" ] || bk_ok=0; done
[ $bk_ok = 1 ] || { say "${R}FAIL backup; nothing changed${N}"; exit 1; }
for f in $PATCHED; do [ "$(sha "$BK/$f")" = "${WAS[$f]}" ] || { say "${R}FAIL $f was changed by somebody else in the meantime; nothing changed${N}"; exit 1; }; done
for f in wkludo.db wmafia.json wfisk.json wchess.json wquiz.json wword.json wludot.json; do cp -a "$APP/data/$f" "$BK/" 2>/dev/null; done
FRESH=""      # data files that the version before does not know at all: after a rollback, when it runs again, they are put aside too
[ -e "$APP/wludo.py" ] || [ -e "$APP/data/wkludo.db" ] || FRESH="wkludo.db wkludo.db-wal wkludo.db-shm"
[ -e "$APP/wmafia.py" ] || [ -e "$APP/data/wmafia.json" ] || FRESH="$FRESH wmafia.json"
[ -e "$APP/wfisk.py" ] || [ -e "$APP/data/wfisk.json" ] || FRESH="$FRESH wfisk.json"
[ -e "$APP/wchess.py" ] || [ -e "$APP/data/wchess.json" ] || FRESH="$FRESH wchess.json"
[ -e "$APP/wquiz.py" ] || [ -e "$APP/data/wquiz.json" ] || FRESH="$FRESH wquiz.json"
[ -e "$APP/wword.py" ] || [ -e "$APP/data/wword.json" ] || FRESH="$FRESH wword.json"
[ -e "$APP/wludot.py" ] || [ -e "$APP/data/wludot.json" ] || FRESH="$FRESH wludot.json"
stray(){ local f; for f in $FRESH; do [ ! -e "$APP/data/$f" ] || { mkdir -p "$BK/taken-out/data" && mv "$APP/data/$f" "$BK/taken-out/data/$f"; }; done; }
GIN=""      # which of the new files and folders this run has put in place
rollback(){ trap '' INT TERM; for d in $GIN; do mkdir -p "$BK/taken-out" && mv "$APP/$d" "$BK/taken-out/$d"; [ -e "$BK/was/$d" ] && mv "$BK/was/$d" "$APP/$d"; done; GIN=""; case "${NG:-}" in "$APP"/.mini33.??????) rm -rf -- "$NG";; esac; for f in $ORDER; do rm -f "$APP/.$f.new33"; [ -s "$BK/$f" ] && { cp -a "$BK/$f" "$APP/.$f.old33" 2>/dev/null || { rm -f "$APP/.$f.old33"; ln "$BK/$f" "$APP/.$f.old33"; }; } && mv -f "$APP/.$f.old33" "$APP/$f"; rm -f "$APP/.$f.old33"; done; for f in $ORDER; do [ "$APP/$f" -ef "$BK/$f" ] && { cp -a "$BK/$f" "$APP/.$f.old33" 2>/dev/null && mv -f "$APP/.$f.old33" "$APP/$f" || rm -f "$APP/.$f.old33"; }; done; true; }      # owner and mode come back with cp -a
put(){ local t="$APP/.$1.new33"; cp "$WKT/stage/$1" "$t" && chown --reference="$APP/$1" "$t" && chmod --reference="$APP/$1" "$t" && mv -f "$t" "$APP/$1" && [ "$(sha "$WKT/stage/$1")" = "$(sha "$APP/$1")" ]; }
trap 'rollback; systemctl restart "$SVC"; stray; say "${R}INTERRUPTED -> rollback${N} backup=$BK"; exit 1' INT TERM
inst_ok=1
NG=$(mktemp -d "$APP/.mini33.XXXXXX") && mkdir -p "$BK/was" "$BK/taken-out" || inst_ok=0
for d in $GAMES; do [ $inst_ok = 1 ] && cp -a "$WKT/games/$d" "$NG/" || inst_ok=0; done
[ $inst_ok = 1 ] && games_ok "$NG" && chown -R --reference="$APP/bot.py" "$NG" || inst_ok=0
trap '' INT TERM      # the few moves of the folders are not interrupted: a folder is either still old or noted as new
for d in $GAMES; do [ $inst_ok = 1 ] || break; if [ -e "$APP/$d" ]; then mv "$APP/$d" "$BK/was/$d" || { inst_ok=0; break; }; fi; GIN="$GIN $d"; mv "$NG/$d" "$APP/$d" || inst_ok=0; done
trap 'rollback; systemctl restart "$SVC"; stray; say "${R}INTERRUPTED -> rollback${N} backup=$BK"; exit 1' INT TERM
case "$NG" in "$APP"/.mini33.??????) rm -rf -- "$NG";; esac
for f in $ORDER; do [ $inst_ok = 1 ] && { put "$f" || inst_ok=0; }; done
for f in $CODE; do [ "$(sha "$APP/$f")" = "${NEW[$f]}" ] || inst_ok=0; done
games_ok "$APP" || inst_ok=0
[ $inst_ok = 1 ] || { rollback; say "${R}FAIL install; old files restored${N}"; exit 1; }
sleep 2      # journalctl counts whole seconds: lines of the OLD version (it complains once per left group on every opening) must not be counted
SINCE=$(date '+%Y-%m-%d %H:%M:%S')
OLDN=$(journalctl -u "$SVC" --since "$SPT" --until "$SINCE" --no-pager -o cat 2>/dev/null | grep -cE "panel: admins -?[0-9]+:")
systemctl restart "$SVC"
ok=0
for i in $(seq 1 45); do
  sleep 2
  J=$(newlog)
  grep -q "Run polling for bot" <<< "$J" && ok=1 && break
  systemctl is-active --quiet "$SVC" || break
done
for i in $(seq 1 60); do [ $ok = 1 ] || break; newlog | grep -E "second opinion (ready|unavailable)|hyper vision unavailable" >/dev/null && break; sleep 2; done; sleep 5
J=$(newlog)
TB=$(grep -c Traceback <<< "$J")
GONE_RX='panel: admins -?[0-9]+: .*(Forbidden|kicked|not a member|chat not found|deleted|deactivated|upgraded)'      # Telegram's answer about a group without the bot: no module error
PL=$(grep "games: \|panel:\|wmini:\|hyper install\|hyper wrap\|hyper tables\|hyper: missing\|tabchi:" <<< "$J" | grep -vE "$GONE_RX")
PW=$(grep -c . <<< "$PL"); GN=$(grep -cE "$GONE_RX" <<< "$J")
HV=$(grep -c "hyper vision ready (siglip2 base/16-256, 304 prompts, rev 4)" <<< "$J")
SO=$(grep -c "second opinion ready" <<< "$J")
MR=$(grep -c "mini app rev 33 at /wk/s" <<< "$J")
GR=$(grep -c "games ready: chess=$VCHESS fisk=$VFISK ludo=$VLUDO mafia=$VMAFIA quiz=$VQUIZ ui=$VUI word=$VWORD" <<< "$J")
PR=$(grep -c "panel rev 26 ready" <<< "$J")
HU=$(grep -c "hyper vision unavailable\|second opinion unavailable" <<< "$J")
H1=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/s" 2>/dev/null || echo 000)
H3=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "http://127.0.0.1:$PORT/wk/api/s/me" 2>/dev/null || echo 000)
for i in $(seq 1 30); do [ $ok = 1 ] || break; GL=$(newlog | grep -o "mini groups: .*" | tail -1); [ -n "$GL" ] && break; sleep 2; done
kind(){ local b; b=$(curl -s --max-time 15 "$1" 2>/dev/null); if grep -q "Wakhan Panel" <<< "$b"; then echo new; elif [ ${#b} -gt 50000 ]; then echo old; else echo "?${#b}"; fi; }
PUB=https://sub.kabulcafe.uk/wk/
F1=$(kind "$PUB"); F2=$(kind "$PUB?p=staff"); F3=$(kind "$PUB?old=1"); F4=$(kind "$PUB?p=arena"); F5=$(kind "$PUB?p=plan"); F6=$(kind "$PUB?p=me"); F7=$(kind "$PUB?old=1&call=000000000000"); F8=$(kind "$PUB?p=pc"); F9=$(kind "$PUB?old=1&p=arena&g=chess")
say "address: main=$F1 staff=$F2 plan=$F5 profile=$F6 chats=$F8 games=$F4 (want new) old=$F3 chess=$F9 call=$F7 (want old)"
LG=$(cd "$APP" && sudo -u "$U" env WK_TABLE="$WKT/table.py" timeout 360 "$PY" - <<'PYL' 2>/dev/null | grep -E '^LG'
import os, re, json, time, hmac, hashlib, urllib.parse, urllib.request, urllib.error
env = {}
for line in open(".env", encoding="utf-8", errors="replace"):
    m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=(.*)$", line)
    if m: env[m.group(1)] = m.group(2).strip().strip("'\"").strip()
tok, own = env.get("BOT_TOKEN", ""), int(env.get("OWNER_ID") or 0)
def signed(age=20, who=None):
    d = {"auth_date": str(int(time.time()) - age), "user": json.dumps({"id": who or own, "first_name": "check"})}
    k = hmac.new(b"WebAppData", tok.encode(), hashlib.sha256).digest()
    d["hash"] = hmac.new(k, "\n".join("%s=%s" % (x, d[x]) for x in sorted(d)).encode(), hashlib.sha256).hexdigest()
    return urllib.parse.urlencode(d)
CK = {}
def get(path, init=None, cookie=None):
    r = urllib.request.Request("https://sub.kabulcafe.uk" + path, headers=dict({"User-Agent": "Mozilla/5.0"}, **dict({"X-Init-Data": init} if init else {}, **({"Cookie": cookie} if cookie else {}))))
    try:
        with urllib.request.urlopen(r, timeout=25) as x:
            c = x.headers.get("Set-Cookie") or ""
            if c.startswith("wk_s="): CK["v"] = c.split(";")[0]
            return x.status, json.loads(x.read().decode())
    except urllib.error.HTTPError as e: return e.code, {}
    except Exception as e: return 0, {}
i = signed()
a, me = get("/wk/api/s/me", i)
gs = me.get("groups") or []
b = get("/wk/api/s/g/%s" % gs[0]["id"], i)[0] if gs else -1
c = get("/wk/api/s/staff/overview", i)[0]
n = get("/wk/api/s/me")[0]; f = get("/wk/api/s/me", i[:-4] + "0000")[0]; s = get("/wk/api/s/staff/overview")[0]
tk = me.get("tok") or ""
k = get("/wk/api/s/me", "wks:" + tk)[0] if tk else 0
kf = get("/wk/api/s/me", "wks:" + tk[:-3] + "xyz")[0] if tk else 0
pu = next((g["photo"] for g in gs if g.get("photo")), None)
def raw(path):
    try:
        with urllib.request.urlopen(urllib.request.Request("https://sub.kabulcafe.uk" + path, headers={"User-Agent": "Mozilla/5.0"}), timeout=25) as x: return x.status, x.read()
    except urllib.error.HTTPError as e: return e.code, b""
    except Exception: return 0, b""
ps, pb = raw(pu) if pu else (0, b"")
fo = raw("/wk/font/wk-r1.woff2")
pf, pd = get("/wk/api/s/profile", i); pn = get("/wk/api/s/profile")[0]
pg = pd.get("groups") or []
pa, ad = get("/wk/api/s/profile/%s" % pg[0]["id"], i) if pg else (200, {"days": [0] * 7})
px = raw(pd["pic"]) if pd.get("pic") else (204, b"")
po, od = get("/wk/api/s/staff/orders?f=new", i)
pcs, pcd = get("/wk/api/s/pc", i); pcn = get("/wk/api/s/pc")[0]; pcx = get("/wk/api/s/pc/000000000000", i)[0]
def post(path, body):
    try:
        with urllib.request.urlopen(urllib.request.Request("https://sub.kabulcafe.uk" + path, data=json.dumps(body).encode(), headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json", "X-Init-Data": i}), timeout=25) as x: return x.status
    except urllib.error.HTTPError as e: return e.code
    except Exception: return 0
fc = post("/wk/api/voice/poll", {"cid": "p:000000000000"})
def pj(path, body):
    try:
        with urllib.request.urlopen(urllib.request.Request("https://sub.kabulcafe.uk" + path, data=json.dumps(body).encode(), headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json", "X-Init-Data": i}), timeout=25) as x: return json.loads(x.read().decode())
    except Exception: return {}
gv = me.get("gv") or {}; g1 = raw("/wk/gs/ludo/%s/games-ui/index.html" % gv.get("ludo")); g2 = raw("/wk/gs/ui/%s/logo_ludo.webp" % gv.get("ui")); gh, ghd = get("/wk/api/s/lg/home", i); gn = get("/wk/api/s/lg/home")[0]
sid = pj("/wk/api/s/lg/sock", {"ticket": pj("/wk/api/s/lg/socket", {"instance": "0" * 31 + "9"}).get("ticket")}).get("sid") or "-"; at, wait, why = 0, 0, "?"
for _ in range(6):      # the first answers bring what is new; then one has to stay open for 20 seconds: does the proxy allow that?
    t0 = time.time(); st, r = get("/wk/api/s/lg/sock?sid=%s&a=%d" % (sid, at), i); wait = time.time() - t0; why = st
    if st != 200 or not r.get("ok") or not r.get("m"): break
    at = r["m"][-1][0]
pj("/wk/api/s/lg/sock", {"sid": sid, "close": 1})
gok = g1[0] == 200 and b"app.js" in g1[1] and g2[0] == 200 and gh == 200 and ghd.get("ok") and gn == 401 and sid != "-"
# the mafia: its page, its server, and a table with five invented people (Telegram's own numbers end below 2 to the power of 40, so nobody is meant)
five = [signed(who=(1 << 41) + k) for k in range(5)]
def ask(k, path, body, g="mf"):
    try:
        with urllib.request.urlopen(urllib.request.Request("https://sub.kabulcafe.uk/wk/api/s/%s/" % g + path, data=None if body is None else json.dumps(body).encode(), headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json", "X-Init-Data": five[k]}), timeout=25) as x: return x.status, json.loads(x.read().decode())
    except urllib.error.HTTPError as e: return e.code, {}
    except Exception: return 0, {}
ask1 = ask
def ask(k, path, body, g="mf"):
    st, a = ask1(k, path, body, g)
    if path in ("new", "join") and a.get("err") == "in_room" and a.get("code") and a["code"] != (body or {}).get("code"):
        ask1(k, "act", {"code": a["code"], "a": {"do": "leave"}}, g); st, a = ask1(k, path, body, g)
    return st, a
exec(open(os.environ["WK_TABLE"], encoding="utf-8").read())
m1 = raw("/wk/gs/mafia/%s/index.html" % gv.get("mafia")); mr, mrd = get("/wk/api/s/mf/rooms", i); mn = get("/wk/api/s/mf/rooms")[0]; t0, t = time.time(), table(); q = next(t)
while True:
    try: q = t.send(ask(*q))
    except StopIteration as e: mt = e.value; break
mt = (mt or "OK").replace("\n", " ")[:80]; ms = time.time() - t0; mok = m1[0] == 200 and b"<html" in m1[1].lower() and mr == 200 and mrd.get("ok") and mn == 401 and mt == "OK"
f1 = raw("/wk/gs/fisk/%s/index.html" % gv.get("fisk")); fr, frd = get("/wk/api/s/fk/rooms", i); fn = get("/wk/api/s/fk/rooms")[0]; t0, t = time.time(), table_fisk(); q = next(t)
while True:
    try: q = t.send(ask(*q, g="fk"))
    except StopIteration as e: ft = e.value; break
ft = (ft or "OK").replace("\n", " ")[:80]; fs = time.time() - t0; fok = f1[0] == 200 and b"<html" in f1[1].lower() and fr == 200 and frd.get("ok") and fn == 401 and ft == "OK"
c1 = raw("/wk/gs/chess/%s/index.html" % gv.get("chess")); cr_, crd = get("/wk/api/s/ch/rooms", i); cn = get("/wk/api/s/ch/rooms")[0]; t0, t = time.time(), table_chess(); q = next(t)
while True:
    try: q = t.send(ask(*q, g="ch"))
    except StopIteration as e: ct = e.value; break
ct = (ct or "OK").replace("\n", " ")[:80]; cs_ = time.time() - t0; cok = c1[0] == 200 and b"<html" in c1[1].lower() and cr_ == 200 and crd.get("ok") and cn == 401 and ct == "OK"
zq1 = raw("/wk/gs/quiz/%s/index.html" % gv.get("quiz")); zqr, zqd = get("/wk/api/s/qz/rooms", i); zqn = get("/wk/api/s/qz/rooms")[0]; t0, t = time.time(), table_quiz(); q = next(t)
while True:
    try: q = t.send(ask(*q, g="qz"))
    except StopIteration as e: zqt = e.value; break
zqt = (zqt or "OK").replace("\n", " ")[:80]; zqs = time.time() - t0; zqok = zq1[0] == 200 and b"<html" in zq1[1].lower() and zqr == 200 and zqd.get("ok") and zqn == 401 and zqt == "OK"
zw1 = raw("/wk/gs/word/%s/index.html" % gv.get("word")); zwr, zwd = get("/wk/api/s/wd/rooms", i); zwn = get("/wk/api/s/wd/rooms")[0]; t0, t = time.time(), table_word(); q = next(t)
while True:
    try: q = t.send(ask(*q, g="wd"))
    except StopIteration as e: zwt = e.value; break
zwt = (zwt or "OK").replace("\n", " ")[:80]; zws = time.time() - t0; zwok = zw1[0] == 200 and b"<html" in zw1[1].lower() and zwr == 200 and zwd.get("ok") and zwn == 401 and zwt == "OK"
lt1 = raw("/wk/gs/ludo/%s/index.html" % gv.get("ludo")); ltr, ltd = get("/wk/api/s/ld/rooms", i); ltn = get("/wk/api/s/ld/rooms")[0]; t0, t = time.time(), table_ludo(); q = next(t)
while True:
    try: q = t.send(ask(*q))
    except StopIteration as e: ltt = e.value; break
ltt = (ltt or "OK").replace("\n", " ")[:80]; lts = time.time() - t0; ltok = lt1[0] == 200 and b"<html" in lt1[1].lower() and b"ludo.css" in lt1[1] and ltr == 200 and ltd.get("ok") and ltn == 401 and ltt == "OK"
sh, sd = get("/wk/api/s/shop", i); sn = get("/wk/api/s/shop")[0]
ok = gok and ltok and mok and fok and cok and zqok and zwok and (pf, pn, pa, po) == (200, 401, 200, 200) and (pcs, pcn, pcx) == (200, 401, 403) and isinstance(pcd.get("rooms"), list) and pd.get("uid") == own and len(ad.get("days") or []) == 7 and px[0] in (200, 204) and (k, kf) == (200, 401) and sh == 200 and sn == 401 and fo[1][:4] == b"wOF2" and a == 200 and me.get("uid") == own and b in (200, -1) and c == 200 and (n, f, s) == (401, 401, 401)
print("LG login=%s me=%s groups=%d group=%s staff=%s | without=%s forged=%s staff_without=%s | saved_login=%s forged_saved=%s photo=%s font=%s | shop=%s groups=%d (owner %d) currencies=%s month=%s without=%s" % ("OK" if ok else "FAIL", a, len(gs), b, c, n, f, s, k, kf, ("%s/%dB" % (ps, len(pb))) if pu else "none", fo[0], sh, len(sd.get("groups") or []), sum(1 for g in sd.get("groups") or [] if g.get("own")), ",".join(sd.get("cur") or []) or "none", (sd.get("table") or {}).get("AFN", [[0]])[0][0], sn))
print("LG ludo=%s page=%s/%dB logo=%s/%dB home=%s without=%s line=%s open_answer=%.1fs/%s (want 20)" % ("OK" if gok else "FAIL", g1[0], len(g1[1]), g2[0], len(g2[1]), gh, gn, "OK" if sid != "-" else "FAIL", wait, why))
print("LG ludo_table=%s page=%s/%dB rooms=%s without=%s table=%s/%.1fs" % ("OK" if ltok else "FAIL", lt1[0], len(lt1[1]), ltr, ltn, ltt, lts))
print("LG mafia=%s page=%s/%dB rooms=%s without=%s table=%s/%.1fs" % ("OK" if mok else "FAIL", m1[0], len(m1[1]), mr, mn, mt, ms))
print("LG fisk=%s page=%s/%dB rooms=%s without=%s table=%s/%.1fs" % ("OK" if fok else "FAIL", f1[0], len(f1[1]), fr, fn, ft, fs))
print("LG chess=%s page=%s/%dB rooms=%s without=%s table=%s/%.1fs" % ("OK" if cok else "FAIL", c1[0], len(c1[1]), cr_, cn, ct, cs_))
print("LG quiz=%s page=%s/%dB rooms=%s without=%s table=%s/%.1fs" % ("OK" if zqok else "FAIL", zq1[0], len(zq1[1]), zqr, zqn, zqt, zqs))
print("LG word=%s page=%s/%dB rooms=%s without=%s table=%s/%.1fs" % ("OK" if zwok else "FAIL", zw1[0], len(zw1[1]), zwr, zwn, zwt, zws))
print("LG private_chats=%s rooms=%d unread=%d without=%s foreign=%s foreign_call=%s (want 403)" % (pcs, len(pcd.get("rooms") or []), sum(x.get("unread") or 0 for x in pcd.get("rooms") or []), pcn, pcx, fc))
print("LG profile=%s without=%s activity=%s groups=%d purchases=%d chats=%s picture=%s/%dB | waiting_payments=%s/%d" % (pf, pn, pa, len(pg), len(pd.get("orders") or []), (pd.get("chats") or {}).get("n"), px[0], len(px[1]), po, len(od.get("orders") or [])))
PYL
)
while IFS= read -r l; do say "$l"; done <<< "${LG:-LG login=FAIL (no answer)}"
say "$SP0"; say "$(speed after)"
say "${GL:-mini groups: not reported yet}"
HG=$(cd "$APP" && sudo -u "$U" "$PY" - <<'PYH' 2>/dev/null
import sqlite3
c = sqlite3.connect("file:data/wakhan.db?mode=ro", uri=True)
r = c.execute("select g.title, g.chat_id from groups g join wk_cover k on k.chat_id=g.chat_id where k.state='out' order by g.paid_until desc").fetchall()
print("hidden: " + (" | ".join(str(t or i)[:24] for t, i in r[:12]) + (" +%d" % (len(r) - 12) if len(r) > 12 else "") if r else "-"))
PYH
); say "${HG:-hidden: ?}"
LOK=0; grep -q "LG login=OK" <<< "$LG" && LOK=1
say "journal: polling=$ok tracebacks=$TB module_errors=$PW left_group_notes=$GN (old version during the speed test: $OLDN) hyper_ready=$HV second_opinion_ready=$SO mini33=$MR games=$GR panel26=$PR unavailable=$HU page=$H1 api_noauth=$H3"
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC" && [ "$TB" = 0 ] && [ "$PW" = 0 ] && [ "$HV" = 1 ] && [ "$SO" = 1 ] && [ "$MR" = 1 ] && [ "$GR" = 1 ] && [ "$PR" = 1 ] && [ "$LOK" = 1 ] && [ "$F1$F2$F5$F6$F8$F4$F3$F9$F7" = newnewnewnewnewnewoldoldold ] && [ "$HU" = 0 ] && [ "$H1" = 200 ] && [ "$H3" = 401 ]; then
  trap - INT TERM
  say "${G}MINI33_LIVE${N} backup=$BK"
  say "${Y}بعدی: مینی‌اپ را با ✕ ببند و دوباره باز کن؛ بخش «بازی» ← «فیسکوت» و «لدو»${N}"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  [ "$PW" = 0 ] || while IFS= read -r l; do say "  ! $l"; done < <(head -6 <<< "$PL" | sed -E "$RED" | cut -c1-200)
  while IFS= read -r l; do say "  $l"; done < <(grep -E "Error|Traceback|hyper|wmini|mini app|games|mafia|fisk|chess|quiz|word|tabchi" <<< "$J" | tail -8 | sed -E "$RED" | cut -c1-160)
  rollback; systemctl restart "$SVC"; trap - INT TERM; sleep 8; stray
  good=1; for f in $ORDER; do [ "$(sha "$APP/$f")" = "$(sha "$BK/$f")" ] || good=0; done
  if [ $good = 1 ]; then say "rollback=$(systemctl is-active $SVC) (the version before is back)"; else say "${R}ROLLBACK_FAILED backup=$BK${N}"; fi
  exit 1
fi
