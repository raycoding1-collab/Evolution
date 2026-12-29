"""Shot 10: a jet falls out of the same cloud over a city at dusk, and the air condenses round it as it reaches the speed of sound.
blender -b -P shot10.py -- out.blend    (env CLOUDS = folder made by clouds.py)"""
import bpy, sys, os, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion, Matrix
import savanna; savanna.SUN_AZ, savanna.SUN_EL = 214., 5.; savanna.HAZE[:] = [(.085, .10, .19), (.62, .27, .16), .50]
import aircraft, city, clouds, blast, look
from throw_motion import key
out = sys.argv[sys.argv.index('--') + 1]; t0 = time.time(); sc = bpy.context.scene; sc.render.fps = 24
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
C = os.environ['CLOUDS']; LAST = 104; clouds.sky(214., 5., up=(.012, .028, .105), low=(.115, .125, .22), glow=(1.25, .42, .14), sun=3.4, col=(1, .50, .24), soft=1., wide=5., disc=(70000., 60.), band=.34); city.build()
S = lambda a, b, x: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(min(1, max(0, (x - a) / (b - a)))); lerp = lambda a, b, u: a + (b - a) * u
T = np.arange(-2, LAST + 4, .5); sp = 150 + 60 * np.array([S(30, 90, t) for t in T]); hd = np.radians([-2 - 26 * S(8, 58, t) + 20 * S(56, 96, t) for t in T]); el = np.radians([-10 + 13 * S(18, 62, t) for t in T]); d = np.c_[np.sin(hd) * np.cos(el), np.cos(hd) * np.cos(el), np.sin(el)]; Q = np.concatenate([[(0, 0, 0)], np.cumsum(d[:-1] * sp[:-1, None] / 48, 0)]); Q += np.array([330., -250., 700.]) - Q[6]
path = lambda t: Vector([float(np.interp(t, T, Q[:, i])) for i in range(3)]); bank = lambda t: 62 * S(6, 26, t) * (1 - S(44, 74, t)) - 5 * math.sin(math.pi * S(66, 104, t)); face = lambda t: Vector([float(np.interp(t, T, d[:, i])) for i in range(3)]).normalized()
j = aircraft.jet()
for t in range(-1, LAST + 3): q = face(t).to_track_quat('Y', 'Z') @ Quaternion((0, 1, 0), math.radians(-bank(t))) @ Quaternion((1, 0, 0), math.radians(5 * S(8, 26, t) * (1 - S(44, 74, t)) + .3 * math.sin(t * .7))); key(j, 'location', path(t), t); key(j, 'rotation_quaternion', q, t)
near = clouds.m_cloud('DuskNear', .30, fill=(.80, .66, .66, .36)); far = clouds.m_cloud('DuskFar', .02, fill=(.52, .40, .50, .20)); p = path(8); clouds.put(C, 'tower2', (p.x + 10, p.y - 65, p.z - 40), 70., near, .5, step=1.4); r = np.random.default_rng(8)
for k, (a, b, z, s, kd) in enumerate(((-2600, 4200, 1500, 620., 'tower2'), (1500, 6200, 1700, 800., 'tower2'), (4200, 3600, 1300, 700., 'tower2'), (-600, 9000, 1900, 1100., 'tower2'), (-5200, 7600, 1500, 1000., 'tower2'), (900, 2600, 1350, 300., 'tower2'))): clouds.put(C, kd, (a, b, z), (s, s, s * .45), far, float(r.random() * 6.28), step=30.)
# vapour: a thin skirt that snaps on, trembles, and grows until there is nothing else
cone = clouds.m_cloud('Vapour', .50, col=(.99, .985, .98), fill=(1., .86, .80, .48)); ob = clouds.put(C, 'cone', (0, 0, 0), 1., cone, step=.22); ob.rotation_mode = 'QUATERNION'; ON = 66; dens = [n for n in cone.node_tree.nodes if n.type == 'PRINCIPLED_VOLUME'][0]
nt = cone.node_tree; mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; src = dens.inputs['Density'].links[0].from_socket; nt.links.new(src, mul.inputs[0]); nt.links.new(mul.outputs[0], dens.inputs['Density']); em = dens.inputs['Emission Strength'].links[0].from_node; nt.links.new(mul.outputs[0], [i for i in em.inputs if i.is_linked][0])
for t in range(0, LAST + 3):
    g = S(ON, ON + 7, t); big = S(86, LAST, t); s = np.array([5.2, 5.2, 6.4]) * (.72 + .28 * g + .03 * math.sin(t * 2.1)) * (1 + 3.4 * big); q = face(t).to_track_quat('Y', 'Z') @ Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))).to_quaternion(); q = q @ Quaternion((0, 0, 1), t * .22); at = path(t) + face(t) * (.4 + 3.2 * big); key(ob, 'scale', tuple(s), t); key(ob, 'rotation_quaternion', q, t); key(ob, 'location', at - q @ Vector((s[0], s[1], .05 * s[2])), t); mul.inputs[1].default_value = max(0., g * (1 - .25 * abs(math.sin(t * 1.7)) * (1 - big)) * (1 + 1.6 * big)); mul.inputs[1].keyframe_insert('default_value', frame=t)
for o in (j, ob):
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
blast.volumes(1., 220, 1)
cam = look.camera(32, 9.); cam.data.clip_end = 40000
for t in range(0, LAST + 2):
    p = path(t); u1, u2 = S(4, 60, t), S(62, LAST, t); az = math.radians(34 + 74 * u1 + 44 * u2); D = 21 - 3.5 * u1 + 3. * S(60, 84, t) - 9.5 * S(84, LAST, t); f = face(t); h = math.atan2(f.x, f.y); fl = Vector((math.sin(h), math.cos(h), 0)); si = Vector((-math.cos(h), math.sin(h), 0)); pos = p + fl * math.cos(az) * D + si * math.sin(az) * D + Vector((0, 0, lerp(1.0, 6.4, u1) - 3.4 * u2)) + look.hand_held(t, .10, 5) + Vector((math.sin(t * 2.7), math.sin(t * 3.3), math.cos(t * 2.9))) * .035 * S(ON, ON + 6, t); w = (p - pos).normalized(); s_ = w.cross(Vector((0, 0, 1))).normalized(); th = 18 / 32
    look.aim(cam, pos, (w - s_ * lerp(.06, -.14, u1) * (1 - .6 * u2) * th + Vector((0, 0, lerp(-.02, .03, u2)))).normalized(), t, roll=lerp(-9, 7, u1) * (1 - u2) + .6 * math.sin(t * .13)); cam.data.dof.focus_distance = (p - pos).length; cam.data.dof.keyframe_insert('focus_distance', frame=t)
look.setup(exposure=.55); sc.cycles.max_bounces = 5; sc.frame_start, sc.frame_end = 1, LAST; sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('BUILT', LAST, 'frames', round(time.time() - t0, 1), 's', round(os.path.getsize(out) / 1e6), 'MB')
