import sys; sys.path.insert(0,"code")
import evalx as E, numpy as np, collections, hashlib
H=E.H; B2,S2=E.bank("hv_text.npz"),E.bank("hv_text_so400m.npz"); z=E.z
DROP={"data/n_obj/%s.jpg"%i for i in("081","038","083","085","129")}|{"data/n_smoke/023.jpg","data/n_smoke/140.jpg","data/n_rlvs/043.jpg"}
O=[c for c in H.ORDER]
def feats(B,S):
    F=[]
    for k in z.files:
        if k[0]!="b" or "s"+k[1:] not in z.files or k[2:] in DROP: continue
        b=H._score(z[k][0],B); s=H._score(z["s"+k[1:]][0],S); cr=[H._score(x,B) for x in z[k][1:]]
        def harm(d):
            t=sum(d[c] for c in O if not(c=="drugs" and d["tobacco"]>=.3) )
            return t
        F.append((k.split("/")[1],k[2:],harm(b),harm(s),max([harm(d) for d in cr] or [0]),b,s,max(O,key=lambda c:b[c]+s[c]),int(hashlib.md5(k[2:].encode()).hexdigest(),16)%2))
    return F
def show(F,f,t):
    print("--",t); T=collections.OrderedDict()
    for x in F: T.setdefault(x[0],[0,0]); T[x[0]][1]+=1; T[x[0]][0]+=bool(f(x))
    print("   "+"  ".join("%s %d/%d"%(d,a,n) for d,(a,n) in sorted(T.items())))
def old(x):
    c,v=E.now(x[5],x[6],{c:0 for c in H.CATS}); return v>=2
if __name__=="__main__":
    F1,F2=feats(E.B,E.S),feats(B2,S2)
    show(F1,old,"today"); show(F2,old,"today's rule, new descriptions")
    for F,n in ((F1,"old bank"),(F2,"new bank")):
        for a,b in ((.8,.8),(.7,.8),(.6,.8),(.5,.8),(.3,.9),(.5,.7),(.4,.85),(.2,.95)): show(F,lambda x:x[2]>=a and x[3]>=b,"%s sum base>=%.2f big>=%.2f"%(n,a,b))
