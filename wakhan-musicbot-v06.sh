#!/usr/bin/env bash
# Wakhan Music 0.6 — leave at queue end, rejoin on timeout, best Opus, live-safe search: light real-time chain (gain + limiter), louder,
# faster first song, title cleanup. Backup + automatic rollback.
set -uo pipefail
APP=/opt/wakhan-musicbot
SVC=wakhan-musicbot
COMMIT=b07f3f08bffeb4e3a50e3af45482f14df856d03b
SHA=f7e752c7f6bbc248e75918e8d8747934949f8d648bea3d3525d9d0422687dc29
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
while IFS= read -r l; do say "lastfail: $l"; done < <(grep -E "play failed|fetch failed|no file|resolve failed" "$APP/logs/musicbot.log" 2>/dev/null | tail -3 | cut -c12-170)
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

# 3) preflight as the bot user: resolve + yt-dlp local copy + decode (nothing switched yet)
PF=$(cd "$NEW" && sudo -u wkmusic env WKMUSIC_BASE="$APP" timeout 200 "$APP/venv/bin/python" -u - <<'PY' 2>&1 | grep -v '^WARNING' | tail -12
import asyncio, shutil, subprocess, tempfile, time
from pathlib import Path
from app.sources import youtube as yt
A = Path("/opt/wakhan-musicbot")
yt.configure(A / "data/youtube-cookies.txt", "", A / "cache/yt-dlp")
deno = str(A / "bin/deno")
async def go():
    t = time.time()
    for q in ("شایع", "یاس"):
        t = time.time()
        try:
            rr = await yt.resolve(q, "video", deno, 25)
            print(f"PF search {q}: {'OK' if rr else 'NONE'} {time.time()-t:.1f}s h={rr.height if rr else '-'}")
        except Exception as e:
            print(f"PF search {q}: FAIL {time.time()-t:.1f}s {type(e).__name__}")
    t = time.time()
    r = await yt.resolve("Ahmad Zahir Laili Laili Jan", "video", deno, 25)
    if not r:
        print("PF resolve=NONE"); return
    print(f"PF resolve={time.time()-t:.1f}s title={r.title[:40]}")
    d = Path(tempfile.mkdtemp(dir=A / "cache"))
    try:
        t = time.time()
        a, _ = await yt.fetch(r.ref, deno, d / "a.webm", None, 60)
        ta = time.time() - t
        if not a:
            print("PF audio=FAIL"); return
        mb = a.stat().st_size / 1048576
        rc = subprocess.run(["ffmpeg", "-v", "error", "-t", "8", "-i", str(a), "-f", "null", "-"],
                            capture_output=True, text=True)
        print(f"PF audio=OK {ta:.1f}s {mb:.1f}MB decode={'OK' if rc.returncode == 0 else 'FAIL'}")
        from app.core import hifi
        t = time.time(); m = await hifi.measure_loudness(str(a), timeout=5, quick=True)
        af = hifi.audio_filter(m)
        t2 = time.time()
        rc2 = subprocess.run(["ffmpeg", "-v", "error", "-i", str(a), "-af", af, "-f", "s16le", "-ac", "2",
                              "-ar", "48000", "-y", "/dev/null"], capture_output=True, text=True)
        dur = float(r.duration or 1)
        print(f"PF loud={'OK' if m else 'NONE'} I={m and m['input_i']} gain={hifi.gain_db(m):.1f}dB "
              f"quick={t2-t:.1f}s chain={'OK' if rc2.returncode == 0 else 'FAIL'} "
              f"speed={dur/max(0.01, time.time()-t2):.0f}x")
        t = time.time()
        _, v = await yt.fetch(r.ref, deno, None, d / "v.vid", 100)
        print(f"PF video={'OK' if v else 'FAIL'} {time.time()-t:.1f}s "
              f"{(v.stat().st_size/1048576 if v else 0):.0f}MB h={r.height}")
    finally:
        shutil.rmtree(d, ignore_errors=True)
asyncio.run(go())
PY
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
if ! grep -q "PF audio=OK .*decode=OK" <<< "$PF" || ! grep -q "chain=OK" <<< "$PF"; then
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
  say "${G}UPDATE_OK 0.6 (core-${COMMIT:0:8})${N}"
  say "errors_after_start=$(tail -c +$((SZ+1)) "$LOG" | grep -c -E 'ERROR|Traceback')"
else
  say "${R}START_FAIL -> ROLLBACK${N}"
  while IFS= read -r l; do say "  $l"; done < <(tail -c +$((SZ+1)) "$LOG" 2>/dev/null | grep -E 'ERROR|Error|Traceback' | tail -3 | cut -c1-160)
  ln -sfn "$OLD" "$APP/current.new" && mv -Tf "$APP/current.new" "$APP/current"
  systemctl restart "$SVC"; sleep 6
  say "rollback=$(systemctl is-active "$SVC") -> $(basename "$(readlink -f "$APP/current")")"
  exit 1
fi
