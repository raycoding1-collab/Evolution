"""Shot 5: out from behind the tree with a spear, over wheat, past standing stones, towards a pyramid being built, into the dust of chariots.
blender -b -P shot05.py -- out.blend    (env SMOKE = folder made by smoke_sim.py, used for the dust)"""
import bpy, sys, os, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion
import savanna; savanna.SUN_AZ, savanna.SUN_EL = 74., 17.
import ancient, beasts, blast, look
from caveman_look import link
from throw_motion import key
out = sys.argv[sys.argv.index('--') + 1]; t0 = time.time(); sc = bpy.context.scene; sc.render.fps = 24
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
SMOKE = os.environ['SMOKE']; HERE = os.path.dirname(os.path.abspath(__file__)); LAST = 104; PACE = .72; HIT = 1.
savanna.sky(moon_az=170, moon_el=-20); savanna.HAZE[:] = [(.47, .40, .35), (1.15, .76, .44), .52]; K = ancient.build(HERE + '/assets/caveman_body.blend', LAST, PACE); lin = lambda o: [setattr(k, 'interpolation', 'LINEAR') for f in o.animation_data.action.fcurves for k in f.keyframe_points]
gz = lambda x, y: float(ancient.ground(x, y)); CAM = 1.05; R = 1.4; TX = -CAM + .22 + R * 1.06; V = 19. * PACE; Y0 = 14.; gate = link('Gate', savanna.baobab(np.random.default_rng(12), 'gate', R)); gate.location = (TX, Y0, gz(TX, Y0))
G = 2.0; S1 = (LAST - 1) / 24
def path(t): s = (t - HIT) / 24; return Vector((0, Y0 - V * s, gz(0, 0) + 2.05 + 1.0 * (1 - math.exp(-max(0, s) * 1.2)) + 3.55 * s * .55 - G * s * s / 4.2))
head = lambda t: (path(t + .5) - path(t - .5)).normalized(); sp = ancient.spear(); TIP = 1.0
for t in np.arange(-1, LAST + 1.5, .5): d = head(t); w = .012 * math.exp(-max(0, t) / 50); key(sp, 'rotation_quaternion', (d + Vector((w * math.sin(t * 1.1), 0, w * math.cos(t * 1.1)))).to_track_quat('Y', 'Z') @ Quaternion((0, 1, 0), 1.30 + 1.75 * min(1, max(0, (t - 10) / 62)) ** 2 * (3 - 2 * min(1, max(0, (t - 10) / 62))) + .10 * math.sin(t * .11)), t); key(sp, 'location', path(t) - d * TIP, t)
lin(sp)
# chariots cut across the spear's way and leave a wall of dust
horse = beasts.body('horse'); dust = blast.material_('Dust', .95, (.72, .56, .40), far=True, fill=(.50, .34, .20, .10)); wall = blast.material_('Wall', 2.6, (.76, .60, .42), far=True, fill=(.50, .34, .20, .10)); r = np.random.default_rng(9); END = path(LAST)
for i, (x0, y0, hd, sp_) in enumerate(((13.5, -30., 2.62, 12.), (20., -37.5, 2.72, 12.4), (28., -44., 2.55, 11.6), (39., -58., 2.6, 12.))):
    c = ancient.chariot(K, horse, f'Chariot{i}'); c.rotation_mode = 'XYZ'; d = Vector((-math.sin(hd), math.cos(hd), 0)); v = sp_ * PACE
    for t in range(0, LAST + 3, 2): p = Vector((x0, y0, 0)) + d * v * (t - 40) / 24; key(c, 'location', (p.x, p.y, gz(p.x, p.y) + .02 * abs(math.sin(t * .9 + i))), t); key(c, 'rotation_euler', (.018 * math.sin(t * .7 + i), .02 * math.sin(t * .53 + i), hd), t)
    for j in range(7): t = 8 + j * 14; p = Vector((x0, y0, 0)) + d * v * (t - 44) / 24; blast.puff(SMOKE, (p.x, p.y, gz(p.x, p.y) - .3), (-d.x + r.normal(0, .3), -d.y + r.normal(0, .3), .55), t, 1.0 + .16 * j, dust, float(r.random() * 6.28), 0, 1.2)
for j, (dx, dy, s, t, off) in enumerate(((2.2, -4., 1.5, 50, 0), (-2.4, -7., 1.7, 44, 0), (.5, -2., 1.5, 58, 0), (-1.8, -1., 1.3, 62, 0), (3.2, -9., 2.1, 40, 0), (-.4, -11., 2.2, 38, 0))): blast.puff(SMOKE, (END.x + dx, END.y + dy, gz(0, END.y) - .4), (r.normal(0, .3), .5, .75), t, s, wall, float(r.random() * 6.28), off, 1.)
blast.volumes(4., 110, 1)
cam = look.camera(28, 9.); lerp = lambda a, b, x: a + (b - a) * min(1, max(0, x)) ** 2 * (3 - 2 * min(1, max(0, x)))
for t in range(0, LAST + 2):
    u = (t - 1) / (LAST - 1); p = path(t); d = head(t); a = math.radians(lerp(82, 13, (u - .16) / .55)); D = lerp(CAM, 1.55, (u - .1) * 1.6); flat = Vector((d.x, d.y, 0)).normalized(); left = Vector((-1, 0, 0))
    pos = p - flat * math.cos(a) * D + left * math.sin(a) * D + Vector((0, 0, lerp(.03, .26, u * 1.5))) + look.hand_held(t, .006, 6); w = (p - pos).normalized(); s_ = w.cross(Vector((0, 0, 1))).normalized(); up_ = s_.cross(w); th = 18 / 28
    fw = w - s_ * lerp(-.06, -.12, u) * th - up_ * lerp(-.06, -.16, u * 1.4) * th / 2.39 * 2; look.aim(cam, pos, fw.normalized(), t, roll=lerp(0, 3.5, u * 1.3) + .4 * math.sin(t * .2)); cam.data.dof.focus_distance = (p - pos).length; cam.data.dof.keyframe_insert('focus_distance', frame=t)
look.setup(exposure=.35); sc.cycles.max_bounces = 5; sc.frame_start, sc.frame_end = 1, LAST; sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('BUILT', LAST, 'frames', round(time.time() - t0, 1), 's', round(os.path.getsize(out) / 1e6), 'MB')
