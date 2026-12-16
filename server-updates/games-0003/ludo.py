import hashlib
from .common import base,require,integer,finish,public,timeout,next_active
VERSION='ludo-wakhan-blood-1'
AUTO_DELAY=3          # seconds the server waits before playing for a disconnected player
OFFLINE_AFK_TURNS=10  # consecutive auto-played turns of a player who never came back

# --- blood system (pack 3). All rules below apply only to matches created by this version (state['blood'] True); older running matches keep the classic rules.
EXEC_HIT=6          # the 6th hit on one pawn is an execution: no reassembly, a grave
EXEC_KILLS=3        # an execution counts as 3 kills in the kill share
REVENGE_X=2         # a revenge kill counts x2
BLOOD_PRICE=8       # coins moved from the victim's payout to the hunter at settle (coin matches only, inside the pot)
GRAVE=-3            # token value of an executed pawn (-1 yard, -2 left the match, 56 home)
ROT_AT=(3,6,10)     # board rot stage 1/2/3 at this many captures in the match
STALL_ROUNDS=5      # blood gate safety: this many full rounds with nobody able to move opens every gate
STARTS=(0,13,26,39);SAFE={0,8,13,21,26,34,39,47}
# Canonical clockwise physical path; renderer consumes this same model.
PATH=[(6,1),(6,2),(6,3),(6,4),(6,5),(5,6),(4,6),(3,6),(2,6),(1,6),(0,6),(0,7),(0,8),(1,8),(2,8),(3,8),(4,8),(5,8),(6,9),(6,10),(6,11),(6,12),(6,13),(6,14),(7,14),(8,14),(8,13),(8,12),(8,11),(8,10),(8,9),(9,8),(10,8),(11,8),(12,8),(13,8),(14,8),(14,7),(14,6),(13,6),(12,6),(11,6),(10,6),(9,6),(8,5),(8,4),(8,3),(8,2),(8,1),(8,0),(7,0),(6,0)]
FINALS=[[(7,i) for i in range(1,7)],[(i,7) for i in range(1,7)],[(7,i) for i in range(13,7,-1)],[(i,7) for i in range(13,7,-1)]]

def create(players,rng,now,options=None):
    require(2<=len(players)<=4,'capacity');o=options or {};s=base(players);colors=[0,2] if len(players)==2 else list(range(len(players)));seed=o.get('seed');require(seed is None or isinstance(seed,str) and 16<=len(seed)<=64,'bad_seed')
    ts=o.get('turn_seconds',30);require(type(ts) is int and ts in (15,30,60,0),'bad_turn_seconds');idle=o.get('idle_cap',600);require(type(idle) is int and 60<=idle<=86400,'bad_idle_cap');kind=o.get('stake_kind','friendly');amount=o.get('stake_amount',0);require(kind in ('friendly','coins','chips') and type(amount) is int and amount>=0,'bad_stake_amount')
    s.update(colors=colors,tokens=[[-1]*4 for _ in players],turn=rng.randrange(len(players)),phase='roll',die=None,roll_id=0,sixes=0,deadline=None,phase_at=now,last_move=None,turn_timed=False,auto_offline=False,auto_streak=[0]*len(players),finished=[],left=[],kills=[0]*len(players),blood=True,**blood_fields(len(players)),turn_seconds=ts,idle_cap=idle,stake_kind=kind,stake_amount=amount,seed=seed,seed_commit=hashlib.sha256(seed.encode()).hexdigest() if seed else None);arm(s,now);return s

def blood_fields(n):
    return dict(hits=[[0]*4 for _ in range(n)],scars=[[0]*4 for _ in range(n)],pawn_kills=[[0]*4 for _ in range(n)],caps=[0]*n,cell_hits=[0]*52,gate=[False]*n,gate_forced=[False]*n,debts=[[0]*n for _ in range(n)],stamps=[0]*n,graves=[],out=[],stall=0,saved=[0]*n)

def stage(s,seat,i):
    # damage stage 0..5 of a pawn = its current hit count (a capture heals it, see move) (the 6th hit is the execution, so a living pawn never has more than 5)
    return min(s['hits'][seat][i],5) if s.get('blood') else 0

def gate_open(s,seat):
    return not s.get('blood') or bool(s['gate'][seat]) or bool(s['gate_forced'][seat])

def rot_stage(s):
    n=sum(s.get('caps') or [0]);return sum(1 for t in ROT_AT if n>=t)

def steps(s,seat,i,die):
    # distance this pawn really moves with this roll: stage 2+ limps (max 5), stage 5 moves half (rounded up). Entering the board is not affected.
    if not s.get('blood') or s['tokens'][seat][i]<0:return die
    st=stage(s,seat,i)
    return (die+1)//2 if st>=5 else min(die,5) if st>=2 else die

def upgrade(s,now=0):
    # matches that were running before this version have none of the new keys
    n=len(s['players']);s.setdefault('phase_at',s.get('deadline') or now);s.setdefault('idle_cap',600);s.setdefault('idle_at',s['phase_at']+s['idle_cap']);s.setdefault('auto_offline',False);s.setdefault('auto_streak',[0]*n);s.setdefault('finished',[]);s.setdefault('left',[i for i in range(n) if i not in s['active']]);s.setdefault('kills',[0]*n);s.setdefault('turn_seconds',30);s.setdefault('stake_kind','friendly');s.setdefault('stake_amount',0);s.setdefault('seed',None);s.setdefault('seed_commit',None)
    if 'blood' not in s:
        s['blood']=False      # a match that was already running keeps the classic rules to the end
        for k,v in blood_fields(n).items():s.setdefault(k,v)
    return s

def arm(s,now):
    s['phase_at']=now;s['deadline']=None if s['turn_seconds']==0 else now+s['turn_seconds'];s['idle_at']=now+s['idle_cap']   # idle_at: hard cap for a connected idle player when the turn time is unlimited

def die_for(s,rng):
    # Server side only. With a per-match seed the die is a pure function of (seed, roll_id); the seed is revealed in the result for audit.
    if s.get('seed'):return 1+int(hashlib.sha256((s['seed']+':'+str(s['roll_id']+1)).encode()).hexdigest()[:16],16)%6
    return rng.randrange(1,7)

def danger(s,seat,pos,token=None):
    # True when an opponent pawn stands 1..6 cells behind this pawn on a non-safe track cell (a stage 3+ pawn is not protected by a star; stage 4+ opponents cannot capture).
    if pos<0 or pos>50:return False
    cell=(STARTS[s['colors'][seat]]+pos)%52
    weak=token is not None and stage(s,seat,token)>=3
    if cell in SAFE and not weak:return False
    for o in s['active']:
        if o==seat:continue
        for j,q in enumerate(s['tokens'][o]):
            if 0<=q<=50 and 1<=(cell-(STARTS[s['colors'][o]]+q))%52<=6 and stage(s,o,j)<4:return True
    return False

def auto_pick(s,seat):
    # Simple safe policy shared by the offline auto-play and the turn timeout: leave danger if possible, else the furthest pawn.
    ok=legal(s,seat);tokens=s['tokens'][seat];die=s['die']
    def dest(i):return 0 if tokens[i]<0 else tokens[i]+steps(s,seat,i,die)
    out=[i for i in ok if danger(s,seat,tokens[i],i) and not danger(s,seat,dest(i),i)]
    pool=out or ok
    return max(pool,key=lambda i:(tokens[i],-i))

def progress(s,i):return sum(max(p,0) for p in s['tokens'][i])

def ranking(s):
    fin=list(s['finished']);alive=sorted([i for i in range(len(s['players'])) if i not in fin and i not in s['left']],key=lambda i:(i not in s['active'],-progress(s,i),i));gone=[i for i in reversed(s['left']) if i not in fin]
    return fin+alive+gone

def prize(s,ranks,pot=None):
    # Computed only. 70% kills, 20% 1st, 10% 2nd. No coin moves here. Leavers get nothing; their stake stays in the pot.
    kind,amount=s['stake_kind'],s['stake_amount'];n=len(s['players']);pot=(amount*n if kind!='friendly' else 0) if pot is None else pot
    pay=[0]*n;pool=dict(kills=pot*70//100,first=pot*20//100,second=pot*10//100);eligible=[i for i in range(n) if i not in s['left'] and s['kills'][i]>0];total=sum(s['kills'][i] for i in eligible)
    first=ranks[0] if ranks else None;second=ranks[1] if len(ranks)>1 and ranks[1] not in s['left'] else None
    if first is not None and first in s['left']:first=None
    if total:
        for i in eligible:pay[i]+=pool['kills']*s['kills'][i]//total
    else:pool['first']+=pool['kills']*2//3;pool['second']+=pool['kills']-pool['kills']*2//3;pool['kills']=0   # nobody captured: kill share follows the 20:10 split
    if first is not None:pay[first]+=pool['first']
    if second is not None:pay[second]+=pool['second']
    rest=pot-sum(pay)
    if rest:
        who=first if first is not None else second if second is not None else (eligible[0] if eligible else None)
        if who is not None:pay[who]+=rest
    price=blood_price(s,pay,kind)
    return dict(kind=kind,stake=amount,pot=pot,pool=pool,by_seat=pay,paid=sum(pay),returned=pot-sum(pay),moved=False,blood=price,blood_price=BLOOD_PRICE if kind=='coins' else 0)

def blood_price(s,pay,kind):
    # «blood price»: for every execution, up to BLOOD_PRICE coins move from the victim's computed payout to the hunter's. Coin matches only, inside the pot:
    # it only shifts coins between two payouts of the same pot (the sum never changes, nothing is minted), never takes more than the victim was going to receive,
    # and never involves a seat that left / was refunded for too few moves (those are outside the pot). Friendly matches: nothing moves.
    out=[]
    if kind!='coins' or not s.get('blood'):return out
    gone=set(s.get('left') or [])
    for g in s.get('graves') or []:
        h,v=g['hunter'],g['seat']
        if h==v or h in gone or v in gone:continue
        x=min(BLOOD_PRICE,pay[v])
        if x>0:pay[v]-=x;pay[h]+=x
        out.append(dict(grave=g['n'],hunter=h,victim=v,coins=x))
    return out

def conclude(s,reason,winners=None):
    ranks=ranking(s);w=ranks[:1] if winners is None else winners
    return finish(s,w,reason=reason,tokens=s['tokens'],ranks=ranks,kills=list(s['kills']),caps=list(s.get('caps') or []),graves=len(s.get('graves') or []),prize=prize(s,ranks),seed=s.get('seed'))

def settle(s):
    # Match ends when 2nd place is decided (or nobody is left to play for it).
    fin,act=s['finished'],s['active']
    if len(fin)>=2 or fin and len(act)<=1:conclude(s,'normal');return True
    if not fin and len(act)==1:conclude(s,'opponent_left',list(act));return True
    if not fin and not act:finish(s,reason='incomplete',tokens=s['tokens'],ranks=ranking(s),seed=s.get('seed'));return True
    return False

def abandon(s):
    # Every player who could still play is gone for good: keep what was decided, award nothing else.
    if s['result']:return
    if s['finished']:conclude(s,'abandoned')
    else:finish(s,reason='incomplete',tokens=s['tokens'],ranks=ranking(s),seed=s.get('seed'))

def location(s,seat,step):
    if step<0:return None
    color=s['colors'][seat]
    return ('track',(STARTS[color]+step)%52) if step<=50 else ('home',color,step)

def legal(s,seat,die=None):
    die=s['die'] if die is None else die;out=[]
    for i,pos in enumerate(s['tokens'][seat]):
        if pos<=-2:continue        # left the match or executed (grave)
        dest=0 if pos<0 and die==6 else pos+steps(s,seat,i,die) if pos>=0 else -1
        if dest<0 or pos==56 or dest>56:continue
        if s.get('blood') and 0<=pos<=50 and dest>50 and not gate_open(s,seat):continue      # blood gate: the home column stays shut until the player's first kill
        loc=location(s,seat,dest)
        if loc[0]=='track' and loc[1] not in SAFE:
            if any(j!=i and location(s,seat,p)==loc for j,p in enumerate(s['tokens'][seat]) if p>=0):continue
        out.append(i)
    return out

def next_roll(s,now,extra=False):
    seat=s['turn']
    if s['turn_timed']:
        if s['auto_offline']:
            # Offline streak: EVERY auto-played step counts, a turn that passes and also an auto-played extra roll (6, capture, home),
            # so OFFLINE_AFK_TURNS is the honest number of server plays for a player who never came back.
            s['auto_streak'][seat]+=1;s['timeouts'][seat]=0
            if s['auto_streak'][seat]>=OFFLINE_AFK_TURNS and not s['connected'][seat]:leave(s,seat,now,None);return
        elif not extra and timeout(s,seat):leave(s,seat,now,None);return     # connected player who missed the turn (also the idle cap with unlimited time)
    if not extra:
        s['turn']=next_active(s,seat);s['sixes']=0;s['turn_timed']=False;s['auto_offline']=False
    s.update(phase='roll',die=None);arm(s,now)

def strike(s,seat,token,other,i,cell,now):
    # one capture under the blood rules. Returns the event for the client. The 6th hit on a pawn is an execution (no reassembly, grave, victim's gate locks again).
    s['hits'][other][i]+=1;h=s['hits'][other][i];ex=h>=EXEC_HIT;s['tokens'][other][i]=GRAVE if ex else -1
    rev=s['debts'][seat][other]>0
    if rev:s['debts'][seat][other]-=1;s['stamps'][other]+=1         # silent bookkeeping; only the stamp is public
    s['debts'][other][seat]+=1
    pts=(EXEC_KILLS if ex else 1)*(REVENGE_X if rev else 1)
    s['kills'][seat]+=pts;s['caps'][seat]+=1;s['pawn_kills'][seat][token]+=1;s['cell_hits'][cell]+=1
    e=dict(victim=other,token=i,hit=h,stage=min(h,5),execution=ex,revenge=rev,cell=cell,star=cell in SAFE,points=pts)
    if ex:
        s['gate'][other]=False;s['gate_forced'][other]=False      # a grave relocks the gate, also when the safety valve had opened it
        g=dict(n=len(s['graves']),seat=other,token=i,hunter=seat,hunter_token=token,cell=cell,star=cell in SAFE,revenge=rev,roll_id=s['roll_id'],t=now,lost=sum(1 for x in s['hits'][other] if x>0),hits_total=sum(s['hits'][other]),players=len(s['players']),stake_kind=s['stake_kind'],stake_amount=s['stake_amount'],captures=s['caps'][seat])
        s['graves'].append(g);e['grave']=g['n']
    return e

def move(s,seat,token,now):
    require(token in legal(s,seat),'illegal_token');blood=s.get('blood');old=s['tokens'][seat][token];dest=0 if old<0 else old+steps(s,seat,token,s['die']);s['tokens'][seat][token]=dest;loc=location(s,seat,dest);taken=[];events=[]
    if loc[0]=='track' and (not blood or stage(s,seat,token)<4):         # a stage 4+ pawn cannot capture
        for other in s['active']:
            if other==seat:continue
            for i,pos in enumerate(s['tokens'][other]):
                if location(s,other,pos)!=loc:continue
                if loc[1] in SAFE and not (blood and stage(s,other,i)>=3):continue      # stars protect, except stage 3+ pawns
                taken.append([other,i])
                if blood:events.append(strike(s,seat,token,other,i,loc[1],now))
                else:s['tokens'][other][i]=-1;s['kills'][seat]+=1
    if blood and taken and s['hits'][seat][token]>0:
        # «خون در برابر خون»: a wounded pawn that captures heals 1 hit (2 on a revenge capture), never below 0. Stage and execution distance follow the new hits value; scars count the healed stages for good.
        h0=s['hits'][seat][token];by=min(h0,REVENGE_X if any(e['revenge'] for e in events) else 1);fs=stage(s,seat,token);s['hits'][seat][token]=h0-by;s['scars'][seat][token]+=by
        events[0]['healed']=dict(seat=seat,token=token,by=by,from_stage=fs,to_stage=stage(s,seat,token))
    opened=bool(blood and taken and not s['gate'][seat])
    if blood and taken:s['gate'][seat]=True
    home=dest==56;saved=bool(home and blood and stage(s,seat,token)>=3)
    if saved:s['saved'][seat]+=1
    s['last_move']=dict(seat=seat,token=token,start=old,end=dest,captured=taken,roll_id=s['roll_id'],die=s['die'],extra=bool(taken) or home or s['die']==6)
    if blood:s['last_move'].update(moved=dest-old if old>=0 else 0,blood=events,execution=any(e['execution'] for e in events),revenge=any(e['revenge'] for e in events),gate_opened=opened,gate_locked=[e['victim'] for e in events if e['execution']],saved=saved);s['stall']=0
    gone=[]
    for v in sorted({x for x,_ in taken}):
        if v in s['active'] and all(p in (56,GRAVE) for p in s['tokens'][v]):s['active'].remove(v);s['out'].append(v);gone.append(v)      # every pawn is home or in a grave: this player is out of the game
    if gone:s['last_move']['out']=gone
    if all(p in (56,GRAVE) for p in s['tokens'][seat]):      # the mover is done too: every pawn home (finished), or home / grave (finished when at least one is home)
        (s['finished'] if any(p==56 for p in s['tokens'][seat]) else s['out']).append(seat);s['active'].remove(seat)
        if settle(s):return
        s.update(turn=next_active(s,seat),phase='roll',die=None,sixes=0,turn_timed=False,auto_offline=False);arm(s,now);return
    if gone and settle(s):return
    next_roll(s,now,extra=s['die']==6 or bool(taken) or home)   # extra roll: a 6, a capture, or reaching home (a stage 3+ pawn saved home included)

def stalled(s):
    # blood gate safety valve: if everybody on the board has been unable to move for STALL_ROUNDS rounds (all stuck in front of closed gates) every gate opens, so a match can never freeze
    if not s.get('blood'):return
    s['stall']+=1
    if s['stall']>=STALL_ROUNDS*len(s['active']) and not any(p==-1 for q in s['active'] for p in s['tokens'][q]):
        for q in s['active']:
            if not s['gate'][q]:s['gate_forced'][q]=True

def roll(s,now,rng):
    require(s['phase']=='roll','already_rolled');die=die_for(s,rng);s['die']=die;s['roll_id']+=1;s['sixes']=s['sixes']+1 if die==6 else 0
    if s['sixes']==3:s['last_move']=dict(seat=s['turn'],roll_id=s['roll_id'],die=6,reason='third_six');next_roll(s,now);return
    s['phase']='move'
    if not legal(s,s['turn']):s['last_move']=dict(seat=s['turn'],roll_id=s['roll_id'],die=die,reason='no_move');stalled(s);next_roll(s,now,extra=die==6)

def apply(s,seat,a,now,rng):
    upgrade(s,now)
    require(not s['result'],'finished');require(seat==s['turn'] and seat in s['active'],'not_your_turn')
    if a.get('type')=='roll':require(s['phase']=='roll','already_rolled');roll(s,now,rng)
    elif a.get('type')=='move':require(s['phase']=='move','roll_first');move(s,seat,integer(a.get('token'),0,3),now)
    else:require(False,'invalid_action')
    s['timeouts'][seat]=0;s['auto_streak'][seat]=0;s['turn_timed']=False;s['auto_offline']=False

def leave(s,seat,now,rng):
    upgrade(s,now)
    if s['result'] or seat not in s['active']:return
    s['active'].remove(seat);s['tokens'][seat]=[-2]*4;s['left'].append(seat)
    if settle(s):return
    if seat==s['turn']:s['turn']=next_active(s,seat);s.update(phase='roll',die=None,sixes=0,turn_timed=False,auto_offline=False);arm(s,now)

def tick(s,now,rng):
    upgrade(s,now)
    if s['result']:return False
    for i,c in enumerate(s['connected']):
        if c:s['auto_streak'][i]=0      # came back: the offline streak is forgotten
    seat=s['turn'];off=not s['connected'][seat]
    if not any(s['connected'][i] for i in s['active']):return False      # nobody is here: freeze, the service ends the match after 45 s
    due=s['deadline'] if s['deadline'] is not None else s['idle_at']      # unlimited turn time still has the hard idle cap
    if off:due=min(due,s['phase_at']+AUTO_DELAY)
    if now<due:return False
    s['turn_timed']=True;s['auto_offline']=off
    if s['phase']=='roll':roll(s,now,rng)
    if not s['result'] and s['turn']==seat and s['phase']=='move':move(s,seat,auto_pick(s,seat),now)
    return True

def view(s,seat,now):
    upgrade(s,now)
    v=public(s,('seed','auto_offline','auto_streak','debts','stall'));v['misses']=list(s['timeouts']);v['offline']=[i for i,c in enumerate(s['connected']) if not c and i in s['active']];mine=seat==s['turn'] and s['phase']=='move' and not s['result'];v['legal']=legal(s,seat) if mine else []
    n=len(s['players']);v['stage']=[[stage(s,q,i) for i in range(4)] for q in range(n)];v['gate_open']=[gate_open(s,q) for q in range(n)];v['rot']=rot_stage(s) if s.get('blood') else 0;v['rot_kills']=sum(s['caps'])
    v['reach']={str(i):(0 if s['tokens'][seat][i]<0 else s['tokens'][seat][i]+steps(s,seat,i,s['die'])) for i in v['legal']}    # where each legal pawn would land (stage 2 / 5 change the distance)
    return v
