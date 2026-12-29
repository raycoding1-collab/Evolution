"""Era environments. Each builder returns rig(T)->(pos,(roll,pitch,yaw)) and optional per-frame update."""
import lib; from lib import *; import scans as SC

def scatter(name,pts,rot,scale,objs,parent=None,idx=None,seed=0):
    """instance objs on points through geometry nodes"""
    n=len(pts); rng=np.random.default_rng(seed); me=bpy.data.meshes.new(name); me.from_pydata(np.asarray(pts,float).tolist(),[],[])
    rot=np.asarray(rot,float); rot=rot if rot.ndim==2 else np.stack([rng.normal(0,.04,n),rng.normal(0,.04,n),rot],1)
    me.attributes.new('rot','FLOAT_VECTOR','POINT').data.foreach_set('vector',rot.astype(np.float32).ravel())
    sc=np.asarray(scale,float); sc=sc if sc.ndim==2 else np.stack([sc]*3,1); me.attributes.new('scl','FLOAT_VECTOR','POINT').data.foreach_set('vector',sc.astype(np.float32).ravel())
    me.attributes.new('idx','INT','POINT').data.foreach_set('value',(rng.integers(0,len(objs),n) if idx is None else np.asarray(idx)).astype(np.int32))
    col=bpy.data.collections.new(name+'_src')
    for i,o in enumerate(objs):
        o.name=f'{i:02d}_{o.name}'
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
    g=bpy.data.node_groups.new(name,'GeometryNodeTree'); g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    N=g.nodes.new; gi=N('NodeGroupInput'); go=N('NodeGroupOutput'); ip=N('GeometryNodeInstanceOnPoints'); ci=N('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value=col; ci.inputs['Separate Children'].default_value=True; ci.inputs['Reset Children'].default_value=True
    def at(nm,t): a=N('GeometryNodeInputNamedAttribute'); a.data_type=t; a.inputs['Name'].default_value=nm; return a.outputs['Attribute']
    L=g.links.new; L(gi.outputs[0],ip.inputs['Points']); L(ci.outputs[0],ip.inputs['Instance']); ip.inputs['Pick Instance'].default_value=True
    L(at('idx','INT'),ip.inputs['Instance Index']); L(at('rot','FLOAT_VECTOR'),ip.inputs['Rotation']); L(at('scl','FLOAT_VECTOR'),ip.inputs['Scale']); L(ip.outputs[0],go.inputs[0])
    o=link(bpy.data.objects.new(name,me),parent); o.modifiers.new('g','NODES').node_group=g; return o

def grid(x0,x1,y0,y1,nx,ny,h):
    xs=np.linspace(x0,x1,nx); ys=np.linspace(y0,y1,ny); v=[(x,y,h(x,y)) for x in xs for y in ys]
    f=[(i*ny+j,(i+1)*ny+j,(i+1)*ny+j+1,i*ny+j+1) for i in range(nx-1) for j in range(ny-1)]; return v,f

def tuft(seed,n=34,h=1.0,spread=.22,w=.011,col=((.20,.12,.035),(.48,.32,.11))):
    r=random.Random(seed); v=[];f=[];hh=[]
    for _ in range(n):
        a=r.uniform(0,6.28); d=r.uniform(0,spread); x=d*math.cos(a); y=d*math.sin(a); L=h*r.uniform(.5,1.1); b=r.uniform(.08,.5)*L; ba=a+r.uniform(-1,1); wa=r.uniform(0,3.14); b0=len(v)
        for k in range(5):
            t=k/4; ww=w*(1-t*.9)*r.uniform(.8,1.2); cx=x+b*t*t*math.cos(ba); cy=y+b*t*t*math.sin(ba); z=L*(t-.18*t*t*b/L*2)
            v+=[(cx-ww*math.cos(wa),cy-ww*math.sin(wa),z),(cx+ww*math.cos(wa),cy+ww*math.sin(wa),z)]; hh+=[t,t]
        f+=[(b0+2*k,b0+2*k+1,b0+2*k+3,b0+2*k+2) for k in range(4)]
    def fn(n_):
        c=n_.mix(n_.attr('t'),col[0],col[1]); rr=n_('ShaderNodeObjectInfo').outputs['Random']; c=n_.mix(n_.math('MULTIPLY',rr,.55),c,tuple(q*.45 for q in col[0]))
        return n_.mixs(.5,n_.bsdf(c,.6),n_('ShaderNodeBsdfTranslucent',Color=c).outputs[0])
    m=bpy.data.materials.get('grass%d'%hash(col)) or mat('grass%d'%hash(col),fn)
    return mesh(f'tuft{seed}',v,f,[m],attrs={'t':hh})

def bark(n): p=n.obj(); a=n.noise(n.scale(p,(7,7,1.2)),2,8,.65); return n.bsdf(n.mix(a,(.03,.02,.013),(.16,.11,.075)),.9,0,n.bump(a,.8,.05))
def acacia(seed,H=6.0,leafcol=(.055,.075,.018),flat=True):
    r=random.Random(seed); g=Geo(); tips=[]
    def br(p,d,L,rad,dep):
        pts=[p]; rs=[rad]; 
        for k in range(5): d=(d+Vector((r.gauss(0,.16),r.gauss(0,.16),r.gauss(0,.05)))).normalized(); p=p+d*L/5; pts.append(p); rs.append(rad*(1-.09*(k+1)))
        g.add(*tube(pts,rs,8 if dep<2 else 5))
        if dep>=3: tips.append(p); return
        for _ in range(3 if dep else 4):
            a=r.uniform(0,6.28); nd=(d*.55+Vector((math.cos(a),math.sin(a),.35 if flat else .7))*.8).normalized(); br(p,nd,L*r.uniform(.55,.75),rad*.58,dep+1)
    br(Vector((0,0,-.3)),Vector((.1,0,1)),H*.42,H*.035,0); mb=bpy.data.materials.get('bark') or mat('bark',bark)
    rng=np.random.default_rng(seed); c=np.array([t[:] for t in tips]); n=int(len(c)*95); q=c[rng.integers(0,len(c),n)]+rng.normal(0,1,(n,3))*np.array([.55,.55,.17 if flat else .45])*H/6; s=.055*H/6*rng.uniform(.6,1.5,n)
    a=rng.normal(0,1,(n,3)); a/=np.linalg.norm(a,axis=1)[:,None]; b=np.cross(a,rng.normal(0,1,(n,3))); b/=np.linalg.norm(b,axis=1)[:,None]
    V=np.stack([q-a*s[:,None],q+b*s[:,None]*.55,q+a*s[:,None],q-b*s[:,None]*.55],1).reshape(-1,3); F=np.arange(n*4).reshape(-1,4)
    def lf(n_): cc=n_.mix(n_.noise(n_.obj(),3),tuple(x*.5 for x in leafcol),tuple(x*1.7 for x in leafcol)); return n_.mixs(.45,n_.bsdf(cc,.5),n_('ShaderNodeBsdfTranslucent',Color=cc).outputs[0])
    k='leaf%d'%hash(leafcol); g.add(V,F,m=1,smooth=False); return g.obj(f'tree{seed}',[mb,bpy.data.materials.get(k) or mat(k,lf)])

def cloudmesh(seed,m,n=26,flat=.42,sub=5,base=True):
    """cumulus: union of noisy lumps; soft edge comes from the material"""
    r=random.Random(seed); g=Geo(); v0,f0=ico(sub); 
    for i in range(n):
        a=r.uniform(0,6.28); d=r.random()**.7; c=np.array([d*math.cos(a)*1.0,d*math.sin(a)*.6,r.uniform(0,.35)*(1-d)+.05]); R=r.uniform(.18,.40)*(1-.45*d)
        v=v0*R; o=Vector((seed*3.1+i,i*1.7,0)); dsp=np.array([mn.fractal(Vector(x*5.2)+o,.9,2.1,5) for x in v0*R]); v=v*(1+.55*dsp[:,None])+c
        if base: v[:,2]=np.where(v[:,2]<0,v[:,2]*.25,v[:,2])
        g.add(v,f0)
    o=g.obj(f'cloud{seed}',[m]); md=o.modifiers.new('r','REMESH'); md.mode='VOXEL'; md.voxel_size=.028; md.use_smooth_shade=True
    bpy.context.view_layer.update(); me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data=me
    if not me.materials: me.materials.append(m)
    return o
def m_cloud(col=(.95,.95,.96),soft=1.5,dens=1.0,glow=0.0,glowc=(1,.5,.2)):
    def fn(n):
        f=n('ShaderNodeLayerWeight',Blend=.5).outputs['Facing']; a=n.math('POWER',n.math('SUBTRACT',1.0,f,clamp=True),soft); ns=n.noise(n.pos(),.35,6,.65)
        a=n.math('MULTIPLY',a,n.math('MULTIPLY',n.rng(ns,.25,.6,.45,1.0),dens),clamp=True)
        s=n.mixs(.38,n('ShaderNodeBsdfDiffuse',Color=col).outputs[0],n('ShaderNodeBsdfTranslucent',Color=col).outputs[0])
        if glow: s=n.adds(s,n.emit(glowc,glow))
        return n.mixs(a,n.transp(),s)
    return fn

def m_soil(a,b,sc=.6):
    def fn(n): p=n.pos(); k=n.noise(p,sc,10,.68); q=n.noise(p,sc*14,6,.7); return n.bsdf(n.mix(n.rng(k,.35,.65),a,b),.95,0,n.bump(n.math('ADD',k,n.math('MULTIPLY',q,.3)),.7,.25),Specular_IOR_Level=.12)
    return fn
def m_stone(col=(.30,.27,.23),sx=1.0):
    def fn(n):
        p=n.obj(); s=n.sep(p); v=n('ShaderNodeCombineXYZ',_0=n.math('ADD',s[0],s[1]),_1=s[2]).outputs[0]; b=n('ShaderNodeTexBrick',Vector=v,Color1=(.6,.6,.6,1),Color2=(1,1,1,1),Mortar=(.25,.25,.25,1),Scale=sx,Mortar_Size=.03,Brick_Width=1.1,Row_Height=.45)
        k=n.noise(p,.9*sx,9,.7); return n.bsdf(n.mix(1.0,n.mix(k,tuple(x*.45 for x in col),col),b.outputs[0],'MULTIPLY'),.92,0,n.bump(n.math('ADD',k,n.math('MULTIPLY',b.outputs[1],-.4)),.7,.1))
    return fn
flat=lambda c,r=.6,m=0.0: (lambda n: n.bsdf(c,r,m))
glow=lambda c,s: (lambda n: n.emit(c,s))

def fogset(**k): lib.FOG=dict(k)
def mammoth(m_hair,m_tusk,seed=0):
    mb=bpy.data.metaballs.new('mam'); mb.resolution=.09; mb.render_resolution=.09; mb.threshold=.25
    def e(x,y,z,r,sx=1,sy=1,sz=1): q=mb.elements.new(type='ELLIPSOID'); q.co=(x,y,z); q.radius=r; q.size_x,q.size_y,q.size_z=sx,sy,sz
    e(-.7,0,2.1,1.5,.95,.72,.85); e(.45,0,2.45,1.5,.85,.72,.95); e(-1.3,0,1.95,1.1,.7,.7,.8); e(1.5,0,2.85,1.05,.72,.66,.95); e(1.55,0,3.45,.62,.8,.8,.9); e(1.0,0,3.1,.8)
    for x,y,p in((.75,.48,.25),(.75,-.48,-.3),(-1.25,.46,-.25),(-1.25,-.46,.3)):
        for k in range(7): t=k/6; e(x+p*t*1.0,y,1.7-1.55*t,.52-.10*t)
    for k in range(14): t=k/13; e(2.05+.50*math.sin(t*2.6),0,2.5-2.0*t+.25*max(0,t-.8)*3,.40-.22*t)
    for s in(1,-1): e(1.1,s*.62,2.9,.45,.8,.25,1.0)
    o=link(bpy.data.objects.new('mam',mb)); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o)
    n=len(me.vertices); co=np.zeros(n*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); no=np.zeros(n*3); me.vertices.foreach_get('normal',no); no=no.reshape(-1,3)
    g=Geo(); fs=[tuple(p.vertices) for p in me.polygons]; g.add(co,fs)
    rng=np.random.default_rng(seed); N=26000; i=rng.integers(0,n,N); b=co[i]; d=no[i]*.35+np.array([0,0,-1.0])+rng.normal(0,.22,(N,3)); d/=np.linalg.norm(d,axis=1)[:,None]; L=(rng.uniform(.18,.5,N)*np.where(b[:,2]<2.0,1.25,.75))[:,None]*np.where(b[:,2]<.7,.35,1)[:,None]
    w=np.cross(d,rng.normal(0,1,(N,3))); w/=np.linalg.norm(w,axis=1)[:,None]; V=np.stack([b-w*.014,b+w*.014,b+d*L+no[i]*.05],1).reshape(-1,3); g.add(V,np.arange(N*3).reshape(-1,3))
    for s in(1,-1): t=np.linspace(0,1,18); g.add(*tube(list(zip(1.95+1.45*np.sin(t*2.3),s*(.28+.55*np.sin(t*2.6)),2.45-1.35*np.sin(t*1.7)+1.5*t**2.2)),.115*(1-t)**.6+.012,10),m=1)
    return g.obj('mammoth',[m_hair,m_tusk])

# ================================================================== savanna
def terr(x,y): return .9*mn.fractal(Vector((x*.018,y*.018,3)),1,2,4)*min(1,abs(y)/14+.15)*3+.12*mn.fractal(Vector((x*.25,y*.25,0)),1,2,3)
def savanna_base(sunrot=1.45,elev=.085):
    return SC.photosky(bpy.context.scene,'kloppenheim_06_puresky',sunrot,1.0,6.0,(1,.60,.29),D=330,H=30,tint=(1.16,.93,.74),haze=(1.30,.94,.66),hz=.95,elev=elev+.02,fogh=.03)
def rocks(P,hfun,seed=0,ids=(('namaqualand_boulder_02','namaqualand_boulder_02_LOD0'),('namaqualand_boulder_05','namaqualand_boulder_05_LOD0'),('rock_09','rock_09_LOD0'),('boulder_01','boulder_01_LOD1')),tint=(1,.90,.78),gain=1.0,name='rocks'):
    """P: (x,y,size)"""
    rng=np.random.default_rng(seed); src=[SC.fit(first(SC.grab(i,None,tint=tint,gain=gain)),1.0,sink=.10) for i,_ in ids]; return scatter(name,[(x,y,hfun(x,y)-.02) for x,y,_ in P],rng.uniform(0,6.28,len(P)),[s for *_,s in P],src,seed=seed)
def first(obs):
    """keep the best LOD, drop the rest"""
    obs=sorted(obs,key=lambda o:-len(o.data.vertices)); k=next((o for o in obs if len(o.data.vertices)<60000),obs[-1]); [bpy.data.objects.remove(o) for o in obs if o is not k]; return k
def savanna(thrower=True):
    savanna_base(); rng=np.random.default_rng(1); X1=330
    v,f=grid(-60,X1+120,-60,240,250,150,terr); mesh('ground',v,f,[mat('soil',SC.m_scan('red_laterite_soil_stones',3.2,(1.0,.80,.58),.85,bump=.05,mix=('dry_ground_rocks',4.5,.07,.42,.58)))])
    rx=rng.uniform(-15,X1,230); ry=np.where(rng.random(230)<.6,rng.uniform(1.6,26,230),rng.uniform(26,110,230)); rocks([(a,b,s) for a,b,s in zip(rx,ry,.25/rng.random(230)**.62*np.where(ry<5,.6,1.1)) if s<4.5],terr,1)
    sh=[SC.fit(first(SC.grab(i,None,tint=(1.25,.95,.55))),1.0) for i in('searsia_burchellii','wild_rooibos_bush','shrub_04')]; sx=rng.uniform(-15,X1,420); sy=np.where(rng.random(420)<.6,rng.uniform(2.2,30,420),rng.uniform(30,110,420)); scatter('shrubs',[(a,b,terr(a,b)-.05) for a,b in zip(sx,sy)],rng.uniform(0,6.28,420),rng.uniform(.6,2.2,420)*np.where(sy<6,.6,1),sh)
    ts=[tuft(i) for i in range(6)]; n=60000; x=rng.uniform(-30,X1,n); y=np.where(rng.random(n)<.72,rng.uniform(-9,34,n),rng.uniform(30,120,n)); k=np.array([mn.noise(Vector((a*.09,b*.09,0))) for a,b in zip(x,y)]); q=k+rng.normal(0,.25,n)>-.18; x,y=x[q],y[q]
    P=np.array([(a,b,terr(a,b)-.03) for a,b in zip(x,y)]); scatter('grass',P,rng.uniform(0,6.28,len(P)),rng.uniform(.55,1.35,len(P))*np.where(abs(y)<2.2,.62,1),ts)
    tr=[acacia(i,6.5) for i in range(3)]; n=46; x=rng.uniform(-10,X1+60,n); y=12+rng.random(n)**1.4*130; scatter('trees',[(a,b,terr(a,b)-.1) for a,b in zip(x,y)],rng.uniform(0,6.28,n),rng.uniform(.7,1.5,n),tr)
    hair=mat('mhair',lambda n: n.bsdf(n.mix(n.noise(n.obj(),9),(.022,.011,.006),(.10,.046,.020)),.75,Sheen_Weight=.3)); tk=mat('tusk',flat((.62,.52,.38),.35)); m=mammoth(hair,tk)
    M=[(50,24,2.9,1.15),(60,30,2.7,1.3),(66,21,3.0,.75),(74,36,2.8,1.2),(38,38,2.9,1.2)]; scatter('herd',[(a,b,terr(a,b)-.1) for a,b,_,_ in M],[r-2.9+.1 for _,_,r,_ in M],[z for *_,z in M],[m])
    # standing stones + fire, then the first great monuments in the haze
    st=mat('megal',SC.m_scan('rock_face_03',3.0,(1,.95,.85),1.0,bump=.10)); g=Geo()
    for k in range(13):
        a=k/13*2*math.pi; c=(112+9*math.cos(a),20+9*math.sin(a)); vv,ff=box((0,0,0),(1.5,.8,4.6)); vv=[p*(1+.08*rng.normal()) for p in vv]; g.add(vv,ff,smooth=False,M=Matrix.Translation((*c,2.1))@Matrix.Rotation(a+math.pi/2,4,'Z'))
        if k%3<2: a2=a+math.pi/13; vv,ff=box((0,0,0),(4.6,.9,.8)); g.add(vv,ff,smooth=False,M=Matrix.Translation((112+8.7*math.cos(a2),20+8.7*math.sin(a2),4.75))@Matrix.Rotation(a2+math.pi/2,4,'Z'))
    o=g.obj('henge',[st]); b=o.modifiers.new('b','BEVEL'); b.width=.16; b.segments=2; b=o.modifiers.new('s','SUBSURF'); b.subdivision_type='SIMPLE'; b.levels=b.render_levels=4; tx_=bpy.data.textures.new('hn','CLOUDS'); tx_.noise_scale=1.1; tx_.noise_depth=5; b=o.modifiers.new('d','DISPLACE'); b.texture=tx_; b.texture_coords='GLOBAL'; b.strength=.75; b.mid_level=.5
    fire(Vector((100,9,terr(100,9))),1.2); fire(Vector((112,20,0)),1.6); fire(Vector((30,10,terr(30,10))),.9)
    py=mat('pyr',SC.m_scan('sandstone_blocks_05',7.0,(1.05,.86,.62),1.0,bump=.25,macro=.5))
    for x,y,h in((225,150,50),(300,215,58),(322,120,24)):
        g=Geo(); N=64; pr=np.random.default_rng(int(x)); hh_=h/N      # worn courses of individual blocks, smooth casing left near the top
        for i in range(N):
            r_=(h-i*hh_)*.785; z=i*hh_-1; g.add(*box((x,y,z+hh_/2),(2*r_-.5,2*r_-.5,hh_)),smooth=False); k=int(2*r_/(hh_*2.1))
            if k<2: continue
            for s,ax in((-1,1),(-1,0)):
                u=-r_+(np.arange(k)+.5)*2*r_/k; keep=pr.random(k)>.07+.10*(mn.noise(Vector((i*.15,s,ax)))>.2)
                for q in u[keep]: d=r_+pr.normal(0,.10)+(.35 if i>N*.78 else 0); w_=2*r_/k*.97; g.add(*box((x+q,y+s*d,z+hh_/2) if ax else (x+s*d,y+q,z+hh_/2),(w_,1.1,hh_*pr.uniform(.86,.99)) if ax else (1.1,w_,hh_*pr.uniform(.86,.99))),smooth=False)
        g.obj('pyr',[py])
    if thrower:
        import people as PP; before=set(bpy.data.objects); arm=PP.caveman(.18); crew=[o for o in bpy.data.objects if o not in before]; PP.perform(arm,[(0,'release'),(9,'follow','out')],(-11.5,-.1,terr(-11.5,0)-.05),2.25,range(-6,40),grip=.1)
    def rig(T): x=T*24.0; return (x,0,2.9+.55*math.sin(T*.9+.4)),(0,-.03*math.cos(T*.9+.4),0)
    def upd(T):
        if thrower and T>.95 and crew: [bpy.data.objects.remove(o) for o in crew]; crew.clear()
    return rig,dict(fstop=2.6,fill=((1,.84,.70),20,6),update=upd)
FIRES=[]   # (value node holding the flipbook frame, phase, light, base energy)
FC,FR=10,9
def m_fireclip(ph,gain=2.6,dens=1.0):
    """simulated fire (bake_fire.py): flipbook atlas, one cell per film frame"""
    def fn(n):
        im=bpy.data.images.get('fireclip') or SC.arr('fireclip',np.load(SC.CARDS+'/fire.npy').astype(np.float32)); fr=n('ShaderNodeValue').outputs[0]; FIRES.append([fr.node,ph,None,0])
        u,v,_=n.sep(n('ShaderNodeTexCoord').outputs['UV']); c=n.math('MODULO',fr,FC); r=n.math('FLOOR',n.math('DIVIDE',n.math('ADD',fr,.01),FC)); q=n('ShaderNodeCombineXYZ',_0=n.math('DIVIDE',n.math('ADD',u,c),FC),_1=n.math('SUBTRACT',1.0,n.math('DIVIDE',n.math('SUBTRACT',n.math('ADD',r,1.0),v),FR))).outputs[0]
        t=n('ShaderNodeTexImage',dict(image=im,interpolation='Cubic',extension='CLIP'),Vector=q); al=n.math('MULTIPLY',t.outputs[1],dens,clamp=True); e=n.emit(t.outputs[0],gain)
        return n.mixs(al,n.transp(),SC.fogmix(n,e) if SC.lib.FOG else e)
    return fn
def fire_tick(f):
    """advance every flipbook and let the light flicker with it"""
    for nd,ph,L,e in FIRES:
        i=(f+ph)%(FC*FR); nd.outputs[0].default_value=i
        if L: L.data.energy=e*(1+.22*mn.noise(Vector((f*.31,ph,.5)))+.12*mn.noise(Vector((f*.93,ph,7.5))))
def fire(p,s,parent=None):
    r=random.Random(int(p[0]*7)); p=Vector(p); h=2.0*s; w=h*.844*.5; m=mat('fire%d'%len(FIRES),m_fireclip(r.randrange(FC*FR)),False); fx=r.choice((-1,1))
    o=mesh('flame',[(-w*fx,0,-.02*s),(w*fx,0,-.02*s),(w*fx,0,h-.02*s),(-w*fx,0,h-.02*s)],[(0,1,2,3)],[m],smooth=False,parent=parent); uv=o.data.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv',[0,0,1,0,1,1,0,1]); o.location=p; o.visible_shadow=False; o.visible_diffuse=False
    c=o.constraints.new('LOCKED_TRACK'); c.track_axis='TRACK_NEGATIVE_Y'; c.lock_axis='LOCK_Z'; SC.CAMTRK.append(c)
    # charred logs with glowing undersides
    lm=mat('charlog',lambda n: n.adds(n.bsdf(n.mix(n.noise(n.obj(),14,4),(.012,.010,.009),(.07,.055,.045)),.9),n.emit((1,.16,.015),n.math('MULTIPLY',n.rng(n.noise(n.obj(),9,4),.56,.70),4.0)))); g=Geo()
    for i in range(6): a=i/6*6.28+r.uniform(-.3,.3); d=Vector((math.cos(a),math.sin(a),0)); g.add(*tube([d*s*.52+Vector((0,0,.03*s)),d*s*.26+Vector((0,0,.13*s)),d*s*.02+Vector((0,0,.27*s))],[.055*s,.062*s,.045*s],9))
    q=g.obj('logs',[lm],parent) if parent else g.obj('logs',[lm]); q.location=p; q.visible_shadow=False
    E=260*s*s; L=light('POINT',p+Vector((0,0,.8*s)),E,(1,.42,.13),.3*s,parent); FIRES[-1][2]=L; FIRES[-1][3]=E

# ================================================================== medieval
def m_window(c=(1,.40,.11),st=2.4): return glow(c,st)
def castle(m,mw):
    g=Geo(); r=random.Random(3)
    def tower(x,y,R,h,cone=True):
        g.add(*revolve([0,.2,h-1,h-.6,h],[R*1.1,R,R,R*1.18,R*1.18],28),M=Matrix.Translation((x,y,0))@Matrix.Rotation(-math.pi/2,4,'Y'))
        for k in range(12): a=k/12*6.283; g.add(*box((x+R*1.1*math.cos(a),y+R*1.1*math.sin(a),h+.4),(.55,.55,.9)),smooth=False)
        if cone: g.add(*revolve([h,h+R*2.6],[R*1.05,.02],28),m=2,M=Matrix.Translation((x,y,0))@Matrix.Rotation(-math.pi/2,4,'Y')); g.add(*tube([(x,y,h+R*2.5),(x,y,h+R*2.5+2)],.05,5),m=2); g.add([(x,y,h+R*2.5+2),(x-1.8,y,h+R*2.5+1.6),(x,y,h+R*2.5+1.1)],[(0,1,2)],m=3)
        for k in range(3): a=r.uniform(3.4,6.0); z=r.uniform(.35,.9)*h; g.add(*box((x+R*math.cos(a),y+R*math.sin(a),z),(.22,.22,.75)),m=1,smooth=False)
    def wall(x0,x1,y,h): 
        g.add(*box(((x0+x1)/2,y,h/2),(x1-x0,2,h)),smooth=False); n=int((x1-x0)/1.4); [g.add(*box((x0+.7+i*1.4,y-.8,h+.4),(.7,.5,.9)),smooth=False) for i in range(n)]
    wall(-22,22,0,9); tower(-22,0,3.2,14); tower(22,0,3.2,14); tower(-5,-.5,2.6,12); tower(5,-.5,2.6,12); g.add(*box((0,10,11),(17,12,22)),smooth=False); tower(-8.5,5,2.4,27); tower(8.5,5,2.4,25); tower(-8.5,16,2.4,24); tower(9,16,3.0,33)
    for i in range(10): g.add(*box((r.uniform(-7.5,7.5),3.95,r.uniform(5,20)),(.34,.2,.95)),m=1,smooth=False)
    # buttresses, string courses, hoardings and a keep roof break up the plain walls
    for x in np.arange(-19,20,4.2): g.add(*box((x,-1.25,3.6),(.9,.8,7.2)),smooth=False)
    for z in(7.3,14.5,21.4): g.add(*box((0,10,z),(17.5,12.5,.35)),smooth=False)
    for x in np.arange(-7.5,8,2.5): g.add(*box((x,3.8,11),(.7,.6,21.8)),smooth=False)
    for x in np.arange(-8,8.1,1.6): g.add(*box((x,3.9,22.5),(.8,.6,1.1)),smooth=False)
    g.add([(-8,5,22),(8,5,22),(8,15.5,22),(-8,15.5,22),(-5,10.2,28),(5,10.2,28)],[(0,1,5,4),(2,3,4,5),(1,2,5),(3,0,4)],m=2,smooth=False); g.add(*box((0,-1.2,2.4),(3.2,.5,4.8)),m=2,smooth=False)
    return g.obj('castle',m)
def medieval():
    s=bpy.context.scene; rot=1.75; el=.045; sd=Vector((math.cos(el)*math.cos(rot),math.cos(el)*math.sin(rot),math.sin(el)))
    SC.photosky(s,'belfast_sunset_puresky',rot,.85,3.4,(1,.45,.22),D=300,H=26,tint=(1.02,.86,1.0),haze=(1.05,.80,.86),hz=.80,elev=.05,fogh=.03); rng=np.random.default_rng(5); X0=6.2*24-60; X1=X0+230
    hh=lambda x,y: terr(x+900,y)*1.2+max(0,y-45)*.10
    v,f=grid(X0-30,X1+80,-50,260,220,150,hh); mesh('g',v,f,[mat('soil',SC.m_scan('aerial_grass_rock',9.0,(.80,.80,.62),.95,bump=.12,mix=('brown_mud_dry',3.0,.05,.46,.60)))])
    ts=[tuft(i,30,.7,.2,.012,((.035,.045,.014),(.15,.15,.05))) for i in range(5)]; n=52000; x=rng.uniform(X0,X1,n); y=np.where(rng.random(n)<.75,rng.uniform(-8,30,n),rng.uniform(28,90,n)); scatter('grass',[(a,b,hh(a,b)-.03) for a,b in zip(x,y)],rng.uniform(0,6.28,n),rng.uniform(.5,1.3,n),ts)
    stone=mat('stone',SC.m_scan('castle_brick_02_red' if 0 else 'medieval_blocks_03',3.4,(.92,.86,.82),.85,bump=.10,obj=True,macro=.5,ms=.12)); win=mat('win',m_window()); roof=mat('roof',SC.m_scan('rustic_stone_wall_02',2.4,(.42,.34,.38),.7,bump=.06,obj=True)); red=mat('ban',flat((.4,.02,.02),.8))
    c=castle([stone,win,roof,red],None); cx=X0+62; c.location=(cx,70,hh(cx,70)-1.5); c.scale=(1.05,)*3; c.rotation_euler=(0,0,.12)
    tr=[acacia(20+i,7,(.020,.034,.012),False) for i in range(3)]; n=60; x=rng.uniform(X0,X1+60,n); y=26+rng.random(n)**1.2*120; q=(abs(x-cx)>40)|(y<50); scatter('trees',[(a,b,hh(a,b)-.1) for a,b in zip(x[q],y[q])],rng.uniform(0,6.28,q.sum()),rng.uniform(.7,1.4,q.sum()),tr)
    wood=mat('wd',SC.m_scan('weathered_planks',1.6,(.62,.50,.40),.55,bump=.02,obj=True))
    rx=rng.uniform(X0,X1,120); ry=rng.uniform(2,70,120); rocks([(a,b,s) for a,b,s in zip(rx,ry,.25/rng.random(120)**.6) if s<3.5],hh,3,tint=(.75,.76,.80),gain=.75); cloth=mat('sail',flat((.45,.38,.28),.9))
    # windmills
    for x,y,a in((X0+118,34,.4),(X0+14,40,1.0)):
        g=Geo(); g.add(*revolve([0,8],[2.6,1.7],20),m=0,M=Matrix.Rotation(-math.pi/2,4,'Y')); g.add(*revolve([8,10],[1.95,.1],20),m=1,M=Matrix.Rotation(-math.pi/2,4,'Y')); o=g.obj('mill',[stone,roof]); o.location=(x,y,hh(x,y)-.2)
        g=Geo()
        for k in range(4):
            M=Matrix.Rotation(a+k*math.pi/2,4,'Y'); g.add(*box((0,0,3.6),(.16,.16,7)),M=M,smooth=False); g.add(*box((.55,0,4.2),(1.0,.04,5.2)),m=1,M=M,smooth=False)
            for j in range(9): g.add(*box((.55,-.05,1.7+j*.62),(1.1,.07,.07)),M=M,smooth=False)
        b=g.obj('blades',[wood,cloth],o); b.location=(0,-2.4,8.0)
        b.rotation_euler=(0,0,0); b.keyframe_insert('rotation_euler',frame=100); b.rotation_euler=(0,4,0); b.keyframe_insert('rotation_euler',frame=300)
    # besieging army: pikes, banners, trebuchets, campfires
    g=Geo(); r=random.Random(2)
    for i in range(520):
        x=r.uniform(X0+20,X1-20); y=r.uniform(13,30); z=hh(x,y); h=r.uniform(1.65,1.9); g.add(*revolve([0,.9,1.35,1.42,1.5],[.16,.24,.20,.09,.09],8),m=2,M=Matrix.Translation((x,y,z))@Matrix.Rotation(-math.pi/2,4,'Y')); g.add(*revolve([1.48,1.6,1.75,1.82],[.10,.14,.12,.02],8),m=1,M=Matrix.Translation((x,y,z))@Matrix.Rotation(-math.pi/2,4,'Y'))
        a=r.uniform(-.12,.12); g.add(*tube([(x+.25,y,z+.2),(x+.25+a*3.6,y+r.uniform(-.3,.3),z+3.8)],.022,5),m=0)
        if i%16==0: X,Z=x+.25,z+3.2; g.add(*tube([(X,y,z),(X,y,z+5)],.04,5),m=0); g.add([(X-1.7*t,y+.12*math.sin(t*6+i),z+4.9-q*1.3-.1*t) for t in np.linspace(0,1,8) for q in(0,1)],[(2*k,2*k+1,2*k+3,2*k+2) for k in range(7)],m=3)
    g.obj('army',[wood,mat('helm',flat((.35,.35,.37),.35,1.0)),mat('gamb',flat((.05,.04,.035),.9)),red])
    for x,y in((X0+96,27),(X0+118,33),(X0+180,30)):
        g=Geo(); [g.add(*box((sx*1.2,sy*2.2-0,1.6),(.3,.3,5.5)),smooth=False,M=Matrix.Rotation(sy*.38,4,'X')) for sx in(1,-1) for sy in(1,-1)]; g.add(*box((0,0,.2),(3,6.5,.4)),smooth=False); g.add(*box((0,0,0),(.3,11,.35)),smooth=False,M=Matrix.Translation((0,1.4,4.3))@Matrix.Rotation(.75,4,'X')); g.add(*box((0,-3,1.6),(1.7,1.5,1.7)),smooth=False); o=g.obj('treb',[wood]); o.location=(x,y,hh(x,y)); o.rotation_euler=(0,0,-1.3)
    for i in range(9): x=X0+30+i*19+r.uniform(-5,5); y=r.uniform(10,26); fire(Vector((x,y,hh(x,y))),r.uniform(.7,1.3))
    sr=np.random.default_rng(12); P=[(X0+sr.uniform(0,230),sr.uniform(12,62),0) for _ in range(46)]; P=[(a,b,hh(a,b)+sr.uniform(.5,5)) for a,b,_ in P]; SC.cards('msmoke',['smoke0','smoke2','smoke3','wisp0','wisp1','wisp2'],P,sr.uniform(4,12,46),(.95,.40,.24),(.16,.13,.19),flips=sr.choice([-1,1],46),dens=.42,roll=sr.uniform(-.4,.4,46),fade=(4,12),core=(.30,.09,.02),seed=12)
    import heroes as H
    gg,ms,L,_=H.arrow(); ar=gg.obj('arr',[mat('va%d'%i,m) for i,m in enumerate(ms)]); fls=[]
    for k in range(4):   # burning pitch below the head, flame dragged back along the shaft
        o=mesh('fl%d'%k,[(1.72,0,-.42),(1.72,0,.42),(-1.35,0,.42),(-1.35,0,-.42)],[(0,1,2,3)],[mat('ftip%d'%k,m_fireclip(k*23,3.0),False)],smooth=False); uv=o.data.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv',[.24,.03,.76,.03,.76,.82,.24,.82]); fls.append(o)
    vol=empty('volley'); rr=np.random.default_rng(8); n=64
    P=np.stack([rr.uniform(-34,26,n),rr.uniform(1.8,24,n),rr.uniform(-1.4,6.5,n)],1); R=np.stack([np.zeros(n),rr.normal(-.02,.04,n),rr.normal(0,.03,n)],1); scatter('volA',P,R,np.full(n,.55),[ar],vol); scatter('volF',P[::2]+np.array([0,0,0]),R[::2],np.full(len(P[::2]),.55),fls,vol)
    def rig(T): u=T-6.2; return (T*24.0,0,4.3+.5*math.sin(u*.9)),(0,-.03*math.cos(u*.9),0)
    def key(T,f): p,_=rig(T); vol.location=(p[0]+(T-8)*1.6,0,4.3+.25*math.sin(T)); vol.keyframe_insert('location',frame=f)
    return rig,dict(key=key,fill=((.92,.80,.95),17,5))

# ================================================================== sea battle
def shipmesh(ms,seed=0):
    g=Geo(); n=40; k=14; V=[]
    for i in range(n):
        t=i/(n-1); x=-9+18*t; w=2.5*(1-max(0,(t-.62)/.38)**2.2)*(.72+.28*min(1,t*5)); dk=2.3+1.5*max(0,(.28-t)/.28)+.9*max(0,(t-.75)/.25)
        for j in range(k): a=j/(k-1); s=math.sin(a*math.pi/2)**.55; V.append((x+.9*a*(t>.8)*(t-.8)*4,w*s*(1-.10*a*a),-1.2+(dk+1.2)*a**1.15))
    for sgn in(1,-1): g.add([(a,b*sgn,c) for a,b,c in V],[(i*k+j,(i+1)*k+j,(i+1)*k+j+1,i*k+j+1) for i in range(n-1) for j in range(k-1)],m=0)
    top=[]; [top.extend([V[i*k+k-1],(V[i*k+k-1][0],-V[i*k+k-1][1],V[i*k+k-1][2])]) for i in range(n)]; g.add([(a,b,c-.35) for a,b,c in top],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(n-1)],m=1)
    g.add([V[j] for j in range(k)]+[(a,-b,c) for a,b,c in V[:k]],[(j,j+1,k+j+1,k+j) for j in range(k-1)],m=1)
    for s in(1,-1):
        for i in range(11): x=-6+i*1.12; g.add(*box((x,s*2.36*(1-max(0,(x-2.5)/9)**2),1.05),(.5,.25,.42)),m=3,smooth=False); g.add(*tube([(x,s*2.2*(1-max(0,(x-2.5)/9)**2),1.05),(x,s*2.95*(1-max(0,(x-2.5)/9)**2),1.1)],.11,8),m=3)
        for z in(.55,1.5): g.add(*tube([(p[0],s*(p[1]+.03),p[2]) for i in range(n) for p in[V[i*k+int(k*(.52 if z<1 else .72))]]],.055,6),m=4)
    for i in range(5): g.add(*box((-9.05,-1.3+i*.65,2.6),(.1,.42,.6)),m=5,smooth=False)
    r=random.Random(seed)
    for x,h in((-5.2,12),(0,15),(5,13)):
        g.add(*tube([(x,0,1),(x,0,h)],[.2,.07],8),m=1)
        for a,b,w in((.24,.50,3.9),(.53,.76,3.1),(.79,.95,2.1)):
            z0,z1=h*a,h*b; g.add(*tube([(x,-w,z1),(x,w,z1)],.07,6),m=1); q=[]
            for i in range(9):
                for j in range(9): u=i/8;vv=j/8; q.append((x+1.15*math.sin(u*math.pi)**.7*math.sin((1-vv)*math.pi*.62+.25)+.05*r.random(),(-1+2*u)*w*(1.05+.12*(1-vv)),z0+(z1-z0)*vv))
            g.add(q,[(i*9+j,(i+1)*9+j,(i+1)*9+j+1,i*9+j+1) for i in range(8) for j in range(8)],m=2)
        for s in(1,-1): [g.add(*tube([(x-1+.5*i,s*2.2,2),(x,0,h*.76)],.018,4),m=3) for i in range(5)]
    g.add(*tube([(8.3,0,2.9),(13,0,5.0)],[.18,.06],8),m=1); [g.add([(5,0,z),(12.6-i*1.6,0,4.7-i*.6),(6.2,0,3.6)],[(0,1,2)],m=2) for i,z in enumerate((11.5,9.5))]
    [g.add(*tube([(a,0,b),(c,0,d)],.018,4),m=3) for a,b,c,d in((5,12.6,13,5),(0,14.8,5,12.6),(-5.2,11.8,0,14.8),(-9,4,-5.2,11.8))]; return g.obj('tallship',ms)
def sea():
    s=bpy.context.scene; rot=1.45; el=.16; sd=Vector((math.cos(el)*math.cos(rot),math.cos(el)*math.sin(rot),math.sin(el)))
    SC.photosky(s,'kloppenheim_07_puresky',rot,.80,2.6,(1,.90,.74),D=260,H=34,tint=(.86,.98,1.08),haze=(.88,.98,1.02),hz=.72,elev=.34,fogh=.05,sat=.9)
    X0=9.8*24
    me=bpy.data.meshes.new('oc'); o=link(bpy.data.objects.new('ocean',me)); m=o.modifiers.new('o','OCEAN'); m.geometry_mode='GENERATE'; m.repeat_x=5; m.repeat_y=4; m.resolution=13; m.viewport_resolution=13; m.spatial_size=60; m.size=1; m.wave_scale=2.6; m.wave_scale_min=.02; m.choppiness=1.25; m.wind_velocity=15; m.wave_alignment=.35; m.use_normals=False; m.use_foam=True; m.foam_coverage=.12; m.foam_layer_name='foam'; m.random_seed=3
    m.time=1.0; m.keyframe_insert('time',frame=int(9*20.5)); m.time=5.6; m.keyframe_insert('time',frame=int(13.4*20.5)); [setattr(k,'interpolation','LINEAR') for fc in o.animation_data.action.fcurves for k in fc.keyframe_points]
    def wat(n):
        p=n.pos(); b=n.math('ADD',n.noise(p,3.2,6,.62),n.math('MULTIPLY',n.noise(p,11,5,.6),.4)); fo=n('ShaderNodeVertexColor',dict(layer_name='foam')).outputs[0]; fm=n.math('MULTIPLY',n.rng(n.sep(fo)[0],.05,.7),n.rng(n.noise(p,5,8,.7),.38,.62))
        w=n.bsdf((.006,.028,.034),.07,0,n.bump(b,.35,.12),IOR=1.33); return n.mixs(fm,w,n.bsdf((.7,.76,.78),.9))
    me.materials.append(mat('water',wat)); o.location=(X0-90,-110,-.2)
    sh=[]
    for i in('dutch_ship_large_01','dutch_ship_large_02'):
        ob=SC.grab(i,None,gain=1.0,tint=(1.0,.92,.82)); g=empty('S'+i); V=[o for o in ob]
        bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in V]; bpy.context.view_layer.objects.active=V[0]; bpy.ops.object.join(); j=bpy.context.view_layer.objects.active; bpy.data.objects.remove(g)
        me=j.data; c=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',c); c=c.reshape(-1,3); c=np.stack([-c[:,1],c[:,0],c[:,2]],1); hz=c[:,2]; print('SHIP',i,c.min(0),c.max(0)); me.vertices.foreach_set('co',c.ravel()); me.update(); j.matrix_basis=Matrix.Identity(4); sh.append(j)
    pos=[(X0+2,44,.0,1.2),(X0+36,62,3.05,1.3),(X0+58,38,.15,1.15),(X0+96,74,.1,1.4),(X0-34,58,.0,1.2),(X0+112,46,3.2,1.2),(X0+22,95,.2,1.4),(X0-70,40,.1,1.1)]
    ships=[]
    for i,(x,y,r,z) in enumerate(pos):
        q=sh[i%2] if i<2 else link(bpy.data.objects.new('sh',sh[i%2].data)); q.location=(x,y,-.5); q.scale=(z,)*3; ships.append((q,r,i,(x,y)))
    rr=np.random.default_rng(4); P=[];Z=[]
    for x,y,r,z in pos:
        for i in range(10): u=rr.random(); P.append((x+rr.uniform(-13,13),y-5-u*9,1.6+rr.random()*2.2+3.5*u*rr.random())); Z.append(rr.uniform(2.2,6.5)*(.7+.6*u))
    for i in range(13): P.append((X0+rr.uniform(-70,150),rr.uniform(5,30),rr.uniform(.8,4))); Z.append(rr.uniform(4,10))
    SC.cards('puffs',['smoke0','smoke1','smoke2','smoke3','smoke4','wisp0','wisp1'],P,Z,(.72,.64,.53),(.17,.19,.215),flips=rr.choice([-1,1],len(P)),dens=.72,roll=rr.uniform(-.5,.5,len(P)),fade=(4,11),seed=4)
    fl=[]; fm=mat('muz',lambda n:n.mixs(n.math('POWER',n.math('SUBTRACT',1.0,n('ShaderNodeLayerWeight',Blend=.4).outputs['Facing']),1.5),n.transp(),n.emit((1,.42,.10),16.0)),False); v,f=ico(3)
    for i in range(16):
        x,y,r,z=pos[[0,2,1,5,0,2][i%6]]; o=mesh('fl',[q*np.array([.32,.9,.32])*(1+.4*mn.noise(Vector(q*2))) for q in v],f,[fm]); o.location=(x-6+rr.uniform(0,11),y-4.0*z*.95,1.3); L=light('POINT',o.location-Vector((0,1.2,0)),0,(1,.5,.18),.5); fl.append((o,L,9.5+i*.23+rr.uniform(-.05,.05)))
    def key(T,f):
        for q,r,i,_ in ships: q.rotation_euler=(.07*math.sin(T*1.3+i),.05*math.sin(T*1.1+i*2),r); q.keyframe_insert('rotation_euler',frame=f)
    def upd(T):
        for o,L,t in fl: a=T-t; k=max(0,1-a/.16) if a>=0 else 0; o.hide_render=k<=0; o.scale=(.6+k,)*3; L.data.energy=2600*k
    def rig(T): u=T-9.8; return (T*24.0,0,4.6-.35*math.sin(u*1.2)),(0,.03*math.cos(u*1.2),0)
    return rig,dict(key=key,update=upd,fill=((.8,.92,1),26,5))

# ================================================================== industry
def loco(m):
    """m: iron, brass, glow, wood, window, red"""
    g=Geo(); C=lambda x0,x1,r,z,mm,n=36: g.add(*revolve([x0,x0+.02,x1-.02,x1],[r*.96,r,r,r*.96],n),m=mm,M=Matrix.Translation((0,0,z)))
    C(-2.2,4.2,.92,2.35,0); C(4.2,5.3,1.0,2.35,0); C(5.3,5.42,.85,2.35,1)
    for x in(-1.6,-.2,1.2,2.6,4.15): C(x,x+.10,.95,2.35,1)
    up=Matrix.Rotation(-math.pi/2,4,'Y'); g.add(*revolve([3.1,3.9,4.3,4.5],[.26,.24,.42,.40],24),m=0,M=Matrix.Translation((4.7,0,0))@up); g.add(*revolve([3.1,3.6,3.85],[.42,.40,.05],24),m=1,M=Matrix.Translation((2.0,0,0))@up); g.add(*revolve([3.1,3.45,3.7],[.34,.32,.05],24),m=1,M=Matrix.Translation((.3,0,0))@up)
    g.add(*box((-3.3,0,2.7),(2.2,2.3,2.9)),smooth=False); g.add(*box((-3.35,0,4.25),(2.8,2.6,.14)),smooth=False); [g.add(*box((-3.3,s*1.16,3.3),(1.1,.04,.8)),m=2,smooth=False) for s in(1,-1)]
    g.add(*box((1,0,1.25),(9.4,1.5,.3)),smooth=False); g.add(*box((5.9,0,1.15),(.25,2.4,.4)),m=5,smooth=False); g.add(*revolve([5.42,5.75],[.24,.28],20),m=1,M=Matrix.Translation((0,0,3.3))); g.add(*revolve([5.75,5.76],[.25,.25],20),m=2,M=Matrix.Translation((0,0,3.3)))
    for x,r in((-1.9,.95),(.2,.95),(2.3,.95),(4.3,.5),(5.3,.5)):
        for s in(1,-1):
            a=np.linspace(0,2*math.pi,29); g.add(*tube([(x+r*math.cos(t),s*.86,r+.02+r*math.sin(t)) for t in a],.075,6),m=0); [g.add(*tube([(x,s*.86,r),(x+r*math.cos(t),s*.86,r+r*math.sin(t))],.035,5),m=5) for t in np.linspace(0,2*math.pi,12,endpoint=False)]
    [g.add(*tube([(-1.9,s*1.02,.55),(2.3,s*1.02,.55)],.07,6),m=1) for s in(1,-1)]; [g.add(*tube([(2.3,s*1.05,.55),(4.7,s*1.05,.98)],.06,6),m=1) for s in(1,-1)]; [g.add(*box((4.9,s*1.0,1.0),(1.1,.5,.6)),smooth=False) for s in(1,-1)]
    g.add(*box((-6.8,0,1.9),(4,2.1,1.6)),smooth=False)
    for c in range(5):
        x=-14.6-c*11.2; g.add(*box((x,0,2.5),(10.4,2.4,2.4)),m=5,smooth=False); g.add(*revolve([x-5.3,x+5.3],[1.36,1.36],24),m=0,M=Matrix.Translation((0,0,3.05))@Matrix.Scale(.62,4,(0,0,1))); [g.add(*box((x-4.4+i*1.1,s*1.21,2.95),(.72,.04,.85)),m=4,smooth=False) for i in range(9) for s in(1,-1)]; g.add(*box((x,0,1.0),(9.5,1.6,.5)),smooth=False)
        for xx in(-3.8,-2.7,2.7,3.8): [g.add(*revolve([-.06,.06],[.45,.45],18),M=Matrix.Translation((x+xx,s*.86,.46))@Matrix.Rotation(math.pi/2,4,'Z')) for s in(1,-1)]
    return g.obj('loco',m)
def industry():
    s=bpy.context.scene; sd=Vector((.1,.98,.16)).normalized()
    SC.photosky(s,'qwantani_dusk_2_puresky',1.47,.26,.9,(1,.55,.32),D=210,H=34,tint=(.82,.94,1.12),haze=(.92,.88,.92),hz=.62,sat=.72,elev=.10,fogh=.10); X0=12.6*24-40; X1=X0+240; r=random.Random(6); rr=np.random.default_rng(6)
    v,f=grid(X0-20,X1+40,-40,140,130,90,lambda x,y:.1*mn.fractal(Vector((x*.2,y*.2,0)),1,2,3)); mesh('g',v,f,[mat('cob',SC.m_scan('cobblestone_floor_08',3.0,(.72,.70,.74),.55,bump=.07,rough=(.10,.75),wet=.9,spec=.5,macro=.4))])
    brick=mat('brk',SC.m_scan('red_brick_03',2.6,(.78,.62,.56),.62,bump=.03,obj=True,macro=.55,ms=.15))
    def fwin(n):
        p=n.obj(); s_=n.sep(p); a=n.math('ADD',s_[0],s_[1]); bx=n.math('FLOORED_MODULO',n.math('MULTIPLY',a,2.4),1.0); bz=n.math('FLOORED_MODULO',n.math('MULTIPLY',s_[2],2.1),1.0); m=n.math('MULTIPLY',n.math('GREATER_THAN',bx,.13),n.math('GREATER_THAN',bz,.13))
        lit=n.rng(n('ShaderNodeTexWhiteNoise',Vector=n.vmath('FLOOR',n.scale(p,(.45,.45,.32)))).outputs[0],.40,.55,.05,1.0); dirt=n.rng(n.noise(p,1.7,5,.7),.25,.7,.35,1.25); g_=n.emit(n.mix(n.noise(p,.6,2),(1,.36,.09),(1,.60,.24)),n.math('MULTIPLY',n.math('MULTIPLY',lit,dirt),3.4)); gl_=n.adds(n.bsdf((.02,.02,.02),.12),g_); return n.mixs(m,n.bsdf((.02,.018,.016),.6),gl_)
    win=mat('fw',fwin); iron=mat('irn',SC.m_scan('rusty_metal_02',1.5,(.34,.33,.35),.55,bump=.012,obj=True,metal=.7,rough=(.12,.75))); brass=mat('brs',flat((.72,.46,.16),.25,1.0)); lamp=mat('lmp',glow((1,.55,.20),5.5)); red=mat('rd',flat((.14,.018,.012),.4))
    g=Geo()
    for i in range(15):
        x=X0+i*17+r.uniform(-3,3); y=r.uniform(44,84); w=r.uniform(11,19); d=12; h=r.uniform(8,17); g.add(*box((x,y,h/2),(w,d,h)),smooth=False); k=int(w/2.2); nz=int(h/3.2)
        for a in range(3): t=w/3; b=x-w/2+a*t; g.add([(b,y-d/2,h),(b+t,y-d/2,h),(b,y-d/2,h+2.4),(b,y+d/2,h),(b+t,y+d/2,h),(b,y+d/2,h+2.4)],[(0,1,2),(3,5,4),(0,2,5,3),(1,4,5,2)],m=2,smooth=False)
        for a in range(k):
            for b in range(nz): g.add(*box((x-w/2+1.2+a*2.2,y-d/2-.02,1.9+b*3.1),(1.25,.08,1.9)),m=1,smooth=False)
        if i%2==0: H=r.uniform(24,38); g.add(*revolve([0,H-1,H-.8,H],[1.5,.95,1.15,1.15],24),M=Matrix.Translation((x+r.uniform(-4,4),y+r.uniform(-3,8),0))@Matrix.Rotation(-math.pi/2,4,'Y'))
    g.obj('fact',[brick,win,iron])
    P=[];Z=[];SM=['smoke0','smoke1','smoke2','smoke3','smoke4']
    for i in range(8):
        x=X0+i*34; y=62; [(P.append((x+j*3.4+rr.normal(0,1.0),y+rr.normal(0,1.5),30+j*2.6+rr.normal(0,1.0))),Z.append(3.4+j*1.35)) for j in range(9)]
    SC.cards('chsm',SM,P,Z,(.62,.36,.27),(.10,.09,.12),flips=rr.choice([-1,1],len(P)),dens=.80,roll=rr.uniform(-.6,.6,len(P)),seed=6)
    P=[(X0+rr.uniform(-10,240),rr.uniform(8,60),rr.uniform(.5,9)) for _ in range(40)]; SC.cards('fsteam',['wisp0','wisp1','smoke2'],P,rr.uniform(4,10,40),(.55,.36,.26),(.12,.11,.13),flips=rr.choice([-1,1],40),dens=.38,roll=rr.uniform(-.4,.4,40),fade=(4,11),seed=7)
    # train on a viaduct running alongside
    lo=loco([iron,brass,lamp,brick,mat('cw',glow((1,.55,.20),2.2)),red]); tr=empty('train'); lo.parent=tr; lo.rotation_euler=(0,0,0)
    P=[];Z=[]
    for j in range(44): P.append((4.4-j*1.25-rr.random(),rr.normal(0,.3+.03*j),5.1+2.1*math.log1p(j*.5)+rr.normal(0,.3))); Z.append(.95+.17*j)
    SC.cards('trsm',SM,P,Z,(1.0,.62,.42),(.17,.15,.18),flips=rr.choice([-1,1],len(P)),dens=.85,parent=tr,roll=rr.uniform(-.8,.8,len(P)),core=(.16,.07,.02),seed=8); light('POINT',(6.4,0,3.4),900,(1,.6,.28),.3,tr); light('POINT',(-3.3,0,1.6),180,(1,.3,.08),.3,tr)
    g=Geo(); 
    for i in range(44): x=X0-30+i*7.0; g.add(*box((x,24,2.6),(1.0,3.4,5.2)),smooth=False); g.add(*box((x,24,5.0),(2.6,3.8,.6)),smooth=False)
    g.add(*box((X0+110,24,5.45),(330,4.4,.5)),smooth=False); g.obj('viad',[brick]); 
    g=Geo(); [g.add(*box((X0+110,24+y,5.75),(330,.08,.14)),smooth=False) for y in(-.86,.86)]; g.obj('rail',[brass])
    # Edison bulbs: a string of filaments right beside the bullet's path + street lamps
    gl=mat('blb',lambda n:n.mixs(n('ShaderNodeFresnel',IOR=1.35).outputs[0],n.transp(),n('ShaderNodeBsdfGlossy',Roughness=.03).outputs[0]),False); fil=mat('fil',glow((1,.42,.09),11),False); g=Geo(); u=np.linspace(0,1,22); rad=np.where(u<.25,.10,.10+.17*np.sin(np.clip((u-.25)/.75,0,1)*math.pi)**.8)
    dn=Matrix.Rotation(math.pi/2,4,'Y'); g.add(*revolve(u*.75,np.maximum(rad*np.sqrt(np.clip((1-u)*12,0,1)),.004),24),m=0,M=dn); g.add(*revolve([-.16,.12],[.105,.105],18),m=1,M=dn); g.add(*tube([(.09*math.sin(t*2.2),.09*math.cos(t*2.2),-.30-.02*t-.07*(int(t*1.9)%2)) for t in np.linspace(0,9,40)],.006,5),m=2); g.add(*tube([(0,0,.1),(0,0,4)],.012,5),m=3)
    bulb=g.obj('bulb',[gl,brass,fil,iron]); P=[];xx=X0-20
    while xx<X1: P.append((xx,3.4+2.6*rr.random(),5.5+rr.uniform(-.35,1.0))); P.append((xx+3,-7.5-rr.random()*2,5.6+rr.uniform(-.3,1.0))); xx+=6.4
    scatter('bulbs',P,rr.uniform(0,6.28,len(P)),np.full(len(P),.85),[bulb]); [light('POINT',(X0+i*18.5,2.6,4.6),80,(1,.58,.24),.15) for i in range(13)]
    g=Geo(); g.add(*tube([(0,0,0),(0,0,3.6)],[.09,.05],8)); g.add(*revolve([3.6,3.7,4.2,4.4],[.1,.2,.28,.02],6),m=1,M=Matrix.Rotation(-math.pi/2,4,'Y')); L=g.obj('lampost',[iron,lamp]); P=[(X0-10+i*13,9.5,0) for i in range(20)]; scatter('posts',P,np.zeros(20),np.full(20,1.0),[L]); [light('POINT',(X0-10+i*26,9,4),260,(1,.6,.28),.3) for i in range(9)]
    def key(T,f): tr.location=(T*24.0-25+(T-13)*11.5,24,5.8); tr.keyframe_insert('location',frame=f)
    def rig(T): return (T*24.0,0,4.3+.12*math.sin(T)),(0,0,0)
    return rig,dict(key=key,fill=((.72,.82,1),44,7))
