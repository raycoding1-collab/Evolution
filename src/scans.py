"""Photographic building blocks: real skies (HDRI) with matching haze, scanned surfaces, scanned models,
and pre-simulated volumetric cloud cards. Needs env PH (Poly Haven downloads, CC0) and CARDS (bake_clouds.py output)."""
import os, lib; from lib import *
PH=os.environ.get('PH',''); CARDS=os.environ.get('CARDS','')
SUN={'kloppenheim_06_puresky':(.612,.473),'belfast_sunset_puresky':(.604,.488),'kloppenheim_07_puresky':(.599,.287),'qwantani_dusk_2_puresky':(.59,.46),'evening_road_01_puresky':(.607,.447),'rosendal_park_sunset_puresky':(.608,.49)}

def load(p,cs='sRGB'):
    i=bpy.data.images.load(p,check_existing=True); i.colorspace_settings.name=cs; return i
def arr(name,a):
    """float array (h,w,3|4, top row first) -> packed linear image"""
    h,w=a.shape[:2]; b=np.ones((h,w,4),np.float32); b[...,:a.shape[2]]=a; i=bpy.data.images.new(name,w,h,alpha=True,float_buffer=True); i.colorspace_settings.name='Non-Color'; i.alpha_mode='CHANNEL_PACKED'; i.pixels.foreach_set(b[::-1].ravel()); i.pack(); return i

# ------------------------------------------------------------------ sky + haze taken from the same photograph
def photosky(scene,id,rot,k,sunE,suncol,D,H,z0=0.,tint=(1,1,1),haze=(1,1,1),hz=1.0,sat=1.0,fogh=.035,lift=.03,elev=None,angle=1.0,clamp=60,ground=None,extra=None,flip=False):
    """id: sky; rot: world azimuth to put the sun at; k: exposure; D,H: haze distance / scale height"""
    u,v=SUN[id]; ph=(.5-u)*2*math.pi; el=(.5-v)*math.pi if elev is None else elev; sd=Vector((math.cos(el)*math.cos(rot),math.cos(el)*math.sin(rot),math.sin(el)))
    small=load(f'{PH}/hdri/{id}_1k.hdr','Linear Rec.709'); w0,h0=small.size; a=np.empty(w0*h0*4,np.float32); small.pixels.foreach_get(a); a=np.nan_to_num(a.reshape(h0,w0,4)[::-1,:,:3],posinf=50).clip(0,None)
    lum=a.mean(-1,keepdims=True); med=float(np.median(lum[int(h0*.25):int(h0*.5)])); a=a*np.minimum(1,med*14/np.maximum(lum,1e-6)); eq=int(h0*.485); a[eq:]=a[eq-6:eq].mean(0)
    fx=np.fft.rfftfreq(w0)[None]; fy=np.fft.fftfreq(h0*2)[:,None]; g=np.exp(-2*np.pi**2*((fx*22)**2+(fy*9)**2))[...,None]; q=np.concatenate([a,a[::-1]],0); q=np.fft.irfft2(np.fft.rfft2(q,axes=(0,1))*g,s=(h0*2,w0),axes=(0,1))[:h0][::4,::4]
    if sat!=1: m=q.mean(-1,keepdims=True); q=np.maximum(m+(q-m)*sat,0)
    hzimg=arr('haze_'+id,np.ascontiguousarray(q))
    s=k*.42/med  # normalise: sky median -> .42*k
    def look(n,dirv):
        r=n('ShaderNodeVectorRotate',dict(rotation_type='Z_AXIS'),Vector=dirv,Angle=ph-rot).outputs[0]
        return n.vmath('MULTIPLY',r,(1,-1,1)) if flip else r
    def fogc(n,dirv):
        d=n.sep(dirv); f=n('ShaderNodeCombineXYZ',_0=d[0],_1=d[1],_2=n.math('MAXIMUM',d[2],lift)).outputs[0]
        t=n('ShaderNodeTexEnvironment',dict(image=hzimg,interpolation='Linear'),Vector=look(n,f)).outputs[0]; return n.scale(t,tuple(s*hz*x for x in haze))
    lib.FOG=dict(D=D,H=H,z0=z0,fn=fogc,st=1.0,sundir=sd)
    W=bpy.data.worlds.new('W'); scene.world=W; W.use_nodes=True; W.node_tree.nodes.clear(); n=NT(W.node_tree); dirv=n('ShaderNodeTexCoord').outputs['Generated']; big=f'{PH}/hdri/{id}_4k.hdr'
    t=n('ShaderNodeTexEnvironment',dict(image=load(big if os.path.exists(big) else f'{PH}/hdri/{id}_1k.hdr','Linear Rec.709'),interpolation='Cubic'),Vector=look(n,dirv)).outputs[0]
    if sat!=1: t=n('ShaderNodeHueSaturation',Saturation=sat,Color=t).outputs[0]
    base=n.scale(t,tuple(s*x for x in tint)); cr=n('ShaderNodeLightPath').outputs['Is Camera Ray']; lim=n.math('MULTIPLY_ADD',cr,clamp-3.0*k,3.0*k); base=n.vmath('MINIMUM',base,n('ShaderNodeCombineXYZ',_0=lim,_1=lim,_2=lim).outputs[0])
    if extra: base=extra(n,dirv,base)
    z=n.math('MAXIMUM',n.sep(dirv)[2],0.0); e=n('ShaderNodeMath',dict(operation='EXPONENT')); n.set(e.inputs[0],n.math('DIVIDE',z,-fogh)); base=n.mix(e.outputs[0],base,fogc(n,dirv))
    n('ShaderNodeOutputWorld',Surface=n('ShaderNodeBackground',Color=base,Strength=1.0)); W.cycles.sampling_method='MANUAL'; W.cycles.sample_map_resolution=1024
    L=bpy.data.lights.new('Sun','SUN'); L.energy=sunE; L.color=suncol; L.angle=math.radians(angle); o=link(bpy.data.objects.new('Sun',L)); o.rotation_euler=(-sd).to_track_quat('-Z','Y').to_euler(); return sd

# ------------------------------------------------------------------ scanned surfaces, projected in world or object space
def tx(n,id,k,vec,blend=.3):
    p=next((f'{PH}/tex/{id}_{k}.{e}' for e in('jpg','png') if os.path.exists(f'{PH}/tex/{id}_{k}.{e}')),None)
    return n('ShaderNodeTexImage',dict(image=load(p,'sRGB' if k=='d' else 'Non-Color'),projection='BOX',projection_blend=blend),Vector=vec).outputs[0]
def m_scan(id,size,tint=(1,1,1),gain=1.0,sat=1.0,bump=.05,macro=.45,ms=.04,obj=False,rough=(0,1),metal=0.0,spec=.3,mix=None,wet=0.0,stretch=(1,1,1),rotz=0.0):
    """size: metres per tile; macro: large-scale brightness breakup; mix: (id2,size2,scale,lo,hi) second surface; wet: puddles"""
    def fn(n):
        p=n.obj() if obj else n.pos(); v=n.scale(p,tuple(x/size for x in stretch))
        if rotz: v=n('ShaderNodeVectorRotate',dict(rotation_type='Z_AXIS'),Vector=v,Angle=rotz).outputs[0]
        c,r,h=tx(n,id,'d',v),tx(n,id,'r',v),tx(n,id,'h',v)
        if mix: i2,s2,sc,lo,hi=mix; v2=n.scale(p,(1/s2,)*3); m=n.rng(n.noise(p,sc,4,.6),lo,hi); c=n.mix(m,c,tx(n,i2,'d',v2)); h=n.mix(m,h,tx(n,i2,'h',v2)); r=n.mix(m,r,tx(n,i2,'r',v2))
        if sat!=1: c=n('ShaderNodeHueSaturation',Saturation=sat,Color=c).outputs[0]
        g=n.math('MULTIPLY',n.rng(n.noise(p,ms,4,.62),.30,.70,1-macro,1+macro),gain); c=n.vmath('MULTIPLY',c,n('ShaderNodeCombineXYZ',_0=n.math('MULTIPLY',g,tint[0]),_1=n.math('MULTIPLY',g,tint[1]),_2=n.math('MULTIPLY',g,tint[2])).outputs[0])
        r=n.rng(r,0,1,*rough,smooth=False); nm=n.bump(h,1.0,bump)
        if wet: k=n.math('MULTIPLY',n.rng(n.noise(p,.22,4,.55),.46,.60),wet); r=n.mix(k,r,(.03,.03,.03)); c=n.mix(k,c,n.scale(c,(.35,)*3)); nm=n.bump(h,n.math('SUBTRACT',1.0,k),bump)
        return n.bsdf(c,r,metal,nm,Specular_IOR_Level=spec)
    return fn

# ------------------------------------------------------------------ scanned models
def grab(id,names=None,fog=True,gain=None,sat=None,tint=None,unlink=True):
    """append objects from a Poly Haven .blend, reset them to the origin, add this scene's haze to their materials"""
    f=f'{PH}/model/{id}/{id}.blend'; before=set(bpy.data.materials)
    with bpy.data.libraries.load(f,link=False) as (a,b): b.objects=[x for x in a.objects if names is None or x in names]
    obs=[o for o in b.objects if o and o.type=='MESH']; [bpy.context.scene.collection.objects.link(o) for o in obs]
    if names: obs.sort(key=lambda o:names.index(o.name.split('.0')[0]) if o.name.split('.0')[0] in names else 99)
    for o in obs: o.parent=None; o.animation_data_clear(); o.hide_render=False; o.hide_viewport=False; o.location=(0,0,0)
    for m in set(bpy.data.materials)-before:
        if not m.use_nodes: continue
        n=NT(m.node_tree); out=next((x for x in m.node_tree.nodes if x.type=='OUTPUT_MATERIAL' and x.is_active_output),None)
        if not out or not out.inputs[0].links: continue
        for q in list(out.inputs['Displacement'].links): m.node_tree.links.remove(q)
        for b in [x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED']:
            s=b.inputs['Base Color']
            if s.links and (gain or sat or tint):
                c=s.links[0].from_socket; 
                if sat is not None: c=n('ShaderNodeHueSaturation',Saturation=sat,Color=c).outputs[0]
                n.set(s,n.scale(c,tuple((gain or 1)*x for x in (tint or (1,1,1)))))
        if fog and lib.FOG: n.set(out.inputs[0],fogmix(n,out.inputs[0].links[0].from_socket))
    return obs
def fit(o,size,up=None,sink=0.0):
    """normalise a scanned object: centre it in XY, stand it on z=0, scale to `size` metres (largest dimension)"""
    me=o.data; c=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',c); c=c.reshape(-1,3); M=np.array(o.matrix_basis); c=c@M[:3,:3].T; lo,hi=c.min(0),c.max(0); k=size/(hi-lo).max(); c=(c-np.array([(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]]))*k; c[:,2]-=sink*size; me.vertices.foreach_set('co',c.ravel()); me.update(); o.matrix_basis=Matrix.Identity(4); return o

# ------------------------------------------------------------------ cloud / smoke cards
def cards(name,kinds,P,size,suncol,skycol,flips=None,dens=1.0,contrast=1.35,fogk=1.0,core=None,parent=None,seed=0,idx=None,aspect=None,roll=None,fade=None,anchor=.12):
    """camera-facing volumetric elements. P: centres (kind cumulus: base points). suncol/skycol light the two baked passes."""
    rng=np.random.default_rng(seed); src=[]
    for kd in kinds:
        a=np.load(f'{CARDS}/{kd}.npy').astype(np.float32); h,w=a.shape[:2]; im=bpy.data.images.get('card_'+kd) or arr('card_'+kd,a); y0=(anchor if 'cumulus' in kd else .5)*h/w*2
        hw,hh=1.0,h/w; V=[(-hw,0,-y0),(hw,0,-y0),(hw,0,2*hh-y0),(-hw,0,2*hh-y0)]
        def fn(n,im=im):
            t=n('ShaderNodeTexImage',dict(image=im,interpolation='Cubic',extension='CLIP'),Vector=n('ShaderNodeTexCoord').outputs['UV']); s=n('ShaderNodeSeparateColor',_0=t.outputs[0]).outputs; al=n.math('MULTIPLY',t.outputs[1],dens,clamp=True)
            if fade: g=n('ShaderNodeCameraData').outputs['View Distance']; al=n.math('MULTIPLY',al,n.rng(g,fade[0],fade[1]))
            k=n.math('POWER',s[0],contrast); c=n.vmath('ADD',n.scale(n('ShaderNodeCombineXYZ',_0=k,_1=k,_2=k).outputs[0],tuple(suncol)),n.scale(n('ShaderNodeCombineXYZ',_0=s[1],_1=s[1],_2=s[1]).outputs[0],tuple(skycol)))
            if core: c=n.vmath('ADD',c,n.scale(n('ShaderNodeCombineXYZ',_0=s[2],_1=s[2],_2=s[2]).outputs[0],tuple(core)))
            e=n.emit(c); e=fogmix(n,e) if lib.FOG and fogk else e
            return n.mixs(al,n.transp(),e)
        m=mat(f'{name}_{kd}',fn,False); o=mesh(f'{name}_{kd}',V,[(0,1,2,3)],[m],smooth=False); uv=o.data.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv',[0,0,1,0,1,1,0,1]); src.append(o)
    n_=len(P); size=np.asarray(size,float); sc=np.stack([size*(np.ones(n_) if flips is None else np.asarray(flips)),size,size*(np.ones(n_) if aspect is None else np.asarray(aspect))],1)
    import worlds as W; o=W.scatter(name,P,np.zeros(n_),sc,src,parent,idx,seed); g=o.modifiers['g'].node_group; ip=next(x for x in g.nodes if x.bl_idname=='GeometryNodeInstanceOnPoints')
    # face the camera every frame (upright billboards: rotate around z, then tilt)
    N=g.nodes.new; L=g.links.new; oi=N('GeometryNodeObjectInfo'); oi.transform_space='RELATIVE'; CAMREF.append(oi); po=N('GeometryNodeInputPosition'); sb=N('ShaderNodeVectorMath'); sb.operation='SUBTRACT'; L(po.outputs[0],sb.inputs[0]); L(oi.outputs['Location'],sb.inputs[1]); al=N('FunctionNodeAlignRotationToVector'); al.axis='Y'; al.pivot_axis='Z'; L(sb.outputs[0],al.inputs['Vector'])
    if roll is not None:
        me=o.data; me.attributes.new('roll','FLOAT','POINT').data.foreach_set('value',np.asarray(roll,np.float32)); at=N('GeometryNodeInputNamedAttribute'); at.data_type='FLOAT'; at.inputs['Name'].default_value='roll'; cx=N('ShaderNodeCombineXYZ'); L(at.outputs['Attribute'],cx.inputs[1]); ro=N('FunctionNodeRotateRotation'); ro.rotation_space='LOCAL'; L(al.outputs[0],ro.inputs[0]); e2=N('FunctionNodeEulerToRotation'); L(cx.outputs[0],e2.inputs[0]); L(e2.outputs[0],ro.inputs[1]); L(ro.outputs[0],ip.inputs['Rotation'])
    else: L(al.outputs[0],ip.inputs['Rotation'])
    o.visible_shadow=False; o.visible_diffuse=False; o.visible_glossy=False
    return o
CAMREF=[]; CAMTRK=[]
def bind_camera(cam):
    for x in CAMREF: x.inputs['Object'].default_value=cam
    for c in CAMTRK: c.target=cam
