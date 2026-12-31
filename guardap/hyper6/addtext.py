import numpy as np, onnxruntime as ort, sys
from tokenizers import Tokenizer
T=["a photo of {}","{}","a picture of {}"]
ADD={"pos:weapon":["a man posing with a kalashnikov rifle","a hand holding a large knife","a dagger held in a fist","a gun pointing at the camera","a black assault rifle on a white background","a pistol lying on a table","an armed man with a rifle","several rifles and ammunition for sale","a hand holding a pistol","a machete held as a weapon"],
"pos:violence":["people fighting in the street, blurry phone video","a group of men beating someone","two people wrestling angrily on the ground","a fight between teenagers at school","a brawl between several people","a person being punched in the face","a crowd beating a man","a fight in a shop recorded by a security camera","a man grabbing and hitting another man","a robber threatening a shopkeeper with a gun"],
"pos:drugs":["a person smoking heroin from foil","an opium smoking pipe","blocks of hashish","packages of seized drugs","dried marijuana in a plastic bag"],
"neg:medical":["a bottle of pills","an orange prescription pill bottle","medicine capsules in a hand","a blister pack of tablets","a bottle of cough syrup","a box of medicine","vitamins and supplements in a bottle"],
"neg:everyday":["friends hugging each other","a man exercising in a gym","people playing and laughing","a man sitting on the ground","a man riding a bicycle","a person cooking in a kitchen","people swimming in a pool","a woman knitting","a man looking at the camera outdoors","a family eating together","an actor in a movie scene"],
"neg:animals_ok":["a funny cat meme","a cat with a strange face","a meme of a cat with text","a dog and a cat together","a wild animal in the forest"],
"neg:sport_ok":["athletes playing basketball","a hockey game","a man doing a high jump","a fencing match","a gymnast on a bar","a judo competition with a referee"],
"neg:kitchen":["a fruit being cut with a knife","a kitchen knife set in a shop"]}
tok=Tokenizer.from_file("m/tok.json").compile()
def bank(m,src,dst):
    z=np.load(src); names=[str(x) for x in z["names"]]; kind=[str(x) for x in z["kind"]]; V=list(z["vecs"].astype(np.float32))
    o=ort.SessionOptions(); o.intra_op_num_threads=2; s=ort.InferenceSession(m,o,providers=["CPUExecutionProvider"]); inp=s.get_inputs()[0]
    def ids(t):
        i=tok.encode(t.lower() if LOW else t).ids[:64]; return i+[0]*(64-len(i))
    def emb(n):
        e=s.run(["pooler_output"],{inp.name:np.array([ids(t.format(n)) for t in T],np.int64)})[0].astype(np.float32); e/=np.linalg.norm(e,axis=1,keepdims=True); e=e.mean(0); return e/np.linalg.norm(e)
    for LOW_ in (0,1):
        globals()["LOW"]=LOW_; print("  same as before (low=%d):"%LOW_,[round(float(emb(names[i])@V[i]),4) for i in (0,40,100,115)])
    globals()["LOW"]=0
    for k,L in ADD.items():
        for n in L: names.append(n); kind.append(k); V.append(emb(n))
    np.savez(dst,names=np.array(names),kind=np.array(kind),vecs=np.stack(V)); print(dst,len(names),flush=True)
bank("m/t_base.onnx","/home/claude/new36/repo/guardap/models/hv_text.npz","hv_text.npz")
if len(sys.argv)>1: bank("m/t_so16.onnx","/home/claude/new36/repo/guardap/models/hv_text_so400m.npz","hv_text_so400m.npz")
