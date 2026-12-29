"""Shot 8: the cannonball struck canvas; out of canvas comes a bullet, nearly standing still. Time lets go, and it runs along an express engine until steam swallows it.
blender -b -P shot08.py -- out.blend    (env SMOKE = folder made by smoke_sim.py)"""
import bpy, sys, os, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion
import savanna; savanna.SUN_AZ, savanna.SUN_EL = 207., 10.
import sea, industry as I, blast, costume, look
from throw_motion import key
out = sys.argv[sys.argv.index('--') + 1]; t0 = time.time(); sc = bpy.context.scene; sc.render.fps = 24
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
SMOKE = os.environ['SMOKE']; LAST = 120; HIT = 8; Z = 1.42
S = lambda a, b, x: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(min(1, max(0, (x - a) / (b - a))))
v = lambda t: .0036 + .150 * S(30, 66, t); T = np.arange(-2, LAST + 3, .25); D_ = np.concatenate([[0], np.cumsum([v(a + .125) * .25 for a in T[:-1]])]); gone = lambda t: float(np.interp(t, T, D_)); g1 = gone(1); travel = lambda t: gone(t) - g1          # metres flown since frame 1
tipy = lambda t: -.0105 + travel(t); path = lambda t: Vector((0, tipy(t) - .0138, Z)); roll = lambda t: .30 * travel(t)
sea.sky(); savanna.HAZE[:] = [(.42, .38, .37), (1.15, .72, .42), .55]; M = I.materials(); Y0 = 4.3; I.engine(M, LAST, roll, Y0); I.track(M); I.yard(); I.town(SMOKE)
b = I.bullet()
for t in np.arange(0, LAST + 1.5, .5): key(b, 'location', path(t), t); key(b, 'rotation_quaternion', Quaternion((0, 1, 0), .5 + t * .16), t)
for f in b.animation_data.action.fcurves:
    for k in f.keyframe_points: k.interpolation = 'LINEAR'
END = 62; ob, sh = I.cloth(HIT, END, tipy); ob.location.z = Z; costume.store(ob, [x.astype(np.float32).ravel() for x in sh]); fl, sf = I.fluff(HIT + 1, None, END); fl.location.z = Z; costume.store(fl, [x.astype(np.float32).ravel() for x in sf])
# breath of the engine
white = blast.material_('Steam', 5.2, (.93, .94, .95), far=True, fill=(.75, .62, .54, .16)); smoke = blast.material_('Chuff', 2.0, (.62, .60, .59), far=True, fill=(.40, .33, .29, .10)); r = np.random.default_rng(4); eng = lambda t: Y0 + roll(t)
for k, t in enumerate(range(-34, LAST, 13)): blast.puff(SMOKE, (I.TX, eng(max(1, t)) + 4.0, 4.0), (.05, -.12, 1), t, .85, smoke, float(r.random() * 6.28), 0, 1.4)
for t, dy, s in ((58, .0, .34), (67, .3, .42), (76, .1, .5), (85, .5, .60)): blast.puff(SMOKE, (I.TX - 1.25, eng(t) + 3.7 + dy, .55), (-1, -.15 + .3 * dy, .22), t, s, white, float(r.random() * 6.28), 0, .5)
for t, dy, s in ((92, .0, 1.05), (96, .5, 1.05), (99, -.5, 1.1)): e = path(t + 21); a = Vector((I.TX - 1.2, eng(t) + 3.9 + dy, .60)); blast.puff(SMOKE, a, (e - a + Vector((0, dy, .15))), t, s, white, float(r.random() * 6.28), 0, .4)
blast.volumes(4., 128, 2)
cam = look.camera(32, 40.); cam.data.clip_start = .003; lerp = lambda a, b, x: a + (b - a) * min(1, max(0, x)) ** 2 * (3 - 2 * min(1, max(0, x)))
for t in range(0, LAST + 2):
    p = path(t); w1 = S(14, 74, t); w2 = S(70, 118, t); ph = math.radians(9 + 87 * w1 + 46 * w2); D = .074 + .020 * w1 + .004 * w2; el = .012 - .020 * w1 + .006 * w2
    pos = p + Vector((-math.sin(ph) * D, math.cos(ph) * D, el)) + look.hand_held(t, .00035, 7); w = (p - pos).normalized(); s_ = w.cross(Vector((0, 0, 1))).normalized(); up_ = s_.cross(w); th = 18 / 32
    fw = w - s_ * (.0 - .22 * w1 + .10 * w2) * th - up_ * (.0 - .10 * w1 - .08 * w2) * th / 2.39 * 2; look.aim(cam, pos, fw.normalized(), t, roll=-3 * w1 + 5 * w2 + .3 * math.sin(t * .2)); cam.data.dof.focus_distance = (p - pos).length - .004; cam.data.dof.keyframe_insert('focus_distance', frame=t)
look.setup(exposure=.35); sc.cycles.max_bounces = 6; sc.frame_start, sc.frame_end = 1, LAST; sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('BUILT', LAST, 'frames', round(time.time() - t0, 1), 's', round(os.path.getsize(out) / 1e6), 'MB')
