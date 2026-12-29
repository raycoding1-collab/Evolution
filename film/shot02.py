"""Shot 2: his face. Eyes come up from the stone and find the Moon.   blender -b caveman.blend -P shot02.py -- out.blend"""
import bpy, sys, os, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion, Euler
import throw_motion as tm, costume, savanna, look
out = sys.argv[sys.argv.index('--') + 1]; t0 = time.time(); sc = bpy.context.scene; sc.render.fps = 24; END = 108
h, rig = bpy.data.objects['Caveman'], bpy.data.objects['Caveman.rig']; rig.animation_data_clear(); rig.data.pose_position = 'POSE'
for b in rig.pose.bones: b.matrix_basis.identity(); b.rotation_mode = 'QUATERNION'
heavy = [o for o in bpy.data.objects if o.type == 'CURVES']
for o in heavy: o.hide_viewport = True
h.modifiers['fine'].show_viewport = False


def turn(bone, e, t):
    """Rotation in plain directions: e = (nod down+, lean, turn) in degrees."""
    m = rig.data.bones[bone].matrix_local.to_quaternion(); q = Euler([math.radians(v) for v in e], 'XYZ').to_quaternion(); pb = rig.pose.bones[bone]; pb.rotation_quaternion = m.inverted() @ q @ m; pb.keyframe_insert('rotation_quaternion', frame=t)


S = lambda a, b, t: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(min(1, max(0, (t - a) / (b - a))))
N = lambda t, k: sum(math.sin(t / 24 * w * 6.283 + k * 1.9) * a for w, a in ((.21, 1.), (.47, .55), (1.1, .18)))
for t in range(-1, END + 2):
    up = S(26, 58, t); set_ = S(74, 92, t); br = math.sin(t / 24 * 6.283 / 3.4 - .6)
    turn('spine_03', (2 - 1.2 * br - 1.5 * up, 0, -3 * up), t); turn('neck_01', (9 - 17 * up + .3 * N(t, 1) + 2.0 * set_, .6 * N(t, 2), -6 * up), t); turn('head', (10 - 21 * up + .5 * N(t, 3) + 2.5 * set_, -2 + 3.2 * up + .5 * N(t, 4), 4 - 14 * up + .6 * N(t, 5)), t)
    turn('clavicle_l', (0, 1.0 * br, 0), t); turn('clavicle_r', (0, -1.0 * br, 0), t); turn('upperarm_l', (0, 38, 0), t); turn('upperarm_r', (0, -38, 0), t)
moon = savanna.direction(-27, 13); down = Vector((-.05, -1, -.50)).normalized(); dart = {}
rng = np.random.default_rng(4); jit = Vector((0, 0, 0)); keys = list(range(1, END + 1)); hold = 0


def gaze(t):
    global jit, hold
    if t >= hold: jit = Vector(rng.normal(0, .013, 3)); hold = t + int(rng.integers(9, 26))      # eyes never sit perfectly still
    return (down.lerp(moon, .42 * S(20, 26, t) + .58 * S(27, 54, t)) + jit * (1 if t < 74 else .4)).normalized()


tm.look_at(rig, gaze, keys); tm.hair_sway(rig, 1, END, clock=lambda t: t, limit=.03)
bl = [(1, 0), (21, 0), (23, 1.), (24, 1.), (28, 0), (66, 0), (68, .95), (69, .95), (72, 0), (END, 0)]; LR = ('left', 'right')
tm.express(h, {**{f'eye-{s}-closure': [(1, .22), (20, .26)] + [(t, max(v, .0)) for t, v in bl[1:]] for s in LR}, **{f'eye-{s}-opened-up': [(24, 0), (34, .45), (72, .40), (90, .10)] for s in LR}, **{f'eye-{s}-slit': [(74, .05), (92, .45)] for s in LR},
               **{f'eyebrows-{s}-inner-up': [(24, .05), (44, .50), (70, .42), (86, .0)] for s in LR}, **{f'eyebrows-{s}-down': [(1, .30), (26, .25), (44, .0), (72, .05), (90, .85), (END, .9)] for s in LR},
               'mouth-compression': [(1, .1), (70, .05), (92, .65)], 'nose-left-dilatation': [(70, 0), (84, .7), (END, .3)], 'nose-right-dilatation': [(70, 0), (84, .7), (END, .3)], 'nose-compression': [(74, 0), (94, .35)]})
p = costume.pelt(h, rig); p.data.materials.clear(); p.data.materials.append(costume.m_hide()); print('PELT fur', costume.fur(p, 'UVMap', 80000, .046, costume.m_fur(), 'PeltFur', .60)[1]); savanna.build(density=.8)
cam = look.camera(85, 2.8); sc.frame_set(60); W = rig.matrix_world
for t in range(1, END + 1):
    sc.frame_set(t); M = (W @ rig.pose.bones['head'].matrix) @ rig.data.bones['head'].matrix_local.inverted(); eye = (M @ Vector((.029, -.143, 1.629)) + M @ Vector((-.029, -.143, 1.629))) / 2; u = (t - 1) / (END - 1); u = u * u * (3 - 2 * u)
    if t == 1: f = eye.copy()
    f = f.lerp(eye, .10); az, D = math.radians(-13 - 3 * u), 1.42 - .24 * u; pos = Vector((math.sin(az) * D, -.12 - math.cos(az) * D, 1.585)) + look.hand_held(t, .0022); aim = Vector((f.x * .7 + .012, -.12, f.z - .028)); look.aim(cam, pos, (aim - pos).normalized(), t)
    cam.data.dof.focus_distance = (eye + (pos - eye).normalized() * .003 - pos).dot((aim - pos).normalized()); cam.data.dof.keyframe_insert('focus_distance', frame=t)
import caveman_look
l = bpy.data.lights.new('Catch', 'AREA'); l.energy = 1.1; l.size = .35; l.color = (1, .86, .72); o = caveman_look.link('Catch', l); o.location = (.25, -1.75, 2.0); o.rotation_euler = (Vector((0, -.14, 1.62)) - o.location).to_track_quat('-Z', 'Y').to_euler()
look.setup(exposure=.55); sc.frame_start, sc.frame_end = 1, END
for o in heavy: o.hide_viewport = False
h.modifiers['fine'].show_viewport = True; sc.frame_set(1); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('BUILT', END, 'frames', round(time.time() - t0, 1), 's', round(os.path.getsize(out) / 1e6), 'MB')
