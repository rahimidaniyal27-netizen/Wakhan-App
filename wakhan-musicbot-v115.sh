#!/usr/bin/env bash
# Wakhan Music 1.0.14b — Cloudflare-Tunnel wiring for MusikPanel; 1.0.14 — panel env fix + web-server probe & wiring (nginx anywhere / caddy); 1.0.13 — MusikPanel mini app (Stars premium, role grants, nginx wiring); 1.0.12 — new commands (آهنگ/ویدیو download, پنل, بعدی N, جستجو, مسدود/آزاد, اعلان, play stats); 1.0.11 — emoji uploader fixed (radio becomes nr 46), fast emoji refresh, Premium Opus 256k (itag 774) preferred; 1.0.10 — auto loudness to the Hi-Fi target (256k, limiter), custom radio emoji (46); 1.0.9 — real «تنظیم صدا» (in-stream), sound modes removed, «📻 رادیو» auto-DJ; 1.0.8 — background work at lowest CPU priority, one-studio-song search; 1.0.7 — original quality in normal mode, no in-call seek (stream-copied files), closed-VC request plays now, volume/configure/in-call commands; 1.0.6 — sound modes pre-rendered (no filter inside the call), «پایان» never blocked, freeze detector + trace logs; 1.0.5: calm halo + hole, stale end ignored; short titles; detached call events; mode menu, GIF rhythm; call timeouts; sound modes, new caption card, our emoji on every message (+16), thumbnail fallback. Backup + automatic rollback.
set -uo pipefail
APP=/opt/wakhan-musicbot
SVC=wakhan-musicbot
COMMIT=e76e10385a762751bcad418d4da4c16b7b38d096
SHA=584de89617a888aa35dfee722341710393b213726e4f178ad2daf5b7f0abe079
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

# 3) preflight as the bot user: resolve + yt-dlp local copy + decode (nothing switched yet)
PF=$(cd "$NEW" && sudo -u wkmusic env WKMUSIC_BASE="$APP" timeout 120 "$V4/bin/python" -u - <<'PY' 2>&1 | grep -v '^WARNING' | tail -11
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
print(f"PF panel={'OK' if ok and PRm.plan_stars(12) == 1350 else 'FAIL'}")
print(f"PF incall={'yes' if incall.supported() else 'no'} layer={incall.layer()}")
subprocess.run(["rm", "-rf", d])
PY
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
if ! grep -q "PF panel=OK" <<< "$PF" || ! grep -q "PF render1=OK" <<< "$PF" || grep -q "PF mode .*=FAIL" <<< "$PF" || [ "$(grep -c "PF mode .*=OK" <<< "$PF")" != 3 ] || ! grep -q "PF cut=OK" <<< "$PF"; then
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
  say "${G}UPDATE_OK 1.0.14b (core-${COMMIT:0:8})${N}"
  say "errors_after_start=$(tail -c +$((SZ+1)) "$LOG" | grep -c -E 'ERROR|Traceback')"
  # --- MusikPanel: env (systemd drop-in, no secrets) + nginx route, with backup & rollback
  DD=/etc/systemd/system/$SVC.service.d
  if [ ! -f "$DD/30-panel.conf" ]; then
    mkdir -p "$DD"
    printf '[Service]\nEnvironment=PANEL_PORT=10020\nEnvironment=PANEL_URL=https://music.kabulcafe.uk/panel\n' > "$DD/30-panel.conf"
    systemctl daemon-reload
    NEED_RESTART=1
  fi
  WIRED=0
  CF=""
  for f in /etc/cloudflared/config.yml /etc/cloudflared/config.yaml /root/.cloudflared/config.yml /root/.cloudflared/config.yaml; do
    [ -f "$f" ] && CF="$f" && break
  done
  if [ -n "$CF" ] && grep -q "ingress:" "$CF" && grep -q "music.kabulcafe.uk" "$CF"; then
    if grep -q "panel" "$CF"; then say "PANEL cf=already"; WIRED=1
    else
      APP_BEFORE=$(curl -s -o /dev/null -w '%{http_code}' --max-time 8 https://music.kabulcafe.uk/ || echo 000)
      cp "$CF" "$CF.bak-musikpanel"
      awk '!d && /hostname:[[:space:]]*music\.kabulcafe\.uk/ {
             p=$0; sub(/hostname:.*/, "", p); q=p; gsub(/-/, " ", q);
             print p "hostname: music.kabulcafe.uk";
             print q "  path: ^/panel";
             print q "  service: http://localhost:10020";
             d=1 }
           {print}' "$CF" > "$CF.tmp" && mv "$CF.tmp" "$CF"
      systemctl restart cloudflared; sleep 5
      PANEL_C=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 https://music.kabulcafe.uk/panel/ || echo 000)
      APP_C=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 https://music.kabulcafe.uk/ || echo 000)
      if [ "$PANEL_C" = 200 ] && [ "$APP_C" = "$APP_BEFORE" ]; then
        say "${G}PANEL cf=OK (panel=200, app=$APP_C unchanged)${N}"; WIRED=1
      else
        mv "$CF.bak-musikpanel" "$CF"; systemctl restart cloudflared; sleep 5
        say "${R}PANEL cf=ROLLED BACK (panel=$PANEL_C app=$APP_C before=$APP_BEFORE)${N}"
        say "cf_rules:"; grep -nE "hostname|path|service" "$CF" | sed -E 's/[A-Za-z0-9+/_-]{40,}/<redacted>/g' | head -10 | while IFS= read -r l; do say "  $l"; done
      fi
    fi
  elif [ -n "$CF" ]; then
    say "PANEL cf=remote-managed (no local ingress) — rules live in the Cloudflare dashboard"
    grep -nE "tunnel:|token" "$CF" >/dev/null 2>&1 && say "  (config holds only the tunnel id/token)"
  else
    say "PANEL cf=NO CONFIG FILE — cloudflared probably runs with a dashboard token"
    systemctl cat cloudflared 2>/dev/null | grep -E "ExecStart" | sed -E 's/[A-Za-z0-9+/._-]{40,}/<redacted>/g' | head -2 | while IFS= read -r l; do say "  $l"; done
  fi
  if [ "${NEED_RESTART:-0}" = 1 ]; then
    systemctl restart "$SVC"; sleep 6
    say "panel_restart=$(systemctl is-active $SVC)"
  fi
  say "panel_log=$(grep -E 'panel on|panel url|panel start failed' "$LOG" | tail -2 | cut -c12-120 | tr '\n' ' ')"
  say "panel_http=$(curl -s -o /dev/null -w '%{http_code}' --max-time 6 https://music.kabulcafe.uk/panel/ || echo fail)"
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
