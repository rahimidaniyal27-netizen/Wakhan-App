import sys,os,time,glob,numpy as np,random
sys.path.insert(0,"/home/claude/new36/repo/guardap")
import wkhyper as H, onnxruntime as ort
from PIL import Image
o=ort.SessionOptions(); o.intra_op_num_threads=2; f=sorted(glob.glob("data2/*/*.jpg")); random.Random(2).shuffle(f); out={}
if os.path.exists("emb2.npz"): z=np.load("emb2.npz"); out={k:z[k] for k in z.files}
for tag,m in (("b","m/siglip2v.onnx"),("s","m/siglip2so.onnx")):
    s=ort.InferenceSession(m,o,providers=["CPUExecutionProvider"]); t=time.time(); n=0
    for p in f:
        k=tag+"|"+p
        if k in out: continue
        e=s.run(["pooler_output"],{"pixel_values":H._arr(H._rgb(Image.open(p)))})[0]; out[k]=(e/np.linalg.norm(e)).astype(np.float32); n+=1
        if n%200==0: print(tag,n,round((time.time()-t)/n,2),flush=True); np.savez("emb2.npz",**out)
    np.savez("emb2.npz",**out); print(tag,"done",n,flush=True)
