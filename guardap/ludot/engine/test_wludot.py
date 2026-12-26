"""the ludo table alone: the match service is a stand-in that the test moves. Whole evenings of random people (sitting, standing, starting, leaving, sleeping, kicking, matches that
run, end, lose somebody or vanish), with everything that must hold checked after every step; then fixed cases.  usage: test_wludot.py [evenings]"""
import json, random, sys, time
import wludot as T
K = T.K; N = 0
def ok(x, m=''):
    global N; N += 1
    if not x: raise AssertionError(m)
class Link:
    def __init__(s): s.m, s.n, s.fail, s.calls = {}, 0, None, []
    def table_begin(s, seats, turn, chat, wait):
        s.calls.append(('begin', len(seats)))
        if s.fail: return None, s.fail
        ok(2 <= len(seats) <= 4 and len({c for c, _, _ in seats}) == len(seats) == len({u for _, u, _ in seats}) and turn in (15, 30, 60) and wait == T.READY, seats)
        s.n += 1; mid = '%032x' % s.n; s.m[mid] = dict(status='starting', turn=None, home=[0] * 4, left=[], rank=[], win=[], why=None, seats=list(seats)); return mid, None
    def table_look(s, mid): m = s.m.get(mid); return m and {k: (list(m[k]) if isinstance(m[k], list) else m[k]) for k in ('status', 'turn', 'home', 'left', 'rank', 'win', 'why')}
    def alive(s, m): return [c for c, _, _ in m['seats'] if c not in m['left']]
    def out(s, m, c):
        if c in m['left'] or m['status'] not in ('starting', 'active'): return
        m['left'].append(c); a = s.alive(m)
        if m['turn'] == c: m['turn'] = a[0] if a else None
        if len(a) <= 1: m.update(status='finished', turn=None, rank=a + m['left'][::-1], win=a, why='opponent_left' if a else 'incomplete')
    def table_leave(s, mid, uid): s.calls.append(('leave', uid)); m = s.m[mid]; s.out(m, next(c for c, u, _ in m['seats'] if u == uid))
    def table_stop(s, mid): s.calls.append(('stop', mid)); m = s.m[mid]; m.update(status='finished', turn=None, why='incomplete', rank=[], win=[]) if m['status'] in ('starting', 'active') else None
def check(r, now, link):
    g, ph = r['g'], r['phase']; ok(ph in ('lobby', 'play', 'over') and (g is None) == (ph == 'lobby'), ph); folk = K.people(r); ok(len(folk) == len(set(folk)), 'nobody twice')
    if g:
        ok(set(g['live']) <= set(g['sat']) and set(g['out']) <= set(g['sat']) and not set(g['live']) & set(g['out']) and len(g['home']) == 4 and all(0 <= x <= 4 for x in g['home']), g)
        ok(all(r['seats'][c] is not None for c in g['sat']) if ph == 'play' else True, 'who plays keeps the place')
        if ph == 'play': m = link.m.get(g['mid']); ok(m and m['status'] in ('starting', 'active') and [c for c, _, _ in m['seats']] == g['sat'] and [u for _, u, _ in m['seats']] == [r['seats'][c]['uid'] for c in g['sat']], 'the match is the table'); ok(g['stage'] in ('ready', 'go') and (g['stage'] == 'ready') == (r['until'] is not None))
        else: ok(g['stage'] == 'end' and g['live'] == [] and g['turn'] is None and r['until'] is None and set(g['rank']) <= set(g['sat']) and set(g['win']) <= set(g['sat']), g)
    for u in folk:
        v = T.view(r, u, now); s = json.dumps(v, ensure_ascii=False); me = v['me']; can = {c['do'] for c in v['mine']['can']}; ok({'leave', 'say'} <= can)
        if ph == 'lobby': ok(v['my'] is None and v['g'] is None and ('start' in can) == (r['host'] == u and sum(p is not None for p in r['seats']) >= 2) and ('seat' in can) and ('stand' in can) == (me is not None) and ('opts' in can) == (r['host'] == u), (can, me))
        elif ph == 'play': mine = me is not None and me in g['live']; ok((v['my'] == {'mid': g['mid']}) if mine else (v['my'] is None and g['mid'] not in s), 'only who plays gets the number of the match'); ok(not can & {'seat', 'stand', 'start', 'opts', 'kick', 'host', 'again'}, can)
        else: ok(v['my'] is None and g['mid'] not in s and ('again' in can) == (r['host'] == u or me is not None) and not can & {'seat', 'stand', 'start', 'opts', 'kick', 'host'}, can)
    ok(K.person(r, r['host']) is not None or not any(p['on'] for p in K.everybody(r)) or not K.everybody(r), 'a host who is here, as long as somebody is here')
def evening(seed):
    rng = random.Random(seed); now = 1000.; link = T.LINK = Link(); r = T.new_room('ABC234', 1, 'u1', now); inside = {1}; asleep = set(); steps = 0; games = 0; vers = {}
    D = lambda who, **a: T.act(r, who, a, now, rng)
    for i in range(2, 2 + rng.randint(1, 5)):
        K.join(r, i, 'u%d' % i, now)
        if rng.random() < .75: D(i, do='seat', t=rng.randrange(4))
    if rng.random() < .6: D(1, do='seat', t=rng.choice([c for c in range(4) if r['seats'][c] is None] or [0]))
    for step in range(rng.randint(40, 160)):
        now += rng.choice((.3, .7, 1.5, 3., 9.)) if rng.random() < .9 else rng.choice((30., 100., 130.)); steps += 1; here = K.people(r)
        if not here: break
        K.touch(r, [u for u in here if u not in asleep], now); T.tick(r, now, rng); here = K.people(r); x = rng.random(); g = r['g']
        if not here: break
        u = rng.choice(here); me = K.seat_of(r, u)
        if x < .10 and len(here) < 9: n = rng.randint(1, 12); e = K.join(r, n, 'u%d' % n, now); ok(e in (None, 'kicked', 'full'), e)
        elif x < .16: asleep ^= {rng.choice(here)}
        elif x < .40 and r['phase'] == 'lobby': e = D(u, do='seat', t=rng.randrange(4)); ok(e in (None, 'target'), e)
        elif x < .45 and r['phase'] == 'lobby': e = D(u, do='stand'); ok(e in (None, 'no'), e)
        elif x < .50: e = D(u, do='opts', opts={'turn': rng.choice((15, 30, 60, 20, '30'))}); ok(e in (None, 'bad', 'host', 'phase'), e)
        elif x < .55: e = D(u, do=rng.choice(('kick', 'host')), u=rng.choice(here)); ok(e in (None, 'target', 'host', 'phase'), e)
        elif x < .78 and r['phase'] == 'lobby':
            link.fail = rng.choice((None, None, None, 'busy', 'account_unavailable')); n = sum(p is not None for p in r['seats']); e = D(r['host'] if rng.random() < .8 else u, do='start'); link.fail = None
            ok(e in (None, 'few', 'host', 'busy', 'nomatch'), e); games += e is None; ok(e is not None or (r['phase'] == 'play' and len(r['g']['sat']) >= 2)); ok(e is None or r['phase'] == 'lobby', 'a start that fails changes nothing')
        elif x < .82: e = D(u, do='leave'); ok(e is None, e); ok(K.person(r, u) is None)
        elif x < .84: e = D(u, do='again'); ok(e in (None, 'phase', 'host', 'no'), e)
        elif x < .86: e = D(u, do='say', text=rng.choice(('سلام', 'x' * 300, '', 5))); ok(e in (None, 'bad', 'empty', 'rate'), e)
        elif g and r['phase'] == 'play':      # the match moves
            m = link.m[g['mid']]; y = rng.random(); a = link.alive(m)
            if m['status'] == 'starting' and (y < .5 or now >= r['until']): m.update(status='active', turn=rng.choice(a))
            elif m['status'] == 'active' and y < .45: c = rng.choice(a); m['home'][c] = min(4, m['home'][c] + 1); m['turn'] = rng.choice(a)
            elif m['status'] == 'active' and y < .60: link.out(m, rng.choice(a))                      # removed by the service (missed turns)
            elif m['status'] == 'active' and y < .80: rng.shuffle(a); m.update(status='finished', turn=None, rank=a + m['left'][::-1], win=a[:1], why='normal')
            elif y < .84: m.update(status='cancelled')
            elif y < .87: link.m.pop(g['mid'])
            T.tick(r, now, rng)
        for q in K.people(r): n = K.version(r, q); ok(n >= vers.get(q, 0), 'a view never goes back'); vers[q] = n
        check(r, now, link)
    ok(all(m['status'] not in ('starting', 'active') or r['g'] and r['g']['mid'] == k and r['phase'] == 'play' for k, m in link.m.items()) or not K.people(r), 'no match runs without its table')
    return steps, games
def cases():
    rng = random.Random(3); link = T.LINK = Link(); D_ = lambda r, u, now, **a: T.act(r, u, a, now, rng)
    def room(n, seats, now=0.):
        r = T.new_room('ABC234', 1, 'u1', now); [K.join(r, i, 'u%d' % i, now) for i in range(2, n + 1)]
        for u, s in seats.items(): ok(D_(r, u, now, do='seat', t=s) is None)
        return r
    # the place is the colour; the order of the match is the order of the colours
    r = room(5, {1: 3, 2: 0, 3: 2}); ok(D_(r, 2, 0., do='start') == 'host' and D_(r, 1, 0., do='start') is None); g = r['g']; m = link.m[g['mid']]; ok(m['seats'] == [(0, 2, 'u2'), (2, 3, 'u3'), (3, 1, 'u1')] and g['sat'] == [0, 2, 3] and r['until'] == T.READY)
    ok(D_(r, 4, 1., do='seat', t=1) == 'phase' and D_(r, 1, 1., do='opts', opts={'turn': 15}) == 'phase' and D_(r, 1, 1., do='start') == 'phase' and D_(r, 1, 1., do='again') == 'no')
    # get ready ends when the service says that the match runs, not by the table's own clock
    K.touch(r, [1, 2, 3, 4, 5], 5.); T.tick(r, 5., rng); ok(g['stage'] == 'ready'); m.update(status='active', turn=2); T.tick(r, 5.5, rng); ok(g['stage'] == 'go' and r['until'] is None and g['turn'] == 2)
    # the service removes somebody (missed turns): the person stays at the table, without the match
    link.out(m, 2); T.tick(r, 6., rng); v = T.view(r, 3, 6.); ok(g['out'] == [2] and g['live'] == [0, 3] and v['me'] == 2 and v['my'] is None and not r['seats'][2]['gone'] and K.person(r, 3) is not None, g)
    # somebody leaves the table: the service is told once; the name stays on the colour until the next game
    n = len(link.calls); ok(D_(r, 2, 7., do='leave') is None and link.calls[n:] == [('leave', 2)] and r['phase'] == 'over' and g['win'] == [3] and g['rank'] == [3, 0, 2] and g['why'] == 'opponent_left', (link.calls[n:], g)); ok(T.public(r)['seats'][0]['left'] and K.person(r, 2) is None)
    ok(D_(r, 3, 8., do='again') is None and r['phase'] == 'lobby' and [p and p['uid'] for p in r['seats']] == [None, None, 3, 1] and r['g'] is None)
    # who only watches leaves without the service hearing of it; the host who leaves hands the table on
    ok(D_(r, 1, 9., do='start') is None); n = len(link.calls); ok(D_(r, 4, 9., do='leave') is None and link.calls[n:] == []); ok(D_(r, 1, 9., do='leave') is None and r['host'] == 3 and r['phase'] == 'over')
    # the table is closed while a match runs: the match is stopped
    r = room(2, {1: 0, 2: 1}); D_(r, 1, 0., do='start'); mid = r['g']['mid']; n = len(link.calls); T.abort(r, 1.); ok(link.calls[n:] == [('stop', mid)] and r['phase'] == 'over' and r['g']['why'] == 'cut' and link.m[mid]['status'] == 'finished'); T.abort(r, 2.); ok(r['phase'] == 'over'); r = room(1, {}); T.abort(r, 0.); ok(r['phase'] == 'lobby')
    # a match that is gone, or cancelled: the table does not hang
    for how in ('gone', 'cancelled'):
        r = room(2, {1: 0, 2: 1}); D_(r, 1, 0., do='start'); mid = r['g']['mid']; link.m.pop(mid) if how == 'gone' else link.m[mid].update(status='cancelled'); K.touch(r, [1, 2], 1.); T.tick(r, 1., rng); ok(r['phase'] == 'over' and r['g']['why'] == 'cut' and r['g']['rank'] == [], how)
    # one alone, a service that is busy, somebody who went to sleep before the start
    r = room(3, {1: 0}); ok(D_(r, 1, 0., do='start') == 'few'); D_(r, 2, 0., do='seat', t=1); link.fail = 'busy'; ok(D_(r, 1, 0., do='start') == 'busy' and r['phase'] == 'lobby'); link.fail = 'x'; ok(D_(r, 1, 0., do='start') == 'nomatch'); link.fail = None
    K.touch(r, [1, 3], 100.); ok(D_(r, 1, 100., do='start') == 'few' and r['seats'][1] is None, 'who is gone for 90 s does not get into a match')
    # kicked from a place: cannot come back at once
    r = room(3, {1: 0, 2: 1}); ok(D_(r, 1, 0., do='kick', t=1) is None and K.person(r, 2) is None and K.join(r, 2, 'u2', 1.) == 'kicked' and K.join(r, 2, 'u2', 1. + K.BAN) is None)
if __name__ == '__main__':
    t = time.time(); k = int(sys.argv[1]) if len(sys.argv) > 1 else 400; a = [evening(i) for i in range(k)]; print('evenings', k, 'steps', sum(x for x, _ in a), 'games', sum(y for _, y in a)); cases(); print('ok', N, 'checks', round(time.time() - t), 's')
