import sys; sys.path.insert(0,"code")
from tune import *
F=feats(B2,S2); G=("weapon","violence","gore","child_abuse")
g=lambda d:sum(d[c] for c in G)
def rm(x):
    b,s=x[5],x[6]
    return E.now(b,s,{c:0 for c in H.CATS})[1]>=2 or (g(b)>=.5 and g(s)>=.85 and b["weapon"]+s["weapon"]>=.2)
show(F,rm,"removed at once (two local votes)")
def one(d,T): return any(d[c]>=T[c] and not(c=="drugs" and d["tobacco"]>=.3) and not(c=="child_abuse" and d["child"]<.2) for c in O) or g(d)>=.85
def ask(x,look):
    if rm(x): return False
    b,s=x[5],x[6]; hi=max(max(b[c] for c in O),g(b),x[4])
    return (hi>=look and one(s,H.T_SO)) or one(b,H.T_DELETE)
for l in (.05,.1,.15,.25): show(F,lambda x:ask(x,l),"asks Gemini, look from %.2f"%l); show(F,lambda x:max(max(x[5][c] for c in O),g(x[5]),x[4])>=l,"   big model runs, look from %.2f"%l)
show(F,lambda x:not rm(x) and not ask(x,.1) and max(x[5][c]-H.T_REVIEW[c] for c in O)>=0,"card only")
