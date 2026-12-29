"""The hunter's world at dawn: ground, dry grass in the wind, acacias, stones, hills, haze, sky and Moon. All of it modelled here."""
import bpy, math
import numpy as np
from mathutils import Vector
from caveman_look import Nodes, material, link, smooth

SUN_AZ, SUN_EL = 78., 9.          # azimuth measured from the direction of the throw (-Y) towards +X


def direction(az, el):
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))


def ground_z(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); r = np.hypot(x, y)
    z = .035 * np.sin(x * 1.3 + .7 * np.sin(y * .9)) * np.cos(y * 1.1 + .3) + .16 * np.sin(x * .21 + 1.1) * np.sin(y * .17 + .4)
    far = 1.5 * np.sin(x * .031 + .6) * np.cos(y * .027 - .8) + 2.6 * np.sin(x * .011 - 1.2) * np.sin(y * .013 + 2.)
    return z * smooth(1.2, 6, r) + far * smooth(14, 120, r) - far * 0


HAZE = [(.47, .37, .33), (1.15, .70, .38), .40]                         # colour away from the Sun, towards it, brightness


def hazed(N, shader, reach=520., strength=1.):
    """Morning air: far things fade into the colour of the light behind them."""
    cam = N.n('ShaderNodeCameraData').outputs['View Distance']; inc = N.n('ShaderNodeNewGeometry').outputs['Incoming']
    f = N.math('SUBTRACT', 1., N.math('EXPONENT', N.math('DIVIDE', cam, -reach)))
    f = N.math('MULTIPLY', f, N.math('MULTIPLY', N.n('ShaderNodeLightPath').outputs['Is Camera Ray'], strength))
    s = N.n('ShaderNodeVectorMath', dict(operation='DOT_PRODUCT'), i0=inc, i1=tuple(-direction(SUN_AZ, 2)))
    g = N.math('POWER', N.math('MAXIMUM', s.outputs['Value'], 0.), 3.)
    col = N.mix(g, HAZE[0], HAZE[1])
    return N.n('ShaderNodeMixShader', i0=f, i1=shader, i2=N.n('ShaderNodeEmission', Color=col, Strength=HAZE[2]))


def mesh(name, v, f, mat=None, smooth_=True, uv=None):
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(map(float, p)) for p in v], [], [tuple(map(int, q)) for q in f])
    if smooth_:
        m.polygons.foreach_set('use_smooth', [True] * len(m.polygons))
    if mat:
        m.materials.append(mat)
    m.update(); return m


# ---------------------------------------------------------------- materials
def m_ground():
    m, N = material('Ground'); m.displacement_method = 'BOTH'
    P = N.n('ShaderNodeNewGeometry').outputs['Position']
    big = N.n('ShaderNodeTexNoise', Vector=P, Scale=.55, Detail=5).outputs[0]; mid = N.n('ShaderNodeTexNoise', Vector=P, Scale=7, Detail=8, Roughness=.62).outputs[0]
    fine = N.n('ShaderNodeTexNoise', Vector=P, Scale=85, Detail=7, Roughness=.68).outputs[0]
    crumb = N.n('ShaderNodeTexVoronoi', dict(feature='F1'), Vector=P, Scale=55).outputs['Distance']; cs = N.ramp(crumb, .10, .42, 1, 0)
    grit = N.n('ShaderNodeTexVoronoi', dict(feature='F1'), Vector=P, Scale=230).outputs['Distance']; gs = N.ramp(grit, .1, .45, 1, 0)
    keep = N.ramp(mid, .50, .66)
    c = N.mix(N.ramp(big, .35, .68), (.155, .090, .050), (.235, .150, .085)); c = N.mix(N.ramp(mid, .30, .72), N.mix(.5, c, (.075, .045, .028)), c)
    c = N.mix(N.math('MULTIPLY', N.ramp(fine, .5, .8), .5), c, (.34, .245, .150))
    c = N.mix(N.math('MULTIPLY', gs, .22), c, (.30, .22, .15))
    far = N.ramp(N.n('ShaderNodeCameraData').outputs['View Distance'], 25, 90); c = N.mix(far, c, N.mix(big, (.24, .165, .075), (.36, .26, .125)))
    h = N.math('ADD', N.math('MULTIPLY', mid, .030), N.math('ADD', N.math('MULTIPLY', fine, .008), N.math('ADD', N.math('MULTIPLY', N.math('MULTIPLY', cs, keep), .009), N.math('MULTIPLY', gs, .0016))))
    p = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.95); N.set(p, 'Specular IOR Level', .18)
    N.n('ShaderNodeOutputMaterial', Surface=hazed(N, p), Displacement=N.n('ShaderNodeDisplacement', Height=h, Midlevel=.02, Scale=1.))
    return m


def m_leafy(name, a, b, trans=.45, reach=520.):
    m, N = material(name); t = N.n('ShaderNodeObjectInfo').outputs['Random']; g = N.attr('along').outputs['Fac']; s = N.attr('shade').outputs['Fac']
    c = N.mix(N.math('FRACT', N.math('ADD', t, s)), a, b); c = N.mix(N.math('MULTIPLY', N.math('SUBTRACT', 1., g), .55), c, tuple(.45 * x for x in a))
    d = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.6); N.set(d, 'Specular IOR Level', .25)
    s_ = N.n('ShaderNodeMixShader', i0=trans, i1=d, i2=N.n('ShaderNodeBsdfTranslucent', Color=c))
    N.n('ShaderNodeOutputMaterial', Surface=hazed(N, s_, reach)); return m


def m_rock(name='Rock', a=(.085, .060, .042), b=(.165, .125, .092), spots=.5):
    m, N = material(name); P = N.n('ShaderNodeTexCoord').outputs['Object']
    n1 = N.n('ShaderNodeTexNoise', Vector=P, Scale=3.2, Detail=9, Roughness=.62).outputs[0]; n2 = N.n('ShaderNodeTexNoise', Vector=P, Scale=28, Detail=8, Roughness=.7).outputs[0]
    c = N.mix(N.ramp(n1, .35, .65), a, b); c = N.mix(N.math('MULTIPLY', N.ramp(n2, .52, .7), spots), c, tuple(.4 * x for x in a))
    p = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.88, Normal=N.n('ShaderNodeBump', Height=N.math('ADD', n1, N.math('MULTIPLY', n2, .4)), Strength=.8, Distance=.03))
    N.n('ShaderNodeOutputMaterial', Surface=hazed(N, p)); return m


# ---------------------------------------------------------------- shapes
def tuft(rng, blades, height, spread, mat, name, seeds=.05):
    v, f, al, sh = [], [], [], []; S = 6
    for _ in range(blades):
        a = rng.random() * 6.283; r = spread * .28 * math.sqrt(rng.random()); L = height * rng.uniform(.45, 1.1); lean = rng.uniform(.10, .95) ** 1.3; w = rng.uniform(.0013, .0027) * (height / .5) ** .5
        a2 = a + rng.normal(0, .5); o = np.array([r * math.cos(a), r * math.sin(a), -.02]); d = np.array([math.cos(a2), math.sin(a2), 0]); sd = np.array([-d[1], d[0], 0]); tw = rng.normal(0, .6); q = rng.random()
        kink = rng.random() < .22; ks = rng.uniform(.4, .8)
        seed = rng.random() < seeds; n0 = len(v); w *= 1.7 if seed else 1.
        for i in range(S + 1):
            t = i / S; ang = lean * t * 1.25 + (1.15 * max(0, t - ks) * 2 if kink else 0)
            if i:
                o = o + (d * math.sin(ang) + np.array([0, 0, math.cos(ang)])) * L / S
            ww = w * (1 - t ** 2.2 * (.92 if not seed else .45)) * (1 if not seed or t < .55 else 1 + 1.1 * (t - .55) / .45); s2 = sd * math.cos(tw * t) + np.array([0, 0, 1]) * math.sin(tw * t) * .3
            v += [o - s2 * ww, o + s2 * ww]; al += [t, t]; sh += [q * .35] * 2
            if i:
                f.append((n0 + 2 * i - 2, n0 + 2 * i - 1, n0 + 2 * i + 1, n0 + 2 * i))
    m = mesh(name, v, f, mat)
    for nm, x in (('along', al), ('shade', sh)):
        m.attributes.new(nm, 'FLOAT', 'POINT').data.foreach_set('value', np.array(x, np.float32))
    return m


def stone(rng, name, mat, sub=3, rough=.22):
    import bmesh
    b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1); q = rng.normal(0, 1, (7, 3)); ph = rng.random(7) * 6
    planes = rng.normal(0, 1, (9, 3)); planes /= np.linalg.norm(planes, axis=1)[:, None]; cut = rng.uniform(.62, .95, 9); sc = np.array([1, rng.uniform(.65, .95), rng.uniform(.45, .75)])
    for v in b.verts:
        p = np.array(v.co)
        for n, c in zip(planes, cut):
            h = p @ n
            if h > c: p = p - n * (h - c) * .85
        p = p * (1 + rough * .5 * sum(math.sin(p @ q[i] * 2 + ph[i]) for i in range(7)) / 4) * sc; v.co = p
    m = bpy.data.meshes.new(name); b.to_mesh(m); b.free(); m.polygons.foreach_set('use_smooth', [True] * len(m.polygons)); m.materials.append(mat); return m


def acacia(rng, name, bark, leaf, height=7.):
    """Umbrella thorn: forks low, spreads wide, flat top."""
    v, f = [], []; tips = []

    def tube(pts, rads, k=7):
        n0 = len(v)
        for i, p in enumerate(pts):
            d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; d = d / (np.linalg.norm(d) + 1e-9); a = np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(d, a)
            for j in range(k):
                q = 6.283 * j / k; v.append(p + rads[i] * (a * math.cos(q) + b * math.sin(q)))
            if i:
                for j in range(k):
                    f.append((n0 + (i - 1) * k + j, n0 + (i - 1) * k + (j + 1) % k, n0 + i * k + (j + 1) % k, n0 + i * k + j))

    top = height; R = height * .82

    def limb(p, d, r, L, lvl):
        n = 7; pts = [p]; rad = [r]; q = p.copy(); dd = d.copy()
        for i in range(n):
            room = (top - q[2]) / top; dd = dd + rng.normal(0, .13, 3) + np.array([0, 0, .10 * room - (.55 if q[2] > top * .93 else 0)]); dd /= np.linalg.norm(dd); q = q + dd * L / n; q[2] = min(q[2], top * 1.02); pts.append(q.copy()); rad.append(r * (1 - .42 * (i + 1) / n))
        tube(pts, rad, 8 if lvl < 2 else 5)
        if lvl >= 4:
            tips.append(q); return
        if lvl >= 3: tips.append(pts[4])
        for _ in range(3 if lvl < 3 else 4):
            out = np.array([q[0], q[1], 0]) / (np.hypot(q[0], q[1]) + .6); nd = dd * .55 + out * rng.uniform(.1, .8) + rng.normal(0, .42, 3) * [1, 1, .35]; nd /= np.linalg.norm(nd)
            limb(pts[rng.integers(4, 8)], nd, rad[-1] * rng.uniform(.62, .85), L * rng.uniform(.52, .74), lvl + 1)

    lean = rng.normal(0, .12, 2); base = np.array([0, 0, -.3]); fork = np.array([lean[0] * 2, lean[1] * 2, height * .24]); r0 = height * .030
    tube([base, base * .5 + fork * .5 + rng.normal(0, .05, 3), fork], [r0 * 1.45, r0 * 1.05, r0])
    for k in range(4):
        a = 6.283 * (k + rng.uniform(-.25, .25)) / 4; limb(fork, np.array([math.cos(a) * .62, math.sin(a) * .62, .85]), r0 * rng.uniform(.52, .75), height * .52, 1)
    wood = mesh(name + '.wood', v, f, bark)
    T = np.array(tips); T = T[T[:, 2] > top * .62]; lv, lf, sh = [], [], []; per = max(20, int(42000 / len(T)))
    c = np.repeat(T, per, 0) + rng.normal(0, 1, (len(T) * per, 3)) * [height * .050, height * .050, height * .020] + [0, 0, height * .012]
    a = rng.random(len(c)) * 6.283; tl = rng.normal(0, .5, len(c)); L = height * rng.uniform(.0050, .0095, len(c)); W = L * .42
    d1 = np.c_[np.cos(a) * np.cos(tl), np.sin(a) * np.cos(tl), np.sin(tl)]; d2 = np.c_[-np.sin(a), np.cos(a), rng.normal(0, .4, len(c))]
    q = np.stack([c - d1 * L[:, None], c + d2 * W[:, None], c + d1 * L[:, None], c - d2 * W[:, None]], 1).reshape(-1, 3)
    lm = mesh(name + '.leaf', q, np.arange(len(q)).reshape(-1, 4), leaf, False)
    lm.attributes.new('along', 'FLOAT', 'POINT').data.foreach_set('value', np.repeat(np.clip((c[:, 2] / top - .75) * 4, 0, 1), 4).astype(np.float32))
    lm.attributes.new('shade', 'FLOAT', 'POINT').data.foreach_set('value', np.repeat(rng.random(len(c)) * .4, 4).astype(np.float32))
    print('ACACIA', name, 'wood', len(f), 'leaves', len(c), 'tips', len(T)); return wood, lm


def baobab(rng, name, R=1.4, height=13.):
    """A fat old baobab, leafless in the dry season. Bark in grey folds, seen from a hand's breadth away as it passes the lens."""
    m, N = material('BaobabBark'); P = N.n('ShaderNodeTexCoord').outputs['Object']; sc = lambda v: N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=P, i1=v).outputs[0]
    a = N.n('ShaderNodeTexNoise', Vector=sc((1., 1., .35)), Scale=1.6, Detail=9, Roughness=.62, Distortion=.6).outputs[0]; b = N.n('ShaderNodeTexNoise', Vector=sc((1., 1., 3.5)), Scale=2.2, Detail=8, Roughness=.6, Distortion=1.2).outputs[0]; c_ = N.n('ShaderNodeTexNoise', Vector=P, Scale=38., Detail=7, Roughness=.7).outputs[0]
    c = N.mix(N.ramp(a, .3, .7), (.135, .098, .080), (.30, .235, .20)); c = N.mix(N.math('MULTIPLY', N.ramp(b, .54, .66), .6), c, (.075, .052, .040)); c = N.mix(N.math('MULTIPLY', N.ramp(c_, .5, .8), .35), c, (.40, .33, .28))
    p = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.85, Normal=N.n('ShaderNodeBump', Height=N.math('ADD', N.math('MULTIPLY', a, 1.), N.math('ADD', N.math('MULTIPLY', b, .7), N.math('MULTIPLY', c_, .15))), Strength=1., Distance=.10)); N.n('ShaderNodeOutputMaterial', Surface=hazed(N, p))
    v, f = [], []; k, n = 72, 46; ph = rng.random(6) * 6.28; q = np.arange(k) / k * 2 * math.pi; H = height * .62
    for i in range(n):
        z = -.5 + (H + .5) * i / (n - 1); u = max(0, z) / H; r = R * (1.18 * math.exp(-max(0, z) * 1.6) * .30 + 1. - .18 * u - .35 * max(0, u - .82) / .18); lob = 1 + .055 * np.sin(q * 5 + ph[0] + .25 * z) + .035 * np.sin(q * 9 + ph[1] - .4 * z) + .02 * np.sin(q * 17 + ph[2]) + .018 * np.sin(z * 4 + 3 * np.sin(q * 2 + ph[3])); v.append(np.c_[np.cos(q) * r * lob, np.sin(q) * r * lob, np.full(k, z)])
    f += [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)] + [tuple((n - 1) * k + j for j in range(k))]; v = list(np.concatenate(v))
    def limb(p, d, r, L, lvl):
        m_ = 7; pts, rad = [p], [r]; e = p.copy(); dd = d / np.linalg.norm(d)
        for i in range(m_): dd = dd + rng.normal(0, .17, 3) + np.array([0, 0, .06]); dd /= np.linalg.norm(dd); e = e + dd * L / m_; pts.append(e.copy()); rad.append(r * (1 - .55 * (i + 1) / m_))
        n0 = len(v); kk = 10 if lvl < 2 else 5
        for i, w in enumerate(pts):
            t = pts[min(i + 1, m_)] - pts[max(i - 1, 0)]; t = t / np.linalg.norm(t); x = np.cross(t, [0, 0, 1] if abs(t[2]) < .9 else [1, 0, 0]); x /= np.linalg.norm(x); y = np.cross(t, x); v.extend(w + rad[i] * (x * math.cos(j / kk * 6.2832) + y * math.sin(j / kk * 6.2832)) for j in range(kk))
            if i: f.extend((n0 + (i - 1) * kk + j, n0 + (i - 1) * kk + (j + 1) % kk, n0 + i * kk + (j + 1) % kk, n0 + i * kk + j) for j in range(kk))
        if lvl < 4:
            for _ in range(4 if lvl else 3): nd = dd * .6 + rng.normal(0, .62, 3) * [1, 1, .55]; limb(pts[rng.integers(3, m_ + 1)], nd, rad[-1] * rng.uniform(.6, .9), L * rng.uniform(.45, .7), lvl + 1)
    for j in range(9): a_ = 6.283 * (j + rng.uniform(-.3, .3)) / 9; limb(np.array([math.cos(a_) * R * .42, math.sin(a_) * R * .42, H - rng.uniform(.1, .8)]), np.array([math.cos(a_), math.sin(a_), rng.uniform(.25, 1.1)]), R * rng.uniform(.20, .34), height * .30, 0)
    print('BAOBAB', len(f)); return mesh(name, v, f, m)


def scatter(name, kinds, pts, rot, scl, pick, wind=0.):
    """Thousands of copies standing on a cloud of points; `wind` leans them with a travelling gust."""
    col = bpy.data.collections.new(name + '.kinds')
    for i, m in enumerate(kinds):
        col.objects.link(bpy.data.objects.new(f'{name}.{i:02d}', m))
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(map(float, p)) for p in pts], [], [])
    m.attributes.new('spin', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.asarray(rot, np.float32).ravel()); m.attributes.new('size', 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(scl, np.float32))
    m.attributes.new('kind', 'INT', 'POINT').data.foreach_set('value', np.asarray(pick, np.int32))
    o = link(name, m); g = bpy.data.node_groups.new(name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    n = g.nodes.new; L = g.links.new
    at = lambda nm, t: (lambda x: (setattr(x, 'data_type', t), setattr(x.inputs[0], 'default_value', nm), x.outputs[0])[2])(n('GeometryNodeInputNamedAttribute'))
    i, u = n('NodeGroupInput'), n('NodeGroupOutput'); ci = n('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = col; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    ip = n('GeometryNodeInstanceOnPoints'); ip.inputs['Pick Instance'].default_value = True; L(i.outputs[0], ip.inputs['Points']); L(ci.outputs[0], ip.inputs['Instance']); L(at('kind', 'INT'), ip.inputs['Instance Index'])
    L(at('spin', 'FLOAT_VECTOR'), ip.inputs['Rotation']); L(at('size', 'FLOAT'), ip.inputs['Scale']); last = ip.outputs[0]
    if wind:
        P, T = n('GeometryNodeInputPosition'), n('GeometryNodeInputSceneTime'); vm = n('ShaderNodeVectorMath'); vm.operation = 'ADD'; cb = n('ShaderNodeCombineXYZ'); mt = n('ShaderNodeMath'); mt.operation = 'MULTIPLY'; mt.inputs[1].default_value = -2.6
        L(T.outputs['Seconds'], mt.inputs[0]); L(mt.outputs[0], cb.inputs[0]); L(P.outputs[0], vm.inputs[0]); L(cb.outputs[0], vm.inputs[1])
        no = n('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = .55; no.inputs['Detail'].default_value = 2.5; L(vm.outputs[0], no.inputs['Vector'])
        a = n('ShaderNodeVectorMath'); a.operation = 'SUBTRACT'; a.inputs[1].default_value = (.5, .28, .5); L(no.outputs['Color'], a.inputs[0]); b = n('ShaderNodeVectorMath'); b.operation = 'MULTIPLY'; b.inputs[1].default_value = (wind, wind, 0); L(a.outputs[0], b.inputs[0])
        ri = n('GeometryNodeRotateInstances'); ri.inputs['Local Space'].default_value = False; L(last, ri.inputs[0]); L(b.outputs[0], ri.inputs['Rotation']); L(P.outputs[0], ri.inputs['Pivot Point']); last = ri.outputs[0]   # each lean about its own root, not the origin
    L(last, u.inputs[0]); o.modifiers.new('scatter', 'NODES').node_group = g; return o


# ---------------------------------------------------------------- the place
def sky(moon_az=-31., moon_el=20., moon_deg=1.6):
    sc = bpy.context.scene; w = bpy.data.worlds.new('Dawn'); sc.world = w; w.use_nodes = True; N = Nodes(w.node_tree)
    V = N.n('ShaderNodeTexCoord').outputs['Generated']; x = N.n('ShaderNodeSeparateXYZ', Vector=V); z = x.outputs[2]
    s = N.n('ShaderNodeVectorMath', dict(operation='DOT_PRODUCT'), i0=V, i1=tuple(direction(SUN_AZ, 1))).outputs['Value']; near = N.math('POWER', N.math('MULTIPLY', N.math('ADD', s, 1.), .5), 2.2)
    hor = N.mix(near, (.47, .36, .40), (1.35, .72, .33)); low = N.mix(near, (.40, .35, .45), (.80, .55, .40)); mid = N.mix(near, (.20, .26, .43), (.34, .38, .50)); top = (.060, .115, .265)
    c = N.mix(N.ramp(z, .0, .10), hor, low); c = N.mix(N.ramp(z, .06, .30), c, mid); c = N.mix(N.ramp(z, .25, .95), c, top)
    # thin high cloud, seen at a slant
    pz = N.math('ADD', N.math('MAXIMUM', z, 0.), .10); cv = N.n('ShaderNodeCombineXYZ', X=N.math('DIVIDE', x.outputs[0], pz), Y=N.math('MULTIPLY', N.math('DIVIDE', x.outputs[1], pz), 2.6), Z=.3)
    n1 = N.n('ShaderNodeTexNoise', Vector=cv, Scale=.55, Detail=9, Roughness=.58, Distortion=.7).outputs[0]
    cl = N.math('MULTIPLY', N.ramp(n1, .50, .76), N.ramp(z, .015, .14)); c = N.mix(N.math('MULTIPLY', cl, .75), c, N.mix(near, (.62, .45, .43), (1.5, .86, .50)))
    c = N.mix(N.ramp(z, -.02, .0), (.12, .08, .05), c)
    N.n('ShaderNodeOutputWorld', Surface=N.n('ShaderNodeBackground', Color=c, Strength=.80))
    l = bpy.data.lights.new('Sun', 'SUN'); l.energy = 6.; l.color = (1, .74, .50); l.angle = math.radians(.9); o = link('Sun', l); o.rotation_euler = direction(SUN_AZ, SUN_EL).to_track_quat('Z', 'Y').to_euler()
    # the Moon: a real ball lit from the Sun's side, so its phase is right; drawn larger than life, as films do
    m, N = material('Moon'); P = N.n('ShaderNodeTexCoord').outputs['Object']; n = N.n('ShaderNodeTexNoise', Vector=P, Scale=1.5, Detail=7, Roughness=.55).outputs[0]; n2 = N.n('ShaderNodeTexNoise', Vector=P, Scale=9, Detail=6).outputs[0]
    nr = N.n('ShaderNodeNewGeometry').outputs['Normal']; ds = N.n('ShaderNodeVectorMath', dict(operation='DOT_PRODUCT'), i0=nr, i1=tuple(direction(SUN_AZ + 8, 4))).outputs['Value']
    a = N.math('MULTIPLY', N.ramp(n, .40, .60, 1., .60), N.math('ADD', .82, N.math('MULTIPLY', n2, .36))); lit = N.math('MULTIPLY', N.math('POWER', N.math('MAXIMUM', ds, 0.), .75), a)
    e = N.n('ShaderNodeEmission', Color=(1., .95, .86, 1), Strength=N.math('MULTIPLY', lit, 1.35)); fill = N.n('ShaderNodeAddShader', i0=e, i1=N.n('ShaderNodeBsdfTransparent')); N.n('ShaderNodeOutputMaterial', Surface=fill)
    import bmesh
    b = bmesh.new(); D = 3000.; bmesh.ops.create_uvsphere(b, u_segments=64, v_segments=32, radius=D * math.tan(math.radians(moon_deg / 2))); me = bpy.data.meshes.new('Moon'); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(m)
    o = link('Moon', me); o.location = direction(moon_az, moon_el) * D; o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    return o


def build(seed=5, clear=1.7, wind=.42, density=1.):
    rng = np.random.default_rng(seed); g = m_ground(); sky()
    # ground: fine near the hunter, coarse far away
    q = np.linspace(-1, 1, 361); ax = np.sign(q) * (np.abs(q) * 5 + (np.abs(q) ** 6) * 1500); X, Y = np.meshgrid(ax, ax); Z = ground_z(X, Y); n = len(q); i = np.arange(n * n).reshape(n, n)
    f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); o = link('Ground', mesh('Ground', np.c_[X.ravel(), Y.ravel(), Z.ravel()], f, g))
    o.visible_shadow = True
    dry = m_leafy('DryGrass', (.40, .275, .115), (.56, .42, .20)); old = m_leafy('OldGrass', (.27, .20, .105), (.40, .32, .16))
    kinds = [tuft(rng, int(rng.integers(55, 100)), h, sp, dry if k % 3 else old, f'tuft{k}') for k, (h, sp) in enumerate([(.55, .30), (.42, .26), (.72, .34), (.34, .28), (.62, .30), (.26, .26), (.85, .34), (.48, .36), (.18, .22), (.13, .20)])]
    P, S, K = [], [], []
    for r0, r1, dens, grow, ks in ((0, 9, 26, 1., None), (9, 28, 9, 1.05, None), (28, 75, 4.2, 1.25, None), (75, 230, 1.5, 1.9, None)):
        cnt = int(math.pi * (r1 ** 2 - r0 ** 2) * dens * density); r = np.sqrt(rng.uniform(r0 ** 2, r1 ** 2, cnt)); a = rng.random(cnt) * 6.283; x, y = r * np.cos(a), r * np.sin(a)
        field = np.sin(x * .9 + 2 * np.sin(y * .37)) * np.sin(y * .8 + 1.7 * np.sin(x * .31)) + .5 * np.sin(x * 2.7 + y * 1.9)
        d = smooth(clear * .55, clear * 2.6, np.hypot(x * 1.15, (y + .7) * .72)); keep = rng.random(cnt) < d * np.clip(.62 + .55 * field, .10 if r0 < 9 else .3, 1)
        x, y, d = x[keep], y[keep], d[keep]; tall = np.clip(d * (.65 + .45 * np.sin(x * .33 + 1) * np.sin(y * .29)), 0, 1)
        k = np.where(rng.random(len(x)) < .30 + .65 * (1 - tall), rng.choice([5, 8, 9, 3], len(x)), rng.choice([0, 1, 2, 4, 6, 7], len(x)))
        P.append(np.c_[x, y, ground_z(x, y) + .012]); S.append(grow * rng.uniform(.7, 1.25, len(x)) * (.55 + .45 * d)); K.append(k)
    P, S, K = map(np.concatenate, (P, S, K)); R = np.c_[rng.normal(0, .10, (len(P), 2)), rng.random(len(P)) * 6.283]
    scatter('Grass', kinds, P, R, S, K, wind); print('GRASS tufts', len(P))
    rk = m_rock(); st = [stone(rng, f'stone{k}', rk) for k in range(7)]
    r = np.sqrt(rng.uniform(.05, 30 ** 2, 5200)) * rng.random(5200) ** .5; a = rng.random(5200) * 6.283; x, y = r * np.cos(a), r * np.sin(a); s = .0045 + .030 * rng.random(5200) ** 7 + .30 * (rng.random(5200) < .006) * (r > 5) * rng.random(5200)
    scatter('Stones', st, np.c_[x, y, ground_z(x, y) + s * .15 + .010], rng.normal(0, .5, (5200, 3)) + np.c_[np.zeros((5200, 2)), a * 3], s, rng.integers(0, 7, 5200))
    bark = m_leafy('Bark', (.115, .085, .060), (.17, .13, .095), .0); leaf = m_leafy('AcaciaLeaf', (.085, .095, .032), (.15, .145, .050), .40)
    T = [acacia(np.random.default_rng(seed + 20 + k), f'acacia{k}', bark, leaf, h) for k, h in enumerate((7.2, 6.0, 8.4))]
    spots = [(-9, 34, 0, 1.), (17, 52, 1, 1.1), (-34, 62, 2, 1.), (6, 95, 2, 1.), (48, 80, 0, 1.2), (-62, 110, 1, 1.4), (30, 150, 0, 1.3), (-22, 170, 2, 1.2), (95, 130, 1, 1.4), (-120, 190, 0, 1.6), (70, 240, 2, 1.5), (-60, 280, 1, 1.7), (15, 300, 0, 1.6), (-150, 60, 2, 1.1), (130, 40, 0, 1.2),
             (-40, -70, 1, 1.1), (35, -95, 2, 1.1), (-90, -140, 0, 1.3), (80, -190, 1, 1.5), (-15, -210, 2, 1.4), (150, -90, 0, 1.4)]
    for k, (x, y, t, s) in enumerate(spots):
        for m in T[t]:
            o = link(f'{m.name}.{k}', m); o.location = (x, y, float(ground_z(x, y))); o.rotation_euler[2] = k * 2.1; o.scale = (s,) * 3
    # far hills in three layers
    hm, N = material('Hills'); P_ = N.n('ShaderNodeNewGeometry').outputs['Position']; c = N.mix(N.n('ShaderNodeTexNoise', Vector=P_, Scale=.02, Detail=8).outputs[0], (.10, .085, .05), (.22, .17, .10)); N.n('ShaderNodeOutputMaterial', Surface=hazed(N, N.n('ShaderNodeBsdfDiffuse', Color=c), 900.))
    for lay, (D, H) in enumerate(((750, 34), (1100, 78), (1450, 150))):
        t = np.linspace(0, 6.2832, 721); prof = sum(np.sin(t * k + ph) * a_ for k, ph, a_ in zip((3, 7, 13, 29, 61, 120), rng.random(6) * 6, (.5, .3, .2, .10, .05, .025))); prof = H * np.clip(.45 + .55 * prof, .05, 1.3)
        rows = [(D - 220 * u, prof * (1 - u) ** 1.4 * (1 + .12 * np.sin(t * 47 + u * 9) * (u > 0)) - 6 * u) for u in np.linspace(0, 1, 7)]
        v = np.concatenate([np.c_[r_ * np.cos(t), r_ * np.sin(t), z_] for r_, z_ in rows]); i = np.arange(len(v)).reshape(7, -1); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); link(f'Hills{lay}', mesh(f'Hills{lay}', v, f, hm))


def sit(v, x, y):
    return Vector((x, y, float(ground_z(x, y)) + v))
