"""Shot 4: riding with the stone over a running herd; it drops towards a tree, and the trunk sweeps past the lens.
blender -b -P shot04.py -- out.blend    (env SMOKE = folder made by smoke_sim.py, used for the dust)"""
import bpy, sys, os, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion
import savanna, stone, beasts, blast, look
from caveman_look import link
from throw_motion import key
out = sys.argv[sys.argv.index('--') + 1]; t0 = time.time(); sc = bpy.context.scene; sc.render.fps = 24
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
SMOKE = os.environ['SMOKE']; LAST = 84; PACE = .72; HIT = 81.          # PACE: slow motion; HIT: the trunk is between lens and stone
savanna.build(clear=1.0, density=.9); gz = lambda x, y: float(savanna.ground_z(x, y))
# the tree at the end of the flight
ZS = 2.15; CAM = 1.02; R = 1.4; TX = -CAM + .22 + R * 1.06; gate = link('Gate', savanna.baobab(np.random.default_rng(12), 'gate', R)); gate.location = (TX, 0, gz(TX, 0))
# the stone's flight, in slowed seconds
V, G = 19. * PACE, 2.4; s1 = (HIT - 1) / 24; z1 = gz(0, 0) + ZS; z0 = 14.; vz = (z1 - z0 + G * s1 * s1 / 2) / s1
def path(t): s = (t - 1) / 24; return Vector((1.6 * (1 - s / s1) ** 2 * (1 if s < s1 else 0), V * (s1 - s), z0 + vz * s - G * s * s / 2))
st = stone.make(); st.rotation_mode = 'QUATERNION'
for t in np.arange(0, LAST + 1.5, .5): key(st, 'location', path(t), t); key(st, 'rotation_quaternion', Quaternion(Vector((.9, .25, .35)).normalized(), 1.1 + t * .17), t)
for f in st.animation_data.action.fcurves:
    for k in f.keyframe_points: k.interpolation = 'LINEAR'
# the herd runs the same way; the stone overtakes it
free = lambda x, y: ~((np.abs(x + .1) < 2.9) & (y < 60)) & ~((np.abs(x + .5) < 3.5) & (np.abs(y - 14) < 32)); P = beasts.spread(430, (-46, 34, -125, 74), 3.1, free); H = beasts.herd('gnu', P, math.pi, 11. * PACE, rate=1.9 * PACE); beasts.on_ground(H); print('HERD', len(P))
r = np.random.default_rng(6); dust = blast.material_('Dust', .55, (.62, .47, .32), far=True)
for k in range(15): x, y = r.uniform(-44, 32), r.uniform(-110, 40); x += 9 * np.sign(x) if abs(x) < 9 else 0; blast.puff(SMOKE, (x, y, gz(x, y) - .5), (r.normal(0, .3), .9, .35), 1, r.uniform(2.6, 4.6), dust, float(r.random() * 6.28), int(r.integers(8, 30)), 2.2)
blast.volumes(4., 96, 1)
cam = look.camera(28, 13.); lerp = lambda a, b, x: a + (b - a) * min(1, max(0, x)) ** 2 * (3 - 2 * min(1, max(0, x)))
for t in range(0, LAST + 2):
    u = (t - 1) / (HIT - 1); p = path(t); d = (path(t + .5) - path(t - .5)).normalized(); a = math.radians(lerp(8, 82, (u - .30) / .62)); D = lerp(.50, CAM, u * 1.1); flat = Vector((d.x, d.y, 0)).normalized(); left = Vector((-1, 0, 0))
    pos = p - flat * math.cos(a) * D + left * math.sin(a) * D + Vector((0, 0, lerp(.10, .03, u))) + look.hand_held(t, .006, 3); w = (p - pos).normalized(); s_ = w.cross(Vector((0, 0, 1))).normalized(); up_ = s_.cross(w); th = 18 / 28
    fw = (w - s_ * lerp(-.22, -.06, u) * th - up_ * lerp(-.24, -.06, u) * th / 2.39 * 2); look.aim(cam, pos, fw.normalized(), t, roll=lerp(-7, 0, u * 1.2) + .4 * math.sin(t * .2)); cam.data.dof.focus_distance = (p - pos).length; cam.data.dof.keyframe_insert('focus_distance', frame=t)
look.setup(exposure=.45); sc.cycles.max_bounces = 5; sc.frame_start, sc.frame_end = 1, LAST; sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('BUILT', LAST, 'frames', round(time.time() - t0, 1), 's', round(os.path.getsize(out) / 1e6), 'MB')
