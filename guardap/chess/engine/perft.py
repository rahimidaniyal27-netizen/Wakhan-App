import chess, random, time, wchess as F
def tog(b):
    ep=chess.square_name(b.ep_square) if b.ep_square is not None else None
    return F.Pos(''.join((b.piece_at(chess.square(f,7-r)).symbol() if b.piece_at(chess.square(f,7-r)) else '.') for r in range(8) for f in range(8)),0 if b.turn else 1,b.fen().split()[2].replace('-',''),ep)
def pf(p,d):
    if d==0: return 1
    n=0
    for m in p.legal(): u=p.make(m); n+=pf(p,d-1); p.undo(u)
    return n
t=time.time()
for fen,l in {chess.STARTING_FEN:[20,400,8902],'r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1':[48,2039,97862],'8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1':[14,191,2812,43238],'r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1':[6,264,9467],'rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8':[44,1486,62379]}.items():
    p=tog(chess.Board(fen)); b0=p.board(),p.sc,p.c,p.ep,dict(p.k)
    for d,x in enumerate(l,1): r=pf(p,d); assert r==x,(fen,d,r,x)
    assert b0==(p.board(),p.sc,p.c,p.ep,p.k)
print('perft ok',round(time.time()-t,1))
# whole random games against python-chess: moves, results, repetition, 50 moves
rng=random.Random(3); why={}
for k in range(260):
    b=chess.Board(); g=F.new_game(5)
    while True:
        a=sorted(m.uci() for m in b.legal_moves); assert a==sorted(g['can']),(b.fen(),a,g['can']); assert g['check']==b.is_check()
        l=[m for m in a if b.is_capture(chess.Move.from_uci(m))]; m=rng.choice(l) if l and rng.random()<.35 else rng.choice(a)
        e=F.play(g,m); b.push_uci(m)
        assert ''.join((b.piece_at(chess.square(f,7-r)).symbol() if b.piece_at(chess.square(f,7-r)) else '.') for r in range(8) for f in range(8))==g['b']
        assert b.halfmove_clock==g['half'] and b.fullmove_number==g['n']
        p=F.pos(g); q=F.Pos(g['b'],g['t'],g['c'],g['ep']); assert p.sc==q.sc
        w='mate' if b.is_checkmate() else 'stale' if b.is_stalemate() else 'bare' if b.is_insufficient_material() else 'three' if b.is_repetition(3) else 'fifty' if b.is_fifty_moves() else None
        assert (e and e[1])==w,(b.fen(),e,w)
        if e: why[w]=why.get(w,0)+1; break
print(why,round(time.time()-t,1))
