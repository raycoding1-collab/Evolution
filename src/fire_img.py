import sys,glob,numpy as np
from scipy import ndimage as nd
from PIL import Image
C,OUT,UP=sys.argv[1],sys.argv[2],int(sys.argv[3]); fs=sorted(glob.glob(C+'/f_*.npy'))
rt=np.array([0,.10,.28,.5,.75,1.0]); rc=np.array([[0,0,0],[.30,.022,.001],[1.0,.17,.012],[1.7,.52,.055],[2.3,1.0,.20],[2.8,1.7,.60]])
O=[]
for f in fs:
    fl,de=np.load(f).astype(np.float32); fl=np.clip(nd.zoom(fl,UP,order=2),0,1.2); de=np.clip(nd.zoom(de,UP,order=1),0,4); st=1/(fl.shape[2]/3.0)
    e=np.stack([np.interp(fl,rt,rc[:,c]) for c in range(3)],-1).astype(np.float32); k=(3.0*np.clip(fl,0,1)**1.0+4.0*de*(fl<.02))*st*1.0
    tr=np.exp(-np.concatenate([np.zeros_like(k[:,:1]),np.cumsum(k,1)[:,:-1]],1)); w=tr*(1-np.exp(-k)); rgb=(w[...,None]*e).sum(1)*1.0; al=w.sum(1)
    O.append(np.concatenate([np.transpose(rgb,(1,0,2))[::-1],np.transpose(al)[::-1][...,None]],-1))
O=np.stack(O).astype(np.float16); np.save(OUT,O); print(O.shape,O.max((0,1,2)))
# ---- loop (8-frame crossfade) and pack 90 frames into a 10x9 atlas, colour un-premultiplied
A=O[22:120,66:246].astype(np.float32); k=np.linspace(0,1,10)[1:-1][:,None,None,None]; L=A[:90].copy(); L[:8]=A[90:98]*(1-k)+A[:8]*k
al=L[...,3:]; h,w=L.shape[1:3]; vy=np.clip(np.arange(h)[::-1]/5,0,1)[None,:,None,None]; ex=np.minimum(np.arange(w),np.arange(w)[::-1]); vx=np.clip(ex/6,0,1)[None,None,:,None]
rgb=L[...,:3]/np.maximum(al,1e-3); al=al*vy*vx; L=np.concatenate([rgb,al],-1); at=L.reshape(9,10,h,w,4).transpose(0,2,1,3,4).reshape(9*h,10*w,4); np.save(sys.argv[4],at.astype(np.float16)); print('ATLAS',at.shape)
