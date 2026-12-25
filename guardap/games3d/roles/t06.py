from roles import *
clear()
st=SILVER("chrome",.10); rub=plain("rubber",(.004,.030,.030),.34,coat=.35)
o = turn("chest", [(0, -.0150), (.0110, -.0150), (.0125, -.0138), (.0128, -.0095), (.0060, -.0080), (.0060, -.0042), (.0150, -.0030), (.0215, -.0010), (.0232, .0012), (.0232, .0040), (.0220, .0052), (.0200, .0055), (.0196, .0046), (0, .0046)], st, 80, 28); d_ = turn("dia", [(0, .0050), (.0194, .0050), (.0196, .0046)], plain("dia", (.60, .62, .60), .22, coat=.8, spec=.7), 80, 40); o2 = turn("rim", [(.0198, .0052), (.0232, .0046), (.0240, .0028), (.0232, .0008)], rub, 80, 60)
c=np.array([0,0,1.]); n=unit(np.array([0,-1.,.2])); put([o,d_,o2],c,zto(n))
for x in (o,d_,o2): print(x.name, len(x.data.vertices), len(x.data.polygons), np.round(np.array([v.co[:] for v in x.data.vertices]).max(0),4), x.matrix_world)
lamp("AREA",(-1,-1.4,1.8),(0,0,1),30,(1,.9,.8),.4,gloss=True)
camera((0,-.5,1.05),(0,0,1),90); shoot(HERE+"t/x.png",300,300,16)
