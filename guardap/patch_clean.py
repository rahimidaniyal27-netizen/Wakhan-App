"""Cleanup rules: a whisper (نجوا) post is never deleted, its 'write' invitation waits 15 minutes;
the «ایدی» request and its card are deleted after 2 minutes (other commands keep 60 s).
Usage: patch_clean.py APP_DIR -> CLEAN_OK / already / FAIL"""
import os, sys
APP = sys.argv[1]
E = {
 "wcleanup.py": [
  ("def track(cid,mid,session=None,kind='bot',keep=False,only_new=False):\n",
   "TTL={}  # WK_CLEAN_V1: (chat, session) -> seconds before the whole exchange is deleted (default 60)\n\n"
   "def ttl(cid,session):\n return TTL.get((cid,session),60)\n\n"
   "def track(cid,mid,session=None,kind='bot',keep=False,only_new=False):\n"),
  ("(cid,mid,session or mid,kind,time.time()+60,int(keep)))\n  else:",
   "(cid,mid,session or mid,kind,time.time()+ttl(cid,session or mid),int(keep)))\n  else:"),
  ("keep=max(keep,excluded.keep)',(cid,mid,session or mid,kind,time.time()+60,int(keep)))\n",
   "keep=max(keep,excluded.keep)',(cid,mid,session or mid,kind,time.time()+ttl(cid,session or mid),int(keep)))\n"),
  ("set deadline=?,attempts=0 where chat_id=? and session=? and keep=0',(time.time()+60,cid,session))\n",
   "set deadline=?,attempts=0 where chat_id=? and session=? and keep=0',(time.time()+ttl(cid,session),cid,session))\n"),
  ("      with app['db']() as c:c.execute('update wakhan_cleanup set deadline=? where chat_id=? and message_id=?',(time.time()+660,chat.id,mid))\n",
   "      with app['db']() as c:c.execute('update wakhan_cleanup set deadline=? where chat_id=? and message_id=?',(time.time()+660,chat.id,mid))\n"
   "     # a whisper post is never deleted; the invitation to write one waits 15 minutes\n"
   "     if markup and any((getattr(b,'callback_data','') or '').startswith('nj:') for row in getattr(markup,'inline_keyboard',[]) for b in row):keep(chat.id,mid)\n"
   "     elif markup and any('start=nj_' in (getattr(b,'url','') or '') for row in getattr(markup,'inline_keyboard',[]) for b in row):\n"
   "      with app['db']() as c:c.execute('update wakhan_cleanup set deadline=? where chat_id=? and message_id=?',(time.time()+900,chat.id,mid))\n"),
 ],
 "bot.py": [
  ("    bot, cid, lg, s = m.bot, m.chat.id, g[\"lang\"], g[\"s\"]\n    q = IDC.get(lg) or IDC[\"fa\"]\n",
   "    bot, cid, lg, s = m.bot, m.chat.id, g[\"lang\"], g[\"s\"]\n    q = IDC.get(lg) or IDC[\"fa\"]\n"
   "    try:  # WK_CLEAN_V1: the «ایدی» request and its card stay 2 minutes\n        import wcleanup as _wcl\n"
   "        if len(_wcl.TTL) > 5000:\n            _wcl.TTL.clear()\n        _wcl.TTL[(cid, m.message_id)] = 120\n    except Exception:\n        pass\n"),
 ],
}
src = {f: open(os.path.join(APP, f), encoding="utf-8").read() for f in E}
if "WK_CLEAN_V1" in src["wcleanup.py"]:
    print("CLEAN_OK already"); raise SystemExit
for f, pairs in E.items():
    s = src[f]
    for a, b in pairs:
        n = s.count(a)
        if n != 1:
            print("CLEAN_FAIL %s: before-text found %d times: %r" % (f, n, a[:60])); raise SystemExit(1)
        s = s.replace(a, b)
    compile(s, f, "exec")
    src[f] = s
for f, s in src.items():
    p = os.path.join(APP, f)
    open(p + ".new", "w", encoding="utf-8").write(s)
    os.replace(p + ".new", p)
print("CLEAN_OK")
