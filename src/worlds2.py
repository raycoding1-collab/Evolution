from worlds import *
import lib, timeline as TL, scans as SC
SRC=os.environ.get('PLANET','') if (os:=__import__('os')) else ''

# ================================================================== golden cloudscape: airship, biplanes, then the V2 climbs out
def airship(ms):
    g=Geo(); L=26; us=np.linspace(0,1,70); r=3.3*np.sin(np.pi*np.clip(us,1e-3,1-1e-3)**.86)**.62
    g.add(*revolve((us-.5)*L,r,72,True,lambda x,t:1+.018*abs(math.sin(t*12))),m=0)
    for k in range(4): g.add(*wing([((-7.2,0,1.6),4.6,(0,1,0)),((-9.0,0,4.4),2.6,(0,1,0))],.05),m=1,M=Matrix.Rotation(k*math.pi/2+.0,4,'X'))
    g.add(*box((4,0,-3.65),(5.2,1.3,1.1)),m=2,smooth=False); [g.add(*box((2+i*.6,s*.67,-3.55),(.38,.05,.45)),m=3,smooth=False) for i in range(8) for s in(1,-1)]
    for x in(-3.5,1): 
        for s in(1,-1): g.add(*revolve(np.linspace(-1,1,14)+x,.38*np.sqrt(1-np.linspace(-.97,.97,14)**2),16),m=2,M=Matrix.Translation((0,s*2.9,-2.4))); g.add(*tube([(x,s*2.9,-2.4),(x,s*1.9,-2.2)],.06,5),m=2); g.add(*box((x-1.1,s*2.9,-2.4),(.05,.12,2.0)),m=2,smooth=False)
    return g.obj('airship',ms)
def biplane(ms):
    g=Geo(); us=np.linspace(0,1,40); r=np.interp(us,[0,.1,.55,.85,.93,1],[.05,.10,.30,.34,.33,.12]); g.add(*revolve((us-.5)*3.6,r,28),m=0)
    for z,x in((.62,.75),(-.28,.55)): 
        for s in(1,-1): g.add(*wing([((x,0,z),.85,(0,0,1)),((x,s*2.3,z+.06),.85,(0,0,1)),((x-.1,s*2.6,z+.07),.55,(0,0,1))],.09),m=1)
    for s in(1,-1):
        for y in(.45,1.7): [g.add(*tube([(x,s*y,-.25),(x+.15,s*y,.64)],.025,6),m=2) for x in(.40,-.1)]
        g.add(*wing([((-1.3,0,.08),.6,(0,0,1)),((-1.35,s*.9,.08),.45,(0,0,1))],.07),m=1); g.add(*tube([(.55,s*.2,-.3),(.6,s*.55,-.85)],.03,6),m=2); a=np.linspace(0,6.283,20); g.add(*tube([(.6+.24*math.cos(t),s*.58,-.86+.24*math.sin(t)) for t in a],.055,6),m=2)
    g.add(*wing([((-1.35,0,.05),.55,(0,1,0)),((-1.42,0,.72),.42,(0,1,0))],.08),m=0); v,f=ico(3); g.add([(q[0]*.13-.25,q[1]*.13,q[2]*.15+.42) for q in v],f,m=2)
    t=np.linspace(0,6.283,33)[:-1]; g.add([(1.86,0,0)]+[(1.86,.95*math.cos(a),.95*math.sin(a)) for a in t],[(0,i+1,(i+1)%32+1) for i in range(32)],m=3)
    return g.obj('biplane',ms)
def clouds():
    s=bpy.context.scene; rot=1.35; el=.17; sd=Vector((math.cos(el)*math.cos(rot),math.cos(el)*math.sin(rot),math.sin(el)))
    SC.photosky(s,'evening_road_01_puresky',rot,.95,8.0,(1,.66,.36),D=520,H=70,z0=-34,tint=(1.06,1.0,.98),haze=(1.10,1.0,.95),hz=1.0,elev=.17,fogh=.02,lift=.05); X0=16.6*24; rr=np.random.default_rng(11)
    def side(x,y): return 1 if math.atan2(y+6,x-(X0+80))>rot-.05 else -1        # which side of the cloud the sun is on
    P=[];S_=[];I=[]
    for i in range(330):
        x=X0+rr.uniform(-300,520); y=-60+rr.random()**1.25*620; k=rr.uniform(20,42)*(1+max(0,y)/520); z=-33-k*.10+rr.random()**2*(9 if y>60 else 2); P.append((x,y,z)); S_.append(k*(.62 if y<45 else 1)); I.append(rr.integers(0,7))
    for i in range(20): P.append((X0+rr.uniform(-260,480),rr.uniform(230,560),-34)); S_.append(rr.uniform(85,170)); I.append(rr.integers(0,7))
    for i in range(12): P.append((X0+rr.uniform(-60,330),rr.uniform(170,420),rr.uniform(26,85))); S_.append(rr.uniform(22,48)); I.append(rr.integers(0,7))
    SC.cards('clds',[f'cumulus{i}' for i in range(7)],P,S_,(1.80,1.08,.60),(.25,.31,.44),flips=[side(p[0],p[1]) for p in P],idx=I,contrast=1.7,seed=11)
    P=[(X0-10+i*13+rr.uniform(-5,5),(4.5+rr.random()*9)*(1 if i%4 else -.9),rr.uniform(-5,4)) for i in range(17)]; SC.cards('wisps',['wisp0','wisp1','wisp2','smoke1','smoke3'],P,rr.uniform(5,11,17),(1.35,1.02,.76),(.42,.46,.54),flips=rr.choice([-1,1],17),dens=.55,roll=rr.uniform(-.4,.4,17),fade=(2.5,7),seed=12)
    a=airship([mat('env',lambda n:n.bsdf(n.mix(n.noise(n.scale(n.obj(),(.6,2,2)),1,6),(.52,.50,.47),(.74,.71,.66)),.38,.35,n.bump(n.math('SINE',n.math('MULTIPLY',n.sep(n.obj())[0],5.0)),.12,.05))),mat('fin',flat((.40,.10,.05),.5)),mat('gon',flat((.05,.05,.055),.4,.5)),mat('gw',glow((1,.7,.38),5))]); ae=empty('ae'); a.parent=ae
    bi=biplane([mat('b0',flat((.42,.05,.03),.45)),mat('b1',flat((.62,.50,.31),.6)),mat('b2',flat((.05,.03,.02),.5)),mat('b3',lambda n:n.mixs(.13,n.transp(),n.bsdf((.2,.15,.1),.4)))])
    be=[]
    for i,(dx,y,z) in enumerate(((-3.2,10.5,2.6),(5.5,14.5,1.6),(-10,17,3.8),(9,26,5.5))): o=bi if i==0 else link(bpy.data.objects.new('bi',bi.data)); be.append((o,dx,y,z))
    pz=lambda T: (lambda u: .0+ (0 if u<0 else 7.2*u*u if u<3.2 else 7.2*3.2**2+46*(u-3.2)))(T-20.2)
    def rig(T):
        z=pz(T); d=(pz(T+.02)-pz(T-.02))/.04; return (T*24.0,0,z),(0,-math.atan2(d,30)*.85,0)
    def key(T,f):
        x=T*24; ae.location=(X0+62+(T-16.6)*13.0,34,5+.4*math.sin(T*.7)); ae.keyframe_insert('location',frame=f)
        for i,(o,dx,y,z) in enumerate(be): o.location=(x+dx-(T-18.6)*1.5-max(0,T-20.4)*6,y+.4*math.sin(T*1.1+i),z+.5*math.sin(T*1.4+i*2)); o.rotation_euler=(.22*math.sin(T*1.2+i),-.05*math.cos(T*1.4+i*2),0); o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f)
    return rig,dict(key=key,fill=((.80,.88,1),20,6),fstop=3.0)

# ================================================================== neon metropolis
def city():
    s=bpy.context.scene; rot=1.5; el=.03; sd=Vector((math.cos(el)*math.cos(rot),math.cos(el)*math.sin(rot),math.sin(el)))
    SC.photosky(s,'rosendal_park_sunset_puresky',rot,.17,1.2,(1,.50,.34),D=300,H=75,z0=-46,tint=(.86,.92,1.18),haze=(.98,.92,1.10),hz=1.05,elev=.05,fogh=.05,lift=.04,sat=.86); X0=23.4*24-60; rr=np.random.default_rng(21); r=random.Random(21); Z=-46
    def tower(n):
        p=n.obj(); s_=n.sep(p); nn=n.sep(n('ShaderNodeNewGeometry').outputs['Normal']); a=n.math('ADD',s_[0],s_[1]); cell=n('ShaderNodeCombineXYZ',_0=n.math('FLOOR',n.math('MULTIPLY',a,.92)),_1=n.math('FLOOR',n.math('MULTIPLY',s_[2],.85)),_2=n.math('MULTIPLY',n.attr('bid'),91.0)).outputs[0]
        bid=n.attr('bid'); fl=n.math('FLOOR',n.math('MULTIPLY',s_[2],.85)); w=n('ShaderNodeTexWhiteNoise',Vector=cell); w2=n('ShaderNodeTexWhiteNoise',Vector=n('ShaderNodeCombineXYZ',_0=fl,_1=n.math('MULTIPLY',bid,57.0),_2=n.math('FLOOR',n.math('MULTIPLY',a,.115))).outputs[0])
        fx=n.math('FLOORED_MODULO',n.math('MULTIPLY',a,.92),1.0); fz=n.math('FLOORED_MODULO',n.math('MULTIPLY',s_[2],.85),1.0); wall=n.math('LESS_THAN',n.math('ABSOLUTE',nn[2]),.5); m=n.math('MULTIPLY',n.math('MULTIPLY',n.math('GREATER_THAN',fx,.09),n.math('GREATER_THAN',fz,.24)),wall)
        floor_on=n.math('GREATER_THAN',w2.outputs[0],n.math('MULTIPLY_ADD',bid,.22,.66)); some=n.math('GREATER_THAN',w.outputs[0],.90); on=n.math('MAXIMUM',n.math('MULTIPLY',floor_on,n.math('GREATER_THAN',w.outputs[0],.22)),some); cs=n.sep(w.outputs[1])
        warm=n.ramp(n('ShaderNodeTexWhiteNoise',Vector=n('ShaderNodeCombineXYZ',_0=bid,_1=3.0).outputs[0]).outputs[0],[(0,(1,.52,.22)),(.45,(1,.70,.42)),(.75,(1,.88,.70)),(1,(.68,.84,1))])
        ceil=n.math('MULTIPLY_ADD',n.math('POWER',fz,3.0),1.6,.35)                                     # brighter at the ceiling lights, like a real office floor
        e=n.math('MULTIPLY',n.math('MULTIPLY',n.math('MULTIPLY',on,m),ceil),n.math('MULTIPLY_ADD',n.math('POWER',cs[1],2.5),.85,.10)); spand=n.math('MULTIPLY',n.math('SUBTRACT',1.0,m),wall)
        tone=n.math('MULTIPLY_ADD',bid,.10,.05); col=n.mix(m,n('ShaderNodeCombineXYZ',_0=tone,_1=tone,_2=n.math('MULTIPLY',tone,1.08)).outputs[0],(.020,.028,.040)); bw=n.bump(n.math('ADD',n.math('MULTIPLY',m,-1.0),n.math('MULTIPLY',cs[2],.10)),.8,.10)
        return n.adds(n.bsdf(col,n.math('MULTIPLY_ADD',spand,.34,.07),n.math('MULTIPLY',m,.55),bw),n.emit(warm,e))
    tm=mat('tower',tower); neon=[mat('ne%d'%i,glow(c,k)) for i,(c,k) in enumerate((((1,.10,.30),5),((.12,.55,1),5),((1,.45,.12),5),((.45,.25,1),5),((1,.02,.02),25)))]
    g=Geo(); B=[]; 
    def bld(x,y,w,d,h):
        b=r.random(); k=r.choice([0,0,1,2]); n0=g.n; g.add(*box((x,y,Z+h/2),(w,d,h)),smooth=False)
        if k>=1: g.add(*box((x,y,Z+h+h*.11),(w*.7,d*.7,h*.22)),smooth=False)
        if k==2: g.add(*box((x,y,Z+h*1.3),(w*.4,d*.4,h*.18)),smooth=False)
        top=Z+h*(1 if k==0 else 1.22 if k==1 else 1.39)
        if h>55: g.add(*tube([(x,y,top),(x,y,top+h*.16)],[.3,.06],5)); g.add(*box((x,y,top+h*.16),(.5,.5,.5)),m=5,smooth=False)
        if r.random()<.20:
            m=r.randint(1,4); e=r.choice(['v','top'])
            if e=='v': [g.add(*box((x+sx*w/2,y-d/2-.05,Z+h/2),(.28,.28,h)),m=m,smooth=False) for sx in(-1,1)]
            else: g.add(*box((x,y-d/2-.05,Z+h-.8),(w,.3,.5)),m=m,smooth=False); g.add(*box((x+w/2,y,Z+h-.8),(.3,d,.5)),m=m,smooth=False)
        if r.random()<.07: g.add(*box((x,y-d/2-.3,Z+h*.7),(w*.55,.3,h*.22)),m=r.randint(1,4),smooth=False)
        B.append((n0,g.n,b))
    for ix in range(-4,20):
        for iy in range(1,17):
            if r.random()<.10: continue
            x=X0+ix*19+r.uniform(-2,2); y=26+iy*19+r.uniform(-2,2); far=math.exp(-((iy-5)/5)**2); h=r.uniform(18,40)+far*r.random()**1.8*92; h=min(h,34) if iy<=2 else h*1.08; bld(x,y,r.uniform(9,14),r.uniform(9,14),h)
        for iy in range(0,4): x=X0+ix*19; y=7-iy*19; bld(x,y,r.uniform(9,14),r.uniform(9,14),r.uniform(9,24))
    o=g.obj('city',[tm]+neon); bid=np.zeros(g.n,np.float32)
    for q0,q1,b in B: bid[q0:q1]=b
    o.data.attributes.new('bid','FLOAT','POINT').data.foreach_set('value',bid)
    # streets with light trails
    v,f=box((X0+170,100,Z-.5),(700,420,1)); mesh('st',v,f,[mat('asp',SC.m_scan('dirt_floor',9.0,(.30,.31,.36),.35,sat=.1,bump=.03,rough=(.05,.6),wet=1.0,spec=.5))]); wht=mat('hw',glow((1,.85,.62),16)); rd=mat('hr',glow((1,.05,.02),14)); g=Geo()
    for i in range(1500):
        if r.random()<.6: iy=r.randint(-2,14); y=26+iy*19+9.5+r.choice([-2.6,-1.2,1.2,2.6]); x=X0+r.uniform(-80,330); g.add(*box((x,y,Z+.6),(r.uniform(1,3.5),.35,.25)),m=0 if (y-26)%19>9.5 else 1,smooth=False)
        else: ix=r.randint(-4,19); x=X0+ix*19+9.5+r.choice([-2,-.9,.9,2]); y=r.uniform(-30,280); g.add(*box((x,y,Z+.6),(.35,r.uniform(1,3.5),.25)),m=0 if (x-X0)%19>9.5 else 1,smooth=False)
    g.obj('traf',[wht,rd])
    # drones + flying ad panels alongside
    g=Geo(); g.add(*box((0,0,0),(.5,.34,.13)),smooth=True); [ (g.add(*tube([(0,0,.02),(sx*.45,sy*.45,.08)],.025,6)),g.add(*revolve([-.01,.01],[.27,.27],20),m=1,M=Matrix.Translation((sx*.45,sy*.45,.13))@Matrix.Rotation(math.pi/2,4,'Y'))) for sx in(1,-1) for sy in(1,-1)]; g.add(*box((.26,0,-.02),(.04,.2,.04)),m=2,smooth=False); g.add(*box((-.26,0,0),(.03,.1,.03)),m=3,smooth=False)
    dr=g.obj('drone',[mat('dr',flat((.03,.03,.035),.3,.4)),mat('dp',lambda n:n.mixs(.18,n.transp(),n.bsdf((.3,.3,.3),.4))),mat('dl',glow((.3,.8,1),40)),mat('drd',glow((1,.03,.02),40))]); de=empty('drones'); P=np.stack([rr.uniform(-9,7,18),rr.uniform(4,15,18),rr.uniform(-3.5,4,18)],1); scatter('swarm',P,np.stack([rr.normal(0,.08,18),rr.normal(.18,.06,18),rr.normal(0,.1,18)],1),rr.uniform(.7,1.2,18),[dr],de)
    # wind turbines beyond the river & a bridge-like maglev line
    g=Geo(); [g.add(*tube([(X0-40+i*2.0,35+1.5*math.sin(i*.05),-9.0) for i in range(180)],.7,8),smooth=True)]; [g.add(*box((X0-40+i*18,35+1.5*math.sin(i*.45),(Z-9)/2),(1.2,1.2,-Z-9)),smooth=False) for i in range(20)]; g.obj('mag',[mat('mg',flat((.10,.11,.13),.4,.3))]); g=Geo()
    for c in range(6): us=np.linspace(0,1,12); g.add(*box((-c*6.6,0,0),(6.3,1.7,1.7)),m=0); [g.add(*box((-c*6.6-2.4+i*1.2,-.87,.25),(.95,.03,.6)),m=1,smooth=False) for i in range(5)]
    g.add(*wing([((4.4,-.8,0),1.6,(0,0,1)),((4.4,.8,0),1.6,(0,0,1))],.55),m=0); mt=g.obj('mtrain',[mat('mt',flat((.6,.62,.66),.2,.3)),mat('mw',glow((.75,.88,1),3)),]); 
    [light('AREA',(X0+i*45,22,-24),1500,c,10,target=(X0+i*45,0,0)) for i,c in enumerate(((1,.12,.4),(.1,.5,1),(1,.5,.15),(.4,.2,1),(.1,.6,1),(1,.2,.3)))]
    def rig(T): u=T-23.4; return (T*24.0,0,1.2*math.sin(u*.8)),(0,-.04*math.cos(u*.8),0)
    def key(T,f): de.location=(T*24+(T-25.5)*.9,0,1.2*math.sin((T-23.4)*.8)*.5); de.keyframe_insert('location',frame=f); x=T*24+12-(T-24.6)*5; mt.location=(x,35+1.5*math.sin((x-X0+40)*.025),-7.4); mt.keyframe_insert('location',frame=f)
    return rig,dict(key=key,fill=((.62,.74,1),17,5),rim=((1,.50,.42),18),fstop=2.6)

# ================================================================== orbit
def tex(n,f,vec,cs='sRGB'):
    i=bpy.data.images.load(f if f[0]=='/' else SRC+'/'+f,check_existing=True); i.colorspace_settings.name=cs; return n('ShaderNodeTexImage',dict(image=i,interpolation='Cubic'),Vector=vec).outputs[0]
def station():
    g=Geo(); C=lambda a,b,r,m=0: g.add(*revolve([a,a+.05,b-.05,b],[r*.8,r,r,r*.8],24),m=m); C(-3.2,-.4,.55); C(-.4,2.4,.60); C(2.4,3.4,.35)
    [g.add(*revolve([x-.06,x+.06],[.66,.66],24),m=2) for x in(-3,-1.8,-.4,1.0,2.3)]; g.add(*revolve([-2.2,2.2],[.5,.5],20),M=Matrix.Translation((-.4,0,0))@Matrix.Rotation(math.pi/2,4,'Z')); g.add(*revolve([.5,2.4],[.45,.45],20),M=Matrix.Rotation(-math.pi/2,4,'Y'))
    for i in range(44): y=-11+i*.5; g.add(*box((-.4,y,-1.1),(.09,.52,.09)),m=2,smooth=False); g.add(*box((-.4,y,-1.5),(.09,.52,.09)),m=2,smooth=False); g.add(*tube([(-.4,y-.25,-1.1),(-.4,y+.25,-1.5)],.03,4),m=2)
    for y in(-10,-7.4,7.4,10): [g.add(*box((-.4+s*3.6,y,-1.3),(6.2,1.9,.03)),m=1,smooth=False) for s in(1,-1)]
    for y in(-3.4,3.4): g.add(*box((-2.4,y,-1.3),(3.6,1.4,.04)),m=0,smooth=False)
    return g.obj('station',[mat('sw',lambda n:n.bsdf(n.mix(n.noise(n.obj(),3,6),(.50,.50,.50),(.85,.84,.82)),.4,.2,n.bump(n.noise(n.obj(),9,4),.3,.03))),mat('solar',lambda n:(lambda b:n.bsdf(n.mix(b,(.010,.020,.10),(.35,.36,.40)),.22,.3,Coat_Weight=.6))(n('ShaderNodeTexBrick',dict(offset=0),Vector=n.obj(),Scale=3.0,Mortar_Size=.012).outputs['Fac'])),mat('tr',flat((.55,.52,.45),.35,.9))])
def satellite(ms):
    g=Geo(); g.add(*box((0,0,0),(1,.8,.9)),m=0,smooth=False); [g.add(*box((0,s*2.2,0),(.9,3,.03)),m=1,smooth=False) for s in(1,-1)]; t=np.linspace(0,1,10); g.add(*revolve(.5+.45*t**2,.75*t+.01,28,False),m=2); g.add(*tube([(.5,0,0),(1.3,0,0)],.03,5),m=2); return g.obj('sat',ms)
def orbit():
    s=bpy.context.scene; lib.FOG=None; rot=2.15; el=.15; sd=Vector((math.cos(el)*math.cos(rot),math.cos(el)*math.sin(rot),math.sin(el)))
    sky(s,el,rot,1.0,9.5,(1,.93,.84),kind='grad',grad=[(0,(0,0,0)),(1,(.0004,.0005,.0009))],stars=2.6,disc=900,angle=.55); X0=27.4*24
    R=1500; ctr=Vector((X0+170,430,-R-120)); ea=empty('earth'); ea.location=ctr; v,f=ico(7); 
    def uvv(n): p=n.vmath('NORMALIZE',n.obj()); q=n.sep(p); return n('ShaderNodeCombineXYZ',_0=n.math('MULTIPLY_ADD',n.math('ARCTAN2',q[1],q[0]),1/(2*math.pi),.5),_1=n.math('MULTIPLY_ADD',n.math('ARCSINE',q[2]),1/math.pi,.5)).outputs[0]
    def earth(n):
        u=uvv(n); d=tex(n,'example/img/earth-blue-marble.jpg',u); nt=tex(n,(SC.PH+'/earth/earth_nightmap.jpg') if os.path.exists(SC.PH+'/earth/earth_nightmap.jpg') else 'example/img/earth-night.jpg',u); w=n.sep(tex(n,'example/img/earth-water.png',u,'Non-Color'))[0]; h=n.sep(tex(n,'example/img/earth-topology.png',u,'Non-Color'))[0]; cl=n('ShaderNodeSeparateColor',_0=tex(n,'example/clouds/clouds.png',u)).outputs[0]
        warp=n.scale(n.vmath('SUBTRACT',n.noise(n.obj(),26.0,5,.65,out='Color'),(.5,.5,.5)),(.0045,.0045,0)); uw=n.vmath('ADD',u,warp); CT=lambda q: n('ShaderNodeSeparateColor',_0=tex(n,'example/clouds/clouds.png',q)).outputs[0]
        cl=CT(uw); f1=n.noise(n.obj(),70.0,8,.72); f2=n.noise(n.scale(n.obj(),(1,1.6,1)),210.0,8,.7); hf=n.math('ADD',n.math('MULTIPLY',f1,.6),n.math('MULTIPLY',f2,.4)); wx=n.noise(n.obj(),10.0,8,.64)
        cl=n.math('ADD',cl,n.math('MULTIPLY',n.rng(wx,.50,.74),.30)); cl=n.math('MULTIPLY',n.rng(n.math('ADD',cl,n.math('MULTIPLY_ADD',hf,1.9,-.93)),.08,.72),1.0,clamp=True); sh=CT(n.vmath('ADD',uw,(.0016,.0011,0))); d=n.scale(n.mix(n.math('MULTIPLY',sh,.55),d,(.004,.007,.014)),(1.0,1.0,1.0)); dt=n.rng(f1,.3,.7,.80,1.18); d=n.vmath('MULTIPLY',d,n('ShaderNodeCombineXYZ',_0=dt,_1=dt,_2=dt).outputs[0])
        nn=n.vmath('DOT_PRODUCT',n('ShaderNodeNewGeometry').outputs['Normal'],tuple(sd)); ng=n.rng(nn,.10,-.06)
        b=n.bsdf(n.mix(cl,n.scale(d,(.74,.72,.76)),(.66,.67,.70)),n.math('ADD',n.math('MULTIPLY_ADD',w,-.42,.75),n.math('MULTIPLY',cl,.4),clamp=True),0,n.bump(n.math('MULTIPLY_ADD',cl,2.0,h),.35,.012))
        lw=n('ShaderNodeLayerWeight',Blend=.5).outputs['Facing']; at=n.math('MULTIPLY',n.math('POWER',lw,3.2),n.rng(nn,-.18,.25)); return n.adds(b,n.adds(n.emit(nt,n.math('MULTIPLY',ng,n.math('MULTIPLY_ADD',cl,-1.6,2.6),clamp=False)),n.emit((.16,.40,1),n.math('MULTIPLY',at,.20))))
    e=mesh('E',v,f,[mat('earth',earth,False)],parent=ea); e.scale=(R,)*3; la,lo=math.radians(27),math.radians(20); e.rotation_mode='QUATERNION'; e.rotation_quaternion=Vector((math.cos(la)*math.cos(lo),math.cos(la)*math.sin(lo),math.sin(la))).rotation_difference(Vector((-.08,-.32,.94)))
    def atm(n): 
        lw=n('ShaderNodeLayerWeight',Blend=.5).outputs['Facing']; nn=n.vmath('DOT_PRODUCT',n('ShaderNodeNewGeometry').outputs['Normal'],tuple(sd)); k=n.math('MULTIPLY',n.math('MULTIPLY',n.rng(lw,.45,.80),n.math('POWER',n.rng(lw,1.0,.79,smooth=False),2.4)),n.rng(nn,-.22,.2)); return n.adds(n.transp(),n.emit(n.mix(n.rng(nn,-.15,.12),(1,.35,.12),(.22,.50,1)),n.math('MULTIPLY',k,2.2)))
    A=mesh('A',v,f,[mat('atm',atm,False)],parent=ea); A.scale=(R*1.022,)*3; A.visible_shadow=False; A.visible_diffuse=False
    # moon
    def moon(n): p=n.obj(); c=n('ShaderNodeTexVoronoi',Vector=p,Scale=6.0).outputs[0]; c2=n('ShaderNodeTexVoronoi',Vector=p,Scale=17.0).outputs[0]; a=n.noise(p,1.6,8,.6); h=n.math('ADD',n.rng(c,.0,.35),n.math('MULTIPLY',n.rng(c2,0,.3),.5)); return n.bsdf(n.mix(n.rng(a,.4,.62),(.10,.10,.105),(.34,.33,.32)),.95,0,n.bump(n.math('ADD',h,a),.8,.06))
    mo=mesh('moon',v,f,[mat('moon',moon,False)]); mo.scale=(75,)*3; mo.location=(X0-420,900,250)
    st=station(); ste=empty('ste'); st.parent=ste; st.scale=(1.5,)*3; st.rotation_euler=(.35,.25,.5); sm=[mat('gold',lambda n:n.bsdf((.85,.52,.13),.25,1.0,n.bump(n.noise(n.obj(),7,6,.7),1.0,.08))),bpy.data.materials['solar'],mat('dish',flat((.75,.75,.74),.35,.2))]; sa=satellite(sm); sats=[]
    for i,(x,y,z,k,t0) in enumerate(((X0+60,15,1.5,.9,0),(X0+92,24,-3,1.0,1),(X0+30,20,3,.7,2),(X0+168,12,1.8,.8,3),(X0+190,30,4,1.1,4))): o=sa if i==0 else link(bpy.data.objects.new('sat',sa.data)); o.scale=(k,)*3; o.location=(x,y,z); sats.append((o,i))
    # separating first stage + interstage ring
    import heroes as H; g=Geo(); V,F_=H.body([(0,.29),(.03,.30),(.94,.29),(1,.285)],2.35,64,None,40); g.add(V,F_,m=0); 
    for y,z in[(0,0),(.17,.17),(-.17,.17),(.17,-.17),(-.17,-.17)]: t=np.linspace(0,1,12); g.add(*revolve(-1.175-t*.24,.045+.062*np.sqrt(t),24,False),m=1,M=Matrix.Translation((0,y,z)))
    bst=g.obj('booster',[mat('bs',H.m_paint((.78,.78,.76),.35,0,2,1.3,.2),False),mat('bn',H.m_steel((.3,.26,.24)),False)]); 
    ship2=[]; 
    def rig(T): u=T-27.4; w=TL.S(35.1,36.0,T); return (T*24.0+0,0,1.0*math.sin(u*.5)),(0,-.05,0)
    def key(T,f):
        ste.location=(X0+128+(T-31)*13,33,4.2); ste.rotation_euler=(0,.03*T,.05*T); ste.keyframe_insert('location',frame=f); ste.keyframe_insert('rotation_euler',frame=f); ea.rotation_euler=(0,.004*T,0); ea.keyframe_insert('rotation_euler',frame=f)
        for o,i in sats: o.rotation_euler=(.3*T+i,.12*T+i*2,.2*T); o.keyframe_insert('rotation_euler',frame=f)
        a=max(0,T-29.9); p,_=rig(T); bst.location=(p[0]-1.55-1.0*a-2.4*a*a,0-.10*a,p[2]-.25*a*a); bst.rotation_euler=(0,.05-.10*a*a,.05*a); bst.keyframe_insert('location',frame=f); bst.keyframe_insert('rotation_euler',frame=f)
    def upd(T): bst.hide_render=T<29.95
    return rig,dict(key=key,update=upd,fill=((.70,.82,1),13,6),rim=((1,.86,.70),14),fstop=4.0,shake=.006)
