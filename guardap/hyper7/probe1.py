import sys; sys.path.insert(0,"code")
from tune import *; from sklearn.linear_model import LogisticRegression as LR
z2=np.load("emb2.npz"); P={}
for q in (z,z2):
    for k in q.files:
        if k[0]=="b" and "s"+k[1:] in q.files and k[2:] not in DROP: P[k[2:]]=(q[k].reshape(-1,768)[0],q["s"+k[1:]].reshape(-1)[:1152])
K=sorted(P); d=np.array([k.split("/")[1] for k in K]); Xb=np.stack([P[k][0] for k in K]); Xs=np.stack([P[k][1] for k in K])
def fit(X,y,C): return LR(C=C,max_iter=3000,class_weight="balanced").fit(X,y)
def test(nm,tr_pos,te_pos,tr_neg_not,te_neg,C=5):
    tr=np.isin(d,tr_pos)|(np.array([a[0]=="n" for a in d])&~np.isin(d,tr_neg_not+te_neg)); y=np.isin(d,tr_pos)[tr]
    pb=fit(Xb[tr],y,C).predict_proba(Xb)[:,1]; ps=fit(Xs[tr],y,C).predict_proba(Xs)[:,1]
    for th in (.5,.7,.85,.95):
        r=(pb>=th)&(ps>=th); print(nm,"both>=%.2f"%th,"FOUND",{a:"%d/%d"%(r[d==a].sum(),(d==a).sum()) for a in te_pos},"WRONG",{a:"%d/%d"%(r[d==a].sum(),(d==a).sum()) for a in te_neg})
    return pb,ps
if __name__=="__main__":
    print(len(K)); N=sorted({a for a in d if a[0]=="n"})
    # each part is tested on sources that were never trained on, good and bad
    test("weapon A",["w_photo"],["w_turki","w_imnet"],[],["n_hard","n_any","n_meme","n_smoke","n_tobacco","n_turki","n_rlvs2","n_skin"])
    test("weapon B",["w_photo","w_turki"],["w_imnet"],[],["n_hard","n_any","n_meme","n_smoke","n_turki","n_rlvs2"])
    test("violence",["v_fight","v_more"],["v_god"],["n_rlvs","n_rlvs2"],["n_god","n_any","n_meme","n_sport2","n_sport","n_smoke","n_hard","n_skin","n_pet"])
    test("drugs A",["d_weed"],["d_bud","d_coke"],[],["n_tobacco","n_smoke","n_smoke2","n_med","n_food","n_any","n_hard","n_meme"])
    test("drugs B",["d_coke","d_bud"],["d_weed","d_xtc"],[],["n_tobacco","n_smoke","n_smoke2","n_med","n_food","n_any","n_hard","n_meme"])
