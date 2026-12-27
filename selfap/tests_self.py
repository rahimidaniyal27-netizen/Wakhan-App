"""Tests with a fake Telegram: nothing here goes online. Run: python -m pytest -q selfap/tests_self.py"""
import asyncio
import datetime
import os
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

os.environ["SELF_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, str(Path(__file__).resolve().parent))
import self as S  # noqa: E402
import selfbot as B  # noqa: E402

ME = 1
S.MEDIA.mkdir(parents=True, exist_ok=True)


class Flood(Exception):
    seconds = 500


class Client:
    """remembers everything that would have been sent"""
    def __init__(self):
        self.sent, self.people, self.first, self.last, self.about, self.changes, self.fail = [], {}, "Ali", "Ahmadi", "my bio", [], None

    async def send_message(self, to, text, **k):
        self.sent.append((to, text))

    async def send_file(self, to, f, caption="", **k):
        self.sent.append((to, caption))

    async def get_entity(self, x):
        return self.people[x]

    async def get_me(self):
        return NS(first_name=self.first, last_name=self.last)


class Msg:
    def __init__(self, text="", uid=5, mid=1, out=False, age=0, **k):
        self.raw_text, self.id, self.out, self.media, self.action = text, mid, out, None, None
        self.date = datetime.datetime.fromtimestamp(time.time() - age, datetime.timezone.utc)
        self.deleted, self.edited, self.entities = [], [], None
        self.__dict__.update(k)

    async def delete(self, revoke=True):
        self.deleted.append(revoke)

    async def edit(self, t, **k):
        self.edited.append(t)
        self.style = [(type(x).__name__[13:], x.offset, x.length) for x in k.get("formatting_entities") or []]


class Ev:
    is_reply = False
    is_private = True

    def __init__(self, m, uid=5, bot=False, chat=None):
        self.message, self.raw_text, self.chat_id, self.out = m, m.raw_text, chat or uid, []
        self.u = NS(id=uid, bot=bot, first_name="Sara", last_name=None)

    async def get_sender(self):
        return self.u

    async def reply(self, t, **k):
        self.out.append(t)

    async def get_chat(self):
        return self.u

    async def get_input_chat(self):
        return self.chat_id

    async def get_reply_message(self):
        return self.replied

    async def delete(self):
        await self.message.delete()


@pytest.fixture
def b(tmp_path):
    x = S.Self(Client(), S.Store(tmp_path / "x.db"), ME, gap=0)
    x.st.update(lambda s: s.update(typing=0))

    async def no(uid):
        return False
    x.ask_protected = no

    async def read(bio):
        d = {"first": x.cl.first, "last": x.cl.last}
        return {**d, "bio": x.cl.about} if bio else d

    async def write(ch):
        if x.cl.fail:
            raise x.cl.fail
        x.cl.changes.append(dict(ch))
        x.cl.first, x.cl.last, x.cl.about = ch.get("first", x.cl.first), ch.get("last", x.cl.last), ch.get("bio", x.cl.about)
    x.read_profile, x.write_profile = read, write
    return x


def go(*coros):
    async def f():
        r = [await c for c in coros]
        while [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]:
            await asyncio.sleep(0.01)
        return r
    return asyncio.run(f())


def cmd(b, text):
    e = Ev(Msg(text, out=True), uid=ME)
    go(b.on_out(e))
    return e.out[-1] if e.out else None


def incoming(b, text, uid=5, mid=1, **k):
    bot = k.pop("bot", False)
    e = Ev(Msg(text, mid=mid, **k), uid=uid, bot=bot)
    go(b.on_private(e))
    return e.out


@pytest.fixture
def now(monkeypatch):
    t = NS(v=time.time())
    monkeypatch.setattr(S.time, "time", lambda: t.v)
    return t


# ---- protection ----
def test_deleted_and_edited(b):
    incoming(b, "hello <b>", mid=7)
    m = Msg("new", mid=7)
    go(b.on_edit(Ev(m)))
    go(b.on_delete(NS(chat_id=None, deleted_ids=[7])))
    cards = [b.q.get_nowait()[0] for _ in range(b.q.qsize())]
    assert "hello &lt;b&gt;" in cards[0] and "new" in cards[1] and b.st.count() == 0


@pytest.mark.parametrize("k", [dict(ttl_period=60), dict(noforwards=True), dict(media=NS(ttl_seconds=5))])
def test_never_stored(b, k):
    incoming(b, "x", **k)
    assert b.st.count() == 0


def test_login_codes_and_bots_never_stored_or_answered(b):
    cmd(b, "منشی روشن")
    assert not incoming(b, "code 12345", uid=S.TELEGRAM) and not incoming(b, "hi", bot=True) and b.st.count() == 0


def test_protected_chat_not_stored_and_error_counts_as_protected(b):
    async def yes(uid):
        return True

    async def err(uid):
        raise Flood()
    b.ask_protected = yes
    incoming(b, "a", mid=1)
    b.shield.clear()
    b.ask_protected = err
    incoming(b, "a", mid=2)
    assert b.st.count() == 0 and b.shield[5][0] > time.time() + 400


def test_keep_days_is_used_and_files_go(b, tmp_path):
    f = S.MEDIA / "old"
    f.write_text("x")
    b.st.add(1, 5, "n", "x", "", int(time.time()) - 2 * 86400)
    b.st.set_file(1, f)
    b.st.clean()
    assert b.st.count() == 1
    b.st.update(lambda s: s.update(keep_days=1))
    b.st.clean()
    assert b.st.count() == 0 and not f.exists()


def test_silent_only_on_my_side(b):
    b.cl.people["@sara_x"] = NS(id=5, first_name="Sara", last_name=None)
    assert "بی‌صدا" in cmd(b, "سکوت @sara_x")
    m = Msg("hi")
    go(b.on_private(Ev(m)))
    assert m.deleted == [False] and b.st.count() == 0
    cmd(b, "حذف سکوت @sara_x")
    assert b.st.conf()["silent"] == {}


def test_a_group_is_no_person(b):
    b.cl.people["@group_x"] = NS(id=9, title="g")
    assert "پیدا نشد" in cmd(b, "استثنا @group_x")


# ---- automatic answers ----
def test_away_text_command_and_once_per_gap(b):
    assert "ذخیره شد" in cmd(b, "متن منشی = نیستم {نام}\nبعداً")
    cmd(b, "منشی روشن")
    assert incoming(b, "a") == ["نیستم Sara\nبعداً"]
    assert incoming(b, "b") == []
    b2 = S.Self(b.cl, b.st, ME)                     # restart: still not a second time
    b2.ask_protected = b.ask_protected
    assert incoming(b2, "c") == []


def test_old_messages_after_restart_get_no_answer(b):
    cmd(b, "منشی روشن")
    cmd(b, "پاسخ سلام = خوبی")
    assert incoming(b, "x", age=600) == [] and incoming(b, "سلام", uid=6, age=600) == []
    assert len(b.st.report()) == 2                  # but he hears that they wrote


def test_quiet_where_i_just_wrote(b):
    cmd(b, "منشی روشن")
    go(b.on_out(Ev(Msg("hi", out=True), uid=5)))
    assert incoming(b, "x") == []


def test_report_names_who_wrote_again(b):
    cmd(b, "منشی روشن")
    incoming(b, "x")
    go(b.on_out(Ev(Msg("ok", out=True), uid=5)))
    assert b.st.report() == []
    incoming(b, "y")
    assert "1 نفر" in cmd(b, "منشی خاموش")


def test_report_when_switched_off_in_panel(b):
    cmd(b, "منشی روشن")
    incoming(b, "x")
    b.st.update(lambda s: s.update(away=0))
    b.watch_away()
    b.watch_away()
    assert b.q.qsize() == 1


def test_keyword_modes_and_switch(b):
    cmd(b, "پاسخ قیمت = 5")
    cmd(b, "پاسخ هرجا آدرس = کابل")
    assert incoming(b, "قیمت؟", uid=11) == ["5"] and incoming(b, "قیمت چند", uid=12) == [] and incoming(b, "آدرس را بده", uid=13) == ["کابل"]
    cmd(b, "پاسخ‌ها خاموش")
    assert incoming(b, "قیمت", uid=14) == []
    assert "پاک شد" in cmd(b, "حذف پاسخ قیمت")


def test_empty_answer_is_refused(b):
    assert cmd(b, "پاسخ سلام = |") is None and b.st.kw_all() == []


def test_two_automatic_accounts_stop(b, now):
    cmd(b, "پاسخ هرجا سلام = سلام")
    n = 0
    for i in range(100):                            # 100 different texts, one every 5 seconds
        now.v += 5
        n += len(incoming(b, "سلام %d" % i))
    assert n == S.AUTO_PERSON


def test_same_text_once(b, now):
    cmd(b, "پاسخ سلام = خوبی")
    r = []
    for _ in range(3):
        now.v += 60
        r += incoming(b, "سلام")
    assert r == ["خوبی"]


def test_limit_per_minute(b, now):
    cmd(b, "منشی روشن")
    assert sum(len(incoming(b, "x", uid=100 + i)) for i in range(20)) == S.AUTO_MINUTE
    now.v += 61
    assert len(incoming(b, "x", uid=119)) == 1       # a refused person is not lost, the next message is answered


def test_floodwait_stops_all_answers_also_after_restart(b, now):
    cmd(b, "منشی روشن")
    e = Ev(Msg("x"), uid=5)

    async def boom(*a, **k):
        raise Flood()
    e.reply = boom
    go(b.on_private(e))
    b2 = S.Self(b.cl, b.st, ME)
    b2.ask_protected = b.ask_protected
    now.v += 400
    assert incoming(b2, "x", uid=6) == []
    now.v += 200
    assert len(incoming(b2, "x", uid=7)) == 1


# ---- profile ----
def test_clock_on_and_back(b, now):
    cmd(b, "ساعت روشن")
    go(b.profile())
    assert b.cl.last.startswith("Ahmadi ") and S.CLOCK_TAIL.search(b.cl.last) and list(b.cl.changes[0]) == ["last"]
    go(b.profile())
    assert len(b.cl.changes) == 1                   # nothing new: no call
    now.v += 300
    go(b.profile())
    assert len(b.cl.changes) == 2 and b.cl.last.count(":") == 1
    cmd(b, "ساعت خاموش")
    now.v += 61
    go(b.profile())
    assert b.cl.last == "Ahmadi" and b.st.val("prof") == {"base": {}, "set": {}}


def test_changed_by_hand_is_kept(b, now):
    cmd(b, "ساعت روشن")
    go(b.profile())
    b.cl.last = "Karimi " + b.cl.last.split()[-1]
    now.v += 300
    go(b.profile())
    assert b.cl.last.startswith("Karimi ") and b.cl.last.count(":") == 1
    b.cl.last = "Own"
    cmd(b, "ساعت خاموش")
    now.v += 61
    go(b.profile())
    assert b.cl.last == "Own"


def test_no_family_name(b, now):
    b.cl.last = ""
    cmd(b, "ساعت روشن")
    go(b.profile())
    assert len(b.cl.last) == 5
    cmd(b, "ساعت خاموش")
    now.v += 61
    go(b.profile())
    assert b.cl.last == ""


def test_names_and_bio(b, now):
    assert "اول" in cmd(b, "بیو روشن")
    assert "❌" in cmd(b, "نام‌ها = یکی") and "❌" in cmd(b, "بیو = " + "x" * 71)
    cmd(b, "نام‌ها = A | B")
    cmd(b, "بیو = ساعت {ساعت}")
    cmd(b, "نام چرخشی روشن")
    cmd(b, "بیو روشن")
    seen = set()
    for _ in range(4):
        go(b.profile())
        seen.add(b.cl.first)
        assert b.cl.about.startswith("ساعت ") and "{" not in b.cl.about
        now.v += 6 * 3600
    assert seen == {"A", "B"}
    b.st.update(lambda s: s.update(names_on=0, bio_on=0))
    go(b.profile())
    assert (b.cl.first, b.cl.about, b.cl.last) == ("Ali", "my bio", "Ahmadi")


def test_flood_waits_then_tries_again_and_keeps_own_name(b, now):
    cmd(b, "بیو = ثابت")
    cmd(b, "بیو روشن")
    b.cl.fail = Flood()
    go(b.profile())
    b.cl.fail = None
    now.v += 400
    go(b.profile())
    assert b.cl.changes == []
    now.v += 200
    go(b.profile())
    assert b.cl.about == "ثابت"
    b.st.update(lambda s: s.update(bio_on=0))
    now.v += 61
    go(b.profile())
    assert b.cl.about == "my bio"


def test_fast_switching_is_limited(b, now):
    for i in range(20):
        b.st.update(lambda s: s.update(clock=1 - s["clock"]))
        go(b.profile())
        now.v += 5
    assert len(b.cl.changes) <= 2


@pytest.mark.parametrize("font", list(S.FONTS))
def test_long_name_and_fonts(font):
    w = S.profile_want({**S.DEFAULTS, "clock": 1, "font": font}, {"last": "😀" * 60}, time.time())
    assert S.tg_len(w["last"]) <= 64 and S.CLOCK_TAIL.search(w["last"])


def test_off_by_default(b):
    go(b.profile())
    assert b.cl.changes == [] and incoming(b, "x") == []


def test_real_requests_match_telethon():
    from telethon.tl.functions.account import UpdateProfileRequest
    calls = []

    class C(Client):
        async def __call__(self, r):
            calls.append(r)
    asyncio.run(S.Self(C(), S.Store(":memory:"), ME).write_profile({"last": ""}))
    assert isinstance(calls[0], UpdateProfileRequest) and calls[0].first_name is None and calls[0].last_name == "" and bytes(calls[0])


def test_unconfirmed_write_never_becomes_his_name(b, now):
    cmd(b, "نام‌ها = A1 | A2 | A3")
    cmd(b, "نام چرخشی روشن")
    write = b.write_profile

    async def lost(ch):                             # reaches Telegram, the answer does not come back
        await write(ch)
        raise ConnectionError()

    async def dead(ch):
        raise ConnectionError()
    b.write_profile = lost
    go(b.profile())
    for w in (dead, dead, write):
        b.write_profile = w
        now.v += 6 * 3600
        go(b.profile())
    b.st.update(lambda s: s.update(names_on=0))
    now.v += 61
    go(b.profile())
    assert b.cl.first == "Ali"


def test_name_stored_differently_by_telegram(b, now):
    cmd(b, "ساعت روشن")
    write = b.write_profile

    async def odd(ch):
        await write(ch)
        b.cl.last = b.cl.last.replace(" ", "  ")
        return {"last": b.cl.last}
    b.write_profile = odd
    for _ in range(3):
        go(b.profile())
        now.v += 300
    b.st.update(lambda s: s.update(clock=0))
    b.write_profile = write
    go(b.profile())
    assert b.cl.last == "Ahmadi"


def test_protection_switched_later_real_updates(b):
    """real telethon objects: which handler sees the service line?"""
    from telethon import events
    from telethon.tl import types as T
    act = T.MessageActionNoForwardsToggle(prev_value=False, new_value=True)
    up = T.UpdateNewMessage(T.MessageService(id=3, peer_id=T.PeerUser(5), date=None, action=act, out=True), 1, 1)
    assert events.NewMessage.build(up) is None
    incoming(b, "a", mid=1)

    async def yes(uid):
        return True
    b.ask_protected = yes
    go(b.on_service(up))
    incoming(b, "b", mid=2)
    assert b.st.count() == 1


def test_forwarded_text_is_no_command(b):
    e = Ev(Msg("پاسخ هرجا سلام = spam", out=True, fwd_from=object()), uid=ME)
    go(b.on_out(e))
    assert b.st.kw_all() == [] and e.out == []


def test_limited_account_rests_a_day(b, now):
    cmd(b, "منشی روشن")
    e = Ev(Msg("x"), uid=5)

    async def boom(*a, **k):
        raise type("PeerFloodError", (Exception,), {})()
    e.reply = boom
    go(b.on_private(e))
    now.v += 80000
    assert incoming(b, "x", uid=6) == []


@pytest.mark.parametrize("off,on", [("سلف خاموش", "سلف فعال"), ("سلف غیرفعال", "سلف روشن"), ("سلف غیر‌فعال", "فعال سلف")])
def test_whole_self_by_word(b, off, on):
    b.st.update(lambda s: s.update(clock=1, edit=0))
    before = {k: b.st.conf()[k] for k in S.SWITCHES}
    assert "خاموش شد" in cmd(b, off) and not B.is_on(b.st.conf())
    assert "روشن شد" in cmd(b, on) and "روشن شد" in cmd(b, on)
    assert {k: b.st.conf()[k] for k in S.SWITCHES} == before


def test_off_deletes_nothing_and_on_restores_after_one_switch(b):
    b.st.update(lambda s: s.update(silent={"5": "A"}))
    cmd(b, "سلف خاموش")
    m = Msg("hi")
    go(b.on_private(Ev(m)))
    assert m.deleted == [] and b.st.count() == 0
    cmd(b, "ساعت روشن")
    cmd(b, "سلف روشن")
    s = b.st.conf()
    assert s["del"] and s["edit"] and s["kw_on"] and s["clock"]
    go(b.on_private(Ev(m)))
    assert m.deleted == [False]


# ---- the bot, through the real aiogram dispatcher ----
@pytest.fixture
def panel(tmp_path):
    from aiogram import Bot, Dispatcher
    from aiogram.client.session.base import BaseSession
    from aiogram.types import Message, MessageId, Update
    out, mid, bad, strip = [], [1000], [], []

    class Sess(BaseSession):
        async def close(self):
            pass

        async def make_request(self, bot, method, timeout=None):
            out.append(method)
            mid[0] += 1
            if bad and "icon_custom_emoji_id" in repr(method):
                raise bad[0](method=method, message="DOCUMENT_INVALID")
            name = type(method).__name__
            if name == "SendMessage":
                k = None if strip or not method.reply_markup else {"inline_keyboard": [[b.model_dump(exclude_none=True) for b in r] for r in method.reply_markup.inline_keyboard]}
                return Message.model_validate({"message_id": mid[0], "date": 1, "chat": {"id": 1, "type": "private"}, "text": "x", "reply_markup": k})
            return MessageId(message_id=mid[0]) if name == "CopyMessage" else True

        async def stream_content(self, *a, **k):
            yield b""
    db = S.Store(tmp_path / "p.db")
    dp = Dispatcher()
    B.install(dp, db, ME)
    n = [0]

    def post():
        out.clear()
        asyncio.run(dp["post_panel"](Bot("123456:" + "a" * 35, session=Sess())))
        return list(out)

    def feed(kind, val, uid=ME, inline=True, reply=None, chat=None):
        n[0] += 1
        out.clear()
        user = {"id": uid, "is_bot": False, "first_name": "Zed <b>", "username": "zed_x"}
        msg = {"message_id": n[0], "date": 1, "chat": {"id": chat or uid, "type": "supergroup" if chat else "private"}, "from": user, "text": val or "p"}
        if reply:
            msg["reply_to_message"] = {"message_id": reply, "date": 1, "chat": {"id": uid, "type": "private"}, "text": "c"}
        body = {"say": {"message": msg}, "query": {"inline_query": {"id": "1", "from": user, "query": val, "offset": ""}},
                "tap": {"callback_query": {"id": "1", "from": user, "chat_instance": "1", "data": val,
                                           **({"inline_message_id": "i"} if inline else {"message": msg})}}}[kind]

        async def f():
            bot = Bot("123456:" + "a" * 35, session=Sess())
            await dp.feed_update(bot, Update.model_validate({"update_id": n[0], **body}, context={"bot": bot}))
        asyncio.run(f())
        return list(out)
    return NS(db=db, mid=mid, fail=bad.append, strip=strip, post=post, tap=lambda d, **k: feed("tap", d, **k), say=lambda t, **k: feed("say", t, **k), query=lambda t, **k: feed("query", t, **k))


def buttons(m):
    return [x for r in m.reply_markup.inline_keyboard for x in r]


def test_every_button_of_every_page_works(panel, monkeypatch):
    real = asyncio.sleep
    monkeypatch.setattr(B.asyncio, "sleep", lambda s: real(0))
    panel.db.kw_add("سلام", "any", "text", "x", "")
    panel.db.add(1, 77, "Neu", "x", "", 1)
    panel.db.short_add("ادرس", "کابل")
    panel.db.cloud_add("logo", 5)
    panel.db.rem_add(-1, "08:00", "<b>")
    panel.db.set_val("logins", [{"h": "0", "n": "self", "p": "DE", "t": 1, "me": True}, {"h": "-9223372036854775807", "n": "<x>", "p": "NL", "t": 1, "me": False}])
    panel.db.tally("in", 77, "<b>")
    panel.db.update(lambda s: s.update(react={"8": "R"}, words=["x<y"], autotr={"-1009": "de|گروپ"}))
    panel.db.update(lambda s: s.update(skip={"5": "A"}, silent={"6": "B"}, names=["a", "b"], bio="{ساعت}"))
    todo, seen = ["v:home"], set()
    while todo:
        todo.sort(key=lambda x: x != "x:clearmem")     # empties the list of the last writers: at the very end
        d = todo.pop()
        if d in seen:
            continue
        seen.add(d)
        r = panel.tap(d)
        assert r, d
        assert all(len(m.text or "") <= 200 for m in r if type(m).__name__ == "AnswerCallbackQuery"), d      # Telegram's limit of a pop-up
        for m in r:
            if hasattr(getattr(m, "reply_markup", None), "inline_keyboard"):
                assert m.inline_message_id == "i" and len(m.text) < 4096
                todo += [x.callback_data for x in buttons(m)]
                assert all(len(x.callback_data.encode()) <= 64 for x in buttons(m))
    assert {"v:" + x for x in B.SECTIONS} == {"v:" + x for x in B.ICON} and {"v:" + x for x in B.SECTIONS} | {"g:" + x for x in B.GUIDE} | {"a:" + x for x in B.ASK} | {"v:@" + x for x in B.GROUPS} | {"t:" + x for x in B.GROUP_OF if B.SECTIONS[x][1]} | {"x:off", "x:on", "dskip:5:0", "dsilent:6:0", "dshort:1:0", "dcloud:1:0", "dreact:8:0", "dautotr:-1009:0", "r:", "n:", "b:", "drem:1:0", "c:kill:-9223372036854775807", "k:-9223372036854775807"} | {"l:%s:0" % x for x in B.LISTS if B.SECTIONS[x][1]} <= seen
    assert any(d.startswith("dwords:") for d in seen)
    assert any(d.startswith("dk:") for d in seen) and any(d.startswith("ap:") for d in seen)
    assert not panel.db.kw_all()


def test_inline_panel_only_for_the_owner(panel):
    r = panel.query("panel bio")[0]
    assert r.is_personal and r.cache_time == 0 and "بیو" in r.results[0].input_message_content.message_text
    for q in ("", "panel kwlist", "panel skip", "panel help", "x y"):
        assert panel.query(q)[0].results[0].reply_markup.inline_keyboard
    assert panel.query("panel", uid=9)[0].results == []


def test_stranger_changes_nothing(panel):
    before = panel.db.conf()
    for d in ("x:off", "a:away", "ap:skip:5", "x:clearmem"):
        assert panel.tap(d, uid=9)[0].show_alert
    assert panel.db.conf() == before and S.waiting(panel.db) is None


def test_bot_chat_has_no_settings(panel):
    for uid in (ME, 9):
        for word in ("/start", "پنل", "hello"):
            m = panel.say(word, uid=uid)[-1]
            assert not m.reply_markup or {x.callback_data[:2] for x in buttons(m)} == {"s:"}
    panel.tap("x:off", inline=False)                  # an old panel that still stands there
    assert B.is_on(panel.db.conf())


def test_support_goes_to_owner_and_back(panel):
    assert len(panel.say("hello", uid=9)) == 1        # not asked for support: nothing is passed on
    panel.tap("s:support", uid=9, inline=False)
    r = panel.say("help me", uid=9)
    assert [type(x).__name__ for x in r] == ["SendMessage", "CopyMessage", "SendMessage"]
    assert r[0].chat_id == ME == r[1].chat_id and "Zed &lt;b&gt;" in r[0].text and r[2].chat_id == 9
    copy = panel.mid[0] - 1
    r = panel.say("answer", reply=copy)
    assert type(r[0]).__name__ == "CopyMessage" and r[0].chat_id == 9
    assert "مشتری نیست" in panel.say("answer", reply=3)[0].text
    n = sum(len(panel.say("x", uid=9)) == 3 for _ in range(20))
    assert n == B.SUPPORT_PERSON - 1
    assert not any(type(x).__name__ == "CopyMessage" for x in panel.say("answer", uid=9, reply=copy))


def test_order_once(panel):
    r = panel.tap("s:order", uid=9, inline=False)
    assert r[0].chat_id == ME and "خرید" in r[0].text
    assert panel.tap("s:order", uid=9, inline=False)[0].show_alert
    for d in ("s:home", "s:buy", "s:guide", "s:support", "s:order"):
        assert all(getattr(x, "chat_id", 9) == 9 for x in panel.tap(d, uid=9, inline=False))


class Inline(Client):
    """the account's side of the inline panel"""
    async def inline_query(self, bot, q):
        if self.fail:
            raise self.fail
        cl = self

        class R:
            async def click(self, to):
                cl.sent.append((to, q))
        return [R()]


@pytest.fixture
def sb(b):
    b.cl = Inline()
    b.st.set_val("bot", "x_bot")
    return b


def ask(b, what):
    b.st.set_val("wait", {"what": what, "ts": time.time()})


def test_panel_opens_in_saved_messages(sb):
    assert cmd(sb, "پنل") is None and sb.cl.sent == [("me", "panel home")]
    sb.cl.fail = type("BotInlineDisabledError", (Exception,), {})()
    e = Ev(Msg("پنل", out=True), uid=ME)
    go(sb.on_out(e))
    assert "/setinline" in e.out[0] and "سلف خاموش" in e.out[1]
    sb.st.set_val("bot", None)
    assert cmd(sb, "سلف")


def test_text_for_the_panel_written_in_saved_messages(sb):
    ask(sb, "away")
    cmd(sb, "نیستم {نام}")
    assert sb.st.conf()["away_text"] == "نیستم {نام}" and sb.cl.sent == [("me", "panel away")]
    assert cmd(sb, "a note for me") is None and sb.st.conf()["away_text"] == "نیستم {نام}"
    ask(sb, "kw")
    assert "❌" in cmd(sb, "بدون مساوی") and S.waiting(sb.st) == "kw"
    cmd(sb, "هرجا سلام = خوبی؟")
    assert [(r["key"], r["mode"]) for r in sb.st.kw_all()] == [("سلام", "any")] and S.waiting(sb.st) is None
    ask(sb, "bio")
    cmd(sb, "لغو")
    assert sb.st.conf()["bio"] == "" and S.waiting(sb.st) is None
    ask(sb, "bio")
    cmd(sb, "سلف خاموش")
    assert sb.st.conf()["bio"] == "" and not B.is_on(sb.st.conf())


def test_waiting_ends_and_counts_only_in_saved_messages(sb, now):
    ask(sb, "bio")
    go(sb.on_out(Ev(Msg("to a friend", out=True), uid=5)))
    go(sb.on_out(Ev(Msg("the panel itself", out=True, via_bot_id=3), uid=ME)))
    go(sb.on_out(Ev(Msg("foreign text", out=True, fwd_from=NS(from_id=None)), uid=ME)))
    assert sb.st.conf()["bio"] == ""
    now.v += 700
    cmd(sb, "too late")
    assert sb.st.conf()["bio"] == ""


@pytest.mark.parametrize("m", [Msg("@sara_x", out=True), Msg("https://t.me/sara_x", out=True), Msg("", out=True, contact=NS(user_id=55555)),
                               Msg("hi", out=True, fwd_from=NS(from_id=NS(user_id=55555)))])
def test_add_a_person(sb, m):
    u = NS(id=55555, first_name="Sara", last_name=None)
    sb.cl.people = {"@sara_x": u, "sara_x": u, 55555: u}
    sb.st.add(1, 55555, "Sara", "x", "", 1)
    ask(sb, "skip")
    go(sb.on_out(Ev(m, uid=ME)))
    assert sb.st.conf()["skip"] == {"55555": "Sara"} and sb.st.count() == 0 and sb.cl.sent == [("me", "panel skip")]


def test_hidden_forward_is_explained(sb):
    ask(sb, "silent")
    e = Ev(Msg("@sara_x", out=True, fwd_from=NS(from_id=None)), uid=ME)
    go(sb.on_out(e))
    assert "پیدا نشد" in e.out[0] and sb.st.conf()["silent"] == {}


def test_off_then_on_brings_the_same_back(panel):
    panel.db.update(lambda s: s.update(clock=1, edit=0))
    before = {k: panel.db.conf()[k] for k in S.SWITCHES}
    panel.tap("x:off")
    panel.tap("x:off")                              # double tap
    assert "x:on" in [x.callback_data for x in buttons(panel.tap("v:home")[0])]
    panel.tap("x:on")
    assert {k: panel.db.conf()[k] for k in S.SWITCHES} == before


def test_turn_on_without_text_is_refused(panel):
    assert panel.tap("x:names")[0].show_alert and not panel.db.conf()["names_on"]


# ---- tools for my own messages ----
def mine(b, text, chat=5, reply=None, private=True, bot=False, **k):
    m = Msg(text, mid=100, out=True, **k)
    e = Ev(m, uid=chat, bot=bot)
    e.is_reply, e.replied, e.is_private = bool(reply), reply, private
    go(b.on_out(e))
    return m, e


class Chat(Client):
    def __init__(self, own):
        super().__init__()
        self.own, self.gone, self.later, self.asked = own, [], [], []

    async def iter_messages(self, chat, limit, from_user=None):
        self.asked.append((limit, from_user))
        for i in range(120, 0, -1):
            yield NS(id=i, out=i in self.own and i != getattr(self, "late", None))

    async def delete_messages(self, chat, ids, revoke):
        self.gone.append((chat, ids, revoke))

    async def send_message(self, to, text, **k):
        self.later.append((to, text, k.get("schedule")))
        self.topic = k.get("reply_to")


def test_delete_only_my_own_last_messages(b):
    b.cl = Chat({120, 100, 99, 50, 40, 30})
    mine(b, "سلف حذف 3")
    assert b.cl.gone == [(5, [100, 99, 50, 40], True)]      # the command and 3 more, nothing newer
    b.cl.late = 100                                  # the search does not know the command yet: still only 3 more
    mine(b, "سلف حذف 3", private=False)
    assert b.cl.gone[1] == b.cl.gone[0]
    assert b.cl.asked == [(1000, None), (4, "me")]
    b.cl.gone.clear()
    for t, kw in (("سلف حذف 0", {}), ("سلف حذف 3 تا", {}), ("سلف حذف 3", dict(chat=ME)), ("سلف حذف 3", dict(fwd_from=object())), ("سلف حذف 3", dict(age=600))):
        mine(b, t, **kw)
    assert b.cl.gone == []


@pytest.mark.parametrize("t", ["حذف 10", "ترجمه", "ترجمه آلمانی", "یادآوری 2 ساعت متن", "زمان‌دار 2 ساعت متن", "اطلاعات"])
def test_words_of_the_guard_bot_are_left_alone_in_groups(b, t):
    b.cl = Chat({100, 99})
    cmd(b, "قالب روشن")
    b.st.update(lambda s: s.update(own_scope="all"))

    async def sender():
        raise AssertionError("asked")
    m, e = mine(b, t, private=False, reply=NS(id=1, raw_text="x", get_sender=sender))
    assert b.cl.gone == b.cl.later == m.edited == m.deleted == e.out == [] and b.q.empty()


def test_later_stays_in_the_topic(b):
    b.cl = Chat(set())
    mine(b, "سلف زمان‌دار 5 دقیقه x", private=False, reply_to=NS(forum_topic=True, reply_to_top_id=None, reply_to_msg_id=44))
    assert b.cl.later[0][:2] == (5, "x") and b.cl.topic == 44
    mine(b, "سلف یادآوری 5 دقیقه x", private=False, reply_to=NS(forum_topic=True, reply_to_top_id=44, reply_to_msg_id=50))
    assert b.cl.later[1][0] == "me" and b.cl.topic is None


def test_later_and_reminder(b):
    b.cl = Chat(set())
    m, _ = mine(b, "سلف زمان‌دار ۲ ساعت سلام\nخوبی؟")
    to, text, when = b.cl.later[0]
    assert (to, text) == (5, "سلام\nخوبی؟") and abs(when.timestamp() - time.time() - 7200) < 5 and m.deleted
    m, e = mine(b, "یادآوری 1 روز زنگ بزن", chat=ME)
    assert b.cl.later[1][0] == "me" and "زنگ بزن" in b.cl.later[1][1] and "تنظیم شد" in e.out[0] and not m.deleted
    mine(b, "سلف یادآوری 999 روز x")
    mine(b, "سلف یادآوری کن که بیایی")
    assert len(b.cl.later) == 2


def test_shortcut(b):
    assert "ثبت شد" in cmd(b, "میان‌بر ادرس = کابل <4>")
    assert "دستور است" in cmd(b, "میانبر پنل = x")
    m, _ = mine(b, "ادرس", private=False)
    assert m.edited == ["کابل <4>"]
    assert mine(b, "ادرس من")[0].edited == []
    assert "پاک شد" in cmd(b, "حذف میان‌بر ادرس") and mine(b, "ادرس")[0].edited == []


def test_style_and_signature(b):
    assert mine(b, "hi")[0].edited == []
    assert "اول" in cmd(b, "امضا روشن")
    cmd(b, "امضا = R & K")
    cmd(b, "امضا روشن")
    cmd(b, "قالب روشن")
    for k, (_, name) in S.FORMATS.items():
        b.st.update(lambda s: s.update(fmt=k))
        b.edits.clear()
        m = mine(b, "a<b 😀")[0]
        assert m.edited == ["a<b 😀\n\nR & K"] and m.style == [(name, 0, 6)]
    b.edits.clear()
    for t, kw in (("hi", dict(private=False)), ("/start", {}), ("hi", dict(bot=True)), ("http://x.y", dict(entities=[1])), ("hi", dict(chat=ME)),
                  ("hi", dict(media=object())), ("hi", dict(fwd_from=object())), ("hi", dict(via_bot_id=3)), ("hi", dict(from_scheduled=True)),
                  ("hi", dict(age=600)), ("ذخیره", {}), ("x" * 4096, {})):
        assert mine(b, t, **kw)[0].edited == [], (t[:9], kw)
    b.st.update(lambda s: s.update(own_scope="all"))
    assert mine(b, "hi", private=False)[0].edited
    cmd(b, "سلف خاموش")
    assert mine(b, "hi")[0].edited == []


def test_own_edits_are_limited(b, now):
    cmd(b, "قالب روشن")
    assert sum(len(mine(b, "x%d" % i)[0].edited) for i in range(40)) == S.EDIT_MINUTE
    now.v += 61
    m = Msg("x", mid=1, out=True)

    async def boom(*a, **k):
        raise Flood()
    m.edit = boom
    go(b.on_out(Ev(m, uid=5)))
    now.v += 400
    assert mine(b, "y")[0].edited == []
    now.v += 200
    assert mine(b, "z")[0].edited


def test_translate_with_real_request(b):
    from telethon.tl.functions.messages import TranslateTextRequest
    seen = []

    class C(Client):
        async def __call__(self, r):
            seen.append(r)
            return NS(result=[NS(text="Hallo")])
    b.cl = C()
    m, _ = mine(b, "سلف ترجمه آلمانی", reply=NS(id=9, raw_text="سلام"))
    assert m.edited == ["Hallo"] and isinstance(seen[0], TranslateTextRequest) and (seen[0].to_lang, seen[0].id) == ("de", [9])
    mine(b, "سلف ترجمه")
    mine(b, "سلف ترجمه کن", reply=NS(id=9, raw_text="x"))
    assert len(seen) == 1


def test_info_and_errors_go_to_saved_messages(b):
    async def sender():
        return NS(id=7, first_name="<A>", last_name=None, username="a_x")
    m, _ = mine(b, "سلف اطلاعات", reply=NS(get_sender=sender))
    assert m.deleted and "&lt;A&gt;" in b.q.get_nowait()[0]

    async def bad():
        raise Flood()
    mine(b, "سلف اطلاعات", reply=NS(get_sender=bad))
    assert "500" in b.q.get_nowait()[0]


def test_shortcut_and_signature_from_the_panel(sb):
    ask(sb, "short")
    cmd(sb, "ادرس = کابل")
    ask(sb, "sign")
    cmd(sb, "R")
    assert sb.st.short_get("ادرس") == "کابل" and sb.st.conf()["sign"] == "R" and sb.cl.sent == [("me", "panel short"), ("me", "panel sign")]


def test_off_switches_everything_off(panel):
    panel.db.update(lambda s: s.update(clock=1, kw_on=1, away=1))
    panel.tap("x:off")
    assert not B.is_on(panel.db.conf())


def test_many_answers_have_pages(panel):
    for i in range(20):
        panel.db.kw_add("کلمه %d" % i, "exact", "text", "x", "")
    r = panel.tap("l:kw:2")[0]
    assert sum(x.callback_data.startswith("dk:") for x in buttons(r)) == 4


def test_html_in_texts_is_escaped(panel):
    panel.db.update(lambda s: s.update(names=["<b>", "&"], bio="<i>", away_text="<a", skip={"5": "<u>"}))
    assert "&lt;b&gt; | &amp;" in panel.tap("v:names")[0].text and "&lt;i&gt;" in panel.tap("v:bio")[0].text and "&lt;a" in panel.tap("v:away")[0].text


@pytest.mark.parametrize("what", ["away", "bio", "names", "skip", "kw"])
def test_a_new_answer_is_never_taken_as_another_text(sb, what):
    before = sb.st.conf()
    ask(sb, what)
    cmd(sb, "پاسخ سلام = خوبی")
    assert sb.st.conf() == before and [r["key"] for r in sb.st.kw_all()] == ["سلام"] and S.waiting(sb.st) is None


def test_colours_and_state(panel):
    m = panel.tap("v:del")[0]
    b = buttons(m)[0]
    assert (b.text, b.model_dump()["style"]) == ("خاموش کردن", "danger") and "فعال" in m.text
    b = buttons(panel.tap("x:del")[0])[0]
    assert (b.text, b.model_dump()["style"]) == ("روشن کردن", "success") and not panel.db.conf()["del"]
    assert "بیو" in panel.tap("x:font:bio")[0].text    # stays where it was pressed


@pytest.mark.parametrize("what", ["away", "bio", "names", "kw", "skip"])
@pytest.mark.parametrize("c", ["منشی خاموش", "ساعت روشن", "راهنما", "حذف پاسخ سلام", "سکوت @nobody_x"])
def test_a_command_is_never_taken_as_text(sb, what, c):
    sb.st.update(lambda s: s.update(away=1))
    before = {k: sb.st.conf()[k] for k in ("away_text", "bio", "names", "skip")}
    ask(sb, what)
    cmd(sb, c)
    now_ = sb.st.conf()
    assert {k: now_[k] for k in before} == before and S.waiting(sb.st) is None and sb.st.kw_all() == []
    assert now_["away"] == (c != "منشی خاموش") and now_["clock"] == (c == "ساعت روشن")


def test_talk_goes_on_later(panel, now):
    panel.tap("s:support", uid=9, inline=False)
    panel.say("one", uid=9)
    now.v += 2 * 86400
    assert [x.chat_id for x in panel.say("two", uid=9)] == [ME, ME, 9]
    now.v += 8 * 86400
    assert [x.chat_id for x in panel.say("three", uid=9)] == [9]


def test_old_settings_of_rev2_are_read(tmp_path):
    st = S.Store(tmp_path / "o.db")
    st.set_val("s", {"del": 1, "edit": 0, "skip": {"5": "A"}, "kw_scope": "pv", "away_text": "x"})
    c = st.conf()
    assert c["edit"] == 0 and c["skip"] == {"5": "A"} and c["clock"] == 0
    B.home(c, st)


def test_two_programs_do_not_lose_settings(tmp_path):
    a, b = S.Store(tmp_path / "t.db"), S.Store(tmp_path / "t.db")
    a.update(lambda s: s.update(clock=1))
    b.update(lambda s: s.update(away=1))
    c = a.conf()
    assert c["clock"] and c["away"] and S.DEFAULTS["skip"] == {}


# ---- rev 7: further functions ----
class Net(Client):
    def __init__(self):
        super().__init__()
        self.reqs, self.read, self.acts, self.history, self.kept, self.fwd = [], [], [], 1, {}, []

    async def __call__(self, r):
        bytes(r) if type(r).__name__ != "SendReactionRequest" else None
        self.reqs.append(r)
        return NS(result=[NS(text="Hallo")])

    async def send_read_acknowledge(self, chat, m):
        self.read.append(chat)

    def action(self, chat, a):
        from telethon.client.chats import _ChatAction
        assert a in _ChatAction._str_mapping
        self.acts.append((chat, a))

        class C:
            async def __aenter__(self):
                pass

            async def __aexit__(self, *a):
                pass
        return C()

    async def get_messages(self, chat, limit=None, ids=None):
        return self.kept.get(ids) if ids else [1] * min(limit, self.history)

    async def forward_messages(self, to, m):
        self.fwd.append((to, m))
        return NS(id=900)

    async def send_message(self, to, m, **k):
        self.sent.append((to, m))
        self.topic = k.get("reply_to")

    async def send_file(self, to, m, **k):
        self.sent.append((to, m))


@pytest.fixture
def n(b, monkeypatch):
    b.cl = Net()
    real = asyncio.sleep
    monkeypatch.setattr(S.X.asyncio, "sleep", lambda s: real(0))
    return b


def on(b, **k):
    b.st.update(lambda s: s.update(k))


def got(b, text="", uid=5, contact=False, mid=1, **k):
    m = Msg(text, mid=mid, **k)
    e = Ev(m, uid=uid)
    e.u.contact = contact
    go(b.on_private(e))
    return m, e.out


def test_lock_only_my_side_and_only_the_chosen_kind(n):
    url = [type("MessageEntityUrl", (), {})()]
    on(n, lock_on=1, locks=["link", "sticker", "forward"])
    assert got(n, "t.me/x", entities=url)[0].deleted == [False] and n.st.count() == 0
    assert got(n, "", sticker=1, document=1)[0].deleted == [False] and got(n, "x", fwd_from=1)[0].deleted == [False]
    assert not got(n, "hi", mid=2)[0].deleted and not got(n, "", gif=1, document=1, video=1, mid=3)[0].deleted
    assert not got(n, "t.me/x", contact=True, entities=url, mid=4)[0].deleted
    on(n, lock_who="all")
    assert got(n, "t.me/x", contact=True, entities=url)[0].deleted
    on(n, skip={"5": "A"})
    assert not got(n, "t.me/x", entities=url)[0].deleted
    on(n, skip={}, locks=["document"])
    assert not got(n, "", gif=1, document=1, mid=5)[0].deleted and got(n, "", document=1)[0].deleted
    on(n, locks=["link"])
    cmd(n, "سلف خاموش")
    assert not got(n, "t.me/x", entities=url)[0].deleted


def test_hello_once_and_only_to_new_people(n, now):
    on(n, hello_on=1, away=1)
    assert got(n, "a")[1] == ["سلام Sara جان 🌙\nپیامت رسید؛ به زودی جواب می‌دهم."]     # not the secretary on top
    now.v += 30
    assert "در دسترس نیست" in got(n, "b")[1][0]
    n.cl.history = 2
    now.v += 30
    assert "در دسترس نیست" in got(n, "a", uid=6)[1][0]
    on(n, away=0)
    now.v += 30
    n.cl.history = 1
    assert got(n, "a", uid=7, contact=True)[1] == [] and got(n, "a", uid=8, age=600)[1] == []


def test_reaction_read_action_with_limits(n, now):
    on(n, react_on=1, react={"5": "A"}, read_on=1, act_on=1, act="record-audio")
    got(n, "a")
    got(n, "a", uid=6)
    r = [x for x in n.cl.reqs if type(x).__name__ == "SendReactionRequest"]
    assert len(r) == 1 and r[0].reaction[0].emoticon == "❤" and n.cl.read == [5, 6] and n.cl.acts == [(5, "record-audio"), (6, "record-audio")]
    for i in range(60):
        got(n, "x%d" % i)
    assert len([x for x in n.cl.reqs if type(x).__name__ == "SendReactionRequest"]) == 8 and len(n.cl.read) == 20 and len(n.cl.acts) == 2


def test_flood_stops_one_extra(n, now):
    on(n, read_on=1)

    async def boom(*a):
        n.cl.read.append(1)
        raise Flood()
    n.cl.send_read_acknowledge = boom
    got(n, "a")
    now.v += 100
    got(n, "b")
    assert n.cl.read == [1]


@pytest.mark.parametrize("nights,hour,yes", [("23-7", 23, 1), ("23-7", 6, 1), ("23-7", 7, 0), ("23-7", 12, 0), ("0-8", 0, 1), ("0-8", 8, 0), ("1-9", 0, 0)])
def test_night(nights, hour, yes):
    from zoneinfo import ZoneInfo
    ts = datetime.datetime(2026, 12, 27, hour, 30, tzinfo=ZoneInfo("Europe/Berlin")).timestamp()
    assert S.X.night_now({"night_on": 1, "night": nights}, ts) == bool(yes) and not S.X.night_now({"night_on": 0, "night": nights}, ts)


def test_night_secretary_and_morning_report(n, monkeypatch):
    on(n, night_on=1)
    monkeypatch.setattr(S.X, "night_now", lambda s, t: True)
    n.watch_away()
    assert got(n, "a")[1]
    monkeypatch.setattr(S.X, "night_now", lambda s, t: False)
    n.watch_away()
    assert "1 نفر" in n.q.get_nowait()[0] and got(n, "a", uid=6)[1] == []


def group(b, text, mentioned=False, cid=-100123, chat=None, bot=False, **k):
    m = Msg(text, mid=77, mentioned=mentioned, **k)
    e = Ev(m, uid=9, chat=cid, bot=bot)
    e.is_private = False

    async def get_chat():
        return chat or NS(title="G<1>", username=None, noforwards=False)
    e.get_chat = get_chat
    go(b.on_group(e))
    return b.q.get_nowait()[0] if b.q.qsize() else None


def test_group_news(n):
    assert group(n, "hi", mentioned=True) is None
    on(n, ment_on=1, words_on=1, words=["رحیمی"])
    c = group(n, "hey <you>", mentioned=True)
    assert "صدا زدند" in c and "G&lt;1&gt;" in c and "hey &lt;you&gt;" in c and "https://t.me/c/123/77" in c
    assert "رحیمی" in group(n, "آقای رحيمي، سلام") and group(n, "رحیمیان") is None
    assert "secret" not in group(n, "secret", mentioned=True, chat=NS(title="G", username="gg", noforwards=True))
    assert group(n, "x", mentioned=True, bot=True) is None and group(n, "x", mentioned=True, age=7200) is None
    assert sum(group(n, "x", mentioned=True) is not None for _ in range(40)) == 17      # 20 in 10 minutes, 3 are gone already


def test_cloud(n):
    r = NS(id=3, media=None)
    m, _ = mine(n, "سلف ابری logo", reply=r)
    assert n.cl.fwd == [("me", r)] and m.deleted and "در ابری ماند" in n.q.get_nowait()[0]
    n.cl.kept[900] = "THE MESSAGE"
    m, _ = mine(n, "سلف ابری logo", private=False)
    assert n.cl.sent == [(5, "THE MESSAGE")] and m.deleted
    mine(n, "سلف ابری x1", reply=NS(id=3, media=NS(ttl_seconds=5)))
    assert "محافظت‌شده" in n.q.get_nowait()[0] and len(n.st.cloud_all()) == 1
    n.cl.kept.clear()
    mine(n, "سلف ابری logo")
    assert "پاک شده" in n.q.get_nowait()[0]
    _, e = mine(n, "حذف ابری logo", chat=ME)
    assert "پاک شد" in e.out[0] and not n.st.cloud_all()


def test_auto_translate_only_where_chosen(n):
    mine(n, "سلف ترجمه خودکار آلمانی")
    assert n.st.conf()["autotr"] == {"5": "de|Sara"}
    m, _ = mine(n, "سلام خوبی")
    assert m.edited == ["Hallo"] and n.cl.reqs[0].text[0].text == "سلام خوبی" and n.cl.reqs[0].peer is None
    assert mine(n, "سلام", chat=6)[0].edited == [] and mine(n, "/start")[0].edited == []
    cmd(n, "ترجمه خودکار خاموش")
    assert mine(n, "سلام")[0].edited == []
    cmd(n, "ترجمه خودکار روشن")
    mine(n, "سلف ترجمه خودکار خاموش")
    assert n.st.conf()["autotr"] == {} and mine(n, "سلام")[0].edited == []


@pytest.mark.parametrize("t,r", [("12*5+3", "63"), ("۱۲ × ۵", "60"), ("10/4", "2.5"), ("(2+3)^2", "25"), ("1000*1000", "1,000,000"), ("-5+2", "-3")])
def test_calc(t, r):
    assert S.X.calc(t) == r


@pytest.mark.parametrize("t", ["1/0", "9**9**9", "2+", "()", "(-8)^0.5", "1e999", "9^99999", "__import__('os')", "''*9", ""])
def test_calc_refuses(t):
    assert S.X.calc(t) is None


def test_solar_date_and_fonts():
    D = datetime.date
    assert S.X.solar(D(2026, 12, 27)) == (1405, 10, 6) and S.X.solar(D(2026, 3, 21)) == (1405, 1, 1) and S.X.solar(D(2025, 3, 20)) == (1403, 12, 30)
    assert S.X.solar(D(2025, 3, 21)) == (1404, 1, 1) and S.X.solar(D(2024, 3, 20)) == (1403, 1, 1)
    import unicodedata
    for i in range(len(S.X.STYLES)):
        x = S.X.style("ABCHNPQRZabchxyz059 !", i)
        assert unicodedata.normalize("NFKC", x) == "ABCHNPQRZabchxyz059 !" and "HOLE" not in x and all(unicodedata.name(c, "") for c in x)


def test_small_tools(n):
    n.edits = []
    assert "=" in mine(n, "سلف حساب 2+2")[0].edited[0] and "جدی" in S.X.date_text(1798327000)
    assert "کابل" in mine(n, "سلف تاریخ")[0].edited[0] and "ms" in mine(n, "سلف پینگ")[0].edited[0]
    m, _ = mine(n, "سلف تایپ دوستت دارم")
    assert m.edited[-1] == "دوستت دارم" and len(m.edited) <= 8
    assert mine(n, "سلف فونت 3 Wakhan")[0].edited[0] == S.X.style("Wakhan", 2)
    assert mine(n, "فونت Wakhan", chat=ME)[1].out[0].count("\n") == 7
    for t in ("تاریخ", "تایپ کن", "حساب 2+2", "پینگ", "ابری logo", "گزارش"):
        m, e = mine(n, t)
        assert not m.edited and not m.deleted and not e.out and n.q.empty(), t


def test_report_counts(n, monkeypatch):
    got(n, "a", uid=5, mid=1)
    got(n, "b", uid=5, mid=2)
    got(n, "c", uid=6, mid=3)
    mine(n, "hi")
    go(n.on_edit(Ev(Msg("a2", mid=1))))
    go(n.on_delete(NS(chat_id=None, deleted_ids=[2, 3])))
    t = n.st.report_text()
    assert "رسیده: 3 پیام از 2 نفر" in t and "فرستاده: 1" in t and "پاک‌شده: 2 · ویرایش‌شده: 1" in t
    while n.q.qsize():
        n.q.get_nowait()
    on(n, report_on=1)
    zone = S.X.in_zone
    monkeypatch.setattr(S.X, "in_zone", lambda ts, z: zone(ts, z).replace(hour=22))
    n.daily()
    n.daily()
    assert n.q.qsize() == 1


def test_words_text_and_people_from_the_panel(sb):
    ask(sb, "words")
    cmd(sb, "رحیمی | واخان | x")
    assert sb.st.conf()["words"] == ["رحیمی", "واخان"]
    ask(sb, "hello")
    cmd(sb, "سلام {نام}")
    sb.cl.people["@sara_x"] = NS(id=5, first_name="Sara", last_name=None)
    ask(sb, "react")
    cmd(sb, "@sara_x")
    c = sb.st.conf()
    assert c["hello_text"] == "سلام {نام}" and c["react"] == {"5": "Sara"} and [q for _, q in sb.cl.sent] == ["panel wordslist", "panel hello", "panel reactlist"]


@pytest.mark.parametrize("w", list(S.X.SWITCH))
def test_every_written_switch(b, w):
    k = S.X.SWITCH[w]
    old = b.st.conf()[k]
    cmd(b, w.replace(" ", "‌") + " " + ("خاموش" if old else "روشن"))
    assert b.st.conf()[k] == 1 - old


def test_look_of_the_panel(panel):
    home = panel.tap("v:home")[0]
    assert "🛡" in home.reply_markup.inline_keyboard[0][1].text            # the first one stands on the right
    panel.tap("x:p_icons")
    panel.tap("x:p_color")
    bs = buttons(panel.tap("v:home")[0])
    assert not any("🛡" in x.text or "style" in x.model_dump() for x in bs)
    assert "style" in buttons(panel.tap("s:home", uid=9, inline=False)[0])[0].model_dump()      # the shop keeps its colours


def test_the_panel_is_tidy(panel):
    assert sorted(x for _, _, secs in B.GROUPS.values() for x in secs) == sorted(set(B.SECTIONS) - {"look"})
    rows = panel.tap("v:home")[0].reply_markup.inline_keyboard
    assert len(rows) <= 7 and [len(r) for r in rows] == [2] * (len(rows) - 2) + [1, 1]
    for g in B.GROUPS:
        rows = panel.tap("v:@" + g)[0].reply_markup.inline_keyboard
        assert [len(r) for r in rows] == [2] * (len(rows) - 1) + [1] and len(rows) <= 7
        for x in B.GROUPS[g][2]:
            back = panel.tap("v:" + x)[0].reply_markup.inline_keyboard[-1]
            assert [b.callback_data for b in back] == ["v:@" + g]


def test_switch_in_the_table(panel):
    old = panel.db.conf()["edit"]
    r = panel.tap("t:edit")
    assert panel.db.conf()["edit"] == 1 - old and "t:login" in [b.callback_data for b in buttons(r[0])]
    before = panel.db.conf()
    assert panel.tap("t:names")[0].show_alert           # no names yet
    for d in ("t:mem", "t:x", "t:", "v:@x"):
        panel.tap(d)
    panel.tap("t:edit", uid=9)
    assert panel.db.conf() == before


def test_link_preview_is_no_photo(n):
    on(n, lock_on=1, locks=["photo", "document"])
    assert not got(n, "t.me/x", photo=1, web_preview=1)[0].deleted and n.st.get(1)["kind"] == ""
    assert got(n, "", photo=1)[0].deleted


def test_secretary_off_in_the_night_is_really_off(n, panel, monkeypatch):
    monkeypatch.setattr(S.X, "night_now", lambda s, t: bool(s["night_on"]))
    on(n, night_on=1)
    n.watch_away()
    got(n, "a")
    assert "منشی شب" in cmd(n, "منشی خاموش") and got(n, "b", uid=8)[1] == []
    panel.db.update(lambda s: s.update(away=1, night_on=1))
    panel.tap("x:away")
    assert not panel.db.conf()["away"] and not panel.db.conf()["night_on"]


def test_morning_report_after_a_restart(n, monkeypatch):
    on(n, night_on=1)
    monkeypatch.setattr(S.X, "night_now", lambda s, t: True)
    n.watch_away()
    got(n, "a")
    monkeypatch.setattr(S.X, "night_now", lambda s, t: False)
    b2 = S.Self(n.cl, n.st, ME)
    b2.watch_away()
    assert "1 نفر" in b2.q.get_nowait()[0]


def test_films_and_dice_have_limits(n, now):
    m = mine(n, "سلف قلب")[0]
    assert m.edited == S.X.FILMS["قلب"]
    assert mine(n, "سلف ماه")[0].edited and mine(n, "سلف ماه")[0].edited == [] and "زیاد" in n.q.get_nowait()[0]
    now.v += 61
    n.st.set_at("edit_flood", now.v + 50)
    assert mine(n, "سلف ماه")[0].edited == []
    for _ in range(9):
        mine(n, "سلف تاس")
    assert len(n.cl.sent) == 5 and n.cl.sent[0][1].emoticon == "🎲"


def test_cloud_stays_in_the_topic(n):
    n.st.cloud_add("x1", 900)
    n.cl.kept[900] = "M"
    mine(n, "سلف ابری x1", private=False, reply_to=NS(forum_topic=True, reply_to_top_id=None, reply_to_msg_id=44))
    assert n.cl.topic == 44


def test_memory_clean_takes_the_statistics(n):
    got(n, "a")
    n.st.c.execute("insert into stat values('2020-01-01','in',5,'x',1)")
    n.st.clean()
    assert n.st.c.execute("select count(*) from stat").fetchone()[0] == 1
    n.st.forget()
    assert n.st.c.execute("select count(*) from stat").fetchone()[0] == 0


def test_login_guard(n, now):
    from telethon.tl.functions.account import GetAuthorizationsRequest, ResetAuthorizationRequest
    A = lambda h, me=False: NS(hash=h, device_model="iPhone <1>", app_name="TG", country="DE", current=me, date_created=datetime.datetime.fromtimestamp(1))
    box, reqs = [A(0, True), A(7)], []

    class C(Net):
        async def __call__(self, r):
            reqs.append(r)
            return NS(authorizations=list(box))
    n.cl = C()
    go(n.logins())
    assert reqs == []                               # off: nothing is asked
    on(n, login_on=1)
    go(n.logins())
    box.append(A(8))
    go(n.logins())
    assert len(reqs) == 1 and n.q.empty()           # at most every 10 minutes
    now.v += 601
    go(n.logins())
    assert "iPhone &lt;1&gt;" in n.q.get_nowait()[0] and n.q.empty()
    now.v += 601
    go(n.logins())
    assert n.q.empty()
    n.st.set_val("login_kill", {"h": "8", "ts": now.v - 400})
    go(n.logins())
    assert "دوباره" in n.q.get_nowait()[0] and not [r for r in reqs if isinstance(r, ResetAuthorizationRequest)]
    n.st.set_val("login_kill", {"h": "8", "ts": now.v})
    go(n.logins())
    k = [r for r in reqs if isinstance(r, ResetAuthorizationRequest)]
    assert [x.hash for x in k] == [8] and bytes(k[0]) and isinstance(reqs[0], GetAuthorizationsRequest) and "بیرون شد" in n.q.get_nowait()[0]


def test_only_a_known_other_device_can_be_ended(panel):
    panel.db.set_val("logins", [{"h": "0", "n": "self", "p": "DE", "t": 1, "me": True}, {"h": "7", "n": "x", "p": "NL", "t": 1, "me": False}])
    for d, uid in (("k:0", ME), ("k:99", ME), ("k:7", 9)):
        panel.tap(d, uid=uid)
        assert not panel.db.val("login_kill")
    panel.tap("k:7")
    assert panel.db.val("login_kill")["h"] == "7"


def test_everyday_words_are_no_commands(n):
    for w in ("فوتبال", "قلب", "ماه", "شانس", "آمار"):
        assert not S.is_command(w) and S.is_command("سلف " + w)
        assert mine(n, w)[0].edited == []
    assert n.cl.sent == []


def test_account_numbers(n):
    async def dialogs(limit):
        for g, c, b, u in ((1, 0, 0, 3), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)):
            yield NS(is_group=g, is_channel=c, entity=NS(bot=bool(b)), unread_count=u)
    n.cl.iter_dialogs = dialogs
    m = mine(n, "سلف آمار")
    out = " ".join(map(str, m[0].edited)) + " ".join(str(x) for x in list(n.q._queue)) + str(n.cl.sent) + str(m)
    assert "نخوانده: 2" in out and "گروپ: 1" in out


# ---- rev 9 ----
def test_every_part_is_explained(panel):
    assert set(B.BRIEF) == set(B.GROUP_OF) and {x for x, (_, key, _) in B.SECTIONS.items() if key} <= set(B.TRY)
    for g, (_, _, secs) in B.GROUPS.items():
        text = panel.tap("v:@" + g)[0].text
        assert all(B.BRIEF[x] in text for x in secs)
    assert "امتحان کن" in panel.tap("v:away")[0].text
    r = panel.tap("t:login")[-1]
    assert r.show_alert and B.BRIEF["login"] in r.text
    assert not panel.tap("t:login")[-1].show_alert                    # switching off needs no lesson
    assert "هنوز کلمه‌ای نیست" in panel.tap("t:words")[-1].text


@pytest.mark.parametrize("t,r", [("هر روز 8:00 دوا", (-1, "08:00", "دوا")), ("سلف هر جمعه ساعت 18:30 مادر\nزنگ", (4, "18:30", "مادر\nزنگ")), ("هر سه‌شنبه ۷:۰۵ x", (1, "07:05", "x")),
                                 ("هر شنبه 7:05 x", (5, "07:05", "x")), ("هر یک شنبه 7:05 x", (6, "07:05", "x")), ("هر روز 25:00 x", None), ("هر روز خوبی", None)])
def test_parse_reminder(t, r):
    assert S.X.parse_rem(t) == r


def berlin(*a):
    from zoneinfo import ZoneInfo
    return datetime.datetime(*a, tzinfo=ZoneInfo("Europe/Berlin")).timestamp()


def test_reminder_every_day_once(n, now):
    now.v = berlin(2026, 12, 28, 7, 0)                                 # a Monday
    assert "هر روز 08:00" in cmd(n, "هر روز 8:00 دوا <b>") and "هر جمعه" in cmd(n, "سلف هر جمعه 7:30 x")
    n.reminders()
    assert n.q.empty()
    now.v = berlin(2026, 12, 28, 8, 1)
    n.reminders()
    n.reminders()
    assert "دوا &lt;b&gt;" in n.q.get_nowait()[0] and n.q.empty()
    assert S.apply_text(n.st, "rem", "6:00 y") == "" and S.apply_text(n.st, "rem", "xx") and S.apply_text(n.st, "rem", "هر شنبه 6:00 z") == ""
    n.reminders()
    assert n.q.empty()                                                 # 6:00 is over today: tomorrow
    now.v = berlin(2027, 1, 1, 12, 0)                                  # Friday, 4 hours late
    n.reminders()
    assert n.q.empty()


def test_several_bios_take_turns(b, now):
    assert "ذخیره" in cmd(b, "بیو = A || B {ساعت}") and "70" in cmd(b, "بیو = a || " + "x" * 71)
    s = {**b.st.conf(), "bio_on": 1, "bio_hours": 1}
    got_ = {S.profile_want(s, {}, now.v + 3600 * i)["bio"][0] for i in range(2)}
    assert got_ == {"A", "B"}


def test_secretary_only_when_offline(n, now):
    kind = ["UserStatusOnline"]

    class C(Net):
        async def __call__(self, r):
            return [NS(status=type(kind[0], (), {})())]
    n.cl = C()
    on(n, away=1, away_off=1)
    assert got(n, "a")[1] == []
    now.v += 31
    kind[0] = "UserStatusOffline"
    assert len(got(n, "b")[1]) == 1


def test_shortcut_inside_a_sentence(n):
    n.st.short_add("ادرس", "کابل")
    assert mine(n, "بیا به /ادرس/ زود")[0].edited == ["بیا به کابل زود"]
    for t in ("https://a.b/ادرس/c", "/نیست/ x", "1/2/3"):
        assert mine(n, t)[0].edited == []


def test_backup_and_back(n, tmp_path):
    n.st.short_add("ادرس", "کابل")
    n.st.kw_add("سلام", "any", "text", "خوبی", "")
    n.st.rem_add(4, "18:30", "x")
    on(n, clock=1, words=["a"], night="0-8")
    raw = n.st.dump(S.DEFAULTS)
    st = S.Store(tmp_path / "new.db")
    assert st.restore(raw, S.DEFAULTS) and st.conf()["clock"] == 1 and st.conf()["night"] == "0-8" and st.short_get("ادرس") == "کابل" and st.kw_all()[0]["mode"] == "any"
    assert st.restore(raw, S.DEFAULTS) and len(st.rem_all()) == 1
    before = st.conf()
    for bad in (b"x", b"[]", b'{"app":"afghan-self"}', raw.replace(b'"a"', b"5", 1), raw.replace(b'"18:30"', b"null").replace(b'"dow": 4', b'"dow": 40')):
        assert st.restore(bad, S.DEFAULTS) is None and st.conf() == before
    st.restore(raw.replace(b"0-8", b"1-2").replace(b'"clock": 1', b'"clock": "x"'), S.DEFAULTS)
    assert st.conf()["night"] == "0-8" and st.conf()["clock"] == 1
    n.st.set_val("job", {"k": "backup", "ts": time.time()})
    go(n.jobs())
    assert "پشتیبان" in n.cl.sent[-1][1] or n.cl.sent
    assert n.jobs() is None


def test_emoji_pack_in_texts_and_buttons():
    ids = {"🛡": "11", "⚙": "12", "👤": "13"}
    assert S.X.emo("🛡 a ⚙️ 👤\u200d💻", ids) == '<tg-emoji emoji-id="11">🛡</tg-emoji> a <tg-emoji emoji-id="12">⚙️</tg-emoji> 👤\u200d💻'
    assert S.X.emo("🛡", None) == "🛡"
    from telethon.extensions import html as H
    assert H.parse(S.X.emo("🛡 <b>x</b>", {"🛡": "11"}))[1][0].document_id == 11
    B.LOOK["color"] = 1
    v = B.own_emoji(("🛡", B.kb([[B.btn("🛡 x", "1", "danger"), B.btn("⚙️ y", "2"), B.btn("❤", "3")]])), ids)
    r = [b.model_dump(exclude_none=True) for b in v[1].inline_keyboard[0]]
    assert [x["callback_data"] for x in r] == ["3", "2", "1"] and r[2]["icon_custom_emoji_id"] == "11" and r[2]["text"] == "x" and r[2]["style"] == "danger" and r[1]["text"] == "y" and r[0]["text"] == "❤"


def test_panel_uses_the_pack_and_falls_back(panel):
    from aiogram.exceptions import TelegramBadRequest
    panel.db.set_val("emoji", {"🛡": "11"})
    r = panel.tap("v:home")
    assert "icon_custom_emoji_id" in r[0].reply_markup.model_dump_json()
    panel.db.set_val("emoji_ok", 0)
    assert "icon_custom_emoji_id" not in panel.tap("v:home")[0].reply_markup.model_dump_json()
    assert "ایموجی اختصاصی" in panel.tap("v:look")[0].reply_markup.model_dump_json()
    panel.tap("x:p_pack")
    panel.tap("x:p_pack")
    assert panel.db.val("emoji_ok") is None
    panel.fail(TelegramBadRequest)
    r = panel.tap("v:home")
    assert len(r) == 3 and "🛡" in r[1].reply_markup.model_dump_json() and panel.db.val("emoji_ok") == 0
    assert panel.query("panel home")[0].results


def test_emoji_pack_is_made_once(tmp_path):
    from aiogram.exceptions import TelegramBadRequest
    db, made = S.Store(tmp_path / "e.db"), []

    class Bot_:
        async def get_sticker_set(self, name):
            if not made:
                raise TelegramBadRequest(method=None, message="STICKERSET_INVALID")
            return NS(stickers=[NS(emoji=s.emoji_list[0] + "\ufe0f", custom_emoji_id=str(i)) for i, s in enumerate(made)])

        async def create_new_sticker_set(self, **k):
            assert k["sticker_type"] == "custom_emoji" and k["name"].endswith("_by_WakhanSelfBot") and k["user_id"] == ME and len(k["stickers"]) <= 50
            made.extend(k["stickers"])
    go(B.make_pack(Bot_(), db, ME, "WakhanSelfBot"))
    ids = db.val("emoji")
    used = {e for e in B.ICON.values()} | {v[1] for v in B.GROUPS.values()} | {"⚙️", "📖", "🛒", "🟢", "⚪️"}
    assert {e.rstrip("\ufe0f") for e in used} <= set(ids) and "addemoji/afghanself_by_" in db.val("emoji_news")
    n_ = len(made)
    go(B.make_pack(Bot_(), db, ME, "WakhanSelfBot"))
    assert len(made) == n_
    import struct
    import zipfile
    z = zipfile.ZipFile(Path(B.__file__).with_name("emoji.zip"))
    assert all(struct.unpack(">II", z.read(x)[16:24]) == (100, 100) for x in z.namelist())


@pytest.mark.parametrize("icon,again", [(7, 0), (None, 1)])
def test_panel_without_own_icons_is_opened_again(sb, icon, again):
    sb.st.set_val("emoji", {"🛡": "11"})

    async def get(to, ids):
        return NS(reply_markup=NS(rows=[NS(buttons=[NS(text="محافظت", style=NS(icon=icon))])]))

    async def rm(to, ids):
        gone.extend(ids)
    gone, sb.cl.get_messages, sb.cl.delete_messages = [], get, rm
    assert asyncio.run(sb.no_own_emoji(NS(id=5))) == bool(again)
    assert gone == [5] * again and sb.st.val("emoji_ok") == 1 - again
    assert not asyncio.run(sb.no_own_emoji(NS(id=6)))                 # asked only once


def test_money_and_weather(n):
    asked = []

    async def js(url, **k):
        asked.append((url, k))
        if "er-api" in url:
            return {"rates": {"USD": 1, "EUR": 0.5, "AFN": 70}}
        if "geocoding" in url:
            return {"results": [{"latitude": 34.5, "longitude": 69.2, "name": "Kabul", "country": "AF"}]} if k["name"] == "Kabul" else {}
        return {"current": {"temperature_2m": -1.6, "relative_humidity_2m": 40, "wind_speed_10m": 5.2, "weather_code": 71}, "daily": {"temperature_2m_max": [3.2], "temperature_2m_min": [-7.9]}}
    n.get_json = js
    assert "افغانی: 14,000.00" in mine(n, "سلف ارز 100 یورو")[0].edited[0] and "افغانی: 70.00" in mine(n, "سلف ارز")[0].edited[0] and len(asked) == 1
    assert "نمی‌شناسم" in mine(n, "سلف ارز 5 سیب")[0].edited[0]
    t = mine(n, "سلف هوا کابل")[0].edited[0]
    assert "برف" in t and "-2 درجه" in t and "-8 تا 3" in t
    assert "پیدا نشد" in mine(n, "سلف هوا xx")[0].edited[0]
    assert mine(n, "هوا سرد است")[0].edited == [] and not S.is_command("هوا سرد است") and S.is_command("سلف هوا کابل")


def test_unanswered_block_read_speech(n):
    from telethon.tl.functions.contacts import BlockRequest
    reqs = []

    class C(Net):
        async def __call__(self, r):
            reqs.append(r)
            return NS(pending=len(reqs) < 3, text="سلام <x>")

        async def get_input_entity(self, i):
            return i

        async def iter_dialogs(self, limit):
            for i, out, bot in ((8, False, False), (9, True, False), (10, False, True)):
                yield NS(id=i, is_user=True, entity=NS(first_name="P%d" % i, bot=bot), message=NS(out=out, date=datetime.datetime.fromtimestamp(1)))
    n.cl = C()
    mine(n, "سلف بی‌جواب")
    t = n.q.get_nowait()[0]
    assert "1 نفر" in t and "P8" in t and "P9" not in t
    mine(n, "سلف بلاک")
    assert isinstance(reqs[0], BlockRequest) and "بلاک شد" in n.q.get_nowait()[0]
    reqs.clear()
    real, S.X.asyncio.sleep = asyncio.sleep, lambda s: real(0)
    try:
        mine(n, "سلف متن", reply=Msg("", voice=1))
    finally:
        asyncio.sleep = real
    assert len(reqs) == 3 and "سلام &lt;x&gt;" in n.q.get_nowait()[0]
    mine(n, "سلف متن", reply=Msg("", voice=1, noforwards=True))
    assert "محافظت‌شده" in n.q.get_nowait()[0] and len(reqs) == 3
    m = Msg("سلف متن", mid=100, out=True)
    e = Ev(m, uid=-1005)
    e.is_reply, e.replied, e.is_private, e.u = True, Msg("", voice=1), False, NS(title="g", noforwards=True)
    go(n.on_out(e))
    assert "محافظت‌شده" in n.q.get_nowait()[0] and len(reqs) == 3


def test_a_card_is_not_lost_because_of_an_emoji(b):
    b.st.set_val("emoji", {"🗑": "11"})
    ok = b.cl.send_message

    async def send(to, text, **k):
        if "tg-emoji" in text:
            raise ValueError
        await ok(to, text)
    b.cl.send_message = send
    b.put("🗑 x")

    async def f():
        t = asyncio.create_task(b.sender())
        await b.q.join()
        t.cancel()
    asyncio.run(f())
    assert b.cl.sent == [("me", "🗑 x")]


def test_reminder_as_an_answer_to_the_panel(sb):
    ask(sb, "rem")
    cmd(sb, "هر جمعه 18:30 مادر")
    assert len(sb.st.rem_all()) == 1 and S.waiting(sb.st) is None
    ask(sb, "rem")
    cmd(sb, "8:00 دوا")
    assert len(sb.st.rem_all()) == 2 and S.waiting(sb.st) is None


# ---- rev 10: the panel in a private group ----
GID = -1001234


def test_bot_posts_the_panel_with_own_icons(panel):
    db = panel.db
    assert panel.post() == []
    db.set_val("panel_chat", GID)
    db.set_val("emoji", {"🛡": "11"})
    job = lambda n: db.set_val("panel_job", {"n": n, "chat": GID, "tab": "home", "ts": time.time()})
    job("a")
    r = panel.post()
    assert [type(x).__name__ for x in r] == ["SendMessage"] and r[0].chat_id == GID and "icon_custom_emoji_id" in repr(r[0])
    first = db.val("panel_done")
    assert first["n"] == "a" and first["mid"] and db.val("emoji_group") == 1 and db.val("panel_job") is None
    job("b")
    r = panel.post()
    assert [type(x).__name__ for x in r] == ["SendMessage", "DeleteMessage"] and r[1].message_id == first["mid"]
    r = panel.tap("v:@prot", inline=False, chat=GID)
    assert type(r[0]).__name__ == "EditMessageText" and "tg-emoji" in r[0].text
    assert "icon_custom_emoji_id" in repr(panel.tap("v:home", inline=False, chat=GID)[0])
    before = db.conf()
    assert panel.tap("t:edit", uid=9, inline=False, chat=GID)[0].show_alert and db.conf() == before
    assert panel.tap("t:edit", inline=False, chat=-100999)[-1].show_alert and db.conf() == before


def test_icons_taken_off_without_an_error(panel):
    panel.db.set_val("emoji", {"🛡": "11"})
    panel.strip.append(1)
    panel.db.set_val("panel_job", {"n": "a", "chat": GID, "tab": "home", "ts": time.time()})
    r = panel.post()
    assert [type(x).__name__ for x in r] == ["SendMessage", "EditMessageText"] and "🛡 " in repr(r[1]) and panel.db.val("emoji_group") == 0 and panel.db.val("emoji_news")
    panel.db.set_val("panel_job", {"n": "a", "chat": GID, "tab": "home", "ts": time.time() - 60})
    assert panel.post() == []


@pytest.fixture
def g(sb, monkeypatch):
    """the account side with Premium; the bot answers through the database"""
    from telethon.tl.types import Channel, ChatPhotoEmpty
    sb.reqs, sb.answer_ = [], {"mid": 7}

    class C(type(sb.cl)):
        async def __call__(self, r):
            sb.reqs.append(type(r).__name__)
            if sb.answer_.get("boom"):
                raise Flood()
            return NS(chats=[Channel(id=1234, title="x", photo=ChatPhotoEmpty(), date=None, megagroup=True)])

        async def get_input_entity(self, x):
            return x

        async def get_entity(self, x):
            return NS(left=sb.answer_.get("left"), username=None)

        async def get_participants(self, x, limit):
            return [1] * sb.answer_.get("people", 2)
    sb.cl.__class__ = C
    sb.st.set_val("premium", True)
    old = sb.st.set_val

    def set_val(k, v):
        old(k, v)
        if k == "panel_job" and v and sb.answer_.get("mid") is not None:
            old("panel_done", {"n": v["n"], **sb.answer_})
    sb.st.set_val = set_val
    real = asyncio.sleep
    monkeypatch.setattr(S.asyncio, "sleep", lambda s: real(0))
    return sb


def test_group_is_made_once_and_linked(g):
    from telethon import utils
    gid = utils.get_peer_id(__import__("telethon").tl.types.PeerChannel(1234))
    assert "t.me/c/1234/7" in cmd(g, "پنل") and g.reqs == ["CreateChannelRequest", "InviteToChannelRequest"] and g.st.val("panel_chat") == gid and g.cl.sent == []
    e = Ev(Msg("پنل", out=True), uid=gid)
    e.is_private = False
    go(g.on_out(e))
    assert len(g.reqs) == 2 and e.message.deleted and e.out == []
    # texts for the panel are read there too, and never restyled
    g.st.update(lambda s: s.update(fmt_on=1, own_scope="all"))
    for what, text in (("bio", "سلام دنیا"), ("rem", "هر جمعه 18:30 مادر")):
        ask(g, what)
        e = Ev(Msg(text, out=True), uid=gid)
        e.is_private = False
        go(g.on_out(e))
        assert e.message.edited == [] and S.waiting(g.st) is None
    assert g.st.conf()["bio"] == "سلام دنیا" and len(g.st.rem_all()) == 1
    g.st.update(lambda s: s.update(p_group=0))
    cmd(g, "پنل")
    assert g.cl.sent == [("me", "panel home")]


def test_group_gone_or_refused_falls_back_to_saved_messages(g, now):
    cmd(g, "پنل")
    g.answer_ = {"mid": 0, "gone": True}                              # the bot was removed: invited again, no second group
    cmd(g, "پنل")
    assert g.cl.sent == [("me", "panel home")]
    g.answer_ = {"mid": 8}
    assert "/8" in cmd(g, "پنل") and g.reqs[2:] == ["InviteToChannelRequest"]
    g.answer_ = {"mid": 9, "people": 3}                               # somebody else could read it
    cmd(g, "پنل")
    assert len(g.cl.sent) == 2 and "کسی غیر از تو" in g.q.get_nowait()[0]
    g.cl.sent.clear()
    g.answer_ = {"mid": 9, "left": True}
    cmd(g, "پنل")
    assert g.cl.sent == [("me", "panel home")] and g.st.val("panel_chat") is None
    n_ = len(g.reqs)
    cmd(g, "پنل")
    assert len(g.reqs) == n_                                          # no second group within the hour
    now.v += 3601
    g.answer_ = {"boom": 1}
    cmd(g, "پنل")
    cmd(g, "پنل")
    assert len(g.reqs) == n_ + 1 and len(g.cl.sent) == 4


def test_without_premium_no_group(g):
    g.st.set_val("premium", False)
    cmd(g, "پنل")
    cmd(g, "پنل")
    assert g.reqs == [] and len(g.cl.sent) == 2 and "پریمیوم" in g.q.get_nowait()[0] and g.q.empty()
