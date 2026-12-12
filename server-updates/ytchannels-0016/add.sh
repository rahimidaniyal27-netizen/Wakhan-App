#!/usr/bin/env bash
# WAKHAN — add the 5 approved YouTube channels to «برای تو» and read their newest uploads once (official API, ~15 units).
# Only writes rows in wkyt_channels / wkyt_videos. No restart, no code change. The key is never printed.
A=${WK_A:-/opt/wakhan-app-0.2.11-li9z037x}; SVC=wakhan-app
Y='\033[1;33m'; N='\033[0m'
PY=$(systemctl show -p ExecStart "$SVC" | grep -o '/[^ ;]*python[0-9.]*' | head -1)
echo -e "${Y}▼▼▼ از اینجا کپی کن ▼▼▼${N}"
cd "$A" || { echo "FAIL: app folder missing"; exit 1; }
[ -f wakhan_ytfeed.py ] || { echo "STOP: wakhan_ytfeed.py is not installed"; echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"; exit 1; }
PYTHONPATH="$A" timeout 120 "$PY" - <<'PYX' 2>&1 | grep -v -i "key="
import asyncio, sqlite3
import wakhan_ytfeed as YF
from wakhan_me import MeError
WANT = [('UC52r8QwD9YwZeuxjizFLGqw', 'music'), ('UC6vafa3ywdchioVLppfG5Ag', 'music'), ('UCnSCIgP58K7rf1b5n9SLMBA', 'music'),
        ('@radiojavan', 'music'), ('@IMVBox', 'film')]
class Shop: pass
sh = Shop(); sh.db = sqlite3.connect('data/music.db', timeout=20)
F = YF.YouTubeFeed(sh); F.init()
async def main():
    for ref, cat in WANT:
        p = {'part': 'snippet', 'maxResults': 1}
        if ref.startswith('UC'): p['id'] = ref
        else: p['forHandle'] = ref
        try:
            j = await F.call('channels', p)
            it = (j.get('items') or [None])[0]
            if not it:
                print('NOT FOUND:', ref); continue
            cid, title = str(it['id']), str((it.get('snippet') or {}).get('title') or '')[:60]
            sh.db.execute('INSERT INTO wkyt_channels(id,cat,title,on_,added,fetched) VALUES(?,?,?,1,?,0) '
                          'ON CONFLICT(id) DO UPDATE SET cat=excluded.cat,title=excluded.title,on_=1', (cid, cat, title, int(__import__('time').time())))
            sh.db.commit()
            print('added: %s · %s · %s' % (title, cat, cid))
        except MeError as e:
            print('FAIL %s: %s' % (ref, e.code))
    n = await F.refresh()
    print('channels read now:', n)
    for cat, c in sh.db.execute("SELECT cat, COUNT(*) FROM wkyt_videos GROUP BY cat ORDER BY 2 DESC"):
        print('videos %s: %d' % (cat or '(watched in Wakhan)', c))
    print('used today: search %d of 100 · other units %d of 10000' % (F.spent('search'), F.spent('units')))
asyncio.run(main())
PYX
echo -e "${Y}▲▲▲ تا اینجا ▲▲▲${N}"
