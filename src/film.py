"""blender -b --factory-startup -P film.py -- OUT SCENE W H SPP [frames "a,b,c" | "a-b" | all] [png]"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import lib; from lib import *; import worlds as W, heroes as H, timeline as TL, time
try: import worlds2 as W2
except ImportError: W2=None
a=sys.argv[sys.argv.index('--')+1:]; OUT,SC,w,h,spp=a[0],a[1],int(a[2]),int(a[3]),int(a[4]); sel=a[5] if len(a)>5 else 'all'; png='png' in a[6:]
f0,f1=TL.frames(SC); fr=list(range(f0,f1)) if sel=='all' else (list(range(int(sel.split('-')[0]),int(sel.split('-')[1])+1)) if '-' in sel else [int(x) for x in sel.split(',')])
s=reset(); setup(s,w,h,spp); os.makedirs(f'{OUT}/{SC}',exist_ok=True); t_=time.time()
build=getattr(W,SC,None) or getattr(W2,SC); rigf,ext=build(); ext=ext or {}
s.frame_start=f0-2; s.frame_end=f1+2
if png: s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGB'; s.render.image_settings.color_depth='8'; s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'
# ---- rig, camera, heroes
rig=empty('rig'); hr=empty('hero',rig); hr.rotation_mode='QUATERNION'
cam=link(bpy.data.objects.new('cam',bpy.data.cameras.new('cam')),rig); s.camera=cam; cam.data.sensor_width=36; cam.data.clip_end=20000; cam.data.clip_start=.02; cam.data.dof.use_dof=True; cam.data.dof.aperture_fstop=ext.get('fstop',2.4); cam.data.dof.aperture_blades=0
need=[]; T0,T1=f0/TL.FPS,f1/TL.FPS
for i,nm in enumerate(TL.ORDER):
    p=TL.ORDER[i-1] if i else None; n=TL.ORDER[i+1] if i+1<len(TL.ORDER) else None; b=TL.MORPH[(p,nm)][0] if p else -99; e=TL.MORPH[(nm,n)][1] if n else 999
    if b<T1 and e>T0:
        need.append((nm,H.Hero(nm,hr,p if p and TL.MORPH[(p,nm)][1]>T0 else None,n if n and TL.MORPH[(nm,n)][0]<T1 else None,TL.COOL.get((p,nm),False),TL.COOL.get((nm,n),False)),b,e))
names=[x[0] for x in need]; extras=[]
OR=[(0,(1,.80,.46)),(.18,(1,.52,.13)),(1,(.85,.17,.02))]; BL=[(0,(.75,.9,1)),(.25,(.18,.45,1)),(1,(.05,.12,.9))]
def flame(nm,x,r0,r1,l,cols,st,yz=(0,0),sh=0,core=True,pw=1.5):
    m=mat('fl_'+nm+str(len(extras)),H.m_flame(cols,st,pw,sh),False); o=H.flame_cone('fl',hr,x,r0,r1,l,m,yz); extras.append((nm,o,[m]))
    if core: m2=mat('fc_'+nm+str(len(extras)),H.m_flame([(0,(1,1,1)),(1,cols[1][1])],st*1.6,2.4,sh),False); o=H.flame_cone('fc',hr,x,r0*.75,r1*.5,l*.55,m2,yz); extras.append((nm,o,[m2]))
L_=[]
def elight(nm,x,e,c,yz=(0,0),r=.2): o=light('POINT',(x,*yz),0,c,r,hr); L_.append((nm,o,e))
if 'v2' in names: flame('v2',-2.25,.17,.30,3.4,OR,4.2); elight('v2',-3.0,260,(1,.5,.2))
if 'jet' in names: [flame('jet',-2.45,.105,.085,1.9,[(0,(.85,.8,1)),(.2,(.45,.42,1)),(.6,(1,.35,.16)),(1,(.8,.1,.02))],7,(y,0),22) for y in(.17,-.17)]; elight('jet',-3.0,150,(1,.55,.35))
if 'moon' in names: flame('moon',-2.98,.22,1.25,11.0,OR,.55,core=False,pw=2.6); flame('moon',-2.98,.21,.55,5.0,OR,1.1,core=False,pw=2.2); [flame('moon',-3.02,.09,.13,1.5,OR,7,(y,z),16) for y,z in((0,0),(.17,.17),(-.17,.17),(.17,-.17),(-.17,-.17))]; elight('moon',-3.6,500,(1,.55,.25))
if 'ship' in names: [flame('ship',-2.72,r,r*.7,l,BL,6,(y,.02 if y else 0)) for y,r,l in((.62,.125,2.4),(-.62,.125,2.4),(0,.18,3.0))]; elight('ship',-3.1,320,(.3,.6,1))
prop=H.prop_blades(hr) if 'ww2' in names else None
spk=H.sparks(rig,1,1000); mg=light('POINT',(0,0,.0),0,(1,.45,.15),.25,rig)
kc,ke,ks=ext.get('fill',((1,.9,.8),10,5)); light('AREA',(1.5,-6,3.5),ke*18,kc,ks,rig)
if 'rim' in ext: c_,e_=ext['rim']; light('AREA',(-3,5,3.5),e_*18,c_,3,rig)
# ---- bake transforms
from mathutils import Euler,Quaternion
for f in range(f0-2,f1+3):
    T=f/TL.FPS; p,(rr,pp,yy)=rigf(T); rig.location=p; rig.rotation_euler=(rr,pp,yy); rig.keyframe_insert('location',frame=f); rig.keyframe_insert('rotation_euler',frame=f)
    rx,ry,rz=TL.hero_rot(T); hr.rotation_quaternion=Quaternion((0,0,1),rz)@Quaternion((0,1,0),ry)@Quaternion((1,0,0),rx); hr.keyframe_insert('rotation_quaternion',frame=f)
    wu=max(0,T-35.0); hr.location=(38*wu**3.4,0,0); hr.scale=(1+2.6*wu**2,1,1); hr.keyframe_insert('location',frame=f); hr.keyframe_insert('scale',frame=f)
    az,el,d,lx,ro,ln=TL.cam(T); az,el=math.radians(az),math.radians(el); sh=ext.get('shake',.012)
    look=Vector((lx,0,0)); c=look+d*Vector((math.cos(el)*math.cos(az),math.cos(el)*math.sin(az),math.sin(el))); j=[sh*mn.noise(Vector((T*3.1,k*7.7,1.3))) for k in range(5)]
    cam.location=c+Vector(j[:3])*3; q=(look-c).to_track_quat('-Z','Y'); q=q@Quaternion((0,0,1),math.radians(ro))@Quaternion((1,0,0),math.radians(TL.TILT(T))+j[3]*.5)@Quaternion((0,1,0),j[4]*.5); e=q.to_euler('XYZ',cam.rotation_euler); cam.rotation_euler=e
    cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_euler',frame=f); cam.data.lens=ln; cam.data.keyframe_insert('lens',frame=f); cam.data.dof.focus_distance=max(.5,d-.25); cam.data.dof.keyframe_insert('focus_distance',frame=f)
    if prop: prop.rotation_euler=(f*.62,0,0); prop.keyframe_insert('rotation_euler',frame=f)
    if 'key' in ext: ext['key'](T,f)
for ob in bpy.data.objects:
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation='LINEAR'
Ls={n:H._cache[n][2] if n in H._cache else None for n in TL.ORDER}
def ln(n): return next((x[1].L for x in need if x[0]==n),None) or H.HERO[n]()[2]
s.cycles.denoising_prefilter='ACCURATE'
import scans; scans.bind_camera(cam)
print('BUILD',SC,round(time.time()-t_,1),flush=True)
for f in fr:
    p=f'{OUT}/{SC}/{f:04d}'+('.png' if png else '.exr')
    if os.path.exists(p) and not png: continue
    T=f/TL.FPS; s.frame_set(f); st={n:(m,q) for n,m,q in TL.hero_state(T)}
    for nm,ho,_,_ in need: ho.state(*st.get(nm,('off',0)))
    act=None
    for (a_,b_),(t0,t1) in TL.MORPH.items():
        if t0-.05<=T<=t1+1.0 and a_ in names and b_ in names: act=(a_,b_,t0,t1)
    if act: a_,b_,t0,t1=act; la,lb=ln(a_),ln(b_); cl=TL.COOL.get((a_,b_),False); spk(T,t0,t1,la,lb,cl); q=(T-t0)/(t1-t0); on=max(0,min(1,q*6,(1-q)*6)); mg.data.energy=on*170; mg.data.color=(.2,.5,1) if cl else (1,.40,.12); mg.location=((1.0-1.15*q-.5)*(la+(lb-la)*q),-.75,.5)
    else: spk(-99,0,1,1,1); mg.data.energy=0
    for nm,o,ms in extras:
        k=TL.level(nm,T); o.hide_render=k<=.01; o.scale=(max(.02,k)*(1+.06*mn.noise(Vector((T*19,1,2)))),.6+.4*k,.6+.4*k)
        for m in ms: m.node_tree.nodes['FT'].outputs[0].default_value=T*(9 if nm!='ship' else 5)
    for nm,o,e in L_: o.data.energy=e*TL.level(nm,T)*(1+.25*mn.noise(Vector((T*17,4,2))))
    if prop: k=TL.S(16.7,17.3,T)*(1-TL.S(19.9,20.4,T)); prop.scale=(k,)*3; prop.hide_render=k<.02
    W.fire_tick(f)
    if 'update' in ext: ext['update'](T)
    s.render.filepath=p+'.tmp' if not png else p; t1_=time.time()
    if not png: s.render.use_file_extension=False
    bpy.ops.render.render(write_still=True)
    if not png: os.replace(p+'.tmp',p)
    print('FRAME',SC,f,round(time.time()-t1_,1),flush=True)
