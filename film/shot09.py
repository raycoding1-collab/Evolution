"""Shot 9: steam becomes cloud, and a fighter of the 1940s bursts out of it, rolls over a sea of cloud and dives into the next one.
blender -b -P shot09.py -- out.blend    (env SMOKE, CLOUDS = folders made by smoke_sim.py and clouds.py)"""
import bpy, sys, os, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion
import aircraft, clouds, blast, look
from throw_motion import key
out = sys.argv[sys.argv.index('--') + 1]; t0 = time.time(); sc = bpy.context.scene; sc.render.fps = 24
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
SMOKE, C = os.environ['SMOKE'], os.environ['CLOUDS']; LAST = 112; V = 78.; clouds.sky(150., 17., up=(.022, .085, .30), low=(.30, .47, .74), glow=(1.35, .86, .52), sun=7.5, col=(1, .82, .60))
S = lambda a, b, x: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(min(1, max(0, (x - a) / (b - a)))); lerp = lambda a, b, u: a + (b - a) * u
roll = lambda t: -14 + 30 * S(1, 26, t) - 376 * S(34, 84, t) + 12 * S(80, 104, t); path = lambda t: Vector((1.7 * math.sin(math.radians(roll(t))) * S(20, 40, t) * (1 - S(84, 100, t)) - .010 * max(0, t - 70) ** 1.5, V * (t - 1) / 24, 1.5 * math.sin(math.radians(roll(t) * .5)) ** 2 + .9 * math.sin(t * .06) + 4. * S(1, 30, t)))
f = aircraft.fighter(LAST)
for t in range(-1, LAST + 3): d = (path(t + .5) - path(t - .5)).normalized(); key(f, 'location', path(t), t); q = d.to_track_quat('Y', 'Z') @ Quaternion((1, 0, 0), .02 + .012 * math.sin(t * .31)) @ Quaternion((0, 1, 0), math.radians(-roll(t))); key(f, 'rotation_quaternion', q, t)
for fc in f.animation_data.action.fcurves:
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
near = clouds.m_cloud('CloudNear', .42, fill=(.74, .80, .92, .46)); mid = clouds.m_cloud('CloudMid', .085, fill=(.40, .54, .84, .20)); far = clouds.m_cloud('CloudFar', .030, fill=(.46, .60, .88, .27)); low = clouds.m_cloud('CloudSea', .055, fill=(.36, .50, .82, .17))
y = lambda t: V * (t - 1) / 24; ST = dict(CloudNear=1.3, CloudMid=4., CloudFar=22., CloudSea=11.); put = lambda k_, at, s_, m_, *a: clouds.put(C, k_, at, s_, m_, *a, step=ST[m_.name])
put('tower2', (-4, y(15) - 57, -36), 62., near, .15); put('tower2', (6, y(98) + 66, -52), 90., near, 1.2); put('tower0', (-10, y(98) + 150, -110), 130., near, .4)
r = np.random.default_rng(5)
for k, (kind, a, b, z, s) in enumerate((('tower0', 118, 120, -95, 62.), ('tower1', 210, 330, -190, 135.), ('tower2', 84, 235, -78, 40.), ('tower1', -150, 420, -170, 110.), ('tower0', 330, 60, -210, 160.), ('tower2', 190, 520, -160, 120.))): put(kind, (a, b, z), s, mid, float(r.random() * 6.28))
for k, (kind, a, b, z, s) in enumerate((('tower1', 1500, 900, -420, 620.), ('tower0', 2400, -500, -420, 800.), ('tower1', 1900, 2400, -420, 760.), ('tower0', -900, 2700, -420, 700.), ('tower1', 300, 3300, -420, 900.), ('tower0', 3100, 1300, -420, 900.), ('tower2', 900, 1900, -400, 420.))): put(kind, (a, b, z), s, far, float(r.random() * 6.28))
for i in range(-1, 3):
    for j in range(-1, 3): put('sea', (i * 1890, j * 1890, -430), (450., 450., 520.), low)
white = blast.material_('Wisp', .55, (.97, .98, 1.), far=True, fill=(.70, .78, .92, .5))
for t, dx, dz, s in ((9, -1.5, -.6, 1.5), (11, 2.6, .4, 1.8), (13, -3.6, .2, 1.6), (15, .5, -1., 1.9), (17, 3.8, -.3, 1.5)): p = path(t); blast.puff(SMOKE, (p.x + dx, p.y - 7, p.z + dz), (dx * .05, 1, .06), t, s, white, float(r.random() * 6.28), 4, 1.2)
blast.volumes(1., 300, 1)
cam = look.camera(35, 8.)
for t in range(0, LAST + 2):
    p = path(t); u1, u2 = S(4, 62, t), S(56, 112, t); az = math.radians(24 + 66 * u1 + 62 * u2); D = 14.5 - 3.4 * u1 + 1.5 * u2; h = -1.7 + 3.4 * u1 + .6 * u2; c = Vector((.45 * p.x, p.y, .7 * p.z + 1.2)); pos = c + Vector((-math.sin(az) * D, math.cos(az) * D, h)) + look.hand_held(t, .06, 3); w = (p - pos).normalized(); s_ = w.cross(Vector((0, 0, 1))).normalized(); th = 18 / 35
    look.aim(cam, pos, (w - s_ * lerp(.10, -.16, u1) * th + Vector((0, 0, -.03))).normalized(), t, roll=-4 + 9 * u1 - 6 * u2 + .5 * math.sin(t * .13)); cam.data.dof.focus_distance = (p - pos).length; cam.data.dof.keyframe_insert('focus_distance', frame=t)
look.setup(exposure=-.25); sc.cycles.max_bounces = 5; sc.frame_start, sc.frame_end = 1, LAST; sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('BUILT', LAST, 'frames', round(time.time() - t0, 1), 's', round(os.path.getsize(out) / 1e6), 'MB')
