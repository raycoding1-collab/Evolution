"""Shot 7: out of the gun's smoke with a cannonball, across the water between fighting ships, at an enemy topsail.
blender -b -P shot07.py -- out.blend    (env SMOKE = folder made by smoke_sim.py)"""
import bpy, sys, os, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion
import savanna; savanna.SUN_AZ, savanna.SUN_EL = 70., 14.
import sea, blast, look
from throw_motion import key
out = sys.argv[sys.argv.index('--') + 1]; t0 = time.time(); sc = bpy.context.scene; sc.render.fps = 24
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
SMOKE = os.environ['SMOKE']; LAST = 84; FIRE = -13
sea.sky(); sea.water(LAST); D = math.radians
enemy = sea.afloat(sea.ship('Enemy', .50), (9, 128), D(224), LAST, 1.); s2 = sea.afloat(sea.ship('Second', .3, ('main',), (.42, .40, .36)), (-92, 205), D(-28), LAST, 2.6); s3 = sea.afloat(sea.ship('Third', -.2, ('fore', 'main'), (.05, .08, .22), False), (112, 255), D(198), LAST, 4.); s4 = sea.afloat(sea.ship('Fourth', .4, (), (.40, .04, .03), False), (-30, 390), D(165), LAST, 5.5); s5 = sea.afloat(sea.ship('Fifth', .4, ('main',), (.05, .08, .22), False), (-215, 420), D(10), LAST, .4)
sea.crew([enemy, s2, s3], os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'caveman_body.blend'))
# the ball: leaves the muzzle rising, aimed at the fore topsail
A0, T1 = Vector((0, .5, 9.)), 92.; sc.frame_set(80); bpy.context.view_layer.update(); A1 = enemy.matrix_world @ Vector((-26 + 52 * .80 + 2., 1.0, 31.5))
def path(t): u = (t + 0.) / T1; p = A0.lerp(A1, u); p.z += 5.5 * u * (1 - u); return p
head = lambda t: (path(t + .5) - path(t - .5)).normalized(); b = sea.ball()
for t in np.arange(0, LAST + 1.5, .5): key(b, 'location', path(t), t); key(b, 'rotation_quaternion', Quaternion(Vector((.92, .2, .33)).normalized(), -.5 - t * .16), t)
for f in b.animation_data.action.fcurves:
    for k in f.keyframe_points: k.interpolation = 'LINEAR'
fwd = Vector((.02, 1., .10)); own = blast.material_('GunSmoke', 3.2, glow=(6., 34), t0=FIRE); blast.puff(SMOKE, A0 + Vector((0, -2.2, -.1)), fwd, FIRE, 2.7, own); blast.flash(A0 + Vector((.3, 1.5, .2)), FIRE, 900., 34, .8); blast.embers(A0, fwd, FIRE, 700, 40., 4)
# broadsides
far = blast.material_('FarSmoke', 6., (.80, .77, .73)); r = np.random.default_rng(5); port = [2.6, 5.0]
def broadside(e, fr, us, side, scale=1.25):
    for t, u, z in zip(fr, us, r.choice(port, len(us))):
        sc.frame_set(max(1, int(t))); bpy.context.view_layer.update(); W = e.matrix_world; c = W @ Vector(sea.hull_at(u, z, side)); d = (W.to_3x3() @ Vector((r.normal(0, .06), side, .08))).normalized(); m = blast.material_('Broadside', 6., (.80, .77, .73), glow=(130., 6), t0=int(t), far=True); blast.puff(SMOKE, c + d * 1.4, d, int(t), scale, m, float(r.random() * 6.28), 0, .7); blast.flash(c + d * 3., int(t), 9000., 5, .5)
broadside(enemy, [17, 22, 28, 35, 43, 52], [.84, .68, .52, .76, .36, .20], 1, 1.9); broadside(s2, [-20, 8, 30, 36, 58], [.7, .3, .55, .8, .42], -1, 2.4); broadside(s3, [-10, 14, 47], [.4, .6, .75], 1, 2.5)
bank = blast.material_('Bank', 1.5, (.72, .70, .68), far=True)                                       # old smoke lying on the water
for p, d, s, o_ in (((-120, 180, 1), (1, .2, .12), 6., 30), ((60, 235, 2), (1, -.1, .1), 6.5, 24), ((-60, 380, 2), (1, .1, .1), 9., 28), ((150, 330, 2), (-1, .1, .12), 9., 22), ((-260, 400, 2), (1, 0, .1), 10., 26), ((22, 150, 1), (1, .3, .15), 3.6, 28)): blast.puff(SMOKE, p, d, 1, s, bank, float(r.random() * 6.28), o_, 3.)
spout = blast.material_('Spout', 16., (.95, .97, 1.), far=True)                                         # shot falling short
for p, t, s in (((-15, 78, -1.5), 14, .8), ((27, 96, -1.5), 40, .9), ((-34, 118, -1.5), 57, 1.)): blast.puff(SMOKE, p, (.10, 0, 1), t, s, spout, 1., 0, .4)
blast.volumes(4., 128, 2); cam = look.camera(28, 10.); lerp = lambda a, b, x: a + (b - a) * min(1, max(0, x)) ** 2 * (3 - 2 * min(1, max(0, x)))
for t in range(1, LAST + 1):
    u = (t - 1) / (LAST - 1); d = head(t); side = Vector((d.y, -d.x, 0)).normalized(); up_ = side.cross(d); a = lerp(.30, -.10, u); h = lerp(.12, .055, u * 4); back = lerp(.92, .86, u)
    p = path(t) + side * a * .36 + up_ * h - d * back + look.hand_held(t, .008, 5); v = (path(t) + d * .10 * (1 - min(1, u * 4)) - p).normalized(); s_ = v.cross(Vector((0, 0, 1))).normalized(); sx = lerp(-.10, -.24, u * 1.3); th = 18 / 28; v = v - s_ * sx * th; pin = math.asin((v - s_.cross(v) * -.20 * th / 2.39 * 2).normalized().z); pit = lerp(pin, D(lerp(1.2, 9., (u - .55) / .45)), (t - 9) / 26);  
    v = Vector((v.x, v.y, 0)).normalized() * math.cos(pit) + Vector((0, 0, math.sin(pit)))
    v.normalize(); look.aim(cam, p, v, t, roll=lerp(1.5, -3.5, u * 1.4) + .4 * math.sin(t * .21)); cam.data.dof.focus_distance = (path(t) - p).length; cam.data.dof.keyframe_insert('focus_distance', frame=t)
look.setup(exposure=.15); sc.cycles.max_bounces = 5; sc.frame_start, sc.frame_end = 1, LAST; sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('BUILT', LAST, 'frames', round(time.time() - t0, 1), 's', round(os.path.getsize(out) / 1e6), 'MB')
