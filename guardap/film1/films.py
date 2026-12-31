"""made-up films: five minutes (or 40 s) of harmless pictures, two seconds of a weapon / a fight / drugs somewhere inside. The old way (16 spread pictures) against the new one"""
import sys,os,glob,random,subprocess,types,time,tempfile
sys.path.insert(0,"/home/claude/new36/repo/guardap"); L="/home/claude/hvlab/"
n=types.ModuleType("nsfw"); n.classify_images=lambda *a:{}
def idx(c,l): return list(range(c)) if c<=l else sorted({round((c-1)*i/(l-1)) for i in range(l)})
def so(c): f=idx(c,min(c,8)); return f+[i for i in range(c) if i not in f]
n.scan_order=so; sys.modules["nsfw"]=n
import wkvision as V,wkhyper as H,wkfilm as F; V.DIR=L+"m"; V.FP_DB="/tmp/fpq.sqlite"; H.MODEL=L+"m/siglip2v.onnx"; H.MODEL_SO=L+"m/siglip2so.onnx"; V.ready(); H.ready()
R=random.Random(int(sys.argv[1]) if len(sys.argv)>1 else 7); G=[p for d in("data/n_food","data/n_pet","data2/n_any","data/n_smoke","data/n_sport") for p in glob.glob(L+d+"/*.jpg")]; os.makedirs(L+"films",exist_ok=True)
def film(name,secs,bad):
    out=L+"films/%s.mp4"%name; at=R.randrange(6,secs-6) if bad else -9; tmp=tempfile.mkdtemp(); t=0; k=0; rows=[]
    while t<secs:
        if bad and t<=at<t+3: rows+= [(R.choice(G),max(.5,at-t))]*(at>t)+[(bad,2.0)]; t=at+2; at=-9; continue
        rows.append((R.choice(G),3.0)); t+=3
    with open(tmp+"/l","w") as f:
        for i,(p,d) in enumerate(rows):
            subprocess.run(["ffmpeg","-v","error","-y","-i",p,"-vf","scale=640:360:force_original_aspect_ratio=decrease,pad=640:360:-1:-1","-frames:v","1",tmp+"/%03d.png"%i]); f.write("file '%s/%03d.png'\nduration %.2f\n"%(tmp,i,d))
    subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",tmp+"/l","-r","25","-c:v","libx264","-preset","ultrafast","-g","125","-pix_fmt","yuv420p",out]); return out
def judge(files):
    fr=[]
    for f in files[:H.HV_PER_MEDIA]:
        d=H.analyse(f); fr.append({"__HV_%s__"%k:v for k,v in d.items()})
    return max(max([x["__HV_p_%s__"%c] for c in H.HEADED]+[H._gsum(x,{})]) for x in fr), sum(max([x["__HV_p_%s__"%c] for c in H.HEADED]+[H._gsum(x,{})])>=.5 for x in fr)
kinds=[("weapon","data2/w_imnet"),("fight","data2/v_more"),("drugs","data2/d_coke")]; res={"old":0,"new":0}; N=0
for secs in (40,300):
    for k,d in kinds:
        for j in range(2):
            c=[p for p in glob.glob(L+d+"/*.jpg")]; R.shuffle(c); b=next(p for p in c if F.harm(p)>=.85); v=film("%s_%d_%d"%(k,secs,j),secs,b); N+=1
            t=tempfile.mkdtemp(); o=[F.one(v,secs*(i+.5)/16,t,"o%02d"%i) for i in range(16)]; o=[o[i] for i in so(16)]; a=judge(o)
            t0=time.time(); p=F.pick(v,F.length(v),tempfile.mkdtemp()); dt=time.time()-t0; z=judge(p); res["old"]+=a[1]>=2; res["new"]+=z[1]>=2
            print("%-7s %3ds  old way: best %.2f, %d pictures | new: best %.2f, %d pictures, %.0f s"%(k,secs,*a,*z,dt),flush=True)
bad=0
for j in range(4):
    v=film("ok_%d"%j,120,None); z=judge(F.pick(v,F.length(v),tempfile.mkdtemp())); bad+=z[1]>=2; print("harmless film: best %.2f, %d pictures"%z,flush=True)
print("found by two pictures: old %d, new %d of %d; harmless films with two suspicious pictures (then the big model decides): %d of 4"%(res["old"],res["new"],N,bad))
