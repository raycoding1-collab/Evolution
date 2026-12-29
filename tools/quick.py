import sys,numpy as np,OpenImageIO as oiio
a=sys.argv[sys.argv.index('--')+1:]; out=a[0]
for f in a[1:]:
    x=np.clip(oiio.ImageBuf(f).get_pixels(oiio.FLOAT)[...,:3],0,None); x=(x/(x+.6)*1.25).clip(0,1)**(1/2.2)
    b=oiio.ImageBuf(oiio.ImageSpec(x.shape[1],x.shape[0],3,oiio.FLOAT)); b.set_pixels(oiio.ROI(),x.astype('f4').copy(order='C')); b.write(out+'/q_'+'_'.join(f.split('/')[-2:]).replace('.exr','.png'),'uint8')
