"""rev 31 -> rev 32: the ludo starts at a table of our own, like the other games; of the Wakhan app only the game itself is left (board, dice, pawns).
usage: patch32.py SRCDIR DSTDIR   (writes mini.html, wmini.py, wludo.py and, under DSTDIR/ludo/, host.js and games-ui/app.js)"""
import os, sys
S, D = sys.argv[1], sys.argv[2]
def edit(f, pairs, out=None):
    s = open(os.path.join(S, f), encoding='utf-8').read()
    for a, b in pairs:
        assert s.count(a) == 1, (f, a[:110], s.count(a)); s = s.replace(a, b)
    o = os.path.join(D, out or f); os.makedirs(os.path.dirname(o), exist_ok=True); open(o, 'w', encoding='utf-8').write(s)

# ---------------------------------------------------------------- wludo.py: the table asks the app's match service for its matches
edit('wludo.py', [
    ('from wkludo.common import GameError, require\n', 'from wkludo.common import GameError, clean_settings, require\n'),
    ('''    def heal(self):
        fresh = self.clock() - self.last_clean >= 3600''', '''    # ---------------------------------------------------------------- the table of the mini app (wludot.py) begins the matches now
    def table_begin(self, seats, turn, chat=0, wait=4):
        """seats: [(colour, uid, name)] of the people who sit at a table. A match of exactly these people that begins by itself in `wait` seconds: nobody
        joins, gets ready or votes. Returns (id, None) or (None, why)"""
        if self.lock.locked() or not 2 <= len(seats) <= 4 or len({c for c, _, _ in seats}) != len(seats):
            return None, "busy"
        self.ctx, now = {}, self.clock()
        try:
            for c, uid, name in seats:
                know(uid, name)
                self.account(uid)
            with self.atomic():
                for c, uid, name in seats:                       # a match somebody still has open elsewhere ends for this person
                    for _ in range(3):
                        old = self.active_for(uid)
                        if not old:
                            break
                        self._leave(old, self.member(old, uid), now)
                        self.persist(old)
                l = self._new("ludo", seats[0][1], "0" * 32, False, None, options=clean_settings({"turn_seconds": turn}, "ludo"))
                # nobody is connected yet: each phone takes its place over when it opens the board (the action "resume")
                l["members"] = [dict(uid=uid, seat=i, instance="0" * 32, seen=now - 60, joined=now, offline_since=now, left=False, color=c) for i, (c, uid, name) in enumerate(seats)]
                l.update(status="starting", starts_at=now + wait, table=True)
                l["version"] += 1
                self.persist(l)
            self.seq += 1
            return l["id"], None
        except GameError as e:
            return None, e.code

    def table_look(self, mid):
        """what the table shows of a match (colours, not seats); None if it is not there any more. Reads only"""
        try:
            l = self.cache.get(mid) or self.load(mid)
        except GameError:
            return None
        s, ms = l.get("state"), l["members"]
        cols = (s or {}).get("colors") or [m.get("color") for m in ms]
        out = dict(status=l["status"], turn=None, home=[0] * 4, left=[cols[m["seat"]] for m in ms if m["left"]], rank=[], win=[], why=None)
        if s:
            for i, t in enumerate(s["tokens"]):
                out["home"][cols[i]] = sum(x == 56 for x in t)
            out["left"] = [cols[i] for i in s["left"]]
            r = s.get("result")
            if r:
                out.update(win=[cols[i] for i in r["winners"]], rank=[cols[i] for i in (r.get("details") or {}).get("ranks") or []], why=r["reason"])
            elif l["status"] == "active":
                out["turn"] = cols[s["turn"]]
        return out

    def table_leave(self, mid, uid):
        """this person left the table: in the match that is giving up, the others play on"""
        try:
            l = self.load(mid)
            m = self.member(l, uid)
            if m and l["status"] in ("starting", "active"):
                with self.atomic():
                    self._leave(l, m, self.clock())
                    self.persist(l)
                self.seq += 1
        except GameError:
            pass

    def table_stop(self, mid):
        """the table is closed: the match ends, what was decided until now stays"""
        try:
            l = self.load(mid)
            if l["status"] in ("starting", "active"):
                with self.atomic():
                    if l["status"] == "starting":
                        self._begin(l)
                    self._incomplete(l)
                    self.finish_if_needed(l)
                    l["version"] += 1
                    self.persist(l)
                self.seq += 1
        except GameError:
            pass

    async def rematch(self, uid, mid, b):
        require(not self.load(mid).get("table"), "match_missing")      # the next game of a table begins at the table
        return await super().rematch(uid, mid, b)

    async def next_match(self, uid, mid, b):
        require(not self.load(mid).get("table"), "match_missing")
        return await super().next_match(uid, mid, b)

    def heal(self):
        fresh = self.clock() - self.last_clean >= 3600'''),
    ('''    G.routes(app)
    return G''', '''    G.routes(app)
    import wludot
    wludot.install(app, wglobals)      # the table of the mini app: it begins the matches now
    return G'''),
])
print('PATCH32 wludo ok')

# ---------------------------------------------------------------- the app's page: "table mode" (no start, no lobby, no result page of its own)
POLL = open(os.path.join(S, 'wkgames/ludo/poll.js'), encoding='utf-8').read(); assert POLL.count('export ') == 1 and 'export class PollSocket {' in POLL and 'import' not in POLL.replace('important', ''), 'poll.js is not as expected'
edit('wkgames/ludo/host.js', [
    ("import {PollSocket} from './poll.js';\n", "/* poll.js stands in here (rev 32): this file loads nothing beside itself, so a load that failed can be tried again whole under another name */\nconst PollSocket=(()=>{\n" + POLL.replace('export class PollSocket {', 'class PollSocket {').rstrip() + "\nreturn PollSocket;})();\n"),
    ('getRoomVoice=()=>null,controlRoomVoice=async()=>{},returnSalon=()=>navigate(\'c\'),onHomeData=()=>{},getInsets=()=>null}){', 'getRoomVoice=()=>null,controlRoomVoice=async()=>{},returnSalon=()=>navigate(\'c\'),onHomeData=()=>{},onTable=()=>{},getInsets=()=>null}){\n let tableMode=false;      /* opened by the table of the mini app: only the game itself is shown, and the table is told what becomes of it (live, min, over, exit) */'),
    ("  if(m.type==='close'){const back=returnRoute;", "  if(m.type==='table'){if(tableMode)onTable(m.ev);return;}\n  if(m.type==='close'||m.type==='minimize'){if(tableMode){hide();onTable('min');return;}}\n  if(m.type==='close'){const back=returnRoute;"),
    ("async openMatch(id,options={}){if(!validId(id))return;context={origin:options.origin||null};show({view:'loading',context});try{update(await rpc(options.join?'join':'resume',{match:id}));command={view:'match',context};send({type:'route',data:command});}catch(e){command={view:'catalog',context};",
     "async openMatch(id,options={}){if(!validId(id))return;tableMode=options.table===true;context={origin:options.origin||null};show({view:'loading',context,table:tableMode});try{update(await rpc(options.join?'join':'resume',{match:id}));command={view:'match',context,table:tableMode};send({type:'route',data:command});}catch(e){if(tableMode){hide();onTable('exit');return;}command={view:'catalog',context};"),
], 'ludo/host.js')
edit('wkgames/ludo/games-ui/app.js', [
    ('let lobbyShort=new Set();', "let lobbyShort=new Set(),table=false;      /* table: opened by the table of the guard mini app. Then this page shows the game itself and nothing else; what it has to say goes to the table */\nconst tsend=ev=>send({type:'table',ev}),tlive=()=>{if(table&&renderer&&snapshot?.state&&!['finished','cancelled'].includes(snapshot.status))tsend('live');};"),
    ("function route(c){if(!c)return;const signature=JSON.stringify(c);", "function route(c){if(!c)return;table=c.table===true;const signature=JSON.stringify(c);"),
    ("'در حال بازکردن مچ…'));return;}render();}", "'در حال بازکردن مچ…'));return;}render();if(view==='match')tlive();}"),
    ("function render(){if(view==='match'&&snapshot)return renderMatch();disposeRenderer();chrome(false);", "function render(){if(view==='match'&&snapshot)return renderMatch();if(table){disposeRenderer();chrome(false);app.className='page';app.replaceChildren();if(view!=='loading')tsend('exit');return;}disposeRenderer();chrome(false);"),
    ("if(['waiting','starting'].includes(v.status)&&!v.state){disposeRenderer();chrome(false);if(isFlow(v.game))return renderRoom(v);", "if(['waiting','starting'].includes(v.status)&&!v.state){disposeRenderer();chrome(false);if(table){app.className='page';app.replaceChildren();return;}if(isFlow(v.game))return renderRoom(v);"),
    (" disposeRenderer();voice.stop();chrome(false);if(isFlow(v.game))return renderResults(v);", " if(table){if(!v.__told){v.__told=1;voice.stop();tsend('over');}return;}      /* the board stays as it is; the table shows the result */\n disposeRenderer();voice.stop();chrome(false);if(isFlow(v.game))return renderResults(v);"),
    ("renderer=r;renderer.update(snapshot);renderer.visibility?.(visible);}", "renderer=r;renderer.update(snapshot);renderer.visibility?.(visible);tlive();}"),
    ("ludoHeader({v,onBack:()=>{if(context?.origin){", "ludoHeader({v,onBack:()=>{if(table||context?.origin){"),
], 'ludo/games-ui/app.js')
print('PATCH32 page of the app ok')

# ---------------------------------------------------------------- the red page: the ludo opens like the other games; the app's board lies under the frame of its table
def cut(s, a, b, new):
    assert s.count(a) == 1 and s.count(b) == 1 and s.index(a) < s.index(b), (a[:60], s.count(a), b[:60], s.count(b)); return s[:s.index(a)] + new + s[s.index(b):]
m = open(os.path.join(S, 'mini.html'), encoding='utf-8').read()
m = cut(m, 'async function openLudo(o) {', '/* -- mafia, fiskot, chess, quiz and word game: our own pages in a frame over this one.', '''/* -- ludo: its table is a page of our own like the other games (openMafia). Of the Wakhan app only the game itself is left. That page lies in a frame of its own UNDER the frame of the table and is
      seen while the frame of the table hides (class "dn"). The table asks for it with the number of a match (mafiaHost.board) and is told what becomes of it: live, min (put away), over, exit -- */
const openLudo = start => openMafia(start, "ludo");
async function ludoBoard(M, mid, cb) {
  if (MAF !== M || M.end) return; if (!mid) { M.bcb = null; return ludoOff(M); }
  M.bcb = cb; M.bmid = mid; if (LUDO && LUDO.busy) return;
  if (!LUDO) {
    const L = LUDO = {busy: 1}, base = "/wk/gs/ludo/" + GV("ludo") + "/";      /* L: this very load. A table that is closed meanwhile lets go of it, so the tiles of the other games answer at once */
    try {
      const m = await import(base + "host.js" + (LTRY ? "?r=" + LTRY : "")); let at = "x";      /* a load that failed may be remembered by the phone: the next try asks under another name */
      const A = m.installGames({request: gfetch, fetchBinary: u => fetch(u), origin: location.origin, assetOrigin: new URL(base, location.origin).href, getUid: () => ME.uid, getRoute: () => at, navigate: r => { at = r; },
        linkUrl: () => "https://t.me/" + ME.bot, onHomeData: () => {}, onTable: ev => ludoEv(M, ev), share: async () => "failed"});
      if (LUDO !== L || MAF !== M || M.end || !M.bmid) { A.dispose(); if (LUDO === L) LUDO = null; return; }      /* the table went while the board was loading */
      LUDO = {api: A};
    } catch (e) { LTRY++; if (LUDO !== L) return; LUDO = null; return ludoEv(M, "exit"); }
  }
  LUDO.api.openMatch(M.bmid, {table: true});
}
function ludoOff(M) { M.bmid = null; M.box.classList.remove("dn"); if (LUDO && LUDO.api) { LUDO.api.dispose(); LUDO = null; } if (MAF === M && !M.end) tgBack(M.tb); }
function ludoEv(M, ev) {
  if (MAF !== M || M.end || !M.bmid) return;
  if (ev === "live") { M.box.classList.add("dn"); tgBack(() => { if (LUDO && LUDO.api) LUDO.api.hide(); ludoEv(M, "min"); }); }
  else if (ev !== "over") { M.box.classList.remove("dn"); tgBack(M.tb); if (ev === "exit" && LUDO && LUDO.api) LUDO.api.hide(); }
  if (M.bcb) try { M.bcb(ev); } catch (e) {}
}
''')
for a, b in [
    ('if (GV("ludo") !== "0" && !LUDO) gfetch("/wk/api/s/lg/home").then(h => { LRES = h && h.resume || null; paintGames(); }).catch(() => {});',
     'if (GV("ludo") !== "0" && !MAF) gfetch("/wk/api/s/ld/rooms").then(d => { const m = d && d.mine; LRES = m && m.phase !== "over" && /^[A-Z2-9]{6}$/.test(m.code) ? m : null; paintGames(); }).catch(() => {});'),
    ('''(r ? runCard("lud", "openLudo({m:'" + h(r.id) + "'})", "/wk/gs/ludo/" + h(GV("ludo")) + "/games-ui/assets/flow/gc_ludo.jpg", T(r.status === "waiting" ? "gm_wait" : "gm_run"), T("gm_ludo") + " · " + ppl(r.count)) : "") +''',
     '''(r ? runCard("lud", "openLudo({c:'" + r.code + "'})", "/wk/gs/ludo/" + h(GV("ludo")) + "/games-ui/assets/flow/gc_ludo.jpg", T(r.started ? "gm_run" : "gm_wait"), T("gm_ludo") + " · " + ppl((r.n || 0) + (r.w || 0) || 1)) : "") +'''),
    ('  if (MAF || LUDO && (LUDO.busy || LUDO.on)) return; haptic(); if (LUDO) { LUDO.w.disconnect(); LUDO.api.dispose(); LUDO = null; }      /* a ludo that waits in the background: one game at a time */',
     '  if (MAF || LUDO) return; haptic();      /* one game at a time; a board of the ludo goes with the frame of its table */'),
    ('close() { frameClose(M); }, back(f) { M.back = typeof f === "function" ? f : null; },', 'close() { frameClose(M); }, back(f) { M.back = typeof f === "function" ? f : null; }, board(mid, cb) { ludoBoard(M, mid, typeof cb === "function" ? cb : null); },'),
    ('  try { TG.disableVerticalSwipes(); } catch (e) {} tgBack(() => { if (M.back && M.ok) try { return M.back(); } catch (e) {} frameClose(M); });',
     '  M.tb = () => { if (M.back && M.ok) try { return M.back(); } catch (e) {} frameClose(M); }; try { TG.disableVerticalSwipes(); } catch (e) {} tgBack(M.tb);'),
    ('  if (M.end) return; M.end = true; clearTimeout(M.late);', '  if (M.end) return; M.end = true; M.bcb = M.bmid = null; if (LUDO) { if (LUDO.api) LUDO.api.dispose(); LUDO = null; } clearTimeout(M.late);'),
    ('''  if (GV("ludo") === "0") return; if (q.t) return openLudo({t: q.t});
  let d = null; try { d = await gfetch("/wk/api/s/lg/group?cid=" + q.g); } catch (e) {} if (!d || !d.ok) { toast(T("gm_nogroup")); return openLudo(); }
  LORG = d.origin; openLudo(d.room ? {m: d.room, join: !d.inside} : {});
}''', '''  if (q.ludo && GV("ludo") !== "0") openLudo(q.ludo);
}'''),
    ('''  const lu = /^ludo_([A-Za-z0-9_-]{16,60})$/.exec(sp), lg = /^ludog_m(\\d{5,20})$/.exec(sp); if (!p && (lu || lg)) { PLAY = lu ? {t: lu[1]} : {g: "-" + lg[1]}; return "games"; }''',
     '''  const lu = /^ludo(?:_([A-HJ-KM-NP-Z2-9]{6})|g_m(\\d{5,20})|_[A-Za-z0-9_-]{16,60})$/.exec(sp); if (!p && lu) { PLAY = {ludo: lu[1] ? {c: lu[1]} : lu[2] ? {g: -Number(lu[2])} : {}}; return "games"; }      /* a link of the old kind opens the first page */'''),
    ('.gfr.on{opacity:1}', '.gfr.on{opacity:1}.gfr.dn{visibility:hidden}'),
    ('let LUDO = null, LRES = null, LORG = null, PLAY = null;', 'let LUDO = null, LRES = null, PLAY = null, LTRY = 0;'),
]:
    assert m.count(a) == 1, ('mini.html', a[:100], m.count(a)); m = m.replace(a, b)
assert 'LORG' not in m and 'ludoSeen' not in m and 'ludoBack' not in m and 'LUDO.on' not in m and 'LUDO.w' not in m and '/lg/home' not in m and '/lg/group' not in m
open(os.path.join(D, 'mini.html'), 'w', encoding='utf-8').write(m)
edit('wmini.py', [('MINI_REV = 31\n', 'MINI_REV = 32\n'), (r'|ludo_[A-Za-z0-9_-]{16,60}|ludog_m\d{5,20}|', r'|ludo_[A-HJ-KM-NP-Z2-9]{6}|ludo_[A-Za-z0-9_-]{16,60}|ludog_m\d{5,20}|')])
print('PATCH32_OK')
