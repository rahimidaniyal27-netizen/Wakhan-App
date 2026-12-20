#!/bin/bash
# Wakhan Music — link-preview branding: bot name, about text, description and profile photo (approved design).
# Uses the bot itself (Bot API), no secrets printed. Old texts + old photo are backed up first; if any text
# change fails, the old texts are restored automatically. The bot service is NOT restarted.
set -uo pipefail
APP=/opt/wakhan-musicbot
V4="$APP/venv4"
COMMIT=8cdd2cb5005db969e1632ee31e60b3397ace4e37
SHA=bbbf3003fd8aeb15a8a4db547690ba0b5ef9bc962909ad1d85e2877b2ba7790a
URL="https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App/$COMMIT/brand/profile.jpg"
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

TMP=$(mktemp -d); chmod 755 "$TMP"
curl -fsSL "$URL" -o "$TMP/profile.jpg" || { say "FAIL download"; rm -rf "$TMP"; exit 1; }
echo "$SHA  $TMP/profile.jpg" | sha256sum -c --quiet - || { say "FAIL sha256"; rm -rf "$TMP"; exit 1; }
chmod 644 "$TMP/profile.jpg"
BK="$APP/data/brand-backup-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$BK" && chown wkmusic "$BK"
say "backup_dir=$BK"

RES=$(cd "$APP/current" && sudo -u wkmusic env WKMUSIC_BASE="$APP" BRAND_PHOTO="$TMP/profile.jpg" BRAND_BK="$BK" \
      timeout 120 "$V4/bin/python" -u - <<'PY' 2>&1 | grep '^BR' | sed -E 's/[0-9]{6,}:[A-Za-z0-9_-]{30,}/<redacted>/g' | tail -14
import asyncio, json, os
import aiohttp
from app.config import load

cfg = load()
API = "https://api.telegram.org/bot" + cfg.bot_token + "/"
FILE = "https://api.telegram.org/file/bot" + cfg.bot_token + "/"
BK = os.environ["BRAND_BK"]
NAME = "Wakhan Music | واخان موزیک"
ABOUT = "پخش آهنگ و ویدیو در ویس‌چت گروپ با کیفیت اصلی · رادیوی هوشمند · دانلود · مینی‌اپ MusikPanel"
DESC = """واخان موزیک، پلیر ویس‌چت گروپ‌های شما

• پخش آهنگ و ویدیو با کیفیت اصلی، بدون فشرده‌سازی دوباره
• فرمان‌ها به زبان دری؛ کافی است بنویسید «پخش» و نام آهنگ
• رادیوی هوشمند: با پایان صف، آهنگ‌های مشابه ادامه پیدا می‌کنند
• دانلود آهنگ و ویدیو با کاور و مشخصات
• مینی‌اپ MusikPanel برای جستجو، پلی‌لیست و اشتراک

ربات را به گروپ اضافه کنید و بنویسید «پیکربندی پلیر»."""


async def call(s, method, payload=None, form=None):
    """-> (ok, result, error text). Never returns/prints the request URL (it holds the token)."""
    try:
        if form is not None:
            r = await s.post(API + method, data=form)
        else:
            r = await s.post(API + method, json=payload or {})
        j = await r.json()
        return bool(j.get("ok")), j.get("result"), str(j.get("description", ""))[:90]
    except Exception as e:  # noqa: BLE001
        return False, None, type(e).__name__


async def main():
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=40)) as s:
        ok, me, err = await call(s, "getMe")
        if not ok:
            print("BR getMe=FAIL " + err); return
        print("BR bot=@" + me.get("username", "?"))
        old = {}
        for m, k in (("getMyName", "name"), ("getMyShortDescription", "short_description"),
                     ("getMyDescription", "description")):
            ok, res, _ = await call(s, m)
            old[k] = (res or {}).get(k, "") if ok else ""
        with open(os.path.join(BK, "texts.json"), "w") as f:
            json.dump(old, f, ensure_ascii=False, indent=1)
        photo = "none"
        ok, res, _ = await call(s, "getUserProfilePhotos", {"user_id": me["id"], "limit": 1})
        if ok and res and res.get("photos"):
            big = res["photos"][0][-1]
            ok2, f, _ = await call(s, "getFile", {"file_id": big["file_id"]})
            if ok2 and f and f.get("file_path"):
                try:
                    async with s.get(FILE + f["file_path"]) as r:
                        data = await r.read()
                    with open(os.path.join(BK, "old-profile.jpg"), "wb") as fh:
                        fh.write(data)
                    photo = "saved"
                except Exception:  # noqa: BLE001
                    photo = "not saved"
        print(f"BR backup=OK old_name={old['name'][:40]!r} old_photo={photo}")

        done = {}
        for m, payload in (("setMyName", {"name": NAME}), ("setMyShortDescription", {"short_description": ABOUT}),
                           ("setMyDescription", {"description": DESC})):
            ok, _, err = await call(s, m, payload)
            done[m] = ok
            print(f"BR {m}={'OK' if ok else 'FAIL ' + err}")
        if not all(done.values()):
            await call(s, "setMyName", {"name": old["name"]})
            await call(s, "setMyShortDescription", {"short_description": old["short_description"]})
            await call(s, "setMyDescription", {"description": old["description"]})
            print("BR texts=ROLLED BACK (old texts restored)")
            return

        form = aiohttp.FormData()
        form.add_field("photo", json.dumps({"type": "static", "photo": "attach://pic"}))
        form.add_field("pic", open(os.environ["BRAND_PHOTO"], "rb"), filename="profile.jpg", content_type="image/jpeg")
        ok, _, err = await call(s, "setMyProfilePhoto", form=form)
        print(f"BR setMyProfilePhoto={'OK' if ok else 'FAIL ' + err}")

        ok, res, _ = await call(s, "getMyShortDescription")
        ok2, res2, _ = await call(s, "getMyName")
        good = (res or {}).get("short_description") == ABOUT and (res2 or {}).get("name") == NAME
        print("BR verify=" + ("OK" if good else "MISMATCH"))

asyncio.run(main())
PY
)
while IFS= read -r l; do say "$l"; done <<< "$RES"
rm -rf "$TMP"
if grep -q "BR verify=OK" <<< "$RES" && grep -q "BR setMyProfilePhoto=OK" <<< "$RES"; then
  say "${G}BRAND_OK — name, about, description and profile photo are live${N}"
elif grep -q "BR verify=OK" <<< "$RES"; then
  say "${Y}BRAND_TEXTS_OK — texts live; profile photo needs BotFather (see Claude)${N}"
else
  say "${R}BRAND_FAIL — see the BR lines above${N}"
  exit 1
fi
