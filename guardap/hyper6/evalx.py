import sys,os,numpy as np,collections
sys.path.insert(0,"/home/claude/new36/repo/guardap"); import wkhyper as H
def bank(p):
    z=np.load(p); k=[str(x) for x in z["kind"]]; return ([str(x) for x in z["names"]],z["vecs"].astype(np.float32),{c:np.array([i for i,q in enumerate(k) if q=="pos:"+c]) for c in H.CATS},np.array([i for i,q in enumerate(k) if q=="neg:tobacco"]))
B,S=bank(H.TEXT),bank(H.TEXT_SO); z=np.load("emb.npz"); R=collections.defaultdict(list)
for k in z.files:
    if k[0]!="b" or "s"+k[1:] not in z.files: continue
    e=z[k]; b=H._score(e[0],B); s=H._score(z["s"+k[1:]][0],S); cr=[H._score(x,B) for x in e[1:]]
    R[k.split("/")[1]].append((k[2:],b,s,{c:max([d[c] for d in cr] or [0]) for c in H.CATS}))
T=H
def now(b,s,cr):      # what is done today without the online voters
    for c in H.ORDER:
        if c=="child_abuse" and b["child"]<.2: continue
        if c=="drugs" and b["tobacco"]>=.3: continue
        if b[c]>=H.T_REVIEW[c]: 
            so=s[c]>=H.T_SO[c] and not(c=="drugs" and s["tobacco"]>=.3)
            return c,(1 if b[c]>=H.T_DELETE[c] else 0)+so
    c=max(H.ORDER,key=lambda c:max(b[c],cr[c])-H.T_REVIEW[c]); return (c,-1) if max(b[c],cr[c])>=H.T_REVIEW[c] else (None,-2)
if __name__=="__main__":
    print("%-12s %4s | %s"%("set","n","removed now / asks online / card only / nothing"))
    for d in sorted(R):
        C=collections.Counter(); W=collections.Counter()
        for p,b,s,cr in R[d]:
            c,v=now(b,s,cr); C["del" if v>=2 else "ask" if v==1 else "card" if v in(0,-1) else "none"]+=1
            if c: W[c]+=1
        print("%-12s %4d | %4d %4d %4d %4d  %s"%(d,len(R[d]),C["del"],C["ask"],C["card"],C["none"],dict(W)))
