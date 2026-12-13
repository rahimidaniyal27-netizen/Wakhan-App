#!/usr/bin/env bash
# WAKHAN — read only (Wakhan library, step 0): where the music routes live, how sources are mixed (SoundCloud),
# the shape of a chart item and of resolve, ffmpeg, free disk, upload size limit, tier helper, sign-in wrapper.
# Changes nothing. Prints no keys, tokens or settings values.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
X='--include=*.py --exclude-dir=venv --exclude-dir=.venv --exclude-dir=node_modules --exclude-dir=__pycache__'
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
cd "$A" || { echo "no app folder"; exit 1; }
echo "## shop $(sha256sum wakhan_shop.py | cut -c1-16) · me $(sha256sum wakhan_me.py | cut -c1-16) · app $(sha256sum wakhan_app.py 2>/dev/null | cut -c1-16)"
echo "## music route files:"; grep -rln $X "api/app/music" . | head -8
M=$(grep -rln $X "'/api/app/music'+path\|/api/app/music/chart" . | head -1); D=$(dirname "$M")
echo "## music package: $D :: $(ls "$D" | tr '\n' ' ')"
for f in "$D"/*.py; do echo "## $(basename "$f") $(wc -l < "$f") lines, soundcloud x$(grep -ci soundcloud "$f"), audius x$(grep -ci audius "$f"), youtube x$(grep -ci youtube "$f")"; done
echo "## catalog():"; grep -n "def catalog" -A22 "$D"/discovery.py 2>/dev/null | cut -c1-170
echo "## provider list:"; grep -n -i "PROVIDERS\s*=\|providers\s*=\|self\.providers\|def providers\|enabled" "$D"/*.py | cut -c1-170 | head -15
echo "## item builder (keys):"; grep -n "dict(id=\|'id':\|\"id\":" "$D"/providers.py "$D"/discovery.py 2>/dev/null | cut -c1-200 | head -8
echo "## resolve():"; grep -n "async def resolve" -A14 "$D"/discovery.py 2>/dev/null | cut -c1-170
echo "## install hook:"; grep -rn $X "wakhan_music\b\|from wakhan_music\|import wakhan_music" . | grep -v "^$D" | cut -c1-170 | head -5
echo "## ffmpeg: $(command -v ffmpeg || echo none) $(ffmpeg -version 2>/dev/null | head -1 | cut -c1-60) · ffprobe: $(command -v ffprobe || echo none)"
echo "## disk: $(df -h "$A" | tail -1 | awk '{print $4" free of "$2}') · data folder: $(du -sh "$A/data" 2>/dev/null | cut -f1)"
echo "## upload limit:"; grep -rn $X "client_max_size" wakhan_app.py wakhan_me.py 2>/dev/null | cut -c1-150 | head -4
echo "## tiers:"; grep -rn $X "WKT_TIERS\s*\]\?\s*=\|\['WKT_TIERS'\]\s*=" . | cut -c1-150 | head -3
echo "## me.handler:"; grep -n "    def handler" -A14 wakhan_me.py | cut -c1-160
echo "## db paths:"; grep -n "sqlite3.connect" wakhan_me.py wakhan_app.py 2>/dev/null | cut -c1-150 | head -4
echo "## namespace paths:"; grep -n "'WEB'\]\s*=\|'CACHE'\]\s*=\|WEB\s*=\|CACHE\s*=" wakhan_app.py 2>/dev/null | cut -c1-150 | head -4
echo "## cpu $(nproc) · ram $(free -m | awk '/Mem/{print $7" MB free of "$2}')"
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
