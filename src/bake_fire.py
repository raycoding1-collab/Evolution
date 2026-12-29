"""blender -b --factory-startup -P bake_fire.py -- OUTDIR [res] [frames]
Simulates a wood fire (Mantaflow gas + combustion), then integrates the glowing gas along the view axis with a
black-body ramp -> OUTDIR/fire_0000.exr ... (RGB premultiplied emission, A = opacity), a loopless 24 fps element."""
import bpy,sys,os,glob,numpy as np,openvdb as vdb,OpenImageIO as oiio
a=sys.argv[sys.argv.index('--')+1:]; OUT=a[0]; RES=int(a[1]) if len(a)>1 else 120; NF=int(a[2]) if len(a)>2 else 110; C=OUT+'/cache'; os.makedirs(C,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.render.fps=24; s.frame_start=1; s.frame_end=NF
def cube(n,loc,sc): bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=n; o.scale=sc; bpy.ops.object.transform_apply(location=False,scale=True); return o
d=cube('dom',(0,0,1.5),(1.8,1.8,3.0)); m=d.modifiers.new('f','FLUID'); m.fluid_type='DOMAIN'; D=m.domain_settings; D.domain_type='GAS'; D.resolution_max=RES; D.use_noise=False; D.cache_directory=C; D.cache_type='ALL'; D.cache_data_format='OPENVDB'; D.openvdb_cache_compress_type='BLOSC' if 0 else D.openvdb_cache_compress_type; D.cache_frame_start=1; D.cache_frame_end=NF
D.use_adaptive_domain=False; D.vorticity=.18; D.alpha=.6; D.beta=3.2; D.burning_rate=.8; D.flame_smoke=.35; D.flame_vorticity=.7; D.flame_ignition=1.4; D.flame_max_temp=2.6; D.use_dissolve_smoke=True; D.dissolve_speed=22; D.time_scale=1.0; D.cfl_condition=3; D.timesteps_max=4; D.timesteps_min=1
for k in 'use_collision_border_front use_collision_border_back use_collision_border_left use_collision_border_right use_collision_border_top use_collision_border_bottom'.split(): setattr(D,k,k.endswith('bottom'))
r=np.random.default_rng(4)
for i in range(7):   # burning log ends: separate sources that pulse, so tongues form, merge and break off
    an=i/7*6.28; q=.0 if i==0 else .22; bpy.ops.mesh.primitive_uv_sphere_add(radius=1,location=(q*np.cos(an),q*np.sin(an),.14+r.uniform(0,.08)),segments=16,ring_count=8); o=bpy.context.object; o.scale=(.085,.085,.05); m=o.modifiers.new('f','FLUID'); m.fluid_type='FLOW'; F=m.flow_settings; F.flow_type='FIRE'; F.flow_behavior='INFLOW'; F.use_initial_velocity=True
    F.temperature=1.3
    for f in range(1,NF+1,5): F.fuel_amount=float(r.uniform(.25,1.0)); F.keyframe_insert('fuel_amount',frame=f); F.velocity_coord=(float(r.normal(0,.22)),float(r.normal(0,.22)),.5); F.keyframe_insert('velocity_coord',frame=f)
bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active=d; d.select_set(True); print('BAKE',bpy.ops.fluid.bake_all(),flush=True)
fs=sorted(glob.glob(C+'/data/*.vdb')); print('VDB',len(fs))
ramp_t=np.array([0,.12,.3,.5,.7,1.0]); ramp=np.array([[0,0,0],[.35,.03,.002],[1.0,.16,.012],[1.6,.46,.05],[2.0,.86,.17],[2.4,1.35,.42]])   # soot black-body, deep red -> yellow-white
k=0
for f in fs:
    G={g.name:g for g in vdb.readAll(f)[0]}
    if k==0: print('GRIDS',{n:g.evalActiveVoxelBoundingBox() for n,g in G.items()})
    n=(int(RES*.6),int(RES*.6),RES); fl=np.zeros(n,np.float32); de=np.zeros(n,np.float32)
    if 'flame' in G: G['flame'].copyToArray(fl)
    if 'density' in G: G['density'].copyToArray(de)
    np.save(f'{C}/f_{k:04d}.npy',np.stack([fl,de]).astype(np.float16)); k+=1
print('SAVED',k,'flame max',fl.max(),'dens max',de.max())
