"""python3 bake_clouds.py OUTDIR KIND SEED   -> volumetric cloud / smoke element (RGBA: sun-lit, sky-lit, warm-core, alpha)
Density is modelled on a voxel grid (lumps + inverted-Worley erosion), light is marched through it towards a low
sun behind the cloud, and multiple scattering is approximated with Wrenninge's octave method."""
import sys, numpy as np
from scipy import ndimage as nd
out,kind,seed=sys.argv[1],sys.argv[2],int(sys.argv[3]); rng=np.random.default_rng(seed*7+len(kind))
NX,NZ,NY=(720,432,184) if kind!='wisp' else (640,384,160)      # x right, z up, y depth (camera looks +y)
f4=np.float32
def up(a,shape): return nd.zoom(a,[s/k for s,k in zip(shape,a.shape)],order=1,mode='nearest',grid_mode=True)[:shape[0],:shape[1],:shape[2]].astype(f4)
def fbm(base,octs,rough=.55,wrap=0):
    """value noise, fine octaves on the full grid"""
    o=np.zeros((NX,NZ,NY),f4); a=1.; t=0
    for i in range(octs):
        c=base*2**i; sh=[max(3,int(np.ceil(s/c0))+3) for s,c0 in zip((NX,NZ,NY),(NX/c,)*3)]; g=nd.spline_filter(rng.normal(0,1,sh).astype(f4),order=3,output=f4) if i<2 else rng.normal(0,1,sh).astype(f4)
        idx=[np.linspace(0,s/(NX/c),s,dtype=f4)+.7 for s in(NX,NZ,NY)]
        # separable cubic sampling
        def cub(x): f=x-np.floor(x); b=np.floor(x).astype(int); w=np.stack([(1-f)**3,3*f**3-6*f*f+4,-3*f**3+3*f*f+3*f+1,f**3],1)/6; return b,w.astype(f4)
        r=g
        for ax in range(3):
            b,w=cub(idx[ax]); r=np.moveaxis(r,ax,0); r=sum(w[:,k].reshape(-1,1,1)*r[np.clip(b+k-1,0,r.shape[0]-1)] for k in range(4)); r=np.moveaxis(r,0,ax)
        o+=a*r*1.6; t+=a*a; a*=rough
    return o/np.sqrt(t)
def worley(n,q=2):
    s=(NX//q,NZ//q,NY//q); m=np.ones(s,bool); k=int(n*n*n*s[1]*s[2]/s[0]**2); m[tuple(rng.integers(0,d,k) for d in s)]=False
    d=nd.distance_transform_edt(m).astype(f4)*n/s[0]; return np.clip(1-up(d,(NX,NZ,NY))*1.25,0,1)
x=np.linspace(-1,1,NX,dtype=f4)[:,None,None]; z=np.linspace(0,2*NZ/NX,NZ,dtype=f4)[None,:,None]; y=np.linspace(-NY/NX,NY/NX,NY,dtype=f4)[None,None,:]
d=np.full((NX,NZ,NY),-9,f4)
if kind=='cumulus':
    P=[(rng.uniform(-.55,.55),rng.uniform(.30,.78)) for _ in range(rng.integers(3,6))]                       # a few towers of differing height
    for i in range(95):
        c,h0=P[rng.integers(len(P))]; u=rng.random()**.9; a=c+rng.normal(0,.15)*(1.35-u); H=h0*max(.18,1-abs(a-c)*1.6); hz=.10+u*H; R=rng.uniform(.085,.20)*(1.12-.45*u)*(1 if abs(a)<.55 else .7); cy=rng.normal(0,.10)*(1.2-.6*u)
        np.maximum(d,1-np.sqrt((x-a)**2+(z-hz)**2*1.15+(y-cy)**2)/R,out=d)
    for i in range(26): a=rng.uniform(-.80,.80); R=rng.uniform(.07,.15)*(1.1-abs(a)*.6); np.maximum(d,1-np.sqrt((x-a)**2*.55+(z-.15-rng.random()*.05)**2*1.6+(y-rng.normal(0,.12))**2)/R,out=d)
    w=worley(11)*.42+worley(26)*.30+worley(58,2)*.18; w+=.10*fbm(60,2); n=fbm(6,6,.62); d=np.maximum(d,-1.3); s=d*.95+(w-.36)*.80+n*.10-.06; s-=np.clip(.15-z,0,1)*5*np.clip(1-n*.35,0,2); dens=np.clip(s*4.2,0,1)**1.15*46
elif kind=='smoke':
    for i in range(46):
        a=rng.uniform(0,6.28); q=rng.random()**.55*.46; R=rng.uniform(.10,.24)*(1.15-q); np.maximum(d,1-np.sqrt((x-q*np.cos(a)*1.25)**2+(z-.60-q*np.sin(a)*.72)**2+(y-rng.normal(0,.10))**2)/R,out=d)
    n=fbm(5,7,.66); w=worley(9)*.45+worley(21)*.33+worley(46)*.22; d=np.maximum(d,-1.5); s=d*.72+(w-.40)*.85+n*.17; dens=np.clip(s*2.2,0,1)**1.5*17
else:
    n=fbm(3,7,.68); m=fbm(2,2); r=np.sqrt((x/.98)**2+((z-.6)/.50)**2+(y/.24)**2); s=(1-r)*.55+n*.36-.02+.10*m; dens=np.clip(s,0,1)**2.0*9
dens=dens.astype(f4); e=np.clip(np.minimum((1-np.abs(x))*(.4 if kind=="wisp" else 1),np.minimum((2*NZ/NX-z),z+(.2 if kind=="cumulus" else 0)))/(.16 if kind=="wisp" else .07),0,1); dens*=e*e*(3-2*e); step=2/NX; del d,n
# optical depth toward the sun: behind the cloud, up and to the right
def tau(dirv):
    """dirv=(dx,dz) per +y voxel; march slices from the far side to the near side"""
    T=np.zeros_like(dens); acc=np.zeros((NX,NZ),f4); ln=np.sqrt(1+dirv[0]**2+dirv[1]**2)
    for k in range(NY-1,-1,-1): acc=nd.shift(acc,(-dirv[0],-dirv[1]),order=1,mode='nearest' if 0 else 'constant'); T[...,k]=acc+.5*dens[...,k]*step*ln; acc=acc+dens[...,k]*step*ln
    return T
ts=tau((.75,.55)); tup=np.flip(np.cumsum(np.flip(dens,1),1),1)*step; tfr=np.cumsum(dens,2)*step
hg=lambda c,g:(1-g*g)/(1+g*g-2*g*c)**1.5; cos=1/np.sqrt(1+.75**2+.55**2)
sun=sum(.56**i*np.exp(-.36**i*ts)*(.75*hg(cos,.65*.6**i)+.25*hg(cos,-.2)) for i in range(4))*.72
amb=.66*np.exp(-.22*tup)+.30*np.exp(-.30*tfr)+.04
core=np.exp(-.5*tfr)*np.clip(1-z/1.0,0,1)
tr=np.exp(-np.concatenate([np.zeros((NX,NZ,1),f4),np.cumsum(dens,2)[...,:-1]],2)*step); al=1-np.exp(-dens*step); wgt=tr*al; A=wgt.sum(2)
im=np.stack([(wgt*v).sum(2)/np.maximum(A,1e-5) for v in(sun,amb,core)]+[A],-1); im=np.flip(np.transpose(im,(1,0,2)),0)
im[...,:3]=np.where(A.T[::-1][...,None]>1e-3,im[...,:3],im[...,:3][A.T[::-1]>1e-3].mean(0)); np.save(f'{out}/{kind}{seed}.npy',im.astype(np.float16)); print(kind,seed,im.shape,'sun',im[...,0].max().round(2),'cover',(A>.5).mean().round(2),flush=True)
