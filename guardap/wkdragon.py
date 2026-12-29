"""WAKHAN Guard — the «dragon» premium emoji pack (62 emoji, used in message text only).
Usage (always as the bot's own user):
  wkdragon.py APP_DIR scan            read-only: which icon keys the live code uses, where buttons get icons
  wkdragon.py APP_DIR upload SRC OUT  upload the pack through the bot (continues where it stopped), test Premium,
                                      write the ids to OUT (json).  Changes no file of the bot.
  wkdragon.py APP_DIR switch IDS      point data/icons.json and wbrand_map.json at the new pack (old pack -> normal emoji)
  wkdragon.py APP_DIR check           one line: how many icons of each map belong to the new pack
The token and the owner id are read from the bot's own .env and are never printed."""
import glob, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

APP, MODE = sys.argv[1], sys.argv[2]
SET_PREFIX, TITLE, STYLE = "wakhan_dragon_by_", "Wakhan Guard", "guard-dragon"
BASE = {"guard": "🛡", "ban": "⛔", "warn": "⚠", "mute": "🔇", "unmute": "🔊", "kick": "🚪", "lock": "🔒", "unlock": "🔓", "no": "❌",
        "ok": "✅", "report": "🚩", "alert": "🚨", "antiporn": "🔞", "captcha": "🔢", "crown": "👑", "premium": "💎", "welcome": "👋",
        "night": "🌙", "heart": "❤", "shield": "🛡", "star": "⭐", "check": "✅", "info": "ℹ", "help": "❓", "key": "🔑", "pin": "📌",
        "time": "⏳", "calendar": "📅", "chat": "💬", "group": "👥", "channel": "📢", "megaphone": "📣", "note": "📝", "rules": "📜",
        "log": "🗒", "stats": "📊", "text": "🔤", "edit": "✏", "copy": "📋", "bulb": "💡", "undo": "↩", "refresh": "🔄", "filter": "🚫",
        "apps": "📱", "id": "🆔", "lang": "🌐", "bot": "🤖", "fingerprint": "🔍", "credit": "🪙", "game": "🎲", "mafia": "🎩",
        "spam": "📧", "flood": "🌊", "purge": "🧹", "headset": "🎧", "vote": "🗳", "settings": "⚙", "trash": "🗑", "search": "🔍",
        "bell": "🔔", "link": "🔗", "photo": "🖼"}
# other names the bot's code uses for an icon this pack has (never an icon the pack lacks)
ALIAS = {"wakhan": "shield", "approved": "check", "unban": "ok", "unwarn": "ok", "adult": "antiporn", "user_add": "welcome",
         "user_remove": "kick", "chart": "stats", "lifebuoy": "help", "back": "undo", "ai": "bulb", "slow": "time", "card": "credit",
         "diamond": "premium", "globe": "lang", "xmark": "no", "pulse": "stats", "book": "rules", "clock": "time", "coin": "credit",
         "trophy": "star", "sultan": "crown", "queen": "crown", "emperor": "crown", "image": "photo", "users": "group", "team": "group",
         "warning": "warn", "delete": "trash", "close": "no", "done": "check", "money": "credit", "idea": "bulb", "pencil": "edit"}
# a plain emoji that several icons share shows this icon
PREFER = {"🛡": "shield", "✅": "check", "📊": "stats", "🔍": "search", "📧": "spam", "🔞": "antiporn", "🖼": "photo", "⏳": "time"}


def env():
    e = {}
    for l in open(os.path.join(APP, ".env"), encoding="utf-8"):
        l = l.strip()
        if l.startswith("export "):
            l = l[7:]
        if "=" in l and not l.startswith("#"):
            k, v = l.split("=", 1)
            e[k.strip()] = v.strip().strip('"').strip("'")
    return e


def api_factory(tok):
    bases = [os.environ.get("WK_BOTAPI", "http://127.0.0.1:8081").rstrip("/"), "https://api.telegram.org"]
    state = {"base": None}

    def call(method, fields=None, files=None, tries=4):
        last = {"ok": False, "description": "retries"}
        for _ in range(tries):
            url = "%s/bot%s/%s" % (state["base"], tok, method)
            if files:
                bnd = "----wk%d" % time.time_ns()
                body = b""
                for k, v in (fields or {}).items():
                    body += ('--%s\r\nContent-Disposition: form-data; name="%s"\r\n\r\n%s\r\n' % (bnd, k, v)).encode()
                for k, (fn, data) in files.items():
                    body += ('--%s\r\nContent-Disposition: form-data; name="%s"; filename="%s"\r\nContent-Type: video/webm\r\n\r\n'
                             % (bnd, k, fn)).encode() + data + b"\r\n"
                body += ("--%s--\r\n" % bnd).encode()
                req = urllib.request.Request(url, data=body, headers={"Content-Type": "multipart/form-data; boundary=" + bnd})
            else:
                req = urllib.request.Request(url, data=urllib.parse.urlencode(fields or {}).encode())
            try:
                return json.loads(urllib.request.urlopen(req, timeout=60).read())
            except urllib.error.HTTPError as e:
                try:
                    r = json.loads(e.read() or b"{}")
                except Exception:
                    r = {"ok": False, "description": "http %s" % e.code}
                wait = (r.get("parameters") or {}).get("retry_after")
                if wait:
                    time.sleep(min(60, int(wait) + 1))
                    last = r
                    continue
                return r
            except Exception as e:   # network
                last = {"ok": False, "description": type(e).__name__}
                time.sleep(3)
        return last

    for b in bases:   # the bot lives on the local Bot API server; the cloud is only a fallback
        state["base"] = b
        me = call("getMe", tries=1)
        if me.get("ok"):
            return call, me["result"], ("local" if "127.0.0.1" in b or "localhost" in b else "cloud")
    return call, None, "none"


def pack_ids(call, name):
    r = call("getStickerSet", {"name": name})
    return [s for s in ((r.get("result") or {}).get("stickers") or [])] if r.get("ok") else []


def scan():
    keys, btn = {}, []
    for f in sorted(glob.glob(os.path.join(APP, "*.py"))):
        try:
            s = open(f, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        for m in re.finditer(r'\bE\(\s*["\']([a-z_0-9]+)["\']', s):
            keys[m.group(1)] = keys.get(m.group(1), 0) + 1
        n = len(re.findall(r"icon_custom_emoji_id", s))
        if n:
            btn.append("%s:%d" % (os.path.basename(f), n))
    have = set(BASE) | set(ALIAS)
    miss = sorted(k for k in keys if k not in have)
    print("SCAN text_keys=%d in_pack=%d not_in_pack=%d%s" % (len(keys), len(keys) - len(miss), len(miss), (" [" + ",".join(miss) + "]") if miss else ""))
    print("SCAN button_icon_code=" + (" ".join(btn) if btn else "none"))


def upload(src, out):
    e = env()
    tok, owner = e.get("BOT_TOKEN", ""), e.get("OWNER_ID", "")
    if not tok or not owner:
        print("UP_FAIL .env lacks BOT_TOKEN/OWNER_ID"); return
    order = json.load(open(os.path.join(src, "order.json")))
    miss = [k for k in order if not os.path.isfile(os.path.join(src, k + ".webm")) or k not in BASE]
    if miss or len(order) != len(set(order)):
        print("UP_FAIL bundle is not complete: " + ",".join(miss[:8])); return
    call, me, where = api_factory(tok)
    if not me:
        print("UP_FAIL the bot does not answer (getMe) on the local server or the cloud"); return
    name = (SET_PREFIX + me["username"]).lower()
    st = pack_ids(call, name)
    have = len(st)
    print("UP bot=@%s api=%s set=%s existing=%d to_upload=%d" % (me["username"], where, name, have, max(0, len(order) - have)))

    def up(k):
        data = open(os.path.join(src, k + ".webm"), "rb").read()
        r = call("uploadStickerFile", {"user_id": owner, "sticker_format": "video"}, {"sticker": (k + ".webm", data)})
        if not r.get("ok"):
            raise RuntimeError("upload %s: %s" % (k, str(r.get("description", ""))[:80]))
        return {"sticker": r["result"]["file_id"], "format": "video", "emoji_list": [BASE[k]]}

    todo = order[have:]
    try:
        if have == 0:
            first = [up(k) for k in todo[:50]]
            r = call("createNewStickerSet", {"user_id": owner, "name": name, "title": TITLE, "sticker_type": "custom_emoji",
                                             "stickers": json.dumps(first)})
            if not r.get("ok"):
                raise RuntimeError("create: " + str(r.get("description", ""))[:100])
            todo = todo[50:]
        for k in todo:
            r = call("addStickerToSet", {"user_id": owner, "name": name, "sticker": json.dumps(up(k))})
            if not r.get("ok"):
                raise RuntimeError("add %s: %s" % (k, str(r.get("description", ""))[:80]))
            time.sleep(.3)
    except RuntimeError as ex:
        print("UP_FAIL %s (run the same command again: it continues where it stopped)" % ex); return
    st = pack_ids(call, name)
    if len(st) != len(order) or not all(s.get("custom_emoji_id") for s in st):
        print("UP_FAIL the set has %d of %d emoji" % (len(st), len(order))); return
    ids = {k: str(s["custom_emoji_id"]) for k, s in zip(order, st)}
    # prove that the owner's Premium lets the bot show custom emoji in a message before anything is switched
    r = call("sendMessage", {"chat_id": owner, "parse_mode": "HTML",
                             "text": '<tg-emoji emoji-id="%s">🛡</tg-emoji> محافظ واخان — آزمایش ایموجی تازه' % ids["guard"]})
    shown = bool(r.get("ok")) and any(x.get("type") == "custom_emoji" for x in (r["result"].get("entities") or []))
    if r.get("ok"):
        call("deleteMessage", {"chat_id": owner, "message_id": r["result"]["message_id"]})
    if not shown:
        print("UP_FAIL premium test: the bot may not send custom emoji (%s)" % str(r.get("description", "no custom_emoji entity"))[:80]); return
    json.dump({"set": name, "ids": ids}, open(out, "w"))
    print("UP_OK uploaded=%d premium_test=OK link=https://t.me/addemoji/%s" % (len(st), name))


def maps(ids):
    named = {k: str(ids[k]) for k in BASE if k in ids}
    for a, k in ALIAS.items():
        if k in named:
            named.setdefault(a, named[k])
    emoji = {}
    for e, k in PREFER.items():
        if k in named:
            emoji[e] = named[k]
    for k, e in BASE.items():
        if k in named:
            emoji.setdefault(e, named[k])
    for e in list(emoji):   # with and without the emoji variation selector
        emoji.setdefault(e[:-1] if e.endswith("\ufe0f") else e + "\ufe0f", emoji[e])
    return named, emoji


def write(path, obj):
    tmp = path + ".new"
    json.dump(obj, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def switch(idfile):
    d = json.load(open(idfile))
    ids, name = d["ids"], d["set"]
    if len(ids) < 60:
        print("SW_FAIL only %d ids" % len(ids)); return
    named, emoji = maps(ids)
    ipath, bpath = os.path.join(APP, "data", "icons.json"), os.path.join(APP, "wbrand_map.json")
    icons = json.load(open(ipath, encoding="utf-8")) if os.path.isfile(ipath) else {}
    brand = json.load(open(bpath, encoding="utf-8")) if os.path.isfile(bpath) else None
    if brand is not None:
        out = dict(brand)
        out.update(named=named, emoji=emoji, set_name=name, version=int(brand.get("version", 7)) + 1, style_id=STYLE,
                   content_sha256="%s-%d" % (STYLE, int(time.time())))
        write(bpath, out)
    write(ipath, dict(named))
    print("SW_OK icons=%d (had %d) brand_named=%s brand_emoji=%s old_pack_keys_now_plain=%d" % (
        len(named), len(icons), len(named) if brand is not None else "no-file", len(emoji) if brand is not None else "no-file",
        len([k for k in icons if k not in named])))


def check():
    e = env()
    call, me, where = api_factory(e.get("BOT_TOKEN", ""))
    if not me:
        print("CHECK bot does not answer"); return
    name = (SET_PREFIX + me["username"]).lower()
    pids = {str(s.get("custom_emoji_id")) for s in pack_ids(call, name)}
    ipath, bpath = os.path.join(APP, "data", "icons.json"), os.path.join(APP, "wbrand_map.json")
    icons = json.load(open(ipath, encoding="utf-8")) if os.path.isfile(ipath) else {}
    brand = json.load(open(bpath, encoding="utf-8")) if os.path.isfile(bpath) else {}
    print("CHECK set=%s pack=%d icons=%d icons_in_pack=%d brand_named=%d named_in_pack=%d brand_emoji=%d emoji_in_pack=%d style=%s" % (
        name, len(pids), len(icons), sum(1 for v in icons.values() if str(v) in pids), len(brand.get("named", {})),
        sum(1 for v in brand.get("named", {}).values() if str(v) in pids), len(brand.get("emoji", {})),
        sum(1 for v in brand.get("emoji", {}).values() if str(v) in pids), brand.get("style_id", "-")))


if MODE == "scan":
    scan()
elif MODE == "upload":
    upload(sys.argv[3], sys.argv[4])
elif MODE == "switch":
    switch(sys.argv[3])
elif MODE == "check":
    check()
else:
    sys.exit(__doc__)
