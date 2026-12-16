"""COINS escrow and payout for games (stake_kind='coins' only).

Uses the existing wallet tables wm_coin_accounts / wm_coin_ops / wm_coin_entries with exactly the same row shape and
rules as Wallet.move() in wakhan_wallet_v23.py (1 coin = 100 units, UNIQUE(uid,request_key) makes every move idempotent).
It never creates or alters a wallet table and never touches «لعل» (a different currency, other tables).

Flow: start -> every player pays into the escrow account; finish -> escrow pays the prize by seat; cancel/incomplete -> refund.
All writes run on the caller's connection INSIDE the caller's transaction, so a crash can never leave coins half moved.
Each move is also written to wkg_stakes (our own ledger, with a reason).
"""
import json,time
from .common import GameError,require

ESCROW=-9001           # holds only the pots of running matches (CHECK(uid=0 OR balance>=0) means it can never go negative)
UNIT=100               # 1 coin = 100 wallet units
NEED={'wm_coin_accounts':('uid','balance'),'wm_coin_ops':('id','kind','uid','target','units','request_key','meta','ts'),'wm_coin_entries':('op','uid','delta')}

class Coins:
    def __init__(self,db,clock=time.time):
        self.db=db;self.clock=clock;self.checked=(0,False)
    def create_tables(self):
        # our own ledger only; wallet tables are never created here
        self.db.executescript('''
CREATE TABLE IF NOT EXISTS wkg_stakes(match_id TEXT NOT NULL,seat INTEGER NOT NULL,uid INTEGER NOT NULL,kind TEXT NOT NULL,units INTEGER NOT NULL,reason TEXT NOT NULL,op INTEGER,created REAL NOT NULL,PRIMARY KEY(match_id,seat,kind));
CREATE INDEX IF NOT EXISTS wkg_stake_uid ON wkg_stakes(uid,created);
CREATE TABLE IF NOT EXISTS wkg_open(match_id TEXT PRIMARY KEY,created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS wkg_flags(a INTEGER NOT NULL,b INTEGER NOT NULL,kind TEXT NOT NULL,day INTEGER NOT NULL,n INTEGER NOT NULL,match_id TEXT,created REAL NOT NULL,PRIMARY KEY(a,b,kind,day));
''')
    def ready(self):
        now=self.clock();at,ok=self.checked
        if now-at<30 and at:return ok
        ok=True
        for table,cols in NEED.items():
            have={r[1] for r in self.db.execute('PRAGMA table_info('+table+')')}
            if not set(cols)<=have:ok=False
        self.checked=(now,ok);return ok
    def balance(self,uid):
        r=self.db.execute('SELECT COALESCE(balance,0) FROM wm_coin_accounts WHERE uid=?',(uid,)).fetchone();return int(r[0]) if r else 0
    def coins(self,uid):return self.balance(uid)//UNIT
    def move(self,kind,uid,target,units,key,meta):
        # same statements as Wallet.move(); caller owns the transaction
        encoded=json.dumps(meta,sort_keys=True,separators=(',',':'))
        old=self.db.execute('SELECT id,kind,target,units,meta FROM wm_coin_ops WHERE uid=? AND request_key=?',(uid,key)).fetchone()
        if old:
            require(tuple(old[1:])==(kind,target,units,encoded),'intent_mismatch');return old[0],False
        require(type(units) is int and units>0 and uid!=target,'bad_amount')
        for account in (uid,target):self.db.execute('INSERT OR IGNORE INTO wm_coin_accounts(uid) VALUES(?)',(account,))
        r=self.db.execute('UPDATE wm_coin_accounts SET balance=COALESCE(balance,0)-? WHERE uid=? AND (uid=0 OR COALESCE(balance,0)>=?)',(units,uid,units))
        require(r.rowcount==1,'insufficient_coins')
        self.db.execute('UPDATE wm_coin_accounts SET balance=COALESCE(balance,0)+? WHERE uid=?',(units,target))
        c=self.db.execute('INSERT INTO wm_coin_ops(kind,uid,target,units,request_key,meta,ts) VALUES(?,?,?,?,?,?,?)',(kind,uid,target,units,key,encoded,int(self.clock())))
        self.db.executemany('INSERT INTO wm_coin_entries VALUES(?,?,?)',[(c.lastrowid,uid,-units),(c.lastrowid,target,units)])
        return c.lastrowid,True
    def row(self,mid,seat,kind):return self.db.execute('SELECT uid,units,reason,op FROM wkg_stakes WHERE match_id=? AND seat=? AND kind=?',(mid,seat,kind)).fetchone()
    def note(self,mid,seat,uid,kind,units,reason,op=None):
        self.db.execute('INSERT OR IGNORE INTO wkg_stakes VALUES(?,?,?,?,?,?,?,?)',(mid,seat,uid,kind,units,reason,op,self.clock()))
    def stakes(self,mid):return self.db.execute("SELECT seat,uid,units FROM wkg_stakes WHERE match_id=? AND kind='in' ORDER BY seat",(mid,)).fetchall()
    def settled(self,mid):return self.row(mid,-1,'settled') is not None
    def escrow(self,l,amount):
        """Debit every player (amount coins each) into escrow. All or nothing: anyone short -> insufficient_coins naming who."""
        require(self.ready(),'coins_unavailable');units=amount*UNIT;mid=l['id'];players=[(m['seat'],m['uid']) for m in l['members'] if not m['left']]
        short=[uid for seat,uid in players if not self.row(mid,seat,'in') and self.balance(uid)<units]
        if short:raise GameError('insufficient_coins',409,dict(short=short,short_count=len(short)))     # escrow only runs for the host's start; the list never reaches anybody else
        self.db.execute('INSERT OR IGNORE INTO wkg_open VALUES(?,?)',(mid,self.clock()))
        for seat,uid in players:
            if self.row(mid,seat,'in'):continue
            op,_=self.move('games_stake',uid,ESCROW,units,'games:%s:%d:in'%(mid,seat),dict(match=mid,game=l['game'],seat=seat,reason='stake'))
            self.note(mid,seat,uid,'in',units,'stake',op)
        return len(players)*units
    def refund(self,mid,reason,seats=None):
        """Give the stake back (only seats that paid and were not paid back or settled). No-op when nothing was escrowed."""
        if self.settled(mid):return 0
        total=0
        for seat,uid,units in self.stakes(mid):
            if seats is not None and seat not in seats:continue
            if self.row(mid,seat,'refund'):continue
            op,_=self.move('games_refund',ESCROW,uid,units,'games:%s:%d:refund'%(mid,seat),dict(match=mid,seat=seat,reason=reason));self.note(mid,seat,uid,'refund',units,reason,op);total+=units
        return total
    def refund_all(self,mid,reason):
        t=self.refund(mid,reason)
        if self.stakes(mid) and all(self.row(mid,s,'refund') for s,_,_ in self.stakes(mid)):self.close(mid,t,'refund:'+reason)
        return t
    def close(self,mid,units,reason):
        self.note(mid,-1,0,'settled',units,reason);self.db.execute('DELETE FROM wkg_open WHERE match_id=?',(mid,))
    def pair_net(self,a,b,since):
        g=lambda x,y:self.db.execute('SELECT coalesce(sum(units),0) FROM wkg_stakes WHERE uid=? AND kind=? AND created>?',(x,'pair:%d'%y,since)).fetchone()[0]
        return g(a,b)-g(b,a)
    def settle(self,l,result,refund_seats=(),prize=None,pair_cap=None):
        """Pay the computed prize (by seat) from escrow in the caller's transaction. Idempotent. NO rake: every unit of the pot goes back to players.
        refund_seats: entries that are refunded to their owner and stay out of the pot. pair_cap (units): max net won by one player from one opponent per 24 h; the excess goes back to the payer.
        Returns a small report (paid / refunded units) or None when no coins were staked."""
        mid=l['id'];ins=self.stakes(mid)
        if not ins:return None
        if self.settled(mid):return dict(done=True,duplicate=True)
        R=set(refund_seats);pot_all=sum(u for _,_,u in ins);pot=sum(u for s,_,u in ins if s not in R);details=(result or {}).get('details') or {};prize=prize or details.get('prize') or {}
        by=prize.get('by_seat');returned=prize.get('returned',0)
        ok=(result or {}).get('reason')!='incomplete' and prize.get('kind')=='coins' and isinstance(by,list) and len(by)>=len(ins) and all(type(x) is int and x>=0 for x in by) and type(returned) is int and returned>=0 and prize.get('pot',-1)*UNIT==pot and sum(by)+returned==prize['pot'] and prize.get('stake',-1)*UNIT*len(ins)==pot_all and all(by[s]==0 for s in R)
        if not ok:
            why='incomplete' if (result or {}).get('reason')=='incomplete' else 'ledger_fallback';self.refund(mid,why);self.close(mid,pot_all,'refund');return dict(done=True,paid=0,refunded=pot_all,pot=pot_all,reason=why)
        left=set((l.get('state') or {}).get('left') or []);uid_of={s:u for s,u,_ in ins};stake={s:u for s,_,u in ins}
        pay={s:by[s]*UNIT for s,_,_ in ins};back={s:[0,[]] for s,_,_ in ins}
        for s in R:back[s]=[stake[s],['few_moves']]
        rest=returned*UNIT
        if rest:
            # nobody could take this part of the pot: it goes back to those still in the game, equally (no coin disappears)
            pool=[s for s,_,_ in ins if s not in left and s not in R] or [s for s,_,_ in ins if s not in R];each,extra=divmod(rest,len(pool)) if pool else (0,0)
            for i,s in enumerate(pool):back[s][0]+=each+(extra if i==0 else 0);back[s][1].append('unclaimed')
        now=self.clock();cut=now-86400
        if pair_cap is not None:
            net={s:pay[s]-stake[s] for s in pay if s not in R and pay[s]-stake[s]>0};loss={s:stake[s]-pay[s]-back[s][0] for s in pay if s not in R and stake[s]-pay[s]-back[s][0]>0};tl=sum(loss.values())
            for i,gain in net.items():
                if tl<=0:break
                shares={j:gain*lj//tl for j,lj in loss.items() if j!=i}
                if shares:shares[max(shares,key=lambda j:loss[j])]+=gain-sum(shares.values()) if i not in loss else 0
                for j,c in sorted(shares.items()):
                    if c<=0:continue
                    allowed=max(0,pair_cap-self.pair_net(uid_of[i],uid_of[j],cut));ex=max(0,c-allowed)
                    if ex:pay[i]-=ex;back[j][0]+=ex;back[j][1].append('pair_cap')
                    if c-ex>0:self.note(mid,i,uid_of[i],'pair:%d'%uid_of[j],c-ex,'from:%d'%uid_of[j])
        paid=0;refunded=0
        for seat,uid,units in ins:
            if pay[seat]>0:
                op,_=self.move('games_prize',ESCROW,uid,pay[seat],'games:%s:%d:prize'%(mid,seat),dict(match=mid,seat=seat,reason='prize'));self.note(mid,seat,uid,'prize',pay[seat],'prize',op);paid+=pay[seat]
            elif seat not in R:self.note(mid,seat,uid,'lost',units,'left' if seat in left else 'no_prize')
            if back[seat][0]>0:
                why='+'.join(back[seat][1]) or 'returned';op,_=self.move('games_refund',ESCROW,uid,back[seat][0],'games:%s:%d:refund'%(mid,seat),dict(match=mid,seat=seat,reason=why));self.note(mid,seat,uid,'refund',back[seat][0],why,op);refunded+=back[seat][0]
        require(paid+refunded==pot_all,'ledger_mismatch');self.close(mid,pot_all,'prize');self.flag_pairs(mid,ins,cut,now)
        return dict(done=True,paid=paid,refunded=refunded,pot=pot_all,moved=paid>0)
    def flag_pairs(self,mid,ins,cut,now):
        """review only, no punishment: two accounts that played 3 or more coin matches together within 24 h"""
        uids=sorted({u for _,u,_ in ins})
        for i,a in enumerate(uids):
            for b in uids[i+1:]:
                n=self.db.execute("SELECT COUNT(DISTINCT x.match_id) FROM wkg_stakes x JOIN wkg_stakes y ON x.match_id=y.match_id WHERE x.kind='in' AND y.kind='in' AND x.uid=? AND y.uid=? AND x.created>?",(a,b,cut)).fetchone()[0]
                if n>=3:self.db.execute('INSERT OR REPLACE INTO wkg_flags VALUES(?,?,?,?,?,?,?)',(a,b,'pair_matches',int(now//86400),n,mid,now))
    def pending(self):
        """match ids that still hold escrow without being settled (small table, so the self-heal pass never scans history)"""
        return [r[0] for r in self.db.execute('SELECT match_id FROM wkg_open').fetchall()]
