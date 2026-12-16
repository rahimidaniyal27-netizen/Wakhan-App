"""Authenticated shared match service. Every private projection is made on server.
All SQLite writes are additive wkg_ tables. Wallet and account balances are never edited.
"""
import asyncio,collections,copy,hashlib,json,math,re,secrets,sqlite3,time
from contextlib import contextmanager
from aiohttp import web
from .common import GameError,require,finish,clean_settings,TURN_CHOICES,STAKE_KINDS
from .catalog import GAMES,canonical,public_catalog
from .coins import Coins,UNIT
from . import world,social,ludo as ludo_rules
HEX=re.compile(r'^[a-f0-9]{32}$')
LIVE={'waiting','starting','active'}

class Games:
    def __init__(self,ns,clock=time.time,rng=None,testing=False):
        self.n=ns;self.db=ns['DB'];self.me=ns['WME'];self.salon=ns.get('WKS_SALON');self.clock=clock;self.rng=rng or secrets.SystemRandom();self.testing=testing;self.lock=asyncio.Lock();self.cache=collections.OrderedDict();self.connections={};self.tickets={};self.rates={};self.last_persist={};self.seq=0;self.task=None;self.stopped=False;self.profiles={}
        self.db.executescript('''
CREATE TABLE IF NOT EXISTS wkg_matches(id TEXT PRIMARY KEY,game TEXT NOT NULL,status TEXT NOT NULL,public INTEGER NOT NULL,host INTEGER NOT NULL,created REAL NOT NULL,updated REAL NOT NULL,version INTEGER NOT NULL,payload TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS wkg_open_matches ON wkg_matches(status,public,created);
CREATE TABLE IF NOT EXISTS wkg_members(match_id TEXT NOT NULL,uid INTEGER NOT NULL,seat INTEGER NOT NULL,left_match INTEGER NOT NULL,seen REAL NOT NULL,PRIMARY KEY(match_id,uid),UNIQUE(match_id,seat));
CREATE INDEX IF NOT EXISTS wkg_user_matches ON wkg_members(uid,left_match,seen);
CREATE TABLE IF NOT EXISTS wkg_invites(id TEXT PRIMARY KEY,match_id TEXT NOT NULL,sender INTEGER NOT NULL,target INTEGER NOT NULL,created REAL NOT NULL,expires REAL NOT NULL,state TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS wkg_pending_invites ON wkg_invites(target,state,expires);
CREATE TABLE IF NOT EXISTS wkg_actions(uid INTEGER NOT NULL,action_id TEXT NOT NULL,operation TEXT NOT NULL,fingerprint TEXT NOT NULL,match_id TEXT,version INTEGER NOT NULL,created REAL NOT NULL,PRIMARY KEY(uid,action_id));
CREATE TABLE IF NOT EXISTS wkg_results(match_id TEXT PRIMARY KEY,game TEXT NOT NULL,rules_version TEXT NOT NULL,created REAL NOT NULL,test INTEGER NOT NULL,payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS wkg_result_people(match_id TEXT NOT NULL,uid INTEGER NOT NULL,game TEXT NOT NULL,outcome TEXT NOT NULL,position INTEGER,created REAL NOT NULL,test INTEGER NOT NULL,PRIMARY KEY(match_id,uid));
CREATE INDEX IF NOT EXISTS wkg_rank_games ON wkg_result_people(created,game,outcome,test);
CREATE TABLE IF NOT EXISTS wkg_chat(id INTEGER PRIMARY KEY AUTOINCREMENT,match_id TEXT NOT NULL,uid INTEGER NOT NULL,kind TEXT NOT NULL,text TEXT,value INTEGER,created REAL NOT NULL,cid TEXT);
CREATE INDEX IF NOT EXISTS wkg_chat_match ON wkg_chat(match_id,id);
CREATE INDEX IF NOT EXISTS wkg_chat_created ON wkg_chat(created);
CREATE UNIQUE INDEX IF NOT EXISTS wkg_chat_cid ON wkg_chat(uid,cid) WHERE cid IS NOT NULL;
CREATE TABLE IF NOT EXISTS wkg_graves(id INTEGER PRIMARY KEY AUTOINCREMENT,match_id TEXT NOT NULL,n INTEGER NOT NULL,victim INTEGER NOT NULL,hunter INTEGER NOT NULL,created REAL NOT NULL,revenge INTEGER NOT NULL,info TEXT NOT NULL,UNIQUE(match_id,n));
CREATE INDEX IF NOT EXISTS wkg_grave_victim ON wkg_graves(victim,id);
CREATE INDEX IF NOT EXISTS wkg_grave_hunter ON wkg_graves(hunter,id);
''');self.db.commit();self.coins=Coins(self.db,clock);self.coins.create_tables();self.link_key=social.secret(self.db);self.ext={};self.last_heal=0;self.last_clean=0;self.ctx={};self.sp=None;self.db.commit();self.open_rematch=set()
        for mid,payload in self.db.execute("SELECT id,payload FROM wkg_matches WHERE status='finished' AND updated>?",(self.clock()-600,)).fetchall():
            try:
                if (json.loads(payload).get('rematch') or {}).get('status')=='open':self.open_rematch.add(mid)
            except ValueError:pass
    def setting(self,key,default,low,high):
        # read-only operator settings live in wkm_settings (k,v); missing table or bad value falls back to the default
        try:r=self.db.execute('SELECT v FROM wkm_settings WHERE k=?',(key,)).fetchone();v=int(str(r[0]).strip()) if r else default
        except (sqlite3.Error,ValueError):v=default
        return min(high,max(low,v))
    def invite_seconds(self):return self.setting('games_invite_seconds',60,20,600)
    def rematch_seconds(self):return self.setting('games_rematch_seconds',20,10,60)
    def link_seconds(self):return self.setting('games_link_seconds',1800,60,86400)
    def features(self):return dict(kick=True,host_transfer=True,color_pick=True,lobby_chat=True,invite_link=True,cancel=True,quick_join=True,live_counts=True,wallet=True,coins=self.coins.ready(),chips=False)
    def close_invites(self,mid):self.db.execute("UPDATE wkg_invites SET state='closed' WHERE match_id=? AND state='pending'",(mid,))
    @contextmanager
    def atomic(self):
        before=self.cache.copy();persisted=self.last_persist.copy()
        try:
            with self.db:yield
        except BaseException:
            self.cache=before;self.last_persist=persisted
            raise
    def limited(self,uid,kind,limit,seconds=10):
        now=self.clock();key=(uid,kind);q=self.rates.setdefault(key,collections.deque())
        while q and q[0]<now-seconds:q.popleft()
        require(len(q)<limit,'slow_down');q.append(now)
        if len(self.rates)>5000:
            for key in list(self.rates):
                if not self.rates[key] or self.rates[key][-1]<now-120:self.rates.pop(key,None)
    def account(self,uid):
        r=self.db.execute('SELECT done,blocked FROM wka_accounts WHERE uid=?',(uid,)).fetchone();require(r and r[0] and not r[1],'account_unavailable')
    def instance(self,b):
        instance=b.get('instance');require(isinstance(instance,str) and HEX.fullmatch(instance),'bad_instance');return instance
    def blocked(self,a,b):return bool(self.db.execute('SELECT 1 FROM wm70_blocks WHERE (actor=? AND target=?) OR (actor=? AND target=?)',(a,b,b,a)).fetchone())
    def friend(self,a,b):
        x,y=sorted((a,b));return bool(self.db.execute("SELECT 1 FROM wm70_friends WHERE a=? AND b=? AND state='accepted'",(x,y)).fetchone())
    def profile(self,uid,viewer):
        key=(uid,viewer);cached=self.profiles.get(key)
        if cached and self.clock()-cached[0]<2:return dict(cached[1])
        row=self.me.com.row(uid);name=str(row.get('name') or '')
        if not name:
            r=self.db.execute('SELECT name FROM users WHERE uid=?',(uid,)).fetchone();name=str(r[0] if r else 'کاربر')
        photo='/api/app/chat/avatar/'+str(uid)+'?rev='+str(row.get('rev',0)) if self.me.more.can_see(uid,viewer,'profile') else None
        value=dict(id=uid,name=name[:80],avatar=photo);self.profiles[key]=(self.clock(),value)
        if len(self.profiles)>2048:self.profiles={k:v for k,v in self.profiles.items() if self.clock()-v[0]<2}
        return dict(value)
    def person(self,uid,viewer):
        # lobby row profile: name + avatar (profile()) + level + frame, read-only from the profile tables; never raises
        p=self.profile(uid,viewer);e=self.ext.get(uid)
        if not e or self.clock()-e[0]>=5:
            level=frame=None
            try:level=int(self.me.level(uid)['level'])
            except Exception:pass
            try:
                f=self.me.shop.active(uid).get('frame');frame=dict(id=str(f.get('id')),color=f.get('color'),rarity=f.get('rarity')) if f else None
            except Exception:pass
            e=self.ext[uid]=(self.clock(),level,frame)
            if len(self.ext)>2048:self.ext={k:v for k,v in self.ext.items() if self.clock()-v[0]<5}
        p.update(level=e[1],frame=e[2]);return p
    def origin(self,code,uid,required=False):
        if not code:return None
        valid=False;info=None
        if self.salon:
            info=self.salon.hall.info(code,uid);valid=bool(info and self.salon.visible(code,uid,info))
        if required:require(valid,'salon_forbidden')
        return dict(code=code,name=str(info.get('name') or 'سالون')[:80]) if valid else None
    def load(self,mid):
        require(isinstance(mid,str) and HEX.fullmatch(mid),'match_missing')
        if mid in self.cache:self.cache.move_to_end(mid);return copy.deepcopy(self.cache[mid])
        row=self.db.execute('SELECT payload FROM wkg_matches WHERE id=?',(mid,)).fetchone();require(row,'match_missing');l=json.loads(row[0]);self.cache[mid]=copy.deepcopy(l);return l
    def members(self,l):return [m for m in l['members'] if not m['left']]
    def member(self,l,uid):return next((m for m in l['members'] if m['uid']==uid and not m['left']),None)
    def connected(self,m,now):
        c=self.connections.get(m['uid']);return bool(c and c['instance']==m['instance'] and not c['ws'].closed) or m.get('offline_since') is None and now-m['seen']<6
    def allowed(self,l,uid,member_only=False,linked=False):
        if self.member(l,uid) or l['status']=='finished' and any(m['uid']==uid for m in l['members']):return
        require(not member_only,'not_member')
        if l['status']=='waiting' and (l['public'] or linked):return
        r=self.db.execute("SELECT 1 FROM wkg_invites WHERE target=? AND match_id=? AND state='pending' AND expires>?",(uid,l['id'],self.clock())).fetchone();require(r and l['status']=='waiting','not_member')
    def lease(self,l,uid,b,touch=True):
        m=self.member(l,uid);require(m,'not_member');instance=self.instance(b);require(m['instance']==instance,'another_device')
        if touch:m['seen']=self.clock();m['offline_since']=None
        return m
    def receipt(self,uid,b,op,mid=None):
        aid=b.get('action_id');require(isinstance(aid,str) and HEX.fullmatch(aid),'bad_action_id');payload={k:v for k,v in b.items() if k not in ('action_id','expected_version')};fp=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest();r=self.db.execute('SELECT operation,fingerprint,match_id,version FROM wkg_actions WHERE uid=? AND action_id=?',(uid,aid)).fetchone()
        if r:require(r[0]==op and r[1]==fp and (mid is None or mid==r[2]),'intent_mismatch')
        return aid,fp,r
    def record(self,uid,aid,fp,op,l):self.db.execute('INSERT INTO wkg_actions VALUES(?,?,?,?,?,?,?)',(uid,aid,op,fp,l['id'],l['version'],self.clock()))
    def save_graves(self,l):
        # «قبرستان من»: every execution (6th hit) of a Ludo match becomes one row, written in the same transaction as the match itself. Real accounts only (uid>0); idempotent per (match, n).
        s=l.get('state')
        if not s or l['game']!='ludo':return
        for g in s.get('graves') or []:
            v=s['players'][g['seat']];h=s['players'][g['hunter']]
            if type(v) is int and type(h) is int and v>0 and h>0 and v!=h:
                info={k:g.get(k) for k in ('star','lost','hits_total','players','stake_kind','stake_amount','captures')};info['hit']=6
                self.db.execute('INSERT OR IGNORE INTO wkg_graves(match_id,n,victim,hunter,created,revenge,info) VALUES(?,?,?,?,?,?,?)',(l['id'],g['n'],v,h,float(g.get('t') or self.clock()),int(bool(g.get('revenge'))),json.dumps(info,separators=(',',':'))))
    def graves(self,uid,q):
        # GET /api/app/games/graves — the caller's OWN graves only (their pawns that were executed). Never another player's list.
        self.account(uid);require(uid>0,'account_unavailable');self.limited(uid,'graves',20,60)
        try:before=int(q.get('before') or 0)
        except (TypeError,ValueError):before=0
        require(0<=before<=10**12,'bad_input')
        rows=self.db.execute('SELECT id,match_id,hunter,created,revenge,info FROM wkg_graves WHERE victim=?'+(' AND id<?' if before else '')+' ORDER BY id DESC LIMIT 51',[uid,before] if before else [uid]).fetchall();more=len(rows)>50;items=[]
        for gid,mid,hunter,created,rev,info in rows[:50]:
            hide=self.blocked(uid,hunter);p=dict(id=None,name='کاربر',avatar=None) if hide else self.profile(hunter,uid)
            items.append(dict(id=gid,match_id=mid,hunter=p,created=created,revenge=bool(rev),circumstances=json.loads(info),play_again=None if hide else dict(uid=hunter,name=p['name'])))
        one=lambda sql,*a:self.db.execute(sql,a).fetchone()[0]
        return dict(ok=True,items=items,more=more,next_before=items[-1]['id'] if more else None,executed=one('SELECT count(*) FROM wkg_graves WHERE victim=?',uid),hunts=one('SELECT count(*) FROM wkg_graves WHERE hunter=?',uid),revenge=one('SELECT count(*) FROM wkg_graves WHERE hunter=? AND revenge=1',uid))
    def persist(self,l):
        self.save_graves(l);now=self.clock();l['updated']=now;encoded=json.dumps(l,separators=(',',':'),ensure_ascii=False)
        self.db.execute('INSERT INTO wkg_matches VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET status=excluded.status,public=excluded.public,host=excluded.host,updated=excluded.updated,version=excluded.version,payload=excluded.payload',(l['id'],l['game'],l['status'],int(l['public']),l['host'],l['created'],now,l['version'],encoded))
        stored=self.db.execute('SELECT uid,seat FROM wkg_members WHERE match_id=? ORDER BY seat',(l['id'],)).fetchall()
        wanted=[(m['uid'],m['seat']) for m in sorted(l['members'],key=lambda q:q['seat'])]
        if stored!=wanted:self.db.execute('DELETE FROM wkg_members WHERE match_id=?',(l['id'],))
        for m in l['members']:self.db.execute('INSERT INTO wkg_members VALUES(?,?,?,?,?) ON CONFLICT(match_id,uid) DO UPDATE SET left_match=excluded.left_match,seen=excluded.seen',(l['id'],m['uid'],m['seat'],int(m['left']),m['seen']))
        self.cache[l['id']]=copy.deepcopy(l);self.cache.move_to_end(l['id']);self.last_persist[l['id']]=now
        while len(self.cache)>128:
            removable=next((k for k,v in self.cache.items() if v['status'] not in LIVE),None)
            if removable is None:break
            self.cache.pop(removable,None)
    def savepoint(self,name):
        if not self.db.in_transaction:self.db.execute('BEGIN')
        self.db.execute('SAVEPOINT '+name)
    def release(self,name):self.db.execute('RELEASE '+name)
    def rollback_to(self,name):
        try:self.db.execute('ROLLBACK TO '+name);self.db.execute('RELEASE '+name)
        except sqlite3.Error:self.db.rollback()
    def settle_coins(self,l,res):
        # anti-collusion: an entry whose owner made fewer than games_min_moves (6) own moves is refunded and stays out of the pot (leaver, AFK-removed, or a match that ends too early)
        mid=l['id'];ins=self.coins.stakes(mid);mv=l.get('moves') or {};need=self.setting('games_min_moves',6,0,100);R=[s for s,_,_ in ins if mv.get(str(s),0)<need];prize=None;d=res.get('details') or {};pr=d.get('prize') or {}
        if R and res.get('reason')!='incomplete' and pr.get('kind')=='coins' and type(pr.get('stake')) is int and l.get('state') and d.get('ranks') is not None:
            s=l['state'];prize=ludo_rules.prize(dict(s,left=sorted(set(s['left'])|set(R))),d['ranks'],pot=pr['stake']*(len(ins)-len(R)));d['prize']=prize
        return self.coins.settle(l,res,R,prize,self.setting('games_pair_daily_cap',2000,1,10**7)*UNIT)
    def finish_if_needed(self,l):
        s=l.get('state')
        if not s or not s.get('result') or l['status']=='finished':return
        l['status']='finished';l['public']=False
        if self.coins.stakes(l['id']):
            # COINS: pay the computed prize (or refund) in this same transaction; idempotent per match and seat. If settling fails for any reason, undo it and refund everybody: a pot can never stay frozen.
            self.savepoint('settle')
            try:done=self.settle_coins(l,s['result']);self.release('settle')
            except Exception:
                self.rollback_to('settle');done=dict(done=True,paid=0,refunded=self.coins.refund_all(l['id'],'ledger_fallback'),reason='ledger_fallback')
            pz=(s['result'].get('details') or {}).get('prize')
            if done and isinstance(pz,dict):
                if done.get('paid',0)>0:pz['moved']=True
                else:pz.update(moved=False,refunded=True,reason=done.get('reason') or 'no_prize')
        remaining=self.members(l)
        if remaining and not any(m['uid']==l['host'] for m in remaining):l['host']=min(remaining,key=lambda m:(not self.connected(m,self.clock()),m['joined']))['uid']
        now=self.clock();r=s['result'];players=[m['uid'] for m in l['members']];result=dict(match_id=l['id'],game=l['game'],rules_version=l['rules_version'],players=players,result=copy.deepcopy(r),created=now)
        self.db.execute('INSERT OR IGNORE INTO wkg_results VALUES(?,?,?,?,?,?)',(l['id'],l['game'],l['rules_version'],now,int(self.testing),json.dumps(result,ensure_ascii=False,separators=(',',':'))))
        for m in l['members']:
            won=m['seat'] in r['winners'];ranks=r.get('details',{}).get('ranks') or [];place=ranks.index(m['seat'])+1 if m['seat'] in ranks and r['reason']!='incomplete' else 1 if won else None;outcome='incomplete' if r['reason']=='incomplete' else 'draw' if r['draw'] else 'win' if won else 'loss';self.db.execute('INSERT OR IGNORE INTO wkg_result_people VALUES(?,?,?,?,?,?,?)',(l['id'],m['uid'],l['game'],outcome,place,now,int(self.testing)))
        self.db.execute("UPDATE wkg_invites SET state='closed' WHERE match_id=? AND state='pending'",(l['id'],))
    def summary(self,l,uid):
        g=GAMES[l['game']];n=len(self.members(l));return dict(id=l['id'],game=l['game'],name=g['name'],status=l['status'],count=n,minimum=g['minimum'],maximum=g['maximum'],public=l['public'],host=l['host'],version=l['version'],origin=self.origin(l.get('origin'),uid),can_start=l['host']==uid and l['status']=='waiting' and n>=g['minimum'],one_needed=l['status']=='waiting' and l['public'] and n==g['minimum']-1,starts_at=l.get('starts_at'),round=l['round'],settings=self.settings_view(l),stake_locked=len(self.members(l))>1 or l['status']!='waiting')
    def settings_view(self,l):
        o=l.get('options') or {};return dict(turn_seconds=o.get('turn_seconds',30) if l['game']=='ludo' else None,stake_kind=o.get('stake_kind','friendly'),stake_amount=o.get('stake_amount',0))
    def snapshot(self,l,uid,instance=None,include_map=True):
        self.allowed(l,uid);now=self.clock();m=self.member(l,uid) or (next((m for m in l['members'] if m['uid']==uid),None) if l['status']=='finished' else None);v=self.summary(l,uid);v.update(ok=True,server_time=now,seq=self.seq,members=[dict(**self.person(x['uid'],uid),**({'color':x['color']} if x.get('color') is not None else {}),seat=x['seat'],host=x['uid']==l['host'],left=x['left'],online=self.connected(x,now),return_seconds=max(0,45-(now-(x.get('offline_since') or x['seen']+6))) if not self.connected(x,now) and not (l['game']=='ludo' and l['status']=='active') else None,auto_play=bool(l['game']=='ludo' and l['status']=='active' and not x['left'] and not self.connected(x,now))) for x in l['members']],seat=m['seat'] if m else None,lease_owned=bool(m and instance==m['instance']),rules_version=l['rules_version'],removed=any(x['uid']==uid and x['left'] for x in l['members']) and l['status']!='waiting' or uid in l.get('kicked',[]),rematch=self.rematch_view(l,uid))
        if l.get('state') is not None and m:
            require(instance==m['instance'],'another_device');mod=GAMES[l['game']]['module'];v['state']=mod.view(l['state'],m['seat'],now,include_map) if mod is world else mod.view(l['state'],m['seat'],now)
        return v
    def active_for(self,uid):
        row=self.db.execute("SELECT a.match_id FROM wkg_members a JOIN wkg_matches b ON a.match_id=b.id WHERE a.uid=? AND a.left_match=0 AND b.status IN ('waiting','starting','active') ORDER BY b.updated DESC LIMIT 1",(uid,)).fetchone();return self.load(row[0]) if row else None
    def _new(self,game,uid,instance,public,origin=None,group=None,round=1,options=None):
        now=self.clock();return dict(id=secrets.token_hex(16),game=game,status='waiting',public=public,host=uid,origin=origin,created=now,updated=now,version=1,round=round,group=group or secrets.token_hex(16),rules_version=GAMES[game]['module'].VERSION,members=[dict(uid=uid,seat=0,instance=instance,seen=now,joined=now,offline_since=None,left=False,**self.ctx)],state=None,options=options or {},starts_at=None)
    def expected(self,l,b):require(type(b.get('expected_version')) is int and b['expected_version']==l['version'],'stale_version')
    def can_pay(self,uid,options):
        if (options or {}).get('stake_kind')=='coins':require(self.coins.ready(),'coins_unavailable');require(options['stake_amount']<=self.setting('games_stake_max',1000,1,1000000),'stake_too_high');require(self.coins.coins(uid)>=options['stake_amount'],'insufficient_coins')
    def distinct(self,l):
        # coin lobbies: one device per seat (hard block). The same IP is allowed (families, carrier NAT) but flagged for review. Only hashes are stored.
        if (l.get('options') or {}).get('stake_kind')!='coins':return
        for m in self.members(l):require(not (self.ctx.get('dev') and m.get('dev')==self.ctx['dev']),'same_device')
    def flag_ip(self,l,uid):
        if (l.get('options') or {}).get('stake_kind')!='coins' or not self.ctx.get('ip'):return
        now=self.clock()
        for m in self.members(l):
            if m['uid']!=uid and m.get('ip')==self.ctx['ip']:a,b=sorted((uid,m['uid']));self.db.execute('INSERT OR IGNORE INTO wkg_flags VALUES(?,?,?,?,?,?,?)',(a,b,'same_ip',int(now//86400),1,l['id'],now))
    def _join(self,l,uid,instance,linked=False):
        require(l['status']=='waiting','match_started');existing=self.member(l,uid)
        if existing:
            require(existing['instance']==instance or not self.connected(existing,self.clock()),'another_device');existing.update(instance=instance,seen=self.clock(),offline_since=None);return
        require(uid not in l.get('kicked',[]),'kicked');self.allowed(l,uid,linked=linked);require(len(self.members(l))<GAMES[l['game']]['maximum'],'match_full');self.can_pay(uid,l.get('options'));self.distinct(l);require(not any(self.blocked(uid,m['uid']) for m in self.members(l)),'match_forbidden');other=self.active_for(uid);require(other is None or other['id']==l['id'],'already_in_match')
        self.flag_ip(l,uid)
        # Before start seats can be compacted; no running match ever changes them.
        old=next((m for m in l['members'] if m['uid']==uid),None)
        if old:old.update(**self.ctx,left=False,instance=instance,seen=self.clock(),joined=self.clock(),offline_since=None)
        else:
            l['members']=self.members(l)
            for seat,member in enumerate(l['members']):member['seat']=seat
            l['members'].append(dict(uid=uid,seat=len(l['members']),instance=instance,seen=self.clock(),joined=self.clock(),offline_since=None,left=False,**self.ctx))
        l['version']+=1
    async def create(self,uid,b):
        self.account(uid);self.limited(uid,'create',6,60);instance=self.instance(b);game=canonical(b.get('game'));require(game in GAMES,'unknown_game');aid,fp,prior=self.receipt(uid,b,'create')
        if prior:return self.snapshot(self.load(prior[2]),uid,instance)
        require(self.active_for(uid) is None,'already_in_match');origin=b.get('origin');require(origin is None or isinstance(origin,str) and len(origin)<=80,'bad_origin');self.origin(origin,uid,True)
        opts=clean_settings(b,game);self.can_pay(uid,opts);l=self._new(game,uid,instance,b.get('public') is True,origin,options=opts)
        with self.atomic():self.persist(l);self.record(uid,aid,fp,'create',l)
        return self.snapshot(l,uid,instance)
    async def join(self,uid,mid,b):
        self.account(uid);self.limited(uid,'join',20);instance=self.instance(b);l=self.load(mid);aid,fp,prior=self.receipt(uid,b,'join',mid)
        if prior:return self.snapshot(l,uid,instance)
        self._join(l,uid,instance)
        with self.atomic():self.persist(l);self.record(uid,aid,fp,'join',l);self.db.execute("UPDATE wkg_invites SET state='accepted' WHERE target=? AND match_id=? AND state='pending'",(uid,mid))
        return self.snapshot(l,uid,instance)
    def _leave(self,l,m,now):
        if m['left']:return
        m['left']=True
        if l['status']=='waiting':
            remaining=self.members(l)
            if not remaining:l['status']='cancelled';l['public']=False;self.close_invites(l['id']);self.coins.refund_all(l['id'],'cancel')
            elif m['uid']==l['host']:l['host']=min(remaining,key=lambda x:(not self.connected(x,now),x['joined']))['uid']
        elif l['status']=='starting':
            # The roster locked at start; this is a real forfeit, not a late join.
            self._begin(l)
            GAMES[l['game']]['module'].leave(l['state'],m['seat'],now,self.rng)
        elif l['status']=='active':GAMES[l['game']]['module'].leave(l['state'],m['seat'],now,self.rng)
        l['version']+=1;self.finish_if_needed(l)
    def _incomplete(self,l):
        mod=GAMES[l['game']]['module'];ab=getattr(mod,'abandon',None)
        if ab:ab(l['state'])      # Ludo: keeps a decided 1st place and reveals the dice seed
        else:finish(l['state'],reason='incomplete')
    def colours(self,l):
        # chosen colours are kept; everybody else gets the next free one (2 players default to opposite corners 0 and 2)
        ms=l['members'];n=len(ms);seen=[];out=[]
        for m in ms:
            c=m.get('color');out.append(c if c in (0,1,2,3) and c not in seen else None)
            if out[-1] is not None:seen.append(out[-1])
        free=[c for c in ([0,2] if n==2 else [0,1,2,3])+[0,1,2,3] if c not in seen];free=[c for i,c in enumerate(free) if c not in free[:i]]
        return [c if c is not None else free.pop(0) for c in out]
    def _begin(self,l):
        require(l['status']=='starting','not_starting');opts=copy.deepcopy(l['options']);opts['game']=l['game']
        if l['game']=='ludo':opts['seed']=secrets.token_hex(32);opts['idle_cap']=self.setting('games_idle_cap_seconds',600,60,86400)   # per match, never stored in l['options'], so a rematch always gets a new seed
        l['state']=GAMES[l['game']]['module'].create([m['uid'] for m in l['members']],self.rng,l['starts_at'],opts);l['status']='active';l['version']+=1
        if l['game']=='ludo' and any(m.get('color') is not None for m in l['members']):l['state']['colors']=self.colours(l)
    def _cancel(self,l,reason,post):
        l['status']='cancelled';l['public']=False;self.close_invites(l['id']);post.append(lambda:self.coins.refund_all(l['id'],reason));l['version']+=1
    async def action(self,uid,mid,b):
        self.account(uid);instance=self.instance(b);a=b.get('action');require(isinstance(a,dict) and isinstance(a.get('type'),str),'bad_action');motion=a['type']=='move' and canonical(self.load(mid)['game']) in ('patpal','bazaar');self.limited(uid,'motion' if motion else 'action',180 if motion else 80);l=self.load(mid)
        if not motion:
            aid,fp,prior=self.receipt(uid,b,'action',mid)
            if prior:
                if a['type']=='leave':return dict(ok=True,left=True,match_id=mid,status=l['status'],result=l.get('state',{}).get('result') if l.get('state') else None,duplicate=True)
                v=self.snapshot(l,uid,instance);v['duplicate']=True;return v
        if a['type']=='resume':
            member=self.member(l,uid);require(member,'not_member');require(member['instance']==instance or not self.connected(member,self.clock()),'another_device');member['instance']=instance
        m=self.lease(l,uid,b)
        if motion:
            require(l['status']=='active','not_started');GAMES[l['game']]['module'].apply(l['state'],m['seat'],a,self.clock(),self.rng);self.cache[mid]=copy.deepcopy(l)
            if self.clock()-self.last_persist.get(mid,0)>=1:
                with self.atomic():self.persist(l)
            return dict(ok=True,motion=True,version=l['version'],world_seq=l['state']['world_seq'])
        aid,fp,prior=self.receipt(uid,b,'action',mid)
        if prior:
            v=self.snapshot(l,uid,instance);v['duplicate']=True;return v
        self.expected(l,b);kind=a['type'];now=self.clock();post=[]
        if kind=='start':
            require(l['status']=='waiting','match_started');require(l['host']==uid,'host_only');members=self.members(l);require(len(members)>=GAMES[l['game']]['minimum'],'need_players')
            # Compact lobby seats once, then freeze roster/rules for this match.
            l['members']=sorted(members,key=lambda m:m['seat'])
            for seat,member in enumerate(l['members']):member['seat']=seat
            l.update(status='starting',public=False,starts_at=now+2);l['version']+=1;self.close_invites(mid);o=l.get('options') or {}
            if o.get('stake_kind')=='coins':post.append(lambda:self.coins.escrow(l,o['stake_amount']))     # all players pay at the start, inside the same transaction as the status change
        elif kind=='settings':
            require(l['status']=='waiting' and l['host']==uid,'host_only')
            if 'stake_kind' in a or 'stake_amount' in a:require(len(self.members(l))==1,'stake_locked')
            l['options']=clean_settings({k:a[k] for k in ('turn_seconds','stake_kind','stake_amount') if k in a},l['game'],l.get('options'));self.can_pay(uid,l['options']);l['version']+=1
        elif kind=='recruit':require(l['status']=='waiting' and l['host']==uid,'host_only');l['public']=a.get('on') is True;l['version']+=1
        elif kind=='leave':
            if l['status']=='waiting' and l['host']==uid and len(self.members(l))>1:self._cancel(l,'host_cancel',post)    # the host's «لغو بازی» closes the lobby for everyone
            else:self._leave(l,m,now)
        elif kind=='cancel':require(l['status']=='waiting' and l['host']==uid,'host_only');self._cancel(l,'cancel',post)
        elif kind=='kick':
            require(l['status']=='waiting' and l['host']==uid,'host_only');target=a.get('uid');require(type(target) is int and target!=uid,'bad_target');tm=self.member(l,target);require(tm,'not_member')
            tm['left']=True;l.setdefault('kicked',[]).append(target);seat=tm['seat'];post.append(lambda:self.coins.refund(mid,'kick',{seat}));l['version']+=1
        elif kind=='host':
            require(l['status']=='waiting' and l['host']==uid,'host_only');target=a.get('uid');require(type(target) is int and target!=uid,'bad_target');require(self.member(l,target),'not_member');l['host']=target;l['version']+=1
        elif kind=='color':
            require(l['status']=='waiting','match_started');require(l['game']=='ludo','bad_setting');c=a.get('color');require(c is None or type(c) is int and 0<=c<=3,'bad_color')
            require(c is None or not any(x.get('color')==c for x in self.members(l) if x['uid']!=uid),'color_taken');m['color']=c;l['version']+=1
        elif kind=='resume':m.update(seen=now,offline_since=None);l['version']+=1
        else:
            require(l['status']=='active','not_started');GAMES[l['game']]['module'].apply(l['state'],m['seat'],a,now,self.rng);l['version']+=1
            if a['type']=='move':mv=l.setdefault('moves',{});mv[str(m['seat'])]=mv.get(str(m['seat']),0)+1      # own moves (server auto-play does not count)
            self.finish_if_needed(l)
        with self.atomic():
            for fn in post:fn()
            if kind=='start':self.db.execute('DELETE FROM wkg_members WHERE match_id=?',(mid,))
            self.persist(l);self.record(uid,aid,fp,'action',l)
        if kind=='leave':return dict(ok=True,left=True,match_id=mid,status=l['status'],result=l['state']['result'] if l.get('state') else None)
        return self.snapshot(l,uid,instance)
    async def invite(self,uid,mid,b):
        self.account(uid);self.limited(uid,'invite',12);l=self.load(mid);self.lease(l,uid,b);aid,fp,prior=self.receipt(uid,b,'invite',mid)
        if prior:return dict(ok=True,home=self.home(uid))
        self.expected(l,b);require(l['status']=='waiting' and l['host']==uid,'host_only');require(len(self.members(l))<GAMES[l['game']]['maximum'],'match_full');targets=b.get('targets');require(isinstance(targets,list) and 1<=len(targets)<=16 and all(type(v) is int and v>0 for v in targets),'bad_targets');now=self.clock();ttl=self.invite_seconds()
        for target in set(targets):
            self.account(target);require(target!=uid and not self.member(l,target) and not self.blocked(uid,target),'invite_forbidden');same=self.salon and l.get('origin') and self.salon.member(l['origin'],uid) and self.salon.member(l['origin'],target);require(self.friend(uid,target) or same,'invite_friends_only')
        with self.atomic():
            for target in set(targets):
                pending=self.db.execute("SELECT 1 FROM wkg_invites WHERE match_id=? AND target=? AND state='pending' AND expires>?",(mid,target,now)).fetchone()
                if pending:continue
                self.db.execute('INSERT INTO wkg_invites VALUES(?,?,?,?,?,?,?)',(secrets.token_hex(16),mid,uid,target,now,now+ttl,'pending'))
            self.record(uid,aid,fp,'invite',l)
        return dict(ok=True,home=self.home(uid))
    async def reply(self,uid,invite_id,b):
        self.account(uid);instance=self.instance(b);r=self.db.execute('SELECT match_id,target,expires,state FROM wkg_invites WHERE id=?',(invite_id,)).fetchone();require(r and r[1]==uid,'invite_missing');mid=r[0];aid,fp,prior=self.receipt(uid,b,'reply:'+invite_id,mid);l=self.load(mid)
        if prior:return self.snapshot(l,uid,instance) if b.get('accept') is True else dict(ok=True,declined=True)
        require(r[3]=='pending' and r[2]>self.clock(),'invite_expired');require(l['status']=='waiting','match_started')
        if b.get('accept') is True:self._join(l,uid,instance)
        with self.atomic():
            self.db.execute('UPDATE wkg_invites SET state=? WHERE id=?',('accepted' if b.get('accept') is True else 'declined',invite_id));self.persist(l);self.record(uid,aid,fp,'reply:'+invite_id,l)
        return self.snapshot(l,uid,instance) if b.get('accept') is True else dict(ok=True,declined=True)
    def rematch_view(self,l,uid):
        r=l.get('rematch')
        if not r:return None
        now=self.clock();return dict(id=r['id'],status=r['status'],reason=r.get('reason'),proposer=r['proposer'],expires_at=r['expires'],votes=[dict(uid=u,vote=r['votes'].get(str(u))) for u in r['eligible']],my_vote=r['votes'].get(str(uid)),next_match=r.get('next'),same_players=True,settings=self.settings_view(l))
    def _rematch_tick(self,l,now):
        r=l.get('rematch')
        if not r or r['status']!='open':self.open_rematch.discard(l['id']);return False
        if now<r['expires'] and any(r['votes'].get(str(u)) is None for u in r['eligible']):return False
        # Decided: everyone answered, or the window closed. Only acceptors who are still free join; nobody else is touched.
        acc=[m for m in sorted(l['members'],key=lambda q:q['seat']) if m['uid'] in r['eligible'] and r['votes'].get(str(m['uid']))=='accept' and self.active_for(m['uid']) is None];g=GAMES[l['game']]
        l['version']+=1;self.open_rematch.discard(l['id'])
        if len(acc)<g['minimum']:
            r.update(status='failed',reason='declined' if all(r['votes'].get(str(u)) is not None for u in r['eligible']) else 'timeout');return True
        host=r['proposer'] if any(m['uid']==r['proposer'] for m in acc) else acc[0]['uid'];opts=copy.deepcopy(l.get('options') or {})
        if l['game'] in ('patpal','bazaar'):opts['role_queue']=l['state']['role_queue']
        if l['game']=='chess' and len(acc)==2:
            former=l['members'][l['state']['white']]['uid'];opts['white_seat']=next((i for i,m in enumerate(acc) if m['uid']!=former),0)
        n=self._new(l['game'],host,next(m['instance'] for m in acc if m['uid']==host),False,l.get('origin'),l['group'],l['round']+1,opts);n['members']=[]
        for seat,m in enumerate(acc):q=copy.deepcopy(m);q.update(seat=seat,joined=now,seen=now,offline_since=None,left=False);n['members'].append(q)
        self.persist(n);r.update(status='done',next=n['id'],accepted=[m['uid'] for m in acc]);l['next_match']=n['id'];return True
    async def rematch(self,uid,mid,b):
        # «یک دست دیگر»: propose / accept / decline. Nobody is enrolled without saying yes.
        self.account(uid);instance=self.instance(b);self.limited(uid,'rematch',12,60);l=self.load(mid);self.lease(l,uid,b);aid,fp,prior=self.receipt(uid,b,'rematch:'+mid)
        if prior:return self.snapshot(l,uid,instance)
        kind=b.get('action','propose');require(kind in ('propose','accept','decline'),'bad_action');require(l['status']=='finished','not_finished');now=self.clock()
        with self.atomic():
            self._rematch_tick(l,now);r=l.get('rematch');mem=self.member(l,uid);require(mem,'not_member')
            if r and r['status']=='open':pass
            elif kind=='propose':
                if r and r['status']=='done':require(False,'rematch_done')
                require(self.active_for(uid) is None,'already_in_match');eligible=[m['uid'] for m in sorted(self.members(l),key=lambda q:q['seat'])];require(len(eligible)>=GAMES[l['game']]['minimum'],'need_players')
                r=l['rematch']=dict(id=secrets.token_hex(8),status='open',proposer=uid,created=now,expires=now+self.rematch_seconds(),eligible=eligible,votes={},reason=None);self.open_rematch.add(l['id'])
            else:require(False,'no_rematch')
            require(uid in r['eligible'],'not_member')
            if kind=='decline':r['votes'][str(uid)]='decline'
            else:
                require(self.active_for(uid) is None,'already_in_match');r['votes'][str(uid)]='accept'
            l['version']+=1;self._rematch_tick(l,now);self.persist(l);self.record(uid,aid,fp,'rematch:'+mid,l)
        return self.snapshot(l,uid,instance)
    async def next_match(self,uid,mid,b):
        # legacy route /next: now only means "propose a rematch" (no one is pulled in)
        b=dict(b);b.setdefault('action','propose');return await self.rematch(uid,mid,b)
    def lobbies(self,uid,game=None):
        if game is not None:game=canonical(game);require(game in GAMES,'unknown_game')
        rows=self.db.execute("SELECT id FROM wkg_matches WHERE status='waiting' AND public=1 ORDER BY created DESC LIMIT 100").fetchall();out=[]
        for row in rows:
            l=self.load(row[0])
            if game and game!=l['game'] or len(self.members(l))>=GAMES[l['game']]['maximum'] or any(self.blocked(uid,m['uid']) for m in self.members(l)):continue
            v=self.summary(l,uid);v['members']=[dict(self.person(m['uid'],uid),seat=m['seat'],host=m['uid']==l['host']) for m in self.members(l)];out.append(v)
            if len(out)==30:break
        return out
    def live(self):
        out={g:0 for g in GAMES}
        for g,n in self.db.execute("SELECT game,count(*) FROM wkg_matches WHERE status IN ('starting','active') GROUP BY game"):
            if g in out:out[g]=n
        return out
    def wallet(self,uid):
        # read-only: whole coins (wallet units / 100). chips do not exist yet, so no chips key
        return dict(coins=self.coins.coins(uid)) if self.coins.ready() else None
    def record_counts(self,uid,game=None):
        # NOTE: every leaderboard / supply / total query on wallet or ledger tables must exclude uid<0 (the escrow account holds running pots). This one is per player (uid>0 only).
        if uid<=0:return {}
        rows=self.db.execute("SELECT game,count(*),sum(outcome='win') FROM wkg_result_people WHERE uid=?"+(' AND game=?' if game else '')+' GROUP BY game',[uid,game] if game else [uid]).fetchall();return {g:(n,int(w or 0)) for g,n,w in rows}
    def catalog(self,uid):
        live=self.live();rec=self.record_counts(uid);games=[]
        for g in public_catalog():n,w=rec.get(g['id'],(0,0));games.append(dict(g,live=live.get(g['id'],0),played=n,wins=w))
        return dict(ok=True,games=games,reconnect_seconds=45,invite_seconds=self.invite_seconds(),rematch_seconds=self.rematch_seconds(),turn_choices=list(TURN_CHOICES),stake_kinds=list(STAKE_KINDS),features=self.features())
    def home(self,uid):
        now=self.clock();active=self.active_for(uid);invites=[]
        for iid,mid,sender,expires in self.db.execute("SELECT id,match_id,sender,expires FROM wkg_invites WHERE target=? AND state='pending' AND expires>? ORDER BY created DESC LIMIT 20",(uid,now)):
            l=self.load(mid)
            if l['status']!='waiting' or len(self.members(l))>=GAMES[l['game']]['maximum'] or self.blocked(uid,sender):continue
            invites.append(dict(id=iid,match=self.summary(l,uid),sender=self.profile(sender,uid),expires=expires,expires_at=expires))
        return dict(ok=True,server_time=now,resume=self.summary(active,uid) if active else None,invites=invites,one_needed=[l for l in self.lobbies(uid) if l['one_needed']],live=self.live(),wallet=self.wallet(uid))
    def _tick_lobby(self,l,now):
        if l['status']=='finished':return self._rematch_tick(l,now)
        if l['status'] not in LIVE:return False
        auto=l['game']=='ludo' and l['status']=='active' and l.get('state') is not None
        expired=[];changed=False
        for m in self.members(l):
            if self.connected(m,now):continue
            if m.get('offline_since') is None:m['offline_since']=m['seen']+6;changed=True
            if now-m['offline_since']>=45:expired.append(m)
        if auto:
            # Ludo: an offline player is never forfeited by time; the server plays for them. Only when every player still in the game is gone for 45 s does it end.
            act=l['state']['active'];mine=[m for m in self.members(l) if m['seat'] in act]
            if mine and all(m in expired for m in mine):
                for m in expired:m['left']=True
                GAMES[l['game']]['module'].abandon(l['state']);self.finish_if_needed(l);l['version']+=1;return True
            expired=[]
        if expired and len(expired)==len(self.members(l)):
            for m in expired:m['left']=True
            if l.get('state') is not None:self._incomplete(l);self.finish_if_needed(l)
            elif l['status']=='starting':self._begin(l);self._incomplete(l);self.finish_if_needed(l)
            else:l['status']='cancelled';l['public']=False;self.close_invites(l['id']);self.coins.refund_all(l['id'],'cancel')
            l['version']+=1;return True
        for m in expired:self._leave(l,m,now);changed=True
        if l['status']=='starting' and now>=l['starts_at']:self._begin(l);changed=True
        if l['status']=='active':
            mod=GAMES[l['game']]['module'];s=l['state'];s['connected']=[self.connected(m,now) and not m['left'] for m in l['members']]
            if mod.tick(s,now,self.rng):l['version']+=1;changed=True
            if l['game']=='ludo':
                for m in self.members(l):
                    if m['seat'] not in s['active'] and m['seat'] in s['left']:m['left']=True;changed=True    # removed by AFK rule: service membership follows
            if changed:self.finish_if_needed(l)
            if mod is world:mod.advance_motion(s,now)
        return changed
    def heal(self):
        # self-heal pass for coins: a pot that is still in escrow while its match is over (or gone) is settled or refunded exactly once
        if self.clock()-self.last_clean>=3600:self.last_clean=self.clock();self.db.execute('DELETE FROM wkg_chat WHERE created<?',(self.clock()-3*86400,));self.db.execute('DELETE FROM wkg_graves WHERE created<?',(self.clock()-365*86400,));self.db.commit()     # chat is kept 3 days, graves 365 days, cleaned hourly
        for mid in self.coins.pending():
            row=self.db.execute('SELECT status FROM wkg_matches WHERE id=?',(mid,)).fetchone()
            if row and row[0] in LIVE:
                # a coin match that has been LIVE with no move for 2 h is ended as incomplete: everybody gets the entry back
                if row[0]=='waiting':continue
                with self.atomic():
                    l=self.load(mid);s=l.get('state');last=max(s.get('phase_at') or 0,l.get('starts_at') or 0,l['created']) if s else max(l.get('starts_at') or 0,l['created'])
                    if self.clock()-last>7200:
                        if l['status']=='starting':self._begin(l)
                        self._incomplete(l);self.finish_if_needed(l);l['version']+=1;self.persist(l)
                continue
            with self.atomic():
                l=self.load(mid) if row else None;res=((l or {}).get('state') or {}).get('result')
                if l and l['status']=='finished' and res:self.coins.settle(l,res)
                else:self.coins.refund_all(mid,'recovered')
    async def tick(self):
        now=self.clock();ids=[r[0] for r in self.db.execute("SELECT id FROM wkg_matches WHERE status IN ('waiting','starting','active')").fetchall()]+list(self.open_rematch)
        async with self.lock:
            for mid in ids:
                l=self.load(mid)
                with self.atomic():
                    changed=self._tick_lobby(l,now)
                    if changed or now-self.last_persist.get(mid,0)>=1:self.persist(l)
                    else:self.cache[mid]=copy.deepcopy(l)
            self.db.execute("UPDATE wkg_invites SET state='expired' WHERE state='pending' AND expires<=?",(now,));self.db.commit()
            if now-self.last_heal>=30:self.last_heal=now;self.heal()
            for ticket in list(self.tickets):
                if self.tickets[ticket]['expires']<=now:self.tickets.pop(ticket,None)
        self.seq+=1;await self.broadcast()
    async def broadcast(self):
        for uid,c in list(self.connections.items()):
            if c['ws'].closed:continue
            try:
                self.account(uid)
                check=self.n.get('check_init')
                if check and not check(c.get('auth') or ''):await c['ws'].close(code=4003,message=b'auth');continue
                if c.get('match'):
                    l=self.load(c['match']);m=self.member(l,uid)
                    if not m or m['instance']!=c['instance']:await c['ws'].send_json(dict(type='lease_lost'));c['match']=None
                    else:
                        include_map=c.get('map_match')!=l['id'];key=(l['id'],l['version'],l.get('state',{}).get('world_seq',0) if l.get('state') else 0,int(self.clock()*4) if l['game']=='chess' else int(self.clock()))
                        changed_key=key!=c.get('snapshot_key') or include_map
                        c['snapshot_key']=key
                        if changed_key:
                            value=self.snapshot(l,uid,c['instance'],include_map);signature=json.dumps({k:v for k,v in value.items() if k not in ('server_time','seq')},sort_keys=True,separators=(',',':'))
                            if signature!=c.get('state_signature'):
                                await c['ws'].send_json(dict(type='snapshot',data=value));c['state_signature']=signature
                                if value.get('state',{}).get('map'):c['map_match']=l['id']
                if self.clock()<c.get('next_home_at',0):continue
                c['next_home_at']=self.clock()+1
                home=self.home(uid);signature=json.dumps({k:v for k,v in home.items() if k!='server_time'},sort_keys=True,separators=(',',':'))
                if signature!=c.get('home_signature'):await c['ws'].send_json(dict(type='home',data=home));c['home_signature']=signature
            except GameError:
                if not c['ws'].closed:await c['ws'].close(code=4003,message=b'auth')
            except (ConnectionError,RuntimeError):pass
    async def stop_voice(self,uid,connection):
        mid=connection.get('match')
        if not mid:return
        for target,c in list(self.connections.items()):
            if target!=uid and c.get('match')==mid and not c['ws'].closed:
                try:await c['ws'].send_json(dict(type='voice',source=uid,match=mid,payload=dict(type='stop')))
                except (ConnectionError,RuntimeError):pass
    async def websocket(self,request):
        token=request.query.get('ticket','');ticket=self.tickets.pop(token,None)
        if not ticket or ticket['expires']<=self.clock():return web.json_response(dict(ok=False,err='auth'),status=401)
        uid=ticket['uid'];instance=ticket['instance']
        try:
            self.account(uid);check=self.n.get('check_init');require(not check or check(ticket.get('auth') or ''),'auth')
        except GameError:return web.json_response(dict(ok=False,err='auth'),status=401)
        old=self.connections.get(uid)
        if old and not old['ws'].closed and old['instance']!=instance and self.active_for(uid):return web.json_response(dict(ok=False,err='another_device'),status=409)
        if old and not old['ws'].closed:await old['ws'].close(code=4001,message=b'new_connection')
        ws=web.WebSocketResponse(heartbeat=10,max_msg_size=70000);await ws.prepare(request);c=dict(ws=ws,instance=instance,match=None,map_match=None,auth=ticket.get('auth'));self.connections[uid]=c
        await ws.send_json(dict(type='ready',server_time=self.clock(),seq=self.seq))
        try:
            async for message in ws:
                if message.type!=web.WSMsgType.TEXT:continue
                try:
                    data=json.loads(message.data);require(isinstance(data,dict),'bad_message');kind=data.get('type');self.account(uid);check=self.n.get('check_init');require(not check or check(c.get('auth') or ''),'auth')
                    if kind=='watch':
                        if c.get('match') and c['match']!=data.get('match'):await self.stop_voice(uid,c)
                        async with self.lock:
                            l=self.load(data.get('match'));m=self.lease(l,uid,dict(instance=instance));c.update(match=l['id'],map_match=None,state_signature=None)
                            with self.atomic():self.persist(l)
                        await self.broadcast()
                    elif kind=='unwatch':
                        await self.stop_voice(uid,c);c.update(match=None,map_match=None,state_signature=None,snapshot_key=None)
                    elif kind=='heartbeat':
                        async with self.lock:
                            active=self.active_for(uid)
                            if active:
                                m=self.member(active,uid)
                                if m['instance']==instance:m.update(seen=self.clock(),offline_since=None);self.cache[active['id']]=copy.deepcopy(active)
                        await ws.send_json(dict(type='pong',server_time=self.clock(),seq=self.seq))
                    elif kind=='voice':
                        self.limited(uid,'voice',300);mid=c.get('match');require(mid and isinstance(data.get('payload'),dict),'voice_forbidden');l=self.load(mid);self.lease(l,uid,dict(instance=instance),False);target=data.get('target');recipient=self.connections.get(target);require(type(target) is int and target!=uid and recipient and recipient.get('match')==mid,'voice_forbidden');member=self.member(l,target);require(member and member['instance']==recipient['instance'] and l['status'] in LIVE,'voice_forbidden');payload=data['payload'];require(payload.get('type') in ('offer','answer','candidate','mute','stop'),'bad_signal');await recipient['ws'].send_json(dict(type='voice',source=uid,payload=payload,match=mid))
                    else:require(False,'bad_message')
                except (GameError,ValueError,TypeError) as e:await ws.send_json(dict(type='error',err=getattr(e,'code','bad_message')))
        finally:
            if self.connections.get(uid) is c:
                await self.stop_voice(uid,c)
                self.connections.pop(uid,None)
                async with self.lock:
                    l=self.active_for(uid)
                    if l:
                        m=self.member(l,uid)
                        if m and m['instance']==instance:m['offline_since']=self.clock();m['seen']=self.clock();self.cache[l['id']]=copy.deepcopy(l)
                        with self.atomic():self.persist(l)
        return ws
    def chat_post(self,uid,mid,b):
        # members only, text only (max 300), rate limited; the dice is rolled by the server and is silent
        self.account(uid);l=self.load(mid);require(self.member(l,uid) and l['status'] in LIVE,'not_member');kind=b.get('kind','text');require(isinstance(kind,str) and kind in social.KINDS,'bad_kind');cid=b.get('cid')
        require(cid is None or isinstance(cid,str) and re.fullmatch(r'[A-Za-z0-9_-]{8,64}',cid),'bad_cid')
        if cid:
            # a retry with the same client id returns the same item (text, emoji and dice alike) and costs nothing
            r=self.db.execute('SELECT id,match_id,kind,text,value,created FROM wkg_chat WHERE uid=? AND cid=?',(uid,cid)).fetchone()
            if r:require(r[1]==mid,'intent_mismatch');return dict(ok=True,duplicate=True,items=[dict(id=r[0],uid=uid,kind=r[2],text=r[3],value=r[4],at=r[5],silent=r[2]=='dice')])
        if kind=='dice':self.limited(uid,'dice',4,10);text=None;value=secrets.randbelow(6)+1
        else:self.limited(uid,'chat',6,10);self.limited(uid,'chat_min',30,60);text=social.clean_text(b.get('text'),kind);value=None
        now=self.clock()
        with self.atomic():
            c=self.db.execute('INSERT INTO wkg_chat(match_id,uid,kind,text,value,created,cid) VALUES(?,?,?,?,?,?,?)',(mid,uid,kind,text,value,now,cid));self.db.execute('DELETE FROM wkg_chat WHERE match_id=? AND id NOT IN (SELECT id FROM wkg_chat WHERE match_id=? ORDER BY id DESC LIMIT ?)',(mid,mid,social.HISTORY))
        return dict(ok=True,items=[dict(id=c.lastrowid,uid=uid,kind=kind,text=text,value=value,at=now,silent=kind=='dice')])
    def chat_since(self,uid,mid,since):
        self.account(uid);self.limited(uid,'chatpoll',120,60);l=self.load(mid);self.allowed(l,uid,True)
        try:since=max(0,int(since or 0))
        except (TypeError,ValueError):since=0
        rows=self.db.execute('SELECT id,uid,kind,text,value,created FROM wkg_chat WHERE match_id=? AND id>? ORDER BY id LIMIT 100',(mid,since)).fetchall();hide={}
        items=[dict(id=r[0],uid=r[1],kind=r[2],text=r[3],value=r[4],at=r[5],silent=r[2]=='dice') for r in rows if r[1]==uid or not hide.setdefault(r[1],self.blocked(uid,r[1]))]
        return dict(ok=True,items=items,last=rows[-1][0] if rows else since)
    def link(self,uid,mid):
        self.account(uid);self.limited(uid,'link',10,60);l=self.load(mid);require(self.member(l,uid),'not_member');require(l['status']=='waiting','match_started');ttl=self.link_seconds();exp=int(self.clock())+ttl
        return dict(ok=True,token=social.make_token(self.link_key,mid,exp),expires_at=exp,seconds=ttl)
    async def join_link(self,uid,b):
        self.account(uid);self.limited(uid,'linkjoin',10,60);instance=self.instance(b);mid=social.read_token(self.link_key,b.get('token'),self.clock());l=self.load(mid);aid,fp,prior=self.receipt(uid,b,'join_link',mid)
        if prior:return self.snapshot(l,uid,instance)
        self._join(l,uid,instance,linked=True)
        with self.atomic():self.persist(l);self.record(uid,aid,fp,'join_link',l);self.db.execute("UPDATE wkg_invites SET state='accepted' WHERE target=? AND match_id=? AND state='pending'",(uid,mid))
        return self.snapshot(l,uid,instance)
    async def quick(self,uid,b):
        # fills the fullest open public lobby of the game; runs under the service lock, so two callers can never take the same last seat
        self.account(uid);self.limited(uid,'quick',12,60);instance=self.instance(b);game=canonical(b.get('game'));require(game in GAMES,'unknown_game');aid,fp,prior=self.receipt(uid,b,'quick')
        if prior:return self.snapshot(self.load(prior[2]),uid,instance)
        kind=b.get('stake_kind','friendly');require(isinstance(kind,str) and kind in STAKE_KINDS,'bad_stake_kind');require(kind!='chips','chips_unavailable');amount=b.get('stake_amount')
        require(amount is None or type(amount) is int and amount>=0,'bad_stake_amount')
        if kind=='coins':require(type(amount) is int and amount>0,'bad_stake_amount');require(amount<=self.setting('games_stake_max',1000,1,1000000),'stake_too_high')
        require(self.active_for(uid) is None,'already_in_match');found=[]
        for (mid,) in self.db.execute("SELECT id FROM wkg_matches WHERE status='waiting' AND public=1 AND game=? ORDER BY created LIMIT 50",(game,)).fetchall():
            l=self.load(mid);o=l.get('options') or {};n=len(self.members(l));cap=GAMES[game]['maximum']
            if n>=cap or o.get('stake_kind','friendly')!=kind or amount is not None and o.get('stake_amount',0)!=amount or uid in l.get('kicked',[]) or any(self.blocked(uid,m['uid']) for m in self.members(l)):continue
            found.append((-n/cap,l['created'],l))
        found.sort(key=lambda x:(x[0],x[1]))
        for _,_,l in found:
            try:self._join(l,uid,instance)
            except GameError:continue
            with self.atomic():self.persist(l);self.record(uid,aid,fp,'quick',l);self.db.execute("UPDATE wkg_invites SET state='accepted' WHERE target=? AND match_id=? AND state='pending'",(uid,l['id']))
            return self.snapshot(l,uid,instance)
        raise GameError('no_lobby',404)
    def invitees(self,l,uid):
        require(l['status']=='waiting' and l['host']==uid and self.member(l,uid),'host_only')
        ids=set()
        for a,b in self.db.execute("SELECT a,b FROM wm70_friends WHERE state='accepted' AND (a=? OR b=?)",(uid,uid)):ids.add(b if a==uid else a)
        if l.get('origin') and self.salon and self.origin(l['origin'],uid) and self.salon.member(l['origin'],uid):ids.update(self.salon.present(l['origin']))
        out=[]
        for target in ids:
            if target==uid or self.member(l,target) or self.blocked(uid,target):continue
            try:self.account(target)
            except GameError:continue
            chat=self.n.get('WM_CHAT2');p=chat.person(target,uid) if chat else self.profile(target,uid)
            out.append(dict(id=p['id'],name=p['name'],avatar=p.get('avatar'),online=p.get('online') is True))
        return dict(ok=True,items=sorted(out,key=lambda p:(not p['online'],p['name']))[:100])
    def hashed(self,value):
        return hashlib.sha256(self.link_key+value.encode()).hexdigest()[:24]
    def req_begin(self,request):
        # per-request SAVEPOINT: a failing request undoes only its own writes. Device / last-hop IP are kept as salted hashes (never logged).
        h=request.headers;dev=h.get('X-Device','').strip();ip=request.remote or ''
        if ip in ('127.0.0.1','::1') or ip.startswith(('10.','192.168.')):ip=h.get('X-Forwarded-For','').split(',')[-1].strip() or h.get('X-Real-IP','').strip()     # behind the proxy the peer is the proxy itself; no forwarded header = no IP check
        self.ctx={k:self.hashed(v) for k,v in (('dev',dev if 0<len(dev)<=128 else ''),('ip',ip[:64])) if v}
        self.began=not self.db.in_transaction
        if self.began:self.db.execute('BEGIN')
        self.db.execute('SAVEPOINT req');self.sp=True
    def req_end(self):
        if self.sp:
            self.sp=False
            try:self.db.execute('RELEASE req')
            except sqlite3.Error:pass
            if self.began and self.db.in_transaction:self.db.commit()
        self.ctx={}
    def req_abort(self):
        if self.sp:
            self.sp=False
            try:self.db.execute('ROLLBACK TO req');self.db.execute('RELEASE req')
            except sqlite3.Error:self.db.rollback()       # a commit inside the request already closed the savepoint: undo what is still pending
            if self.began and self.db.in_transaction:self.db.rollback()
        self.ctx={}
    async def dispatch(self,request):
        uid=int(request['u']['id']);op=request.match_info.get('op');mid=request.match_info.get('mid');b={}
        try:
            self.account(uid)
            if request.method=='POST':
                require(request.content_length is None or request.content_length<=16000,'request_too_large');b=await request.clone(client_max_size=16000).json();require(isinstance(b,dict),'bad_request')
            async with self.lock:
                self.req_begin(request)
                # Apply deadlines before accepting a late move or reopening a seat.
                if mid and op not in ('chat','chat_since'):
                    l=self.load(mid)
                    with self.atomic():
                        if self._tick_lobby(l,self.clock()):self.persist(l)
                if op=='catalog':value=self.catalog(uid)
                elif op=='rankings':
                    ranks=self.n.get('WKG_RANKINGS');require(ranks is not None,'rankings_unavailable');value=ranks.leaderboard(uid,'games',str(request.query.get('period') or 'month'),game=request.query.get('game'))
                elif op=='home':
                    active=self.active_for(uid)
                    if active:
                        m=self.member(active,uid)
                        if m and m['instance']==request.query.get('instance'):m.update(seen=self.clock(),offline_since=None);self.cache[active['id']]=copy.deepcopy(active)
                    value=self.home(uid)
                elif op=='graves':value=self.graves(uid,request.query)
                elif op=='history':
                    game=canonical(request.query.get('game')) if request.query.get('game') else None
                    if game:require(game in GAMES,'unknown_game')
                    rows=self.db.execute('SELECT r.payload FROM wkg_results r JOIN wkg_result_people p ON p.match_id=r.match_id WHERE p.uid=?'+(' AND r.game=?' if game else '')+' ORDER BY r.created DESC LIMIT 30',([uid,game] if game else [uid])).fetchall();n,w=(lambda c:(sum(x[0] for x in c.values()),sum(x[1] for x in c.values())))(self.record_counts(uid,game));value=dict(ok=True,items=[json.loads(r[0]) for r in rows],played=n,wins=w)
                elif op=='lobbies':value=dict(ok=True,items=self.lobbies(uid,request.query.get('game')))
                elif op=='create':value=await self.create(uid,b)
                elif op=='get':
                    active=self.load(mid);m=self.member(active,uid)
                    if m and m['instance']==request.query.get('instance'):m.update(seen=self.clock(),offline_since=None);self.cache[mid]=copy.deepcopy(active)
                    value=self.snapshot(active,uid,request.query.get('instance'))
                elif op=='invitees':value=self.invitees(self.load(mid),uid)
                elif op=='join':value=await self.join(uid,mid,b)
                elif op=='action':value=await self.action(uid,mid,b)
                elif op=='invite':value=await self.invite(uid,mid,b)
                elif op=='reply':value=await self.reply(uid,request.match_info['invite_id'],b)
                elif op=='next':value=await self.next_match(uid,mid,b)
                elif op=='chat':value=self.chat_post(uid,mid,b)
                elif op=='chat_since':value=self.chat_since(uid,mid,request.query.get('since'))
                elif op=='link':value=self.link(uid,mid)
                elif op=='join_link':value=await self.join_link(uid,b)
                elif op=='quick':value=await self.quick(uid,b)
                elif op=='rematch':value=await self.rematch(uid,mid,b)
                elif op=='socket':
                    self.limited(uid,'socket',20,60);instance=self.instance(b);token=secrets.token_hex(24);self.tickets[token]=dict(uid=uid,instance=instance,expires=self.clock()+30,auth=request.headers.get('X-Init',''));value=dict(ok=True,ticket=token,expires=self.clock()+30)
                else:raise GameError('not_found',404)
            self.req_end()
            if op in ('chat','chat_since'):return self.n['J'](value)     # silent: no version bump, no snapshot/home push, no sound
            self.seq+=1
            if request.method=='POST' and not value.get('motion'):
                for c in self.connections.values():c['next_home_at']=0
            await self.broadcast();return self.n['J'](value)
        except GameError as e:self.req_abort();return self.n['J'](dict(ok=False,**{k:v for k,v in e.info.items() if k not in ('ok','err')},err=e.code),e.status)
        except (ValueError,TypeError,json.JSONDecodeError):self.req_abort();return self.n['J'](dict(ok=False,err='bad_request'),400)
        except Exception:
            self.req_abort();raise
    def routes(self,app):
        def add(method,path,op):
            async def endpoint(req):req.match_info['op']=op;return await self.dispatch(req)
            app.router.add_route(method,'/api/app/games'+path,self.n['auth'](endpoint))
        app.router.add_get('/api/app/games/ws',self.websocket)
        for method,path,op in [('GET','/catalog','catalog'),('GET','/rankings','rankings'),('GET','/history','history'),('GET','/home','home'),('GET','/lobbies','lobbies'),('GET','/graves','graves'),('POST','/create','create'),('POST','/socket','socket'),('POST','/invites/{invite_id}','reply'),('GET','/{mid}','get'),('POST','/{mid}/join','join'),('POST','/{mid}/action','action'),('POST','/{mid}/invite','invite'),('GET','/{mid}/invitees','invitees'),('POST','/{mid}/next','next'),('POST','/{mid}/rematch','rematch'),('GET','/{mid}/chat','chat_since'),('POST','/{mid}/chat','chat'),('POST','/{mid}/link','link'),('POST','/join_link','join_link'),('POST','/quick','quick')]:add(method,path,op)
        async def start(app):self.task=asyncio.create_task(self.loop())
        async def stop(app):
            self.stopped=True
            if self.task:self.task.cancel()
            for c in list(self.connections.values()):await c['ws'].close()
            if self.task:
                try:await self.task
                except asyncio.CancelledError:pass
        app.on_startup.append(start);app.on_cleanup.append(stop)
    async def loop(self):
        while not self.stopped:
            try:await self.tick()
            except asyncio.CancelledError:raise
            except Exception:
                log=self.n.get('log')
                if log:log.exception('Wakhan games tick failed')
            await asyncio.sleep(.1)
