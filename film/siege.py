"""Around 1450: a volley of arrows over an army storming a castle. Everything travels towards +Y."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Quaternion, Euler
from caveman_look import Nodes, material, link, smooth
import savanna
from savanna import mesh, scatter, hazed, ground_z
import astronaut as A

rng = np.random.default_rng(41); REACH = 1000.


def ground(x, y): return .35 * np.sin(np.asarray(x) * .05 + 1) * np.cos(np.asarray(y) * .043) + .10 * np.sin(np.asarray(x) * .31) * np.sin(np.asarray(y) * .27) + 5.5 * smooth(96, 118, np.asarray(y, float))


def merge(name, parts, mats, sm=True):
    """parts: (vertices, faces, material index)"""
    V, F, M, o = [], [], [], 0
    for v, f, k in parts: V.append(np.asarray(v, float)); F += [tuple(int(i) + o for i in q) for q in f]; M += [k] * len(f); o += len(v)
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(map(float, p)) for p in np.concatenate(V)], [], F); [m.materials.append(x) for x in mats]; m.polygons.foreach_set('material_index', M); m.polygons.foreach_set('use_smooth', [sm] * len(F)); m.update(); return m


def box(c, s, rot=0.):
    c, s = np.array(c, float), np.array(s, float) / 2; v = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * s; q, w = math.cos(rot), math.sin(rot); v = np.c_[v[:, 0] * q - v[:, 1] * w, v[:, 0] * w + v[:, 1] * q, v[:, 2]] + c; return v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


# ---------------------------------------------------------------- materials
def m_plain(name, col, rough=.8, metal=0., var=.25, reach=1000., bump=.4, scale=6.):
    m, N = material(name); P = N.n('ShaderNodeTexCoord').outputs['Object']; n = N.n('ShaderNodeTexNoise', Vector=P, Scale=scale, Detail=8, Roughness=.65).outputs[0]; r = N.n('ShaderNodeObjectInfo').outputs['Random']
    c = N.mix(N.ramp(n, .3, .7), tuple(v * (1 - var) for v in col), tuple(min(1, v * (1 + var)) for v in col)); c = N.mix(N.math('MULTIPLY', r, .35), c, tuple(v * .5 for v in col)); p = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=rough, Metallic=metal, Normal=N.n('ShaderNodeBump', Height=n, Strength=bump, Distance=.02)); N.n('ShaderNodeOutputMaterial', Surface=hazed(N, p, reach)); return m


def m_coat():
    m, N = material('Coat'); r = N.n('ShaderNodeObjectInfo').outputs['Random']; g = N.n('ShaderNodeValToRGB', Fac=r).outputs; e = N.t.nodes[-1].color_ramp; e.interpolation = 'CONSTANT'
    cols = [(.19, .030, .022), (.24, .17, .10), (.13, .105, .075), (.26, .205, .13), (.035, .055, .12), (.20, .035, .025), (.31, .27, .20), (.09, .075, .055), (.22, .16, .05)]; e.elements[0].color = (*cols[0], 1); e.elements[1].position = 1 / 9; e.elements[1].color = (*cols[1], 1)
    for k in range(2, 9): e.elements.new(k / 9).color = (*cols[k], 1)
    P = N.n('ShaderNodeTexCoord').outputs['Object']; n = N.n('ShaderNodeTexNoise', Vector=P, Scale=7, Detail=6).outputs[0]; z = N.n('ShaderNodeSeparateXYZ', Vector=P).outputs[2]; c = N.mix(N.math('MULTIPLY', N.ramp(n, .4, .7), .5), g[0], (.07, .05, .035)); c = N.mix(N.ramp(z, .1, .7, .75, 0), c, (.075, .055, .04)); N.n('ShaderNodeOutputMaterial', Surface=hazed(N, N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.9, Normal=N.n('ShaderNodeBump', Height=n, Strength=.6, Distance=.03)), REACH)); return m


def m_stone():
    m, N = material('CastleStone'); P = N.n('ShaderNodeNewGeometry').outputs['Position']; nr = N.n('ShaderNodeSeparateXYZ', Vector=N.n('ShaderNodeNewGeometry').outputs['True Normal']); x = N.n('ShaderNodeSeparateXYZ', Vector=P); along = N.math('ADD', x.outputs[0], N.math('MULTIPLY', x.outputs[1], .83)); uv = N.n('ShaderNodeCombineXYZ', X=along, Y=x.outputs[2], Z=0.); wob = N.n('ShaderNodeTexNoise', Vector=P, Scale=1.4, Detail=4)
    uv2 = N.n('ShaderNodeVectorMath', dict(operation='ADD'), i0=uv, i1=N.n('ShaderNodeVectorMath', dict(operation='SCALE'), i0=wob.outputs[1], Scale=.16).outputs[0]).outputs[0]; b = N.n('ShaderNodeTexBrick', dict(offset=.5, squash=.8, squash_frequency=3), Vector=uv2, Color1=(.27, .235, .185, 1), Color2=(.38, .335, .27, 1), Mortar=(.13, .11, .085, 1), Scale=1., Mortar_Size=.028, Mortar_Smooth=.5, Brick_Width=.95, Row_Height=.42)
    n = N.n('ShaderNodeTexNoise', Vector=P, Scale=.35, Detail=9, Roughness=.62).outputs[0]; f = N.n('ShaderNodeTexNoise', Vector=P, Scale=9, Detail=9, Roughness=.68).outputs[0]; st = N.n('ShaderNodeTexNoise', Vector=N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=P, i1=(1.6, 1.6, .10)).outputs[0], Scale=1., Detail=6).outputs[0]
    c = N.mix(N.math('MULTIPLY', N.ramp(n, .35, .7), .6), b.outputs[0], (.20, .165, .12)); c = N.mix(N.math('MULTIPLY', N.ramp(st, .48, .72), .65), c, (.085, .075, .06)); c = N.mix(N.math('MULTIPLY', N.ramp(f, .5, .75), .35), c, (.45, .41, .34)); h = N.math('ADD', N.math('MULTIPLY', b.outputs[1], -1.), N.math('MULTIPLY', f, .9)); N.n('ShaderNodeOutputMaterial', Surface=hazed(N, N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.95, Normal=N.n('ShaderNodeBump', Height=h, Strength=.9, Distance=.06)), REACH)); return m


def m_field():
    m, N = material('Field'); P = N.n('ShaderNodeNewGeometry').outputs['Position']; a = N.n('ShaderNodeTexNoise', Vector=P, Scale=.06, Detail=8, Roughness=.6).outputs[0]; b = N.n('ShaderNodeTexNoise', Vector=P, Scale=.9, Detail=10, Roughness=.68).outputs[0]; x = N.n('ShaderNodeSeparateXYZ', Vector=P)
    lane = N.math('ADD', N.math('ABSOLUTE', N.math('SUBTRACT', N.math('FRACT', N.math('ADD', N.math('MULTIPLY', x.outputs[0], .085), N.math('MULTIPLY', a, .8))), .5)), N.math('MULTIPLY', b, .45)); mud = N.mix(N.ramp(b, .3, .7), (.085, .058, .036), (.155, .112, .072)); grass = N.mix(b, (.085, .088, .032), (.175, .165, .070)); c = N.mix(N.ramp(lane, .42, .56), mud, grass); c = N.mix(N.ramp(x.outputs[1], 60, 104), c, mud)
    N.n('ShaderNodeOutputMaterial', Surface=hazed(N, N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.95, Normal=N.n('ShaderNodeBump', Height=b, Strength=1., Distance=.25)), REACH)); return m


# ---------------------------------------------------------------- arrow
def arrow():
    """War arrow, seen from a hand's breadth away: ash shaft, iron bodkin, goose feathers, thread binding. Points to +Y."""
    wd, N = material('Ash'); P = N.n('ShaderNodeTexCoord').outputs['Object']; g = N.n('ShaderNodeTexNoise', Vector=N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=P, i1=(900, 14, 900)).outputs[0], Scale=1., Detail=6, Roughness=.6).outputs[0]; d = N.n('ShaderNodeTexNoise', Vector=P, Scale=28, Detail=6).outputs[0]
    c = N.mix(N.ramp(g, .3, .7), (.27, .150, .068), (.46, .30, .160)); c = N.mix(N.math('MULTIPLY', N.ramp(d, .5, .75), .55), c, (.10, .055, .03)); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.55, Normal=N.n('ShaderNodeBump', Height=g, Strength=.35, Distance=.0006)))
    ir, N = material('Iron'); P = N.n('ShaderNodeTexCoord').outputs['Object']; n = N.n('ShaderNodeTexNoise', Vector=P, Scale=130, Detail=8, Roughness=.7).outputs[0]; r = N.ramp(n, .48, .66); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeBsdfPrincipled', Base_Color=N.mix(r, (.30, .295, .29), (.16, .065, .03)), Metallic=N.math('SUBTRACT', 1., N.math('MULTIPLY', r, .8)), Roughness=N.math('ADD', .32, N.math('MULTIPLY', r, .4)), Normal=N.n('ShaderNodeBump', Height=n, Strength=.5, Distance=.0012)))
    fe, N = material('Goose'); al = N.attr('along').outputs['Fac']; c = N.mix(al, (.52, .49, .44), (.20, .185, .17)); s = N.n('ShaderNodeMixShader', i0=.40, i1=N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.6), i2=N.n('ShaderNodeBsdfTranslucent', Color=c)); N.n('ShaderNodeOutputMaterial', Surface=s); th = m_plain('Thread', (.30, .045, .03), .7, 0., .2, 1e6, .2, 200.)
    y = np.linspace(-.39, .36, 40); R = np.interp(y, (-.39, -.375, .30, .36), (.0050, .0047, .0050, .0044)); parts = [(*A.tube(np.c_[y * 0, y, y * 0], R, 20), 0)]
    sq = np.array([[.012, .345], [.0068, .372], [.0052, .39], [.0078, .405], [.0056, .43], [.0004, .485]]); v = np.concatenate([[[math.cos(a) * r, yy, math.sin(a) * r] for a in np.arange(4) * math.pi / 2] for r, yy in sq[1:]]); parts.append((v, [(i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) * 4 + (j + 1) % 4, (i + 1) * 4 + j) for i in range(4) for j in range(4)], 1)); yy = np.linspace(.325, .376, 8); parts.append((*A.tube(np.c_[yy * 0, yy, yy * 0], np.linspace(.0062, .0070, 8), 18), 1))
    for a, b in ((-.352, -.343), (-.190, -.178)): q = np.linspace(a, b, 60); parts.append((*A.tube(np.c_[q * 0, q, q * 0], .0052 + .0004 * np.abs(np.sin(np.arange(60) * 1.3)), 16), 3))
    al, k0 = [0.] * sum(len(p[0]) for p in parts), 0
    for k in range(3):
        a = k * 2.0944 + .5; o = np.array([math.cos(a), 0, math.sin(a)]); s = np.array([-math.sin(a), 0, math.cos(a)]); V, F = [], []; r2 = np.random.default_rng(k); n = 170; gap = set(r2.integers(10, n - 8, 5))
        for i in range(n):
            u = i / n; h = .021 * min(1, (u * 3.0) ** .7) * (1 - max(0, u - .86) / .14 * .8) * (1 + .05 * r2.normal()); yb = -.190 - .150 * u; sl = .55 if i not in gap else .30; w = .00062; L = 5; b0 = len(V); bend = .0022 * math.sin(u * 5 + k) + r2.normal(0, .00035)
            for j in range(L + 1): t = j / L; p = o * (.0046 + h * t) + np.array([0, yb - h * sl * t ** 1.2, 0]) + s * bend * t ** 1.6; V += [p + [0, w, 0], p - [0, w, 0]]; al += [t, t]
            F += [(b0 + 2 * j, b0 + 2 * j + 1, b0 + 2 * j + 3, b0 + 2 * j + 2) for j in range(L)]
        parts.append((V, F, 2)); q = np.linspace(-.342, -.186, 20); parts.append((*A.tube(np.outer(np.ones(20), o * .0052) + np.c_[q * 0, q, q * 0], np.linspace(.0012, .0006, 20), 6), 2)); al += [0.] * 120
    m = merge('Arrow', parts, [wd, ir, fe, th]); m.attributes.new('along', 'FLOAT', 'POINT').data.foreach_set('value', np.array(al, np.float32)); return m


# ---------------------------------------------------------------- people
def soldiers(body_file):
    """Real body proportions, posed, thinned to what a high camera can see, then armed. Facing +Y."""
    with bpy.data.libraries.load(body_file) as (src, dst): dst.objects = [n for n in src.objects if n in ('Caveman', 'Caveman.rig')]
    sc = bpy.context.scene; h, rig = bpy.data.objects['Caveman'], bpy.data.objects['Caveman.rig']; sc.collection.objects.link(h); sc.collection.objects.link(rig); rig.animation_data_clear(); rig.data.pose_position = 'POSE'
    if h.data.shape_keys: h.shape_key_clear()
    mats = [m_coat(), m_plain('Skin2', (.33, .19, .125), .6), m_plain('Hose', (.10, .075, .055), .9), m_plain('Steel', (.42, .42, .42), .38, 1., .3, REACH, .3, 14.), m_plain('Wood', (.16, .10, .06), .8), m_plain('ShieldPaint', (.33, .06, .035), .7, 0., .35), m_plain('Mail', (.17, .17, .175), .5, .8, .3, REACH, 1., 60.)]
    dg = lambda **k: k; P = {'march': dg(thigh_l=(-34, 0, 0), calf_l=(38, 0, 0), thigh_r=(22, 0, 0), calf_r=(16, 0, 0), upperarm_r=(-30, -30, 0), lowerarm_r=(-62, 0, 0), upperarm_l=(-36, 34, 0), lowerarm_l=(-55, 0, 30), spine_01=(6, 0, 0)), 'charge': dg(thigh_l=(-62, 0, 0), calf_l=(66, 0, 0), thigh_r=(34, 0, 0), calf_r=(34, 0, 0), upperarm_r=(-150, -10, 0), lowerarm_r=(-40, 0, 0), upperarm_l=(-52, 34, 0), lowerarm_l=(-60, 0, 30), spine_01=(18, 0, 0)), 'archer': dg(thigh_l=(-14, 6, 0), thigh_r=(12, -6, 0), upperarm_l=(-88, 36, 0), lowerarm_l=(-4, 0, 0), upperarm_r=(-84, -50, -40), lowerarm_r=(-30, 0, -100), spine_01=(-14, 0, -18)), 'stand': dg(upperarm_r=(-18, -32, 0), lowerarm_r=(-70, 0, 0), upperarm_l=(-10, 36, 0), lowerarm_l=(-50, 0, 30))}
    rest = np.zeros(len(h.data.vertices) * 3, np.float32); h.data.attributes['rest'].data.foreach_get('vector', rest); rest = rest.reshape(-1, 3); out = []
    for nm, pose in P.items():
        for b in rig.pose.bones: b.matrix_basis.identity(); b.rotation_mode = 'QUATERNION'
        for bn, e in pose.items(): m = rig.data.bones[bn].matrix_local.to_quaternion(); rig.pose.bones[bn].rotation_quaternion = m.inverted() @ Euler([math.radians(v) for v in e], 'XYZ').to_quaternion() @ m
        bpy.context.view_layer.update(); e = h.evaluated_get(bpy.context.evaluated_depsgraph_get()); bm = bmesh.new(); bm.from_mesh(e.data); r = rest; bm.verts.ensure_lookup_table(); bm.normal_update(); lay = bm.verts.layers.float.new('k')
        for v in bm.verts:
            p = r[v.index]; cloth = p[2] < 1.47 and abs(p[0]) < .43 and p[2] > .10; v.co += v.normal * (.028 if cloth and p[2] > .80 else .012 if cloth else 0); v[lay] = 1. if cloth else 0.
        me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free(); me.materials.clear(); [me.materials.append(x) for x in mats]
        for f in me.polygons: p = r[list(f.vertices)].mean(0); f.material_index = 1 if (p[2] > 1.50 and p[1] < -.06 and p[2] < 1.66) or (abs(p[0]) > .47 and p[2] > .8) else 6 if p[2] > 1.44 else 0 if p[2] > .80 else 2
        o = link('tmp', me); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = .22; bpy.context.view_layer.update(); lo = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
        W = lambda b: np.array(rig.matrix_world @ rig.pose.bones[b].head); H, hr, hl, pl = W('head'), W('hand_r'), W('hand_l'), W('pelvis'); parts = []
        c = H + [0, -.02, .10]; parts.append((*A.tube([c + [0, 0, z] for z in (-.02, .01, .015, .06, .11, .14, .150)], [.185, .165, .118, .112, .085, .045, .004], 18), 3))                      # kettle hat
        k = 22; q = np.arange(k) / k * 6.283; rows = [np.c_[pl[0] + np.cos(q) * r_, pl[1] + np.sin(q) * r_ * .82, np.full(k, pl[2] + z) + .02 * np.sin(q * 5 + z * 9)] for z, r_ in ((.16, .185), (.06, .205), (-.10, .245), (-.26, .285), (-.40, .315))]; parts.append((np.concatenate(rows), [(i * k + j, (i + 1) * k + j, (i + 1) * k + (j + 1) % k, i * k + (j + 1) % k) for i in range(4) for j in range(k)], 0))
        if nm in ('march', 'stand'):
            t = np.array([.05, .06, 1]); t /= np.linalg.norm(t); parts += [(*A.tube([hr - t * 1.0, hr + t * 1.75], [.014, .011], 7), 4), (*A.tube([hr + t * 1.72, hr + t * 1.80, hr + t * 2.02], [.012, .034, .001], 6), 3)]
        if nm == 'charge': t = np.array([.1, -.55, .83]); t /= np.linalg.norm(t); parts += [(*box(hr + t * .10, (.17, .022, .022)), 3), (*A.tube([hr - t * .08, hr + t * .85, hr + t * .95], [.020, .017, .002], 5, True, (1, .25)), 3)]
        if nm == 'archer':
            a = np.linspace(-1.05, 1.05, 16); parts.append((*A.tube([hl + [0, .30 * (1 - math.cos(v)) * 1.1, .92 * math.sin(v)] for v in a], .013 * np.cos(a * .8), 7), 4)); parts.append((*A.tube([hl + [0, .30 * (1 - math.cos(1.05)) * 1.1, .92 * math.sin(1.05)], hr, hl + [0, .30 * (1 - math.cos(1.05)) * 1.1, -.92 * math.sin(1.05)]], [.0025] * 3, 4), 4)); parts.append((*A.tube([hr, hl + [0, -.10, 0]], [.005, .005], 5), 4))
        else:
            c = hl + [.01, -.09, -.05]; pts = [(0, .42), (.17, .41), (.265, .37), (.265, .02), (.22, -.17), (.12, -.33), (0, -.43)]; pts = pts + [(-x, z) for x, z in pts[1:-1][::-1]]; f = np.array([[x, -.055 + .55 * x * x, z] for x, z in pts]) + c; bk = f + [0, .018, 0]; n = len(pts); parts.append((np.concatenate([f, bk, [c + [0, -.060, 0]]]), [(i, (i + 1) % n, 2 * n) for i in range(n)] + [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)] + [tuple(range(n, 2 * n))], 5))
        ex = merge(nm + 'x', parts, mats); b = bmesh.new(); b.from_mesh(lo); b.from_mesh(ex); bmesh.ops.rotate(b, verts=b.verts, cent=(0, 0, 0), matrix=Quaternion((0, 0, 1), math.pi).to_matrix()); fin = bpy.data.meshes.new('S_' + nm); b.to_mesh(fin); b.free(); [fin.materials.append(x) for x in mats]; fin.polygons.foreach_set('use_smooth', [True] * len(fin.polygons)); out.append(fin)
    bpy.data.objects.remove(h); bpy.data.objects.remove(rig); print('SOLDIERS', [len(m.polygons) for m in out]); return out


def marching(o, speed):
    """Everyone in the cloud walks towards +Y, each with his own step."""
    g = o.modifiers['scatter'].node_group; n = g.nodes.new; L = g.links.new; ip = next(x for x in g.nodes if x.bl_idname == 'GeometryNodeInstanceOnPoints'); src = ip.inputs['Points'].links[0].from_socket; sp = n('GeometryNodeSetPosition'); L(src, sp.inputs[0]); T = n('GeometryNodeInputSceneTime').outputs['Seconds']
    ix = n('GeometryNodeInputIndex').outputs[0]; r = n('FunctionNodeRandomValue'); L(ix, r.inputs['ID']); m = lambda op, a, b=0.: (lambda x: (setattr(x, 'operation', op), [L(v, x.inputs[i]) if isinstance(v, bpy.types.NodeSocket) else setattr(x.inputs[i], 'default_value', v) for i, v in enumerate((a, b))], x.outputs[0])[2])(n('ShaderNodeMath')); rv = next(s for s in r.outputs if s.enabled); y = m('MULTIPLY', T, m('ADD', speed * .8, m('MULTIPLY', rv, speed * .4))); z = m('MULTIPLY', m('ABSOLUTE', m('SINE', m('ADD', m('MULTIPLY', T, 5.5), m('MULTIPLY', rv, 20.)))), .045)
    c = n('ShaderNodeCombineXYZ'); L(y, c.inputs[1]); L(z, c.inputs[2]); L(c.outputs[0], sp.inputs['Offset']); L(sp.outputs[0], ip.inputs['Points'])


def army(kinds):
    P, K, R = [], [], []
    for bx, by, nx, ny, k, gap in [(-34, 14, 16, 9, 2, 1.25), (-9, 10, 15, 8, 2, 1.25), (17, 13, 17, 9, 2, 1.25), (44, 18, 14, 8, 2, 1.25), (-52, 38, 15, 10, 0, 1.0), (-24, 36, 18, 11, 0, 1.0), (4, 38, 17, 11, 0, 1.0), (30, 36, 18, 11, 0, 1.0), (58, 44, 14, 10, 0, 1.0), (-40, 62, 16, 10, 0, 1.05), (-12, 64, 17, 10, 0, 1.05), (17, 62, 18, 10, 0, 1.05), (45, 66, 16, 9, 0, 1.05)]:
        X, Y = np.meshgrid(np.arange(nx) * gap, np.arange(ny) * gap * 1.15); n = X.size; keep = rng.random(n) < .94; x = (X.ravel() + bx - nx * gap / 2 + rng.normal(0, .14, n))[keep]; y = (Y.ravel() + by + rng.normal(0, .16, n))[keep]; P.append(np.c_[x, y]); K.append(np.where(rng.random(len(x)) < .08, 3, k)); R.append(rng.normal(0, .10, len(x)))
    n = 950; x = rng.normal(0, 27, n); y = 76 + 21 * rng.random(n) ** .8; P.append(np.c_[x, y]); K.append(np.where(rng.random(n) < .75, 1, 0)); R.append(rng.normal(0, .35, n)); n = 420; x = rng.uniform(-46, 46, n); P.append(np.c_[x, 97 + 18 * rng.random(n) ** 1.3]); K.append(np.where(rng.random(n) < .8, 1, 2)); R.append(rng.normal(0, .4, n)); P, K, R = map(np.concatenate, (P, K, R)); z = ground(P[:, 0], P[:, 1]); o = scatter('Army', kinds, np.c_[P, z], np.c_[R * 0, R * 0, R], rng.uniform(.94, 1.06, len(P)), K); marching(o, .75); print('ARMY', len(P)); return o


# ---------------------------------------------------------------- castle and engines
def castle(y0=121.):
    st = m_stone(); sl = m_plain('Slate', (.075, .080, .092), .6, 0., .35, REACH, .9, 3.); wd = m_plain('Timber', (.13, .085, .05), .85, 0., .4, REACH, .8, 3.); dk = m_plain('Dark', (.012, .011, .010), .9); parts = []
    def crown(cx, cy, z, half, ang, n=0):                                                  # battlements along a wall
        n = n or max(2, int(half * 2 / 2.1)); [parts.append((*box((cx + math.cos(ang) * (-half + (i + .5) * 2 * half / n), cy + math.sin(ang) * (-half + (i + .5) * 2 * half / n), z + .85), (1.25, .8, 1.7), ang), 0)) for i in range(n)]
    def wall(a, b, h, t=3.2, slit=True):
        a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); ang = math.atan2(d[1], d[0]); c = (a + b) / 2; parts.append((*box((c[0], c[1], h / 2), (L, t, h), ang), 0)); parts.append((*box((c[0], c[1], .8), (L, t + 1.6, 2.6), ang), 0)); nx, ny = math.sin(ang), -math.cos(ang); crown(c[0] + nx * (t / 2 - .4), c[1] + ny * (t / 2 - .4), h, L / 2, ang)
        if slit: [parts.append((*box((a[0] + d[0] * u + nx * t / 2, a[1] + d[1] * u + ny * t / 2, h * .58), (.22, .12, 1.5), ang), 3)) for u in np.arange(.08, .97, 7 / L)]
    def tower(x, y, r, h, roof=None):
        z = np.array([0, 2.5, 3.2, h * .55, h - 2.2, h - 1.6, h - .9, h]); rr = np.array([r * 1.18, r * 1.06, r, r * .985, r * .97, r * 1.06, r * 1.13, r * 1.13]); parts.append((*A.tube([(x, y, q) for q in z], rr, 40, True, (1, 1), (1, 0, 0)), 0)); n = int(r * 1.13 * 6.283 / 2.); [parts.append((*box((x + math.cos(a) * (r * 1.13 - .4), y + math.sin(a) * (r * 1.13 - .4), h + .8), (.8, 1.1, 1.6), a), 0)) for a in np.arange(n) / n * 6.283]
        for a in (-1.57, -2.3, -.85): [parts.append((*box((x + math.cos(a) * r * .99, y + math.sin(a) * r * .99, h * q), (.12, .22, 1.4), a), 3)) for q in (.38, .66)]
        if roof: parts.append((*A.tube([(x, y, h + .2), (x, y, h + 1.6), (x, y, h + 1.8), (x, y, h + 1.8 + roof)], [r * .80, r * .80, r * 1.04, .05], 32, True, (1, 1), (1, 0, 0)), 1)); parts.append((*A.tube([(x, y, h + 1.5 + roof), (x, y, h + 5 + roof)], [.06, .04], 6), 2))
    B = 5.2; F = y0
    wall((-78, F + 26), (-47, F + 4), 17); wall((-47, F + 4), (-13, F), 18.5); wall((13, F), (47, F + 4), 18.5); wall((47, F + 4), (80, F + 28), 17); tower(-47, F + 4, 6.2, 25, 9.5); tower(47, F + 4, 6.2, 25, 9.5); tower(-79, F + 27, 5.6, 23); tower(81, F + 29, 5.6, 23, 8); tower(-13, F - 1.5, 5.4, 24.2); tower(13, F - 1.5, 5.4, 24.2)
    parts.append((*box((0, F + 1.5, 10.8), (22, 7, 21.6)), 0)); crown(0, F - 1.6, 21.6, 9.5, 0, 8); parts.append((*box((0, F - 2.06, 5.3), (6.4, .3, 8.6)), 3)); parts.append((*box((0, F - 2.2, 10.2), (8.4, .7, 1.2)), 0)); [parts.append((*box((x, F - 2.25, 5.), (.16, .16, 8.4)), 2)) for x in np.linspace(-2.8, 2.8, 9)]; [parts.append((*box((0, F - 2.25, z), (6., .16, .16)), 2)) for z in np.linspace(1.6, 9, 8)]
    wall((-46, F + 52), (46, F + 52), 20, 3., False); tower(-24, F + 34, 7, 34, 11); tower(28, F + 46, 6, 31, 12); parts.append((*box((4, F + 40, 21), (24, 20, 42)), 0)); [crown(4 + dx, F + 40 + dy, 42, hh, a) for dx, dy, hh, a in ((0, -9.6, 12, 0), (0, 9.6, 12, 0), (-11.6, 0, 10, 1.5708), (11.6, 0, 10, 1.5708))]; [tower(4 + sx * 12, F + 40 + sy * 10, 2.6, 47, 6.5) for sx in (-1, 1) for sy in (-1, 1)]; [parts.append((*box((x, F + 29.9, z), (1.1, .25, 2.6)), 3)) for x in (-3, 4, 11) for z in (20, 30)]
    for x, h, r in ((-31, 9, 5.5), (-16, 11, 6), (33, 10, 5.5), (18, 9, 5)): parts.append((*box((x, F + 22, h / 2 + 4), (r * 1.7, 8, h + 8)), 0)); v = np.array([[-r, -5, 0], [r, -5, 0], [r, 5, 0], [-r, 5, 0], [-r, 0, 5], [r, 0, 5]]) + [x, F + 22, h + 8]; parts.append((v, [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)], 1))
    o = link('Castle', merge('Castle', parts, [st, sl, wd, dk], False)); o.location.z = 5.0; b = o.modifiers.new('b', 'BEVEL'); b.width = .07; b.segments = 1; b.limit_method = 'ANGLE'
    for x, y, h, c in ((-47, F + 4, 44, (.33, .045, .03)), (47, F + 4, 44, (.33, .045, .03)), (28, F + 46, 52, (.36, .27, .06))): cloth_flag((x, y, h), 5.2, 2.6, c)
    return o


def cloth_flag(at, L, H, col, wind=(.75, .60), speed=7.):
    """A flag that really waves (travelling wave)."""
    n, k = 40, 12; u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, k)); m = bpy.data.meshes.new('Flag'); w = np.array([*wind, 0]) / math.hypot(*wind); s = np.array([-w[1], w[0], 0]); base = np.array(at) + u.ravel()[:, None] * L * w + np.c_[u.ravel() * 0, u.ravel() * 0, -v.ravel() * H * (1 - .12 * u.ravel()) - .5 * u.ravel() ** 1.6]; i = np.arange(n * k).reshape(k, n); m.from_pydata([tuple(map(float, p)) for p in base], [], np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4).tolist()); m.polygons.foreach_set('use_smooth', [True] * len(m.polygons)); m.attributes.new('along', 'FLOAT', 'POINT').data.foreach_set('value', u.ravel().astype(np.float32)); m.materials.append(m_leaf(col)); o = link('Flag', m)
    g = bpy.data.node_groups.new('Wave', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); q = g.nodes.new; Lk = g.links.new; a = q('GeometryNodeInputNamedAttribute'); a.data_type = 'FLOAT'; a.inputs[0].default_value = 'along'; T = q('GeometryNodeInputSceneTime').outputs['Seconds']; z = q('ShaderNodeSeparateXYZ'); Lk(q('GeometryNodeInputPosition').outputs[0], z.inputs[0])
    mt = lambda op, x, y=0.: (lambda e: (setattr(e, 'operation', op), [Lk(r, e.inputs[i]) if isinstance(r, bpy.types.NodeSocket) else setattr(e.inputs[i], 'default_value', r) for i, r in enumerate((x, y))], e.outputs[0])[2])(q('ShaderNodeMath')); ph = mt('ADD', mt('SUBTRACT', mt('MULTIPLY', a.outputs[0], 9.5), mt('MULTIPLY', T, speed)), mt('MULTIPLY', z.outputs[2], .55)); am = mt('MULTIPLY', mt('SINE', ph), mt('MULTIPLY', a.outputs[0], .085 * L)); c = q('ShaderNodeVectorMath'); c.operation = 'SCALE'; c.inputs[0].default_value = tuple(s); Lk(am, c.inputs['Scale']); sp = q('GeometryNodeSetPosition'); i_, u_ = q('NodeGroupInput'), q('NodeGroupOutput'); Lk(i_.outputs[0], sp.inputs[0]); Lk(c.outputs[0], sp.inputs['Offset']); Lk(sp.outputs[0], u_.inputs[0]); o.modifiers.new('w', 'NODES').node_group = g; return o


def m_leaf(col):
    m, N = material('Cloth'); P = N.n('ShaderNodeTexCoord').outputs['Object']; n = N.n('ShaderNodeTexNoise', Vector=P, Scale=2.5, Detail=7).outputs[0]; c = N.mix(N.ramp(n, .35, .7), tuple(.6 * x for x in col), col); s = N.n('ShaderNodeMixShader', i0=.35, i1=N.n('ShaderNodeBsdfDiffuse', Color=c), i2=N.n('ShaderNodeBsdfTranslucent', Color=c)); N.n('ShaderNodeOutputMaterial', Surface=hazed(N, s, REACH)); return m


def engines():
    wd = m_plain('Beam', (.17, .115, .07), .85, 0., .4, REACH, .8, 4.); ir = m_plain('IronBand', (.10, .10, .10), .5, .8); hd = m_plain('Hide2', (.16, .11, .075), .9)
    beam = lambda a, b, r: A.tube([a, b], [r, r], 6)
    def treb(arm):
        p = []; [p.append((*beam((sx * 2.2, -4, .4), (sx * 2.2, 4.5, .4), .28), 0)) for sx in (-1, 1)]; [p.append((*beam((sx * 2.2, dy, .4), (sx * 1.5, 0, 8.2), .24), 0)) for sx in (-1, 1) for dy in (-3.4, 3.4)]; [p.append((*beam((-2.4, y, .4), (2.4, y, .4), .24), 0)) for y in (-3.6, 0, 3.8)]; p.append((*beam((-1.9, 0, 8.2), (1.9, 0, 8.2), .22), 1)); d = np.array([0, math.cos(arm), math.sin(arm)]); c = np.array([0, 0, 8.2]); p.append((*A.tube([c - d * 3.4, c + d * 10.5], [.42, .18], 8), 0)); p.append((*box(c - d * 3.4 - [0, 0, 1.6], (2.6, 2.2, 2.6)), 0)); p.append((*beam(c + d * 10.5, c + d * 10.5 + [0, 3.0, -3.6], .05), 2)); return merge('Trebuchet', p, [wd, ir, hd], False)
    for x, y, a, r in ((-46, 26, .95, .12), (38, 22, 1.45, -.08), (70, 34, .3, -.2)): o = link('Trebuchet', treb(a)); o.location = (x, y, float(ground(x, y))); o.rotation_euler[2] = r
    p = []; H = 19.
    for z in np.arange(0, H + .1, 3.8): p.append((*box((0, 0, z + .8), (5.2 - z * .06, 5.6 - z * .06, .28)), 0))
    [p.append((*beam((sx * 2.5, sy * 2.7, .3), (sx * 1.95, sy * 2.1, H + 1), .20), 0)) for sx in (-1, 1) for sy in (-1, 1)]; [p.append((*box((x, 2.75 - z * .03, z + .9), (.62, .10, 3.6)), 2)) for x in np.arange(-2.1, 2.2, .68) for z in np.arange(1.6, H - 1, 3.75)]; [p.append((*box((sx * (2.62 - z * .03), y, z + .9), (.10, .72, 3.6)), 2)) for sx in (-1, 1) for y in np.arange(-2.2, 2.3, .78) for z in np.arange(1.6, H - 1, 3.75)]; [p.append((*A.lathe([(.1, -.2), (.95, -.2), (.95, .2), (.1, .2)], np.array([sx * 2.9, sy * 1.9, .95]), (1, 0, 0), 18), 0)) for sx in (-1, 1) for sy in (-1, 1)]
    for x, y in ((-27, 99), (31, 101)): o = link('SiegeTower', merge('SiegeTower', p, [wd, ir, hd], False)); o.location = (x, y, float(ground(x, y)))
    lad = []; [lad.append((*beam((sx * .45, 0, 0), (sx * .38, 5.2, 19), .07), 0)) for sx in (-1, 1)]; [lad.append((*beam((-.44, 5.2 * t, 19 * t), (.44, 5.2 * t, 19 * t), .045), 0)) for t in np.linspace(.03, .97, 30)]; lm = merge('Ladder', lad, [wd], False)
    for x in (-40, -35.5, -20, 19, 24, 38, 42): o = link('Ladder', lm); o.location = (x, 114.8, float(ground(x, 114.8))); o.rotation_euler[2] = rng.normal(0, .06)


def trees(n=1500):
    lf = savanna.m_leafy('Oak', (.045, .058, .020), (.095, .098, .036), .3, REACH); bk = m_plain('Trunk', (.07, .05, .035), .9); K = []
    for k in range(4):
        c = rng.normal(0, 1, (16, 3)) * [1.7, 1.7, 1.2] + [0, 0, 6.2]; m = 9000; q = c[rng.integers(0, 16, m)] + rng.normal(0, 1, (m, 3)) * [1.05, 1.05, .8]; a, b = rng.normal(0, 1, (m, 3)), rng.normal(0, 1, (m, 3)); a /= np.linalg.norm(a, axis=1)[:, None]; b -= (a * b).sum(1)[:, None] * a; b /= np.linalg.norm(b, axis=1)[:, None]; L, W = .24, .15; v = np.stack([q - a * L, q + b * W, q + a * L, q - b * W], 1).reshape(-1, 3); tv, tf = A.tube([(0, 0, -.5), (.1, 0, 3), (.2, .1, 6)], [.42, .30, .14], 8); me = merge(f'oak{k}', [(v, np.arange(m * 4).reshape(-1, 4), 0), (tv, tf, 1)], [lf, bk]); me.attributes.new('along', 'FLOAT', 'POINT').data.foreach_set('value', np.r_[np.repeat(np.clip((q[:, 2] - 4) / 4.5, 0, 1), 4), np.zeros(len(tv))].astype(np.float32)); me.attributes.new('shade', 'FLOAT', 'POINT').data.foreach_set('value', np.r_[np.repeat(rng.random(m) * .4, 4), np.zeros(len(tv))].astype(np.float32)); K.append(me)
    a = rng.uniform(-1, 1, n); x = a * 420; y = 215 + rng.random(n) ** 1.3 * 420; s = np.abs(x) > 105; y = np.where(s & (rng.random(n) < .5), rng.uniform(20, 260, n), y); scatter('Forest', K, np.c_[x, y, ground(x, y) * 0 + 4], np.c_[x * 0, x * 0, rng.random(n) * 6.28], rng.uniform(.9, 1.9, n), rng.integers(0, 4, n))


def hills():
    t = np.linspace(0, 6.2832, 721); u = np.linspace(0, 1, 40); T, U_ = np.meshgrid(t, u); R = 620 + 3200 * U_; x, y = R * np.sin(T), R * np.cos(T); h = np.zeros_like(x)
    for k, (f, a) in enumerate(((1 / 700, 1.), (1 / 330, .5), (1 / 150, .22), (1 / 70, .10))): h += a * np.sin(x * f * 6.28 + 1.7 * k + 1.1 * np.sin(y * f * 4.1 + k)) * np.cos(y * f * 5.3 + 2.3 * k + 1.2 * np.sin(x * f * 3.7))
    h = (h * .5 + .62) * (18 + 210 * U_) * smooth(0, .22, U_) - 3; i = np.arange(x.size).reshape(x.shape); m, N = material('Hills'); P = N.n('ShaderNodeNewGeometry').outputs['Position']; a = N.n('ShaderNodeTexNoise', Vector=P, Scale=.012, Detail=9, Roughness=.66).outputs[0]; b = N.n('ShaderNodeTexNoise', Vector=P, Scale=.10, Detail=8, Roughness=.7).outputs[0]
    c = N.mix(N.ramp(a, .46, .52), (.14, .135, .055), (.040, .052, .022)); c = N.mix(N.math('MULTIPLY', b, .5), c, (.05, .05, .025)); N.n('ShaderNodeOutputMaterial', Surface=hazed(N, N.n('ShaderNodeBsdfDiffuse', Color=c, Normal=N.n('ShaderNodeBump', Height=b, Strength=1., Distance=6.)), REACH)); link('Hills', mesh('Hills', np.c_[x.ravel(), y.ravel(), h.ravel()], np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4), m))


MUZZLE = Vector((0, 116.9, 27.62))


def bombard():
    """The gun on the gatehouse: hooped iron barrel on a timber bed, pointing back at us (-Y)."""
    ir, N = material('GunIron'); P = N.n('ShaderNodeTexCoord').outputs['Object']; n = N.n('ShaderNodeTexNoise', Vector=P, Scale=16, Detail=9, Roughness=.7).outputs[0]; q = N.ramp(n, .42, .68); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeBsdfPrincipled', Base_Color=N.mix(q, (.085, .080, .078), (.15, .062, .03)), Metallic=N.math('SUBTRACT', 1., N.math('MULTIPLY', q, .7)), Roughness=N.math('ADD', .38, N.math('MULTIPLY', q, .35)), Normal=N.n('ShaderNodeBump', Height=n, Strength=.6, Distance=.01)))
    pr = [(.0, .0), (.155, .0), (.155, -.9), (0, -.92)]; out = [(.155, 0), (.30, .0), (.33, .05), (.33, .14), (.265, .18)]; y = .18
    for k in range(9): out += [(.265, y + .20), (.292, y + .21), (.292, y + .27), (.265, y + .28)]; y += .29
    out += [(.30, y), (.34, y + .05), (.34, y + .5), (.27, y + .62), (0, y + .64)]; bore = [(.0, .9), (.150, .9), (.155, 0)]; o = link('Bombard', merge('Bombard', [(*A.lathe(bore + out, np.zeros(3), (0, 1, 0), 40), 0), (*box((0, 1.6, -.42), (.52, 3.4, .30)), 1), (*box((-.42, 1.5, -.62), (.20, 3.0, .3)), 1), (*box((.42, 1.5, -.62), (.20, 3.0, .3)), 1)], [ir, bpy.data.materials['Beam']], True)); o.location = MUZZLE; b = o.modifiers.new('b', 'BEVEL'); b.width = .012; b.segments = 2; b.limit_method = 'ANGLE'; return o


def defenders(kinds, F=121.):
    P = [(x, F - .6 + abs(x) * .085, 23.5) for x in np.arange(-45, -18, 1.9)] + [(x, F - .6 + abs(x) * .085, 23.5) for x in np.arange(19, 45, 1.9)] + [(x, F + rng.uniform(-.2, 2.2), 26.6) for x in (-8.3, -6.1, -4.2, -1.7, 1.75, 3.9, 6.2, 8.1)]
    P = np.array(P); n = len(P); P[:, :2] += rng.normal(0, .12, (n, 2)); k = np.where(rng.random(n) < .65, 2, 3); scatter('Defenders', kinds, P, np.c_[np.zeros((n, 2)), math.pi + rng.normal(0, .25, n)], rng.uniform(.95, 1.05, n), k)


def flight(path, n=700):
    """The rest of the volley. path(t) -> place; everyone keeps his place in the air and drifts a little."""
    ar = bpy.data.meshes['Arrow']; e = bpy.data.objects.new('Volley', None); bpy.context.scene.collection.objects.link(e); x = rng.normal(0, 13, n); y = rng.uniform(-3, 46, n); z = rng.normal(-1.5, 4.2, n); near = (np.abs(x) < 1.1) & (np.abs(z) < 1.1); x[near] += np.sign(x[near] + .01) * 1.6
    o = scatter('Volley', [ar], np.c_[x, y, z], np.c_[-.12 - .004 * y + rng.normal(0, .012, n), rng.random(n) * 6.28, rng.normal(0, .014, n)], np.ones(n), np.zeros(n, int)); o.parent = e; return e


def build(body_file):
    savanna.HAZE[:] = [(.44, .36, .37), (1.15, .70, .38), .62]
    q = np.linspace(-1, 1, 260); ax = np.sign(q) * (np.abs(q) * 90 + np.abs(q) ** 4 * 1100); X, Y = np.meshgrid(ax, ax + 70); i = np.arange(X.size).reshape(X.shape); link('Field', mesh('Field', np.c_[X.ravel(), Y.ravel(), ground(X, Y).ravel()], np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), m_field()))
    K = soldiers(body_file); army(K); castle(); engines(); trees(); hills(); bombard(); defenders(K)
