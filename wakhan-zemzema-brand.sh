#!/usr/bin/env bash
# WAKHAN — @ZemZemaBot brand: (1) code rev 19 (buttons with the «زمزی» icons) for both bots, backup + auto rollback;
# (2) upload the 16-emoji «زمزی» pack THROUGH @ZemZemaBot and save the ids in data/zz_icons.json;
# (3) profile: picture, name, about, description, commands. Token and owner id are read on the server, never printed.
set -uo pipefail
trap '' HUP
APP=/home/ubuntu/wakhan
SVC=wakhan-guard
ZSVC=wakhan-zemzema
RAW=https://raw.githubusercontent.com/rahimidaniyal27-netizen/Wakhan-App
CODE_COMMIT=e4d8df7c3dd3c13d7191c58f0276f60905f9e97b
SHA_MOD=e6147c201681b4f727ab37e81b9a06e6f5bf501e4feed4c2e4505ff700cc3328
SHA_ZZ=80dcd9bddbc51bdcd1d2965208f6fe0f459eff3f195e1f3d73e710b535af9c7a
SHA_TGZ=f1805c909aa1263a9bfa7dfa82b0f3508417b57fce11b9a45bbd098a7ef69d4f
Y=$'\e[1;33m'; G=$'\e[1;32m'; R=$'\e[1;31m'; N=$'\e[0m'
out=()
say(){ out+=("$1"); }
finish(){ echo; echo "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"; printf '%s\n' "${out[@]}"; echo "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; }
trap finish EXIT
[ "$(id -u)" = 0 ] || { say "FAIL run with sudo"; exit 1; }
[ "$(hostname)" = afg-vpn-vcn ] || { say "FAIL wrong server ($(hostname))"; exit 1; }
PY="$APP/venv/bin/python"; OWN=$(stat -c '%U:%G' "$APP/bot.py"); U=${OWN%%:*}
[ -s "$APP/zemzema.token" ] || { say "FAIL zemzema.token missing (run wakhan-zemzema.sh first)"; exit 1; }
say "host=$(hostname) guard=$(systemctl is-active $SVC) zemzema=$(systemctl is-active $ZSVC)"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"; finish' EXIT
get(){ curl --proto '=https' --tlsv1.2 -fsSL --max-time 180 -o "$2" "$RAW/$CODE_COMMIT/$1" && echo "$3  $2" | sha256sum -c --quiet -; }
get guardap/wnajwa.py "$TMP/wnajwa.py" "$SHA_MOD" && get guardap/zemzema.py "$TMP/zemzema.py" "$SHA_ZZ" \
  && get zemzema-emoji.tgz "$TMP/e.tgz" "$SHA_TGZ" || { say "FAIL download/sha — nothing changed"; exit 1; }
tar xzf "$TMP/e.tgz" -C "$TMP" || { say "FAIL unpack"; exit 1; }
say "bundle=OK emoji=$(ls "$TMP/zemzema-emoji"/*.webm | wc -l)"

# ---------- 1. code ----------
mkdir -p "$TMP/stage" && cp -a "$APP"/*.py "$TMP/stage/" && cp "$TMP/wnajwa.py" "$TMP/zemzema.py" "$TMP/stage/"
chown -R "$OWN" "$TMP"
PF=$(cd "$TMP/stage" && sudo -u "$U" timeout 60 "$PY" -c 'import py_compile,sys
for f in ("bot.py","wnajwa.py","zemzema.py"): py_compile.compile(f, doraise=True)
sys.path.insert(0,".");import wnajwa;print("PF compile=OK rev=%d" % wnajwa.NAJWA_REV)' 2>&1 | grep "^PF")
say "$PF"; grep -q "PF compile=OK rev=19" <<< "$PF" || { say "${R}PREFLIGHT_FAIL — nothing changed${N}"; exit 1; }
TS=$(date +%Y%m%d-%H%M%S); BK="$APP/backup-brand-$TS"; mkdir -p "$BK"; cp -a "$APP/wnajwa.py" "$APP/zemzema.py" "$BK/"
[ -f "$APP/data/zz_icons.json" ] && cp -a "$APP/data/zz_icons.json" "$BK/"
if [ "$(sha256sum < "$APP/wnajwa.py")" != "$(sha256sum < "$TMP/wnajwa.py")" ] || [ "$(sha256sum < "$APP/zemzema.py")" != "$(sha256sum < "$TMP/zemzema.py")" ]; then
  install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/wnajwa.py" "$APP/wnajwa.py"
  install -o "$U" -g "${OWN##*:}" -m 644 "$TMP/stage/zemzema.py" "$APP/zemzema.py"
  SINCE=$(date '+%Y-%m-%d %H:%M:%S')
  systemctl restart "$SVC"; systemctl restart "$ZSVC"
  ok=0; zok=0
  for i in $(seq 1 45); do
    sleep 2
    grep -q "Run polling for bot" <<< "$(journalctl -u "$SVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)" && ok=1
    grep -q "zemzema up as" <<< "$(journalctl -u "$ZSVC" --since "$SINCE" --no-pager -o cat 2>/dev/null)" && zok=1
    [ $ok = 1 ] && [ $zok = 1 ] && break
  done
  sleep 4
  TB=$(journalctl -u "$SVC" -u "$ZSVC" --since "$SINCE" --no-pager -o cat 2>/dev/null | grep -c Traceback)
  if ! { [ $ok = 1 ] && [ $zok = 1 ] && [ "$TB" = 0 ]; }; then
    say "${R}START_FAIL -> ROLLBACK${N} (guard=$ok zemzema=$zok tracebacks=$TB)"
    journalctl -u "$SVC" -u "$ZSVC" --since "$SINCE" --no-pager -o cat | grep -E "Error|Traceback" | tail -4 | sed -E 's/[0-9]{5,15}:[A-Za-z0-9_-]{30,}/<redacted>/g' | cut -c1-160 | while IFS= read -r l; do say "  $l"; done
    cp -a "$BK/wnajwa.py" "$BK/zemzema.py" "$APP/"; systemctl restart "$SVC"; systemctl restart "$ZSVC"; sleep 8
    say "rollback=$(systemctl is-active $SVC)/$(systemctl is-active $ZSVC) (old files restored)"; exit 1
  fi
  say "code=rev19 guard=$(systemctl is-active $SVC) zemzema=$(systemctl is-active $ZSVC)"
else
  say "code=already rev19"
fi

# ---------- 2+3. emoji pack + profile (through @ZemZemaBot) ----------
RES=$(cd "$APP" && APP="$APP" SRC="$TMP/zemzema-emoji" sudo -u "$U" -E "$PY" - <<'PY' 2>&1
import json, os, time, urllib.parse, urllib.request
app, src = os.environ["APP"], os.environ["SRC"]
TOK = open(os.path.join(app, "zemzema.token")).read().strip()
OWNER = next((l.split("=", 1)[1].strip().strip('"\'') for l in open(os.path.join(app, ".env"), encoding="utf-8") if l.startswith("OWNER_ID=")), "")
if not OWNER:
    print("FAIL .env lacks OWNER_ID"); raise SystemExit
API = "https://api.telegram.org/bot%s/" % TOK

def call(method, fields=None, files=None, tries=4):
    last = {"ok": False, "description": "retries"}
    for _ in range(tries):
        if files:
            bnd = "----wk%d" % time.time_ns(); body = b""
            for k, v in (fields or {}).items():
                body += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (bnd, k, v)).encode()
            for k, (fn, data, ct) in files.items():
                body += ("--%s\r\nContent-Disposition: form-data; name=\"%s\"; filename=\"%s\"\r\nContent-Type: %s\r\n\r\n" % (bnd, k, fn, ct)).encode() + data + b"\r\n"
            body += ("--%s--\r\n" % bnd).encode()
            req = urllib.request.Request(API + method, data=body, headers={"Content-Type": "multipart/form-data; boundary=" + bnd})
        else:
            req = urllib.request.Request(API + method, data=urllib.parse.urlencode(fields or {}).encode())
        try:
            return json.loads(urllib.request.urlopen(req, timeout=90).read())
        except urllib.error.HTTPError as e:
            r = json.loads(e.read() or b"{}")
            wait = (r.get("parameters") or {}).get("retry_after")
            if wait:
                time.sleep(min(60, wait + 1)); continue
            return r
        except Exception as e:
            time.sleep(3); last = {"ok": False, "description": type(e).__name__}
    return last

BASE = {"zemzema": "🤫", "sealed": "🔒", "opened": "🔓", "sent": "✈️", "inbox": "📥", "once": "🔥", "timer": "⏳", "nosy": "👀",
        "trash": "🗑", "reply": "↩️", "check": "✅", "request": "🔔", "stats": "📊", "help": "❓", "heart": "❤️", "star": "⭐"}
order = json.load(open(os.path.join(src, "order.json")))
me = call("getMe").get("result") or {}
if not me.get("username"):
    print("FAIL getMe"); raise SystemExit
name = ("zemzi_by_%s" % me["username"]).lower()
print("bot=@%s set=%s" % (me["username"], name))
r = call("getStickerSet", {"name": name})
have = len((r.get("result") or {}).get("stickers") or []) if r.get("ok") else 0
todo = order[have:]
print("existing=%d to_upload=%d" % (have, len(todo)))

def up(k):
    data = open(os.path.join(src, k + ".webm"), "rb").read()
    r = call("uploadStickerFile", {"user_id": OWNER, "sticker_format": "video"}, {"sticker": (k + ".webm", data, "video/webm")})
    if not r.get("ok"):
        raise RuntimeError("upload %s: %s" % (k, r.get("description", "")[:80]))
    return {"sticker": r["result"]["file_id"], "format": "video", "emoji_list": [BASE.get(k, "🤫")]}
try:
    if have == 0:
        first = [up(k) for k in todo]
        r = call("createNewStickerSet", {"user_id": OWNER, "name": name, "title": "زمزی 🤫", "sticker_type": "custom_emoji", "stickers": json.dumps(first)})
        if not r.get("ok"):
            raise RuntimeError("create: " + r.get("description", "")[:100])
    else:
        for k in todo:
            r = call("addStickerToSet", {"user_id": OWNER, "name": name, "sticker": json.dumps(up(k))})
            if not r.get("ok"):
                raise RuntimeError("add %s: %s" % (k, r.get("description", "")[:80]))
            time.sleep(.3)
except RuntimeError as e:
    print("FAIL " + str(e) + " (run the same command again: it continues where it stopped)"); raise SystemExit
st = (call("getStickerSet", {"name": name}).get("result") or {}).get("stickers") or []
if len(st) < len(order):
    print("FAIL set has %d of %d" % (len(st), len(order))); raise SystemExit
ids = {k: s["custom_emoji_id"] for k, s in zip(order, st)}
call("setCustomEmojiStickerSetThumbnail", {"name": name, "custom_emoji_id": ids["zemzema"]})
print("uploaded=%d link=https://t.me/addemoji/%s" % (len(st), name))

# can this bot show the pack (owner's Premium)? text + button, in the owner's private chat, then removed
r = call("sendMessage", {"chat_id": OWNER, "parse_mode": "HTML", "text": '<tg-emoji emoji-id="%s">🤫</tg-emoji> زمزمه — آزمایش ایموجی' % ids["zemzema"],
                         "reply_markup": json.dumps({"inline_keyboard": [[{"text": "آزمایش", "callback_data": "noop", "style": "success", "icon_custom_emoji_id": ids["sealed"]}]]})})
ok = r.get("ok") and any(e.get("type") == "custom_emoji" for e in (r["result"].get("entities") or []))
if r.get("ok"):
    call("deleteMessage", {"chat_id": OWNER, "message_id": r["result"]["message_id"]})
print("premium_test=" + ("OK" if ok else "NO " + str(r.get("description", ""))[:80]))
path = os.path.join(app, "data", "zz_icons.json")
if ok:
    tmp = path + ".tmp"; json.dump({k: str(v) for k, v in ids.items()}, open(tmp, "w"), ensure_ascii=False, indent=1); os.replace(tmp, path)
    print("icons=switched (both bots pick them up within a minute)")
else:
    print("icons=NOT switched (buttons keep plain emoji)")

# ---------- profile ----------
pic = open(os.path.join(src, "zemzi_profile.jpg"), "rb").read()
r = call("setMyProfilePhoto", {"photo": json.dumps({"type": "static", "photo": "attach://p"})}, {"p": ("zemzi.jpg", pic, "image/jpeg")})
print("photo=" + ("OK" if r.get("ok") else "NO " + str(r.get("description", ""))[:80]))
r1 = call("setMyName", {"name": "زمزمه 🤫"})
r2 = call("setMyShortDescription", {"short_description": "نجوای مخفی در هر گروپ؛ فقط گیرنده می‌خواند 🤫 بنویس: @ZemZemaBot متن @یوزرنیم"})
r3 = call("setMyDescription", {"description": "🤫 زمزمه — نجوای مخفی در هر گروپ\n\nدر هر گروپی بنویس:\n@ZemZemaBot متن نجوا @یوزرنیم\n\n🔒 فقط گیرنده متن را می‌بیند\n✅ وقتی خواند، زیر نجوا «خوانده شد» می‌آید\n👀 فضول‌یاب: اگر کسی سرک بکشد، فقط تو و گیرنده می‌فهمید\n🗑 فرستنده هر وقت خواست پاکش می‌کند\n↩️ گیرنده با یک دکمه جواب می‌دهد\n\nنیازی نیست ربات عضو گروپ باشد.\n🛡 محافظ کامل گروپ: @WakhanGuardBot"})
r4 = call("setMyCommands", {"commands": json.dumps([{"command": "start", "description": "شروع و راهنما"}, {"command": "help", "description": "چطور نجوا بفرستم؟"}])})
print("name=%s about=%s description=%s commands=%s" % tuple("OK" if x.get("ok") else "NO" for x in (r1, r2, r3, r4)))
print("BRAND_OK")
PY
)
while IFS= read -r l; do say "$(sed -E 's/[0-9]{5,15}:[A-Za-z0-9_-]{30,}/<redacted>/g' <<< "$l")"; done <<< "$RES"
grep -q "BRAND_OK" <<< "$RES" || exit 1
say "${G}ZEMZEMA_BRAND_LIVE${N} backup=$BK"
