"""Running animals: one four-legged body, shaped as a wildebeest or a horse, with a gallop worked out joint by joint. Facing +Y, feet on z = 0."""
import bpy, math
import numpy as np
from mathutils import Vector
from caveman_look import Nodes, material, link, smooth
from savanna import hazed, scatter
from siege import merge
import astronaut as A

# torso: (y, centre height, half width, half height); neck and head: points with radius; legs: hip, knee, foot heights
KIND = dict(
    gnu=dict(torso=[(-.90, 1.02, .05, .07), (-.85, 1.01, .13, .16), (-.72, 1.00, .195, .235), (-.52, 1.01, .205, .235), (-.24, 1.01, .24, .275), (.08, 1.025, .26, .345), (.32, 1.075, .245, .395), (.50, 1.11, .205, .375), (.64, 1.12, .155, .30), (.76, 1.11, .09, .18)],
             neck=[((0, .50, 1.18), .25), ((0, .70, 1.19), .215), ((0, .90, 1.20), .165)], head=[((0, .86, 1.24), .125), ((0, 1.00, 1.17), .115), ((0, 1.17, 1.02), .088), ((0, 1.30, .89), .078), ((0, 1.35, .84), .05)], head_sq=(.80, 1.15),
             fore=(.46, .14, .98, .46), hind=(-.62, .135, .95, .50), r=(.105, .058, .040, .032), col=(.074, .060, .050), dark=(.016, .013, .012), thigh=1.55),
    horse=dict(torso=[(-.92, 1.20, .10, .14), (-.82, 1.18, .22, .25), (-.55, 1.17, .28, .31), (-.15, 1.14, .28, .31), (.25, 1.15, .27, .34), (.52, 1.17, .23, .36), (.70, 1.18, .17, .28), (.80, 1.18, .08, .15)],
               neck=[((0, .58, 1.30), .25), ((0, .80, 1.50), .185), ((0, .99, 1.70), .14), ((0, 1.10, 1.82), .11)], head=[((0, 1.06, 1.84), .115), ((0, 1.18, 1.77), .120), ((0, 1.36, 1.60), .085), ((0, 1.50, 1.46), .072), ((0, 1.545, 1.415), .045)], head_sq=(.74, 1.12),
               fore=(.54, .14, 1.12, .52), hind=(-.66, .15, 1.10, .58), r=(.12, .064, .043, .036), col=(.16, .075, .036), dark=(.014, .010, .009)))


def m_hide(name, col, dark):
    m, N = material(name); P = N.n('ShaderNodeTexCoord').outputs['Object']; z = N.n('ShaderNodeSeparateXYZ', Vector=P).outputs[2]; r = N.n('ShaderNodeObjectInfo').outputs['Random']; n = N.n('ShaderNodeTexNoise', Vector=P, Scale=3.5, Detail=8, Roughness=.6).outputs[0]
    st = N.n('ShaderNodeTexNoise', Vector=N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=P, i1=(1, 13, 1.)).outputs[0], Scale=1.3, Detail=5).outputs[0]; f = N.n('ShaderNodeTexNoise', Vector=N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=P, i1=(60, 60, 12.)).outputs[0], Scale=1., Detail=4).outputs[0]
    c = N.mix(N.ramp(n, .3, .7), tuple(.7 * v for v in col), tuple(1.35 * v for v in col)); c = N.mix(N.math('MULTIPLY', r, .5), c, tuple(.5 * v for v in col)); c = N.mix(N.math('MULTIPLY', N.ramp(st, .56, .72), .30 if col[0] < .13 else 0.), c, dark); c = N.mix(N.math('MAXIMUM', N.ramp(z, .75, .35), N.attr('dark').outputs['Fac']), c, dark); c = N.mix(N.ramp(z, .35, .0), c, (.12, .085, .055))
    N.n('ShaderNodeOutputMaterial', Surface=hazed(N, N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.72, Specular_IOR_Level=.22, Normal=N.n('ShaderNodeBump', Height=N.math('ADD', n, N.math('MULTIPLY', f, .25)), Strength=.45, Distance=.03)))); return m


def loft(rows, k=20):
    v = []; q = np.arange(k) / k * 2 * math.pi
    for y, z, w, h in rows: c, s = np.cos(q), np.sin(q); v.append(np.c_[w * np.sign(c) * np.abs(c) ** .9, np.full(k, y), z + h * np.sign(s) * np.abs(s) ** .9])
    n = len(rows); return np.concatenate(v), [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)] + [tuple(range(k))[::-1], tuple((n - 1) * k + j for j in range(k))]


def legs(K):
    """name: (hip pivot, knee pivot, side, is hind)"""
    return [((s * K[w][1], K[w][0], K[w][2]), (s * K[w][1], K[w][0] + (-.05 if w == 'hind' else .01), K[w][3]), w == 'hind') for w in ('hind', 'fore') for s in (-1, 1)]


def body(kind, voxel=.022):
    K = KIND[kind]; r = K['r']; parts = [(*loft(K['torso']), 0)]
    for key_, sq in (('neck', (.72, 1.12)), ('head', K['head_sq'])): parts.append((*A.tube([p for p, _ in K[key_]], [q for _, q in K[key_]], 18, True, sq), 0))
    for h, k, hind in legs(K):
        x, y, z = h; kx, ky, kz = k; b = .05 if hind else 0.; e = .72 if hind and 'thigh' in K else 1.
        u = r[0] * (1.75 if hind else 1.35)          # haunch and shoulder: rounded masses that sink into the trunk
        parts.append((*A.tube([(x * .80, y - b, z + .30 * e), (x * .84, y - b * .7, z + .27 * e), (x * .90, y - b * .3, z + .16 * e), (x * .98, y + b * .2, z), (x, y + b * .8, z - .16), (x, y + b, (z * .5 + kz * .5)), (x, ky, kz + .02), (x, ky, kz - .06)], [u * .15, u * .60, u * .95, u, u * .78, r[1] * (1.30 if not hind else K.get('thigh', 1.30)), r[1], r[2]], 16, True, (.78, 1.25), (0, 1, 0)), 0))
        parts.append((*A.tube([(x, ky, kz + .03), (x, ky + (.02 if hind else .0), kz * .55), (x, ky + .02, .13), (x, ky + .05, .06)], [r[2] * 1.15, r[3], r[3] * 1.25, r[3] * 1.2], 12), 0))
    me = merge(kind + '.raw', parts, [m_hide(kind + 'Hide', K['col'], K['dark'])]); o = link('tmp', me); a = o.modifiers.new('v', 'REMESH'); a.mode = 'VOXEL'; a.voxel_size = voxel; s = o.modifiers.new('s', 'SMOOTH'); s.factor = .5; s.iterations = 12; d = o.modifiers.new('d', 'DECIMATE'); d.ratio = .30; bpy.context.view_layer.update()
    lo = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); n = len(lo.vertices); V = np.zeros(n * 3, np.float32); lo.vertices.foreach_get('co', V); V = V.reshape(-1, 3); F = [tuple(p.vertices) for p in lo.polygons]
    dark = [smooth(K['head'][1][0][1], K['head'][-1][0][1] - .1, V[:, 1]) * .9]; ex = []; D = []
    def add(vf, d=1.): ex.append((np.asarray(vf[0], float), vf[1], 0)); D.append(np.full(len(vf[0]), d))
    for h, k, hind in legs(K): add(A.tube([(h[0], k[1] + .045, .075), (h[0], k[1] + .07, .0)], [r[3] * 1.25, r[3] * 1.75], 12))
    hd = np.array(K['head'][0][0])
    for s in (-1, 1): add(A.tube([hd + [s * .07, -.02, .07], hd + [s * .17, -.07, .13 if kind == 'horse' else .03], hd + ([s * .12, -.03, .20] if kind == 'horse' else [s * .27, -.10, .01])], [.03, .04, .004], 8, True, (1, .35)), .4)
    if kind == 'gnu':
        for s in (-1, 1): add(A.tube([hd + [s * .03, .03, .11], hd + [s * .16, .04, .10], hd + [s * .29, .02, .10], hd + [s * .33, 0, .19], hd + [s * .27, -.01, .31], hd + [s * .22, -.01, .36]], [.055, .045, .034, .028, .016, .003], 10), 1.)
        for y0, y1, z0, z1, dep, up in ((.24, .93, 1.45, 1.34, .24, 1), (.56, 1.06, .84, 1.05, .34, -1)):                       # mane and beard: ragged fringes
            rg = np.random.default_rng(3); n_ = 170; y = np.linspace(y0, y1, n_); z = np.linspace(z0, z1, n_); 
            for a_, b_ in zip(y, z): L = dep * rg.uniform(.5, 1.1); x0 = rg.normal(0, .022); p = np.array([x0, a_, b_]); add(([p + [.0, -.014, 0], p + [0, .014, 0], p + [rg.normal(0, .06), -.16 * rg.random(), up * L * .8]], [(0, 1, 2)]), 1.)
    else:
        rg = np.random.default_rng(3); q = [np.array(p) for p, _ in K['neck']]; rad = [r_ for _, r_ in K['neck']]
        for t in np.linspace(0, .98, 130): i = min(2, int(t * 3)); w = t * 3 - i; p = q[i] * (1 - w) + q[i + 1] * w + np.array([0, -.62, .72]) * (rad[i] * (1 - w) + rad[i + 1] * w) * 1.02; L = rg.uniform(.14, .27); add(([p + [0, -.015, 0], p + [0, .015, 0], p + [rg.normal(.03, .05), -L * .9, .05 + rg.normal(0, .05)]], [(0, 1, 2)]), 1.)
    t0 = np.array(K['torso'][0][:2]); rg = np.random.default_rng(5)
    if kind == 'gnu': q = np.array([0, t0[0] + .05, t0[1] + .07]); add(A.tube([q, q + [0, -.12, .01], q + [0, -.26, -.03], q + [0, -.38, -.09]], [.036, .026, .020, .010], 8), .7)      # the dock of the tail
    for _ in range(60 if kind == 'horse' else 40): L = rg.uniform(.45, .80); a_ = rg.normal(0, .10); p = np.array([rg.normal(0, .02), t0[0] + .02, t0[1] + .08]); m1 = p + [a_ * .3, -L * .45, .02]; e = p + [a_, -L * .85, -.28 * L + rg.normal(0, .06)]; add(([p + [-.008, 0, 0], p + [.008, 0, 0], m1 + [.011, 0, 0], m1 - [.011, 0, 0], e], [(0, 1, 2, 3), (3, 2, 4)]), 1.)
    me = merge(kind, [(V, F, 0)] + ex, [lo.materials[0]]); bpy.data.meshes.remove(lo); P = np.concatenate([V] + [e[0] for e in ex]); dk = np.concatenate(dark + D).astype(np.float32); me.attributes.new('dark', 'FLOAT', 'POINT').data.foreach_set('value', dk)
    H, KN, w1, w2, ph, hi = np.zeros((len(P), 3)), np.zeros((len(P), 3)), np.zeros(len(P)), np.zeros(len(P)), np.zeros(len(P)), np.zeros(len(P))
    for i, (h, k, hind) in enumerate(legs(K)):
        near = (np.sign(P[:, 0]) == np.sign(h[0])) & (np.abs(P[:, 1] - h[1]) < .30) & (P[:, 2] < h[2] + .05) & (np.abs(P[:, 0]) > .01); dy = np.abs(P[:, 1] - h[1]); a_ = smooth(h[2] + .02, h[2] - .30, P[:, 2]) * np.where(P[:, 2] > k[2] + .22, smooth(.30, .10, dy) * smooth(.03, .13, np.abs(P[:, 0])), 1.); b_ = smooth(k[2] + .05, k[2] - .05, P[:, 2]); H[near] = h; KN[near] = k; w1[near] = a_[near]; w2[near] = b_[near]; ph[near] = (0., .12, .50, .62)[i]; hi[near] = 1. if hind else 0.
    fr = smooth(K['neck'][0][0][1], K['neck'][1][0][1] + .05, P[:, 1]) * (w1 == 0); tl = smooth(t0[0] + .05, t0[0] - .5, P[:, 1])
    for nm, x in (('w1', w1), ('w2', w2), ('phase', ph), ('hind', hi), ('front', fr), ('tail', tl)): me.attributes.new(nm, 'FLOAT', 'POINT').data.foreach_set('value', x.astype(np.float32))
    for nm, x in (('hip', H), ('knee', KN)): me.attributes.new(nm, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', x.astype(np.float32).ravel())
    print('BEAST', kind, len(me.polygons)); return me


def gallop(o, phase, rate=1.9, reach=.62):
    """Joint angles from Blender's clock: hips swing, lower legs fold on the way forward, the back rocks, the neck answers."""
    g = bpy.data.node_groups.new('Gallop', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); n = g.nodes.new; L = g.links.new
    def at(nm, t='FLOAT'): x = n('GeometryNodeInputNamedAttribute'); x.data_type = t; x.inputs[0].default_value = nm; return x.outputs[0]
    def m(op, a, b=0.): x = n('ShaderNodeMath'); x.operation = op; [L(v, x.inputs[i]) if isinstance(v, bpy.types.NodeSocket) else setattr(x.inputs[i], 'default_value', float(v)) for i, v in enumerate((a, b))]; return x.outputs[0]
    def rot(p, c, a): x = n('ShaderNodeVectorRotate'); x.rotation_type = 'X_AXIS'; L(p, x.inputs['Vector']); L(c, x.inputs['Center']) if isinstance(c, bpy.types.NodeSocket) else setattr(x.inputs['Center'], 'default_value', c); L(a, x.inputs['Angle']); return x.outputs[0]
    T = m('ADD', m('MULTIPLY', n('GeometryNodeInputSceneTime').outputs['Seconds'], rate * 2 * math.pi), phase * 2 * math.pi); a = m('ADD', T, m('MULTIPLY', at('phase'), 2 * math.pi)); hind = at('hind'); P = n('GeometryNodeInputPosition').outputs[0]
    fold = m('MULTIPLY', m('POWER', m('MAXIMUM', m('COSINE', m('ADD', a, -.35)), 0.), 1.3), m('ADD', 1.45, m('MULTIPLY', hind, -.35))); p = rot(P, at('knee', 'FLOAT_VECTOR'), m('MULTIPLY', m('MULTIPLY', fold, at('w2')), -1.))
    p = rot(p, at('hip', 'FLOAT_VECTOR'), m('MULTIPLY', m('ADD', m('MULTIPLY', m('SINE', a), reach), m('MULTIPLY', m('ADD', hind, -.5), .10)), at('w1')))
    p = rot(p, (0, .62, 1.12), m('MULTIPLY', at('front'), m('MULTIPLY', m('SINE', m('ADD', T, 2.2)), .10))); p = rot(p, (0, -.85, 1.05), m('MULTIPLY', at('tail'), m('ADD', -.25, m('MULTIPLY', m('SINE', m('ADD', T, .8)), .22)))); p = rot(p, (0, -.1, 1.0), m('MULTIPLY', m('SINE', m('ADD', T, .9)), .075))
    c = n('ShaderNodeCombineXYZ'); L(m('MULTIPLY', m('ADD', m('SINE', m('ADD', T, 2.6)), .9), .055), c.inputs[2]); ad = n('ShaderNodeVectorMath'); L(p, ad.inputs[0]); L(c.outputs[0], ad.inputs[1]); sp = n('GeometryNodeSetPosition'); i, u = n('NodeGroupInput'), n('NodeGroupOutput'); L(i.outputs[0], sp.inputs[0]); L(ad.outputs[0], sp.inputs['Position']); L(sp.outputs[0], u.inputs[0]); o.modifiers.new('gallop', 'NODES').node_group = g; return o


def herd(kind, pts, heading, speed, name='Herd', phases=9, rate=1.9, size=(.88, 1.1), seed=8):
    """pts: (n, 3) places at frame 0. Everyone runs along `heading` (radians, 0 = +Y, turning left)."""
    r = np.random.default_rng(seed); me = body(kind); n = len(pts); o = scatter(name, [me] * phases, pts, np.c_[np.zeros((n, 2)), heading + r.normal(0, .07, n)], r.uniform(*size, n), r.integers(0, phases, n))
    for i, k in enumerate(sorted(bpy.data.collections[name + '.kinds'].objects, key=lambda x: x.name)): gallop(k, i / phases, rate)
    v = Vector((-math.sin(heading), math.cos(heading), 0)) * speed
    for t in (0, 240): o.location = v * (t / 24); o.keyframe_insert('location', frame=t)
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    return o


def on_ground(o, ground='Ground'):
    """Every animal keeps its feet on the land it runs over: a plumb line from each one to the ground."""
    g = o.modifiers['scatter'].node_group; n = g.nodes.new; L = g.links.new; ip = next(x for x in g.nodes if x.bl_idname == 'GeometryNodeInstanceOnPoints'); src = ip.inputs['Points'].links[0].from_socket; oi = n('GeometryNodeObjectInfo'); oi.transform_space = 'RELATIVE'; oi.inputs['Object'].default_value = bpy.data.objects[ground]
    P = n('GeometryNodeInputPosition').outputs[0]; up = n('ShaderNodeVectorMath'); L(P, up.inputs[0]); up.inputs[1].default_value = (0, 0, 60.); rc = n('GeometryNodeRaycast'); L(oi.outputs['Geometry'], rc.inputs['Target Geometry']); L(up.outputs[0], rc.inputs['Source Position']); rc.inputs['Ray Direction'].default_value = (0, 0, -1); rc.inputs['Ray Length'].default_value = 200.
    sp = n('GeometryNodeSetPosition'); L(src, sp.inputs[0]); L(rc.outputs['Hit Position'], sp.inputs['Position']); L(rc.outputs['Is Hit'], sp.inputs['Selection']); L(sp.outputs[0], ip.inputs['Points'])


def spread(n, box_, gap, keep=lambda x, y: np.ones(len(x), bool), seed=4):
    """Random places that keep a body's length apart."""
    r = np.random.default_rng(seed); P = np.zeros((0, 2))
    for _ in range(60):
        q = np.c_[r.uniform(box_[0], box_[1], n), r.uniform(box_[2], box_[3], n)]; q = q[keep(q[:, 0], q[:, 1])]
        for p in q:
            if len(P) >= n: return np.c_[P, np.zeros(len(P))]
            if not len(P) or (np.hypot((P[:, 0] - p[0]) * 1.5, P[:, 1] - p[1]) > gap).all(): P = np.vstack([P, p])
    return np.c_[P, np.zeros(len(P))]
