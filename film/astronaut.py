"""The astronaut: body, pressurised suit (cloth), hard parts and performance.   blender -b -P astronaut.py -- out.blend motion.glb"""
import bpy, bmesh, sys, os, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from caveman_look import Nodes, material, link, smooth

rng = np.random.default_rng(31)
MACRO = dict(gender=1.0, age=.5, muscle=.62, weight=.5, proportions=.6, height=.58, cupsize=.5, firmness=.5, race=dict(asian=.33, caucasian=.34, african=.33))


# ---------------------------------------------------------------- materials
def m_cloth():
    m, N = material('SuitCloth'); P = N.attr('rest').outputs['Vector']; x = N.n('ShaderNodeSeparateXYZ', Vector=P); ax = N.math('ABSOLUTE', x.outputs[0]); z = x.outputs[2]
    n1 = N.n('ShaderNodeTexNoise', Vector=P, Scale=9, Detail=7, Roughness=.6).outputs[0]; n2 = N.n('ShaderNodeTexNoise', Vector=P, Scale=70, Detail=6, Roughness=.65).outputs[0]
    def band(v, a, b, s=.0012): return N.math('MULTIPLY', N.ramp(v, a - s, a + s), N.ramp(v, b - s, b + s, 1, 0))
    arm = N.math('MULTIPLY', N.ramp(ax, .245, .25), N.ramp(z, .93, .94)); col = N.mix(n1, (.66, .655, .64), (.74, .735, .72))
    grey = N.math('MULTIPLY', arm, band(ax, .345, .425)); knee = N.math('MULTIPLY', N.math('MULTIPLY', band(z, .455, .62), N.ramp(x.outputs[1], -.035, -.055)), N.ramp(ax, .02, .03)); col = N.mix(N.math('MAXIMUM', grey, knee), col, (.20, .21, .225))
    col = N.mix(N.math('MULTIPLY', arm, band(ax, .285, .302)), col, (.42, .055, .030)); col = N.mix(N.math('MULTIPLY', arm, band(ax, .309, .315)), col, (.42, .055, .030))
    seam = N.math('MULTIPLY', arm, N.math('MAXIMUM', band(ax, .3435, .3455, .0006), band(ax, .4245, .4265, .0006))); col = N.mix(N.math('MULTIPLY', seam, .7), col, (.05, .05, .05))
    low = N.ramp(N.math('ADD', z, N.math('MULTIPLY', N.math('SUBTRACT', n1, .5), .55)), .05, .85, 1., 0.); dust = N.math('MULTIPLY', N.math('ADD', N.math('MULTIPLY', low, .95), .10), N.ramp(n2, .25, .62, .35, 1.), clamp=True)
    col = N.mix(N.math('MULTIPLY', dust, .82), col, (.155, .135, .118))
    # woven outer layer
    w = N.n('ShaderNodeVectorMath', dict(operation='SCALE'), i0=P, Scale=1.).outputs[0]; wv = lambda d: N.n('ShaderNodeTexWave', dict(bands_direction=d), Vector=w, Scale=260, Distortion=.4, Detail=1).outputs[1]
    h = N.math('ADD', N.math('MULTIPLY', N.math('ADD', wv('DIAGONAL'), wv('Z')), .25), N.math('ADD', N.math('MULTIPLY', n2, 1.1), N.math('MULTIPLY', seam, -2.)))
    p = N.n('ShaderNodeBsdfPrincipled', Base_Color=col, Roughness=.86, Normal=N.n('ShaderNodeBump', Height=h, Strength=.55, Distance=.0009)); N.set(p, 'Sheen Weight', .12); N.set(p, 'Specular IOR Level', .25); N.n('ShaderNodeOutputMaterial', Surface=p); return m


def m_hard(name, col, rough=.4, metal=0., dust=.25, scr=.35):
    m, N = material(name); P = N.n('ShaderNodeTexCoord').outputs['Object']; n = N.n('ShaderNodeTexNoise', Vector=P, Scale=14, Detail=8, Roughness=.65).outputs[0]; f = N.n('ShaderNodeTexNoise', Vector=P, Scale=160, Detail=5, Roughness=.7).outputs[0]
    c = N.mix(N.math('MULTIPLY', N.ramp(f, .5, .72), scr), col, tuple(v * .55 for v in col)); d = N.math('MULTIPLY', N.math('MULTIPLY', N.ramp(n, .40, .70), N.ramp(f, .3, .6, .5, 1)), dust); c = N.mix(d, c, (.155, .135, .118))
    e = N.n('ShaderNodeBevel', dict(samples=4), Radius=.0012)
    p = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Metallic=metal, Roughness=N.math('ADD', rough, N.math('ADD', N.math('MULTIPLY', d, .5), N.math('MULTIPLY', N.math('SUBTRACT', f, .5), .18)), clamp=True), Normal=N.n('ShaderNodeBump', Height=f, Strength=.10, Distance=.0008, Normal=e)); N.n('ShaderNodeOutputMaterial', Surface=p); return m


def m_visor():
    m, N = material('Visor'); P = N.n('ShaderNodeTexCoord').outputs['Object']; n = N.n('ShaderNodeTexNoise', Vector=P, Scale=30, Detail=8, Roughness=.7).outputs[0]; s = N.n('ShaderNodeTexNoise', Vector=P, Scale=260, Detail=3).outputs[0]
    g = N.n('ShaderNodeBsdfAnisotropic', Color=(.95, .60, .22, 1), Roughness=N.math('ADD', .018, N.math('MULTIPLY', N.ramp(n, .52, .75), .10)), Normal=N.n('ShaderNodeBump', Height=s, Strength=.012, Distance=.001))
    co = N.n('ShaderNodeBsdfGlossy', Color=(1, 1, 1, 1), Roughness=.01); a = N.n('ShaderNodeMixShader', i0=N.n('ShaderNodeFresnel', IOR=1.45), i1=g, i2=co); d = N.n('ShaderNodeBsdfDiffuse', Color=(.16, .14, .12, 1))
    N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeMixShader', i0=N.math('MULTIPLY', N.ramp(n, .55, .78), .10), i1=a, i2=d)); return m


def m_glow(name, col, e):
    m, N = material(name); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeEmission', Color=(*col, 1), Strength=e)); return m


# ---------------------------------------------------------------- shape helpers
def obj(name, v, f, mat, sm=True):
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(map(int, q)) for q in f]); m.polygons.foreach_set('use_smooth', [sm] * len(m.polygons)); m.materials.append(mat); return link(name, m)


def frame(d):
    d = np.asarray(d, float); d = d / np.linalg.norm(d); a = np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [0, 1, 0]); a /= np.linalg.norm(a); return a, np.cross(d, a), d


def tube(pts, rad, k=32, cap=True, squash=(1, 1), up=None):
    """A tapered tube through points. Returns vertices and faces."""
    pts = np.asarray(pts, float); v, f = [], []; a = None
    for i in range(len(pts)):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; d /= np.linalg.norm(d)
        a = (np.cross(d, up) if up is not None else frame(d)[0]) if a is None else a - d * (a @ d); a /= np.linalg.norm(a); b = np.cross(d, a); q = np.arange(k) / k * 2 * math.pi
        v.append(pts[i] + rad[i] * (np.cos(q)[:, None] * a * squash[0] + np.sin(q)[:, None] * b * squash[1]))
    n = len(pts); v = np.concatenate(v); f = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)]
    if cap: f += [tuple(range(k))[::-1], tuple((n - 1) * k + j for j in range(k))]
    return v, f


def lathe(prof, c, axis, k=64):
    """Ring with a given cross-section (r, h) turned round an axis."""
    a, b, d = frame(axis); q = np.arange(k) / k * 2 * math.pi; n = len(prof)
    v = np.concatenate([c + d * h + r * (np.cos(q)[:, None] * a + np.sin(q)[:, None] * b) for r, h in prof]); return v, [(i * k + j, i * k + (j + 1) % k, ((i + 1) % n) * k + (j + 1) % k, ((i + 1) % n) * k + j) for i in range(n) for j in range(k)]


def ring_profile(r, w, t):
    """A machined ring: two lips and a groove."""
    return [(r, -w), (r + t, -w), (r + t * 1.15, -w * .8), (r + t * 1.15, -w * .35), (r + t * .7, -w * .25), (r + t * .7, w * .25), (r + t * 1.15, w * .35), (r + t * 1.15, w * .8), (r + t, w), (r, w)]


def box(name, size, loc, mat, bevel=.01, rot=(0, 0, 0), seg=3):
    b = bmesh.new(); bmesh.ops.create_cube(b, size=1); [setattr(v, 'co', Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))) for v in b.verts]; bmesh.ops.bevel(b, geom=b.edges[:], offset=bevel, segments=seg, profile=.6, affect='EDGES'); m = bpy.data.meshes.new(name); b.to_mesh(m); b.free(); m.polygons.foreach_set('use_smooth', [True] * len(m.polygons)); m.materials.append(mat)
    o = link(name, m); o.location = loc; o.rotation_euler = rot; return o


def to_bone(o, rig, bone):
    bpy.context.view_layer.update(); W = o.matrix_world.copy(); o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = bone; bpy.context.view_layer.update(); o.matrix_world = W


# ---------------------------------------------------------------- the suit
def soft_shell(h, rig, J):
    """One balloon-like garment around the body, later simulated as cloth."""
    parts = []
    for s, sx in (('l', 1), ('r', -1)):
        a, e, w = J(f'upperarm_{s}'), J(f'lowerarm_{s}'), J(f'hand_{s}'); c0 = J(f'clavicle_{s}') * .55 + a * .45; ln = lambda p, q, n: [p + (q - p) * t for t in np.linspace(0, 1, n, endpoint=False)]
        pts = [c0] + ln(a, e, 7) + ln(e, w - (w - e) * .02, 7) + [w - (w - e) * .02]; r = np.interp(np.linspace(0, 1, len(pts)), (0, .08, .25, .5, .58, .8, 1), (.108, .112, .097, .083, .086, .076, .060)); parts.append(tube(pts, r))
        t, k, f = J(f'thigh_{s}'), J(f'calf_{s}'), J(f'foot_{s}'); t = t + [sx * .008, .006, 0]; pts = [t + [-sx * .02, 0, .10]] + ln(t, k, 7) + ln(k, f + [0, 0, .07], 7) + [f + [0, 0, .07]]; r = np.interp(np.linspace(0, 1, len(pts)), (0, .1, .3, .52, .62, .8, 1), (.120, .130, .122, .100, .102, .098, .088)); parts.append(tube(pts, r))
    zs = np.linspace(J('thigh_l')[2] - .03, J('neck_01')[2] - .005, 16); top = zs[-1]; pts = [np.array([0, .012 + .012 * math.sin((z - zs[0]) * 5), z]) for z in zs]; u = (zs - zs[0]) / (top - zs[0]); w = np.interp(u, (0, .2, .45, .75, .88, 1), (.190, .190, .182, .215, .185, .115)); d = np.interp(u, (0, .2, .45, .75, .88, 1), (.145, .150, .148, .168, .150, .110))
    k = 48; q = np.arange(k) / k * 2 * math.pi; sup = lambda c: np.sign(c) * np.abs(c) ** .80; v = np.concatenate([p + np.c_[w[i] * sup(np.cos(q)), d[i] * sup(np.sin(q)), np.zeros(k)] for i, p in enumerate(pts)]); n = len(pts); parts.append((v, [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)] + [tuple(range(k))[::-1], tuple((n - 1) * k + j for j in range(k))]))
    V, F, o_ = [], [], 0
    for v, f in parts: V.append(v); F += [tuple(i + o_ for i in q) for q in f]; o_ += len(v)
    o = obj('Suit', np.concatenate(V), F, m_cloth()); bpy.context.view_layer.objects.active = o; r = o.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = .0098; s = o.modifiers.new('s', 'SMOOTH'); s.factor = .6; s.iterations = 7
    e = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = e; e.name = 'Suit'
    bm = bmesh.new(); bm.from_mesh(e); cut = []                                        # open the ends: neck, wrists, ankles
    ends = [(J('neck_01') + [0, .012, -.030], np.array([0, 0, 1.]), .13)] + [(J(f'hand_{s}') - (J(f'hand_{s}') - J(f'lowerarm_{s}')) * .075, J(f'hand_{s}') - J(f'lowerarm_{s}'), .10) for s in 'lr'] + [(J(f'foot_{s}') + [0, 0, .085], np.array([0, 0, -1.]), .14) for s in 'lr']
    bm.verts.ensure_lookup_table(); P = np.array([v.co for v in bm.verts]); kill = np.zeros(len(P), bool)
    for c, d, R in ends: d = d / np.linalg.norm(d); h_ = (P - c) @ d; kill |= (h_ > 0) & (np.linalg.norm(P - c - h_[:, None] * d, axis=1) < R) & (h_ < .12)
    bmesh.ops.delete(bm, geom=[v for v, x in zip(bm.verts, kill) if x], context='VERTS'); bm.verts.ensure_lookup_table(); P = np.array([v.co for v in bm.verts]); pin = np.zeros(len(P))
    for c, d, R in ends: d = d / np.linalg.norm(d); h_ = (P - c) @ d; near = np.linalg.norm(P - c - h_[:, None] * d, axis=1) < R; pin = np.maximum(pin, np.where(near & (h_ > -.028), 1., 0))
    zc = J('spine_01')[2] + .02; pin = np.maximum(pin, np.where((np.abs(P[:, 2] - zc) < .018) & (np.abs(P[:, 0]) < .26), 1., 0)); chest = (np.abs(P[:, 0]) < .13) & (P[:, 2] > J('spine_03')[2]) & (P[:, 2] < 2); pin = np.maximum(pin, chest * .6)
    for s in 'lr':                                                                    # bearings on the upper arms
        a, e_ = J(f'upperarm_{s}'), J(f'lowerarm_{s}'); d = (e_ - a) / np.linalg.norm(e_ - a); c = a + (e_ - a) * .40; h_ = (P - c) @ d; pin = np.maximum(pin, np.where((np.abs(h_) < .012) & (np.linalg.norm(P - c - h_[:, None] * d, axis=1) < .13), 1., 0))
    bm.to_mesh(o.data); bm.free(); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); weigh(o, h, rig); g = o.vertex_groups.new(name='pin'); [g.add([i], float(max(p, .035)), 'REPLACE') for i, p in enumerate(pin)]
    o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', P.astype(np.float32).ravel()); print('SHELL', len(P), 'pinned', int((pin > .9).sum())); return o


def body_weights(h, rig):
    names = [g.name for g in h.vertex_groups]; ok = {b.name for b in rig.data.bones}; col = [n for n in names if n in ok]; ix = {names.index(n): k for k, n in enumerate(col)}; W = np.zeros((len(h.data.vertices), len(col)))
    for v in h.data.vertices:
        for g in v.groups:
            if g.group in ix: W[v.index, ix[g.group]] = g.weight
    return col, W / np.maximum(W.sum(1), 1e-9)[:, None]


def weigh(o, h, rig, soft=10, skip=()):
    """Copies the body's bone weights to a garment and softens them."""
    col, W = body_weights(h, rig); keep = np.array([not any(k in c for k in skip) for c in col]); v = np.zeros(len(h.data.vertices) * 3, np.float32); h.data.attributes['rest'].data.foreach_get('vector', v); v = v.reshape(-1, 3); kd = KDTree(len(v)); [kd.insert(p, i) for i, p in enumerate(v)]; kd.balance()
    P = [x.co for x in o.data.vertices]; w = np.zeros((len(P), len(col)))
    for i, p in enumerate(P):
        for _, j, d in kd.find_n(p, 4): w[i] += W[j] / (d + .004)
    w *= keep; w /= np.maximum(w.sum(1), 1e-9)[:, None]; e = np.zeros(len(o.data.edges) * 2, int); o.data.edges.foreach_get('vertices', e); e = e.reshape(-1, 2); deg = np.bincount(e.ravel(), minlength=len(P))[:, None]
    for _ in range(soft): a = np.zeros_like(w); np.add.at(a, e[:, 0], w[e[:, 1]]); np.add.at(a, e[:, 1], w[e[:, 0]]); w = .4 * w + .6 * a / np.maximum(deg, 1)
    for k, c in enumerate(col):
        nz = np.where(w[:, k] > .004)[0]
        if len(nz):
            g = o.vertex_groups.new(name=c); [g.add([int(i)], float(w[i, k]), 'REPLACE') for i in nz]


def gloves(h, rig, J):
    v = np.zeros(len(h.data.vertices) * 3, np.float32); h.data.attributes['rest'].data.foreach_get('vector', v); v = v.reshape(-1, 3).astype(float); out = []
    for s in 'lr':
        e, w = J(f'lowerarm_{s}'), J(f'hand_{s}'); d = (w - e) / np.linalg.norm(w - e); keep = ((v - w) @ d > -.012) & (np.linalg.norm(v - w, axis=1) < .30) & (v[:, 0] * (1 if s == 'l' else -1) > .3)
        o = h.copy(); o.data = h.data.copy(); o.name = f'Glove.{s}'; bpy.context.scene.collection.objects.link(o)
        if o.data.shape_keys: o.shape_key_clear()
        [o.modifiers.remove(m) for m in list(o.modifiers) if m.type != 'ARMATURE']; bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[x for x in bm.verts if not keep[x.index]], context='VERTS'); bm.normal_update()
        for x in bm.verts: x.co += x.normal * (.0050 + .004 * float(np.clip(1 - np.dot(np.array(x.co) - w, d) / .07, 0, 1)))
        for _ in range(2):
            n = {x: sum((q.other_vert(x).co for q in x.link_edges), Vector()) / len(x.link_edges) for x in bm.verts if not x.is_boundary}
            for x, c in n.items(): x.co = x.co.lerp(c, .35)
        bm.to_mesh(o.data); bm.free(); co = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', co); o.data.attributes['rest'].data.foreach_set('vector', co); o.data.materials.clear(); o.data.materials.append(MAT['glove']); sb = o.modifiers.new('fine', 'SUBSURF'); sb.levels = 0; sb.render_levels = 2; out.append(o)
        c = w - d * .055; pv, pf = tube([c + d * t for t in np.linspace(-.035, .060, 9)], np.interp(np.linspace(0, 1, 9), (0, .15, .5, 1), (.0665, .070, .064, .050)) * np.array([1, 1.03, 1, 1.03, 1, 1.03, 1, 1.02, 1]), 40, False); g = obj(f'Cuff.{s}', pv, pf, MAT['cloth2']); sb = g.modifiers.new('fine', 'SUBSURF'); sb.render_levels = 2; sb.levels = 0; g.modifiers.new('t', 'SOLIDIFY').thickness = .004; to_bone(g, rig, f'hand_{s}'); out.append(g)
    return out


def glove_near(rig, s='r'):
    """The glove for a lens a hand's breadth away: woven cloth, folds over the knuckles, rubber on the fingertips, ground-in dust."""
    b = rig.data.bones; w = np.array(b[f'hand_{s}'].head_local); e = np.array(b[f'lowerarm_{s}'].head_local); d = (w - e) / np.linalg.norm(w - e); m, N = material('GloveNear'); P = N.attr('rest').outputs['Vector']; vm = lambda op, x, y: N.n('ShaderNodeVectorMath', dict(operation=op), i0=x, i1=tuple(float(v) for v in y)); al = vm('DOT_PRODUCT', vm('SUBTRACT', P, w).outputs[0], d).outputs['Value']; n = lambda f, k=6, r=.6: N.n('ShaderNodeTexNoise', Vector=P, Scale=f, Detail=k, Roughness=r).outputs[0]; tip = None; joint = None
    for f in ('thumb', 'index', 'middle', 'ring', 'pinky'):
        t = N.math('ADD', vm('DISTANCE', P, b[f'{f}_03_{s}'].tail_local).outputs['Value'], N.math('MULTIPLY', N.math('SUBTRACT', n(60, 3), .5), .004)); tip = t if tip is None else N.math('MINIMUM', tip, t)
        for k in (2, 3): q = b[f'{f}_0{k}_{s}']; ax = (q.tail_local - q.head_local).normalized(); r = vm('SUBTRACT', P, q.head_local).outputs[0]; u = vm('DOT_PRODUCT', r, ax).outputs['Value']; near = N.ramp(N.n('ShaderNodeVectorMath', dict(operation='LENGTH'), i0=r).outputs['Value'], .024, .012); g = N.math('MULTIPLY', N.math('ABSOLUTE', N.math('SINE', N.math('ADD', N.math('MULTIPLY', u, 780.), N.math('MULTIPLY', n(90, 3), 3.)))), near); joint = g if joint is None else N.math('MAXIMUM', joint, g)
    pad = N.ramp(tip, .0265, .0255); groove = N.math('MULTIPLY', N.ramp(tip, .0245, .0262), N.ramp(tip, .0285, .0268)); wv = N.math('MULTIPLY', N.n('ShaderNodeTexWave', dict(bands_direction='X'), Vector=P, Scale=360.).outputs[1], N.n('ShaderNodeTexWave', dict(bands_direction='Z'), Vector=P, Scale=360.).outputs[1]); fold = N.n('ShaderNodeTexNoise', Vector=N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=P, i1=(38., 60., 90.)).outputs[0], Scale=1., Detail=5, Roughness=.55, Distortion=1.2).outputs[0]; ribs = N.math('ABSOLUTE', N.math('SINE', N.math('MULTIPLY', N.math('ADD', al, N.math('MULTIPLY', n(40, 2), .004)), 1150.)))
    dust = N.math('MULTIPLY', N.ramp(N.math('ADD', N.math('MULTIPLY', n(34, 9, .7), .62), N.math('MULTIPLY', n(300, 6, .7), .38)), .43, .60), N.ramp(tip, .085, .015, .35, 1.)); base = N.mix(fold, (.40, .39, .375), (.56, .55, .53)); base = N.mix(N.math('MULTIPLY', N.math('SUBTRACT', 1., wv), .30), base, (.22, .215, .205)); c = N.mix(pad, base, N.mix(n(120), (.060, .075, .10), (.10, .12, .15))); c = N.mix(N.math('MULTIPLY', groove, .8), c, (.03, .03, .032)); c = N.mix(N.math('MULTIPLY', dust, .82), c, N.mix(n(700, 3), (.055, .048, .043), (.11, .096, .086)))
    h_ = N.math('ADD', N.math('MULTIPLY', fold, 1.5), N.math('ADD', N.math('MULTIPLY', joint, .62), N.math('ADD', N.math('MULTIPLY', groove, -1.1), N.math('MULTIPLY', N.math('MULTIPLY', ribs, pad), .16)))); cloth = N.math('MULTIPLY', N.math('ADD', wv, N.math('MULTIPLY', n(1500, 3), .7)), N.math('SUBTRACT', 1., N.math('MULTIPLY', pad, .85))); nb = N.n('ShaderNodeBump', Height=cloth, Strength=.55, Distance=.00028, Normal=N.n('ShaderNodeBump', Height=h_, Strength=.9, Distance=.0024))
    p = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=N.math('ADD', N.math('SUBTRACT', .86, N.math('MULTIPLY', pad, .36)), N.math('MULTIPLY', dust, .3), clamp=True), Sheen_Weight=.15, Normal=nb); N.n('ShaderNodeOutputMaterial', Surface=p); o = bpy.data.objects[f'Glove.{s}']; o.data.materials.clear(); o.data.materials.append(m); return m


def boots(h, rig, J):
    from costume import hull_radius
    v = np.zeros(len(h.data.vertices) * 3, np.float32); h.data.attributes['rest'].data.foreach_get('vector', v); v = v.reshape(-1, 3).astype(float); out = []
    for s, sx in (('l', 1), ('r', -1)):
        f = v[(v[:, 0] * sx > .02) & (v[:, 2] < .30)]; A = 72; ang = np.arange(A) / A * 2 * math.pi; rows = []
        for z, off in ((-.034, .012), (-.034, .020), (-.022, .023), (-.012, .023), (-.010, .017), (.004, .017), (.02, .0165), (.04, .017), (.06, .019), (.085, .022), (.115, .025), (.15, .028), (.19, .031), (.225, .034), (.24, .036), (.246, .034), (.24, .026)):
            zz = max(z, .012); p = f[np.abs(f[:, 2] - zz) < .016][:, :2]; c = (p.min(0) + p.max(0)) / 2; r = hull_radius(p, c, ang, off); r = np.convolve(np.r_[r[-3:], r, r[:3]], np.ones(7) / 7, 'valid'); rows.append(np.c_[c[0] + r * np.cos(ang), c[1] + r * np.sin(ang), np.full(A, z)])
        R = np.array(rows)
        for k in range(8, 13): R[k, :, 0] = (R[k, :, 0] + (R[k - 1, :, 0] + R[k + 1, :, 0]) / 2) / 2; R[k, :, 1] = (R[k, :, 1] + (R[k - 1, :, 1] + R[k + 1, :, 1]) / 2) / 2
        F = [(i * A + j, i * A + (j + 1) % A, (i + 1) * A + (j + 1) % A, (i + 1) * A + j) for i in range(len(rows) - 1) for j in range(A)] + [tuple(range(A))[::-1]]; o = obj(f'Boot.{s}', R.reshape(-1, 3), F, MAT['boot']); o.data.materials.append(MAT['sole']); [setattr(p, 'material_index', 1) for p in o.data.polygons if all(o.data.vertices[i].co.z < -.008 for i in p.vertices)]
        o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', R.astype(np.float32).ravel()); weigh(o, h, rig, 6); a = o.modifiers.new('a', 'ARMATURE'); a.object = rig; sb = o.modifiers.new('fine', 'SUBSURF'); sb.levels = 0; sb.render_levels = 2; out.append(o)
        for zz, w in ((.055, .012), (.125, .013)):                                  # straps
            k = 7 if zz < .1 else 10; rr = R[k]; c = rr.mean(0); st = [c + (rr - c) * 1.045 + [0, 0, dz] for dz in (-w, w)]; g = obj(f'Strap.{s}{k}', np.concatenate(st), [(j, (j + 1) % A, A + (j + 1) % A, A + j) for j in range(A)], MAT['strap']); weigh(g, h, rig, 3); g.modifiers.new('a', 'ARMATURE').object = rig; g.modifiers.new('t', 'SOLIDIFY').thickness = .004; out.append(g)
    return out


MAT = {}


def hard_parts(h, rig, J):
    M = MAT; hc = J('head') * [0, 1, 1] + [0, -.018, .085]; neck = J('neck_01') + [0, .010, -.022]; chest = 'spine_03'
    P = lambda name, vf, mat, bone=chest, sub=0: (lambda o: (to_bone(o, rig, bone), o)[1])(obj(name, *vf, M[mat]))
    P('NeckRing', lathe(ring_profile(.118, .020, .020), neck + [0, 0, .010], (0, -.10, 1), 96), 'metal')
    # helmet: a clear-gold visor ball inside a white shell that is open at the front
    R = .158; U, W = 128, 72; th = np.linspace(0, math.pi * .86, W); ph = np.arange(U) / U * 2 * math.pi; sph = lambda r, sc=(1, 1.10, 1.08): np.array([[hc[0] + r * sc[0] * math.sin(t) * math.sin(p), hc[1] - r * sc[1] * math.sin(t) * math.cos(p), hc[2] + r * sc[2] * math.cos(t)] for t in th for p in ph])
    grid = [(i * U + j, i * U + (j + 1) % U, (i + 1) * U + (j + 1) % U, (i + 1) * U + j) for i in range(W - 1) for j in range(U)]; P('Visor', (sph(R), grid), 'visor')
    az = (ph + math.pi) % (2 * math.pi) - math.pi; el = math.pi / 2 - th
    opening = lambda t, p: (abs(az[p]) / 1.28) ** 2.6 + (abs(el[t] - .06) / .74) ** 2.6 < 1
    vs = sph(R + .013, (1.02, 1.09, 1.08)); keep = [f for f in grid if not opening(f[0] // U, f[0] % U)]; edge = {i for f in grid if opening(f[0] // U, f[0] % U) for i in f} & {i for f in keep for i in f}
    for i in edge:                                          # slide the rim onto a clean curve
        x, y = az[i % U], el[i // U] - .06; s_ = ((abs(x) / 1.28) ** 2.6 + (abs(y) / .74) ** 2.6) ** (-1 / 2.6); p_, t_ = x * s_, math.pi / 2 - (y * s_ + .06); r_ = R + .013; vs[i] = [hc[0] + r_ * 1.02 * math.sin(t_) * math.sin(p_), hc[1] - r_ * 1.09 * math.sin(t_) * math.cos(p_), hc[2] + r_ * 1.08 * math.cos(t_)]
    o = obj('Helmet', vs, keep, M['shell']); s = o.modifiers.new('t', 'SOLIDIFY'); s.thickness = .011; s.offset = -1; s.use_rim = True; b = o.modifiers.new('b', 'BEVEL'); b.width = .003; b.segments = 3; b.limit_method = 'ANGLE'; o.modifiers.new('fine', 'SUBSURF').render_levels = 1; to_bone(o, rig, chest)
    for sx in (-1, 1):                                                               # lamps and camera on the helmet's sides
        c = hc + [sx * (R + .030), -.045, .060]; o = box('LampBox', (.036, .085, .050), c, M['dark'], .009); to_bone(o, rig, chest); P('Lamp', lathe([(.0, 0), (.016, 0), (.018, .004), (.0, .004)], c + [0, -.045, 0], (0, -1, 0), 28), 'lamp'); P('Pivot', lathe([(.0, 0), (.032, 0), (.032, .010), (.026, .014), (.0, .014)], hc + [sx * (R + .010), .0, .0], (sx, 0, 0), 40), 'metal')
    # backpack
    c = np.array([0, .275, J('spine_03')[2] + .085]); o = box('Pack', (.46, .20, .66), c, M['shell'], .035, seg=5); to_bone(o, rig, chest); o = box('PackTop', (.38, .15, .10), c + [0, -.005, .365], M['shell'], .022); to_bone(o, rig, chest)
    for sx in (-1, 1):
        o = box('PackSide', (.018, .13, .40), c + [sx * .235, 0, -.03], M['grey'], .006); to_bone(o, rig, chest); P('Tank', tube([c + [sx * .165, .115, z] for z in np.linspace(-.25, .20, 8)], np.array([.030, .043, .046, .046, .046, .046, .043, .030]), 32), 'metal')
        for k in range(3): o = box('Bolt', (.014, .014, .014), c + [sx * .246, -.04 + .04 * k, .20], M['metal'], .004); to_bone(o, rig, chest)
    P('Antenna', tube([c + [.17, .02, .40], c + [.175, .02, .60]], [.0035, .002], 10), 'dark'); o = box('PackLow', (.36, .12, .10), c + [0, -.01, -.375], M['grey'], .018); to_bone(o, rig, chest)
    for a, b_ in (((-.17, -.103, .16), (.17, -.103, .16)), ): pass
    # chest unit with switches, screen and connectors
    fy = -.205; cz = J('spine_03')[2] + .045; o = box('ChestUnit', (.285, .085, .175), (0, fy, cz), M['shell'], .016, (.10, 0, 0), 4); to_bone(o, rig, chest); o = box('ChestTop', (.250, .060, .012), (0, fy - .004, cz + .092), M['dark'], .004, (.10, 0, 0)); to_bone(o, rig, chest); o = box('Screen', (.085, .004, .045), (-.065, fy - .0455, cz + .028), M['screen'], .0015, (.10, 0, 0)); to_bone(o, rig, chest)
    for k in range(4): P('Knob', lathe([(.0, 0), (.0105, 0), (.0105, .012), (.008, .016), (.0, .016)], np.array([.015 + .030 * k, fy - .044, cz + .036]), (0, -1, .1), 24), ('dark', 'red', 'dark', 'blue')[k])
    for k in range(3): o = box('Switch', (.022, .010, .012), (.020 + .042 * k, fy - .045, cz - .010), M['grey'], .002, (.10, 0, 0)); to_bone(o, rig, chest)
    o = box('Label', (.090, .002, .020), (-.065, fy - .0425, cz - .022), M['cloth2'], .0005, (.10, 0, 0)); to_bone(o, rig, chest)
    for sx, cl in ((-1, 'red'), (1, 'blue')):
        for dz, off in ((-.055, 0), (-.105, .012)):
            c1 = np.array([sx * (.098 - off), fy - .012, cz + dz - .010]); P('Port', lathe([(.0, 0), (.022, 0), (.025, .006), (.025, .018), (.019, .024), (.019, .036), (.0, .036)], c1, (sx * .75, -.6, -.35), 32), cl if off == 0 else 'metal')
            p0 = c1 + np.array([sx * .75, -.6, -.35]) * .034; p3 = np.array([sx * .215, .235, cz - .17 + dz * .6]); p1 = p0 + np.array([sx * .10, -.075, -.075]); p2 = np.array([sx * (.315 + off), .06, cz - .24 + dz * .5]); t = np.linspace(0, 1, 90)[:, None]; q = (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3; P('Hose', tube(q, .0125 + .0016 * np.where(np.arange(90) % 2, 1, -1), 18), 'hose')
    # shoulder straps lie on the suit
    for sx in (-1, 1):
        t = np.linspace(0, 1, 24); y = np.interp(t, (0, .25, .5, .75, 1), (-.195, -.165, -.02, .13, .19)); z = np.interp(t, (0, .25, .5, .75, 1), (cz + .085, cz + .185, J('neck_01')[2] + .012, J('neck_01')[2] - .02, cz + .16)); c_ = np.c_[np.full(24, sx * .118), y, z]
        for _ in range(3): c_[1:-1] = (c_[:-2] + 2 * c_[1:-1] + c_[2:]) / 4
        d = np.gradient(c_, axis=0); nrm = np.cross(d, [1, 0, 0]); nrm /= np.linalg.norm(nrm, axis=1)[:, None]; nrm *= np.sign(nrm[12, 2]); V = np.concatenate([c_ + [-.021, 0, 0] + nrm * .004, c_ + [.021, 0, 0] + nrm * .004]); o = obj('ShoulderStrap', V, [(i, i + 1, 24 + i + 1, 24 + i) for i in range(23)], M['strap']); o.modifiers.new('t', 'SOLIDIFY').thickness = .005; to_bone(o, rig, chest)
    # bearings: waist, upper arms, wrists
    c = J('spine_01') + [0, .014, .02]; v, f = lathe(ring_profile(.183, .015, .012), c, (0, 0, 1), 120); v = (v - c) * [1.03, .81, 1] + c; P('WaistRing', (v, f), 'metal', 'spine_01')
    for s in 'lr':
        a, e, w = J(f'upperarm_{s}'), J(f'lowerarm_{s}'), J(f'hand_{s}'); P('ArmRing', lathe(ring_profile(.0905, .010, .009), a + (e - a) * .40, e - a, 80), 'metal', f'upperarm_{s}'); P('WristRing', lathe(ring_profile(.0575, .0125, .010), w - (w - e) * .10, w - e, 72), 'red' if s == 'r' else 'blue', f'lowerarm_{s}'); P('WristLock', lathe(ring_profile(.0585, .005, .011), w - (w - e) * .155, w - e, 72), 'metal', f'lowerarm_{s}')


def simulate(o, h, rig, f0, f1, tscale, first=1):
    sc = bpy.context.scene; o.modifiers.new('arm', 'ARMATURE').object = rig; c = h.copy(); c.data = h.data.copy(); c.name = 'Collider'; sc.collection.objects.link(c)
    if c.data.shape_keys: c.shape_key_clear()
    [c.modifiers.remove(m) for m in list(c.modifiers) if m.type != 'ARMATURE']; c.modifiers.new('col', 'COLLISION'); c.collision.thickness_outer = .006; c.collision.cloth_friction = 2; k = o.modifiers.new('cloth', 'CLOTH'); s = k.settings
    s.quality = 6; s.mass = .30; s.air_damping = 1.5; s.tension_stiffness = s.compression_stiffness = 30; s.shear_stiffness = 8; s.bending_stiffness = .9; s.tension_damping = s.compression_damping = 10; s.shear_damping = 6; s.bending_damping = .6; s.vertex_group_mass = 'pin'; s.pin_stiffness = 1.2; s.use_pressure = True; s.uniform_pressure_force = 1.1; s.pressure_factor = 1; s.shrink_min = -.055; s.time_scale = 1.; s.effector_weights.gravity = .25
    k.collision_settings.distance_min = .005; k.collision_settings.collision_quality = 2; k.collision_settings.use_self_collision = False; k.point_cache.frame_start, k.point_cache.frame_end = f0, f1; n = len(o.data.vertices); out = []; t0 = time.time()
    for f in range(f0, f1 + 1):
        if f == 0: s.time_scale = tscale
        sc.frame_set(f); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        if f >= first - 1: a = np.zeros(n * 3, np.float32); e.data.vertices.foreach_get('co', a); out.append(a)
    print('SUIT CLOTH', len(out), 'frames', round(time.time() - t0, 1), 's  max move', round(float(np.abs(out[-1] - out[0]).max()), 2)); o.modifiers.clear(); bpy.data.objects.remove(c); return out


def materials():
    MAT.update(shell=m_hard('ShellWhite', (.70, .69, .67), .42), grey=m_hard('PanelGrey', (.16, .165, .175), .5), dark=m_hard('DarkParts', (.030, .031, .034), .42), metal=m_hard('Metal', (.52, .53, .55), .30, 1., .15), red=m_hard('RedParts', (.40, .035, .022), .35, .55, .15), blue=m_hard('BlueParts', (.030, .085, .30), .35, .55, .15), hose=m_hard('Hose', (.33, .335, .34), .5), strap=m_hard('Strap', (.24, .245, .25), .8), boot=m_hard('Boot', (.36, .36, .355), .78, 0, .9), sole=m_hard('Sole', (.055, .055, .06), .8, 0, 1.), glove=m_hard('Glove', (.115, .12, .13), .72, 0, .7), cloth2=m_hard('Cuff', (.60, .595, .58), .85, 0, .6), patch=m_hard('Patch', (.05, .12, .32), .7), visor=m_visor(), lamp=m_glow('Lamp', (.85, .93, 1), 9.), screen=m_glow('ScreenGlow', (.10, .42, .55), 1.2))


def build(h, rig):
    materials(); b = rig.data.bones; J = lambda n: np.array(b[n].head_local); rig.data.pose_position = 'REST'; bpy.context.view_layer.update(); s = soft_shell(h, rig, J); gloves(h, rig, J); boots(h, rig, J); hard_parts(h, rig, J); rig.data.pose_position = 'POSE'; h.hide_render = True; return s


if __name__ == '__main__':
    import human
    out, motion = sys.argv[sys.argv.index('--') + 1:]
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    sc = bpy.context.scene; sc.render.fps = 24; det = {k: v for k, v in human.CAVEMAN_DETAIL.items() if k in ('torso-vshape-incr',)}; h, rig = human.build('Astro', human.CAVEMAN_MACRO | {k: v for k, v in MACRO.items() if k in human.CAVEMAN_MACRO and k != 'race'}, det); src = human.import_motion(motion); a, b = human.retarget(src, rig, 490, 560, start=1); human.strip_helpers(h)
    for o in list(bpy.data.objects):
        if o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
    J = rig.data.bones; print('ASTRO', a, b, {n: tuple(round(x, 3) for x in J[n].head_local) for n in ('head', 'neck_01', 'spine_01', 'spine_03', 'upperarm_l', 'lowerarm_l', 'hand_l', 'thigh_l', 'calf_l', 'foot_l')}); bpy.ops.wm.save_as_mainfile(filepath=out)
