"""blender -b -P comp.py -- FRAMES OUT W H part nparts [step]  : dissolve, bloom, streaks, AgX, grain, title -> PNG sequence"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, OpenImageIO as oiio, PyOpenColorIO as ocio, bpy, timeline as TL
a=sys.argv[sys.argv.index('--')+1:]; IN,OUT,W,H,part,np_=a[0],a[1],int(a[2]),int(a[3]),int(a[4]),int(a[5]); step=int(a[6]) if len(a)>6 else 1; os.makedirs(OUT,exist_ok=True)
CUT3=27; FL=TL.frames('orbit')[1]; ORD=list(TL.SCENES); SEQ=[('open1',i) for i in range(60)]+[('openf',i) for i in range(36)]+[('open2',i) for i in range(32)]+[('open3',i) for i in range(CUT3)]; F0=len(SEQ); SEQ+=[('flight',i) for i in range(FL)]; E0=len(SEQ); SEQ+=[('end',i) for i in range(136)]; T0=len(SEQ); SEQ+=[('title',i) for i in range(84)]
if __name__=='__main__' and part==0: print('SEQ',F0,E0,T0,len(SEQ))
cfg=ocio.Config.CreateFromFile(os.path.join(bpy.utils.system_resource('DATAFILES'),'colormanagement','config.ocio'))
vt=ocio.DisplayViewTransform(src='Linear Rec.709',display='sRGB',view='AgX'); vp=ocio.LegacyViewingPipeline(); vp.setDisplayViewTransform(vt); vp.setLooksOverrideEnabled(True); vp.setLooksOverride('AgX - Medium High Contrast'); cpu=vp.getProcessor(cfg).getDefaultCPUProcessor()
def rd(sc,f):
    p=f'{IN}/{sc}/{f:04d}.exr'
    if not os.path.exists(p): return None
    b=oiio.ImageBuf(p).get_pixels(oiio.FLOAT)[...,:3]; return np.nan_to_num(b,posinf=200).clip(0,400)
def rs(x,w,h,flt='lanczos3'):
    b=oiio.ImageBuf(oiio.ImageSpec(x.shape[1],x.shape[0],x.shape[2],oiio.FLOAT)); b.set_pixels(oiio.ROI(),np.ascontiguousarray(x,dtype=np.float32)); return oiio.ImageBufAlgo.resize(b,filtername=flt,roi=oiio.ROI(0,w,0,h)).get_pixels(oiio.FLOAT)
def gk(h,w,sy,sx):
    fy=np.fft.fftfreq(h)[:,None]; fx=np.fft.rfftfreq(w)[None]; return np.exp(-2*np.pi**2*((fy*sy)**2+(fx*sx)**2))
def blur(x,sy,sx):
    p=40; y=np.pad(x,((p,p),(p,p),(0,0)),'edge'); h,w=y.shape[:2]; return np.fft.irfft2(np.fft.rfft2(y,axes=(0,1))*gk(h,w,sy,sx)[...,None],s=(h,w),axes=(0,1))[p:-p,p:-p]
S=TL.S
def flight(f):
    L=[]; 
    for i,sc in enumerate(ORD):
        a_,b_=TL.frames(sc)
        if a_<=f<b_: 
            im=rd(sc,f); 
            if im is not None: L.append((i,im,a_,b_))
    if not L: return None
    if len(L)==1: return L[0][1]
    (i,A,_,b0),(j,B,a1,_)=L[:2]; u=(f-a1+.5)/(b0-a1); h,w=A.shape[:2]; yy,xx=np.mgrid[0:h,0:w]; k=xx/w; e=S(0,1,np.clip(0,0,0)) if False else None
    m=np.clip((u*1.7-.0-(1-k)*.7),0,1); m=(m*m*(3-2*m))[...,None]; return A*(1-m)+B*m   # new era pours in from the nose side
def zoomblur(x,k,n=14):
    h,w=x.shape[:2]; yy,xx=np.mgrid[0:h,0:w]; o=np.zeros_like(x); cy,cx=h*.55,w*.5
    for i in range(n): s=1-k*i/n; o+=x[np.clip((cy+(yy-cy)*s).astype(int),0,h-1),np.clip((cx+(xx-cx)*s).astype(int),0,w-1)]
    return o/n
EXP=dict(open1=.95,openf=1.0,open2=1.05,open3=1.0,end=.88,savanna=.95,medieval=1.08,sea=1.05,industry=1.0,clouds=.86,city=.98,orbit=.88)
GRADE={'savanna':((1.03,1.0,.95),1.06),'medieval':((.99,.98,1.03),1.05),'sea':((.96,1.0,1.03),.96),'industry':((1.02,.99,.99),1.04),'clouds':((1.01,1.0,1.0),1.05),'city':((.98,1.0,1.03),1.02),'orbit':((1,1,1),1.0)}
for k_ in('open1','openf','open2','open3'): GRADE[k_]=GRADE['savanna']
GRADE['end']=((1.0,.985,1.02),1.03)
def grade(sc,f):
    if sc!='flight': g=GRADE[sc]; return np.array(g[0]),g[1]
    T=f/TL.FPS; w,s=np.array(GRADE[ORD[0]][0]),GRADE[ORD[0]][1]
    for i in range(1,len(ORD)): t=TL.SCENES[ORD[i]][0]; u=S(t-TL.XF/2,t+TL.XF/2,T); g=GRADE[ORD[i]]; w=w*(1-u)+np.array(g[0])*u; s=s*(1-u)+g[1]*u
    return w,s
def expo(sc,f):
    if sc!='flight': return EXP[sc]
    T=f/TL.FPS; v=EXP[ORD[0]]
    for i in range(1,len(ORD)): t=TL.SCENES[ORD[i]][0]; u=S(t-TL.XF/2,t+TL.XF/2,T); v=v*(1-u)+EXP[ORD[i]]*u
    return v
rng=np.random.default_rng(1)
def title(i):
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=16; s.render.resolution_x=W; s.render.resolution_y=H; s.render.film_transparent=False; s.view_settings.view_transform='Standard'
    m=bpy.data.materials.new('m'); m.use_nodes=True; m.node_tree.nodes.clear(); e=m.node_tree.nodes.new('ShaderNodeEmission'); o=m.node_tree.nodes.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(e.outputs[0],o.inputs[0]); e.inputs[0].default_value=(1,.9,.78,1); c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=10; co=bpy.data.objects.new('c',c); co.location=(0,0,5); s.collection.objects.link(co); s.camera=co
    for t,y,sz,sp in(('EVOLUTION',.12,.62,1.75),('IT  ALL  STARTED  WITH  A  THROW',-.62,.155,1.6)): d=bpy.data.curves.new('t','FONT'); d.body=t; d.size=sz; d.space_character=sp; d.align_x='CENTER'; d.align_y='CENTER'; ob=bpy.data.objects.new('t',d); ob.location=(0,y,0); s.collection.objects.link(ob); d.materials.append(m)
    s.render.image_settings.file_format='OPEN_EXR'; s.render.filepath=OUT+f'/title{part}.exr'; bpy.ops.render.render(write_still=True); x=oiio.ImageBuf(s.render.filepath).get_pixels(oiio.FLOAT)[...,:3]; os.remove(s.render.filepath); return x
TT=None; yy,xx=np.mgrid[0:H,0:W]; rr=np.hypot((xx-W/2)/(W/2),(yy-H/2)/(H/2)*.62); vig=(1-.30*np.clip(rr-.35,0,1)**1.6)[...,None]
for n in range(part*step,len(SEQ),np_*step):
    sc,f=SEQ[n]; p=f'{OUT}/{n//step:05d}.png'
    if sc=='title':
        if TT is None: TT=title(0)
        k=S(8,30,f)*(1-S(66,82,f)); g=TT*k; half=rs(g,W//4,H//4,'box'); x=g*.9+rs(blur(half,7,16),W,H,'cubic')*.16*k; x=np.clip(x,0,1)**(1/2.2)
    else:
        im=flight(f) if sc=='flight' else rd(sc,f)
        if im is None: continue
        fl=0.0
        if sc=='flight':
            T=f/TL.FPS; wu=S(35.05,36.0,T); 
            if wu>0: im=zoomblur(im,.55*wu**2); fl=S(35.70,35.99,T)
        if sc=='end': fl=1-S(0,13,f)
        im=im*expo(sc,f)
        if sc=='flight' and f<3: im=im*(1+.25*(3-f)/3)
        x=rs(im,W,H) if im.shape[1]!=W else im.copy(); x=np.maximum(x,0)
        lo=rs(np.minimum(im,30),W//3,H//3,'box'); hi=np.maximum(lo-1.1,0); hi=hi*np.minimum(1,9/np.maximum(hi.max(-1,keepdims=True),1e-6))
        q=W/1920; b=blur(hi,3*q,3*q)*.16+blur(hi,11*q,11*q)*.10+blur(hi,34*q,34*q)*.06; st=blur(hi,1.0*q,60*q)*np.array([.55,.75,1.25])*.075
        hal=blur(np.minimum(np.maximum(lo.max(-1,keepdims=True)-.85,0),6),5.5*q,5.5*q)*np.array([1.0,.26,.05])*.075; w_,sat_=grade(sc,f); x=x+rs(b+st+hal+blur(lo,14*q,14*q)*.018,W,H,'cubic'); x=x*w_; lm=(x*np.array([.2126,.7152,.0722])).sum(-1,keepdims=True); x=np.maximum(lm+(x-lm)*sat_,0)
        if fl>0: x=x+np.array([.75,.9,1.2])*14*fl**2
        if sc=='open1': x=x*S(-1,20,f)
        # unsharp for the upscale, lens fringe, vignette
        if im.shape[1]!=W: x=np.maximum(x+.45*(x-blur(x,1.3*q,1.3*q)),0)
        r=rs(x[:,:,:1],W+4,H+2)[1:-1,2:-2]; x=np.concatenate([np.maximum(r,0),x[:,:,1:]],2) if W>1000 else x
        x=np.ascontiguousarray(x*vig,dtype=np.float32); cpu.applyRGB(x); lm=x.mean(-1,keepdims=True); x=x+(1-lm)**3*lm*np.array([-.045,.004,.050])+lm**2*(1-lm)*np.array([.050,.012,-.045])
        if sc=='end': x=x*(1-S(126,128,f))
    lum=x.mean(-1,keepdims=True); gr=rng.normal(0,1,(H,W,1))*.8+rng.normal(0,.35,(H,W,3)); x=x+gr*.011*(1.15-lum)*(lum>.002)
    o=oiio.ImageBuf(oiio.ImageSpec(W,H,3,oiio.UINT8)); o.set_pixels(oiio.ROI(),np.clip(x+rng.uniform(-.5,.5,x.shape)/255,0,1).astype(np.float32)); o.write(p)
