"""Step 1B: the guard bot talks to the LOCAL Bot API server (127.0.0.1:8081) and checks media up to 400 MB.
Edits bot.py and nsfw.py in place (before/after pairs, each 'before' must exist exactly once).
Usage: python3 patch_bigmedia.py /path/to/app   -> BIG_OK / BIG_OK already / BIG_FAIL <reason>"""
import os
import sys

APP = sys.argv[1]
MB400 = "400*1024*1024"
EDITS = {
    "bot.py": [
        ('    bot = Bot(TOKEN, default=DefaultBotProperties(parse_mode="HTML"))',
         '    from aiogram.client.session.aiohttp import AiohttpSession\n'
         '    from aiogram.client.telegram import TelegramAPIServer\n'
         '    _botapi = os.environ.get("WK_BOTAPI", "http://127.0.0.1:8081").strip()   # empty = Telegram cloud\n'
         '    bot = Bot(TOKEN, default=DefaultBotProperties(parse_mode="HTML"),\n'
         '              session=AiohttpSession(api=TelegramAPIServer.from_base(_botapi, is_local=True)) if _botapi else None)'),
        ("        if v.file_size and v.file_size > 20 * 1024 * 1024:\n            return None",
         "        if v.file_size and v.file_size > " + MB400 + ":\n            return None"),
        ("            if m.document.file_size and m.document.file_size>20*1024*1024:",
         "            if m.document.file_size and m.document.file_size>" + MB400 + ":"),
    ],
    "nsfw.py": [
        ("                info=await asyncio.wait_for(bot.get_file(file_id),10)\n"
         "                if info.file_size and info.file_size>20*1024*1024:raise MediaReadError('file_over_20_mib')",
         "                info=await asyncio.wait_for(bot.get_file(file_id),240)\n"
         "                if info.file_size and info.file_size>" + MB400 + ":raise MediaReadError('file_over_400_mib')"),
        ("                await asyncio.wait_for(bot.download_file(info.file_path,destination=path),20)",
         "                await asyncio.wait_for(bot.download_file(info.file_path,destination=path),120)"),
        ("                if os.path.getsize(path)>20*1024*1024:raise MediaReadError('file_over_20_mib')",
         "                if os.path.getsize(path)>" + MB400 + ":raise MediaReadError('file_over_400_mib')"),
        # long videos: jump straight to each sample time instead of decoding the whole file
        ("        subprocess.run(command,capture_output=True,timeout=20,check=True)",
         "        if duration and duration>60 and not alpha:\n"
         "            for i in range(count):\n"
         "                ts=duration*(i+.5)/count\n"
         "                subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-threads','1','-ss','%.3f'%ts,'-i',src,'-an','-sn',"
         "'-frames:v','1','-vf',\"scale='min(640,iw)':-2\",os.path.join(tmp,'%03d.jpg'%i)],capture_output=True,timeout=15)\n"
         "        else:\n"
         "            subprocess.run(command,capture_output=True,timeout=20,check=True)"),
    ],
}
MARK = "WK_BOTAPI"
src = {f: open(os.path.join(APP, f), encoding="utf-8").read() for f in EDITS}
if MARK in src["bot.py"]:
    print("BIG_OK already"); raise SystemExit
for f, pairs in EDITS.items():
    s = src[f]
    for a, b in pairs:
        n = s.count(a)
        if n != 1:
            print(f"BIG_FAIL {f}: before-text found {n} times: {a[:60]!r}"); raise SystemExit(1)
        s = s.replace(a, b)
    compile(s, f, "exec")
    src[f] = s
for f, s in src.items():
    p = os.path.join(APP, f)
    open(p + ".new", "w", encoding="utf-8").write(s)
    os.replace(p + ".new", p)
print("BIG_OK")
