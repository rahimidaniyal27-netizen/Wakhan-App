"""mini app rev 37 -> 38: a row «راهنمای دستورها» in sight on the first page and in a group under «بیشتر»; the help opens on the first page itself; the help shows
every command of whelp.CMDS; the five new locks have their translations.  python3 mk38.py DIR   (mini.html, wmini.py, wmini_tr.py of rev 37 in DIR)"""
import os, sys
D = sys.argv[1]


def work(f, reps):
    p = os.path.join(D, f); s = open(p, encoding="utf-8").read()
    for a, b in reps:
        assert s.count(a) == 1, (f, a[:70], s.count(a))
        s = s.replace(a, b)
    if f.endswith(".py"):
        compile(s, f, "exec")
    open(p, "w", encoding="utf-8").write(s)


ROW = """'<div class="ls" id="hrow" style="margin:%s">' + rw(pic("help"), h(T("hr_t")), h(T("hr_s")), CV, "haptic();openHelpHome()") + '</div>'"""
work("mini.html", [
    ("""const subBox = () => $("s-" + (MAIN.includes(curTab()) || curTab() === "me" ?""", """const subBox = () => $("s-" + (MAIN.includes(curTab()) || curTab() === "me" || curTab() === "home" ?"""),
    ("""  x += '<label class="srch">' + I("search") + '<input id="gq" """, "  x += " + ROW % "10px 0 12px" + """;\n  x += '<label class="srch">' + I("search") + '<input id="gq" """),
    ("""if (!MAIN.includes(curTab()) && curTab() !== "me") go("me"); if (!SUB) SUB = "h""", """if (!MAIN.includes(curTab()) && curTab() !== "me" && curTab() !== "home") go("me"); if (!SUB) SUB = "h"""),
    ("""  if (lg) r2.push(rw(pic("lang"), h(lg.title), "", CV, "openSection('lang')"));""", """  if (lg) r2.push(rw(pic("lang"), h(lg.title), "", CV, "openSection('lang')"));\n  r2.unshift(rw(pic("help"), h(T("hr_t")), h(T("hr_s")), CV, "openHelpHome()"));"""),
    ("""if (curTab() === "home" && !HTOPIC) { const y = scrollY; renderHome(); scrollTo(0, """, """if (curTab() === "home" && !HTOPIC && !SUB) { const y = scrollY; renderHome(); scrollTo(0, """),
    ("""if (!same && curTab() === "home" && !HTOPIC) {""", """if (!same && curTab() === "home" && !HTOPIC && !SUB) {"""),
])
work("wmini.py", [
    ("MINI_REV = 37\n", "MINI_REV = 38\n"),
    ('UI = {"t_mem": "اعضا",', 'UI = {"hr_t": "راهنمای دستورها", "hr_s": "همهٔ دستورها و کاری که می‌کنند", "t_mem": "اعضا",'),
    ('{"c": "پیکربندی", "d": "همگام‌سازی ادمین‌ها و بررسی حق‌های ربات"}', '{"c": "پیکربندی", "d": "نام همهٔ مالک‌ها، ارشدها و ادمین‌ها (از ربات یا دستی) و بررسی حق‌های ربات", "r": "مالک و ارشد"}'),
    ('"x": ["تنظیم مالک", "تنظیم وزیر",', '"x": ["تنظیم وزیر",'),
    ("""        topics.append({"key": key, "title": title, "icon": icon, "foot": foot, "items": its})
    return topics
""", """        topics.append({"key": key, "title": title, "icon": icon, "foot": foot, "items": its})
    try:
        import whelp                                    # rev 38: the commands added since (one list for the group, the private chat and this page)
        whelp.more_topics(topics)
    except Exception as e:
        _log("help topics: %s" % e)
    return topics
"""),
])
work("wmini_tr.py", [
    ("\nh_wait|", "\nhr_t|د امرونو لارښود|Command guide\nhr_s|ټول امرونه او کار یې|Every command and what it does\nh_wait|"),
    ('_LAB = """\n', '_LAB = """\nدستور|امر|Commands\nمتن|متن|Plain text\nپیام طولانی|اوږد پیغام|Long messages\nویدیو مسیج|ویډیو پیغام|Video messages\nاستیکر متحرک|خوځنده سټیکر|Animated stickers\nپاکسازی|پاکول|Cleaning\nسرگرمی|ساعتیري|Fun\n'),
])
print("MK38_OK")
