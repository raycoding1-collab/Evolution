"""Shot 6: an arrow, one of hundreds, over a castle siege, into the smoke of the gun that answers it.
blender -b -P shot06.py -- out.blend    (env SMOKE = folder made by smoke_sim.py)"""
import bpy, sys, os, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion
import savanna; savanna.SUN_AZ, savanna.SUN_EL = 70., 15.
import siege, blast, look
from caveman_look import link
from throw_motion import key
out = sys.argv[sys.argv.index('--') + 1]; t0 = time.time(); sc = bpy.context.scene; sc.render.fps = 24
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
SMOKE = os.environ['SMOKE']; HERE = os.path.dirname(os.path.abspath(__file__)); LAST, FIRE = 92, 62
savanna.sky(); siege.arrow(); siege.build(HERE + '/assets/caveman_body.blend')
# the flight: a long shallow fall onto the gun
A0, A1, T1 = Vector((-5.5, -6., 41.5)), siege.MUZZLE + Vector((0, -.4, .05)), 88.
def path(t):
    u = (t - 1) / (T1 - 1); p = A0.lerp(A1, u); p.z += 9.5 * u * (1 - u); return p
head = lambda t: (path(t + .5) - path(t - .5)).normalized()
hero = link('Hero', bpy.data.meshes['Arrow']); hero.rotation_mode = 'QUATERNION'; vol = siege.flight(path)
def quat(t, spin): d = head(t); w = .010 * math.exp(-t / 40) * math.sin(t * 1.9); return (d + Vector((w, 0, w * .6))).to_track_quat('Y', 'Z') @ Quaternion((0, 1, 0), spin)
for t in np.arange(0, LAST + 1.5, .5): key(hero, 'location', path(t), t); key(hero, 'rotation_quaternion', quat(t, .9 + t * .115), t)
for t in range(0, LAST + 2, 2): key(vol, 'location', path(t) + Vector((0, 3, 0)), t)
for o in (hero, vol):
    for f in o.animation_data.action.fcurves:
        for k in f.keyframe_points: k.interpolation = 'LINEAR'
# the answer
m = blast.material_('GunSmoke', 3.4, glow=(80., 17), t0=FIRE); mz = siege.MUZZLE; up = Vector((-.03, -1., .10)); blast.puff(SMOKE, mz + Vector((0, -.2, 0)), up, FIRE, 2.0, m); blast.flash(mz + Vector((0, -2.4, .3)), FIRE, 26000., 9, .7); blast.embers(mz + Vector((0, -.4, 0)), up, FIRE, 700, 34.)
gun = bpy.data.objects['Bombard']
for t in range(FIRE - 1, LAST + 1): s = max(0, t - FIRE); key(gun, 'location', mz + Vector((0, .55 * (1 - math.exp(-s * .8)), 0)), t)
old = blast.material_('OldSmoke', 1.6, (.62, .58, .55), far=True); [blast.puff(SMOKE, p, d, 1, s, old, r_, 26, 1.6) for p, d, s, r_ in ((Vector((-47, 116, 12)), (.5, -.1, 1), 2.6, 1.), (Vector((60, 128, 14)), (.45, .1, 1), 3.2, 2.), (Vector((-70, 60, 2)), (.6, .1, 1), 2.4, .4))]
dust = blast.material_('OldDust', 3.2, (.76, .60, .42), far=True, fill=(.50, .34, .20, .10)); dq = path(1)          # we arrive in the dust of the last age, and leave it behind
for dx, dy, dz, s, off, r_ in ((.0, 1.5, -2.6, 1.0, 14, .3), (-1.6, .2, -2.2, .9, 18, 2.), (1.8, 2.4, -2.4, 1.0, 16, 4.), (.2, 4.5, -3.2, 1.2, 12, 5.)): blast.puff(SMOKE, dq + Vector((dx, dy, dz)), (.1, .25, 1), 1, s, dust, r_, off, .5)
blast.volumes(2.5, 200, 3)
cam = look.camera(28, 10.); lerp = lambda a, b, x: a + (b - a) * min(1, max(0, x)) ** 2 * (3 - 2 * min(1, max(0, x)))
for t in range(0, LAST + 1):                                       # the arrow keeps its place in the picture; the world swings round it
    u = (t - 1) / (T1 - 1); d = head(t); side = Vector((d.y, -d.x, 0)).normalized(); up_ = side.cross(d); a = lerp(.95, .30, u * 1.15); b = lerp(.42, .12, u * 1.2); back = lerp(1.02, .92, u)
    p = path(t) + side * a * .36 + up_ * b - d * back + look.hand_held(t, .008, 2); v = (path(t) + d * .10 - p).normalized(); s2 = v.cross(Vector((0, 0, 1))).normalized(); w = s2.cross(v)
    sx, sy = lerp(-.20, -.10, u), lerp(.12, -.16, u * 1.1); th = 18 / 28; v = (v - s2 * sx * th - w * sy * th / 2.39 * 2).normalized(); look.aim(cam, p, v, t, roll=lerp(-5, 1.5, u) + .4 * math.sin(t * .21)); cam.data.dof.focus_distance = (path(t) - p).length; cam.data.dof.keyframe_insert('focus_distance', frame=t)
look.setup(exposure=.15); sc.cycles.max_bounces = 5; sc.frame_start, sc.frame_end = 1, LAST; sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('BUILT', LAST, 'frames', round(time.time() - t0, 1), 's', round(os.path.getsize(out) / 1e6), 'MB')
