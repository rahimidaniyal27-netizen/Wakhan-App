# Wakhan Music 1.0.24: a link or a replied file becomes a voice message. Works in a copy of the live release, rolls back by itself.
set -uo pipefail; trap '' HUP
A=/opt/wakhan-musicbot; S=wakhan-musicbot; L=$A/logs/musicbot.log; NEW=$A/releases/core-48198eb9-p1; W=""
F="app/utils/netsafe.py app/utils/parse.py app/core/downloads.py app/handlers/commands.py app/i18n/dari.json"; V=app/core/voice.py
BASE=cfe7b2c2b858274b8319c2a780c03a379222da94879a6f427414b0b135175990
GOOD=5f07fa5db7c11ab04cf0e0d39064c8cd8c590a5c3e92b5bee7379cea126ec31e
out=(); say(){ out+=("$1"); }; no(){ say "FAIL $1"; exit 1; }
end(){ printf '\n\e[1;33m▼▼▼ از اینجا کپی کن ▼▼▼\e[0m\n'; printf '%s\n' "${out[@]}"; printf '\e[1;33m▲▲▲ تا اینجا ▲▲▲\e[0m\n'; [ -z "$W" ] || rm -rf "$W"; }
trap end EXIT
sum(){ (cd "$1" && cat $F $2 2>/dev/null | sha256sum | cut -c1-64); }
hide(){ cut -c1-160 | sed -E 's/[0-9]{6,}:[A-Za-z0-9_-]{30,}/<redacted>/g'; }
sw(){ ln -sfn "$1" $A/current.new && mv -Tf $A/current.new $A/current && systemctl restart $S; }
[ "$(id -u)" = 0 ] || no "run with sudo"
[ "$(hostname)" = ubuntu-4gb-fsn1-1 ] || no "wrong server ($(hostname)), this is for the music server"
[ -L $A/current ] && [ -x $A/venv4/bin/python ] || no "app layout"
OLD=$(readlink -f $A/current); say "old=$(basename "$OLD")"
[ "$(sum "$OLD" $V)" = $GOOD ] && { say "VOICE_LIVE already installed, bot=$(systemctl is-active $S)"; exit 0; }
[ "$(sum "$OLD" "")" = $BASE ] || no "live code is not 1.0.23 ($(cd "$OLD" && sha256sum $F | cut -c1-8 | tr '\n' ' ')), nothing changed"
W=$(mktemp -d /tmp/wkm124.XXXXXX) || { W=""; no "temp folder"; }
curl --proto '=https' --tlsv1.2 -fsSL --max-time 180 -o $W/b.tgz https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App/48198eb96472775700e82523908c33ccacf60967/musicbot-core.tgz
echo "b9090ed444c1072c55acc8238712a474f619d5c6d8da7941576faedffc011278  $W/b.tgz" | sha256sum -c --quiet - || no "download"
mkdir $W/x && tar xzf $W/b.tgz -C $W/x && rm -rf "$NEW" && cp -a "$OLD" "$NEW" || no "copy"
for f in $F $V; do cat $W/x/$f > $NEW/$f && chmod a+r $NEW/$f; done
sed -i 's/src, err = await bring(work)/src, err = await asyncio.wait_for(bring(work), getattr(self, "bring_max", 900))/' $NEW/app/core/downloads.py
sed -i 's/raise DownloadError(why(str(e)))/raise DownloadError("vo_failed" if why(str(e)) == "vo_site" and url not in str(e) else why(str(e)))/' $NEW/$V
[ "$(sum $NEW $V)" = $GOOD ] || { rm -rf $NEW; no "files"; }
PF=$(cd $NEW && sudo -u wkmusic env WKMUSIC_BASE=$A PYTHONDONTWRITEBYTECODE=1 timeout 300 $A/venv4/bin/python -u - <<'PY' 2>&1 | grep '^PF\|Error' | tail -6 | hide
import app.main, atexit, shutil, subprocess, tempfile, threading
from pathlib import Path
from app import config
from app.core import voice as V
from app.sources import youtube as yt
from app.utils.parse import parse_command as p, voice_args as va
ok = va(p("ویس 10 تا 40")[1]) == ("", 10, 40) and p("ویس بده") is None
c = config.load(); d = Path(tempfile.mkdtemp(dir=c.dl_dir)); atexit.register(shutil.rmtree, d, True); s = d / "a.mp3"
subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=d=60", str(s)], check=True, timeout=60)
print("PF cut=" + ("OK" if ok and V.encode(s, d, 10, 40)[1] == 30 else "FAIL"))
yt.configure(c.cookie_file, c.yt_pot_url, c.base / "cache" / "yt-dlp")
for n, u in (("youtube", "youtube.com/shorts/BGQWPY4IigY"), ("tiktok", "tiktok.com/@pokemonlife22/video/7059698374567611694"),
             ("instagram", "instagram.com/p/BA-pQFBG8HZ/"), ("facebook", "facebook.com/watch/?v=274175099429670")):
    w = d / n; w.mkdir(); e = threading.Event(); t = threading.Timer(50, e.set); t.daemon = True; t.start()
    try: r = "OK %ds" % V.encode(V.fetch("https://www." + u, w, str(c.deno), 0, 9, e), w, 0, 9, e)[1]
    except Exception as x: r = getattr(x, "key", type(x).__name__)
    print("PF %s=%s" % (n, r))
PY
)
while IFS= read -r l; do say "$l"; done <<< "$PF"
grep -q "cut=OK" <<< "$PF" || { rm -rf $NEW; no "test before the switch, nothing changed"; }
Z=$(stat -c %s $L 2>/dev/null || echo 0); new(){ tail -c +$((Z+1)) $L 2>/dev/null; }
back(){ trap '' INT TERM; sw "$OLD"; sleep 6; say "rollback=$(systemctl is-active $S) -> $(basename "$(readlink -f $A/current)")"; exit 1; }
trap 'say INTERRUPTED; back' INT TERM
sw $NEW; ok=0
for i in $(seq 45); do sleep 2; new | grep -q " started" && { ok=1; break; }; systemctl is-active --quiet $S || break; done; sleep 4
if [ $ok = 1 ] && systemctl is-active --quiet $S; then
  trap - INT TERM; say "bot=active errors=$(new | grep -cE 'ERROR|Traceback')"; say "VOICE_LIVE 1.0.24"
else
  say START_FAIL; while IFS= read -r l; do say "  $l"; done < <(new | grep -E 'Error|ERROR' | tail -3 | hide); back
fi
