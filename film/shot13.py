"""Shot 13: out of the glare, the starship comes down past a ringed world onto a dark moon, and its engines throw the ground at us.
blender -b -P shot13.py -- out.blend"""
import bpy, sys, os, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion
import space, moonworld, look, savanna, costume, blast
from savanna import direction, mesh
from caveman_look import link, Nodes, material
from throw_motion import key
out = sys.argv[sys.argv.index('--') + 1]; t0 = time.time(); sc = bpy.context.scene; sc.render.fps = 24
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
LAST = 116; S = lambda a, b, x: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(min(1, max(0, (x - a) / (b - a)))); lerp = lambda a, b, u: a + (b - a) * u; moonworld.ship = lambda at, land: None; land = moonworld.build([]); PAD = Vector((-38., 78., 0)); PAD.z = float(land.z(np.array([PAD.x]), np.array([PAD.y]))[0]); G = moonworld.G
SUN = lambda t: (128., 13.)
sun = bpy.data.objects['Sun']; sun.rotation_euler = direction(*SUN(0)).to_track_quat('Z', 'Y').to_euler(); moonworld.SUN = SUN(0)
ship = space.starship(); T = 24.
path = lambda t: PAD + Vector((-26 * (1 - S(-40, 96, t)), 96 * (1 - S(-46, 100, t)), 5.6 + 104 * (1 - S(-46, 122, t)) ** 1.2))
tilt = lambda t: math.radians(34 * (1 - S(-14, 74, t)) + .5 * math.sin(t * .13))
ax = Vector((.96, .28, 0)).normalized()
for t in range(-1, LAST + 3): key(ship, 'location', path(t), t); key(ship, 'rotation_quaternion', Quaternion(ax, -tilt(t)) @ Quaternion((0, 0, 1), math.radians(160 + 26 * S(0, 90, t))), t)
fire = space.m_plume('ShipFire', (.72, .80, 1.), (.34, .40, 1.), 1.5, 26., 2.4); from siege import merge; import astronaut as A; F = []; L = np.linspace(0, 26, 40)
for a in np.arange(3) * math.pi * 2 / 3 + .3: x, y = 2.55 * math.cos(a), 2.55 * math.sin(a); F.append((*A.tube([(x, y, -1.8 - l) for l in L], [.98 + 1.9 * (l / 26) ** .6 + .10 * math.sin(l * 1.7) * math.exp(-l / 9) for l in L], 36, False, up=(1, 0, 0)), 0))
fo = link('ShipFire', merge('ShipFire', F, [fire])); fo.parent = ship; fo.visible_shadow = False
for t in range(0, LAST + 2): fo.scale = (1, 1, 1 + .05 * math.sin(t * 2.3) + .03 * math.sin(t * 3.9)); fo.keyframe_insert('scale', frame=t)
l = bpy.data.lights.new('ShipFire', 'POINT'); l.color = (.62, .72, 1.); l.shadow_soft_size = 2.; o = link('ShipFireLight', l); o.parent = ship; o.location = (0, 0, -7)
for t in range(0, LAST + 2): l.energy = 1.3e5 * (1 + .07 * math.sin(t * 2.6)); l.keyframe_insert('energy', frame=t)
# with no air the dust does not billow: it is shot outwards in flat sheets, straight and fast
r = np.random.default_rng(4); n = 420000; born = 62 + 54 * r.random(n) ** .8; a = r.random(n) * 6.2832; fan = .55 + .45 * np.sin(a * 7 + 1.3) * np.sin(a * 3 + .4) + .35 * np.sin(a * 17); el = np.radians(np.abs(r.normal(0, 1.7, n)) * (1 + 1.4 * np.clip(fan, 0, 1.4)) + .3); sp = r.uniform(26, 74, n) * (.55 + .6 * np.clip(fan, 0, 1.3)); d0 = r.uniform(1, 9, n); P0 = np.c_[PAD.x + np.cos(a) * d0, PAD.y + np.sin(a) * d0, np.full(n, PAD.z + .15)]; V = np.c_[np.cos(a) * np.cos(el) * sp, np.sin(a) * np.cos(el) * sp, np.sin(el) * sp]; siz = .006 + .026 * r.random(n) ** 6
m, N = material('SheetDust'); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeAddShader', i0=N.n('ShaderNodeBsdfDiffuse', Color=(.30, .265, .235, 1)), i1=N.n('ShaderNodeBsdfTranslucent', Color=(.30, .265, .235, 1))))
cloud = bpy.data.meshes.new('SheetDust'); cloud.vertices.add(n); cloud.vertices.foreach_set('co', P0.astype(np.float32).ravel()); cloud.attributes.new('v0', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', V.astype(np.float32).ravel()); cloud.attributes.new('t0', 'FLOAT', 'POINT').data.foreach_set('value', born.astype(np.float32)); cloud.attributes.new('rad', 'FLOAT', 'POINT').data.foreach_set('value', siz.astype(np.float32)); moonworld.fly(cloud, m, 1.)
ps = bpy.data.objects['PlanetShine'].data; ps.energy = 1.3
# the last sheet of dust reaches the lens and swallows it
moonworld.veil(LAST, lambda t: S(92, LAST - 2, t) ** 1.6, (3.5, 2, 4), (22, 22, 11), -.47, 1., .30, (90, LAST + 1))
cam = look.camera(23, 9.); cam.data.clip_end = 60000; CP = Vector((5., -6., 1.25 + float(land.z(np.array([5.]), np.array([-6.]))[0])))
for t in range(0, LAST + 2):
    u = S(0, 100, t); pos = CP + Vector((-1.6 * u, 2.2 * u, .10 * u)) + look.hand_held(t, .012, 6) + Vector((math.sin(t * 2.9), math.sin(t * 3.7), math.sin(t * 3.3))) * .010 * S(56, 84, t); tgt = path(t) + Vector((0, 0, 17)); w = (tgt - pos).normalized(); g = direction(moonworld.GIANT[0], 9.); base = (PAD + Vector((0, 0, 17)) - pos).normalized(); d = w.slerp(base, .55 + .45 * S(20, 96, t)); look.aim(cam, pos, d, t, roll=-3 + 3 * u + .3 * math.sin(t * 2.4) * S(56, 84, t)); cam.data.dof.focus_distance = 70; cam.data.dof.keyframe_insert('focus_distance', frame=t)
look.flare(cam, lambda t: cam.matrix_world.to_quaternion() @ Vector((-.35, .22, -1)), lambda t: (.0, 26. * (1 - S(0, 15, t)) ** 2.6), LAST)
look.setup(exposure=.35); sc.frame_set(56); moonworld.deep_sky(moonworld.across(cam, .50, .16, 58), .9, .8); sc.cycles.max_bounces = 5; sc.cycles.sample_clamp_indirect = 8; sc.frame_start, sc.frame_end = 1, LAST; sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('BUILT', LAST, 'frames', round(time.time() - t0, 1), 's', round(os.path.getsize(out) / 1e6), 'MB')
