#!/usr/bin/env bash
# Wakhan Music 1.0.21 — live Afghan radio («📻 رادیو»: 9 stations, music + news, menu on the panel, «رادیو مهر»), «∞» similar-songs button (icon only), 5 new custom emoji; 1.0.20 — fair turns («نوبت عادلانه»), song-length limit for members («سقف طول آهنگ»), no duplicate songs in the queue, «جلو / عقب / برو 1.30», «جابجا 5 2», «درست کن» player restart, «ذخیره صف», nightly database backup to the owner (+ tools/restore_backup.py); 1.0.19 — «این چه آهنگیه؟» song recognition (shazamio) with play/download buttons; 1.0.18c — MP3 tags from the raw YouTube title (Dari names win), short info caption, «preparing» note removed; 1.0.18b — downloaded MP3: square cover + artist/song tags + Telegram thumbnail; panel clips re-rendered in the woofer style; 1.0.18 — woofer panel (the whole picture pumps on bass hits), Wakhan logo as the default panel, «پخش <link>» asks sound/picture, «دانلود» song/video/TikTok/Instagram, member command messages deleted in clean mode; 1.0.17d — «بس کن / بسه / بس» no longer stop the music; 1.0.17c — the mini app page is never cached (Telegram kept showing the old page); 1.0.17 — group premium (Stars: from the mini app by link or with «اشتراک» in the group), market prices (group 150⭐/month, personal 100⭐), premium groups: queue 50, non-stop radio, 100 downloads/day for members; 1.0.16 — MusikPanel shows real group photos, live names, member counts and a live badge; (panel route now via nginx on 10010). Earlier: 1.0.14b — Cloudflare-Tunnel wiring for MusikPanel; 1.0.14 — panel env fix + web-server probe & wiring (nginx anywhere / caddy); 1.0.13 — MusikPanel mini app (Stars premium, role grants, nginx wiring); 1.0.12 — new commands (آهنگ/ویدیو download, پنل, بعدی N, جستجو, مسدود/آزاد, اعلان, play stats); 1.0.11 — emoji uploader fixed (radio becomes nr 46), fast emoji refresh, Premium Opus 256k (itag 774) preferred; 1.0.10 — auto loudness to the Hi-Fi target (256k, limiter), custom radio emoji (46); 1.0.9 — real «تنظیم صدا» (in-stream), sound modes removed, «📻 رادیو» auto-DJ; 1.0.8 — background work at lowest CPU priority, one-studio-song search; 1.0.7 — original quality in normal mode, no in-call seek (stream-copied files), closed-VC request plays now, volume/configure/in-call commands; 1.0.6 — sound modes pre-rendered (no filter inside the call), «پایان» never blocked, freeze detector + trace logs; 1.0.5: calm halo + hole, stale end ignored; short titles; detached call events; mode menu, GIF rhythm; call timeouts; sound modes, new caption card, our emoji on every message (+16), thumbnail fallback. Backup + automatic rollback.
set -uo pipefail
APP=/opt/wakhan-musicbot
SVC=wakhan-musicbot
COMMIT=9afaf6b8d67495534c7eb0cb0a0f3002d02a1f8e
SHA=4c8d765397502c02c42c64f120596012a669ad241670762960bb2c483e7b6d9e
URL="https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App/$COMMIT/musicbot-core.tgz"
NEW="$APP/releases/core-${COMMIT:0:8}"
LOG="$APP/logs/musicbot.log"
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){
  echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
  printf '%s\n' "${out[@]}"
  echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
}
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run as root"; exit 1; }
cd "$APP" || { say "FAIL no app dir"; exit 1; }
[ -L "$APP/current" ] || { say "FAIL current is not a symlink"; exit 1; }

OLD=$(readlink -f "$APP/current")
say "old=$(basename "$OLD")"
while IFS= read -r l; do say "lastfail: $l"; done < <(grep -E "play failed|fetch failed|panel.art|leave_call timeout|play timeout|stream ended|STALL" "$APP/logs/musicbot.log" 2>/dev/null | tail -6 | cut -c12-190 | sed -E 's/[0-9]{6,}:[A-Za-z0-9_-]{30,}/<redacted>/g')
[ -d "$OLD" ] || { say "FAIL current release missing"; exit 1; }

# 1) download + verify (no auth header)
TMP=$(mktemp -d)
curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$TMP/b.tgz" "$URL" || { say "FAIL download"; rm -rf "$TMP"; exit 1; }
echo "$SHA  $TMP/b.tgz" | sha256sum -c --quiet - || { say "FAIL sha256"; rm -rf "$TMP"; exit 1; }
say "bundle=OK"

# 2) unpack into a NEW release dir (old one stays untouched = backup)
if [ "$NEW" != "$OLD" ]; then
  rm -rf "$NEW.tmp" && mkdir -p "$NEW.tmp" && tar xzf "$TMP/b.tgz" -C "$NEW.tmp" \
    || { say "FAIL unpack"; rm -rf "$NEW.tmp" "$TMP"; exit 1; }
  chown -R --reference="$OLD" "$NEW.tmp"
  rm -rf "$NEW" && mv "$NEW.tmp" "$NEW"
fi
rm -rf "$TMP"

# 2b) numpy + opencv-headless for the animation, into the venv the service uses (venv4)
V4="$APP/venv4"
[ -x "$V4/bin/python" ] || { say "FAIL venv4 missing"; [ "$NEW" != "$OLD" ] && rm -rf "$NEW"; exit 1; }
if ! "$V4/bin/python" -c "import numpy, cv2" 2>/dev/null; then
  ERR=$(UV_NO_CONFIG=1 UV_CACHE_DIR=/root/.cache/uv-wkmusic "$APP/bin/uv" pip install -q --python "$V4/bin/python" numpy opencv-python-headless 2>&1) \
    || { say "FAIL deps: $(echo "$ERR" | tail -1 | cut -c1-150)"; [ "$NEW" != "$OLD" ] && rm -rf "$NEW"; exit 1; }
  chown -R --reference="$APP/venv" "$V4"
fi
say "deps=$("$V4/bin/python" -c 'import numpy,cv2;print("numpy",numpy.__version__,"cv2",cv2.__version__)' 2>&1 | tail -1)"
# song recognition library (optional: without it «این چه آهنگیه» just answers «not available»)
if ! "$V4/bin/python" -c "import shazamio" 2>/dev/null; then
  ERR=$(UV_NO_CONFIG=1 UV_CACHE_DIR=/root/.cache/uv-wkmusic "$APP/bin/uv" pip install -q --python "$V4/bin/python" "shazamio==0.9.0" 2>&1) \
    || say "deps_shazam=FAIL $(echo "$ERR" | tail -1 | cut -c1-120)"
  chown -R --reference="$APP/venv" "$V4"
fi
say "deps_shazam=$("$V4/bin/python" -c 'import importlib.metadata as m;print(m.version("shazamio"))' 2>&1 | tail -1 | cut -c1-60)"

# 3) preflight as the bot user: resolve + yt-dlp local copy + decode (nothing switched yet)
PF=$(cd "$NEW" && sudo -u wkmusic env WKMUSIC_BASE="$APP" timeout 200 "$V4/bin/python" -u - <<'PY' 2>&1 | grep -v -E '^WARNING|Unclosed|client_session:|connector:|connections:|Aiohttp retry' | tail -24
import asyncio, glob, os, subprocess, tempfile, time
from app.core.panel_art import render_panel
d = tempfile.mkdtemp(dir="/opt/wakhan-musicbot/cache")
cover = os.path.join(d, "c.jpg")
subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=600x600", "-frames:v", "1", cover], check=False)
aud = sorted(glob.glob("/opt/wakhan-musicbot/cache/media/*.webm"), key=os.path.getmtime)[-1:] or [None]
async def go():
    for i in range(2):
        t = time.time()
        ok = await render_panel(cover, os.path.join(d, f"o{i}.mp4"), 15, audio_src=aud[0])
        sz = os.path.getsize(os.path.join(d, f"o{i}.mp4")) / 1048576 if ok else 0
        print(f"PF render{i}={'OK' if ok else 'FAIL'} {time.time()-t:.1f}s {sz:.2f}MB audio={'yes' if aud[0] else 'no'}")
asyncio.run(go())
from app.core import hifi
from app.utils import diag                      # freeze detector importable
import app.main                                 # whole bot imports with this venv
src = os.path.join(d, "clip.webm")
if aud[0]:
    subprocess.run(["ffmpeg", "-v", "error", "-t", "40", "-i", aud[0], "-vn", "-c:a", "copy", src], check=False)
if not os.path.isfile(src):
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=f=90:d=40", "-ac", "2", "-c:a", "libopus", src], check=False)
async def fx():
    for n, af in (("lvl+3", hifi.level_filter(3.0)), ("lvl-20", hifi.level_filter(-20.0)),
                  ("bass", hifi.fx_filter("bass", None))):
        t = time.time()
        ok = await hifi.render_fx(src, os.path.join(d, n + ".webm"), af)
        print(f"PF mode {n}={'OK' if ok else 'FAIL'} {40/max(0.01, time.time()-t):.0f}x")
    t = time.time()
    ok = await hifi.cut_copy(os.path.join(d, "lvl+3.webm"), os.path.join(d, "cut.webm"), 20.0)
    print(f"PF cut={'OK' if ok else 'FAIL'} {time.time()-t:.2f}s")
asyncio.run(fx())
from app.core import incall
from app.web import initdata, server as websrv
from app.core import premium as PRm
import json as _j, time as _t
d2 = initdata.sign_for_tests({"auth_date": str(int(_t.time())), "user": _j.dumps({"id": 7, "first_name": "A"})}, "12:ab")
ok = initdata.verify(d2, "12:ab") is not None and initdata.verify(d2, "13:cd") is None
okp = PRm.plan_stars(12) == 960 and PRm.gplan_stars(1) == 150 and PRm.parse_group_ref("t.me/kabulnight") == ("user", "kabulnight")
print(f"PF panel={'OK' if ok and okp else 'FAIL'} plans={'OK' if okp else 'MISMATCH'}")
print(f"PF incall={'yes' if incall.supported() else 'no'} layer={incall.layer()}")
from app.core import identify as IDF
from pathlib import Path as _P
async def _shz():
    if not aud[0] or not IDF.available():
        return "skipped" if IDF.available() else "no-library"
    try:
        r = await asyncio.wait_for(IDF.recognize(_P(aud[0]), _P(d)), 60)
    except Exception as e:  # noqa: BLE001
        return "error " + type(e).__name__
    return ("match " + (r["artist"] + " - " + r["title"])[:50]) if r else "nomatch"
print("PF shazam=" + asyncio.run(_shz()))
from app.utils.parse import parse_command as _pc
okw = (_pc("جلو ۱.۳۰") == ("seek_fwd", "90") and _pc("برو 1.30") == ("seek_to", "90") and _pc("برو خانه") is None
       and _pc("درست کن")[0] == "fix" and _pc("جابجا 5 2") == ("move", "5 2"))
from app.core.queue import ChatQueue as _CQ, Track as _Tr
_q = _CQ(1, 50, 10); _q.add(_Tr(uid="x", title="x", requested_by=9))
for _i in range(3): _q.add(_Tr(uid=f"a{_i}", title=f"a{_i}", requested_by=1), fair=True)
_q.add(_Tr(uid="b0", title="b0", requested_by=2), fair=True)
okf = [t.uid for t in _q.waiting] == ["a0", "b0", "a1", "a2"]
print(f"PF words={'OK' if okw and okf else 'FAIL'}")
async def _bk():
    from app.core import backup as BK
    from app.config import load as _cl
    from app.db import DB as _DB
    c = _cl()
    db = _DB(c.mongo_uri, c.mongo_db)
    try:
        p, cnt = await asyncio.wait_for(BK.dump(db, _P(d) / "bk"), 90)
        BK.load(p)
        return f"OK {max(1, p.stat().st_size // 1024)}KB groups={cnt.get('assistant_groups', 0)} playlists={cnt.get('playlists', 0)}"
    except Exception as e:  # noqa: BLE001
        return "FAIL " + type(e).__name__ + " " + str(e)[:80]
    finally:
        try:
            await db.client.close()
        except Exception:  # noqa: BLE001
            pass
print("PF backup=" + asyncio.run(_bk()))
from app.core import stations as _ST
from app.core.player import LIVE_FFMPEG as _LF
import shlex as _sh
from concurrent.futures import ThreadPoolExecutor as _TPE
def _probe(st):
    pre = [] if ".m3u8" in st.url else _sh.split(_LF)
    try:
        r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-v", "error", *pre, "-t", "4", "-i", st.url,
                            "-vn", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=30)
        return st.key, r.returncode == 0, (r.stderr.strip().splitlines() or [""])[-1][:60]
    except Exception as e:  # noqa: BLE001
        return st.key, False, type(e).__name__
with _TPE(5) as _ex:
    _res = list(_ex.map(_probe, _ST.STATIONS))
_ok = [k for k, good, _ in _res if good]
_bad = [f"{k}({why})" for k, good, why in _res if not good]
print(f"PF live={len(_ok)}/{len(_res)}" + (" bad=" + ",".join(_bad) if _bad else ""))
subprocess.run(["rm", "-rf", d])
PY
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
if ! grep -q "PF panel=OK" <<< "$PF" || ! grep -q "PF render1=OK" <<< "$PF" || grep -q "PF mode .*=FAIL" <<< "$PF" || [ "$(grep -c "PF mode .*=OK" <<< "$PF")" != 3 ] || ! grep -q "PF cut=OK" <<< "$PF" || ! grep -q "PF words=OK" <<< "$PF" || ! grep -qE "PF live=[5-9]/" <<< "$PF"; then
  say "${R}PREFLIGHT_FAIL — nothing changed, old version still running${N}"
  [ "$NEW" != "$OLD" ] && rm -rf "$NEW"
  exit 1
fi
say "df_cache=$(df -h "$APP/cache" | awk 'NR==2{print $4" free"}')"

# 4) switch + restart, watch the log; any problem -> back to the old release
SZ=$(stat -c %s "$LOG" 2>/dev/null || echo 0)
ln -sfn "$NEW" "$APP/current.new" && mv -Tf "$APP/current.new" "$APP/current"
[ "$(readlink -f "$APP/current")" = "$NEW" ] || { say "FAIL switch (old version still running)"; exit 1; }
systemctl restart "$SVC"
ok=0
for i in $(seq 1 45); do
  sleep 2
  if tail -c +$((SZ+1)) "$LOG" 2>/dev/null | grep -q " started"; then ok=1; break; fi
  systemctl is-active --quiet "$SVC" || break
done
sleep 4
if [ $ok = 1 ] && systemctl is-active --quiet "$SVC"; then
  say "${G}UPDATE_OK 1.0.21 (core-${COMMIT:0:8})${N}"
  say "errors_after_start=$(tail -c +$((SZ+1)) "$LOG" | grep -c -E 'ERROR|Traceback')"
  # --- MusikPanel: route already served by nginx (127.0.0.1:10010) -> just verify
  say "panel_log=$(grep -E 'panel on|panel url|panel start failed' "$LOG" | tail -2 | cut -c12-120 | tr '\n' ' ')"
  say "panel_http=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 https://music.kabulcafe.uk/panel/ || echo fail)"
  say "gphoto_api=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 'https://music.kabulcafe.uk/panel/api/gphoto?id=1' || echo fail) (401 = route ok)"
  say "gfind_api=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 -X POST https://music.kabulcafe.uk/panel/api/group_find || echo fail) (401 = route ok)"
  say "panel_page=$(curl -s --max-time 10 -D - https://music.kabulcafe.uk/panel/ | grep -c -E 'pmSeg|no-store') (2 = new page, never cached)"
  say "app_http=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 https://music.kabulcafe.uk/ || echo fail)"
  # premium emoji pack: upload through the bot, test once in the owner's private chat, store ids
  EM=$(cd "$NEW" && sudo -u wkmusic env WKMUSIC_BASE="$APP" timeout 300 "$V4/bin/python" -u tools/emoji_upload.py "$NEW/assets/emoji" 2>&1 \
       | grep '^EMJ' | sed -E 's/[0-9]{6,}:[A-Za-z0-9_-]{30,}/<redacted>/g' | tail -8)
  while IFS= read -r l; do say "$l"; done <<< "$EM"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do say "  $l"; done < <(tail -c +$((SZ+1)) "$LOG" 2>/dev/null | grep -E 'ERROR|Error|Traceback' | tail -3 | cut -c1-160)
  ln -sfn "$OLD" "$APP/current.new" && mv -Tf "$APP/current.new" "$APP/current"
  systemctl restart "$SVC"; sleep 6
  say "rollback=$(systemctl is-active "$SVC") -> $(basename "$(readlink -f "$APP/current")")"
  exit 1
fi
