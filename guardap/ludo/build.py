"""Takes the Wakhan app's own ludo (page, engine, match service) and makes the copy for the guard mini app.
Every difference to the app is listed here as a before/after pair; anything not listed is byte-identical."""
import os, shutil, json, re, hashlib, sys
APP = '/home/claude/wapp/src86/project/public/'; SRC = '/home/claude/wapp/src86/project/src/'; ENG = '/home/claude/wapp/v86/server-updates/games-0003/'
OUT = os.path.dirname(os.path.abspath(__file__)) + '/'; WEB = OUT + 'web/'; PY = OUT + 'wkludo/'
for d in (WEB, PY): shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
# ---------------------------------------------------------------- engine and service: unchanged files
for f in ('common.py', 'ludo.py', 'service.py', 'social.py', 'coins.py'): shutil.copy(ENG + f, PY + f)
open(PY + '__init__.py', 'w').write('"""The Wakhan app\'s own game service (common, ludo, service, social, coins are unchanged files of the app)."""\n')
open(PY + 'world.py', 'w').write('"""place holder: the app\'s service only compares against this module; its two world games are not part of the guard."""\n')
open(PY + 'catalog.py', 'w').write('''"""the games this server offers: only the ludo"""
from . import ludo
GAMES = {'ludo': dict(name='لدو', minimum=2, maximum=4, module=ludo, kind='board')}
ALIASES = {}
def canonical(value): return ALIASES.get(value, value)
def public_catalog(): return [dict(id=k, name=g['name'], minimum=g['minimum'], maximum=g['maximum'], kind=g['kind'], rules_version=g['module'].VERSION) for k, g in GAMES.items()]
''')
# ---------------------------------------------------------------- page
G = 'games-ui/'
for f in sorted(os.listdir(APP + G)):
    if os.path.isfile(APP + G + f): os.makedirs(WEB + G, exist_ok=True); shutil.copy(APP + G + f, WEB + G + f)
shutil.copytree(APP + G + 'renderers', WEB + G + 'renderers'); os.remove(WEB + G + 'renderers/world.js')
os.makedirs(WEB + G + 'assets/flow'); [shutil.copy(APP + G + 'assets/flow/' + f, WEB + G + 'assets/flow/' + f) for f in ('gc_ludo.jpg', 'girih.svg', 'wakhan-coin-mark.svg')]
shutil.copytree(APP + G + 'assets/ludo', WEB + G + 'assets/ludo'); shutil.copy(APP + G + 'assets/ludo-geometry.json', WEB + G + 'assets/'); shutil.copy(APP + G + 'assets/card-back.svg', WEB + G + 'assets/')
shutil.copytree(APP + 's/rx/dice', WEB + 's/rx/dice'); [shutil.copy(APP + 's/rx/' + f, WEB + 's/rx/' + f) for f in ('1f44b.json', 'lottie_light.min.js')]
os.makedirs(WEB + 's/emoji/svg'); [shutil.copy(APP + 's/emoji/svg/' + f + '.svg', WEB + 's/emoji/svg/' + f + '.svg') for f in ('1f602', '1f525', '1f60e', '1f44f') if os.path.exists(APP + 's/emoji/svg/' + f + '.svg')]
os.makedirs(WEB + 'home-ui/assets'); [shutil.copy(APP + 'home-ui/assets/' + f, WEB + 'home-ui/assets/' + f) for f in ('game-covers.webp', 'wakhan-coin-mark.svg')]
shutil.copy(APP + 'vazirmatn.woff2', WEB + 'vazirmatn.woff2')
CHANGED = {}
def sub(f, *pairs):
    s = o = open(WEB + f, encoding='utf-8').read()
    for a, b, n in pairs:
        assert s.count(a) == n, (f, a[:70], s.count(a), n); s = s.replace(a, b)
    assert s != o; open(WEB + f, 'w', encoding='utf-8').write(s); CHANGED[f] = CHANGED.get(f, 0) + len(pairs)
# 1. addresses: the page does not lie at the root of the server here
sub(G + 'app.css', ("url('/vazirmatn.woff2')", "url('../vazirmatn.woff2')", 1), ("url('/home-ui/assets/", "url('../home-ui/assets/", 1))
sub(G + 'flow-fix.css', ("url('/home-ui/assets/", "url('../home-ui/assets/", 2))
s = open(WEB + G + 'app.js', encoding='utf-8').read(); n = s.count("url('/home-ui/assets/game-covers.webp')")
sub(G + 'app.js', ("url('/home-ui/assets/game-covers.webp')", "url('../home-ui/assets/game-covers.webp')", n), ('سکهٔ همه برگشت.', 'می‌توانی خودت یک بازی تازه بسازی.', 1), ('در این نسخه برای بازی XP یا سکهٔ تازه صادر نمی‌شود.', '', 1))
# 1b. the list of waiting rooms stays fresh while the page is open (the app only fetched it once)
sub(G + 'app.js', (" void Promise.all([rpc('people').catch(()=>({items:[]})),rpc('lobbies',{game})", " gp.refill=()=>void Promise.all([rpc('people').catch(()=>({items:[]})),rpc('lobbies',{game})", 1),
    ("record:{wins:h.wins??g.wins,played:h.played??g.played}});}});}", "record:{wins:h.wins??g.wins,played:h.played??g.played}});}});gp.refill();}", 1),
    ("else if(view==='game'&&gamePageCur&&home?.live)gamePageCur.setLive(Number(home.live[game])||0);", "else if(view==='game'&&gamePageCur){if(home?.live)gamePageCur.setLive(Number(home.live[game])||0);const t=Date.now();if(t-(gamePageCur.at||0)>1500){gamePageCur.at=t;gamePageCur.refill?.();}}", 1))
# 2. no coins in the guard: every game is a friendly one, so the choice of the stake and the sentences about coins are not shown; 3. «چت» instead of «گپ»
sub(G + 'flow-room.js',
    (" kc.append(hh,kinds);if(amts)kc.append(amts);kc.append(el('div',{class:'tl'},'زمان هر نوبت'),turns);", " if(caps.coins)kc.append(hh,kinds);if(amts)kc.append(amts);kc.append(el('div',{class:'tl'},'زمان هر نوبت'),turns);", 1),
    ("else kc.append(el('div',{class:'pot'},'بازی دوستانه · بدون جایزهٔ سکه'));", "else if(caps.coins)kc.append(el('div',{class:'pot'},'بازی دوستانه · بدون جایزهٔ سکه'));", 1),
    ("' می‌شود شروع کرد · مبلغ وقتی اولین دوست بیاید قفل می‌شود')", "' می‌شود شروع کرد'+(caps.coins?' · مبلغ وقتی اولین دوست بیاید قفل می‌شود':''))", 1),
    ("return el('div',{class:'pz31 free'},el('div',{class:'k'},'بازی دوستانه · بدون جایزهٔ سکه'));", "return el('div',{class:'pz31 free'},el('div',{class:'k'},'بازی دوستانه'));", 1),
    ("caps.kick?'سکهٔ کسی که بیرون شود برمی‌گردد':''", "caps.kick&&caps.coins?'سکهٔ کسی که بیرون شود برمی‌گردد':''", 1),
    ("guest()?'سکه‌ات تا شروع بازی کم نمی‌شود':'سکهٔ همه برمی‌گردد'+(caps.kick?' · نگه داشتن روی هر نفر = گزینه‌ها':'')", "guest()?(caps.coins?'سکه‌ات تا شروع بازی کم نمی‌شود':''):(caps.coins?'سکهٔ همه برمی‌گردد · ':'')+(caps.kick?'نگه داشتن روی هر نفر = گزینه‌ها':'')", 1),
    ('گپ پیش از بازی', 'چت پیش از بازی', 2))
sub(G + 'flow-leave.js', ("'گروپ برای همه بسته می‌شود · سکهٔ همه برمی‌گردد':'سکه‌ات تا شروع بازی کم نمی‌شود'", "'گروپ برای همه بسته می‌شود':'هر وقت خواستی دوباره بیا'", 1))
sub(G + 'flow-result.js', ('گپ بازی', 'چت بازی', 1)); s = open(WEB + G + 'ludo-social.js', encoding='utf-8').read(); sub(G + 'ludo-social.js', ('گپ بازی', 'چت بازی', s.count('گپ بازی')))
# 3b. in the app «گروپ» is the game's room; in the guard a گروپ is the Telegram group (and closing one means something else), so the room is «اتاق» here
for f in sorted(os.listdir(WEB + G)):
    if f.endswith('.js'):
        s = open(WEB + G + f, encoding='utf-8').read(); t = '\n'.join(l if l.lstrip().startswith(('/*', '//')) else re.sub('گروپ(?!ی)', 'اتاق', l) for l in s.split('\n'))
        if t != s: open(WEB + G + f, 'w', encoding='utf-8').write(t); CHANGED[f + ' (room)'] = s.count('گروپ') - t.count('گروپ')
# 3d. voice: whoever opens the microphone second was never heard by the first one (the connection had been agreed for one direction only); now the
#     direction is opened, which makes the browser agree on the connection again
sub(G + 'voice.js', ("if(sender)await sender.replaceTrack(t);else p.pc.addTrack(t,stream);}}return peers.get(id);}", "if(sender){await sender.replaceTrack(t);const tr=p.pc.getTransceivers().find(x=>x.sender===sender);if(tr&&!/send/.test(tr.direction))tr.direction='sendrecv';}else p.pc.addTrack(t,stream);}}return peers.get(id);}", 1),
    ("else pc.addTransceiver('audio',{direction:'sendrecv'});", "else if(offer)pc.addTransceiver('audio',{direction:'sendrecv'});", 1),
    ("signal(id,{type:pc.localDescription.type,sdp:pc.localDescription.sdp});}active.set(id,true);}catch", "signal(id,{type:pc.localDescription.type,sdp:pc.localDescription.sdp});active.set(id,true);}}catch", 1))      # who only answers does not speak: otherwise switching the microphone off and on left the listeners deaf
# 3c. names written in decorated letters (𝑨'𝒓𝒂𝒃𝒊): the first letter in place of a missing picture is a whole one
sub(G + 'ui.js', ("String(person?.name||'؟').slice(0,1)", "[...String(person?.name||'').normalize('NFKC').trim(),'؟'][0]", 1))
sub(G + 'renderers/ludo-v54.js', ("String(m.name||'؟').slice(0,1)", "[...String(m.name||'').normalize('NFKC').trim(),'؟'][0]", 1))
# 4. three languages with the app's own translations
sub(G + 'app.js', ("const text='بیا در اتاق بازیِ '+(names[snapshot.game]||'')+' من بپیوند.';", "let text='بیا در اتاق بازیِ '+(names[snapshot.game]||'')+' من بپیوند.';text=window.wkTr?.(text)||text;", 1))
sub(G + 'index.html', ('<script type="module" src="app.js"></script>', '<script src="tr.js"></script><script type="module" src="app.js"></script>', 1))
used = ''.join(open(os.path.join(r, f), encoding='utf-8').read() for r, _, fs in os.walk(WEB + G) for f in fs if f.endswith(('.js', '.html')))
frag = set(re.findall(r"[^'\"`<>{}$\\]*[\u0600-\u06ff][^'\"`<>{}$\\]*", used))
EXTRA = {'en': {'چت پیش از بازی': 'Pre-game chat', 'چت بازی': 'Game chat', 'بازی دوستانه': 'Friendly game', 'با 2 نفر هم می‌شود شروع کرد': 'You can start with 2 players', 'نگه داشتن روی هر نفر = گزینه‌ها': 'Hold a player for options', 'اتاق برای همه بسته می‌شود': 'The room closes for everyone', 'بازی تو · لدو': 'Your game · Ludo', 'هر وقت خواستی دوباره بیا': 'Come back whenever you like', 'می‌توانی خودت یک بازی تازه بسازی.': 'You can create a new game yourself.', '4 نفر · بازی دوستانه': '4 players · friendly game'},
         'ps': {'چت پیش از بازی': 'له لوبې مخکې چټ', 'چت بازی': 'د لوبې چټ', 'بازی دوستانه': 'دوستانه لوبه', 'با 2 نفر هم می‌شود شروع کرد': 'په 2 کسانو هم پیل کېدای شي', 'نگه داشتن روی هر نفر = گزینه‌ها': 'پر هر چا فشار ونیسئ = انتخابونه', **{'ساخت اتاق': 'خونه جوړول', 'پیوند اتاق': 'د خونې لینک', 'اتاق بسته شد': 'خونه وتړل شوه', 'میزبان اتاق را بست': 'کوربه خونه وتړله', 'میزبان تو را از این اتاق بیرون کرد.': 'کوربه تاسو له دې خونې وویستئ.',
              'این کار فقط برای میزبانِ اتاق است.': 'دا کار یوازې د خونې کوربه کولی شي.', 'تو دیگر عضو این اتاق نیستی.': 'تاسو نور په دې خونه کې نه یاست.', 'جای این اتاق پُر شده است.': 'دا خونه ډکه شوې ده.', 'بازیِ این اتاق شروع شده است.': 'د دې خونې لوبه پیل شوې ده.',
              'این اتاق دیگر وجود ندارد.': 'دا خونه نور نشته.', 'تو در یک اتاق دیگر هستی؛ اول به همان برگرد.': 'تاسو په بله خونه کې یاست؛ لومړی هماغې ته ستانه شئ.', 'هنوز بازیکنِ کافی در اتاق نیست.': 'په خونه کې لا کافي لوبغاړي نشته.', 'الان اتاق بازی پیدا نشد.': 'اوس د لوبې خونه ونه موندل شوه.',
              'بستن اتاق': 'خونه بندول', 'اتاق را می‌بندی؟': 'خونه تړئ؟', 'اتاق برای همه بسته می‌شود': 'خونه د ټولو لپاره تړل کېږي', 'بازی تو · لدو': 'ستاسو لوبه · لوډو'}, 'هر وقت خواستی دوباره بیا': 'هر وخت چې غواړئ بیا راشئ', 'می‌توانی خودت یک بازی تازه بسازی.': 'تاسو پخپله نوې لوبه جوړولی شئ.'}}
norm = lambda x: re.sub(r'\s+', ' ', x).strip(); have = {norm(x) for x in frag}
for l in ('en', 'ps'):
    d = json.load(open(APP + 'i18n/%s.json' % l, encoding='utf-8')); room = (lambda v: v.replace('group', 'room').replace('Group', 'Room')) if l == 'en' else (lambda v: v)
    d['d'].update({re.sub('گروپ(?!ی)', 'اتاق', k): room(v) for k, v in list(d['d'].items()) if re.search('گروپ(?!ی)', k)}); D = {k: v for k, v in d['d'].items() if norm(k) in have or any(norm(k) in x for x in have if len(k) > 7)}; D.update(EXTRA[l])
    keys = [[a, b] for a, b in d['t'] if any(len(p) > 3 and any(p in x for x in have) for p in (norm(q) for q in re.split(r'\{\w+\}', a)) if p)]
    if l == 'en': keys.append(['{x}ث', '{x}s'])
    keys += [['بیا در اتاق بازیِ {x} من بپیوند.', {'en': 'Join my {x} room.', 'ps': 'زما د {x} خونې ته راشئ.'}[l]], ['الان اتاق بازِ {x} پیدا نشد. می‌خواهی خودت یک اتاق بسازی؟', {'en': 'There is no open {x} room right now. Create one yourself?', 'ps': 'اوس د {x} خلاصه خونه نشته. غواړئ پخپله یوه جوړه کړئ؟'}[l]]]
    left = [k for k in D if 'گروپ' in k and 'گروپی' not in k and norm(k) in have]; assert not left, left
    json.dump(dict(d=D, t=keys), open(WEB + G + 'tr-%s.json' % l, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':')); print(l, len(D), 'texts', len(keys), 'patterns')
shutil.copy(OUT + 'tr.js', WEB + G + 'tr.js')
# ---------------------------------------------------------------- the part that lives in the mini app: the app's controller with another way to the server
s = open(SRC + 'games-controller.mjs', encoding='utf-8').read(); o = s
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (a[:80], s.count(a), n); s = s.replace(a, b)
rep("const PUBLIC_ORIGIN='https://music.kabulcafe.uk',", "")
rep(",linkUrl=t=>PUBLIC_ORIGIN+'/?game_link='+encodeURIComponent(t);", ";")
rep("validLinkToken=t=>", "const validLinkToken=t=>")
rep("export function installGames({request,", "import {PollSocket} from './poll.js';\nexport function installGames({linkUrl,share,request,")
rep("base='/api/app/games';", "base='/wk/api/s/lg';")
rep("'/games-ui/index.html#'+", "'games-ui/index.html#'+")
rep("new URL('/home-ui/assets/'+file,assetOrigin).href;}catch{return '/home-ui/assets/'+file;}", "new URL('home-ui/assets/'+file,assetOrigin).href;}catch{return 'home-ui/assets/'+file;}")
rep("const ws=new WebSocket(u.href);", "const ws=new PollSocket(ticket.ticket,request,base);"); rep("const u=new URL(base+'/ws',origin);u.protocol=u.protocol==='https:'?'wss:':'ws:';u.searchParams.set('ticket',ticket.ticket);", "")
rep("await request('/api/app/chat/people')", "await request(base+'/people')"); rep("return request('/api/turn')", "return request(base+'/ice')")
rep("mk('span','wk-gi-ph',who.slice(0,1))", "mk('span','wk-gi-ph',[...who.normalize('NFKC').trim(),'؟'][0])")
rep("how:await shareText(", "how:await (share||shareText)(")
rep("z-index:45!important", "z-index:900!important"); rep("position:fixed;z-index:81;", "position:fixed;z-index:910;")
open(WEB + 'host.js', 'w', encoding='utf-8').write(s); shutil.copy(OUT + 'poll.js', WEB + 'poll.js')
H = hashlib.sha256()
for r, _, fs in sorted(os.walk(WEB)):
    for f in sorted(fs): H.update(os.path.relpath(os.path.join(r, f), WEB).encode() + open(os.path.join(r, f), 'rb').read())
V = 'l' + H.hexdigest()[:9]; open(WEB + 'VERSION', 'w').write(V); print('version', V)
size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(WEB) for f in fs); print('files', sum(len(fs) for _, _, fs in os.walk(WEB)), size // 1024, 'kB; changed', CHANGED)
