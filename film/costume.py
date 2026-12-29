"""Hide clothing for the hunter: a pelt over the left shoulder and a wrap skirt that is simulated as cloth over the moving legs."""
import bpy, bmesh, math, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import caveman_look as cl
from caveman_look import Nodes, material, link, smooth, children, make_curves

rng = np.random.default_rng(23)


def noise3(p, f, k=0):
    p = p * f; return (np.sin(p[:, 0] + 1.7 * np.sin(p[:, 1] * .7 + k)) + np.sin(p[:, 1] * 1.1 + 1.3 * np.sin(p[:, 2] * .8 + 2 * k)) + np.sin(p[:, 2] * .9 + 1.9 * np.sin(p[:, 0] * .6 + 3 * k))) / 3


def rest_of(h):
    v = np.zeros(len(h.data.vertices) * 3, np.float32); h.data.attributes['rest'].data.foreach_get('vector', v); return v.reshape(-1, 3).astype(float)


def m_hide():
    m, N = material('Hide'); P = N.attr('rest').outputs['Vector']; n1 = N.n('ShaderNodeTexNoise', Vector=P, Scale=9, Detail=6).outputs[0]; n2 = N.n('ShaderNodeTexNoise', Vector=P, Scale=110, Detail=6, Roughness=.7).outputs[0]
    c = N.mix(N.ramp(n1, .3, .7), (.085, .047, .026), (.17, .105, .060)); c = N.mix(N.math('MULTIPLY', N.ramp(n2, .5, .7), .5), c, (.045, .028, .018))
    p = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.8, Normal=N.n('ShaderNodeBump', Height=N.math('ADD', N.math('MULTIPLY', n1, 1.5), N.math('MULTIPLY', n2, .3)), Strength=.7, Distance=.004)); N.n('ShaderNodeOutputMaterial', Surface=p); return m


def m_fur():
    m, N = material('Fur'); t = N.attr('tint').outputs['Fac']; i = N.n('ShaderNodeHairInfo').outputs['Intercept']
    P = N.attr('surface_uv_coordinate').outputs['Vector']; n = N.n('ShaderNodeTexNoise', Vector=P, Scale=9, Detail=4).outputs[0]
    mel = N.math('ADD', N.math('ADD', .52, N.math('MULTIPLY', N.math('SUBTRACT', t, .5), .30)), N.math('MULTIPLY', N.math('SUBTRACT', n, .5), .9)); mel = N.math('SUBTRACT', mel, N.math('MULTIPLY', i, .24), clamp=True)
    b = N.n('ShaderNodeBsdfHairPrincipled', dict(parametrization='MELANIN'), Melanin=mel, Melanin_Redness=.55, Roughness=.42, Radial_Roughness=.5, Coat=0., IOR=1.55)
    s = N.n('ShaderNodeMixShader', i0=.12, i1=b, i2=N.n('ShaderNodeBsdfDiffuse', Color=(.17, .12, .08, 1))); N.n('ShaderNodeOutputMaterial', Surface=s); return m


class Surf:
    """Any garment, seen as triangles to grow fur on."""
    def __init__(s, ob, uvname):
        me = ob.data; me.calc_loop_triangles(); s.v = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', s.v); s.v = s.v.reshape(-1, 3).astype(float)
        a = np.zeros(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', a); s.tri = a.reshape(-1, 3).copy(); me.loop_triangles.foreach_get('loops', a); s.lt = a.reshape(-1, 3)
        uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[uvname].data.foreach_get('uv', uv); s.uv = uv.reshape(-1, 2)
        A, B, C = (s.v[s.tri[:, k]] for k in range(3)); fn = np.cross(B - A, C - A); s.area = np.linalg.norm(fn, axis=1) / 2; n = np.zeros_like(s.v)
        for k in range(3): np.add.at(n, s.tri[:, k], fn)
        s.n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]

    def scatter(s, count, density=None):
        w = s.area / s.area.sum(); m = count * (4 if density else 1); t = rng.choice(len(w), m, p=w); r = rng.random((m, 2)); f = r.sum(1) > 1; r[f] = 1 - r[f]; b = np.c_[1 - r.sum(1), r]
        p = (s.v[s.tri[t]] * b[..., None]).sum(1); n = (s.n[s.tri[t]] * b[..., None]).sum(1); u = (s.uv[s.lt[t]] * b[..., None]).sum(1)
        if density:
            k = np.where(rng.random(m) < density(p))[0][:count]; p, n, u = p[k], n[k], u[k]
        return p, n / np.linalg.norm(n, axis=1)[:, None], u


def fur(ob, uvname, count, length, mat, name, lie=.55, down=(0, 0, -1.)):
    S = Surf(ob, uvname); g, gn, _ = S.scatter(max(300, count // 26)); d = gn * (1 - lie) + np.array(down) * lie + rng.normal(0, .22, g.shape); d += np.c_[noise3(g, 16, 1), noise3(g, 16, 2), noise3(g, 16, 3)] * .35
    L = length * rng.uniform(.75, 1.3, len(g)) * (1 + .25 * noise3(g, 9, 5)); G = np.zeros((len(g), 8, 3)); G[:, 0] = g; dd = d / np.linalg.norm(d, axis=1)[:, None]; p = g.copy()
    for k in range(1, 8):
        p = p + dd * (L / 7)[:, None]; G[:, k] = p; dd = dd + np.array([0, 0, -.13]) + gn * .03; dd /= np.linalg.norm(dd, axis=1)[:, None]
    r, n, u = S.scatter(count); K, _ = children(G, g, r, 7, .62, .80, length * .035, (length * .05, 6.), .45, 1.05, .10)
    return make_curves(name, K, u, rng.uniform(.000040, .000085, len(r)), ob, mat, .10, uvname=uvname), len(r)


def pelt(h, rig):
    """One-shoulder hide cut from the torso's own surface, relaxed so that it hangs over the muscles instead of clinging."""
    v = rest_of(h); arm = np.zeros(len(v)); gi = {g.index: g.name for g in h.vertex_groups}; bones = {b.name for b in rig.data.bones}
    for x in h.data.vertices:
        for g in x.groups:
            nm = gi[g.group]
            if nm in bones and (nm.startswith(('lowerarm', 'hand', 'upperarm_r', 'index', 'middle', 'ring', 'pinky', 'thumb', 'head', 'thigh', 'calf'))): arm[x.index] += g.weight
            if nm == 'upperarm_l': arm[x.index] += g.weight * .62
    wav = .016 * noise3(v, 34, 1) + .010 * noise3(v, 95, 2); line = 1.485 + (v[:, 0] - .050) * 1.30 + wav
    lowline = 1.175 + (v[:, 0] - .05) * 1.12 + .020 * noise3(v, 30, 6) + .010 * noise3(v, 90, 7)
    keep = (v[:, 2] < line) & (v[:, 2] > lowline) & (v[:, 2] > .955) & (arm < .45) & (v[:, 0] < .235) & (np.abs(v[:, 1]) < .24) & ~((v[:, 0] > .02) & (v[:, 2] > 1.497 + wav * .6))
    o = h.copy(); o.data = h.data.copy(); o.name = 'Pelt'; bpy.context.scene.collection.objects.link(o)
    if o.data.shape_keys: o.shape_key_clear()
    for m in list(o.modifiers):
        if m.type != 'ARMATURE': o.modifiers.remove(m)
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[x for x in bm.verts if not keep[x.index]], context='VERTS')
    seen, best = set(), []
    for s0 in bm.verts:                                     # keep only the biggest piece
        if s0 in seen: continue
        st, comp = [s0], []; seen.add(s0)
        while st:
            x = st.pop(); comp.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y not in seen: seen.add(y); st.append(y)
        if len(comp) > len(best): best = comp
    b = set(best); bmesh.ops.delete(bm, geom=[x for x in bm.verts if x not in b], context='VERTS'); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True, smooth=.6)
    bm.normal_update(); bv = BVHTree.FromPolygons([Vector(p) for p in v], [tuple(p.vertices) for p in h.data.polygons])
    for x in bm.verts: x.co += x.normal * .014
    for _ in range(14):
        new = {x: sum((e.other_vert(x).co for e in x.link_edges), Vector()) / len(x.link_edges) for x in bm.verts if not x.is_boundary}
        for x, c in new.items(): x.co = x.co.lerp(c, .55)
        for x in bm.verts:
            q, n, _, d = bv.find_nearest(x.co); s = (x.co - q).dot(n)
            if s < .010: x.co += n * (.010 - s)
    bm.normal_update()
    P = np.array([x.co for x in bm.verts]); fold = .0042 * np.maximum(0, np.sin((P[:, 0] * .55 + P[:, 2] * .83) * 95 + 3 * noise3(P, 14, 3))) + .0022 * noise3(P, 60, 4)
    for x, f in zip(bm.verts, fold): x.co += x.normal * float(max(f, 0))
    bm.to_mesh(o.data); bm.free(); o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); co = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', co); o.data.attributes['rest'].data.foreach_set('vector', co); o.add_rest_position_attribute = True
    return o


def hull_radius(pts, c, ang, off):
    """Distance from c to the outline of the points (as if a belt were pulled round them)."""
    d = np.c_[np.cos(ang), np.sin(ang)]; sup = ((pts - c) @ d.T).max(0) + off; r = np.full(len(ang), 9.)
    for i, a in enumerate(ang):
        k = np.cos(ang - a); r[i] = (sup[k > .15] / k[k > .15]).min()
    return r


def skirt(h, rig, top=1.015, hem=.53):
    v = rest_of(h); A, Z = 150, 46; ang = np.linspace(0, 2 * math.pi, A, endpoint=False) + math.radians(-58)          # the wrap opens at the front left
    body = v[(np.abs(v[:, 0]) < .30) & (v[:, 2] < 1.1)]; verts, uv = [], []; cen = np.array([0, float(np.median(v[(v[:, 2] > .95) & (v[:, 2] < 1.02) & (np.abs(v[:, 0]) < .2), 1]))]); last = None
    for k in range(Z):
        t = k / (Z - 1); z0 = top + (hem - top) * t; s = body[(np.abs(body[:, 2] - z0) < .022)]; r = hull_radius(s[:, :2], cen, ang, .017 + .012 * t)
        if last is not None: r = np.maximum(r, last * .985) if t < .55 else np.maximum(r, last * .998)
        last = r; r = r * (1 + .012 * t * np.sin(ang * 9 + 1.3)) + .004 * t * np.sin(ang * 23)
        z = z0 + (t ** 3) * (.045 * np.sin(ang * 2 + .6) + .018 * np.sin(ang * 7 + 2) + .010 * np.sin(ang * 19 + 1) + .008 * rng.normal(0, 1, A)); verts.append(np.c_[cen[0] + r * np.cos(ang), cen[1] + r * np.sin(ang), z]); uv.append(np.c_[np.arange(A) / A * .98 + .01, np.full(A, 1 - t) * .98 + .01])
    V = np.concatenate(verts); f = []
    cutrow = 7
    for k in range(Z - 1):
        for a in range(A):
            if a == A - 1 and k >= cutrow: continue          # the opening
            f.append((k * A + a, (k + 1) * A + a, (k + 1) * A + (a + 1) % A, k * A + (a + 1) % A))
    m = bpy.data.meshes.new('Skirt'); m.from_pydata([tuple(map(float, p)) for p in V], [], f); m.polygons.foreach_set('use_smooth', [True] * len(f)); U = m.uv_layers.new(name='UVMap'); UV = np.concatenate(uv); li = np.zeros(len(m.loops), int); m.loops.foreach_get('vertex_index', li); u = UV[li].copy()
    pu = u.reshape(-1, 4, 2); wrap = (pu[..., 0].max(1) - pu[..., 0].min(1)) > .5; pu[wrap, :, 0] = np.where(pu[wrap, :, 0] < .5, pu[wrap, :, 0] + .98, pu[wrap, :, 0]); U.data.foreach_set('uv', pu.astype(np.float32).ravel())
    m.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', V.astype(np.float32).ravel())
    o = link('Skirt', m); g = o.vertex_groups.new(name='pelvis'); g.add(range(len(V)), 1., 'REPLACE'); p = o.vertex_groups.new(name='pin'); p.add(range(3 * A), 1., 'REPLACE'); p.add(range(3 * A, 5 * A), .5, 'REPLACE'); return o


def simulate(o, h, rig, f0, f1, tscale):
    """Runs the cloth, then stores its shape for every film frame so that any machine renders the same thing."""
    sc = bpy.context.scene; am = o.modifiers.new('arm', 'ARMATURE'); am.object = rig
    c = h.copy(); c.data = h.data.copy(); c.name = 'Collider'; sc.collection.objects.link(c); v = rest_of(h)
    if c.data.shape_keys: c.shape_key_clear()
    for m in list(c.modifiers):
        if m.type != 'ARMATURE': c.modifiers.remove(m)
    b = bmesh.new(); b.from_mesh(c.data); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[x for x in b.verts if v[x.index, 2] > 1.12 or v[x.index, 2] < .22 or abs(v[x.index, 0]) > .32], context='VERTS'); b.to_mesh(c.data); b.free()
    c.modifiers.new('col', 'COLLISION'); c.collision.thickness_outer = .009; c.collision.cloth_friction = 6; c.collision.damping = .6
    k = o.modifiers.new('cloth', 'CLOTH'); s = k.settings; s.quality = 9; s.mass = 1.1; s.air_damping = .8; s.tension_stiffness = s.compression_stiffness = 38; s.shear_stiffness = 14; s.bending_stiffness = 2.2; s.tension_damping = s.compression_damping = 14; s.shear_damping = 8; s.bending_damping = 1.; s.vertex_group_mass = 'pin'; s.pin_stiffness = 1; s.time_scale = 1.
    k.collision_settings.distance_min = .007; k.collision_settings.collision_quality = 4; k.collision_settings.use_self_collision = False; k.point_cache.frame_start, k.point_cache.frame_end = f0, f1
    n = len(o.data.vertices); shapes = []; t0 = time.time()
    for f in range(f0, f1 + 1):
        if f == 0: s.time_scale = tscale
        sc.frame_set(f); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        if f >= 0: a = np.zeros(n * 3, np.float32); e.data.vertices.foreach_get('co', a); shapes.append(a)
    print('CLOTH', len(shapes), 'frames', round(time.time() - t0, 1), 's, moved up to', round(float(np.abs(shapes[-1] - shapes[0]).max()), 2)); o.modifiers.clear(); bpy.data.objects.remove(c); return shapes


def store(o, shapes, first=0):
    o.shape_key_add(name='Basis'); ks = o.data.shape_keys
    for i, a in enumerate(shapes): o.shape_key_add(name=f'f{first + i:03d}').data.foreach_set('co', a)
    ks.use_relative = False
    for b in ks.key_blocks: b.interpolation = 'KEY_LINEAR'
    fr = [b.frame for b in ks.key_blocks]
    for i in range(len(shapes)): ks.eval_time = fr[i + 1]; ks.keyframe_insert('eval_time', frame=first + i)
    for fc in ks.animation_data.action.fcurves:
        for p in fc.keyframe_points: p.interpolation = 'LINEAR'
    o.add_rest_position_attribute = True


def belt(sk, A=150):
    """Twisted hide cord round the waist, following the skirt's top edge."""
    ks = sk.data.shape_keys.key_blocks; B = []
    for b in ks:
        a = np.zeros(len(sk.data.vertices) * 3, np.float32); b.data.foreach_get('co', a); a = a.reshape(-1, 3); ring = (a[A:2 * A] + a[2 * A:3 * A]) / 2; c = ring.mean(0); up = a[:A].mean(0) - a[4 * A:5 * A].mean(0); up /= np.linalg.norm(up); out = ring - c; out -= (out @ up)[:, None] * up; out /= np.linalg.norm(out, axis=1)[:, None]; vs = []
        for st in range(3):
            ph = np.arange(A) / A * 2 * math.pi * 22 + st * 2.0944; cc = ring + out * (.0085 + .0062 * np.cos(ph))[:, None] + up * (.0068 * np.sin(ph))[:, None]
            for j in range(8):
                q = j / 8 * 6.2832; vs.append(cc + out * .0066 * math.cos(q) + up * .0066 * math.sin(q))
        B.append(np.concatenate(vs))
    f = [(s * 8 * A + j * A + i, s * 8 * A + ((j + 1) % 8) * A + i, s * 8 * A + ((j + 1) % 8) * A + (i + 1) % A, s * 8 * A + j * A + (i + 1) % A) for s in range(3) for j in range(8) for i in range(A)]
    m = bpy.data.meshes.new('Belt'); m.from_pydata([tuple(map(float, p)) for p in B[0]], [], f); m.polygons.foreach_set('use_smooth', [True] * len(f)); m.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', B[0].astype(np.float32).ravel()); o = link('Belt', m); store(o, [b.astype(np.float32).ravel() for b in B[1:]]); return o


def dress(h, rig, f0=-55, f1=60, tscale=.45, still=False):
    hide, fr = m_hide(), m_fur(); p = pelt(h, rig); p.data.materials.clear(); p.data.materials.append(hide)
    sk = skirt(h, rig); sk.data.materials.append(hide); sh = simulate(sk, h, rig, f0, f1, tscale); store(sk, sh); b = belt(sk); b.data.materials.append(hide)
    n = [fur(p, 'UVMap', 80000, .046, fr, 'PeltFur', .60)[1], fur(sk, 'UVMap', 85000, .030, fr, 'SkirtFur', .70)[1]]; print('COSTUME pelt', len(p.data.vertices), 'skirt', len(sk.data.vertices), 'fur', n); return p, sk
