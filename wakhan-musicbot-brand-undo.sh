#!/bin/bash
# Wakhan Music — UNDO the link-preview branding: restore the bot's previous name, about text, description and
# profile photo from the backup that brand1 made. No secrets printed; the bot service is NOT restarted.
set -uo pipefail
APP=/opt/wakhan-musicbot
V4="$APP/venv4"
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
[ -x "$V4/bin/python" ] && [ -d "$APP/current" ] || { say "FAIL bot install not found"; exit 1; }

BK=$(ls -d "$APP"/data/brand-backup-* 2>/dev/null | sort | head -1)
[ -n "$BK" ] && [ -f "$BK/texts.json" ] || { say "FAIL no brand backup found"; exit 1; }
say "restore_from=$BK"
RES=$(cd "$APP/current" && sudo -u wkmusic env WKMUSIC_BASE="$APP" BRAND_BK="$BK" \
      timeout 120 "$V4/bin/python" -u - <<'PY' 2>&1 | grep '^BR' | sed -E 's/[0-9]{6,}:[A-Za-z0-9_-]{30,}/<redacted>/g' | tail -10
import asyncio, json, os
import aiohttp
from app.config import load

cfg = load()
API = "https://api.telegram.org/bot" + cfg.bot_token + "/"
BK = os.environ["BRAND_BK"]
old = json.load(open(os.path.join(BK, "texts.json")))


async def call(s, method, payload=None, form=None):
    try:
        r = await (s.post(API + method, data=form) if form is not None else s.post(API + method, json=payload or {}))
        j = await r.json()
        return bool(j.get("ok")), j.get("result"), str(j.get("description", ""))[:90]
    except Exception as e:  # noqa: BLE001
        return False, None, type(e).__name__


async def main():
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=40)) as s:
        for m, payload in (("setMyName", {"name": old.get("name", "")}),
                           ("setMyShortDescription", {"short_description": old.get("short_description", "")}),
                           ("setMyDescription", {"description": old.get("description", "")})):
            ok, _, err = await call(s, m, payload)
            print(f"BR {m}={'OK' if ok else 'FAIL ' + err}")
        pic = os.path.join(BK, "old-profile.jpg")
        if os.path.isfile(pic):
            form = aiohttp.FormData()
            form.add_field("photo", json.dumps({"type": "static", "photo": "attach://pic"}))
            form.add_field("pic", open(pic, "rb"), filename="profile.jpg", content_type="image/jpeg")
            ok, _, err = await call(s, "setMyProfilePhoto", form=form)
            print(f"BR photo_restored={'OK' if ok else 'FAIL ' + err}")
        else:
            ok, _, err = await call(s, "removeMyProfilePhoto")
            print(f"BR photo_removed={'OK' if ok else 'FAIL ' + err}")
        ok, res, _ = await call(s, "getMyName")
        print("BR verify=" + ("OK" if ok and (res or {}).get("name") == old.get("name", "") else "MISMATCH"))

asyncio.run(main())
PY
)
while IFS= read -r l; do say "$l"; done <<< "$RES"
if grep -q "BR verify=OK" <<< "$RES" && ! grep -q "=FAIL" <<< "$RES"; then
  say "${G}BRAND_RESTORED — old name, texts and photo are back${N}"
else
  say "${R}BRAND_RESTORE_INCOMPLETE — see the BR lines above${N}"
fi
