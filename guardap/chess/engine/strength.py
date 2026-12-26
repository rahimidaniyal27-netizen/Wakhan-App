import random, time, wchess as F, multiprocessing as mp
def one(a):
    x,y,seed=a; rng=random.Random(seed); g=F.new_game(5); mx=[0,0]; col=seed%2
    for i in range(240):
        s=g['t']; lv=(x,y)[s!=col] ; t=time.perf_counter()
        m=rng.choice(g['can']) if lv==0 else F.robot_move(g,lv,rng); mx[s!=col]=max(mx[s!=col],time.perf_counter()-t)
        e=F.play(g,m)
        if e: return (x,y),('draw' if e[0]=='draw' else 'A' if e[0]==col else 'B'),e[1],mx,i
    return (x,y),'long','',mx,i
jobs=[(1,0,i) for i in range(12)]+[(2,1,i) for i in range(16)]+[(3,2,i) for i in range(16)]
with mp.Pool(2) as p: r=p.map(one,jobs,chunksize=1)
for k in ((1,0),(2,1),(3,2)):
    q=[x for x in r if x[0]==k]; print(k,{w:sum(x[1]==w for x in q) for w in ('A','B','draw','long')},[x[2] for x in q if x[1]=='draw'],'max s %.3f %.3f'%(max(x[3][0] for x in q),max(x[3][1] for x in q)),'plies',sum(x[4] for x in q)//len(q))
