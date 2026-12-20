"""Point every automatic custom emoji of the bot (wbrand_map.json: 'named' + 'emoji') at the new 3D pack
(wakhan_guard3d_by_<bot>); emoji the new pack does not have fall back to normal emoji (the old pack is no longer used).
Usage: wkbrand_fix.py APP_DIR [--check] -> BRAND_OK ... / BRAND_FAIL"""
import json, os, sys, time, urllib.request

APP = sys.argv[1]
CHECK = "--check" in sys.argv
BASE = {"wakhan": "🛡", "shield": "🛡", "guard": "🛡", "star": "⭐", "crown": "👑", "approved": "✅", "bot": "🤖", "group": "👥",
        "ban": "⛔", "unban": "✅", "kick": "🚪", "welcome": "👋", "mute": "🔇", "unmute": "🔊", "warn": "⚠", "unwarn": "✅",
        "ok": "✅", "no": "❌", "undo": "↩", "purge": "🧹", "pin": "📌", "trash": "🗑", "info": "ℹ", "id": "🆔", "help": "❓",
        "report": "🚩", "user_add": "➕", "user_remove": "➖", "antiporn": "🔞", "adult": "🔞", "eye": "👁", "captcha": "🔢",
        "flood": "🌊", "spam": "📧", "fingerprint": "🔍", "alert": "🚨", "lock": "🔒", "unlock": "🔓", "key": "🔑",
        "night": "🌙", "slow": "🐢", "filter": "🚫", "link": "🔗", "channel": "📢", "forward": "↪", "mention": "📧",
        "hashtag": "#⃣", "phone": "📞", "photo": "🖼", "video": "🎬", "gif": "🎞", "sticker": "🃏", "voice": "🎤",
        "file": "📄", "album": "🖼", "spoiler": "🫣", "location": "📍", "contact": "👤", "poll": "📊", "game": "🎲",
        "emoji": "😀", "text": "🔤", "music": "🎵", "rules": "📜", "note": "📝", "log": "🗒", "megaphone": "📣",
        "settings": "⚙", "lang": "🌐", "time": "⏳", "calendar": "📅", "stats": "📊", "chart": "📈", "search": "🔍",
        "copy": "📋", "refresh": "🔄", "bell": "🔔", "premium": "💎", "credit": "🪙", "card": "💳", "gift": "🎁",
        "heart": "❤", "fire": "🔥", "ai": "✨", "mafia": "🎩", "home": "🏠", "apps": "📱", "plus": "➕", "back": "🔙",
        "headset": "🎧", "bolt": "⚡", "lifebuoy": "🛟", "chat": "💬", "check": "✅"}
ALIAS = {"diamond": "premium", "globe": "lang", "xmark": "no", "pulse": "stats", "user": "contact", "book": "rules",
         "clock": "time", "coin": "credit", "trophy": "star", "sultan": "crown", "queen": "crown", "emperor": "crown",
         "image": "photo", "cards": "card", "download": "file", "smile": "emoji", "eyeoff": "spoiler", "users": "group",
         "team": "group", "warning": "warn", "delete": "trash", "close": "no", "done": "check", "money": "credit"}
# a few emoji that should show a specific icon (the first icon listed for an emoji wins otherwise)
PREFER = {"🛡": "shield", "✅": "check", "📊": "stats", "🔍": "search", "📧": "mention", "🔞": "antiporn", "🖼": "photo"}

tok = ""
for line in open(os.path.join(APP, ".env"), encoding="utf-8"):
    if line.startswith("BOT_TOKEN="):
        tok = line.split("=", 1)[1].strip().strip('"').strip("'")


def api(method, **params):
    data = json.dumps(params).encode()
    req = urllib.request.Request("http://127.0.0.1:8081/bot%s/%s" % (tok, method), data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())


me = api("getMe")["result"]["username"]
setname = ("wakhan_guard3d_by_%s" % me).lower()
st = api("getStickerSet", name=setname)
if not st.get("ok"):
    print("BRAND_FAIL new pack %s not found" % setname); raise SystemExit(1)
pack_ids = {s["custom_emoji_id"] for s in st["result"]["stickers"] if s.get("custom_emoji_id")}
icons = json.load(open(os.path.join(APP, "data", "icons.json"), encoding="utf-8"))
new = {k: str(icons[k]) for k in BASE if str(icons.get(k, "")) in pack_ids}
for a, k in ALIAS.items():
    if k in new:
        new.setdefault(a, new[k])
path = os.path.join(APP, "wbrand_map.json")
old = json.load(open(path, encoding="utf-8")) if os.path.isfile(path) else {}
if CHECK:
    named = old.get("named", {})
    oldp = [k for k, v in named.items() if str(v) not in pack_ids]
    print("BRAND_CHECK pack=%s pack_icons=%d mapped=%d named=%d named_old_pack=%d emoji=%d emoji_old_pack=%d" % (
        setname, len(pack_ids), len(new), len(named), len(oldp), len(old.get("emoji", {})),
        sum(1 for v in old.get("emoji", {}).values() if str(v) not in pack_ids)))
    raise SystemExit
if len(new) < 60:
    print("BRAND_FAIL only %d icons of the new pack found in data/icons.json" % len(new)); raise SystemExit(1)
emoji = {}
for e, k in PREFER.items():
    if k in new:
        emoji[e] = new[k]
for k, e in BASE.items():
    if k in new:
        emoji.setdefault(e, new[k])
for e in list(emoji):                           # with and without the emoji variation selector
    emoji.setdefault(e + "\ufe0f" if not e.endswith("\ufe0f") else e[:-1], emoji[e])
named = dict(new)
dropped_named = [k for k in old.get("named", {}) if k not in named]
dropped_emoji = [e for e in old.get("emoji", {}) if e not in emoji]
out = dict(old)
out.update(named=named, emoji=emoji, set_name=setname, version=int(old.get("version", 7)) + 1,
           style_id="guard3d", content_sha256="guard3d-%d" % int(time.time()))
tmp = path + ".new"
json.dump(out, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
os.replace(tmp, path)
# the button icons (data/icons.json): keep only the new pack, plus the aliases
ipath = os.path.join(APP, "data", "icons.json")
clean = {k: v for k, v in icons.items() if str(v) in pack_ids}
clean.update(new)
dropped_icons = [k for k in icons if k not in clean]
json.dump(clean, open(ipath + ".new", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
os.replace(ipath + ".new", ipath)
print("BRAND_OK named=%d emoji=%d buttons=%d (old pack removed: named %d, emoji %d, buttons %d -> normal emoji)" % (
    len(named), len(emoji), len(clean), len(dropped_named), len(dropped_emoji), len(dropped_icons)))
