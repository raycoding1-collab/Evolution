"""Simulates one cannon blast as real smoke, saved as volume files.   blender -b -P smoke_sim.py -- outdir resolution frames"""
import bpy, sys, os, math, time, glob
from mathutils import Vector
out, res, N = sys.argv[-3], int(sys.argv[-2]), int(sys.argv[-1]); t0 = time.time()
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc = bpy.context.scene; sc.render.fps = 24; sc.frame_start, sc.frame_end = 1, N
# The gun fires along +X from the origin. Domain 14 x 8 x 8 metres.
bpy.ops.mesh.primitive_cube_add(size=1, location=(6.2, 0, .9)); d = bpy.context.object; d.name = 'Domain'; d.scale = (14, 8, 8); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
m = d.modifiers.new('f', 'FLUID'); m.fluid_type = 'DOMAIN'; s = m.domain_settings; s.domain_type = 'GAS'; s.resolution_max = res; s.cache_directory = out; s.cache_type = 'ALL'; s.cache_frame_start, s.cache_frame_end = 1, N; s.cache_data_format = 'OPENVDB'; s.openvdb_cache_compress_type = 'BLOSC' if 'BLOSC' in [e.identifier for e in s.bl_rna.properties['openvdb_cache_compress_type'].enum_items] else 'ZIP'; s.openvdb_data_depth = '16'
s.use_adaptive_domain = False; s.vorticity = .42; s.alpha = .35; s.beta = .9; s.use_dissolve_smoke = False; s.use_noise = False; s.time_scale = 1.; s.cfl_condition = 5; s.timesteps_max = 5; s.timesteps_min = 1; s.use_collision_border_front = s.use_collision_border_back = s.use_collision_border_left = s.use_collision_border_right = s.use_collision_border_top = s.use_collision_border_bottom = False
import random; rd = random.Random(5)                      # a dozen ragged jets instead of one round puff: (forward, sideways, radius, speed, first, last frame)
jets = [(.1, 0, .30, 34, 1, 6)] + [(rd.uniform(.0, .9), rd.uniform(-.35, .35), rd.uniform(.16, .36), rd.uniform(10, 30), rd.randint(1, 4), rd.randint(6, 13)) for _ in range(9)] + [(.3, .0, .42, 7., 8, 26), (.7, .3, .30, 5., 10, 34)]
for k, (x, y, r, v, a, b) in enumerate(jets):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=(x, y, rd.uniform(-.3, .3) if k else 0)); e = bpy.context.object
    for p in e.data.vertices: p.co *= 1 + .5 * (rd.random() - .5) + .35 * math.sin(p.co.x * 9 / r + k) * math.sin(p.co.y * 7 / r + 2 * k)
    f = e.modifiers.new('f', 'FLUID'); f.fluid_type = 'FLOW'; q = f.flow_settings; q.flow_type = 'SMOKE'; q.flow_behavior = 'INFLOW'; q.density = rd.uniform(2., 3.6); q.temperature = 1.6; q.use_initial_velocity = True; sp = .10 + .26 * (k > 0); q.velocity_coord = (v, v * rd.uniform(-sp, sp), v * rd.uniform(-sp, sp) + .4); q.velocity_random = min(5., v * .25); q.surface_distance = .5; q.subframes = 2 if v > 15 else 0
    tx = bpy.data.textures.new(f'n{k}', 'CLOUDS'); tx.noise_scale = .16; q.use_texture = True; q.noise_texture = tx; q.texture_size = 1; q.texture_offset = 0
    q.use_inflow = False; q.keyframe_insert('use_inflow', frame=max(0, a - 1)); q.use_inflow = True; q.keyframe_insert('use_inflow', frame=a); q.use_inflow = False; q.keyframe_insert('use_inflow', frame=b)
bpy.context.view_layer.objects.active = d; d.select_set(True); r = bpy.ops.fluid.bake_all(); f = sorted(glob.glob(out + '/**/*.vdb', recursive=True)); print('SMOKE', r, len(f), 'files', round(sum(map(os.path.getsize, f)) / 1e6, 1), 'MB', round(time.time() - t0, 1), 's', f[:1], f[-1:])
# only the density is needed for the picture: about 7 times smaller files
import openvdb; a = b = 0
for p in f: g = openvdb.read(p, 'density'); a += os.path.getsize(p); g.mapOn(lambda x: x if x > .012 else 0.); g.prune(.004); g.saveFloatAsHalf = True; openvdb.write(p, grids=[g]); b += os.path.getsize(p)
print('SMOKE slimmed', round(a / 1e6), '->', round(b / 1e6), 'MB')
