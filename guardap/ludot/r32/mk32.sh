#!/bin/bash
# a complete copy of the app at rev 32 (app32/) out of the checked rev-31 copy: the ludo gets a table of our own; of the Wakhan app only the game itself is left
set -e; cd /home/claude/agents/r32; PY=/home/claude/rig/venv/bin/python; O=/home/claude/agents/r31/app31; D=/home/claude/agents/r32/app32; mkdir -p new
python3 /home/claude/ludot/mk_web.py | tail -1; $PY -B patch32.py $O new | tail -1
rm -rf /home/claude/agents/r32/app32; cp -a $O "$D"; cp new/mini.html new/wmini.py new/wludo.py /home/claude/ludot/engine/wludot.py "$D/"
G="$D/wkgames/ludo"; cp new/ludo/host.js "$G/host.js"; cp new/ludo/games-ui/app.js "$G/games-ui/app.js"; rm -f "$G/poll.js"      # poll.js stands inside host.js now
cd /home/claude/ludot/web; cp --parents index.html base.css ludo.css ui.js tr.js app.js a/r.woff2 a/b.woff2 a/table.webp a/logo.webp a/s/*.mp3 "$G/"
cd "$G"; echo "l$(find . -type f ! -name VERSION | LC_ALL=C sort | xargs sha256sum | sha256sum | cut -c1-9)" > VERSION; echo "ludo page $(cat VERSION) $(du -sk . | cut -f1) kB"
# quiz and word: on a narrow phone a long name pushed the waiting room, the watchers' boards and the result card out of the screen; Latin names lost their beginning in the result list
python3 /home/claude/partyg/mk_web.py | tail -2
for k in quiz word; do G="$D/wkgames/$k"; cd /home/claude/partyg/web/$k; cp --parents index.html base.css party.css ui.js tr.js app.js a/r.woff2 a/b.woff2 a/table.webp a/logo.webp a/s/*.mp3 "$G/"; cd "$G"; echo "${k:0:1}$(find . -type f ! -name VERSION | LC_ALL=C sort | xargs sha256sum | sha256sum | cut -c1-9)" > VERSION; echo "$k page $(cat VERSION) $(du -sk . | cut -f1) kB"; done
rm -f "$D/wkgames/SUMS"; find "$D" -name __pycache__ -type d -prune -exec rm -r {} +
