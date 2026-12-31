import sys; sys.path.insert(0,"code")
import tree as T, random, os, io, re, urllib.request, urllib.parse, subprocess, pyarrow.parquet as pq
from tree import tree
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
R=random.Random(11); HF="https://huggingface.co/datasets/"
def raw(ds,p):
    with urllib.request.urlopen(HF+"%s/resolve/main/%s"%(ds,urllib.parse.quote(p)),timeout=90) as r: return r.read()
def save(b,f):
    im=Image.open(io.BytesIO(b)).convert("RGB"); im.thumbnail((1280,1280)); im.save(f,quality=90)
def many(name,ds,L,n):
    R.shuffle(L); L=L[:n]; os.makedirs("data2/"+name,exist_ok=True)
    def f(a):
        try: save(raw(ds,a[1]),"data2/%s/%03d.jpg"%(name,a[0])); return 1
        except Exception: return 0
    with ThreadPoolExecutor(8) as ex: print(name,sum(ex.map(f,enumerate(L))),flush=True)
def imnet(name,classes,n):
    os.makedirs("data2/"+name,exist_ok=True)
    def f(c):
        k=0
        try:
            t=pq.read_table(io.BytesIO(raw("mlnomad/imnet1k_"+c,"data/validation-00000-of-00001.parquet"))); col=next(x for x in t.column_names if "image" in x.lower() or "jpg" in x.lower())
            I=t[col].to_pylist(); random.Random(4).shuffle(I)
            for i,x in enumerate(I[:n]): save(x["bytes"],"data2/%s/%s-%02d.jpg"%(name,c[:24],i)); k+=1
        except Exception as e: print(" ",c,type(e).__name__,str(e)[:60])
        return k
    with ThreadPoolExecutor(6) as ex: print(name,sum(ex.map(f,classes)),flush=True)
D="luisf1xc/data_drugs_class"; L=[p for p,_ in tree(D)]
for a,b in (("marijuana","d_weed"),("cocaine","d_coke"),("tobacco","n_tobacco"),("alcohol","n_alcohol")): many(b,D,[p for p in L if "category_"+a in p],100)
D="csmet/xtc_pills"; many("d_xtc",D,[p for p,_ in tree(D) if p.endswith(".jpg")],40)
D="Turki-Alshuaibi/haris-weapon-detection-dataset-curated"; L=[p for p,_ in tree(D) if "/images/" in p]; many("w_turki",D,[p for p in L if re.search(r"pistol|armas|rusoclases|gun|rifle",p,re.I) and "knife" not in p.lower()],200); many("n_turki",D,[p for p in L if "hardneg" in p],60)
imnet("w_imnet",["assault_rifle_assault_gun","revolver_six-gun_six-shooter","rifle"],25)
imnet("n_hard",["power_drill","hand_blower_blow_dryer_blow_drier_hair_dryer_hair_drier","hammer","hatchet","cleaver_meat_cleaver_chopper","butcher_shop_meat_market","microphone_mike","tripod","syringe","lighter_light_igniter_ignitor","matchstick","Band_Aid","ski_mask","chain_saw_chainsaw","gasmask_respirator_gas_helmet","hotdog_hot_dog_red_hot","red_wine","letter_opener_paper_knife_paperknife"],14)
imnet("n_skin",["bikini_two-piece","maillot","maillot_tank_suit","brassiere_bra_bandeau","miniskirt_mini","sarong","swimming_trunks_bathing_trunks","sunscreen_sunblock_sun_blocker","bathing_cap_swimming_cap","lotion"],20)
S=urllib.request.urlopen("https://huggingface.co/api/datasets?author=mlnomad&limit=1000").read().decode(); C=sorted(set(re.findall(r"mlnomad/imnet1k_([A-Za-z0-9_\-]+)",S)))
W=re.compile("rifle|revolver|holster|bullet|military|bikini|brass|cannon|missile|projectile",re.I); C=[c for c in C if not W.search(c)]; R.shuffle(C); imnet("n_any",C[:85],2)
D="farazv2/violence-detection-violence-class"; L=[p for p,_ in tree(D)]
def films(pat,k,skip):
    d={}; X=[p for p in L if pat in p]; R.shuffle(X); [d.setdefault("_".join(p.split("/")[-1].split("_")[:3]),p) for p in X]; return list(d.values())
many("v_more",D,films("RLVS/images/Violence",0,0),170); many("n_sport2",D,[p for p in L if "Sports_NonFight/images/Non" in p],80); many("n_rlvs2",D,films("RLVS/images/NonViolence",0,0),100)
D="valiantlynxz/godseye-violence-detection-dataset"; L=[p for p,_ in tree(D) if p.endswith(".avi")]
for a,b in (("/Fight/","v_god"),("/NonFight/","n_god")):
    X=[p for p in L if a in p]; R.shuffle(X); os.makedirs("data2/"+b,exist_ok=True)
    def f(q):
        i,p=q; v="clips_%s%d.avi"%(b,i)
        try:
            open(v,"wb").write(raw(D,p))
            du=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",v],capture_output=True,text=True).stdout or 4)
            for j,t in enumerate((.35,.65)): subprocess.run(["ffmpeg","-v","error","-y","-ss","%.2f"%(du*t),"-i",v,"-frames:v","1","data2/%s/%03d_%d.jpg"%(b,i,j)])
            return 1
        except Exception: return 0
    with ThreadPoolExecutor(6) as ex: print(b,sum(ex.map(f,enumerate(X[:55]))),flush=True)
