"""The hunter's throw: captured motion, retimed to slow motion, with a low hunter's stride instead of the pitcher's kick, a real grip and a clean release."""
import bpy, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion

RELEASE = 14.55            # captured moment (24ths of a second) when the stone leaves the hand
FIRST, LAST = 1., 30.


def slow(c):               # how many film frames one captured frame lasts
    return np.interp(c, (1, 4, 9, 12, 14.5, 17, 21, 30), (3.4, 2.7, 2.2, 2.5, 2.9, 2.4, 1.9, 1.6))


_c = np.linspace(FIRST, LAST, 4001); _t = 1 + np.concatenate([[0], np.cumsum((slow(_c[1:]) + slow(_c[:-1])) / 2 * np.diff(_c))])
to_film = lambda c: float(np.interp(c, _c, _t)); to_capture = lambda t: float(np.interp(t, _t, _c))
END = int(_t[-1])


def fcurves(act):
    return act.fcurves


def retime(rig):
    for fc in rig.animation_data.action.fcurves:
        n = len(fc.keyframe_points); co = np.zeros(2 * n); fc.keyframe_points.foreach_get('co', co); co = co.reshape(-1, 2)
        co[:, 0] = [to_film(min(max(c, FIRST), LAST)) + (c - LAST if c > LAST else 0) for c in co[:, 0]]
        fc.keyframe_points.foreach_set('co', co.ravel())
        for k in fc.keyframe_points:
            k.interpolation = 'BEZIER'; k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
        fc.update()


_turned = {}


def key(o, path, val, t, idx=-1):
    if path == 'rotation_quaternion':                                                    # q and -q are the same turn, but halfway between them is not: stay on the side of the last key
        val = Quaternion(val); k = (o.id_data.name, getattr(o, 'name', '')); last = _turned.get(k)
        if last and last.dot(val) < 0: val.negate()
        _turned[k] = val.copy()
    setattr(o, path, val); o.keyframe_insert(path, index=idx, frame=t)


def stride(rig):
    """Left foot: stands, then steps low and long to where the captured plant is."""
    sc = bpy.context.scene; pb = rig.pose.bones; t1 = to_film(12.6); sc.frame_set(int(t1), subframe=t1 % 1)
    plant = (rig.matrix_world @ pb['foot_l'].head).copy(); fq = (rig.matrix_world @ pb['foot_l'].matrix).to_quaternion()
    tgt = bpy.data.objects.new('stepL', None); pol = bpy.data.objects.new('kneeL', None)
    for o in (tgt, pol):
        sc.collection.objects.link(o); o.empty_display_size = .05; o.hide_render = True
    a, b = Vector((.27, -.17, .078)), plant
    c0, c1 = 4.6, 12.6
    for c in np.arange(1, 13.01, .5):
        u = min(1, max(0, (c - c0) / (c1 - c0))); e = u * u * (3 - 2 * u); p = a.lerp(b, e); p.z += .15 * math.sin(math.pi * u) ** 1.2 * (1 - .25 * u)
        key(tgt, 'location', p, to_film(c))
    for c, p in ((1, (-.35, -1.0, .75)), (8, (-.10, -1.6, .75)), (13, (.05, -2., .7))):
        key(pol, 'location', p, to_film(c))
    ik = pb['calf_l'].constraints.new('IK'); ik.target = tgt; ik.pole_target = pol; ik.chain_count = 2; ik.use_stretch = False
    best = min((abs(_knee_err(rig, ik, sc, a_, pol)), a_) for a_ in np.radians(np.arange(-180, 180, 15))); ik.pole_angle = best[1]; print('POLE', math.degrees(best[1]), best[0])
    for c, v in ((1, 1.), (11.2, 1.), (13, 0.)):
        ik.influence = v; ik.keyframe_insert('influence', frame=to_film(c))
    # foot: flat while standing, toes up in the step, back to the captured angle at the plant
    foot = bpy.data.objects.new('footL', None); sc.collection.objects.link(foot); foot.hide_render = True; foot.rotation_mode = 'QUATERNION'
    flat = fq.copy()
    for c, q in ((1, Quaternion((0, 0, 1), .75) @ flat), (4.6, Quaternion((0, 0, 1), .75) @ flat), (6, Quaternion((0, 0, 1), .6) @ Quaternion((1, 0, 0), .35) @ flat), (10, Quaternion((0, 0, 1), .12) @ Quaternion((1, 0, 0), -.30) @ flat), (12.6, flat), (13, flat)):
        key(foot, 'rotation_quaternion', q, to_film(c))
    cr = pb['foot_l'].constraints.new('COPY_ROTATION'); cr.target = foot
    for c, v in ((1, 1.), (11.6, 1.), (13.2, 0.)):
        cr.influence = v; cr.keyframe_insert('influence', frame=to_film(c))


def _knee_err(rig, ik, sc, ang, pol):
    ik.pole_angle = ang; sc.frame_set(int(to_film(8))); pb = rig.pose.bones; W = rig.matrix_world
    h, k, f = (W @ pb[n].head for n in ('thigh_l', 'calf_l', 'foot_l')); m = (h + f) / 2; d = (k - m).normalized(); want = (pol.matrix_world.translation - m).normalized()
    return 1 - d.dot(want)


FINGERS = ('index', 'middle', 'ring', 'pinky')


def hand_frame(rig, s='r'):
    """Resting hand: which way the fingers point and which way the palm faces."""
    b = rig.data.bones; H = b[f'hand_{s}'].head_local; f = (b[f'middle_01_{s}'].head_local - H).normalized()
    across = (b[f'index_01_{s}'].head_local - b[f'pinky_01_{s}'].head_local); across = (across - f * across.dot(f)).normalized(); n = f.cross(across).normalized()
    if (b[f'thumb_03_{s}'].head_local - b[f'index_01_{s}'].head_local).dot(n) < 0:
        n = -n
    return H, f, across, n


def curl(rig, s, amount, t):
    """amount: 0 open .. 1 wrapped round the stone."""
    b, pb = rig.data.bones, rig.pose.bones; H, f, ac, n = hand_frame(rig, s)
    G = dict(index=(26, 46, 26), middle=(30, 48, 28), ring=(42, 56, 34), pinky=(48, 58, 36)); O = dict(index=(6, 9, 6), middle=(9, 11, 7), ring=(13, 14, 9), pinky=(15, 16, 10))
    for nm in FINGERS:
        for k in range(3):
            name = f'{nm}_0{k + 1}_{s}'; d = (b[name].tail_local - b[name].head_local).normalized(); ax = d.cross(n).normalized()
            q = Quaternion(b[name].matrix_local.to_quaternion().inverted() @ ax, math.radians(O[nm][k] + (G[nm][k] - O[nm][k]) * amount)); pb[name].rotation_mode = 'QUATERNION'; key(pb[name], 'rotation_quaternion', q, t)
    for k, (g, o) in enumerate(((24, 0), (16, 4), (26, 6))):                           # thumb closes towards the fingertips
        name = f'thumb_0{k + 1}_{s}'; d = (b[name].tail_local - b[name].head_local).normalized(); aim = (n * .85 - ac * .55 + f * .15); ax = d.cross(aim).normalized()
        q = Quaternion(b[name].matrix_local.to_quaternion().inverted() @ ax, math.radians(o + (g - o) * amount)); pb[name].rotation_mode = 'QUATERNION'; key(pb[name], 'rotation_quaternion', q, t)


STONE_AT = (.099, .004, .0385)      # along the fingers, across, out of the palm


def in_hand(rig):
    """Stone's place, fixed to the hand bone."""
    H, f, ac, n = hand_frame(rig); p = H + f * STONE_AT[0] + ac * STONE_AT[1] + n * STONE_AT[2]
    R = Matrix((ac, f, n)).transposed().to_4x4(); return rig.data.bones['hand_r'].matrix_local.inverted() @ (Matrix.Translation(p) @ R)


def fly(rig, stone, speed=17., rise=15., spin=(9., 3., 2.)):
    sc = bpy.context.scene; L = in_hand(rig); tr = to_film(RELEASE); hand = lambda: rig.matrix_world @ rig.pose.bones['hand_r'].matrix @ L
    stone.rotation_mode = 'QUATERNION'; at = lambda t: (sc.frame_set(int(t), subframe=t % 1), hand().copy())[1]
    p1, p0 = at(tr), at(tr - .5); hv = (p1.translation - p0.translation) / (to_capture(tr) - to_capture(tr - .5)) * 24
    d = Vector((hv.x, hv.y, 0)).normalized(); v = (d * math.cos(math.radians(rise)) + Vector((0, 0, math.sin(math.radians(rise))))) * speed; print('RELEASE film frame', round(tr, 2), 'hand m/s', round(hv.length, 1), 'heading', round(math.degrees(math.atan2(d.x, -d.y)), 1))
    prev = None
    for i in range(0, int((END - 1) * 2) + 1):
        t = 1 + i / 2
        if t <= tr:
            M = at(t); p, q = M.translation, M.to_quaternion()
        else:
            s = (to_capture(t) - to_capture(tr)) / 24; e = min(1, s / .05); p = p1.translation + (hv * (1 - e / 2) + v * (e / 2)) * min(s, .05) + v * max(0, s - .05) + Vector((0, 0, -4.9 * s * s)); q = Quaternion(Vector(spin).normalized(), s * 14) @ p1.to_quaternion()
        if prev and prev.dot(q) < 0: q = -q
        prev = q.copy(); key(stone, 'location', p, t); key(stone, 'rotation_quaternion', q, t)
    for fc in stone.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    return p1.translation, v


def lead_in(rig, rest=-55, there=-22):
    """Before the shot starts he eases from the neutral pose into the first one, so that the cloth can settle."""
    for fc in rig.animation_data.action.fcurves:
        v = fc.evaluate(1)
        if '"].influence' in fc.data_path: z = 0.
        elif 'quaternion' in fc.data_path: z = 1. if fc.array_index == 0 else 0.
        elif 'location' in fc.data_path: z = 0.
        else: continue
        fc.keyframe_points.insert(rest, z); fc.keyframe_points.insert(there, v)


def apply(rig, stone=None):
    rig.data.pose_position = 'POSE'; retime(rig); stride(rig); tr = to_film(RELEASE)
    for t, a in ((1, 1.), (tr - 1.2, 1.), (tr + .6, .45), (tr + 4.5, 0.), (tr + 16, .25)):
        curl(rig, 'r', a, t)
    for t, a in ((1, .10), (to_film(8), .22), (to_film(14), .55), (END, .35)):
        curl(rig, 'l', a, t)
    lead_in(rig); sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, END
    return fly(rig, stone) if stone else None


def look_at(rig, aim, frames, dart=.0):
    """Turns both eyes towards a point far away, within what eyes can do."""
    sc = bpy.context.scene; b = rig.data.bones['head'].matrix_local.to_3x3(); eyes = [bpy.data.objects[n] for n in ('Eye.L', 'Cornea.L', 'Eye.R', 'Cornea.R')]; rng = np.random.default_rng(2)
    base = {e.name: e.matrix_basis.copy() for e in eyes}
    for t in frames:
        sc.frame_set(int(t)); W = (rig.matrix_world @ rig.pose.bones['head'].matrix).to_3x3() @ b.inverted(); d = (W.inverted() @ Vector(aim(t) if callable(aim) else aim)).normalized()
        yaw, el = math.atan2(d.x, -d.y), math.asin(max(-1, min(1, d.z))); yaw, el = max(-.55, min(.55, yaw)), max(-.35, min(.26, el))
        R = Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(-el, 3, 'X')
        for e in eyes:
            m = base[e.name]; off = b.inverted() @ R @ b; q = (off @ m.to_3x3()).to_quaternion(); e.rotation_mode = 'QUATERNION'; key(e, 'rotation_quaternion', q, t)


def hair_sway(rig, f0, f1, clock=to_capture, k=1.7, damp=.32, limit=.085):
    """A damped spring on the head's movement: hair arrives late and overshoots."""
    sc = bpy.context.scene; T = np.arange(f0, f1 + 1); p = []
    for t in T: sc.frame_set(int(t)); p.append(rig.matrix_world @ rig.pose.bones['head'].tail)
    p = np.array(p); s = np.array([clock(t) for t in T]) / 24; fine = np.arange(s[0], s[-1], .002); q = np.stack([np.interp(fine, s, p[:, i]) for i in range(3)], 1); ker = np.hanning(41); ker /= ker.sum()
    q = np.stack([np.convolve(np.pad(q[:, i], 20, 'edge'), ker, 'valid') for i in range(3)], 1); a = np.gradient(np.gradient(q, .002, axis=0), .002, axis=0); x = np.zeros(3); v = np.zeros(3); w = 2 * math.pi * k; out = []
    for i in range(len(fine)):
        v = v + (-w * w * x - 2 * damp * w * v - a[i]) * .002; x = x + v * .002; out.append(x.copy())
    out = np.array(out); out = out / (1 + np.linalg.norm(out, axis=1) / limit)[:, None]; n = bpy.data.node_groups['StickToSkin'].nodes['Sway']
    for t, si in zip(T, s):
        for i in range(3): n.inputs[i].default_value = float(np.interp(si, fine, out[:, i])); n.inputs[i].keyframe_insert('default_value', frame=int(t))
    print('SWAY up to', round(float(np.linalg.norm(out, axis=1).max()), 3))


def express(h, keys):
    """keys: shape name -> [(frame, amount), ...]"""
    kb = h.data.shape_keys.key_blocks
    for nm, ks in keys.items():
        for t, v in ks: kb[nm].value = v; kb[nm].keyframe_insert('value', frame=t)
