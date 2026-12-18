#!/usr/bin/env bash
# Builds a SEPARATE venv (venv4) with py-tgcalls 4.0 rc + ntgcalls 4.0 rc and checks, WITHOUT touching
# the running bot, whether our local files would be sent without re-encoding (Opus/video passthrough).
# Nothing of the live bot changes: the service keeps using $APP/venv. No secrets printed.
set -uo pipefail
APP=/opt/wakhan-musicbot
Y=$'\e[1;33m'; N=$'\e[0m'
out=(); say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run as root"; exit 1; }
cd "$APP" || { say "FAIL no app"; exit 1; }
UV="$APP/bin/uv"; PY="$APP/venv/bin/python"
V4="$APP/venv4"
export UV_NO_CONFIG=1 UV_CACHE_DIR=/root/.cache/uv-wkmusic
say "live_venv=$($PY -c 'import pytgcalls,ntgcalls;print(pytgcalls.__version__, ntgcalls.__version__ if hasattr(ntgcalls,"__version__") else "?")' 2>&1 | tail -1)"

# 1) separate venv with the same packages, then the 4.0 pair
if [ ! -x "$V4/bin/python" ]; then
  "$UV" venv -q --python "$PY" "$V4" >/dev/null 2>&1 || { say "FAIL venv4 create"; exit 1; }
fi
REQ=$(mktemp); "$UV" pip freeze --python "$PY" 2>/dev/null | grep -viE '^(py-tgcalls|ntgcalls)=' > "$REQ"
chmod 644 "$REQ"
"$UV" pip install -q --python "$V4/bin/python" -r "$REQ" >/dev/null 2>&1 \
  || { say "FAIL copy deps"; rm -f "$REQ"; exit 1; }
rm -f "$REQ"
ERR=$("$UV" pip install -q --python "$V4/bin/python" --prerelease=allow \
  "py-tgcalls==4.0.0rc1" "ntgcalls>=4.0.0rc2,<5" 2>&1) || { say "FAIL install 4.0 rc: $(echo "$ERR" | tail -2 | cut -c1-160)"; exit 1; }
chown -R --reference="$APP/venv" "$V4"
say "venv4=OK"

# 2) passthrough check on files already in the cache (read-only)
A=$(ls -t "$APP"/cache/media/*.webm 2>/dev/null | head -1)
V=$(ls -t "$APP"/cache/media/*.vid 2>/dev/null | head -1)
R=$(cd "$APP/current" && sudo -u wkmusic timeout 90 "$V4/bin/python" -u - "$A" "$V" <<'PY' 2>&1 | grep -v '^WARNING' | tail -14
import asyncio, sys
import ntgcalls, pytgcalls
from pytgcalls.types import MediaStream, AudioQuality, VideoQuality
print("v4", pytgcalls.__version__, getattr(ntgcalls, "__version__", "?"))
print("AQ HIGH", AudioQuality.HIGH.value, "STUDIO", AudioQuality.STUDIO.value)
a, v = sys.argv[1], sys.argv[2]
async def go():
    if a:
        s = MediaStream(a, AudioQuality.HIGH, video_flags=MediaStream.Flags.IGNORE)
        await s.check_stream()
        m = s.microphone
        print("AUDIO", m.media_source.name, m.format.name, "passthrough" if m.media_source.name == "FILE" or m.format.name == "OGG" else "re-encode")
        s2 = MediaStream(a, AudioQuality.HIGH, video_flags=MediaStream.Flags.IGNORE,
                         ffmpeg_parameters='--audio -atmid -af "volume=3dB"')
        await s2.check_stream()
        print("AUDIO+gain", s2.microphone.media_source.name, s2.microphone.format.name)
    else:
        print("AUDIO no cached webm")
    if v and a:
        s = MediaStream(v, AudioQuality.HIGH, VideoQuality.FHD_1080p, audio_path=a)
        await s.check_stream()
        c = s.camera
        print("VIDEO", c.media_source.name, c.format.name, f"{s._video_parameters.width}x{s._video_parameters.height}")
    else:
        print("VIDEO no cached file")
asyncio.run(go())
PY
)
while IFS= read -r l; do say "$l"; done <<< "$R"
say "live bot untouched: $(systemctl is-active wakhan-musicbot) $(basename "$(readlink -f "$APP/current")")"
