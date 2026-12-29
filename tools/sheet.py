import sys; from PIL import Image
o,c,*f=sys.argv[1:]; c=int(c); I=[Image.open(x).convert('RGB') for x in f]; w,h=I[0].size; W=Image.new('RGB',(w*c,h*((len(I)+c-1)//c)))
for i,x in enumerate(I): W.paste(x.resize((w,h)),((i%c)*w,(i//c)*h))
W.save(o)
