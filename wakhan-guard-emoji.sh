#!/usr/bin/env bash
# WAKHAN Guard — upload the approved 3D red premium emoji pack (94) THROUGH @WakhanGuardBot and switch the
# bot's icons to it. Runs on the Oracle server where the guard bot lives (/home/ubuntu/wakhan).
# Touches nothing but: the new sticker set, and data/icons.json (backed up first; the bot reloads it by itself,
# no restart). Token and owner id are read from the bot's own .env and are NEVER printed.
set -uo pipefail
BUNDLE_COMMIT=36c0ac3d675b1c97fa6f61afa0952246d5e97093
BUNDLE_SHA=f2045ba72cccbf0f7fe5912d89fd37367617423515d9be2d5dfea37344bc39a5
APP=/home/ubuntu/wakhan
Y=$'\e[1;33m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ -f "$APP/.env" ] || { say "FAIL no $APP/.env (is this the guard server?)"; exit 1; }
say "host=$(hostname) bot_service=$(systemctl is-active wakhan-guard)"

TMP=$(mktemp -d); trap 'rm -rf "$TMP"; finish' EXIT
curl --proto '=https' --tlsv1.2 -fsSL --max-time 120 -o "$TMP/e.tgz" \
  "https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App/$BUNDLE_COMMIT/guard-emoji3d.tgz" || { say "FAIL download"; exit 1; }
echo "$BUNDLE_SHA  $TMP/e.tgz" | sha256sum -c --quiet - || { say "FAIL sha256"; exit 1; }
tar xzf "$TMP/e.tgz" -C "$TMP" || { say "FAIL unpack"; exit 1; }
say "bundle=OK files=$(ls "$TMP/guard-emoji3d"/*.webm | wc -l)"

R=$(APP="$APP" SRC="$TMP/guard-emoji3d" python3 - <<'PY' 2>&1
import json, os, shutil, time, urllib.parse, urllib.request
app, src = os.environ["APP"], os.environ["SRC"]
env = {}
for l in open(os.path.join(app, ".env"), encoding="utf-8"):
    l = l.strip()
    if l.startswith("export "): l = l[7:]
    if "=" in l and not l.startswith("#"):
        k, v = l.split("=", 1); env[k.strip()] = v.strip().strip('"').strip("'")
TOK, OWNER = env.get("BOT_TOKEN", ""), env.get("OWNER_ID", "")
if not TOK or not OWNER:
    print("FAIL .env lacks BOT_TOKEN/OWNER_ID"); raise SystemExit
API = f"https://api.telegram.org/bot{TOK}/"

def call(method, fields=None, files=None, tries=4):
    for _ in range(tries):
        if files:
            bnd = "----wk%d" % time.time_ns(); body = b""
            for k, v in (fields or {}).items():
                body += f"--{bnd}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
            for k, (fn, data) in files.items():
                body += (f"--{bnd}\r\nContent-Disposition: form-data; name=\"{k}\"; filename=\"{fn}\"\r\n"
                         f"Content-Type: video/webm\r\n\r\n").encode() + data + b"\r\n"
            body += f"--{bnd}--\r\n".encode()
            req = urllib.request.Request(API + method, data=body, headers={"Content-Type": f"multipart/form-data; boundary={bnd}"})
        else:
            req = urllib.request.Request(API + method, data=urllib.parse.urlencode(fields or {}).encode())
        try:
            return json.loads(urllib.request.urlopen(req, timeout=60).read())
        except urllib.error.HTTPError as e:
            r = json.loads(e.read() or b"{}")
            wait = (r.get("parameters") or {}).get("retry_after")
            if wait:
                time.sleep(min(60, wait + 1)); continue
            return r
        except Exception as e:  # network
            time.sleep(3); last = {"ok": False, "description": type(e).__name__}
    return locals().get("last", {"ok": False, "description": "retries"})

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
order = json.load(open(os.path.join(src, "order.json")))
missing = [k for k in order if not os.path.isfile(os.path.join(src, k + ".webm"))]
if missing:
    print("FAIL missing files " + ",".join(missing)); raise SystemExit
me = call("getMe").get("result") or {}
if not me.get("username"):
    print("FAIL getMe"); raise SystemExit
name = f"wakhan_guard3d_by_{me['username']}".lower()
print(f"bot=@{me['username']} set={name}")
r = call("getStickerSet", {"name": name})
have = len((r.get("result") or {}).get("stickers") or []) if r.get("ok") else 0
todo = order[have:]
print(f"existing={have} to_upload={len(todo)}")

def up(k):
    data = open(os.path.join(src, k + ".webm"), "rb").read()
    r = call("uploadStickerFile", {"user_id": OWNER, "sticker_format": "video"}, {"sticker": (k + ".webm", data)})
    if not r.get("ok"):
        raise RuntimeError(f"upload {k}: {r.get('description', '')[:80]}")
    return {"sticker": r["result"]["file_id"], "format": "video", "emoji_list": [BASE.get(k, "🛡")]}

try:
    if have == 0:
        first = [up(k) for k in todo[:50]]
        r = call("createNewStickerSet", {"user_id": OWNER, "name": name, "title": "Wakhan Guard",
                                         "sticker_type": "custom_emoji", "stickers": json.dumps(first)})
        if not r.get("ok"):
            raise RuntimeError("create: " + r.get("description", "")[:100])
        todo = todo[50:]
    for k in todo:
        r = call("addStickerToSet", {"user_id": OWNER, "name": name, "sticker": json.dumps(up(k))})
        if not r.get("ok"):
            raise RuntimeError(f"add {k}: " + r.get("description", "")[:80])
        time.sleep(.3)
except RuntimeError as e:
    print("FAIL " + str(e) + " (run the same command again: it continues where it stopped)"); raise SystemExit

st = (call("getStickerSet", {"name": name}).get("result") or {}).get("stickers") or []
if len(st) < len(order):
    print(f"FAIL set has {len(st)} of {len(order)}"); raise SystemExit
ids = {k: s["custom_emoji_id"] for k, s in zip(order, st)}
print(f"uploaded={len(st)} link=https://t.me/addemoji/{name}")

# prove the owner's Premium lets the bot show custom emoji (text + button) before switching
r = call("sendMessage", {"chat_id": OWNER, "parse_mode": "HTML",
                         "text": f'<tg-emoji emoji-id="{ids["shield"]}">🛡</tg-emoji> محافظ واخان — آزمایش ایموجی',
                         "reply_markup": json.dumps({"inline_keyboard": [[{"text": "آزمایش", "callback_data": "noop",
                                                     "style": "danger", "icon_custom_emoji_id": ids["unban"]}]]})})
ok = r.get("ok") and any(e.get("type") == "custom_emoji" for e in (r["result"].get("entities") or []))
if r.get("ok"):
    call("deleteMessage", {"chat_id": OWNER, "message_id": r["result"]["message_id"]})
print("premium_test=" + ("OK" if ok else "NO " + str(r.get("description", ""))[:80]))
if not ok:
    print("icons=NOT switched (the bot keeps its old icons)"); raise SystemExit

# switch: merge into data/icons.json (keep keys we don't have; the bot reloads it on its own)
path = os.path.join(app, "data", "icons.json")
old = {}
if os.path.isfile(path):
    try:
        old = json.load(open(path))
    except Exception:
        old = {}
    shutil.copy2(path, path + ".bak-" + time.strftime("%Y%m%d-%H%M%S"))
ALIAS = {"diamond": "premium", "globe": "lang", "xmark": "no", "pulse": "stats", "user": "contact"}
new = dict(old)
new.update({k: str(v) for k, v in ids.items()})
new.update({a: str(ids[k]) for a, k in ALIAS.items()})
tmp = path + ".tmp"
json.dump(new, open(tmp, "w"), ensure_ascii=False, indent=1)
st0 = os.stat(os.path.dirname(path))
os.chown(tmp, st0.st_uid, st0.st_gid)
os.replace(tmp, path)
print(f"icons=switched keys={len(new)} (old had {len(old)}, backup kept)")
print("EMOJI_OK")
PY
)
while IFS= read -r l; do say "$(sed -E 's/[0-9]{6,12}:[A-Za-z0-9_-]{30,}/<redacted>/g' <<< "$l")"; done <<< "$R"
say "bot_service_after=$(systemctl is-active wakhan-guard)"
grep -q "EMOJI_OK" <<< "$R" || exit 1
