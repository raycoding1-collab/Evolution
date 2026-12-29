"""Builds the film's people on MPFB's CC0 body and puts captured motion on them."""
import bpy, os
from mathutils import Matrix, Quaternion, Vector
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService

# Face and body of the hunter: heavy brow, broad once-broken nose, strong jaw, lean and weathered.
CAVEMAN_MACRO = dict(gender=1.0, age=0.64, muscle=0.97, weight=0.52, proportions=0.62, height=0.50,
                     cupsize=0.5, firmness=0.5, race=dict(asian=0.22, caucasian=0.38, african=0.40))
CAVEMAN_DETAIL = {
    'eyebrows-trans-forward': 0.85, 'eyebrows-trans-down': 0.45, 'eyebrows-angle-down': 0.25,
    'forehead-trans-backward': 0.55, 'forehead-scale-vert-decr': 0.25, 'forehead-temple-decr': 0.35,
    'nose-width1-incr': 0.45, 'nose-width2-incr': 0.55, 'nose-width3-incr': 0.55, 'nose-hump-incr': 0.35,
    'nose-nostrils-width-incr': 0.35, 'nose-point-width-incr': 0.40, 'nose-volume-incr': 0.2,
    'l-cheek-bones-incr': 0.55, 'r-cheek-bones-incr': 0.60, 'l-cheek-volume-decr': 0.55, 'r-cheek-volume-decr': 0.5,
    'chin-width-incr': 0.4, 'chin-bones-incr': 0.45, 'chin-prominent-decr': 0.25, 'chin-jaw-drop-incr': 0.15,
    'mouth-scale-horiz-incr': 0.35, 'mouth-lowerlip-volume-decr': 0.15, 'mouth-laugh-lines-in': 0.55,
    'mouth-philtrum-volume-incr': 0.2, 'head-rectangular': 0.35, 'head-scale-depth-incr': 0.3,
    'head-fat-decr': 0.35,
    'torso-vshape-incr': 0.55, 'torso-muscle-dorsi-incr': 0.5, 'torso-muscle-pectoral-incr': 0.45,
    'torso-scale-horiz-incr': 0.25, 'neck-scale-horiz-incr': 0.45, 'neck-scale-depth-incr': 0.35,
    'l-upperarm-muscle-incr': 0.4, 'r-upperarm-muscle-incr': 0.5, 'l-lowerarm-muscle-incr': 0.45, 'r-lowerarm-muscle-incr': 0.55,
    'l-upperleg-muscle-incr': 0.35, 'r-upperleg-muscle-incr': 0.35, 'l-lowerleg-muscle-incr': 0.35, 'r-lowerleg-muscle-incr': 0.35,
    'hip-scale-horiz-decr': 0.3, 'stomach-tone-incr': 0.6,
}


def build(name, macro, detail):
    h = HumanService.create_human(mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True,
                                  feet_on_ground=True, scale=0.1, macro_detail_dict=macro)
    h.name = name
    missing = []
    for t, w in detail.items():
        p = TargetService.target_full_path(t)
        if p:
            TargetService.load_target(h, p, weight=w, name=t)
        else:
            missing.append(t)
    if missing:
        print('MISSING TARGETS', missing)
    rig = HumanService.add_builtin_rig(h, 'game_engine')
    return h, rig


def _dir(arm, name, child):
    b = arm.data.bones
    m = arm.matrix_world
    return ((m @ b[child].head_local) - (m @ b[name].head_local)).normalized()


# bone -> the child that defines which way it points
CHAIN = {'pelvis': 'spine_01', 'spine_01': 'spine_02', 'spine_02': 'spine_03', 'spine_03': 'neck_01', 'neck_01': 'head'}
for s in 'lr':
    CHAIN |= {f'clavicle_{s}': f'upperarm_{s}', f'upperarm_{s}': f'lowerarm_{s}', f'lowerarm_{s}': f'hand_{s}',
              f'hand_{s}': f'middle_01_{s}', f'thigh_{s}': f'calf_{s}', f'calf_{s}': f'foot_{s}', f'foot_{s}': f'ball_{s}'}
ORDER = ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'head'] + [
    f'{b}_{s}' for s in 'lr' for b in ('clavicle', 'upperarm', 'lowerarm', 'hand', 'thigh', 'calf', 'foot', 'ball')]


def import_motion(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == 'ARMATURE')
    for o in new:
        o.hide_render = True          # stay evaluated: a hidden armature does not animate
    return arm


def retarget(src, dst, f0, f1, start=1.0, src_fps=60.0, fps=24.0, warp=None):
    """Copy world-space rotation change of every bone; hips path scaled by leg length.
    warp(t) maps film seconds to capture seconds, for retiming."""
    sc = bpy.context.scene
    alias = {'head': 'Head'}
    sn = lambda n: alias.get(n, n)
    sb, db = src.data.bones, dst.data.bones
    order = [n for n in ORDER if n in db and sn(n) in sb]
    align = {}
    for n in order:
        c = CHAIN.get(n)
        q = Quaternion()
        if c and c in db and sn(c) in sb:
            q = _dir(dst, n, c).rotation_difference(_dir(src, sn(n), sn(c)))
        align[n] = q
    srest = {n: (src.matrix_world @ sb[sn(n)].matrix_local).to_quaternion() for n in order}
    drest = {n: (dst.matrix_world @ db[n].matrix_local).to_quaternion() for n in order}
    leg = lambda a, f: ((a.matrix_world @ a.data.bones[f('thigh_l')].head_local) - (a.matrix_world @ a.data.bones[f('foot_l')].head_local)).length
    k = leg(dst, lambda n: n) / leg(src, sn)
    dw = dst.matrix_world.to_quaternion().inverted()
    p0 = src.matrix_world @ sb['pelvis'].head_local
    d0 = dst.matrix_world @ db['pelvis'].head_local
    for b in dst.pose.bones:
        b.rotation_mode = 'QUATERNION'
    prev = {}
    n_keys = int(round((f1 - f0)))
    for i in range(n_keys + 1):
        sf = f0 + i if warp is None else f0 + warp(i / src_fps) * src_fps
        sf *= fps / src_fps            # the importer lays captured seconds out at the scene's frame rate
        fi = int(sf // 1)
        sc.frame_set(fi, subframe=sf - fi)
        t = start + i * fps / src_fps
        want = {}
        for n in order:
            sq = (src.matrix_world @ src.pose.bones[sn(n)].matrix).to_quaternion()
            want[n] = (sq @ srest[n].inverted()) @ align[n] @ drest[n]
        pel = src.matrix_world @ src.pose.bones['pelvis'].head
        for n in order:
            pb = dst.pose.bones[n]
            par = pb.parent
            while par and par.name not in want:
                par = par.parent
            # parent's world rotation, carried to this bone's rest frame
            if par:
                base = want[par.name] @ drest[par.name].inverted() @ drest[n]
            else:
                base = drest[n]
            q = base.inverted() @ want[n]
            if n in prev and prev[n].dot(q) < 0:
                q.negate()
            prev[n] = q.copy()
            pb.rotation_quaternion = q
            pb.keyframe_insert('rotation_quaternion', frame=t)
        pb = dst.pose.bones['pelvis']
        off = Vector(((pel.x - p0.x) * k, (pel.y - p0.y) * k, d0.z * 0 + (pel.z - p0.z) * k))
        pb.location = drest['pelvis'].inverted() @ off
        pb.keyframe_insert('location', frame=t)
    for o in [src] + list(src.children_recursive):
        bpy.data.objects.remove(o)
    return start, start + n_keys * fps / src_fps
