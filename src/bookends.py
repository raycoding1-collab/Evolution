"""blender -b -P bookends.py -- OUT SHOT W H SPP [frames] [png]   shots: open1 open2 open3 end"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import lib; from lib import *; import worlds as W, heroes as H, people as PP, time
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
    v,f=grid=W.grid(-70,90,-30,260,170,200,hill); mesh('g',v,f,[mat('soil',W.m_soil((.10,.055,.026),(.22,.13,.06),1.2))])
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
    rot=1.42; el=.12; sd=Vector((math.cos(el)*math.cos(rot),math.cos(el)*math.sin(rot),math.sin(el))); W.fogset(D=230,H=26,col=(.115,.085,.16),sun=(.85,.42,.36),sun2=(1.8,1.2,.85),sundir=sd,z0=0,p1=5,p2=60,w1=.9,w2=.6,st=.9)
    sky(s,el,rot,1.0,7.5,(1,.76,.55),fogh=.13,kind='grad',grad=[(0,(.02,.015,.03)),(.5,(.10,.065,.13)),(.62,(.03,.028,.075)),(1,(.004,.005,.02))],stars=9.0,disc=70,angle=.8); rng=np.random.default_rng(7)
    def hill(x,y): d=math.hypot(x,y-1); r=max(0,(abs(y-6)-18)/60); return 1.1*math.exp(-(d/7)**2)+.35*mn.fractal(Vector((x*.13,y*.13,5)),1,2,5)*min(1,d/4)+min(1,r)*(1-abs(mn.fractal(Vector((x*.018,y*.022,9)),1,2.1,5)))**3*5.5*min(1,max(0,y-20)/60)
    v,f=W.grid(-120,140,-14,330,300,330,hill); mesh('g',v,f,[mat('reg',W.m_soil((.085,.040,.028),(.27,.13,.085),1.4))]); src=[]
    for i in range(4):
        V,F=ico(4); src.append(mesh(f'st{i}',[tuple(q*(1+.38*mn.fractal(Vector(q*1.3+i*4),1,2,4))*np.array([1,.8,.62])) for q in V],F,[bpy.data.materials['reg']]))
    n=5200; x=rng.normal(0,16,n); y=rng.uniform(-9,60,n); k=np.hypot(x,y)>.6; x,y=x[k],y[k]; W.scatter('stones',[(p,q,hill(p,q)) for p,q in zip(x,y)],rng.uniform(0,6.28,(len(x),3)),np.minimum(.018/rng.random(len(x))**.55*np.clip(np.hypot(x,y)/6,.7,3),.75),src)
    # ringed giant + moons, painted in space beyond the haze
    lib.FOG=None; G=Vector((-250,2100,285)); V,F=ico(6)
    def gas(n):
        p=n.obj(); z=n.sep(p)[2]; b=n.noise(n.vmath('ADD',n.scale(p,(.5,.5,7.0)),n.scale(n.noise(p,2.2,5,out='Color'),(.35,.35,.35))),1.5,7,.6); c=n.ramp(b,[(.25,(.30,.13,.09)),(.45,(.62,.38,.24)),(.6,(.80,.62,.45)),(.75,(.42,.23,.18))]); d=n('ShaderNodeBsdfDiffuse',Color=c).outputs[0]; return n.adds(d,n.emit(c,.42))
    q=mesh('giant',V,F,[mat('gas',gas)]); q.location=G; q.scale=(235,)*3; q.rotation_euler=(.42,.30,0); L=light('SUN',(0,0,0),0); L.data.energy=0
    t=np.linspace(0,2*np.pi,161)[:-1]; ri=np.linspace(1.28,2.25,40); V2=np.stack([np.stack([r*np.cos(t),r*np.sin(t),0*t],1) for r in ri]).reshape(-1,3); F2=[(i*160+j,i*160+(j+1)%160,(i+1)*160+(j+1)%160,(i+1)*160+j) for i in range(39) for j in range(160)]
    def rg(n): r=n.vmath('LENGTH',n.obj()); b=n.noise(n('ShaderNodeCombineXYZ',_0=n.math('MULTIPLY',r,14.0)).outputs[0],1.6,8,.75); a=n.math('MULTIPLY',n.rng(b,.36,.62),n.math('MULTIPLY',n.rng(r,1.28,1.36),n.rng(r,2.24,2.1)),clamp=True); return n.mixs(n.math('MULTIPLY',a,.85),n.transp(),n.emit(n.mix(b,(.55,.36,.26),(.95,.75,.58)),.62))
    q2=mesh('rings',V2,F2,[mat('ring',rg)],parent=q); V3,F3=ico(5); mm=mat('mn',lambda n:n.adds(n('ShaderNodeBsdfDiffuse',Color=n.mix(n.noise(n.obj(),2,8),(.2,.17,.17),(.6,.5,.46))).outputs[0],n.emit((.09,.07,.14),.4)))
    for p,k in(((330,1900,390),30),((640,2300,300),17)): o=mesh('m',V3,F3,[mm]); o.location=p; o.scale=(k,)*3
    # the starship, landed
    g,ms,L_,_=H.starship(); sp=g.obj('ship',[mat(f's{i}',m) for i,m in enumerate(ms)]); sp.scale=(3.0,)*3; sp.location=(17,38,hill(17,38)+3.0); sp.rotation_euler=(0,-.03,-2.25); [light('POINT',(17+dx,38+dy,2.6),900,c,.4) for dx,dy,c in((-5,-3,(.4,.7,1)),(6,2,(.3,.6,1)),(0,-3,(1,.75,.5)))]
    for x,y in((13.5,34),(20.5,41),(15,41)): v,f=tube([(x,y,hill(x,y)-.2),(x+(17-x)*.35,y+(38-y)*.35,3.4)],.16,8); mesh('leg',v,f,[bpy.data.materials['s1']])
    light('AREA',(3.0,-4.5,3.2),60,(.72,.80,1),4,None,(0,0,1.8)); arm=PP.astronaut(); z=hill(0,0)-.012; rel=112
    hand=PP.perform(arm,[(0,'look'),(44,'look'),(70,'set'),(92,'wind'),(98,'wind'),(107,'whip','in'),(rel,'release','l'),(122,'follow','out'),(145,'follow')],(0,0,z),1.0,R,grip=.9,release=rel); p=hand[rel][0]; c1=Vector((.95,-5.3,z+.78)); v=(c1+Vector((-.10,.22,.02))-p)/(17/24); held_rock(hand,rel,v,.13,(0,0,-.25))
    shot([(0,(-1.5,-8.6,z+.60),(.55,0,z+1.50),50,8.6,2.0),(rel,(.95,-5.3,z+.78),(.35,0,z+1.32),50,5.35,2.0),(rel+14,(.95,-5.3,z+.78),(.32,0,z+1.30),50,.9,4.0),(N,(.95,-5.3,z+.78),(.3,0,z+1.3),50,.4,4.0)])
for ob in bpy.data.objects:
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation='LINEAR'
print('BUILD',SH,round(time.time()-t_,1),flush=True)
for f in fr:
    p=f'{OUT}/{SH}/{f:04d}'+('.png' if png else '.exr')
    if os.path.exists(p) and not png: continue
    s.frame_set(f); t1=time.time(); s.render.filepath=p if png else p+'.tmp'
    if not png: s.render.use_file_extension=False
    bpy.ops.render.render(write_still=True)
    if not png: os.replace(p+'.tmp',p)
    print('FRAME',SH,f,round(time.time()-t1,1),flush=True)
