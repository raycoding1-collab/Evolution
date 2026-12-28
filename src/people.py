"""Rigged, posed performer: caveman and astronaut share one skeleton and one performance."""
from lib import *
import os
BODY=os.environ.get('BODY','body.npz')
def both(n,p): return {n+'.L':(p[0],p[1],p[2]),n+'.R':(-p[0],p[1],p[2])}
J=dict(hips=(0,-.01,.90),spine=(0,0,1.07),chest=(0,.01,1.24),neck=(0,-.01,1.42),head=(0,-.035,1.50),top=(0,-.05,1.68))
for n,p in dict(sh=(.055,0,1.385),ua=(.185,.0,1.335),fa=(.300,.0,1.075),ha=(.385,-.082,.865),kn=(.405,-.095,.81),th=(.10,-.01,.86),sk=(.14,.005,.47),fo=(.175,.055,.095),to=(.21,-.10,.02)).items(): J.update(both(n,p))
FINGERS=dict(ix=[(.415,-.122,.815),(.430,-.148,.785),(.425,-.158,.762),(.420,-.168,.741)],mi=[(.420,-.105,.805),(.440,-.125,.768),(.438,-.134,.744),(.434,-.143,.717)],ri=[(.420,-.088,.805),(.438,-.100,.765),(.432,-.107,.738),(.427,-.112,.712)],pk=[(.415,-.068,.805),(.428,-.066,.768),(.424,-.064,.745),(.420,-.063,.720)],tb=[(.385,-.105,.862),(.378,-.128,.843),(.372,-.150,.825),(.367,-.175,.807)])
for n,q in FINGERS.items(): [J.update(both(n+str(k),c)) for k,c in enumerate(q)]
BONES=[('hips','hips','spine',None),('spine','spine','chest','hips'),('chest','chest','neck','spine'),('neck','neck','head','chest'),('head','head','top','neck')]
for s in('.L','.R'):
    BONES+=[('sh'+s,'sh'+s,'ua'+s,'chest'),('ua'+s,'ua'+s,'fa'+s,'sh'+s),('fa'+s,'fa'+s,'ha'+s,'ua'+s),('ha'+s,'ha'+s,'kn'+s,'fa'+s),('th'+s,'th'+s,'sk'+s,'hips'),('sk'+s,'sk'+s,'fo'+s,'th'+s),('fo'+s,'fo'+s,'to'+s,'sk'+s)]
    BONES+=[(n+str(k)+s,n+str(k)+s,n+str(k+1)+s,('ha' if k==0 else n+str(k-1))+s) for n in FINGERS for k in range(3)]
NAMES=[b[0] for b in BONES]; HAND=[k for k,b in enumerate(NAMES) if b[:2] in('ha','ix','mi','ri','pk','tb')]
CURL=dict(ix=(38,52,34),mi=(44,56,36),ri=(48,56,36),pk=(50,54,34),tb=(16,24,30)); HEAD={}
def armature():
    a=bpy.data.armatures.new('rig'); o=link(bpy.data.objects.new('arm',a)); bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
    for n,h,t,p in BONES:
        b=a.edit_bones.new(n); b.head=J[h]; b.tail=J[t]; b.roll=0
        if p: b.parent=a.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT'); return o
def load(hi=False):
    d=np.load(BODY.replace('body.npz','body2.npz') if hi else BODY); v=d['v'].astype(float); f=[tuple(dict.fromkeys(q)) for q in d['f'].tolist()]; return v,f
def primitive(v):
    """push the modern face toward a heavier, older one"""
    v=v.copy(); x,y,z=v.T; g=lambda cx,cy,cz,a,b,c: np.exp(-((abs(x)-cx)/a)**2-((y-cy)/b)**2-((z-cz)/c)**2)
    v[:,1]-=.0075*g(.030,-.135,1.597,.030,.03,.0085); v[:,2]-=.0025*g(.030,-.135,1.592,.030,.02,.008); v[:,0]+=np.sign(x)*(.0042*g(.013,-.155,1.535,.014,.02,.013)); v[:,1]-=.003*g(.0,-.15,1.53,.02,.03,.012)
    v[:,0]+=np.sign(x)*.0045*g(.055,-.10,1.545,.02,.03,.018); v[:,1]+=.004*g(.0,-.13,1.635,.05,.04,.02); return v
def transfer(v0,W0,v1):
    from mathutils.kdtree import KDTree
    k=KDTree(len(v0)); [k.insert(q,i) for i,q in enumerate(v0)]; k.balance(); out=np.zeros((len(v1),W0.shape[1]))
    for i,q in enumerate(v1):
        w=0
        for _,j,d in k.find_n(q,4): u=1/(d+1e-5); out[i]+=W0[j]*u; w+=u
        out[i]/=w
    return out
def heat(v,f,arm):
    o=mesh('tmpb',v,f); [x.select_set(False) for x in bpy.context.selected_objects]; o.select_set(True); arm.select_set(True); bpy.context.view_layer.objects.active=arm; bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    W=np.zeros((len(v),len(NAMES))); gi={g.index:NAMES.index(g.name) for g in o.vertex_groups}
    for i,q in enumerate(o.data.vertices):
        for g in q.groups: W[i,gi[g.group]]=g.weight
    bad=W.sum(1)<1e-4
    if bad.any(): print('HEAT missing',bad.sum())
    W[bad,0]=1; W/=W.sum(1,keepdims=True); bpy.data.objects.remove(o); return W
def skin(o,W,arm):
    for k,n in enumerate(NAMES):
        g=o.vertex_groups.new(name=n); w=np.round(W[:,k],2); 
        for val in np.unique(w):
            if val>0: g.add(np.nonzero(w==val)[0].tolist(),float(val),'REPLACE')
    o.parent=arm; m=o.modifiers.new('a','ARMATURE'); m.object=arm; m.use_deform_preserve_volume=True
def normals(v,f):
    n=np.zeros_like(v); F=np.array([q if len(q)==4 else (*q,q[-1]) for q in f]); a=np.cross(v[F[:,2]]-v[F[:,0]],v[F[:,3]]-v[F[:,1]]); [np.add.at(n,F[:,k],a) for k in range(4)]; return n/np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-9)
COL=[(np.array([0,-.040,1.592]),np.array([.090,.118,.104])),(np.array([0,-.035,1.47]),np.array([.072,.080,.09])),(np.array([0,.0,1.30]),np.array([.235,.112,.115]))]
def guides(r,d,L,seg,grav,col=True,drift=None,rng=None,wild=.0):
    n=len(r); p=r.copy(); d=d/np.linalg.norm(d,axis=1)[:,None]; G=[p.copy()]; st=(L/seg)[:,None]
    for k in range(seg):
        d=d+np.array([0,0,-1])*grav+(drift if drift is not None and k<seg*.5 else 0)+(rng.normal(0,wild,(n,3)) if wild else 0); d/=np.linalg.norm(d,axis=1)[:,None]; q=p+d*st
        if col:
            for c,R in COL: 
                u=(q-c)/R; l=np.linalg.norm(u,axis=1)[:,None]; q=np.where(l<1.0,c+u/np.maximum(l,1e-6)*R*1.0,q)
        d=(q-p); d/=np.maximum(np.linalg.norm(d,axis=1)[:,None],1e-9); p=q; G.append(p.copy())
    return np.stack(G,1)
def groom(root,nrm,W,n,G,w,rng,clump=.85,jit=.0015,wave=.004,fly=.05,spread=.006,lenvar=.25,tipw=None):
    """n strands that follow and bunch onto guide curves G[g,k]"""
    seg=G.shape[1]-1; i=rng.integers(0,len(root),n); p=root[i]+rng.normal(0,jit,(n,3)); g=np.concatenate([np.argmin(((c[:,None]-G[None,:,0])**2).sum(-1),1) for c in np.array_split(p,max(1,n//1500))]); rel=G[g]-G[g][:,:1]
    t=np.linspace(0,1,seg+1)[None,:,None]; own=p[:,None]+rel*(1-lenvar*rng.random((n,1,1))); c=clump*np.clip(t*1.5,0,1)**.8; tgt=G[g]+rng.normal(0,spread,(n,1,3))*(1-.6*t); f=rng.random((n,1,1))<fly; c=np.where(f,c*.15,c); C=own*(1-c)+(p[:,None]+rel*(1-lenvar*rng.random((n,1,1)))+ (tgt-own))*c
    ph=rng.uniform(0,6.28,(n,1,3)); gp=(g*2.399)[:,None,None]; C=C+t*wave*(np.sin(t*9+gp+np.array([0,1.6,3.1]))*1.2+.45*np.sin(t*21+ph))+np.where(f,rng.normal(0,.02,(n,1,3))*t**1.5,0)
    T=np.gradient(C,axis=1); sd=np.cross(T,rng.normal(0,1,(n,1,3))); sd/=np.maximum(np.linalg.norm(sd,axis=2)[...,None],1e-9); ww=w*rng.uniform(.6,1.25,(n,1,1))*(1-.80*t**2); V=np.stack([C-sd*ww,C+sd*ww],2).reshape(-1,3); m=2*(seg+1); b=np.arange(n)*m; F=np.concatenate([np.stack([b+2*k,b+2*k+1,b+2*k+3,b+2*k+2],1) for k in range(seg)])
    WW=np.repeat(W[i],m,0)
    if tipw is not None: tt=np.tile(np.repeat(np.linspace(0,1,seg+1),2),n)[:,None]; WW=WW*(1-.45*tt)+tipw[None]*.45*tt
    return V,F,WW,np.repeat(rng.random(n),m),np.tile(np.repeat(np.linspace(0,1,seg+1),2),n)
def strands(root,nrm,W,n,L,w,seg,grav,rng,out=.5,jit=.25,curl=.0):
    """ribbon hair; each strand copies its root's skin weights"""
    i=rng.integers(0,len(root),n); p=root[i]+rng.normal(0,.002,(n,3)); d=nrm[i]*out+rng.normal(0,jit,(n,3)); d/=np.linalg.norm(d,axis=1)[:,None]; l=(L*rng.uniform(.55,1.15,n))[:,None]/seg; sd=np.cross(d,rng.normal(0,1,(n,3))); sd/=np.linalg.norm(sd,axis=1)[:,None]; ph=rng.uniform(0,6.28,(n,3)); V=[]
    for k in range(seg+1):
        ww=w*(1-.85*k/seg); V+=[p-sd*ww,p+sd*ww]; d=d+np.array([0,0,-1])*grav/seg+curl*np.sin(ph+k*1.7); d/=np.linalg.norm(d,axis=1)[:,None]; p=p+d*l
    V=np.stack(V,1).reshape(-1,3); m=2*(seg+1); b=np.arange(n)[:,None]*m; F=np.concatenate([np.stack([b[:,0]+2*k,b[:,0]+2*k+1,b[:,0]+2*k+3,b[:,0]+2*k+2],1) for k in range(seg)]); return V,F,np.repeat(W[i],m,0)
def hairmat(c0,c1,tip=None,rough=.33):
    def fn(n):
        c=n.mix(n.attr('rnd'),c0,c1)
        if tip: c=n.mix(n.math('MULTIPLY',n.math('POWER',n.attr('t'),1.6),.7),c,tip)
        g=n('ShaderNodeBsdfGlossy',Color=n.mix(.5,c,(.55,.42,.30)),Roughness=rough).outputs[0]; d=n('ShaderNodeBsdfDiffuse',Color=c).outputs[0]; tr=n('ShaderNodeBsdfTranslucent',Color=n.scale(c,(2.2,1.9,1.6))).outputs[0]; return n.mixs(.16,n.mixs(.38,d,tr),g)
    return fn
flat3=lambda c,r=.6,m=0.0:(lambda n:n.bsdf(c,r,m))
def merged(name,G,m,arm):
    V=np.concatenate([g[0] for g in G]); off=np.cumsum([0]+[len(g[0]) for g in G]); F=np.concatenate([g[1]+k for g,k in zip(G,off)]); q=mesh(name,V,F,[m],attrs={'rnd':np.concatenate([g[3] for g in G]),'t':np.concatenate([g[4] for g in G])}); skin(q,np.concatenate([g[2] for g in G]),arm); return q
def weights():
    arm=armature(); v0,f0=load(); W0=heat(v0,f0,arm); v,f=load(True); return arm,v0,f0,W0,v,f,transfer(v0,W0,v)

def caveman(q=1.0):
    arm,v0,f0,W0,v,f,W=weights(); v=primitive(v); v0=primitive(v0); nr=normals(v,f); nr0=normals(v0,f0); rng=np.random.default_rng(3); gi=NAMES.index; wk=q**-.45
    def sk(n):
        p=n.obj(); s=n.sep(p); a=n.noise(p,7,4,.65); b=n.noise(p,60,4,.65); pore=n('ShaderNodeTexVoronoi',Vector=n.vmath('ADD',p,n.scale(n.noise(p,90,2,out='Color'),(.004,.004,.004))),Scale=640.0).outputs[0]
        pt=n('ShaderNodeNewGeometry').outputs['Pointiness']; cav=n.rng(pt,.505,.470); ridge=n.rng(pt,.505,.545)
        dirt=n.math('MULTIPLY',n.rng(n.math('ADD',n.noise(p,6.5,4,.75),n.math('MULTIPLY',n.noise(p,31,4,.7),.35)),.62,.86),.80); dirt=n.math('MAXIMUM',dirt,n.math('MULTIPLY',cav,.75))
        c=n.mix(a,(.24,.112,.062),(.40,.215,.130)); c=n.mix(n.math('MULTIPLY',ridge,.35),c,(.50,.25,.16)); fr=n.rng(n('ShaderNodeTexVoronoi',Vector=p,Scale=170.0).outputs[0],.16,.05); c=n.mix(n.math('MULTIPLY',fr,n.math('MULTIPLY',n.rng(a,.45,.6),.5)),c,(.16,.065,.03)); c=n.mix(dirt,c,(.060,.036,.022))
        wz=n.math('MULTIPLY_ADD',n.noise(p,30,3,.6),.012,s[2]); fh=n.math('MULTIPLY',n.rng(s[2],1.605,1.618),n.math('MULTIPLY',n.rng(s[2],1.662,1.648),n.rng(s[1],-.095,-.115))); wr=n.math('MULTIPLY',fh,n.math('POWER',n.math('ABSOLUTE',n.math('SINE',n.math('MULTIPLY',wz,410.0))),.35))
        ey=n('ShaderNodeCombineXYZ',_0=n.math('SUBTRACT',n.math('ABSOLUTE',s[0]),.0329),_1=0.0,_2=n.math('SUBTRACT',s[2],1.5737)).outputs[0]; el=n.vmath('LENGTH',ey); ea=n.math('ARCTAN2',n.sep(ey)[2],n.sep(ey)[0]); crow=n.math('MULTIPLY',n.math('MULTIPLY',n.rng(el,.016,.022),n.rng(el,.040,.028)),n.math('MULTIPLY',n.rng(n.math('ABSOLUTE',ea),.9,.5),n.math('ABSOLUTE',n.math('SINE',n.math('MULTIPLY',ea,8.0))))); bag=n.math('MULTIPLY',n.rng(n.math('ABSOLUTE',n.math('SUBTRACT',el,.0165)),.0045,.0),n.math('MULTIPLY',n.rng(s[1],-.09,-.11),.55)); c=n.mix(bag,c,(.12,.05,.033)); soot=n.math('MULTIPLY',n.rng(n.noise(n.scale(p,(1,1,2.2)),19,4,.75),.50,.66),.62); c=n.mix(n.math('MULTIPLY',soot,n.rng(s[2],1.40,1.50)),c,(.055,.032,.020))
        lip=n.math('MULTIPLY',n.math('MULTIPLY',n.rng(n.math('ABSOLUTE',n.math('SUBTRACT',s[2],1.5015)),.011,.004),n.rng(n.math('ABSOLUTE',s[0]),.030,.018)),n.rng(s[1],-.130,-.140)); c=n.mix(n.math('MULTIPLY',lip,.6),c,(.30,.09,.065))
        vein=n.math('POWER',n.math('SUBTRACT',1.0,n.math('ABSOLUTE',n.math('MULTIPLY_ADD',n.noise(n.scale(p,(1,1,.35)),23,2,.5),2.0,-1.0))),9.0)
        h=n.math('ADD',n.math('MULTIPLY_ADD',wr,2.6,n.math('MULTIPLY',crow,1.8)),n.math('ADD',n.math('MULTIPLY',pore,-.75),n.math('ADD',n.math('MULTIPLY',b,.8),n.math('MULTIPLY',vein,.55)))); ro=n.math('ADD',n.math('MULTIPLY_ADD',b,.30,.24),n.math('MULTIPLY',dirt,.28))
        return n.bsdf(c,ro,0,n.bump(h,.62,.0024),Subsurface_Weight=.16,Subsurface_Radius=(.018,.006,.003),Subsurface_Scale=1.0,Coat_Weight=n.math('MULTIPLY',n.rng(a,.4,.7),.22),Coat_Roughness=.28)
    o=mesh('body',v,f,[mat('skin',sk,False)]); skin(o,W,arm); x,y,z=v0.T; H=np.zeros(len(NAMES)); H[gi('chest')]=1; N=lambda k:max(200,int(k*q))
    sc=((z>1.560)&(y>-.070+.55*np.clip(1.645-z,0,1)*0)&~((abs(x)>.072)&(z<1.605)&(y<-.015)))|((z>1.668)&(y>-.105))|((z>1.625)&(y>-.095)&(abs(x)>.045))|((z>1.475)&(z<=1.560)&(y>.0)&(abs(x)<.066))
    R,Nn=v0[sc],nr0[sc]; k=rng.choice(len(R),min(950,len(R)),False); fr=np.clip((-R[k][:,1]-.0)/.09,0,1)[:,None]; sg=np.where(abs(R[k][:,:1])<.004,rng.choice([-1,1],(len(k),1)),np.sign(R[k][:,:1]))
    d0=Nn[k]*.75+np.concatenate([sg*(.42*fr+.05),.60*fr+.08,np.zeros((len(k),1))],1)+rng.normal(0,.22,(len(k),3)); L=rng.uniform(.17,.34,len(k)); GD=guides(R[k],d0,L,14,.34,True,np.concatenate([sg*.05*fr,.07*fr,0*fr],1),rng,.09)
    G=[groom(R,Nn,W0[sc],N(46000),GD,.00026*wk,rng,.90,.0016,.0065,.05,.0050,.30,H)]
    be=((z>1.450)&(z<1.527)&(y<-.035)&(abs(x)<.082)&~((z>1.488)&(abs(x)<.034)&(y<-.118)&(z<1.512))&~((z>1.500)&(abs(x)<.058)&(abs(x)>.036)&(y<-.10)))|((abs(z-1.519)<.0065)&(abs(x)<.034)&(y<-.13))|((abs(x)>.066)&(z>1.49)&(z<1.58)&(y>-.075)&(y<-.035))
    R,Nn=v0[be],nr0[be]; k=rng.choice(len(R),min(420,len(R)),False); lb=np.where(R[k][:,2]>1.512,.030,np.where(R[k][:,2]>1.49,.055,.115))*rng.uniform(.65,1.2,len(k)); GD=guides(R[k],Nn[k]*.75+np.array([0,-.05,-.45])+rng.normal(0,.22,(len(k),3)),lb,8,.24,False,None,rng,.13); G.append(groom(R,Nn,W0[be],N(17000),GD,.00023*wk,rng,.72,.0012,.0060,.08,.0030,.35))
    br=(abs(z-(1.5985-.10*np.maximum(0,abs(x)-.035)))<.0042)&(y<-.105)&(abs(x)>.013)&(abs(x)<.058); R,Nn=v0[br],nr0[br]; GD=guides(R,Nn*.35+np.stack([np.sign(R[:,0]),0*R[:,0],.10+0*R[:,0]],1)+rng.normal(0,.15,(len(R),3)),np.full(len(R),.012),4,.03,False,None,rng); G.append(groom(R,Nn,W0[br],N(620),GD,.00013,rng,.3,.0012,.0006,.02,.001))
    merged('hair',G,mat('hair',hairmat((.018,.009,.005),(.075,.038,.018),(.20,.105,.048)),False),arm)
    lids=[]
    for s_ in(1,-1):
        for up in(1,0):
            t=np.linspace(-1,1,46 if up else 26); px=s_*.0329+t*.0125; pz=1.5737+(.0052 if up else -.0045)*(1-t*t)-.0004; py=-.1218-np.sqrt(np.maximum(.0124**2-(px-s_*.0329)**2*.75-(pz-1.5737)**2,1e-7))-.0004; lids+=[((a,b,c),(a+ (a-s_*.0329)*.25,b-(.0062 if up else .0035),c+(.0045 if up else -.0022))) for a,b,c in zip(px,py,pz)]
    g=Geo(); [g.add(*tube([a,((a[0]+b[0])/2,(a[1]+b[1])/2-.0004,(a[2]+b[2])/2-.0012),b],[.00022,.00016,.00004],4)) for a,b in lids]; hw=lambda n: np.tile(np.eye(len(NAMES))[gi('head')],(n,1)); l=g.obj('lash',[mat('lash',flat3((.012,.007,.005),.4),False)]); skin(l,hw(g.n),arm)
    def eye(n):
        p=n.obj(); dv=n('ShaderNodeAttribute',dict(attribute_name='ga')).outputs['Fac']; an=n('ShaderNodeAttribute',dict(attribute_name='gt')).outputs['Fac']; ir=n.noise(n('ShaderNodeCombineXYZ',_0=n.math('MULTIPLY',an,9.0),_1=n.math('MULTIPLY',dv,2.0)).outputs[0],2.0,3,.7); vn=n.math('POWER',n.math('SUBTRACT',1.0,n.math('ABSOLUTE',n.math('MULTIPLY_ADD',n.noise(p,260,3,.6),2.0,-1.0))),10.0)
        sc_=n.mix(n.math('MULTIPLY',vn,.55),n.mix(n.rng(dv,.55,1.15),(.62,.56,.48),(.45,.24,.17)),(.45,.07,.04)); i_=n.mix(ir,(.020,.009,.004),(.145,.062,.020)); c=n.mix(n.rng(dv,.455,.505),i_,sc_); c=n.mix(n.math('MULTIPLY',n.rng(n.math('ABSOLUTE',n.math('SUBTRACT',dv,.465)),.05,.0),.8),c,(.02,.012,.008)); c=n.mix(n.rng(dv,.215,.235),(.001,.001,.001),c); return n.bsdf(c,.35,0,Coat_Weight=1.0,Coat_Roughness=.015,Coat_IOR=1.45)
    e,ef=ico(5); gz=np.array([0,-1,.04]); gz/=np.linalg.norm(gz); g=Geo(); ga=np.arccos(np.clip(e@gz,-1,1)); [g.add([tuple(k_*.0121*(1+.035*np.exp(-(a_/.35)**2))+np.array([s_*.0329,-.1216,1.5737])) for k_,a_ in zip(e,ga)],ef) for s_ in(1,-1)]; E=g.obj('eyes',[mat('eye',eye,False)]); E.data.attributes.new('ga','FLOAT','POINT').data.foreach_set('value',np.tile(ga,2).astype(np.float32)); E.data.attributes.new('gt','FLOAT','POINT').data.foreach_set('value',np.tile(np.arctan2(e[:,2],e[:,0]),2).astype(np.float32)); skin(E,hw(g.n),arm)
    # body hair: fine, lying along the limb
    B=[]; lim=sum(W0[:,gi(b)] for b in('fa.L','fa.R','sk.L','sk.R'))>.55
    for mk,n_,ln in((lim,16000,.017),((z>1.17)&(z<1.36)&(y<-.05)&(abs(x)<.13),5200,.020)):
        R,Nn=v0[mk],nr0[mk]; k=rng.choice(len(R),min(1500,len(R)),False); GD=guides(R[k],Nn[k]*.40+np.array([0,.1,-.8])+rng.normal(0,.25,(len(k),3)),np.full(len(k),ln),4,.12,False,None,rng,.1); B.append(groom(R,Nn,W0[mk],N(n_),GD,.000085*wk,rng,.25,.0015,.0012,.02,.002,.5))
    merged('bodyhair',B,mat('bh',hairmat((.02,.010,.006),(.09,.045,.022)),False),arm)
    # hide wrap + shoulder pelt with clumped fur
    hide=mat('hide',lambda n:n.bsdf(n.mix(n.noise(n.obj(),14,4),(.04,.022,.011),(.13,.072,.036)),.85,0,n.bump(n.noise(n.obj(),40,4),.7,.01)),False); nn,mm=96,20; V=[];w=[]
    for i in range(mm):
        t=i/(mm-1); zz=1.0-.37*t
        for k in range(nn):
            a=k/nn*2*math.pi; hem=(.075*mn.noise(Vector((math.cos(a)*2.6,math.sin(a)*2.6,0)))+.030*mn.noise(Vector((math.cos(a)*9,math.sin(a)*9,3))))*t; R=1+.09*t+.045*mn.noise(Vector((math.cos(a)*3.5,math.sin(a)*3.5,t*2.5)))*smooth(0,.4,t); V.append(((.170+.034*smooth(0,.5,t))*R*math.cos(a),-.018+(.133+.030*smooth(0,.4,t))*R*math.sin(a),zz+hem+.02*math.cos(a-.6)*(1-t))); q_=np.zeros(len(NAMES)); s_=smooth(-.10,.10,V[-1][0]); b=.62*smooth(.15,.9,t); q_[gi('hips')]=1-b; q_[gi('th.L')]=b*s_; q_[gi('th.R')]=b*(1-s_); w.append(q_)
    V=np.array(V); w=np.array(w); F=[(i*nn+k,i*nn+(k+1)%nn,(i+1)*nn+(k+1)%nn,(i+1)*nn+k) for i in range(mm-1) for k in range(nn)]; o=mesh('wrap',V,F,[hide]); o.modifiers.new('s','SOLIDIFY').thickness=.008; skin(o,w,arm); nv=np.stack([V[:,0],V[:,1]+.018,V[:,2]*0],1); nv/=np.linalg.norm(nv,axis=1)[:,None]
    s_=x*.765-(z-1.19)*.644; band=(abs(s_)<.092+.022*np.sin(z*37+x*20))&(abs(x)<.215)&(z>.95); idx=-np.ones(len(v0),int); idx[band]=np.arange(band.sum()); BF=[tuple(idx[list(q_)]) for q_ in f0 if band[list(q_)].all()]; BV=v0[band]+nr0[band]*.013; o=mesh('pelt',BV,BF,[hide]); skin(o,W0[band],arm); FU=[]
    for R,Nn,Wt,ng,n_,ln in((V,nv,w,1500,52000,.062),(BV,nr0[band],W0[band],1100,36000,.055)):
        k=rng.integers(0,len(R),ng); rt=R[k]+rng.normal(0,.007,(ng,3))*np.array([1,1,1]); GD=guides(rt,Nn[k]*.62+np.array([0,0,-.35])+rng.normal(0,.28,(ng,3)),ln*rng.uniform(.6,1.25,ng),7,.17,False,None,rng,.12); FU.append(groom(R,Nn,Wt,N(n_),GD,.00030*wk,rng,.86,.0045,.0040,.06,.0040,.35))
    merged('furs',FU,mat('fur',hairmat((.040,.020,.010),(.20,.110,.052),(.42,.27,.145),.45),False),arm)
    g=Geo(); a=np.linspace(0,2*math.pi,60); g.add(*tube([(.178*math.cos(t),-.018+.140*math.sin(t),.985+.02*math.cos(t-.6)) for t in a],.0085,8)); 
    for i in range(9): t=-1.9+i*.085; c=(.118*math.cos(t)*1.0,-.045+.098*math.sin(t),1.392-.050*math.cos((i-4)/4*1.2)); g.add(*tube([c,(c[0]*1.02,c[1]-.010,c[2]-.020),(c[0]*1.03,c[1]-.008,c[2]-(.042 if i%2 else .032))],[.0055,.0048,.0008],8),m=1)
    g.add(*tube([(.118*math.cos(t),-.045+.098*math.sin(t),1.400-.050*math.sin(-t)*max(0,math.sin(-t))) for t in np.linspace(-math.pi,math.pi,60)],.0022,6)); o=g.obj('trim',[mat('cord',flat3((.055,.026,.012),.7),False),mat('tooth',lambda n:n.bsdf(n.mix(n.noise(n.obj(),70,4),(.62,.52,.36),(.34,.24,.13)),.32,0),False)]); w=np.zeros((g.n,len(NAMES))); zz=g.V()[:,2]; w[zz<1.2,gi('hips')]=1; w[zz>=1.2,gi('chest')]=1; skin(o,w,arm); return arm

def astronaut():
    arm,v0,f0,W0,v,f,W=weights(); nr=normals(v,f); gi=NAMES.index; F4=np.array([q if len(q)==4 else (*q,q[-1]) for q in f]); E=np.concatenate([F4[:,[0,1]],F4[:,[1,2]],F4[:,[2,3]],F4[:,[3,0]]]); E=np.concatenate([E,E[:,::-1]]); cnt=np.maximum(np.bincount(E[:,0],minlength=len(v)),1)[:,None]
    avg=lambda u:np.stack([np.bincount(E[:,0],u[E[:,1],k],len(v)) for k in range(3)],1)/cnt
    hand=np.clip(W[:,HAND].sum(1),0,1); foot=W[:,gi('fo.L')]+W[:,gi('fo.R')]; u=v+nr*(.027*(1-.78*hand)-.004*foot)[:,None]; rel=(1-.93*hand)[:,None]
    for _ in range(85): u=u*(1-.7*rel)+avg(u)*.7*rel
    n2=normals(u,f); u=u+n2*(.012*(1-hand)+.0035*hand)[:,None]; X,Y,Z=u.T; ax=np.abs(X); armm=(W[:,[gi(b) for b in('ua.L','ua.R','fa.L','fa.R')]].sum(1)>.5)
    # modelled folds: sharp ridges ringing each joint, drapes between them
    jn=np.exp(-((Z-.47)/.075)**2)*(~armm)+np.exp(-((Z-1.075)/.065)**2)*armm+.8*np.exp(-((Z-1.03)/.06)**2)*(~armm)+.7*np.exp(-((Z-.84)/.05)**2)*(~armm)+.8*np.exp(-((Z-.17)/.05)**2)*(~armm)+.6*np.exp(-((Z-1.30)/.05)**2)*armm; jn=np.clip(jn,0,1)
    P=np.stack([X*7+3*np.sign(X),Y*7,Z*27+4*Y*np.sign(X)],1); r1=np.array([1-abs(mn.noise(Vector(q)))*2 for q in P]); P2=np.stack([X*15,Y*15,Z*38],1); r2=np.array([1-abs(mn.noise(Vector(q)))*2 for q in P2]); P3=np.stack([X*9,Y*9,Z*4.5],1); r3=np.array([mn.noise(Vector(q)) for q in P3])
    sfold=lambda r:np.clip(r,0,1)**2.2; u=u+n2*((sfold(r1)*(.0035+.0125*jn)+sfold(r2)*(.0012+.0045*jn)+r3*.0050)*(1-hand)*(1-foot)-.004*jn*(1-hand))[:,None]
    keep=[q for q in f if u[q[0],2]<1.452 or abs(u[q[0],0])>.12]
    def suit(n):
        p=n.obj(); s=n.sep(p); a=n.noise(p,6,4,.7); wv=n.math('MULTIPLY',n.math('SINE',n.math('MULTIPLY',s[2],2600.0)),n.math('SINE',n.math('MULTIPLY',n.math('ADD',s[0],s[1]),2600.0))); pt=n('ShaderNodeNewGeometry').outputs['Pointiness']; cav=n.rng(pt,.50,.455); ed=n.rng(pt,.51,.56)
        c=n.mix(n.rng(a,.35,.75),(.70,.69,.66),(.50,.48,.45)); c=n.mix(n.math('MULTIPLY',cav,.75),c,(.20,.15,.125)); dst=n.math('MULTIPLY',n.rng(n.math('ADD',s[2],n.math('MULTIPLY',a,-.75)),.42,-.30),.92); c=n.mix(dst,c,(.33,.150,.085)); c=n.mix(n.math('MULTIPLY',n.rng(n.noise(p,17,4,.8),.60,.74),.55),c,(.30,.155,.10)); c=n.mix(n.math('MULTIPLY',ed,.25),c,(.85,.83,.80))
        for z0 in(.300,.655,1.10): k=n.rng(n.math('ABSOLUTE',n.math('SUBTRACT',s[2],z0)),.0028,.0015,smooth=False); c=n.mix(n.math('MULTIPLY',k,.7),c,(.12,.10,.09))
        bd=n.math('MULTIPLY',n.rng(n.math('ABSOLUTE',n.math('SUBTRACT',s[2],.690)),.0175,.0165,smooth=False),n.math('GREATER_THAN',.27,n.math('ABSOLUTE',s[0]))); c=n.mix(n.math('MULTIPLY',bd,.85),c,(.50,.055,.02)); gl=n.attr('hd'); c=n.mix(gl,c,n.mix(n.noise(p,40,4),(.10,.10,.105),(.21,.19,.18)))
        return n.bsdf(c,.80,0,n.bump(n.math('MULTIPLY_ADD',wv,.18,n.math('MULTIPLY',n.noise(p,70,4,.7),1.0)),.50,.0032),Sheen_Weight=.25,Sheen_Roughness=.4)
    o=mesh('suit',u,keep,[mat('suit',suit,False)],attrs={'hd':np.clip((hand-.45)*8,0,1)}); skin(o,W,arm)
    def hard(col,ro=.32):
        def fn(n): p=n.obj(); a=n.noise(p,11,4,.75); pt=n('ShaderNodeNewGeometry').outputs['Pointiness']; sc_=n.rng(n.noise(n.scale(p,(20,20,90)),3.0,4,.8),.66,.70); c=n.mix(n.rng(a,.42,.72),col,tuple(k*.62 for k in col)); c=n.mix(n.math('MULTIPLY',sc_,.5),c,(.28,.24,.22)); c=n.mix(n.math('MULTIPLY',n.rng(pt,.50,.46),.7),c,(.10,.075,.06)); c=n.mix(n.math('MULTIPLY',n.rng(n.noise(p,5,4,.75),.52,.72),.45),c,(.36,.19,.12)); return n.bsdf(c,n.math('MULTIPLY_ADD',a,.35,ro-.12),0,n.bump(n.noise(p,190,3),.12,.001),Coat_Weight=.25,Coat_Roughness=.2)
        return fn
    def visor(n): p=n.obj(); sm=n.noise(p,9,4,.8); return n.bsdf(n.mix(n.rng(sm,.45,.75),(.90,.50,.15),(.62,.34,.11)),n.math('MULTIPLY',n.rng(sm,.50,.8),.16),1.0,n.bump(n.noise(p,3,2),.015,.01),Coat_Weight=.6,Coat_Roughness=.02)
    ms=[mat('hard',hard((.70,.69,.67)),False),mat('met',lambda n:n.bsdf((.50,.50,.52),n.math('MULTIPLY_ADD',n.noise(n.obj(),40,4),.3,.18),1.0),False),mat('vis',visor,False),mat('blk',lambda n:n.bsdf(n.mix(n.noise(n.obj(),30,4),(.018,.018,.02),(.06,.052,.048)),.55,0,n.bump(n.noise(n.obj(),160,3),.3,.002)),False),mat('orr',hard((.50,.075,.022),.42),False),mat('hl',lambda n:n.emit((.8,.92,1),18.0),False),mat('cy',lambda n:n.emit((.12,.7,1),3.2),False),mat('cloth',lambda n:n.bsdf(n.mix(n.noise(n.obj(),13,4,.75),(.56,.54,.51),(.30,.22,.18)),.85,0,n.bump(n.noise(n.obj(),55,4,.7),.7,.006)),False)]
    g=Geo(); tag=[]
    def add(vf,m,b,smooth=True,M=None): n0=g.n; g.add(vf[0],vf[1],m=m,smooth=smooth,M=M); tag.append((n0,g.n,b))
    e,ef=ico(6); C=np.array([0,-.045,1.590]); add(([tuple(q*np.array([.148,.160,.158])+C) for q in e],ef),0,'head'); add(([tuple(q*np.array([.132,.146,.108])+C+np.array([0,-.031,.002])) for q in e],ef),2,'head'); a=np.linspace(0,2*math.pi,73); vr=lambda r,yo,rad,m,sx=.1335,sz=.111: add(tube([(sx*r*math.cos(t),-.098-yo-.030*math.cos(t)**2*-1*0+.045*abs(math.cos(t))**3-.028*(1-abs(math.cos(t))**3)*0,1.592+sz*r*math.sin(t)) for t in a],rad,8),m,'head')
    vr(1.0,.0,.0105,0); vr(1.075,-.012,.006,3)
    add(tube([(.128*math.cos(t),-.018+.134*math.sin(t),1.462) for t in a],.012,10),1,'chest'); add(tube([(.137*math.cos(t),-.016+.143*math.sin(t),1.443) for t in a],.016,10),0,'chest'); [add(tube([(.142*math.cos(t),-.016+.148*math.sin(t),1.452),(.150*math.cos(t),-.016+.156*math.sin(t),1.452)],.008,8),1,'chest') for t in np.linspace(0,6.28,13)[:-1]]
    for s in(1,-1):
        add(rbox((s*.146,-.055,1.600),(.030,.085,.090)),0,'head'); add(rbox((s*.160,-.055,1.600),(.010,.050,.055)),3,'head'); add(rbox((s*.128,-.108,1.695),(.040,.055,.032)),3,'head'); add(rbox((s*.128,-.137,1.695),(.030,.006,.021)),5,'head')
    add(tube([(-.12,.06,1.70),(-.125,.075,1.86)],[.004,.0015],8),3,'head')
    # life-support pack
    add(rbox((0,.205,1.215),(.40,.17,.58),3),0,'chest'); add(rbox((0,.215,1.515),(.33,.13,.11)),0,'chest'); add(rbox((0,.300,1.33),(.30,.030,.24)),7,'chest'); [add(rbox((s*.205,.205,1.17),(.050,.12,.42)),0,'chest') for s in(1,-1)]; [add(tube([(s*.10,.315,.97),(s*.10,.315,1.16)],.040,16),4 if s>0 else 1,'chest') for s in(1,-1)]; [add(tube([(-.13+.26*0,.318,1.24+.03*i),(.13,.318,1.24+.03*i)],.0035,6),3,'chest') for i in range(6)]; add(rbox((.10,.312,1.47),(.07,.02,.03)),6,'chest'); [add(rbox((-.12+.05*i,.290,1.515),(.030,.012,.030)),[3,1,4][i],'chest') for i in range(3)]
    # chest console, knobs, hoses, straps, belt pouches
    add(rbox((0,-.166,1.205),(.235,.070,.150),3),0,'chest'); add(rbox((0,-.202,1.215),(.205,.008,.105)),3,'chest'); add(rbox((-.045,-.207,1.235),(.085,.004,.040)),6,'chest')
    for i in range(3): add(tube([(.028+.030*i,-.200,1.238),(.028+.030*i,-.222,1.238)],.0105,14),[1,1,4][i],'chest')
    for i in range(5): add(tube([(-.080+.040*i,-.200,1.188),(-.080+.040*i,-.213,1.188)],.0060,10),[4,1,1,3,1][i],'chest')
    def hose(pts,r,m,b):
        q=np.array(pts,float); t=np.linspace(0,1,64); k=np.linspace(0,1,len(q)); from numpy.polynomial import polynomial as Po; cc=[np.polyfit(k,q[:,i],min(3,len(q)-1)) for i in range(3)]; pp=np.stack([np.polyval(c,t) for c in cc],1); add(tube(pp,[r*(1+.16*(i%2)) for i in range(64)],10),m,b)
    for s in(1,-1): hose([(s*.090,-.195,1.165),(s*.175,-.200,1.09),(s*.235,-.06,1.06),(s*.200,.150,1.08)],.0145,3,'chest'); hose([(s*.105,-.150,1.275),(s*.165,-.115,1.36),(s*.150,.04,1.425),(s*.12,.17,1.40)],.014,7,'chest'); add(tube([(s*.090,-.200,1.165),(s*.090,-.180,1.178)],.019,14),1,'chest')
    g_=[(.180+.0*t,0) for t in a]; add(tube([(.188*math.cos(t),-.022+.150*math.sin(t),.985) for t in a],.016,8),7,'hips'); add(rbox((0,-.176,.985),(.060,.020,.045)),1,'hips'); [add(rbox((s*.125,-.140,.965),(.080,.055,.085)),7,'hips') for s in(1,-1)]; [add(rbox((s*.125,-.170,.985),(.030,.006,.014)),1,'hips') for s in(1,-1)]
    def ring(b,p,q,t,r,m,w_=.009): P_,Q=Vector(J[p]),Vector(J[q]); d=(Q-P_).normalized(); c=P_.lerp(Q,t); x_=d.orthogonal().normalized(); y_=d.cross(x_); add(tube([c+(x_*math.cos(k)+y_*math.sin(k))*r for k in a],w_,8),m,b)
    for s in('.L','.R'):
        k=1 if s=='.L' else -1; ring('fa'+s,'fa'+s,'ha'+s,.86,.049,1,.008); ring('fa'+s,'fa'+s,'ha'+s,.79,.053,4,.007); ring('ua'+s,'ua'+s,'fa'+s,.33,.088,4,.008); ring('sk'+s,'sk'+s,'fo'+s,.70,.076,3,.010); ring('sk'+s,'sk'+s,'fo'+s,.64,.079,7,.012); fx,fy,fz=J['fo'+s]; M=Matrix.Translation((fx+k*.012,-.018,0))@Matrix.Rotation(k*.20,4,'Z'); add(rbox((0,0,.016),(.128,.315,.034)),3,'fo'+s,M=M); add(rbox((0,-.004,.062),(.120,.292,.088)),7,'fo'+s,M=M); add(rbox((0,-.085,.082),(.100,.12,.055)),7,'fo'+s,M=M); [add(rbox((0,-.13+.030*i,.005),(.134,.012,.022)),3,'fo'+s,M=M) for i in range(10)]; add(rbox((0,-.03,.103),(.126,.028,.012)),3,'fo'+s,M=M)
        kx,ky,kz=J['sk'+s]; add(rbox((kx,-.088,kz+.005),(.115,.045,.135)),7,'sk'+s); add(rbox((kx+k*.095,-.01,.70),(.040,.115,.150)),7,'th'+s); add(rbox((kx+k*.112,-.01,.755),(.015,.120,.045)),7,'th'+s); hx,hy,hz=[(J['fa'+s][i]*.35+J['ha'+s][i]*.65) for i in range(3)]; add(rbox((hx+k*.045,hy-.022,hz),(.028,.060,.085)),0,'fa'+s); add(rbox((hx+k*.060,hy-.026,hz),(.006,.044,.055)),6,'fa'+s)
    q=g.obj('gear',ms); w=np.zeros((g.n,len(NAMES))); [w.__setitem__((slice(a0,a1),gi(b)),1) for a0,a1,b in tag]; skin(q,w,arm); return arm
def rbox(c,s,r=.22,n=5):
    """superellipsoid block: softly rounded"""
    e,f=ico(4); p=np.sign(e)*np.abs(e)**.38; p/=np.maximum(np.abs(p).max(0),1e-9); return p*np.array(s)/2+np.array(c),f

# ---------------------------------------------------------------- performance: world X forward, Y left, Z up
POSE={ # euler: (roll about fwd, lean fwd, yaw left) deg for torso; dirs for limbs
 'look':dict(hips=(0,2,0),spine=(0,4,-2),chest=(0,5,-4),neck=(0,14,-6),head=(0,16,-14),ua_R=(.30,-.42,-.86),fa_R=(.80,.10,.42),ha_R=(.85,.12,.5),ua_L=(-.12,.30,-.95),fa_L=(.25,.14,-.95),th_L=(.24,.16,-.95),sk_L=(-.06,.05,-1),th_R=(-.12,-.18,-.97),sk_R=(-.30,-.05,-.95)),
 'set':dict(hips=(0,4,-24),spine=(0,2,-14),chest=(0,0,-14),neck=(0,2,22),head=(0,-3,24),ua_R=(-.45,-.62,-.55),fa_R=(.30,-.55,.72),ha_R=(.2,-.4,.9),ua_L=(.62,.35,-.45),fa_L=(.85,.05,.25),th_L=(.45,.14,-.87),sk_L=(.02,.05,-1),th_R=(-.18,-.22,-.95),sk_R=(-.48,-.05,-.87)),
 'wind':dict(hips=(4,-8,-46),spine=(0,-9,-16),chest=(4,-8,-18),neck=(0,4,36),head=(0,2,38),ua_R=(-.80,-.48,.26),fa_R=(-.50,-.05,.86),ha_R=(-.72,.1,.65),ua_L=(.80,.30,.42),fa_L=(.92,.05,.40),th_L=(.66,.10,-.74),sk_L=(.16,.04,-.98),th_R=(-.10,-.18,-.97),sk_R=(-.62,-.08,-.78)),
 'whip':dict(hips=(0,2,-8),spine=(-6,4,8),chest=(-8,4,14),neck=(0,4,-6),head=(0,2,-6),ua_R=(-.02,-.86,.50),fa_R=(-.66,-.38,.62),ha_R=(-.92,-.1,.35),ua_L=(.35,.75,.10),fa_L=(.55,.35,-.4),th_L=(.52,.08,-.84),sk_L=(-.10,.04,-1),th_R=(-.36,-.12,-.92),sk_R=(-.72,-.06,-.68)),
 'release':dict(hips=(0,10,14),spine=(-6,11,12),chest=(-8,12,18),neck=(0,-10,-22),head=(0,-12,-20),ua_R=(.60,-.52,.60),fa_R=(.86,-.12,.48),ha_R=(.98,0,.05),ua_L=(-.30,.72,-.5),fa_L=(.10,.45,-.85),th_L=(.48,.08,-.87),sk_L=(-.16,.04,-.98),th_R=(-.55,-.10,-.82),sk_R=(-.80,-.05,-.58)),
 'follow':dict(hips=(0,22,24),spine=(0,17,14),chest=(-4,16,22),neck=(0,-20,-30),head=(0,-22,-26),ua_R=(.80,.14,-.40),fa_R=(.62,.55,-.62),ha_R=(.4,.6,-.7),ua_L=(-.72,.42,-.35),fa_L=(-.50,.22,-.80),th_L=(.46,.06,-.88),sk_L=(-.26,.04,-.96),th_R=(-.66,-.08,-.74),sk_R=(-.90,0,-.42))}
def perform(arm,keys,loc,scale,frames,grip=1.0,yaw=0.0,release=None):
    """keys [(frame,pose)] eased; bakes FK. Returns {frame: (hand pos, hand quat)}"""
    from mathutils import Quaternion,Euler
    arm.rotation_mode='QUATERNION'; B=Quaternion((0,0,1),math.pi/2+yaw); arm.rotation_quaternion=B; arm.scale=(scale,)*3; C=Quaternion((0,0,1),math.pi/2); Ci=C.inverted(); R={}; H={}; T={}
    for n,h,t,p in BONES: b=arm.data.bones[n]; R[n]=b.matrix_local.to_quaternion(); arm.pose.bones[n].rotation_mode='QUATERNION'
    out={}; prev={}
    def ev(fr):
        i=max([k for k in range(len(keys)) if keys[k][0]<=fr] or [0]); j=min(i+1,len(keys)-1); a,b=POSE[keys[i][1]],POSE[keys[j][1]]; u=0 if i==j else (fr-keys[i][0])/(keys[j][0]-keys[i][0]); e=keys[j][2] if len(keys[j])>2 else 's'; u=min(1,max(0,u)); u=u*u*(3-2*u) if e=='s' else u**1.6 if e=='in' else 1-(1-u)**2 if e=='out' else u; r={}
        for k in a: va,vb=np.array(a[k],float),np.array(b[k],float); q=va*(1-u)+vb*u; r[k]=q if k in('hips','spine','chest','neck','head') else q/np.linalg.norm(q)
        return r
    def fk(fr):
        P=ev(fr); D={}; pos={}
        wob=lambda s: 1.2*mn.noise(Vector((fr*.035,s,2.2)))
        for n,h,t,p in BONES:
            Dp=D[p] if p else Quaternion(); key=n.replace('.','_')
            if key in P:
                if len(P[key]) and n in('hips','spine','chest','neck','head'): r,l,y=P[key]; Q=Euler((math.radians(r+wob(1)),math.radians(l+wob(2)),math.radians(y+wob(3)))).to_quaternion(); D[n]=(Ci@Q@C)@Dp
                else: tg=Ci@Vector(P[key]); d0=Dp@(Vector(J[t])-Vector(J[h])); D[n]=d0.rotation_difference(tg)@Dp
            elif n[:2] in FINGERS:
                rt=n.endswith('.R'); g=grip if rt else .38
                if rt and release is not None: g=grip*(1-smooth(release-1,release+2,fr))+.15
                d=(Vector(J[t])-Vector(J[h])).normalized(); nrm=Vector((1 if rt else -1,0,-.12)); ax=Dp@(d.cross(nrm).normalized()); D[n]=Quaternion(ax,math.radians(CURL[n[:2]][int(n[2])])*g)@Dp
            elif n.startswith('fo'): D[n]=Quaternion(Dp).slerp(Quaternion(),.85)
            else: D[n]=Dp.copy()
            pos[n]=(pos[p]+D[p]@(Vector(J[h])-Vector(J[[b[1] for b in BONES if b[0]==p][0]]))) if p else Vector(J[h])
        return D,pos
    D0,p0=fk(frames[0]); base=None
    for fr in frames:
        D,pos=fk(fr); lf=pos['fo.L']; off=Vector((J['fo.L'][0],J['fo.L'][1],J['fo.L'][2]))-lf; low=min(pos['fo.L'].z,pos['fo.R'].z)
        for n,h,t,p in BONES:
            pb=arm.pose.bones[n]; Dp=D[p] if p else Quaternion(); q=R[n].inverted()@Dp.inverted()@D[n]@R[n]
            if n in prev and prev[n].dot(q)<0: q=-q
            prev[n]=q; pb.rotation_quaternion=q; pb.keyframe_insert('rotation_quaternion',frame=fr)
            if n=='hips': pb.location=R[n].inverted()@off; pb.keyframe_insert('location',frame=fr)
        hd=D['ha.R']; w=B@((pos['ha.R']+off+hd@(Vector((-.364,-.110,.788))-Vector(J['ha.R'])))*scale)+Vector(loc); out[fr]=(w,B@hd); HEAD[fr]=B@((pos['head']+off+D['head']@(Vector((0,-.09,1.575))-Vector(J['head'])))*scale)+Vector(loc)
    arm.location=loc; return out
