"""@ZemZemaBot (زمزمه) — the short whisper bot. Same whispers, same database as WAKHAN Guard.

Runs as its own service (wakhan-zemzema). The token lives only in zemzema.token next to this file
(owner-only file, typed on the server, never printed). Talks to Telegram's own Bot API server.
"""
import asyncio, logging, os, re, sqlite3, sys

APPDIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APPDIR)

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardMarkup as KM

import wnajwa as N

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("zemzema")
DBP = os.path.join(APPDIR, "data", "wakhan.db")
GUARD = "WakhanGuardBot"


def db():
    c = sqlite3.connect(DBP, timeout=15)
    c.row_factory = sqlite3.Row
    return c


def _webapp_url():
    try:
        for line in open(os.path.join(APPDIR, ".env"), encoding="utf-8"):
            if line.startswith("WEBAPP_URL="):
                return line.split("=", 1)[1].strip().strip('"\'') or None
    except Exception:
        pass
    return None


HELP = ("{rl}{e_z} <b>زمزمه</b> — نجوای مخفی در هر گروپ\n\n"
        "{rl}<b>روش 1:</b> در هر گروپ بنویس <code>@{me}</code> بعد <code>@یوزرنیم</code> یا آیدی عددی طرف، و متن نجوا.\n"
        "{rl}<b>روش 2:</b> در گروپ‌هایی که @{guard} دارند: روی پیام کسی ریپلای بزن و بنویس «نجوا».\n"
        "{rl}👥 <b>تا 3 نفر:</b> 2 یا 3 آیدی را کنار هم بنویس: <code>@{me} @نفر1 @نفر2 @نفر3 متن</code>\n"
        "{rl}💡 آدم‌هایی که قبلاً برایشان نجوا دادی، دفعهٔ بعد خودشان در فهرست می‌آیند. برای حذف کسی، «فهرست نجوای من» را بزن.\n\n"
        "{rl}{e_s} فقط گیرنده متن را می‌بیند.\n"
        "{rl}{e_o} وقتی خواند، زیر نجوا «خوانده شد» می‌آید.\n"
        "{rl}{e_n} اگر کسی فضولی کند، فقط تو و گیرنده می‌فهمید.\n"
        "{rl}{e_t} فرستنده هر وقت خواست می‌تواند پاکش کند.\n"
        "{rl}🔥 <b>یک‌بار خواندنی:</b> اول متن 🔥 و یک فاصله بگذار؛ بعد از خواندن می‌سوزد.\n"
        "{rl}⏳ <b>1 ساعته:</b> اول متن ⏳ و یک فاصله بگذار؛ یک ساعت بعد خودش پاک می‌شود.\n\n"
        "{rl}🛡 برای محافظت کامل گروپ: @{guard}")


async def main():
    tok = open(os.path.join(APPDIR, "zemzema.token")).read().strip()
    bot = Bot(tok)
    me = await bot.get_me()
    os.makedirs(os.path.join(APPDIR, "data", "zz_up"), exist_ok=True)
    N.APP.update(db=db, btn=None, ME={"id": me.id, "username": me.username}, log=log, _dir=APPDIR,
                 WEBAPP_URL=_webapp_url(), updir=os.path.join(APPDIR, "data", "zz_up"),
                 zz={"token": tok, "id": me.id}, is_zz=True)
    N._tables()
    asyncio.create_task(N.expiry_loop(bot))

    dp = Dispatcher()
    r = Router()

    @r.inline_query()
    async def _inline(q):
        try:
            await N.on_inline(q)
        except Exception as e:
            log.warning("inline: %s", e)

    @r.chosen_inline_result()
    async def _chosen(c):
        try:
            await N.on_chosen(c)
        except Exception as e:
            log.warning("chosen: %s", e)

    @r.callback_query(F.data.startswith("nj:~"))
    async def _cb(q):
        try:
            await N.on_callback(q)
        except Exception as e:
            log.warning("callback: %s", e)
            try:
                await q.answer()
            except Exception:
                pass

    @r.message(CommandStart(), F.chat.type == "private")
    async def _start(m):
        if (m.text or "").split(maxsplit=1)[1:] == ["edit"]:      # from the line above the list: «حذف کسی از فهرست نجوا»
            text, kb = N.edit_view(m.from_user)
            return await m.answer(text, parse_mode="HTML", reply_markup=KM.model_validate(kb))
        kb = KM.model_validate({"inline_keyboard": [
            [N.zz_icon({"text": "✍️ امتحان کن", "switch_inline_query_chosen_chat": {
                "query": "", "allow_group_chats": True, "allow_user_chats": True}, "style": "success"})],
            [{"text": "فهرست نجوای من", "callback_data": "nj:~l", "style": "primary"}],
            [N.zz_icon({"text": "📥 افزودن به گروپ", "url": "https://t.me/%s?startgroup=zz" % me.username, "style": "primary"}),
             {"text": "🛡 ربات محافظ", "url": "https://t.me/%s" % GUARD}]]})
        txt = HELP.format(rl=N.RL, me=me.username, guard=GUARD, e_z=N.zz_emoji("zemzema", "🤫"), e_s=N.zz_emoji("sealed", "🔒"),
                          e_o=N.zz_emoji("opened", "✅"), e_n=N.zz_emoji("nosy", "🕵️"), e_t=N.zz_emoji("trash", "🗑"))
        await m.answer(txt, parse_mode="HTML", reply_markup=kb)

    dp.include_router(r)
    await bot.delete_webhook(drop_pending_updates=False)
    log.info("zemzema up as @%s", me.username)
    await dp.start_polling(bot, allowed_updates=["message", "inline_query", "chosen_inline_result", "callback_query"])


if __name__ == "__main__":
    asyncio.run(main())
