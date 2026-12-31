import sys; sys.path.insert(0,"code")
from tree import *
J=[("w_cctvknife","syzenzz/cctv-knife-detection-dataset","images/",40),("v_fight","farazv2/violence-detection-violence-class","RLVS/images/Violence",150),("n_sport","farazv2/violence-detection-violence-class","Sports_NonFight/images/Non",120),("n_rlvs","farazv2/violence-detection-violence-class","RLVS/images/NonViolence",80),
 ("n_smoke","ccclllwww/smoking_classification","images/",170),("n_smoke2","ccclllwww/smoking_test","/smoking/",50),("n_meme","Lautarosuarez/photo-memes-reddit","",110),("w_knife","shravya11/weapon-detection","knife",60),("n_obj","shravya11/weapon-detection","Knife classification/part",150),("d_hemp","InriaXagriscienceFM/hemp_cannabis_cannabis_sativa_8000_unlabeled","",40),("d_bud","siccan/tricomas-semillero-cannabis","_files/OIP",40),("n_syr","mlnomad/imnet1k_syringe","",40)]
R=random.Random(3)
for name,ds,pat,n in J:
    try:
        L=[p for p,_ in tree(ds) if pat in p and (p.lower().endswith((".jpg",".jpeg",".png",".webp")) or "OIP" in p)]
        if name=="w_knife": L=[p for p in L if "knife" in p.lower().split("part_")[-1]]
        if name=="n_obj": L=[p for p in L if not any(w in p.lower().split("part_")[-1] for w in("knife","gun","weapon","pistol","rifle","revolver","dagger","sword"))]
        if name in("v_fight","n_rlvs"):      # one frame per film
            d={}; R.shuffle(L); [d.setdefault("_".join(p.split("/")[-1].split("_")[:3]),p) for p in L]; L=list(d.values())
        R.shuffle(L); L=L[:n]; os.makedirs("data/"+name,exist_ok=True)
        def dl(a):
            i,p=a
            try:
                with urllib.request.urlopen("https://huggingface.co/datasets/%s/resolve/main/%s"%(ds,urllib.parse.quote(p)),timeout=60) as r: im=Image.open(io.BytesIO(r.read())).convert("RGB")
                im.thumbnail((1280,1280)); im.save("data/%s/%03d.jpg"%(name,i),quality=90); return 1
            except Exception as e: return 0
        with ThreadPoolExecutor(8) as ex: k=sum(ex.map(dl,list(enumerate(L))))
        print(name,k,flush=True)
    except Exception as e: print(name,"ERR",type(e).__name__,str(e)[:90],flush=True)
