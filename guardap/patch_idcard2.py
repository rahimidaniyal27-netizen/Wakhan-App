"""ID card v2: animated card (full profile photo, breathing zoom, rotating ring, light sweep), no caption text,
copy buttons; sent file is reused for 30 min. Usage: patch_idcard2.py APP_DIR -> IDC2_OK / already / FAIL"""
import os, sys
P = os.path.join(sys.argv[1], "bot.py")
OLD = '''        png = await asyncio.to_thread(wkidcard.render, data)
        un = ("@" + tu.username) if getattr(tu, "username", None) else ""
        cap = "🪪 <b><a href=\\"tg://user?id=%d\\">%s</a></b>%s\\n🆔 <code>%d</code>" % (
            tu.id, _h.escape(full), ("  •  " + un) if un else "", tu.id)
        if me:
            cap += "\\n👥 آیدی گروپ: <code>%d</code>" % cid
        await m.reply_photo(BufferedInputFile(png, "wakhan_id_%d.png" % tu.id), caption=cap)
        return True
'''
NEW = '''        from aiogram.types import InlineKeyboardMarkup as _KM, InlineKeyboardButton as _KB
        rows = [[_KB(text="📋 کپی آیدی", copy_text={"text": str(tu.id)})]]
        if me:
            rows[0].append(_KB(text="👥 کپی آیدی گروپ", copy_text={"text": str(cid)}))
        kb = _KM(inline_keyboard=rows)
        key = (cid, tu.id, photo or "", data["msgs"], data["xp"], data["warns"], kind, rk, black, data["premium"])  # WK_IDCARD_V2
        hit = IDC_CACHE.get(key)
        if hit and time.time() - hit[0] < 1800:
            try:
                await m.reply_animation(hit[1], reply_markup=kb)
                return True
            except Exception:
                IDC_CACHE.pop(key, None)
        try:
            await bot.send_chat_action(cid, "upload_video")
        except Exception:
            pass
        try:
            mp4, vw, vh = await asyncio.to_thread(wkidcard.render_video, data)
            sent = await m.reply_animation(BufferedInputFile(mp4, "wakhan_id_%d.mp4" % tu.id), width=vw, height=vh, reply_markup=kb)
            if sent is not None and getattr(sent, "animation", None):
                if len(IDC_CACHE) > 3000:
                    IDC_CACHE.clear()
                IDC_CACHE[key] = (time.time(), sent.animation.file_id)
            return True
        except Exception as e:
            log.warning("idcard video: %s", e)
        png = await asyncio.to_thread(wkidcard.render, data)
        await m.reply_photo(BufferedInputFile(png, "wakhan_id_%d.png" % tu.id), reply_markup=kb)
        return True
'''
SINCE_OLD = '            since = "%d/%02d/%02d" % (jy, jm, jd)\n'
SINCE_NEW = ('            since = "%d/%02d/%02d" % (jy, jm, jd)\n'
             '            _days = int((time.time() - int(fs[0])) // 86400)\n'
             '            since_ago = ("امروز" if _days < 1 else "%d روز" % _days if _days < 30 else "%d ماه" % (_days // 30) if _days < 365\n'
             '                         else ("%d سال" % (_days // 365)) + ((" و %d ماه" % ((_days % 365) // 30)) if (_days % 365) // 30 else ""))\n')
E = [(OLD, NEW), ("\n\nasync def _wk_idcard(", "\n\nIDC_CACHE = {}\n\n\nasync def _wk_idcard("),
     ('        since = ""\n', '        since, since_ago = "", ""\n'), (SINCE_OLD, SINCE_NEW),
     ("black=black, since=since,", "black=black, since=since, since_ago=since_ago,")]
s = open(P, encoding="utf-8").read()
if "WK_IDCARD_V2" in s:
    print("IDC2_OK already"); raise SystemExit
if "WK_IDCARD_V1" not in s:
    print("IDC2_FAIL card v1 is not installed"); raise SystemExit(1)
for a, b in E:
    n = s.count(a)
    if n != 1:
        print("IDC2_FAIL before-text found %d times: %r" % (n, a[:50])); raise SystemExit(1)
    s = s.replace(a, b)
compile(s, "bot.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("IDC2_OK")
