"""The astronaut's own throw: a different captured throw, made slow, stiff and heavy, with feet that stay where they stand."""
import bpy, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
import throw_motion as tm
from throw_motion import key, curl, in_hand

C0, C1 = 1., 28.6                     # captured 24ths of a second that are used
SOLE = .034


def slow(c): return np.interp(c, (1, 6, 10, 14, 17, 20, 28), (4.4, 4.0, 3.5, 3.4, 3.6, 3.3, 3.0))


_c = np.linspace(C0, C1, 4001); _t = 1 + np.concatenate([[0], np.cumsum((slow(_c[1:]) + slow(_c[:-1])) / 2 * np.diff(_c))])
to_film = lambda c: float(np.interp(c, _c, _t)); to_capture = lambda t: float(np.interp(t, _t, _c)); END = int(_t[-1])

STIFF = {'clavicle': .75, 'upperarm': .90, 'lowerarm': .84, 'hand': .45, 'thigh': .80, 'calf': .72, 'foot': .4, 'ball': .2, 'spine': .55, 'neck': .5, 'head': .6, 'pelvis': .80}


def bake(rig, sigma=3.2):
    """Read the captured pose per film frame, take range out of the joints, and give every movement mass."""
    act = rig.animation_data.action; T = np.arange(-20, END + 25); data = {}
    for fc in act.fcurves: data[(fc.data_path, fc.array_index)] = np.array([fc.evaluate(min(max(to_capture(t), C0), C1)) for t in T])
    paths = sorted({p for p, _ in data}); k = np.exp(-.5 * (np.arange(-14, 15) / sigma) ** 2); k /= k.sum(); lp = lambda x: np.convolve(np.pad(x, 14, 'edge'), k, 'valid'); out = {}; k2 = np.exp(-.5 * (np.arange(-14, 15) / 1.7) ** 2); k2 /= k2.sum(); lp_r = lambda x: np.convolve(np.pad(x, 14, 'edge'), k2, 'valid'); lp_right = True
    for p in paths:
        n = 4 if 'quaternion' in p else 3; Q = np.stack([data[(p, i)] for i in range(n)], 1)
        if n == 4:
            for i in range(1, len(Q)):
                if Q[i] @ Q[i - 1] < 0: Q[i] *= -1
            bone = p.split('"')[1]; s = next((v for b, v in STIFF.items() if bone.startswith(b)), .5); s = {'upperarm_r': 1., 'lowerarm_r': .95, 'clavicle_r': 1.}.get(bone, s); Q = Q * np.sign(Q[:, :1].sum()) if bone != 'pelvis' else Q
            if bone != 'pelvis':
                a = np.arccos(np.clip(Q[:, 0] / np.linalg.norm(Q, axis=1), -1, 1)) * s; a = np.minimum(a, math.radians(9)) if bone.startswith('hand') else a; v = Q[:, 1:] / np.maximum(np.linalg.norm(Q[:, 1:], axis=1), 1e-9)[:, None]; Q = np.c_[np.cos(a), v * np.sin(a)[:, None]]
            right = bone in ('clavicle_r', 'upperarm_r', 'lowerarm_r', 'hand_r'); Q = Q if right and not lp_right else np.stack([(lp_r if right else lp)(Q[:, i]) for i in range(4)], 1); Q /= np.linalg.norm(Q, axis=1)[:, None]
        else: Q = np.stack([lp(Q[:, i]) for i in range(3)], 1)
        out[p] = Q
    rig.animation_data_clear()
    for p, Q in out.items():
        b, prop = rig.pose.bones[p.split('"')[1]], p.split('.')[-1]
        for t, q in zip(T, Q):
            if -20 <= t <= END + 20: setattr(b, prop, q); b.keyframe_insert(prop, frame=int(t))


def feet(rig):
    """Both boots are locked to the ground; only the left one makes a short step."""
    sc = bpy.context.scene; W = rig.matrix_world; pb = rig.pose.bones; T = list(range(1, END + 1, 3)); P = {s: [] for s in 'lr'}; pel = []
    for t in T:
        sc.frame_set(t); pel.append(W @ pb['pelvis'].head)
        for s in 'lr': P[s].append(W @ pb[f'foot_{s}'].head)
    rel = min(range(len(T)), key=lambda i: abs(T[i] - to_film(17.))); R = Vector(P['r'][2]); L0 = R + (Vector(P['l'][rel]) - R) * .40; L1 = R + (Vector(P['l'][rel]) - R) * .80; h = rig.data.bones['foot_l'].head_local.z; print('FEET R', R, 'L', L0, L1)
    fwd = Vector((L1.x - R.x, L1.y - R.y, 0)).normalized(); a0, a1 = to_film(6.5), to_film(14.5)
    leg = (rig.data.bones['thigh_l'].head_local - rig.data.bones['foot_l'].head_local).length
    for s in 'lr':
        tgt = bpy.data.objects.new(f'step.{s}', None); pol = bpy.data.objects.new(f'knee.{s}', None); fr = bpy.data.objects.new(f'boot.{s}', None)
        for o in (tgt, pol, fr): sc.collection.objects.link(o); o.hide_render = True
        fr.rotation_mode = 'QUATERNION'; rest = (W @ rig.data.bones[f'foot_{s}'].matrix_local).to_quaternion(); yaw = math.atan2(fwd.x, -fwd.y)
        for t in range(1, END + 1):
            if s == 'l':
                u = min(1, max(0, (t - a0) / (a1 - a0))); e = u * u * (3 - 2 * u); p = L0.lerp(L1, e); p.z = h + .085 * math.sin(math.pi * u) ** 1.3; tilt = -.16 * math.sin(math.pi * min(1, u * 1.1)) if 0 < u < 1 else 0; y = yaw * (.35 + .65 * e) + .25 * (1 - e)
            else:
                v = min(1, max(0, (t - to_film(13)) / (to_film(19) - to_film(13)))); v = v * v * (3 - 2 * v); w = min(1, max(0, (t - to_film(19)) / (to_film(27) - to_film(19)))); w = w * w * (3 - 2 * w); p = R + fwd * (.03 * v + .30 * w); p.z = h + .085 * v - .055 * w; tilt = .62 * v - .35 * w; y = yaw - .75 + .55 * v
            key(tgt, 'location', p, t); key(fr, 'rotation_quaternion', Quaternion((0, 0, 1), y) @ Quaternion((1, 0, 0), tilt) @ rest, t); q = sc.frame_set(t); hip = W @ pb[f'thigh_{s}'].head; f = Vector((math.sin(y), -math.cos(y), 0)); key(pol, 'location', (hip + p) / 2 + f * 1.3, t)
        ik = pb[f'calf_{s}'].constraints.new('IK'); ik.target = tgt; ik.pole_target = pol; ik.chain_count = 2; ik.use_stretch = False; best = []
        for a in np.radians(np.arange(-180, 180, 15)):
            ik.pole_angle = a; sc.frame_set(int(to_film(12))); hp, kn, an = (W @ pb[n].head for n in (f'thigh_{s}', f'calf_{s}', f'foot_{s}')); d = (kn - (hp + an) / 2); best.append((-(d.normalized().dot((pol.matrix_world.translation - (hp + an) / 2).normalized())), a))
        ik.pole_angle = min(best)[1]; c = pb[f'foot_{s}'].constraints.new('COPY_ROTATION'); c.target = fr
    pose_height(rig, leg)


def pose_height(rig, leg):
    """Weight shift: hips travel from over the back boot to over the front one, as high as the legs allow, with a little give in the knees."""
    sc = bpy.context.scene; W = rig.matrix_world; pb = rig.pose.bones; b = pb['pelvis']; inv = rig.data.bones['pelvis'].matrix_local.to_quaternion().inverted(); rest = W @ rig.data.bones['pelvis'].head_local; g = lambda s, t: Vector(tr[(s, t)]); tr = {}; F = range(1, END + 1)
    for t in F:
        sc.frame_set(t)
        for s in 'lr': tr[(s, t)] = bpy.data.objects[f'step.{s}'].matrix_world.translation[:]
    w = np.array([np.interp(to_capture(t), (1, 5, 9, 14, 17.5, 21, 28), (.42, .30, .26, .55, .74, .84, .80)) for t in F]); k = np.hanning(17); k /= k.sum(); w = np.convolve(np.pad(w, 8, 'edge'), k, 'valid'); give = np.array([np.interp(to_capture(t), (1, 6, 10, 14, 18, 23, 28), (.03, .055, .05, .045, .065, .05, .03)) for t in F]); give = np.convolve(np.pad(give, 8, 'edge'), k, 'valid'); XY, Z = [], []
    for i, t in enumerate(F):
        p = g('r', t).lerp(g('l', t), float(w[i])); p.x += .02; b.location = (0, 0, 0); XY.append(p); b.location = inv @ (Vector((p.x, p.y, rest.z)) - rest); b.keyframe_insert('location', frame=t)
    for t in F:
        sc.frame_set(t); z = 9
        for s in 'lr':
            hip = W @ pb[f'thigh_{s}'].head; a = g(s, t); q = math.hypot(hip.x - a.x, hip.y - a.y); z = min(z, a.z + math.sqrt(max(.01, (leg * .993) ** 2 - q * q)) - hip.z)
        Z.append(z)
    Z = np.array([min(Z[max(0, i - 6):i + 7]) for i in range(len(Z))]); Z = np.convolve(np.pad(Z, 8, 'edge'), k, 'valid') - give; print('HIPS height change', round(float(Z.min()), 3), round(float(Z.max()), 3))
    for i, t in enumerate(F): p = XY[i]; b.location = inv @ (Vector((p.x, p.y, rest.z + float(Z[i]))) - rest); b.keyframe_insert('location', frame=t)


def aim_high(rig, deg=13.):
    """He throws up and away: lean the whole upper body back before the release."""
    b = rig.pose.bones['spine_01']; m = rig.data.bones['spine_01'].matrix_local.to_quaternion(); sc = bpy.context.scene; q0 = {}
    for t in range(1, END + 1): sc.frame_set(t); q0[t] = b.rotation_quaternion.copy()
    for t, q in q0.items():
        c = to_capture(t); a = np.interp(c, (1, 8, 15, 18, 22, 28), (0, deg, deg, deg * .55, deg * .35, deg * .2)); r = m.inverted() @ Quaternion((1, 0, 0), -math.radians(a)) @ m; b.rotation_quaternion = q @ r; b.keyframe_insert('rotation_quaternion', frame=t)


def lead_in(rig, rest=-45, there=-14):
    for fc in rig.animation_data.action.fcurves:
        for k in [k for k in fc.keyframe_points if k.co.x < 1][::-1]: fc.keyframe_points.remove(k)
        v = fc.evaluate(1); z = (1. if fc.array_index == 0 else 0.) if 'quaternion' in fc.data_path else 0.; fc.keyframe_points.insert(rest, z); fc.keyframe_points.insert(there, v)


def apply(rig):
    bake(rig); aim_high(rig); feet(rig)
    return END


def release(rig):
    """The moment the hand moves fastest forwards."""
    sc = bpy.context.scene; T = np.arange(int(to_film(10)), int(to_film(24)), .5); p = []
    for t in T: sc.frame_set(int(t), subframe=t % 1); p.append((rig.matrix_world @ rig.pose.bones['hand_r'].head)[:])
    p = np.array(p); v = np.gradient(p, .5 / 24, axis=0); s = np.linalg.norm(v, axis=1); i = int(s.argmax()); up = [q for q in range(max(0, i - 14), i + 1) if v[q, 2] > -.03 * s[q]]; j = max(up) if up else max(0, i - 3); print('HAND peak', round(float(s[i]), 2), 'm/s film time at', T[i], ' release at', T[j], 'dir', np.round(v[j] / s[j], 2)); return float(T[j]), Vector(v[j]), Vector(p[j])
