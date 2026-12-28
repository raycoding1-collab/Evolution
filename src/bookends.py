"""blender -b -P bookends.py -- OUT SHOT W H SPP [frames] [png]   shots: open1 open2 open3 end"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import lib; from lib import *; import worlds as W, scans as SC, heroes as H, people as PP, time
a=sys.argv[sys.argv.index('--')+1:]; OUT,SH,w,h,spp=a[0],a[1],int(a[2]),int(a[3]),int(a[4]); sel=a[5] if len(a)>5 else 'all'; png='png' in a[6:]
N=dict(open1=60,openf=36,open2=32,open3=30,end=140)[SH]; fr=list(range(N)) if sel=='all' else (list(range(int(sel.split('-')[0]),int(sel.split('-')[1])+1)) if '-' in sel else [int(x) for x in sel.split(',')])
s=reset(); setup(s,w,h,spp); s.cycles.denoising_prefilter='ACCURATE'; os.makedirs(f'{OUT}/{SH}',exist_ok=True); t_=time.time(); s.frame_start=-2; s.frame_end=N+2
if png: s.render.image_settings.file_format='PNG'; s.render.image_settings.color_depth='8'; s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'
cam=link(bpy.data.objects.new('cam',bpy.data.cameras.new('cam'))); s.camera=cam; cam.data.dof.use_dof=True; cam.data.clip_end=20000; cam.data.clip_start=.01
def shot(keys):
    """(frame, pos, look, lens, focusdist, fstop)"""
    for f in range(-2,N+3):
        i=max([k for k in range(len(keys)) if keys[k][0]<=f] or [0]); j=min(i+1,len(keys)-1); A,B=keys[i],keys[j]; u=0 if i==j else (f-A[0])/(B[0]-A[0]); u=min(1,max(0,u)); L=lambda x,y:np.array(x,float)*(1-u)+np.array(y,float)*u
        sh=np.array([mn.noise(Vector((f*.05,k*5.1,.7))) for k in range(6)]); p=L(A[1],B[1])+sh[:3]*.012; q=L(A[2],B[2])+sh[3:]*.015; cam.location=p; cam.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler('XYZ',cam.rotation_euler); cam.data.lens=float(L(A[3],B[3])); cam.data.dof.focus_distance=float(L(A[4],B[4])); cam.data.dof.aperture_fstop=float(L(A[5],B[5]))
        cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_euler',frame=f); cam.data.keyframe_insert('lens',frame=f); cam.data.dof.keyframe_insert('focus_distance',frame=f); cam.data.dof.keyframe_insert('aperture_fstop',frame=f)
def held_rock(hand,rel,vel,size,grav=(0,0,-1.2)):
    g,ms,L,_=H.rock(); o=g.obj('rock',[mat('rk',ms[0],False)]); o.rotation_mode='QUATERNION'; o.scale=(size/1.5,)*3; fs=sorted(hand)
    for f in fs:
        if f<=rel: p,q=hand[f]; o.location=p; o.rotation_quaternion=q
        else: t=(f-rel)/24; p,q=hand[rel]; o.location=p+Vector(vel)*t+Vector(grav)*t*t*.5; o.rotation_quaternion=Quaternion((.3,.9,.2),t*7)@q
        o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
    return o
from mathutils import Quaternion
R=range(-2,N+3)
if SH.startswith('open'):
    rot={'open1':1.62,'openf':2.25,'open2':1.75,'open3':2.55}[SH]; W.savanna_base(rot,{'open1':.10,'openf':.16,'open2':.13,'open3':.17}[SH]); rng=np.random.default_rng(5); terr=lambda x,y: W.terr(x*1.0+700,y)*.5
    z0=terr(0,0); 
    hill=lambda x,y: terr(x,y)+1.1*math.exp(-((x/9)**2+((y-1)/6)**2))-.0
    v,f=grid=W.grid(-70,90,-30,260,170,200,hill); mesh('g',v,f,[mat('soil',SC.m_scan('red_laterite_soil_stones',2.2,(1.0,.80,.58),.85,bump=.04,mix=('dry_ground_rocks',3.0,.2,.42,.58)))])
    ts=[W.tuft(i,60,.62,.17,.0034) for i in range(6)]; n=26000; x=rng.normal(0,11,n); y=np.where(rng.random(n)<.75,rng.uniform(-9,14,n),rng.uniform(10,60,n)); keep=(np.hypot(x,y)>.35); x,y=x[keep],y[keep]; near=np.hypot(x,y)<1.5; W.scatter('grass',[(p,q,hill(p,q)-.02) for p,q in zip(x,y)],rng.uniform(0,6.28,len(x)),rng.uniform(.55,1.25,len(x))*np.where(near,.8,1),ts)
    tr=[W.acacia(i,5.5) for i in range(3)]; P=[(-13,30),(-24,44),(19,38),(34,60),(-40,70),(52,90),(8,85),(-6,120)]; W.scatter('trees',[(p,q,hill(p,q)-.1) for p,q in P],rng.uniform(0,6.28,8),rng.uniform(.8,1.3,8),tr)
    hair=mat('mhair',lambda n:n.bsdf(n.mix(n.noise(n.obj(),9),(.022,.011,.006),(.10,.046,.020)),.75)); m=W.mammoth(hair,mat('tusk',W.flat((.62,.52,.38),.35))); P=[(13,52,1.0),(20,56,1.15),(27,54,.7),(-17,62,1.1)]; W.scatter('herd',[(p,q,hill(p,q)-.1) for p,q,_ in P],[3.0,2.9,3.1,3.1],[k for *_,k in P],[m])
    light('AREA',(1.5,-5,3.2),{'open1':80,'openf':34,'open2':90,'open3':230}[SH],(1,.80,.62),{'openf':2.0}.get(SH,4),None,(0,0,1.8)); arm=PP.caveman(dict(open1=.30,openf=1.0,open2=.7,open3=.30)[SH]); z=hill(0,0)-.02; S=1.0
    if SH=='open1':
        hand=PP.perform(arm,[(0,'look'),(30,'look'),(62,'set'),(90,'set')],(0,0,z),S,R,grip=.9); held_rock(hand,999,(0,0,0),.118)
        shot([(0,(-.9,-7.4,z+.62),(.25,0,z+1.18),62,7.45,1.2),(N,(.15,-5.6,z+.75),(.05,0,z+1.17),62,5.6,1.2)])
    elif SH=='openf':
        hand=PP.perform(arm,[(0,'look'),(6,'look'),(24,'set'),(60,'set')],(0,0,z),S,R,grip=1.0); held_rock(hand,999,(0,0,0),.118); h0,h1=PP.HEAD[0],PP.HEAD[N]; hm=(h0+h1)/2
        shot([(0,hm+Vector((.98,-.50,-.10)),h0+Vector((-.03,0,-.012)),68,(hm+Vector((.98,-.50,-.10))-h0).length-.012,7.0),(N,hm+Vector((.86,-.44,-.06)),h1+Vector((-.03,0,-.008)),68,(hm+Vector((.86,-.44,-.06))-h1).length-.012,7.0)])
        light('AREA',hm+Vector((1.15,.75,.55)),34,(1,.74,.48),.9,None,hm); light('AREA',hm+Vector((.35,-1.5,.10)),9,(.70,.80,1),1.4,None,hm); light('AREA',hm+Vector((-.9,.9,.75)),42,(1,.62,.32),.6,None,hm); light('POINT',hm+Vector((.98,-.30,.12)),1.6,(1,.92,.82),.04)
    elif SH=='open2':
        hand=PP.perform(arm,[(0,'set'),(18,'wind'),(34,'wind')],(0,0,z),S,R,grip=.95); held_rock(hand,999,(0,0,0),.118); c=hand[22][0]
        shot([(0,c+Vector((-.42,-1.05,-.02)),c+Vector((.17,.1,-.01)),42,1.10,2.0),(N,c+Vector((-.30,-.86,-.10)),c+Vector((.11,.1,.0)),42,.90,2.0)])
    else:
        rel=17; hand=PP.perform(arm,[(0,'wind'),(6,'wind'),(12,'whip','in'),(17,'release','l'),(25,'follow','out'),(40,'follow')],(0,0,z),S,R,grip=.95,release=rel); p=hand[rel][0]; cp=Vector((3.1,-1.15,z+1.30)); v=(cp+Vector((-.25,.18,.04))-p)/(10/24); held_rock(hand,rel,v,.118,(0,0,-.6))
        shot([(0,cp,(.0,0,z+1.22),32,3.2,1.6),(rel,cp+Vector((-.03,.0,.0)),(.05,-.05,z+1.27),32,3.1,1.6),(rel+9,cp,(.1,-.05,z+1.3),32,.45,3.0),(N,cp,(.1,-.05,z+1.3),32,.35,3.0)])
else:
    rot=1.42; el=.12; sd=Vector((math.cos(el)*math.cos(rot),math.cos(el)*math.sin(rot),math.sin(el))); 
    def heavens(n,d,b):
        vo=n('ShaderNodeTexVoronoi',Vector=d,Scale=120.0); k=n.math('MULTIPLY',n.math('MULTIPLY',n.rng(vo.outputs['Distance'],.075,0.0),n.math('POWER',n.sep(vo.outputs['Color'])[0],5.0)),n.rng(n.sep(d)[2],.05,.5,0,3.0)); return n.vmath('ADD',b,n('ShaderNodeCombineXYZ',_0=k,_1=k,_2=k).outputs[0])
    sd=SC.photosky(s,'qwantani_dusk_2_puresky',rot,.21,5.0,(1,.66,.40),D=380,H=34,tint=(.98,.90,1.12),haze=(1.22,.90,.86),hz=.95,sat=1.15,elev=.13,fogh=.04,extra=heavens); rng=np.random.default_rng(7)
    def hill(x,y): d=math.hypot(x,y-1); r=max(0,(abs(y-6)-18)/60); return 1.1*math.exp(-(d/7)**2)+.35*mn.fractal(Vector((x*.13,y*.13,5)),1,2,5)*min(1,d/4)+min(1,r)*(1-abs(mn.fractal(Vector((x*.018,y*.022,9)),1,2.1,5)))**3*5.5*min(1,max(0,y-20)/60)
    v,f=W.grid(-120,140,-14,330,300,330,hill); mesh('g',v,f,[mat('reg',SC.m_scan('aerial_rocks_02',7.0,(.98,.60,.46),.80,bump=.16,macro=.5,mix=('dry_ground_rocks',2.4,.16,.44,.60)))]); src=[]
    src=[SC.fit(W.first(SC.grab(i,None,tint=(.98,.62,.50),gain=.85)),1.9,sink=.12) for i in('moon_rock_01','moon_rock_03','namaqualand_boulder_02','rock_07','stone_01')]
    n=5200; x=rng.normal(0,16,n); y=rng.uniform(-9,60,n); k=np.hypot(x,y)>.6; x,y=x[k],y[k]; W.scatter('stones',[(p,q,hill(p,q)) for p,q in zip(x,y)],rng.uniform(0,6.28,(len(x),3)),np.minimum(.018/rng.random(len(x))**.55*np.clip(np.hypot(x,y)/6,.7,3),.75),src)
    # ringed giant + moons, painted in space beyond the haze
    lib.FOG=None; G=Vector((-250,2100,285)); V,F=ico(6)
    LD=Vector((.93,-.16,.32)).normalized()
    def gas(n):
        p=n.obj(); z=n.sep(p)[2]; b=n.noise(n.vmath('ADD',n.scale(p,(.5,.5,7.0)),n.scale(n.noise(p,2.2,5,out='Color'),(.35,.35,.35))),1.5,7,.6); c=n.ramp(b,[(.25,(.22,.07,.04)),(.45,(.62,.32,.17)),(.6,(.88,.62,.40)),(.75,(.36,.15,.10))]); nn=n('ShaderNodeNewGeometry').outputs['Normal']; l=n.math('POWER',n.math('MAXIMUM',n.vmath('DOT_PRODUCT',nn,tuple(LD)),0.0),.75); lw=n.math('SUBTRACT',1.0,n.math('POWER',n('ShaderNodeLayerWeight',Blend=.5).outputs['Facing'],5.0)); return n.adds(n.transp(),n.emit(c,n.math('MULTIPLY',n.math('MULTIPLY',l,lw),.50)))
    q=mesh('giant',V,F,[mat('gas',gas)]); q.location=G; q.scale=(235,)*3; q.rotation_euler=(.42,.30,0); L=light('SUN',(0,0,0),0); L.data.energy=0
    t=np.linspace(0,2*np.pi,161)[:-1]; ri=np.linspace(1.28,2.25,40); V2=np.stack([np.stack([r*np.cos(t),r*np.sin(t),0*t],1) for r in ri]).reshape(-1,3); F2=[(i*160+j,i*160+(j+1)%160,(i+1)*160+(j+1)%160,(i+1)*160+j) for i in range(39) for j in range(160)]
    def rg(n): r=n.vmath('LENGTH',n.obj()); b=n.noise(n('ShaderNodeCombineXYZ',_0=n.math('MULTIPLY',r,14.0)).outputs[0],1.6,8,.75); a=n.math('MULTIPLY',n.rng(b,.36,.62),n.math('MULTIPLY',n.rng(r,1.28,1.36),n.rng(r,2.24,2.1)),clamp=True); return n.mixs(n.math('MULTIPLY',a,.85),n.transp(),n.emit(n.mix(b,(.55,.40,.32),(.95,.78,.62)),.30))
    q2=mesh('rings',V2,F2,[mat('ring',rg)],parent=q); V3,F3=ico(5); mm=mat('mn',lambda n:n.adds(n.transp(),n.emit(n.mix(n.noise(n.obj(),2,8,.7),(.25,.21,.2),(.75,.66,.60)),n.math('MULTIPLY',n.math('MAXIMUM',n.vmath('DOT_PRODUCT',n('ShaderNodeNewGeometry').outputs['Normal'],tuple(LD)),0.0),.55))))
    for p,k in(((330,1900,390),30),((640,2300,300),17)): o=mesh('m',V3,F3,[mm]); o.location=p; o.scale=(k,)*3
    # the starship, landed
    g,ms,L_,_=H.starship(); sp=g.obj('ship',[mat(f's{i}',m) for i,m in enumerate(ms)]); K=6.5; sx,sy=54,132; sz=hill(sx,sy)+13; sp.scale=(K,)*3; sp.location=(sx,sy,sz); sp.rotation_euler=(.03,-.05,-2.42); de=np.random.default_rng(3)
    for dx,c,e in((-11,(.45,.72,1),26000),(0,(1,.80,.58),30000),(11,(.45,.72,1),26000)): light('SPOT',(sx+dx*.75,sy+dx*.66,sz-2.4),e,c,1,None,(sx+dx*.75,sy+dx*.66-3,0))
    P=[(sx+de.uniform(-30,30),sy+de.uniform(-16,10),hill(sx,sy)+de.uniform(.5,3)) for _ in range(26)]; SC.cards('dust',['smoke0','smoke2','smoke4','wisp1','wisp2'],P,de.uniform(5,13,26),(.62,.36,.26),(.10,.08,.11),flips=de.choice([-1,1],26),dens=.5,seed=9)
    light('AREA',(3.0,-4.5,3.2),34,(.78,.84,1),4,None,(0,0,1.8)); arm=PP.astronaut(); z=hill(0,0)-.012; rel=112
    hand=PP.perform(arm,[(0,'look'),(44,'look'),(70,'set'),(92,'wind'),(98,'wind'),(107,'whip','in'),(rel,'release','l'),(122,'follow','out'),(145,'follow')],(0,0,z),1.0,R,grip=.9,release=rel); p=hand[rel][0]; c1=Vector((.95,-5.3,z+.78)); v=(c1+Vector((-.10,.22,.02))-p)/(17/24); held_rock(hand,rel,v,.13,(0,0,-.25))
    shot([(0,(-1.5,-8.6,z+.60),(.55,0,z+1.50),50,8.6,2.0),(rel,(.95,-5.3,z+.78),(.35,0,z+1.32),50,5.35,2.0),(rel+14,(.95,-5.3,z+.78),(.32,0,z+1.30),50,.9,4.0),(N,(.95,-5.3,z+.78),(.3,0,z+1.3),50,.4,4.0)])
for ob in bpy.data.objects:
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation='LINEAR'
import scans; scans.bind_camera(cam)
print('BUILD',SH,round(time.time()-t_,1),flush=True)
for f in fr:
    p=f'{OUT}/{SH}/{f:04d}'+('.png' if png else '.exr')
    if os.path.exists(p) and not png: continue
    s.frame_set(f); t1=time.time(); s.render.filepath=p if png else p+'.tmp'
    if not png: s.render.use_file_extension=False
    bpy.ops.render.render(write_still=True)
    if not png: os.replace(p+'.tmp',p)
    print('FRAME',SH,f,round(time.time()-t1,1),flush=True)
