#!/bin/bash
# a complete copy of the app at rev 29 (app29/) out of the checked rev-28 copy
set -e; cd /home/claude/agents/r29; PY=/home/claude/rig/venv/bin/python; O=/home/claude/agents/r28/app28; D=/home/claude/agents/r29/app29; mkdir -p new; $PY -B patch29.py $O new; python3 mk_patch4.py; python3 ui29.py
rm -rf /home/claude/agents/r29/app29; cp -a $O "$D"; cp new/mini.html new/wmini.py new/wmini_tr.py "$D/"; $PY -I new/patch_fix4.py "$D" | tail -1; cp /home/claude/fisk/engine/wfisk.py "$D/"; rm -rf "$D/wkgames/ui" "$D/wkgames/SUMS"; cp -r ui "$D/wkgames/ui"; G="$D/wkgames/fisk"; mkdir "$G"; cd /home/claude/fisk/web; cp --parents index.html base.css fisk.css ui.js tr.js app.js a/r.woff2 a/b.woff2 a/table.webp a/logo.webp a/s/*.mp3 "$G/"
cd "$G"; echo "f$(find . -type f ! -name VERSION | LC_ALL=C sort | xargs sha256sum | sha256sum | cut -c1-9)" > VERSION; find "$D" -name __pycache__ -type d -prune -exec rm -r {} +; echo "fisk page $(cat VERSION) $(du -sk . | cut -f1) kB"
