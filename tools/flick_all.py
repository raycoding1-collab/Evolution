# per scene: second difference of frame mean (flicker) and largest single jump
import sys,glob,os,OpenImageIO as oiio,numpy as np
R,scenes=sys.argv[-2],sys.argv[-1].split(',')
for s in scenes:
    fs=sorted(glob.glob(f'{R}/{s}/*.exr'));n=[int(os.path.basename(f)[:-4]) for f in fs]
    M=[]
    for f in fs:
        x=np.clip(oiio.ImageBuf(f).get_pixels(oiio.FLOAT)[...,:3],0,2); h=x.shape[0]
        M.append([x.mean(),x[:h//4].mean(),x[-h//4:].mean()])
    M=np.array(M)
    d2=np.abs(M[2:]-2*M[1:-1]+M[:-2])/(M[1:-1]+1e-3); ok=np.array([n[i+2]-n[i]==2 for i in range(len(n)-2)]); d2[~ok]=0
    w=d2.max(1).argsort()[::-1][:5]
    print('FL',s,len(n),'median flicker',np.round(np.median(d2,0),4),'worst',[(n[i+1],[round(float(v),3) for v in d2[i]]) for i in w])
