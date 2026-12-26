import sys; from PIL import Image
l=sys.argv[2:]; a=[Image.open('/home/claude/partyg/out/%s.png'%x).convert('RGB') for x in l]; n=min(5,len(a)); h=max(x.height for x in a); w=max(x.width for x in a); s=Image.new('RGB',(n*(w+12),(h+12)*((len(a)+n-1)//n)),(70,70,80))
for i,x in enumerate(a): s.paste(x,(i%n*(w+12),i//n*(h+12)))
s.resize((s.width//2,s.height//2),Image.LANCZOS).save(sys.argv[1])
