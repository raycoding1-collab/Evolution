"""One gesture, filmed twice, three hundred thousand years apart: a right hand comes down, closes round a pale stone and lifts it into the light."""
import bpy, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
import throw_motion as tm
from throw_motion import key

S5 = lambda a, b, x: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(min(1, max(0, (x - a) / (b - a))))


def track(ks, t):
    """Smooth path through (frame, value...) keys."""
    if t <= ks[0][0]: return np.array(ks[0][1:], float)
    for a, b in zip(ks, ks[1:]):
        if t <= b[0]: return np.array(a[1:], float) + (np.array(b[1:], float) - np.array(a[1:], float)) * S5(a[0], b[0], t)
    return np.array(ks[-1][1:], float)


def aim_bone(pb, d, roll=None, share=1.):
    """Turns a bone so that it points along d (armature space); roll: a rest-to-pose rotation whose twist it should partly follow."""
    b = pb.bone; par = pb.parent; M = par.matrix @ par.bone.matrix_local.inverted() @ b.matrix_local; q = M.to_quaternion(); y = q @ Vector((0, 1, 0)); q = y.rotation_difference(d) @ q
    if roll is not None:
        w = roll @ b.matrix_local.to_quaternion(); x = q.inverted() @ (w @ Vector((1, 0, 0))); q = q @ Quaternion((0, 1, 0), -math.atan2(x.z, x.x) * share)
    pb.rotation_mode = 'QUATERNION'; R = q.to_matrix().to_4x4(); R.translation = M.translation; pb.matrix = R; bpy.context.view_layer.update()


def act(rig, st, at, yaw, last, path, tilt, grip, take, rest_q, bend=(24, 18, 12), pole=(-.75, .35, .30), back=.27, up=.40, side=-.02, hinge=None):
    """path: (frame, x, y, z) of the hand, measured from its place round the stone; tilt: (frame, pitch, roll) in degrees; grip: (frame, amount); take: the frame in which the stone starts to belong to the hand.
    Everything in the body's own directions: he faces -Y, thumb of the lowered hand towards +X. yaw turns body and all about the stone."""
    sc = bpy.context.scene; pb = rig.pose.bones; rig.animation_data_clear(); rig.data.pose_position = 'POSE'; H, f0, a0, n0 = tm.hand_frame(rig); R0 = Matrix((a0, f0, n0)).transposed(); hand_rest = rig.data.bones['hand_r'].matrix_local; sgn = 1 if f0.cross(n0).dot(a0) > 0 else -1; Yw = Matrix.Rotation(yaw, 4, 'Z'); at = Vector(at)
    for b in pb: b.matrix_basis.identity(); b.rotation_mode = 'QUATERNION'
    def turn(bone, e): m = rig.data.bones[bone].matrix_local.to_quaternion(); pb[bone].rotation_quaternion = m.inverted() @ Euler([math.radians(v) for v in e], 'XYZ').to_quaternion() @ m
    def frame(t):
        p, r = np.radians(track(tilt, t)); f = Vector((.10, -math.cos(p), -math.sin(p))).normalized(); n = Vector((0, 0, -1)); n = (n - f * n.dot(f)).normalized(); n = Quaternion(f, r) @ n; a = f.cross(n) * sgn; return Matrix((a, f, n)).transposed(), f, a, n
    grab = lambda R, W: W + R @ Vector((tm.STONE_AT[1], tm.STONE_AT[0], tm.STONE_AT[2]))
    for bn, e in zip(('spine_01', 'spine_02', 'spine_03'), bend): turn(bn, (e, 0, 0))
    turn('neck_01', (10, 0, 0)); turn('clavicle_r', (0, 6, -10)); bpy.context.view_layer.update(); sh = pb['upperarm_r'].head.copy(); R, f, a, n = frame(take); wr = -(R @ Vector((tm.STONE_AT[1], tm.STONE_AT[0], tm.STONE_AT[2])))          # wrist, seen from the stone
    off = wr + Vector((side, back, up)) - sh; rig.rotation_mode = 'XYZ'; rig.rotation_euler = (0, 0, yaw); rig.location = at + Yw @ off; bpy.context.view_layer.update(); L1 = (pb['lowerarm_r'].head - pb['upperarm_r'].head).length; L2 = (pb['hand_r'].head - pb['lowerarm_r'].head).length; hold = None; prev = {}; W = rig.matrix_world.copy(); places = []; print('ARM', round(L1, 3), round(L2, 3), 'reach', round(Vector((side, back, up)).length, 3))
    st.rotation_mode = 'QUATERNION'; qs = None
    for t in range(-1, last + 2):
        br = math.sin(t / 24 * 6.283 / 3.6)
        for bn, e in zip(('spine_01', 'spine_02', 'spine_03'), bend): turn(bn, (e - .5 * br, 0, .4 * math.sin(t * .05)))
        bpy.context.view_layer.update(); R, f, a, n = frame(t); wt = wr + Vector(track(path, t)) - off + Vector([.0012 * math.sin(t * w + k) for k, w in enumerate((.23, .31, .19))]); wt = wt - (R @ Vector((tm.STONE_AT[1], tm.STONE_AT[0], tm.STONE_AT[2])) + wr); S = pb['upperarm_r'].head.copy(); d = wt - S; D = min(d.length, (L1 + L2) * .995); d.normalize(); c = (L1 * L1 + D * D - L2 * L2) / (2 * L1 * D); po = Vector(pole); po = (po - d * po.dot(d)).normalized(); el = S + d * L1 * c + po * L1 * math.sqrt(max(0, 1 - c * c)); roll = (R @ R0.transposed()).to_quaternion()
        aim_bone(pb['upperarm_r'], (el - S).normalized()); aim_bone(pb['lowerarm_r'], (S + d * D - el).normalized(), roll, .62); M = (roll @ hand_rest.to_quaternion()).to_matrix().to_4x4(); M.translation = pb['lowerarm_r'].tail; pb['hand_r'].matrix = M; bpy.context.view_layer.update()
        for bn in ('spine_01', 'spine_02', 'spine_03', 'neck_01', 'clavicle_r', 'upperarm_r', 'lowerarm_r', 'hand_r'):
            q = pb[bn].rotation_quaternion.copy()
            if bn in prev and prev[bn].dot(q) < 0: q.negate(); pb[bn].rotation_quaternion = q
            prev[bn] = q; pb[bn].keyframe_insert('rotation_quaternion', frame=t)
        HM = W @ pb['hand_r'].matrix
        if t <= take: m = Matrix.Translation(at) @ (Yw.to_quaternion() @ rest_q).to_matrix().to_4x4(); hold = HM.inverted() @ m
        else: m = HM @ hold
        q = m.to_quaternion()
        if qs and qs.dot(q) < 0: q.negate()
        qs = q.copy(); key(st, 'location', m.translation, t); key(st, 'rotation_quaternion', q, t); places.append(m.translation.copy())
    for t, v in grip: tm.curl(rig, 'r', v, t)
    for t in (0,): tm.curl(rig, 'l', .3, t)
    return places


# one framing for both
def film(cam, at, yaw, places, last, seed=1):
    import look
    Yw = Matrix.Rotation(yaw, 3, 'Z'); f = None
    for t in range(0, last + 2):
        u = S5(1, last, t); p = places[t + 1]; f = p.copy() if f is None else f.lerp(p, .20); pos = Vector(at) + Yw @ Vector((.47 - .06 * u, -.20 + .05 * u, .075 + .035 * u)) + look.hand_held(t, .0011, seed); aim = Vector(at).lerp(f, .93) + Yw @ Vector((0, .020, .022 - .006 * u)); look.aim(cam, pos, (aim - pos).normalized(), t, .5 * math.sin(t * .05)); cam.data.dof.focus_distance = (p - pos).length - .022; cam.data.dof.keyframe_insert('focus_distance', frame=t)
