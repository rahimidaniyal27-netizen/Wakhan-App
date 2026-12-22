"""wgames — group games: dice family, حدس کلمه, مسابقه (Telegram quiz), این یا آن, حقیقت یا جرأت, معما, عشق‌سنج, کی؟, فال حافظ,
weekly leaderboard with daily streaks. One running game per group; every game lives in one message that edits itself.
Installed by wpanel (rev 7)."""
import asyncio
import hashlib
import html
import json
import random
import re
import time
from datetime import datetime, timedelta

import wgames_data as D

P = None
APP = {}
GAME = {}        # cid -> running game state
RATE = {}        # (cid, uid, kind) -> ts
POLLS = {}       # poll_id -> (cid, correct_index, points)
FAAL_DAY = {}    # (uid, day) -> n
_S = {"daily": None}
LEVEL_FA = {"easy": "آسان", "medium": "متوسط", "hard": "سخت"}
LEVEL_PTS = {"easy": 1, "medium": 2, "hard": 3}
TAG = {"word": "⚡ حدس کلمه", "quiz": "🧠 مسابقه", "tot": "🤔 این یا آن", "td": "🔥 حقیقت یا جرأت", "riddle": "🧩 معما",
       "love": "💘 عشق‌سنج", "who": "👀 کی؟", "hafez": "📜 فال حافظ", "lb": "🏆 برترین‌های بازی"}
DICE = {"تاس": "🎲", "دارت": "🎯", "بسکتبال": "🏀", "فوتبال": "⚽", "بولینگ": "🎳", "اسلات": "🎰", "dice": "🎲"}

DICE_RX = re.compile(r"^[/!]?(تاس|دارت|بسکتبال|فوتبال|بولینگ|اسلات|dice)(?:@\w+)?$", re.I)
WORD_RX = re.compile(r"^[/!]?(حدس کلمه|کلمه بازی|بازی کلمه)(?:\s+(آسان|متوسط|سخت))?$")
QUIZ_RX = re.compile(r"^[/!]?(مسابقه|کوییز|quiz)(?:@\w+)?$", re.I)
TOT_RX = re.compile(r"^[/!]?(این یا آن|این یا اون)$")
TD_RX = re.compile(r"^[/!]?(حقیقت یا جرأت|حقیقت یا جرات|جرأت یا حقیقت|جرات یا حقیقت)$")
RID_RX = re.compile(r"^[/!]?(معما|چیستان)$")
LOVE_RX = re.compile(r"^[/!]?(عشق‌سنج|عشق سنج|عشقسنج)$")
WHO_RX = re.compile(r"^(?:کی|چه کسی|کیه که)\s+(از\s+همه\s+[\s\S]{2,80}?)[؟?]*$")
HAFEZ_RX = re.compile(r"^[/!]?(فال حافظ|فال)$")
LB_RX = re.compile(r"^[/!]?(برترین‌های بازی|برترین های بازی|جدول بازی|امتیاز بازی)$")
MENU_RX = re.compile(r"^[/!]?(بازی|بازی‌ها|بازیها|بازی ها|سرگرمی|games?)(?:@\w+)?$", re.I)
STOP_RX = re.compile(r"^[/!]?(توقف بازی|پایان بازی|stop game)$")
AR = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ة": "ه", "ۀ": "ه", "أ": "ا", "إ": "ا", "آ": "ا", "\u200c": "", " ": ""})


def _h(x):
    return html.escape(str(x), quote=False)


def _db():
    return APP["db"]()


def tables():
    with _db() as c:
        c.executescript("""
        create table if not exists wk_game_score(chat_id integer, user_id integer, week text, points integer default 0, name text,
            primary key(chat_id, user_id, week));
        create table if not exists wk_game_streak(chat_id integer, user_id integer, day text, streak integer default 0, primary key(chat_id, user_id));
        """)


def same(a, b):
    return (a or "").strip().lower().translate(AR) == (b or "").strip().lower().translate(AR)


def _name(u):
    return re.sub(r"[<>&]", "", ((u.first_name or "") + " " + (u.last_name or "")).strip())[:30] or "دوست"


def _ment(uid, name):
    return '<a href="tg://user?id=%d">%s</a>' % (uid, _h(name))


def _local(cid):
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo(APP["group"](cid)["s"].get("city_tz") or "Asia/Kabul"))
    except Exception:
        return datetime.utcnow() + timedelta(hours=4, minutes=30)


def _week(cid):
    d = _local(cid)
    return "%d-W%02d" % d.isocalendar()[:2]


def bar(frac, n=10):
    k = max(0, min(n, int(round(frac * n))))
    return "▰" * k + "▱" * (n - k)


def enabled(g):
    return bool(g["s"].get("games", 1))


# ---------------- points + streaks ----------------
def add_points(cid, user, pts):
    if pts <= 0:
        return 0, 0
    day = _local(cid).strftime("%Y-%m-%d")
    yday = (_local(cid) - timedelta(days=1)).strftime("%Y-%m-%d")
    with _db() as c:
        r = c.execute("select day, streak from wk_game_streak where chat_id=? and user_id=?", (cid, user.id)).fetchone()
        st = 1 if not r else (r[1] if r[0] == day else (r[1] + 1 if r[0] == yday else 1))
        c.execute("insert into wk_game_streak values(?,?,?,?) on conflict(chat_id,user_id) do update set day=excluded.day, streak=excluded.streak",
                  (cid, user.id, day, st))
        gain = pts * (2 if st >= 7 else 1)
        c.execute("insert into wk_game_score values(?,?,?,?,?) on conflict(chat_id,user_id,week) do update set points=points+excluded.points, name=excluded.name",
                  (cid, user.id, _week(cid), gain, _name(user)))
    return gain, st


def streak_of(cid, uid):
    day = _local(cid).strftime("%Y-%m-%d")
    yday = (_local(cid) - timedelta(days=1)).strftime("%Y-%m-%d")
    with _db() as c:
        r = c.execute("select day, streak from wk_game_streak where chat_id=? and user_id=?", (cid, uid)).fetchone()
    return r[1] if r and r[0] in (day, yday) else 0


def leaderboard(cid):
    with _db() as c:
        rows = c.execute("select user_id, points, name from wk_game_score where chat_id=? and week=? order by points desc limit 10", (cid, _week(cid))).fetchall()
    if not rows:
        return "<b>%s</b> · این هفته\n\n<i>هنوز کسی امتیاز نگرفته؛ با «حدس کلمه» یا «مسابقه» شروع کنین!</i>" % TAG["lb"]
    top = rows[0][1] or 1
    lines = []
    for i, (uid, pts, name) in enumerate(rows):
        md = ["🥇", "🥈", "🥉"][i] if i < 3 else "%d." % (i + 1)
        st = streak_of(cid, uid)
        lines.append("%s %s — <b>%d</b>%s\n<code>%s</code>" % (md, _ment(uid, name), pts, (" 🔥%d" % st) if st > 1 else "", bar(pts / top, 12)))
    return "<b>%s</b> · این هفته\n\n%s\n\n<i>🔥 روزهای پشت‌سرهم بازی · 7 روز = امتیاز دوبرابر</i>" % (TAG["lb"], "\n".join(lines))


# ---------------- sending helpers ----------------
async def send(bot, cid, text, kb=None, reply=0):
    params = dict(chat_id=cid, text=text, parse_mode="HTML", link_preview_options={"is_disabled": True}, disable_notification=True)
    if kb:
        params["reply_markup"] = kb
    if reply:
        params["reply_parameters"] = {"message_id": reply, "allow_sending_without_reply": True}
    ok, res = await P.api(bot, "sendMessage", **params)
    if not ok and P._emoji_err(res):
        params["text"] = P._plain_text(text)
        if kb:
            params["reply_markup"] = P._plain_kb(kb)
        ok, res = await P.api(bot, "sendMessage", **params)
    return res.get("message_id") if ok and isinstance(res, dict) else 0


async def edit(bot, cid, mid, text, kb=None):
    if not mid:
        return
    params = dict(chat_id=cid, message_id=mid, text=text, parse_mode="HTML", link_preview_options={"is_disabled": True})
    params["reply_markup"] = kb or {"inline_keyboard": []}
    ok, res = await P.api(bot, "editMessageText", **params)
    if not ok and P._emoji_err(res):
        params["text"] = P._plain_text(text)
        params["reply_markup"] = P._plain_kb(params["reply_markup"])
        await P.api(bot, "editMessageText", **params)


async def delete(bot, cid, mid):
    if mid:
        await P.api(bot, "deleteMessage", chat_id=cid, message_id=mid)


def _rate(cid, uid, kind, secs):
    k = (cid, uid, kind)
    now = time.time()
    if now - RATE.get(k, 0) < secs:
        return False
    RATE[k] = now
    if len(RATE) > 20000:
        RATE.clear()
    return True


async def _busy(m):
    g = GAME.get(m.chat.id)
    if g and not g.get("done"):
        await P.toast(m.bot, m.chat.id, m.from_user.id, "%s یک بازی (%s) همین حالا در جریان است؛ «توقف بازی» یا صبر کن." % (P.E("game", "🎮"), TAG.get(g["kind"], "")))
        return True
    return False


def _active_people(cid, exclude=()):
    now = time.time()
    with _db() as c:
        try:
            rows = c.execute("select user_id, name from wk_seen where chat_id=? and ts>? order by ts desc limit 200", (cid, int(now - 3 * 86400))).fetchall()
        except Exception:
            rows = []
    return [(u, n or "دوست") for u, n in rows if u not in exclude and u > 0]


# ---------------- 1. dice ----------------
async def dice(m, emoji):
    """bots can't throw from a person's account: the dice replies to the person's own «تاس», so everyone sees who threw"""
    bot, cid = m.bot, m.chat.id
    if not _rate(cid, m.from_user.id, "dice", 5):
        return await APP["_del"](bot, cid, m.message_id)
    await P.api(bot, "sendDice", chat_id=cid, emoji=emoji, reply_parameters={"message_id": m.message_id, "allow_sending_without_reply": True})


# ---------------- 2. حدس کلمه ----------------
def _shuffle(word):
    ch = [c for c in word if c != " "]
    for _ in range(10):
        random.shuffle(ch)
        if "".join(ch) != word.replace(" ", ""):
            break
    return ch


def _word_text(gm):
    w, hint, lvl = gm["word"], gm["hint"], gm["level"]
    reveal = gm["reveal"]
    shown = " ".join("<b>%s</b>" % c for c in gm["letters"])
    plain = w.replace(" ", "")
    mask = "".join(plain[i] if i < reveal else "_" for i in range(len(plain)))
    left = max(0, int(gm["end"] - time.time()))
    return ("<b>%s</b> · سطح %s · دور %d از %d\n\n%s\n\n💡 <i>راهنما:</i> %s%s\n%s  %d ثانیه\n<i>جواب را در چت بنویس؛ هر کس زودتر بنویسد می‌برد</i>" % (
        TAG["word"], LEVEL_FA[lvl], gm["round"], gm["rounds"], shown, _h(hint),
        ("\n🔓 <i>حرف لو رفته:</i> <code>%s</code>" % " ".join(mask)) if reveal else "", bar(left / 30), left))


async def word_round(bot, cid, gm):
    pool = [x for x in D.WORDS[gm["level"]] if x[0] not in gm["used"]] or D.WORDS[gm["level"]]
    w, hint = random.choice(pool)
    gm["used"].add(w)
    gm.update(word=w, hint=hint, letters=_shuffle(w), reveal=0, end=time.time() + 30, winner=None, start=time.time())
    await delete(bot, cid, gm.get("mid"))
    gm["mid"] = await send(bot, cid, _word_text(gm))
    token = gm["token"] = random.random()
    for step in range(3):
        await asyncio.sleep(10)
        if gm.get("token") != token or gm.get("winner") or gm.get("done"):
            return
        if step < 2:
            gm["reveal"] = min(len(w.replace(" ", "")) - 1, gm["reveal"] + 1)
            await edit(bot, cid, gm["mid"], _word_text(gm))
    if gm.get("token") == token and not gm.get("winner") and not gm.get("done"):
        gm["token"] = None
        await edit(bot, cid, gm["mid"], "<b>%s</b> · دور %d از %d\n\n⏰ وقت تمام شد! کلمه بود: <b>%s</b>" % (TAG["word"], gm["round"], gm["rounds"], _h(w)))
        await word_next(bot, cid, gm)


async def word_next(bot, cid, gm):
    if gm["round"] >= gm["rounds"]:
        gm["done"] = True
        GAME.pop(cid, None)
        kb = P.KB([[P.B("بازی دوباره", "wp:G:w:%s" % gm["level"], "success", "refresh"), P.B("جدول", "wp:G:lb", None, "stats")]])
        await send(bot, cid, "<b>%s</b> · بازی تمام شد 🎉\n\n%s" % (TAG["word"], _summary(gm)), kb)
        return
    await asyncio.sleep(4)
    if gm.get("done"):
        return
    gm["round"] += 1
    asyncio.get_running_loop().create_task(word_round(bot, cid, gm))


def _summary(gm):
    sc = sorted(gm["scores"].items(), key=lambda kv: -kv[1][0])
    if not sc:
        return "<i>این بار کسی امتیاز نگرفت.</i>"
    return "\n".join("%s %s — <b>%d</b>" % (["🥇", "🥈", "🥉"][i] if i < 3 else "▫️", _ment(uid, nm), p) for i, (uid, (p, nm)) in enumerate(sc[:5]))


async def word_answer(m, gm):
    if gm.get("winner") or gm.get("token") is None or not gm.get("word"):
        return
    if same(m.text, gm["word"]):
        gm["winner"] = m.from_user.id
        gm["token"] = None
        secs = time.time() - gm["start"]
        pts = LEVEL_PTS[gm["level"]] + (1 if secs < 8 else 0)
        gain, st = add_points(m.chat.id, m.from_user, pts)
        p = gm["scores"].setdefault(m.from_user.id, [0, _name(m.from_user)])
        p[0] += gain
        await edit(m.bot, m.chat.id, gm["mid"], "<b>%s</b> · دور %d تمام شد\n\n⭐ %s در %d ثانیه نوشت: <b>%s</b>\n+%d امتیاز%s" % (
            TAG["word"], gm["round"], _ment(m.from_user.id, _name(m.from_user)), int(secs), _h(gm["word"]), gain,
            (" · 🔥 رگهٔ %d روزه" % st) if st > 1 else ""))
        await word_next(m.bot, m.chat.id, gm)


async def start_word(bot, cid, uid, level="medium"):
    gm = {"kind": "word", "by": uid, "level": level, "round": 1, "rounds": 5, "used": set(), "scores": {}, "mid": 0}
    GAME[cid] = gm
    asyncio.get_running_loop().create_task(word_round(bot, cid, gm))


# ---------------- 3. مسابقه ----------------
async def quiz_picker(bot, cid, uid, mid=0, cat="geo", lvl=2):
    rows = []
    cats = D.QUIZ_CATS
    for i in range(0, len(cats), 3):
        rows.append([P.B(("● " if k == cat else "") + fa, "wp:G:qc:%s:%d:%d" % (k, lvl, uid), "success" if k == cat else None, ic) for k, fa, ic in cats[i:i + 3]])
    rows.append([P.B(("● " if v == lvl else "") + fa, "wp:G:qc:%s:%d:%d" % (cat, v, uid), "success" if v == lvl else None) for v, fa in ((1, "آسان"), (2, "متوسط"), (3, "سخت"))])
    rows.append([P.B("شروع مسابقه", "wp:G:qs:%s:%d:%d" % (cat, lvl, uid), "success", "game")])
    text = "<b>%s</b>\n\nدسته و سطح را انتخاب کن و «شروع» بزن.\n<i>10 سوال · هر سوال 20 ثانیه · جواب درست = امتیاز</i>" % TAG["quiz"]
    if mid:
        return await edit(bot, cid, mid, text, P.KB(rows))
    return await send(bot, cid, text, P.KB(rows))


async def _ai_quiz(cat, lvl, n=10):
    try:
        import wai
        if not wai.ready():
            return []
        catfa = dict((k, fa) for k, fa, _ in D.QUIZ_CATS)[cat]
        prompt = ("Write %d multiple-choice quiz questions in Afghan Dari (Kabuli wording, not Iranian) about «%s», difficulty %d of 3, family-friendly, "
                  "facts that are certain and not disputed. JSON list of objects {\"q\": question (max 250 chars), \"a\": [4 short answers, max 90 chars each], "
                  "\"c\": index of the correct answer}." % (n, catfa, lvl))
        out, _ = await asyncio.wait_for(wai._call([{"text": prompt}], as_json=True, timeout=40, temp=0.7), 45)
        data = json.loads(out or "[]")
        good = []
        for x in data:
            q, a, c = str(x.get("q", ""))[:290], [str(v)[:95] for v in x.get("a", [])][:4], int(x.get("c", -1))
            if q and len(a) == 4 and 0 <= c < 4 and len(set(a)) == 4:
                good.append((cat, lvl, q, a, c))
        return good
    except Exception as e:
        P._log("quiz ai: %s" % type(e).__name__)
        return []


async def run_quiz(bot, cid, uid, cat, lvl, mid):
    gm = {"kind": "quiz", "by": uid, "scores": {}, "mid": mid, "answered": set(), "players": set()}
    GAME[cid] = gm
    await edit(bot, cid, mid, "<b>%s</b> · %s · سطح %s\n\n⏳ سوال‌ها آماده می‌شوند…" % (TAG["quiz"], dict((k, f) for k, f, _ in D.QUIZ_CATS)[cat], LEVEL_FA[["", "easy", "medium", "hard"][lvl]]))
    bank = [q for q in D.QUIZ if q[0] == cat and abs(q[1] - lvl) <= 1]
    random.shuffle(bank)
    qs = (await _ai_quiz(cat, lvl)) or []
    qs = (qs + bank)[:10]
    if not qs:
        GAME.pop(cid, None)
        return await edit(bot, cid, mid, "<b>%s</b>\n\nسوالی برای این دسته پیدا نشد." % TAG["quiz"])
    pts = {1: 1, 2: 2, 3: 3}[lvl]
    sent = []
    for i, (_, _, q, ans, c) in enumerate(qs, 1):
        if gm.get("done"):
            break
        order = list(range(4))
        random.shuffle(order)
        opts = [ans[j] for j in order]
        correct = order.index(c)
        ok, res = await P.api(bot, "sendPoll", chat_id=cid, question="%d/%d · %s" % (i, len(qs), q)[:300], options=[{"text": o[:100]} for o in opts],
                              type="quiz", correct_option_id=correct, is_anonymous=False, open_period=20, disable_notification=True)
        if not ok:
            P._log("quiz poll: %s" % res)
            continue
        poll_id = res["poll"]["id"]
        POLLS[poll_id] = (cid, correct, pts)
        sent.append(res["message_id"])
        gm["answered"] = set()
        t0 = time.time()
        while time.time() - t0 < 21 and not gm.get("done"):
            await asyncio.sleep(1)
            if gm["players"] and gm["answered"] >= gm["players"] and time.time() - t0 > 5:
                break
        if time.time() - t0 < 20:
            await P.api(bot, "stopPoll", chat_id=cid, message_id=res["message_id"])
        POLLS.pop(poll_id, None)
        await asyncio.sleep(2)
        if len(sent) > 1:
            await delete(bot, cid, sent[-2])
    await asyncio.sleep(3)
    for x in sent[-1:]:
        await delete(bot, cid, x)
    gm["done"] = True
    GAME.pop(cid, None)
    kb = P.KB([[P.B("مسابقهٔ دوباره", "wp:G:q", "success", "refresh"), P.B("جدول", "wp:G:lb", None, "stats")]])
    await edit(bot, cid, mid, "<b>%s</b> · تمام شد 🎉\n\n%s" % (TAG["quiz"], _summary(gm)), kb)


async def on_poll_answer(pa):
    v = POLLS.get(pa.poll_id)
    if not v or not pa.user:
        return
    cid, correct, pts = v
    gm = GAME.get(cid)
    if not gm or gm.get("kind") != "quiz":
        return
    gm["players"].add(pa.user.id)
    gm["answered"].add(pa.user.id)
    if pa.option_ids and pa.option_ids[0] == correct:
        gain, _ = add_points(cid, pa.user, pts)
        p = gm["scores"].setdefault(pa.user.id, [0, _name(pa.user)])
        p[0] += gain


# ---------------- 4. این یا آن ----------------
def _tot_text(gm):
    a, b = gm["pair"]
    va = sum(1 for x in gm["votes"].values() if x == 0)
    vb = sum(1 for x in gm["votes"].values() if x == 1)
    n = va + vb
    left = max(0, int(gm["end"] - time.time()))
    pa, pb = (va * 100 // n, 100 - va * 100 // n) if n else (0, 0)
    return ("<b>%s</b>\n\nکدام را انتخاب می‌کنی؟\n\n🔵 <b>%s</b> — %d%%\n<code>%s</code>\n🔴 <b>%s</b> — %d%%\n<code>%s</code>\n\n<i>%d رای · %s</i>" % (
        TAG["tot"], _h(a), pa, bar(pa / 100, 14), _h(b), pb, bar(pb / 100, 14), n, ("%d ثانیه باقی" % left) if left else "رای‌گیری تمام شد"))


def _tot_kb(gm):
    a, b = gm["pair"]
    return P.KB([[P.B(a, "wp:G:tv:0", "primary"), P.B(b, "wp:G:tv:1", "danger")]])


async def start_tot(bot, cid, uid):
    gm = {"kind": "tot", "by": uid, "pair": random.choice(D.THIS_THAT), "votes": {}, "end": time.time() + 120, "dirty": False}
    if random.random() < 0.5:
        gm["pair"] = gm["pair"][::-1]
    GAME[cid] = gm
    gm["mid"] = await send(bot, cid, _tot_text(gm), _tot_kb(gm))

    async def ticker():
        while time.time() < gm["end"] and not gm.get("done"):
            await asyncio.sleep(3)
            if gm.get("dirty"):
                gm["dirty"] = False
                await edit(bot, cid, gm["mid"], _tot_text(gm), _tot_kb(gm))
        gm["done"] = True
        GAME.pop(cid, None)
        await edit(bot, cid, gm["mid"], _tot_text(gm), P.KB([[P.B("سوال تازه", "wp:G:tot", "success", "refresh")]]))
    asyncio.get_running_loop().create_task(ticker())


# ---------------- 5. حقیقت یا جرأت (with a lobby) ----------------
TD_MIN, TD_MAX, TD_LOBBY, TD_TURN = 2, 20, 60, 60


def _td_lobby_text(gm):
    left = max(0, int(gm["end"] - time.time()))
    names = "\n".join("%d. <b>%s</b>" % (i + 1, _h(n)) for i, n in enumerate(gm["players"].values()))
    return ("<b>%s</b> · عضوگیری\n\nکی بازی می‌کند؟ ✋\n\n%s\n\n%d بازیکن · کم‌کم %d · حداکثر %d\n%s\n<i>شروع خودکار تا %d ثانیه دیگر</i>" % (
        TAG["td"], names, len(gm["players"]), TD_MIN, TD_MAX, bar(left / TD_LOBBY), left))


def _td_lobby_kb():
    return P.KB([[P.B("✋ من هستم", "wp:G:tj", "success", "ok"), P.B("بیرون شدن", "wp:G:tl", None, "no")],
                 [P.B("شروع", "wp:G:ts", "danger", "fire")]])


async def td_lobby(bot, cid, starter, starter_name):
    gm = {"kind": "td", "phase": "lobby", "by": starter, "players": {starter: starter_name}, "end": time.time() + TD_LOBBY,
          "round": 0, "who": 0, "misses": {}, "dirty": False}
    GAME[cid] = gm
    gm["mid"] = await send(bot, cid, _td_lobby_text(gm), _td_lobby_kb())
    while time.time() < gm["end"] and gm["phase"] == "lobby" and not gm.get("done"):
        await asyncio.sleep(5)
        if gm["phase"] == "lobby" and not gm.get("done"):
            await edit(bot, cid, gm["mid"], _td_lobby_text(gm), _td_lobby_kb())
    if gm.get("done") or gm["phase"] != "lobby":
        return
    if len(gm["players"]) < TD_MIN:
        gm["done"] = True
        GAME.pop(cid, None)
        return await edit(bot, cid, gm["mid"], "<b>%s</b>\n\nبازیکن کافی نیامد (کم‌کم %d نفر). دوباره امتحان کنین 🙂" % (TAG["td"], TD_MIN))
    await td_spin(bot, cid, gm)


def _td_turn_kb(picked):
    if picked:
        return P.KB([[P.B("نفر بعدی", "wp:G:tn", "success", "refresh"), P.B("✋ من هم هستم", "wp:G:tj", None, "user_add")],
                     [P.B("پایان بازی", "wp:G:te", None, "no")]])
    return P.KB([[P.B("حقیقت", "wp:G:tc:t", "primary", "ok"), P.B("جرأت", "wp:G:tc:d", "danger", "fire")],
                 [P.B("✋ من هم هستم", "wp:G:tj", "success", "user_add"), P.B("پایان بازی", "wp:G:te", None, "no")]])


async def td_spin(bot, cid, gm):
    if gm.get("done"):
        return
    if len(gm["players"]) < TD_MIN:
        gm["done"] = True
        GAME.pop(cid, None)
        return await edit(bot, cid, gm["mid"], "<b>%s</b>\n\nبازیکن‌ها کم شدند؛ بازی تمام شد. ممنون از همه 🎉" % TAG["td"])
    pool = [u for u in gm["players"] if u != gm.get("who")] or list(gm["players"])
    uid = random.choice(pool)
    gm.update(phase="turn", who=uid, picked=None, round=gm["round"] + 1)
    name = gm["players"][uid]
    text = "<b>%s</b> · دور %d · %d بازیکن\n\n🎡 چرخ چرخید و رسید به %s!\n\nحقیقت می‌گی یا جرأت؟\n<i>فقط %s انتخاب می‌کند · %d ثانیه</i>" % (
        TAG["td"], gm["round"], len(gm["players"]), _ment(uid, name), _h(name), TD_TURN)
    await edit(bot, cid, gm["mid"], text, _td_turn_kb(False))
    token = gm["token"] = random.random()
    await asyncio.sleep(TD_TURN)
    if GAME.get(cid) is not gm or gm.get("token") != token or gm.get("picked") or gm.get("done"):
        return
    gm["misses"][uid] = gm["misses"].get(uid, 0) + 1
    note = "⏰ %s جواب نداد." % _h(name)
    if gm["misses"][uid] >= 2:
        gm["players"].pop(uid, None)
        note += " دو بار جواب نداد و از بازی بیرون شد."
    await edit(bot, cid, gm["mid"], "<b>%s</b> · دور %d\n\n%s" % (TAG["td"], gm["round"], note))
    await asyncio.sleep(3)
    await td_spin(bot, cid, gm)


# ---------------- 6. معما ----------------
async def start_riddle(bot, cid, uid):
    q, ans = random.choice(D.RIDDLES)
    gm = {"kind": "riddle", "by": uid, "q": q, "ans": ans, "end": time.time() + 60, "start": time.time()}
    GAME[cid] = gm

    def text():
        left = max(0, int(gm["end"] - time.time()))
        return "<b>%s</b>\n\n%s\n\n%s  %d ثانیه\n<i>جواب را در چت بنویس</i>" % (TAG["riddle"], _h(q), bar(left / 60), left)
    kb = P.KB([[P.B("نشان دادن جواب", "wp:G:ra", None, "eye")]])
    gm["mid"] = await send(bot, cid, text(), kb)
    gm["text"] = text
    for _ in range(4):
        await asyncio.sleep(15)
        if gm.get("done"):
            return
        if time.time() < gm["end"]:
            await edit(bot, cid, gm["mid"], text(), kb)
    if not gm.get("done"):
        await riddle_end(bot, cid, gm, None)


async def riddle_end(bot, cid, gm, winner, secs=0):
    gm["done"] = True
    if GAME.get(cid) is gm:
        GAME.pop(cid, None)
    kb = P.KB([[P.B("معمای بعدی", "wp:G:rn", "success", "refresh"), P.B("جدول", "wp:G:lb", None, "stats")]])
    if winner:
        gain, st = add_points(cid, winner, 2)
        await edit(bot, cid, gm["mid"], "<b>%s</b>\n\n%s\n\n⭐ %s در %d ثانیه درست گفت: <b>%s</b>\n+%d امتیاز%s" % (
            TAG["riddle"], _h(gm["q"]), _ment(winner.id, _name(winner)), secs, _h(gm["ans"][0]), gain, (" · 🔥 %d روز" % st) if st > 1 else ""), kb)
    else:
        await edit(bot, cid, gm["mid"], "<b>%s</b>\n\n%s\n\n💡 جواب: <b>%s</b>" % (TAG["riddle"], _h(gm["q"]), _h(gm["ans"][0])), kb)


async def riddle_answer(m, gm):
    if gm.get("done"):
        return
    t = (m.text or "").strip()
    if any(same(t, a) or same(t.replace("ها", ""), a) for a in gm["ans"]) or (len(t) < 30 and any(a.translate(AR) in t.translate(AR) for a in gm["ans"] if len(a) > 2)):
        await riddle_end(m.bot, m.chat.id, gm, m.from_user, int(time.time() - gm["start"]))


# ---------------- 7. عشق‌سنج / کی؟ ----------------
async def love(m):
    r = m.reply_to_message
    bot, cid = m.bot, m.chat.id
    await APP["_del"](bot, cid, m.message_id)
    if r is None or not r.from_user or r.from_user.is_bot or r.from_user.id == m.from_user.id:
        return await P.toast(bot, cid, m.from_user.id, "💘 روی پیام کسی ریپلای کن و «عشق‌سنج» بزن.")
    if not _rate(cid, m.from_user.id, "love", 10):
        return
    a, b = sorted([m.from_user.id, r.from_user.id])
    pct = int(hashlib.sha1(("%d:%d:wakhan" % (a, b)).encode()).hexdigest(), 16) % 101
    line = next(t for lim, t in D.LOVE_LINES if pct >= lim)
    await send(bot, cid, "<b>%s</b>\n\n❤️ %s و %s\n<code>%s</code> <b>%d%%</b>\n%s" % (
        TAG["love"], _ment(m.from_user.id, _name(m.from_user)), _ment(r.from_user.id, _name(r.from_user)), bar(pct / 100, 14), pct, line), reply=r.message_id)


async def who(m, question):
    bot, cid = m.bot, m.chat.id
    if not _rate(cid, m.from_user.id, "who", 10):
        return
    people = _active_people(cid)
    if not people:
        return
    uid, name = random.choice(people[:60])
    await send(bot, cid, "<b>%s</b>\n\n<i>کی %s؟</i>\n\n%s %s!" % (TAG["who"], _h(question), random.choice(D.WHO_FUN), _ment(uid, name)), reply=m.message_id)


# ---------------- 8. فال حافظ ----------------
async def _faal():
    import aiohttp
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15)) as s:
            async with s.get("https://api.ganjoor.net/api/ganjoor/hafez/faal", headers={"User-Agent": "WakhanGuard"}) as r:
                d = await r.json(content_type=None)
        lines = [l.strip() for l in (d.get("plainText") or "").replace("\r", "").split("\n") if l.strip()]
        rec = [x.get("mp3Url") for x in (d.get("recitations") or []) if x.get("mp3Url")]
        return {"id": d.get("id"), "title": d.get("title") or "", "lines": lines, "summary": d.get("poemSummary") or "", "mp3": rec[0] if rec else ""}
    except Exception as e:
        P._log("faal: %s" % type(e).__name__)
        return None


async def _tabir(f):
    try:
        import wai
        if wai.ready():
            prompt = ("This is a ghazal of Hafez used for «فال حافظ». Write a warm, hopeful omen (تعبیر فال) for the reader in Afghan Dari "
                      "(Kabuli wording), 1-2 short sentences, no religious rulings, no predictions about health or money. Answer with the text only.\n\n%s"
                      % "\n".join(f["lines"][:14]))
            out, _ = await asyncio.wait_for(wai._call([{"text": prompt}], as_json=False, timeout=20, temp=0.7), 25)
            if out and len(out) < 400:
                return out.strip()
    except Exception:
        pass
    s = (f.get("summary") or "").split(".")[0].strip()
    return s[:220] if s else "نیتت پاک است؛ صبر کن که گره‌ها یکی‌یکی باز می‌شود."


def _faal_text(f, tabir, full, for_name):
    lines = f["lines"] if full else f["lines"][:4]
    beyts = []
    for i in range(0, len(lines), 2):
        beyts.append("<i>%s</i>\n<i>%s</i>" % (_h(lines[i]), _h(lines[i + 1]) if i + 1 < len(lines) else ""))
    more = "" if full or len(f["lines"]) <= 4 else "\n…"
    return "<b>%s</b> · %s\n<i>برای %s</i>\n\n%s%s\n\n<b>تعبیر:</b> %s" % (TAG["hafez"], _h(f["title"]), _h(for_name), "\n\n".join(beyts), more, _h(tabir))


def _faal_kb(f, uid, full):
    row = [P.B("فال دیگر", "wp:G:hf:%d" % uid, None, "refresh")]
    if f.get("mp3"):
        row.insert(0, P.B("شنیدن دکلمه", "wp:G:ha:%d" % uid, "success", "music"))
    rows = [row]
    if not full and len(f["lines"]) > 4:
        rows.append([P.B("غزل کامل", "wp:G:hg:%d" % uid, None, "text")])
    return P.KB(rows)


FAAL = {}   # message id -> (faal, tabir)


async def hafez(bot, cid, user, mid=0, reply=0):
    day = time.strftime("%Y%m%d")
    k = (user.id, day)
    if FAAL_DAY.get(k, 0) >= 5:
        return await P.toast(bot, cid, user.id, "📜 امروز 5 فال گرفتی؛ فردا دوباره بیا 🌙")
    f = await _faal()
    if not f or not f["lines"]:
        return await P.toast(bot, cid, user.id, "📜 دیوان حافظ همین حالا باز نشد؛ کمی بعد دوباره امتحان کن.")
    FAAL_DAY[k] = FAAL_DAY.get(k, 0) + 1
    tabir = await _tabir(f)
    text = _faal_text(f, tabir, False, _name(user))
    if mid:
        await edit(bot, cid, mid, text, _faal_kb(f, user.id, False))
    else:
        mid = await send(bot, cid, text, _faal_kb(f, user.id, False), reply=reply)
    FAAL[mid] = (f, tabir)
    while len(FAAL) > 500:
        FAAL.pop(next(iter(FAAL)))


# ---------------- one menu for everything ----------------
MENU = [("word", "حدس کلمه", "text"), ("quiz", "مسابقه", "help"), ("tot", "این یا آن", "game"), ("td", "حقیقت یا جرأت", "fire"),
        ("riddle", "معما", "ai"), ("hafez", "فال حافظ", "note"), ("love", "عشق‌سنج", "heart"), ("who", "کی؟", "eye")]


def menu_page(cid, uid):
    run = GAME.get(cid)
    head = "%s <b>بازی‌ها</b>\n\nیکی را بزن تا همین حالا در گروپ شروع شود." % P.E("game", "🎮")
    if run and not run.get("done"):
        head += "\n\n<i>%s در جریان است؛ بازی تازه بعد از آن شروع می‌شود.</i>" % TAG.get(run["kind"], "")
    st = streak_of(cid, uid)
    if st > 1:
        head += "\n\n🔥 رگهٔ تو: <b>%d روز</b>%s" % (st, " · امتیاز دوبرابر!" if st >= 7 else "")
    head += "\n\n🎲 <i>تاس از حساب خودت: فقط ایموجی</i> 🎲 🎯 🏀 ⚽ 🎳 🎰 <i>را بفرست، یا بنویس «تاس».</i>"
    rows = []
    for i in range(0, len(MENU), 2):
        rows.append([P.B(fa, "wp:G:m:" + k, "success" if k in ("word", "quiz") else None, ic) for k, fa, ic in MENU[i:i + 2]])
    rows.append([P.B("برترین‌های بازی", "wp:G:m:lb", None, "stats")])
    rows.append([P.B("بستن", "wp:x", "danger", "no")])
    return head, P.KB(rows)


async def menu_action(q, k):
    bot, cid, u = q.bot, q.message.chat.id, q.from_user
    run = GAME.get(cid)
    busy = run and not run.get("done")
    if k.startswith("d") and k[1:].isdigit():
        await q.answer()
        if _rate(cid, u.id, "dice", 3):
            await P.api(bot, "sendDice", chat_id=cid, emoji=["🎲", "🎯", "🏀", "⚽", "🎳", "🎰"][int(k[1:]) % 6])
        return
    if k == "love":
        return await q.answer("روی پیام کسی ریپلای کن و «عشق‌سنج» بنویس 💘", show_alert=True)
    if k == "who":
        return await q.answer("بنویس: «کی از همه خوش‌خنده‌تره؟» — ربات یک نفر را انتخاب می‌کند 👀", show_alert=True)
    if k == "lb":
        await q.answer()
        await P.close(bot, cid, u.id)
        return await send(bot, cid, leaderboard(cid))
    if k == "hafez":
        await q.answer()
        await P.close(bot, cid, u.id)
        return await hafez(bot, cid, u)
    if busy:
        return await q.answer("%s در جریان است؛ «توقف بازی» یا صبر کن." % TAG.get(run["kind"], "یک بازی"), show_alert=True)
    if not _rate(cid, u.id, "start", 10):
        return await q.answer("کمی صبر کن…")
    await q.answer("شروع شد 🎮")
    await P.close(bot, cid, u.id)
    if k == "word":
        await start_word(bot, cid, u.id, "medium")
    elif k == "quiz":
        await quiz_picker(bot, cid, u.id)
    elif k == "tot":
        await start_tot(bot, cid, u.id)
    elif k == "td":
        asyncio.get_running_loop().create_task(td_lobby(bot, cid, u.id, _name(u)))
    elif k == "riddle":
        asyncio.get_running_loop().create_task(start_riddle(bot, cid, u.id))


# ---------------- callbacks ----------------
async def on_callback(q):
    bot = q.bot
    msg = q.message
    if msg is None:
        return await q.answer()
    cid, uid = msg.chat.id, q.from_user.id
    parts = (q.data or "").split(":")
    act = parts[2] if len(parts) > 2 else ""
    g = APP["group"](cid)
    if not APP["active"](g) or not enabled(g):
        return await q.answer("بازی در این گروپ خاموش است.", show_alert=True)
    gm = GAME.get(cid)
    if act == "m":
        return await menu_action(q, parts[3] if len(parts) > 3 else "")
    if act == "lb":
        await q.answer()
        return await send(bot, cid, leaderboard(cid))
    if act == "w":
        if gm and not gm.get("done"):
            return await q.answer("یک بازی در جریان است.", show_alert=True)
        await q.answer("شروع شد")
        return await start_word(bot, cid, uid, parts[3] if len(parts) > 3 and parts[3] in LEVEL_FA else "medium")
    if act == "q":
        if gm and not gm.get("done"):
            return await q.answer("یک بازی در جریان است.", show_alert=True)
        await q.answer()
        return await quiz_picker(bot, cid, uid, msg.message_id)
    if act in ("qc", "qs"):
        cat, lvl, owner = parts[3], int(parts[4]), int(parts[5])
        if uid != owner:
            return await q.answer("دسته را کسی انتخاب می‌کند که مسابقه را شروع کرد.", show_alert=True)
        if act == "qc":
            await q.answer()
            return await quiz_picker(bot, cid, owner, msg.message_id, cat, lvl)
        if gm and not gm.get("done"):
            return await q.answer("یک بازی در جریان است.", show_alert=True)
        await q.answer("شروع شد")
        asyncio.get_running_loop().create_task(run_quiz(bot, cid, owner, cat, lvl, msg.message_id))
        return
    if act == "tv":
        if not gm or gm.get("kind") != "tot" or gm.get("done") or gm.get("mid") != msg.message_id:
            return await q.answer("رای‌گیری تمام شده.")
        choice = int(parts[3])
        gm["votes"][uid] = choice
        gm["dirty"] = True
        return await q.answer("رای تو: %s" % gm["pair"][choice])
    if act == "tot":
        if gm and not gm.get("done"):
            return await q.answer("یک بازی در جریان است.", show_alert=True)
        await q.answer()
        return await start_tot(bot, cid, uid)
    if act in ("tj", "tl", "ts", "tc", "tn", "te"):
        if not gm or gm.get("kind") != "td" or gm.get("mid") != msg.message_id or gm.get("done"):
            return await q.answer("این بازی تمام شده؛ «حقیقت یا جرأت» بزن تا تازه شروع شود.")
        if act == "tj":
            if uid in gm["players"]:
                return await q.answer("تو در بازی هستی ✋")
            if len(gm["players"]) >= TD_MAX:
                return await q.answer("بازی پر است (%d نفر)." % TD_MAX, show_alert=True)
            gm["players"][uid] = _name(q.from_user)
            gm["misses"].pop(uid, None)
            await q.answer("خوش آمدی ✋")
            if gm["phase"] == "lobby":
                await edit(bot, cid, gm["mid"], _td_lobby_text(gm), _td_lobby_kb())
            return
        if act == "tl":
            if uid not in gm["players"]:
                return await q.answer()
            gm["players"].pop(uid, None)
            await q.answer("بیرون شدی")
            if gm["phase"] == "lobby":
                await edit(bot, cid, gm["mid"], _td_lobby_text(gm), _td_lobby_kb())
            return
        rights, role = await P.rights_of(bot, cid, uid)
        boss = uid == gm["by"] or role is not None
        if act == "ts":
            if gm["phase"] != "lobby":
                return await q.answer()
            if not boss:
                return await q.answer("شروع را کسی می‌زند که بازی را راه انداخت.", show_alert=True)
            if len(gm["players"]) < TD_MIN:
                return await q.answer("کم‌کم %d بازیکن لازم است." % TD_MIN, show_alert=True)
            gm["phase"] = "starting"
            await q.answer("شروع شد 🎡")
            asyncio.get_running_loop().create_task(td_spin(bot, cid, gm))
            return
        if act == "tc":
            if gm["phase"] != "turn" or gm.get("picked"):
                return await q.answer()
            if uid != gm["who"]:
                return await q.answer("نوبت %s است 😉" % gm["players"].get(gm["who"], ""), show_alert=True)
            gm["picked"] = parts[3]
            gm["misses"].pop(uid, None)
            item = random.choice(D.TRUTH if parts[3] == "t" else D.DARE)
            await q.answer()
            return await edit(bot, cid, gm["mid"], "<b>%s</b> · دور %d · %d بازیکن\n\n%s %s را انتخاب کرد:\n\n<b>«%s»</b>" % (
                TAG["td"], gm["round"], len(gm["players"]), _ment(gm["who"], gm["players"].get(gm["who"], "")),
                "حقیقت" if parts[3] == "t" else "جرأت", _h(item)), _td_turn_kb(True))
        if act == "tn":
            if not gm.get("picked"):
                return await q.answer()
            if uid not in gm["players"] and not boss:
                return await q.answer("فقط بازیکن‌ها نفر بعدی را می‌زنند؛ اول «من هم هستم» بزن.", show_alert=True)
            gm["picked"] = "next"
            await q.answer()
            asyncio.get_running_loop().create_task(td_spin(bot, cid, gm))
            return
        if act == "te":
            if not boss:
                return await q.answer("پایان را کسی می‌زند که بازی را راه انداخت.", show_alert=True)
            gm["done"] = True
            GAME.pop(cid, None)
            await q.answer("تمام شد")
            return await edit(bot, cid, gm["mid"], "<b>%s</b>\n\nبازی تمام شد 🎉 %d دور بازی شد؛ ممنون از همه!" % (TAG["td"], gm["round"]))
    if act == "ra":
        if not gm or gm.get("kind") != "riddle" or gm.get("mid") != msg.message_id:
            return await q.answer()
        rights, role = await P.rights_of(bot, cid, uid)
        if uid != gm["by"] and role is None:
            return await q.answer("جواب را کسی نشان می‌دهد که معما را شروع کرد.", show_alert=True)
        await q.answer()
        return await riddle_end(bot, cid, gm, None)
    if act == "rn":
        if gm and not gm.get("done"):
            return await q.answer("یک بازی در جریان است.", show_alert=True)
        await q.answer()
        asyncio.get_running_loop().create_task(start_riddle(bot, cid, uid))
        return
    if act in ("hf", "ha", "hg"):
        owner = int(parts[3])
        if uid != owner:
            return await q.answer("این فال مال کسی دیگر است؛ خودت «فال حافظ» بزن 📜", show_alert=True)
        v = FAAL.get(msg.message_id)
        if act == "hf":
            await q.answer()
            return await hafez(bot, cid, q.from_user, mid=msg.message_id)
        if not v:
            return await q.answer("این فال کهنه شده؛ دوباره «فال حافظ» بزن.", show_alert=True)
        f, tabir = v
        if act == "hg":
            await q.answer()
            return await edit(bot, cid, msg.message_id, _faal_text(f, tabir, True, _name(q.from_user)), _faal_kb(f, owner, True))
        await q.answer("دکلمه می‌آید…")
        ok, res = await P.api(bot, "sendAudio", chat_id=cid, audio=f["mp3"], title=f["title"], performer="حافظ",
                              reply_parameters={"message_id": msg.message_id, "allow_sending_without_reply": True}, disable_notification=True)
        if not ok:
            P._log("faal audio: %s" % res)
        return
    return await q.answer()


# ---------------- text commands ----------------
async def handle_text(m, tx):
    """True when the message was a game command (consumed)"""
    bot, cid, u = m.bot, m.chat.id, m.from_user
    g = APP["group"](cid)
    gm = GAME.get(cid)
    # answers to running games (never consumed)
    if gm and not gm.get("done"):
        if gm["kind"] == "word":
            await word_answer(m, gm)
        elif gm["kind"] == "riddle":
            await riddle_answer(m, gm)
    if MENU_RX.match(tx):
        if not enabled(g):
            return False
        await APP["_del"](bot, cid, m.message_id)
        await P.show(bot, cid, u.id, *menu_page(cid, u.id), page="gm", home="gm")
        return True
    mt = DICE_RX.match(tx)
    hit = mt or WORD_RX.match(tx) or QUIZ_RX.match(tx) or TOT_RX.match(tx) or TD_RX.match(tx) or RID_RX.match(tx) or LOVE_RX.match(tx) \
        or HAFEZ_RX.match(tx) or LB_RX.match(tx) or STOP_RX.match(tx)
    wm = WHO_RX.match(tx)
    if not hit and not wm:
        return False
    if not enabled(g):
        return False
    if wm:
        await who(m, wm.group(1))
        return False      # the question itself stays in the chat
    if mt:
        await dice(m, DICE[mt.group(1).lower()])
        return True
    await APP["_del"](bot, cid, m.message_id)
    if STOP_RX.match(tx):
        if gm and not gm.get("done"):
            rights, role = await P.rights_of(bot, cid, u.id)
            if u.id == gm.get("by") or role:
                gm["done"] = True
                GAME.pop(cid, None)
                await P.toast(bot, cid, u.id, "🎮 بازی متوقف شد.")
        return True
    if LB_RX.match(tx):
        if _rate(cid, 0, "lb", 20):
            await send(bot, cid, leaderboard(cid))
        return True
    if LOVE_RX.match(tx):
        await love(m)
        return True
    if HAFEZ_RX.match(tx):
        if _rate(cid, u.id, "faal", 10):
            await hafez(bot, cid, u, reply=0)
        return True
    if not _rate(cid, u.id, "start", 10):
        return True
    if await _busy(m):
        return True
    mt = WORD_RX.match(tx)
    if mt:
        lv = {"آسان": "easy", "متوسط": "medium", "سخت": "hard"}.get(mt.group(2) or "", "medium")
        await start_word(bot, cid, u.id, lv)
    elif QUIZ_RX.match(tx):
        await quiz_picker(bot, cid, u.id)
    elif TOT_RX.match(tx):
        await start_tot(bot, cid, u.id)
    elif TD_RX.match(tx):
        asyncio.get_running_loop().create_task(td_lobby(bot, cid, u.id, _name(u)))
    elif RID_RX.match(tx):
        asyncio.get_running_loop().create_task(start_riddle(bot, cid, u.id))
    return True


# ---------------- بازی روز ----------------
async def daily_loop():
    done = set()
    while True:
        await asyncio.sleep(50)
        try:
            bot = APP.get("BOT")
            if not bot:
                continue
            with _db() as c:
                rows = c.execute("select chat_id from groups").fetchall()
            for (cid,) in rows:
                g = APP["group"](cid)
                h = g["s"].get("game_daily")
                if h is None or int(h) < 0 or not APP["active"](g) or not enabled(g):
                    continue
                now = _local(cid)
                key = (cid, now.strftime("%Y%m%d"))
                if now.hour == int(h) and now.minute < 5 and key not in done and cid not in GAME:
                    done.add(key)
                    await send(bot, cid, "🎮 <b>بازی روز</b> شروع شد! هر کس زودتر کلمه را درست بنویسد امتیاز می‌گیرد 🔥")
                    await start_word(bot, cid, 0, "medium")
        except Exception as e:
            P._log("daily game: %s" % e)


def install(app, panel):
    global P
    P = panel
    APP.update(app)
    tables()
    if _S["daily"] is None:
        try:
            _S["daily"] = asyncio.get_running_loop().create_task(daily_loop())
        except Exception:
            pass
