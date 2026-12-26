#!/bin/bash
# a complete copy of the app at rev 31 (app31/) out of the checked rev-30 copy
set -e; cd /home/claude/agents/r31; PY=/home/claude/rig/venv/bin/python; O=/home/claude/agents/r30/app30; D=/home/claude/agents/r31/app31; mkdir -p new; python3 /home/claude/partyg/mk_data.py | tail -1; python3 /home/claude/partyg/mk_web.py; $PY -B patch31.py $O new; python3 mk_patch6.py; python3 ui31.py
rm -rf /home/claude/agents/r31/app31; cp -a $O "$D"; cp new/mini.html new/wmini.py new/wmini_tr.py "$D/"; $PY -I new/patch_fix6.py "$D" | tail -1; cp /home/claude/partyg/engine/{wparty.py,wparty_data.py,wquiz.py,wword.py} "$D/"; rm -rf "$D/wkgames/ui" "$D/wkgames/SUMS"; cp -r ui "$D/wkgames/ui"
for k in quiz word; do G="$D/wkgames/$k"; mkdir "$G"; cd /home/claude/partyg/web/$k; cp --parents index.html base.css party.css ui.js tr.js app.js a/r.woff2 a/b.woff2 a/table.webp a/logo.webp a/s/*.mp3 "$G/"; cd "$G"; echo "${k:0:1}$(find . -type f ! -name VERSION | LC_ALL=C sort | xargs sha256sum | sha256sum | cut -c1-9)" > VERSION; echo "$k page $(cat VERSION) $(du -sk . | cut -f1) kB"; done
find "$D" -name __pycache__ -type d -prune -exec rm -r {} +
