"""Shared rules primitives. No wallet mutations or client supplied randomness."""
import copy, math

AFK_LIMIT=3  # consecutive missed turns (connected player) before removal
TURN_CHOICES=(15,30,60,0)  # seconds; 0 = no limit
STAKE_KINDS=('friendly','coins','chips')
STAKE_MAX=1000000

class GameError(Exception):
    def __init__(self, code, status=400, info=None):
        super().__init__(code)
        self.code, self.status, self.info = code, status, info or {}

def require(test, code='invalid_action'):
    if not test:
        raise GameError(code)

def integer(value, low, high):
    require(type(value) is int and low <= value <= high, 'bad_input')
    return value

def finish(state, winners=(), reason='normal', draw=False, **details):
    if state.get('result') is None:
        state['result'] = dict(winners=list(winners), reason=reason, draw=bool(draw), details=details)
    return state['result']

def next_active(state, seat, steps=1, direction=1):
    active=state['active'];n=len(state['players'])
    require(bool(active), 'no_players')
    for _ in range(steps):
        for _ in range(n):
            seat=(seat+direction)%n
            if seat in active:break
    return seat

def timeout(state, seat):
    if not state.get('connected',[True]*len(state['players']))[seat]:
        state['timeouts'][seat]=0
        return False
    state['timeouts'][seat]+=1
    return state['timeouts'][seat]>=AFK_LIMIT

def base(players):
    return dict(players=list(players),active=list(range(len(players))),timeouts=[0]*len(players),connected=[True]*len(players),result=None)

def public(state, exclude=()):
    return copy.deepcopy({k:v for k,v in state.items() if k not in {'players','connected','timeouts',*exclude}})

def clean_settings(data, game, current=None):
    """Validate lobby settings. turn_seconds and the stake fields are Ludo only (other games: bad_setting). turn_seconds 0 = no limit."""
    out=dict(current or {})
    if game=='ludo':out.setdefault('stake_kind','friendly');out.setdefault('stake_amount',0);out.setdefault('turn_seconds',30)
    if 'turn_seconds' in data:
        require(game=='ludo','bad_setting');require(type(data['turn_seconds']) is int and data['turn_seconds'] in TURN_CHOICES,'bad_turn_seconds');out['turn_seconds']=data['turn_seconds']
    if 'stake_kind' in data or 'stake_amount' in data:
        require(game=='ludo','bad_setting')
        kind=data.get('stake_kind',out['stake_kind']);amount=data.get('stake_amount',out['stake_amount'])
        require(isinstance(kind,str) and kind in STAKE_KINDS,'bad_stake_kind');require(kind!='chips','chips_unavailable');require(type(amount) is int and 0<=amount<=STAKE_MAX,'bad_stake_amount')
        require((amount==0)==(kind=='friendly'),'bad_stake_amount');out['stake_kind']=kind;out['stake_amount']=amount
    return out
