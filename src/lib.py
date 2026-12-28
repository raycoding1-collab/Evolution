"""Core helpers: node DSL, materials with aerial perspective, mesh builders."""
import bpy, math, random
import numpy as np
from mathutils import Vector, Matrix, noise as mn

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene

def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o

def empty(name, parent=None):
    return link(bpy.data.objects.new(name, None), parent)

def mesh(name, v, f, mats=(), mi=None, smooth=True, parent=None, attrs=None):
    me = bpy.data.meshes.new(name)
    v = np.asarray(v, np.float32)
    me.from_pydata(v.tolist(), [], [tuple(int(i) for i in q) for q in f])
    for m in mats: me.materials.append(m)
    if mi is not None: me.polygons.foreach_set('material_index', np.asarray(mi, np.int32))
    me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), smooth))
    for k, a in (attrs or {}).items():
        me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(a, np.float32))
    me.update()
    return link(bpy.data.objects.new(name, me), parent)

class Geo:
    """Accumulates parts (verts, faces, material slot, appendage flag, sharp)."""
    def __init__(s): s.v=[]; s.f=[]; s.m=[]; s.app=[]; s.n=0; s.sm=[]
    def add(s, v, f, m=0, app=0, smooth=True, M=None):
        v=np.asarray(v,float).reshape(-1,3)
        if M is not None:
            M=np.array(M); v=v@M[:3,:3].T+M[:3,3]
        s.v.append(v); s.f+= [tuple(i+s.n for i in q) for q in f]
        s.m+=[m]*len(f); s.sm+=[smooth]*len(f); s.app.append(np.full(len(v),app)); s.n+=len(v)
        return s
    def V(s): return np.concatenate(s.v)
    def A(s): return np.concatenate(s.app)
    def obj(s, name, mats, parent=None):
        o=mesh(name,s.V(),s.f,mats,s.m,parent=parent)
        o.data.polygons.foreach_set('use_smooth',np.array(s.sm,bool)); return o

def revolve(xs, rs, n=64, cap=True, sq=None):
    """Surface of revolution around X. sq(x,th)->radius multiplier."""
    v=[]; f=[]
    th=np.linspace(0,2*np.pi,n,endpoint=False)
    for x,r in zip(xs,rs):
        k=np.ones(n) if sq is None else np.array([sq(x,t) for t in th])
        v.append(np.stack([np.full(n,x),r*k*np.cos(th),r*k*np.sin(th)],1))
    v=np.concatenate(v); m=len(xs)
    for i in range(m-1):
        for j in range(n):
            a=i*n+j; b=i*n+(j+1)%n; f.append((a,b,b+n,a+n))
    if cap: f.append(tuple(range(n-1,-1,-1))); f.append(tuple((m-1)*n+j for j in range(n)))
    return v,f

def box(c,s):
    c=np.array(c,float); s=np.array(s,float)/2
    v=[c+s*np.array(k) for k in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    return v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]

def airfoil(n=14):
    t=(1-np.cos(np.linspace(0,np.pi,n)))/2
    y=5*(0.2969*np.sqrt(t)-0.126*t-0.3516*t**2+0.2843*t**3-0.1036*t**4)
    x=np.concatenate([t[::-1],t[1:-1]]); z=np.concatenate([y[::-1],-y[1:-1]*0.7])
    return x,z   # x: 0 leading ->1 trailing; z thickness for unit t/c

def wing(sections, tc=0.1, n=14):
    """sections: list of (origin LE xyz, chord, updir xyz). Chord runs toward -X."""
    ax,az=airfoil(n); k=len(ax); v=[]; f=[]
    for le,ch,up in sections:
        le=np.array(le,float); up=np.array(up,float)
        v.append(le+np.outer(-ax*ch,[1,0,0])+np.outer(az*ch*tc,up))
    v=np.concatenate(v)
    for i in range(len(sections)-1):
        for j in range(k):
            a=i*k+j; b=i*k+(j+1)%k; f.append((a,b,b+k,a+k))
    f.append(tuple(range(k-1,-1,-1))); f.append(tuple((len(sections)-1)*k+j for j in range(k)))
    return v,f

def tube(pts, r, n=8):
    pts=[Vector(p) for p in pts]; v=[]; f=[]
    rr = r if hasattr(r,'__len__') else [r]*len(pts)
    up=Vector((0.13,0.27,1)).normalized()
    for i,p in enumerate(pts):
        d=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        a=d.cross(up); a=a.normalized() if a.length>1e-4 else Vector((1,0,0)); b=d.cross(a)
        for j in range(n):
            t=2*math.pi*j/n; v.append(p+(a*math.cos(t)+b*math.sin(t))*rr[i])
    for i in range(len(pts)-1):
        for j in range(n):
            q=i*n+j; w=i*n+(j+1)%n; f.append((q,w,w+n,q+n))
    f.append(tuple(range(n-1,-1,-1))); f.append(tuple((len(pts)-1)*n+j for j in range(n)))
    return [tuple(x) for x in v],f

# ------------------------------------------------------------------ nodes
class NT:
    def __init__(s,nt): s.nt=nt
    def __call__(s,type_,_p=None,**inp):
        n=s.nt.nodes.new(type_)
        for k,v in (_p or {}).items(): setattr(n,k,v)
        for k,v in inp.items():
            key=int(k[1:]) if k[0]=='_' and k[1:].isdigit() else k.replace('_',' ')
            s.set(n.inputs[key],v)
        return n
    def set(s,sock,v):
        if isinstance(v,bpy.types.NodeSocket): s.nt.links.new(v,sock)
        elif isinstance(v,bpy.types.Node): s.nt.links.new(v.outputs[0],sock)
        elif isinstance(v,(tuple,list)) and sock.type=='RGBA' and len(v)==3: sock.default_value=(*v,1)
        else: sock.default_value=v
    def math(s,op,a,b=0.0,c=0.0,clamp=False):
        n=s('ShaderNodeMath',dict(operation=op,use_clamp=clamp),_0=a,_1=b)
        if op in('MULTIPLY_ADD','SMOOTH_MIN','COMPARE'): s.set(n.inputs[2],c)
        return n.outputs[0]
    def vmath(s,op,a,b=(0,0,0),out=0):
        return s('ShaderNodeVectorMath',dict(operation=op),_0=a,_1=b).outputs['Value' if op in('DOT_PRODUCT','LENGTH','DISTANCE') else 'Vector']
    def mix(s,f,a,b,blend='MIX'):
        n=s('ShaderNodeMix',dict(data_type='RGBA',blend_type=blend)); s.set(n.inputs[0],f); s.set(n.inputs[6],a); s.set(n.inputs[7],b); return n.outputs[2]
    def ramp(s,f,stops,interp='LINEAR'):
        n=s('ShaderNodeValToRGB',Fac=f); cr=n.color_ramp; cr.interpolation=interp
        while len(cr.elements)<len(stops): cr.elements.new(0.5)
        for e,(p,c) in zip(cr.elements,stops):
            e.position=p; e.color=(*c,1) if hasattr(c,'__len__') else (c,c,c,1)
        return n.outputs[0]
    def rng(s,v,a,b,c=0.0,d=1.0,smooth=True):
        n=s('ShaderNodeMapRange',dict(interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')); 
        for i,x in enumerate((v,a,b,c,d)): s.set(n.inputs[i],x)
        return n.outputs[0]
    def noise(s,vec,scale,detail=6,rough=0.55,dist=0.0,out='Fac',four=None):
        detail=min(detail,DET)
        n=s('ShaderNodeTexNoise',dict(noise_dimensions='4D' if four is not None else '3D'),Vector=vec,Scale=scale,Detail=detail,Roughness=rough,Distortion=dist)
        if four is not None: s.set(n.inputs['W'],four)
        return n.outputs[out]
    def pos(s): return s('ShaderNodeNewGeometry').outputs['Position']
    def obj(s): return s('ShaderNodeTexCoord').outputs['Object']
    def gen(s): return s('ShaderNodeTexCoord').outputs['Generated']
    def scale(s,vec,xyz): return s.vmath('MULTIPLY',vec,xyz)
    def attr(s,name): return s('ShaderNodeAttribute',dict(attribute_name=name)).outputs['Fac']
    def bump(s,h,strength=0.4,dist=0.02,normal=None):
        n=s('ShaderNodeBump',Height=h,Strength=strength,Distance=dist)
        if normal is not None: s.set(n.inputs['Normal'],normal)
        return n.outputs[0]
    def sep(s,v): return s('ShaderNodeSeparateXYZ',_0=v).outputs
    def bsdf(s,color,rough=0.5,metal=0.0,normal=None,**k):
        n=s('ShaderNodeBsdfPrincipled'); s.set(n.inputs['Base Color'],color); s.set(n.inputs['Roughness'],rough); s.set(n.inputs['Metallic'],metal)
        if normal is not None: s.set(n.inputs['Normal'],normal)
        for a,b in k.items(): s.set(n.inputs[a.replace('_',' ')],b)
        return n.outputs[0]
    def emit(s,c,st=1.0): return s('ShaderNodeEmission',Color=c,Strength=st).outputs[0]
    def mixs(s,f,a,b): 
        n=s('ShaderNodeMixShader'); s.set(n.inputs[0],f); s.set(n.inputs[1],a); s.set(n.inputs[2],b); return n.outputs[0]
    def adds(s,a,b):
        n=s('ShaderNodeAddShader'); s.set(n.inputs[0],a); s.set(n.inputs[1],b); return n.outputs[0]
    def transp(s): return s('ShaderNodeBsdfTransparent').outputs[0]

DET=4
FOG=None   # dict(D, H, col, sun, sundir, z0)
def mat(name, fn, fog=True, post=None, disp=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; m.node_tree.nodes.clear(); n=NT(m.node_tree)
    sh=fn(n)
    if post: sh=post(n,sh)
    if fog and FOG: sh=fogmix(n,sh)
    n('ShaderNodeOutputMaterial',Surface=sh); return m

def fogcolor(n,dirv):
    F=FOG
    if 'fn' in F: return F['fn'](n,dirv)
    d=n.math('MAXIMUM',n.vmath('DOT_PRODUCT',dirv,tuple(F['sundir'])),0.0)
    a=n.math('POWER',d,F.get('p1',6.0)); b=n.math('POWER',d,F.get('p2',60.0))
    c=n.mix(n.math('MULTIPLY',a,F.get('w1',0.8)),F['col'],F['sun'])
    return n.mix(n.math('MULTIPLY',b,F.get('w2',0.6)),c,F.get('sun2',F['sun']))

def fogmix(n,sh):
    F=FOG; g=n('ShaderNodeNewGeometry'); d=n('ShaderNodeCameraData').outputs['View Distance']
    dirv=n.vmath('SCALE',g.outputs['Incoming']); dirv.node.inputs['Scale'].default_value=-1
    z=n.sep(g.outputs['Position'])[2]
    h=n('ShaderNodeMath',dict(operation='EXPONENT')); n.set(h.inputs[0],n.math('DIVIDE',n.math('SUBTRACT',F.get('z0',0.0),n.math('MAXIMUM',z,F.get('z0',0.0))),F['H']))
    e=n('ShaderNodeMath',dict(operation='EXPONENT')); n.set(e.inputs[0],n.math('MULTIPLY',n.math('DIVIDE',d,-F['D']),n.math('MULTIPLY_ADD',h.outputs[0],0.85,0.15)))
    fac=n.math('MULTIPLY',n.math('SUBTRACT',1.0,e.outputs[0]),n('ShaderNodeLightPath').outputs['Is Camera Ray'])
    return n.mixs(fac,sh,n.emit(fogcolor(n,dirv),F.get('st',1.0)))

def sky(scene, elev, rot, strength, sunE, suncol, fogh=0.12, tint=(1,1,1), disc=0.0, angle=0.6, air=1.0, dust=1.0, kind='nishita', grad=None, stars=0.0):
    """Physical sky + horizon haze that matches FOG + sun lamp. rot: sun azimuth in XY plane."""
    w=bpy.data.worlds.new('W'); scene.world=w; w.use_nodes=True; w.node_tree.nodes.clear(); n=NT(w.node_tree)
    sd=Vector((math.cos(elev)*math.cos(rot),math.cos(elev)*math.sin(rot),math.sin(elev)))
    dirv=n('ShaderNodeTexCoord').outputs['Generated']
    if kind=='nishita':
        t=n('ShaderNodeTexSky',dict(sky_type='NISHITA',sun_disc=False,sun_elevation=max(elev,0.0),sun_rotation=math.pi/2-rot,air_density=air,dust_density=dust))
        base=n.mix(1.0,n.scale(t.outputs[0],(strength,)*3),tint,'MULTIPLY')
    else:
        z=n.sep(dirv)[2]; base=n.ramp(n.math('MULTIPLY_ADD',z,0.5,0.5),grad)
        base=n.scale(base,(strength,)*3)
    if stars: 
        vo=n('ShaderNodeTexVoronoi',Vector=dirv,Scale=95.0); s1=n.rng(vo.outputs['Distance'],0.075,0.0)
        k=n.math('POWER',n.sep(vo.outputs['Color'])[0],6.0); base=n.vmath('ADD',base,n.scale(n.mix(n.sep(vo.outputs['Color'])[1],(0.6,0.75,1),(1,0.85,0.65)),n('ShaderNodeCombineXYZ',_0=n.math('MULTIPLY',n.math('MULTIPLY',s1,k),stars),_1=n.math('MULTIPLY',n.math('MULTIPLY',s1,k),stars),_2=n.math('MULTIPLY',n.math('MULTIPLY',s1,k),stars)).outputs[0]))
    if FOG:
        z=n.math('MAXIMUM',n.sep(dirv)[2],0.0); e=n('ShaderNodeMath',dict(operation='EXPONENT')); n.set(e.inputs[0],n.math('DIVIDE',z,-fogh))
        base=n.mix(e.outputs[0],base,n.scale(fogcolor(n,dirv),(FOG.get('st',1.0),)*3))
    if disc:
        d=n.vmath('DOT_PRODUCT',n.vmath('NORMALIZE',dirv),tuple(sd)); c=n.rng(d,math.cos(math.radians(angle*1.15)),math.cos(math.radians(angle*0.95)))
        c=n.math('MULTIPLY',c,n.math('MULTIPLY',disc,n('ShaderNodeLightPath').outputs['Is Camera Ray']))
        base=n.vmath('ADD',base,n('ShaderNodeCombineXYZ',_0=n.math('MULTIPLY',c,suncol[0]),_1=n.math('MULTIPLY',c,suncol[1]),_2=n.math('MULTIPLY',c,suncol[2])).outputs[0])
    n('ShaderNodeOutputWorld',Surface=n('ShaderNodeBackground',Color=base,Strength=1.0))
    w.cycles.sampling_method='MANUAL'; w.cycles.sample_map_resolution=512
    L=bpy.data.lights.new('Sun','SUN'); L.energy=sunE; L.color=suncol; L.angle=math.radians(1.0)
    o=link(bpy.data.objects.new('Sun',L)); o.rotation_euler=(-sd).to_track_quat('-Z','Y').to_euler(); return sd

def light(kind,loc,energy,color=(1,1,1),size=1.0,parent=None,target=(0,0,0)):
    L=bpy.data.lights.new('L',kind); L.energy=energy; L.color=color
    if kind=='AREA': L.size=size
    elif kind=='POINT': L.shadow_soft_size=size
    o=link(bpy.data.objects.new('L',L),parent); o.location=loc
    o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o

def setup(scene,w=1600,h=670,spp=24):
    r=scene.render; r.engine='CYCLES'; c=scene.cycles; c.device='CPU'; c.samples=spp; c.use_adaptive_sampling=True; c.adaptive_threshold=0.06; c.adaptive_min_samples=max(4,spp//3)
    c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'; c.denoising_prefilter='FAST'
    c.max_bounces=3; c.diffuse_bounces=1; c.glossy_bounces=2; c.transmission_bounces=3; c.transparent_max_bounces=40; c.use_fast_gi=False; c.blur_glossy=.5; c.volume_bounces=0
    c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=4; c.sample_clamp_direct=30; c.use_light_tree=True
    r.use_persistent_data=True; r.resolution_x=w; r.resolution_y=h; r.resolution_percentage=100; r.fps=24
    r.use_motion_blur=True; r.motion_blur_shutter=0.36
    r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_depth='16'; r.image_settings.exr_codec='DWAA'; r.image_settings.color_mode='RGB'

def ico(sub):
    import bmesh
    b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=sub,radius=1); v=np.array([x.co[:] for x in b.verts]); f=[[x.index for x in q.verts] for q in b.faces]; b.free(); return v,f

def fbm(p,oct=5,H=1.0): return mn.fractal(Vector(p),H,2.0,oct,noise_basis='PERLIN_ORIGINAL')
smooth=lambda a,b,x: (lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))) if b!=a else float(x>=a))
