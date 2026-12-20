"""World features: «اوقات نماز / هوا / ساعت [شهر]» for any city, «تنظیم شهر گروپ»; night mode, scheduled
messages and daily counts follow the group's city time. Usage: patch_world.py APP_DIR -> WORLD_OK / already / FAIL"""
import os, sys
P = os.path.join(sys.argv[1], "bot.py")
GC_ANCHOR = 'GC_RE = re.compile(r"^[/!]?(%s)(?:@\\w+)?(?:\\s+([\\s\\S]*))?$" % "|".join(sorted(map(re.escape, GC), key=len, reverse=True)), re.I)\n'
NEW = {"اوقات نماز": "prayer", "اوقات شرعی": "prayer", "وقت نماز": "prayer", "وقت اذان": "prayer", "اذان": "prayer",
       "نماز امروز": "prayer", "هوا": "weather", "آب و هوا": "weather", "اب و هوا": "weather", "هواشناسی": "weather",
       "وضع هوا": "weather", "آب‌وهوا": "weather", "تنظیم شهر گروپ": "setcity", "تنظیم شهر گروه": "setcity",
       "تنظیم شهر": "setcity", "شهر گروپ": "setcity"}
E = [
    (GC_ANCHOR, "GC.update(%r)  # WK_WORLD_V1\n" % NEW + GC_ANCHOR),
    ('PUBLIC = {"pingms", ', 'PUBLIC = {"prayer", "weather", "pingms", '),
    ('def _valid(cmd, arg, m):\n    """ignore normal chat that only starts with a command word"""\n',
     'def _valid(cmd, arg, m):\n    """ignore normal chat that only starts with a command word"""\n'
     '    if cmd in ("prayer", "weather", "time", "setcity"):\n        return len((arg or "").strip()) <= 60\n'),
    ('    if cmd == "time":\n        if arg:\n            return await guard(m)\n',
     '    if cmd in ("prayer", "weather", "time"):\n        k = (cid, u.id, "world")\n'
     '        if time.time() - RATE_P.get(k, 0) < 3:\n            return\n        RATE_P[k] = time.time()\n'
     '        import wkworld\n        if not await wkworld.command(m, g, cmd, arg):\n            return await guard(m)\n        return\n'
     '    if cmd == "time":\n        if arg:\n            return await guard(m)\n'),
    ('    if cmd in EDIT_CMDS and not can_edit(cid, uid):\n        return await say(gt(lg, "no_edit"), 15)\n',
     '    if cmd in EDIT_CMDS and not can_edit(cid, uid):\n        return await say(gt(lg, "no_edit"), 15)\n'
     '    if cmd == "setcity":\n        import wkworld\n        return await wkworld.set_city(m, g, arg, save)\n'),
    ('def kabul_hour():\n    return time.gmtime(time.time() + KABUL).tm_hour\n',
     'def kabul_hour():\n    return time.gmtime(time.time() + KABUL).tm_hour\n\n\n'
     '_OFF = {}\n\n\ndef g_off(s):\n    """seconds from UTC for the group\'s city (Kabul when no city was set)"""\n'
     '    tz = (s or {}).get("city_tz")\n    if not tz:\n        return KABUL\n    v = _OFF.get(tz)\n'
     '    if v and time.time() - v[0] < 600:\n        return v[1]\n    try:\n        from zoneinfo import ZoneInfo\n'
     '        import datetime as _dt\n        off = ZoneInfo(tz).utcoffset(_dt.datetime.now()).total_seconds()\n'
     '    except Exception:\n        off = KABUL\n    _OFF[tz] = (time.time(), off)\n    return off\n'),
    ('    a, b, h = int(s["night_from"]), int(s["night_to"]), kabul_hour()\n',
     '    a, b, h = int(s["night_from"]), int(s["night_to"]), time.gmtime(time.time() + g_off(s)).tm_hour\n'),
    ('time.gmtime(time.time() + KABUL - 12 * 3600)', 'time.gmtime(time.time() + g_off(s) - 12 * 3600)'),
    ('                g = group(cid)\n                if not active(g):\n                    continue\n                ch = False\n',
     '                g = group(cid)\n                if not active(g):\n                    continue\n'
     '                tm = time.gmtime(time.time() + g_off(g["s"]))\n                day = time.strftime("%Y%m%d", tm)\n'
     '                ch = False\n'),
    ('def count(cid, k, n=1):\n    day = time.strftime("%Y-%m-%d", time.gmtime(time.time() + KABUL))\n',
     'def count(cid, k, n=1):\n    day = time.strftime("%Y-%m-%d", time.gmtime(time.time() + g_off((GCACHE.get(cid) or {}).get("s"))))\n'),
]
s = open(P, encoding="utf-8").read()
if "WK_WORLD_V1" in s:
    print("WORLD_OK already"); raise SystemExit
for a, b in E:
    n = s.count(a)
    if n != 1:
        print("WORLD_FAIL before-text found %d times: %r" % (n, a[:50])); raise SystemExit(1)
    s = s.replace(a, b)
compile(s, "bot.py", "exec")
open(P + ".new", "w", encoding="utf-8").write(s)
os.replace(P + ".new", P)
print("WORLD_OK")
