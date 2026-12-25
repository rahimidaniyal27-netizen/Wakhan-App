#!/bin/bash
# a complete copy of the app at rev 27, made from the checked rev-26 copy
set -e
cd /home/claude/ludo/r27; PY=/home/claude/rig/venv/bin/python; D=/home/claude/ludo/r27/app27
mkdir -p new; $PY patch27.py /home/claude/agents/fix26/app26 new; $PY mk_patch.py; find new -name __pycache__ -type d -prune -exec rm -r {} +
case "$D" in /home/claude/ludo/r27/app27) rm -rf /home/claude/ludo/r27/app27;; esac
cp -a /home/claude/agents/fix26/app26 "$D"; cp new/mini.html new/wmini.py new/wmini_tr.py "$D/"
$PY -I new/patch_fix2.py "$D"
cp ../port/wludo.py "$D/"; mkdir -p "$D/wkludo" "$D/wkgames"; cp ../port/wkludo/*.py "$D/wkludo/"; cp -rL ../port/web "$D/wkgames/ludo"; cp -rL ../port/ui "$D/wkgames/ui"; rm -f "$D"/data/wkludo.db*
du -sh "$D/wkgames"
