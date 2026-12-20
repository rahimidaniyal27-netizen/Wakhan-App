"""«ایدی» answers with the WAKHAN ID card image (wkidcard.py); the old text card stays as a fallback.
Usage: patch_idcard.py APP_DIR -> IDC_OK / IDC_OK already / IDC_FAIL"""
import os, sys
P = os.path.join(sys.argv[1], "bot.py")
HELPER = r'''

async def _wk_idcard(m, g, tu, rl, st, photo, dc, prem, x, rk, w, me):
    """WK_IDCARD_V1: the ID card as an image; False -> the caller sends the old text card"""
    try:
        import html as _h
        import wkidcard
        from aiogram.types import BufferedInputFile
        bot, cid, lg, s = m.bot, m.chat.id, g["lang"], g["s"]
        if tu.id == OWNER:
            kind = "boss"
        elif _ws.is_staff(tu.id):
            kind = "staff"
        elif getattr(tu, "is_bot", False):
            kind = "bot"
        elif st == "creator" or re.search(r"سلطان|ملکه|امپراطور|امپراتور|مالک", rl or ""):
            kind = "owner"
        elif tu.id in (s.get("seniors") or []):
            kind = "senior"
        elif st == "administrator":
            kind = "admin"
        elif st in ("left", "kicked"):
            kind = "left"
        else:
            kind = "member"
        role = re.sub(r"<[^>]+>", "", rl or "")
        role = _h.unescape(role)
        role = re.sub(r"[^\w\s\u200c\-]", "", role)
        role = re.sub(r"\s+", " ", role).strip() or "عضو"
        full = ((getattr(tu, "first_name", "") or "") + " " + (getattr(tu, "last_name", "") or "")).strip()
        full = re.sub(r"\s+", " ", re.sub(r"[^\w\s\u200c\-\.']", "", full)).strip()[:40] or (getattr(tu, "username", None) or str(tu.id))
        xp = x["xp"] if x else 0
        cur, nxt = title_of(lg, xp)
        with db() as c:
            tot = c.execute("select count(*) from xp where chat_id=?", (cid,)).fetchone()[0]
            fs = None
            try:
                fs = c.execute("select first_seen from profile_members where chat_id=? and user_id=?", (cid, tu.id)).fetchone()
            except Exception:
                pass
        since = ""
        if fs and fs[0]:
            tm = time.gmtime(int(fs[0]) + KABUL)
            jy, jm, jd = g2j(tm.tm_year, tm.tm_mon, tm.tm_mday)
            since = "%d/%02d/%02d" % (jy, jm, jd)
        black = gbanned(tu.id)
        try:
            black = black or _wtb.blacklisted(tu.id)
        except Exception:
            pass
        avatar = None
        if photo:
            try:
                buf = await bot.download(photo)
                avatar = buf.read() if buf else None
            except Exception as e:
                log.info("idcard avatar: %s", e)
        data = dict(name=full, username=getattr(tu, "username", None), uid=tu.id, role=role, role_kind=kind,
                    premium=bool(prem), dc=dc or 0, msgs=x["msgs"] if x else 0, xp=xp, level=cur[1],
                    next_level=nxt[1] if nxt else None, level_from=cur[0], level_to=nxt[0] if nxt else None,
                    rank=rk or 0, total=tot, warns=w["n"] if w else 0, warn_max=int(s.get("warn_max", 3)),
                    black=black, since=since, group=re.sub(r"[<>&]", "", g.get("title") or ""), avatar=avatar)
        png = await asyncio.to_thread(wkidcard.render, data)
        un = ("@" + tu.username) if getattr(tu, "username", None) else ""
        cap = "🪪 <b><a href=\"tg://user?id=%d\">%s</a></b>%s\n🆔 <code>%d</code>" % (
            tu.id, _h.escape(full), ("  •  " + un) if un else "", tu.id)
        if me:
            cap += "\n👥 آیدی گروپ: <code>%d</code>" % cid
        await m.reply_photo(BufferedInputFile(png, "wakhan_id_%d.png" % tu.id), caption=cap)
        return True
    except Exception as e:
        log.warning("idcard image: %s", e)
        return False


def _gcmd_match(m: Message):'''
E = [
    ('    txt = "👤 <b><a href=\\"tg://user?id=%d\\">%s</a></b>\\n\\n%s\\n\\n━━━━━━━━━━━━━━\\n\\n%s" % (tu.id, head, "\\n".join(L1), "\\n".join(L2))\n',
     '    if await _wk_idcard(m, g, tu, rl, st, photo, dc, prem, x, rk, w, me):\n        return\n'
     '    txt = "👤 <b><a href=\\"tg://user?id=%d\\">%s</a></b>\\n\\n%s\\n\\n━━━━━━━━━━━━━━\\n\\n%s" % (tu.id, head, "\\n".join(L1), "\\n".join(L2))\n'),
    ('\n\ndef _gcmd_match(m: Message):', HELPER),
]
s = open(P, encoding="utf-8").read()
if "WK_IDCARD_V1" in s:
    print("IDC_OK already"); raise SystemExit
for a, b in E:
    n = s.count(a)
    if n != 1:
        print("IDC_FAIL before-text found %d times: %r" % (n, a[:50])); raise SystemExit(1)
    s = s.replace(a, b)
compile(s, "bot.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("IDC_OK")
