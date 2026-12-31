import sys; src=open("/home/claude/hvlab/code/films2.py").read().split("for j in range(9)")[0]; exec(src)
for f in sys.argv[2:] if len(sys.argv)>2 else ["h_7","b_1","b_3"]:
    im=F.frames_for(L+"films/%s.mp4"%f,None,"video",3); V.begin(); fr=[]
    for i in n.scan_order(len(im)):
        open("/tmp/q.jpg","wb").write(im[i]); e=V.enrich("/tmp/q.jpg",{}); fr.append(e); h=V.frame_hits(e,3)
        if h: print(f,h,{k:round(float(v),2) for k,v in e.items() if k in("__WHOLE__","__SEV_MED__","__SEV_HIGH__","__PART_HIGH__","__BIG__") or k in V.EXPOSED},flush=True)
        if V.verdict({"__frames__":fr},3)[0]: print("  ->",V.verdict({"__frames__":fr},3)); break
