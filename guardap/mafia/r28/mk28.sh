#!/bin/bash
# mk28.sh [WMAFIA.PY] [FOLDER OF THE PAGE]: a complete copy of the app at rev 28 (app28/), made from the checked rev-27 copy.
# Without arguments: the server as it is in the workshop of the engine, and the STUB page (mkpub.py refuses to pin that one to a commit).
# The page's VERSION is always made here, from its content. It stops when the page has a file that game_file() in wmini.py would not deliver.
set -e
cd /home/claude/agents/r28; PY=/home/claude/rig/venv/bin/python; D=/home/claude/agents/r28/app28; O=/home/claude/ludo/r27/app27; SRV=${1:-/home/claude/mafia/engine/wmafia.py}; WEB=${2:-stub/mafia}
[ -f "$SRV" ] && [ -f "$WEB/index.html" ] || { echo "no $SRV or no $WEB/index.html"; exit 1; }
mkdir -p new; $PY -B patch28.py $O new; python3 mk_patch.py; python3 ui28.py $O/wkgames/ui ui
rm -rf /home/claude/agents/r28/app28; cp -a $O "$D"; cp new/mini.html new/wmini.py new/wmini_tr.py "$D/"; $PY -I new/patch_fix3.py "$D"
cp "$SRV" "$D/wmafia.py"; rm -rf "$D/wkgames/ui"; cp -r ui "$D/wkgames/ui"; mkdir "$D/wkgames/mafia"; cp -rL "$WEB/." "$D/wkgames/mafia/"; rm -f "$D/wkgames/SUMS" "$D"/data/wkludo.db* "$D"/data/wmafia.json*
$PY -B - "$D" <<'P'
import hashlib, os, sys; sys.path.insert(0, sys.argv[1]); R = os.path.join(sys.argv[1], 'wkgames/mafia'); import re
ct = set(re.findall(r'"(\w+)": "', re.search(r'GAMES_CT = \{(.*?)\}', open(os.path.join(sys.argv[1], 'wmini.py'), encoding='utf-8').read(), re.S)[1])); H = hashlib.sha256(); n = size = 0; bad = []
for r, ds, fs in os.walk(R):
    ds.sort()
    for f in sorted(fs):
        p = os.path.join(r, f); q = os.path.relpath(p, R)
        if q == 'VERSION': continue
        b = open(p, 'rb').read(); H.update(q.encode() + b); n += 1; size += len(b)
        if f.rsplit('.', 1)[-1] not in ct or f.startswith('.') or re.search(r'[^\w./-]', q): bad.append(q)
if bad: sys.exit('these files of the page would not be delivered (kinds: %s): %s' % (' '.join(sorted(ct)), bad[:8]))
v = 'm' + H.hexdigest()[:9]; open(R + '/VERSION', 'w').write(v); print('mafia page', v, n, 'files', size // 1024, 'kB')
P
find "$D" -name __pycache__ -type d -prune -exec rm -r {} +; echo "engine: $SRV $(sha256sum < "$SRV" | cut -c1-12), page: $WEB, games $(du -sh "$D/wkgames" | cut -f1)"
