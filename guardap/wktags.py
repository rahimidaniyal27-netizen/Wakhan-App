"""«تنظیم لقب ...» / «حذف لقب» (reply): a member gets a Telegram member tag, an admin gets an admin title.
Telegram rules: 0-16 characters, no emoji; members need the bot's 'manage tags' right; an admin's title can only be
changed by the bot when the bot made that person admin."""
import re, unicodedata
from aiogram.methods.base import TelegramMethod

VERSION = "tags-v1"
SET = re.compile(r"^[/!]?(?:تنظیم\s*لقب|تنظیم\s*تگ|لقب\s*بده)(?:@\w+)?\s+(.+)$", re.S)
DEL = re.compile(r"^[/!]?(?:حذف\s*لقب|حذف\s*تگ|پاک\s*کردن\s*لقب)(?:@\w+)?\s*$")


class SetChatMemberTag(TelegramMethod[bool]):
    """Bot API setChatMemberTag (newer than this aiogram version)"""
    __returning__ = bool
    __api_method__ = "setChatMemberTag"
    chat_id: int
    user_id: int
    tag: str = ""


def clean(text):
    t = unicodedata.normalize("NFKC", text or "")
    t = "".join(c for c in t if unicodedata.category(c)[0] in "LNPZ" or c in "\u200c-_.")   # no emoji / symbols
    t = re.sub(r"\s+", " ", t).strip()
    return t


async def may_manage(bot, cid, uid, app):
    """the admin needs Telegram's own right to manage tags (or to add admins); staff / owner always"""
    if uid in (app.get("OWNER"), 1087968824):
        return True
    try:
        if app["_ws"].is_staff(uid):
            return True
    except Exception:
        pass
    try:
        cm = await bot.get_chat_member(cid, uid)
    except Exception:
        return False
    if cm.status == "creator":
        return True
    return cm.status == "administrator" and bool(getattr(cm, "can_manage_tags", None) or getattr(cm, "can_promote_members", False))


async def command(m, g, app):
    """True = handled"""
    text = (m.text or "").strip()
    ms, md = SET.match(text), DEL.match(text)
    if not ms and not md:
        return False
    r = m.reply_to_message
    if not r or not r.from_user or r.from_user.is_bot:
        await m.reply("🏷 روی پیام همان شخص ریپلای کنید و بنویسید: «تنظیم لقب سرپرست» یا «حذف لقب».")
        return True
    bot, cid, target = m.bot, m.chat.id, r.from_user
    if not await may_manage(bot, cid, m.from_user.id, app):
        await m.reply("⛔️ برای لقب دادن باید در تلگرام اجازهٔ «مدیریت تگ‌ها» یا «افزودن ادمین» را داشته باشی.")
        return True
    tag = ""
    if ms:
        tag = clean(ms.group(1))
        if not tag:
            await m.reply("🏷 لقب نمی‌تواند فقط ایموجی باشد؛ چند حرف بنویسید.")
            return True
        if len(tag) > 16:
            await m.reply("🏷 لقب حداکثر 16 حرف است؛ «%s» %d حرف دارد." % (re.sub(r"[<>&]", "", tag[:30]), len(tag)))
            return True
    try:
        st = (await bot.get_chat_member(cid, target.id)).status
    except Exception:
        st = "member"
    name = app["name_of"](target)
    try:
        if st == "creator":
            await m.reply("👑 لقب سازندهٔ گروپ را فقط خودش در تنظیمات گروپ عوض می‌کند.")
            return True
        if st == "administrator":
            await bot.set_chat_administrator_custom_title(cid, target.id, tag)
        else:
            await bot(SetChatMemberTag(chat_id=cid, user_id=target.id, tag=tag))
    except Exception as e:
        err = str(e).lower()
        if st == "administrator" and ("not enough rights" in err or "can't" in err or "admin" in err):
            msg = ("🏷 تلگرام فقط به کسی اجازه می‌دهد لقب این ادمین را عوض کند که او را ادمین کرده.\n"
                   "اگر می‌خواهید واخان لقب ادمین‌ها را بدهد، آن‌ها را با «افزودن ادمین» از طریق واخان ادمین کنید.")
        elif "not enough rights" in err or "rights" in err:
            msg = "🏷 ربات اجازهٔ «مدیریت تگ‌ها» ندارد. در تنظیمات ادمینِ واخان این اجازه را روشن کنید."
        elif "method not found" in err or "not found" in err:
            msg = "🏷 سرور تلگرام ربات هنوز لقب اعضا را نمی‌شناسد؛ به پشتیبانی واخان خبر دهید."
        else:
            msg = "🏷 لقب گذاشته نشد (%s)." % re.sub(r"[<>&]", "", str(e))[:80]
        await m.reply(msg)
        return True
    try:
        app["logit"](cid, target.id, "cmd:tag", tag or "-")
    except Exception:
        pass
    if tag:
        await m.reply("🏷 لقب %s: <b>%s</b>" % (name, re.sub(r"[<>&]", "", tag)))
    else:
        await m.reply("🏷 لقب %s برداشته شد." % name)
    return True
