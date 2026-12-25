from post import *
m=dict(glow=[dict(x=.076,y=.437,c=(1,.34,.10),r=.016,s=.45)],smoke=dict(x=.076,y=.430,s=.62,seed=3))
import time; t=time.time(); post("t/capone_full.png","t/capone_post.png",m); print(time.time()-t)
m=dict(glow=[dict(x=.175,y=.728,c=(1,.10,.07),r=.075,s=.62)])
post("t/bomber_full.png","t/bomber_post.png",m)
