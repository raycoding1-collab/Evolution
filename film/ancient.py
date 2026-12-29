"""Five thousand years ago, all at once: wheat, standing stones, a pyramid half built, men hauling blocks, chariots. Everything travels towards -Y."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Quaternion, Euler
from caveman_look import Nodes, material, link, smooth
import savanna, beasts
from savanna import mesh, scatter, hazed, tuft, m_leafy, m_rock
from siege import merge, box, m_plain
import astronaut as A

rng = np.random.default_rng(90); REACH = 900.


def ground(x, y): x, y = np.asarray(x, float), np.asarray(y, float); return .10 * np.sin(x * .21 + 1) * np.cos(y * .17) + .9 * np.sin(x * .017 + .5) * np.sin(y * .013) * smooth(30, 160, np.hypot(x, y))


# ---------------------------------------------------------------- land
def m_land():
    """Ploughed strips and stubble near by, sand towards the desert."""
    m, N = material('Land'); P = N.n('ShaderNodeNewGeometry').outputs['Position']; x = N.n('ShaderNodeSeparateXYZ', Vector=P); a = N.n('ShaderNodeTexNoise', Vector=P, Scale=.045, Detail=6).outputs[0]; b = N.n('ShaderNodeTexNoise', Vector=P, Scale=1.6, Detail=10, Roughness=.68).outputs[0]
    cell = N.n('ShaderNodeTexBrick', dict(offset=.37, squash=1.), Vector=P, Color1=(0, 0, 0, 1), Color2=(1, 1, 1, 1), Mortar=(.5, .5, .5, 1), Scale=1., Mortar_Size=.35, Brick_Width=26., Row_Height=17.); q = N.n('ShaderNodeSeparateColor', Color=cell.outputs[0]).outputs[0]
    rows = N.math('ABSOLUTE', N.math('SINE', N.math('ADD', N.math('MULTIPLY', x.outputs[0], 5.2), N.math('MULTIPLY', b, .8)))); soil = N.mix(rows, (.075, .050, .032), (.165, .115, .072)); green = N.mix(b, (.075, .085, .022), (.17, .165, .048)); straw = N.mix(b, (.30, .20, .085), (.46, .33, .15)); c = N.mix(N.ramp(q, .30, .36), soil, green); c = N.mix(N.ramp(q, .62, .68), c, straw); c = N.mix(cell.outputs[1], c, (.16, .115, .07))
    far = N.ramp(N.math('ADD', N.math('MULTIPLY', x.outputs[1], -1.), N.math('MULTIPLY', a, 90.)), 170, 255); sand = N.mix(N.ramp(b, .3, .7), (.40, .275, .155), (.55, .40, .24)); c = N.mix(far, c, sand); road = N.ramp(N.math('ABSOLUTE', N.math('SUBTRACT', x.outputs[0], 11.)), 3.6, 2.4); c = N.mix(N.math('MULTIPLY', road, .9), c, N.mix(b, (.30, .215, .135), (.42, .31, .20)))
    N.n('ShaderNodeOutputMaterial', Surface=hazed(N, N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.95, Normal=N.n('ShaderNodeBump', Height=N.math('ADD', b, N.math('MULTIPLY', rows, .25)), Strength=1., Distance=.10)), REACH)); return m


def land():
    q = np.linspace(-1, 1, 260); ax = np.sign(q) * (np.abs(q) * 60 + np.abs(q) ** 4 * 1500); X, Y = np.meshgrid(ax, ax); i = np.arange(X.size).reshape(X.shape); link('Ground', mesh('Ground', np.c_[X.ravel(), Y.ravel(), ground(X, Y).ravel()], np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), m_land()))
    # wheat, in strips
    straw = m_leafy('Wheat', (.46, .30, .105), (.66, .48, .21), .40, REACH); green = m_leafy('YoungWheat', (.12, .14, .035), (.26, .25, .075), .45, REACH); K = [tuft(rng, int(rng.integers(26, 44)), h, .34, straw, f'wheat{k}', .85) for k, h in enumerate((1.02, .95, 1.10, .88))] + [tuft(rng, 34, h, .36, green, f'green{k}', .0) for k, h in enumerate((.42, .55))]
    P, S, C = [], [], []
    for x0, x1, y0, y1, dens, kind in ((-5.5, 5.8, -52, 36, 15., 0), (-60, -8, -46, 34, 2.6, 0), (16, 62, -30, -4, 2.2, 1), (-72, -7, -118, -50, 1.3, 1), (17, 80, -92, -36, 1.4, 0), (-6, 6, -96, -56, 5., 0), (-90, -8, -170, -122, .7, 0), (16, 90, -165, -98, .7, 1)):
        n = int((x1 - x0) * (y1 - y0) * dens); x = rng.uniform(x0, x1, n); y = rng.uniform(y0, y1, n); far = smooth(20, 90, np.hypot(x, y)); P.append(np.c_[x, y, ground(x, y) - .02]); S.append(rng.uniform(.8, 1.15, n) * (1 + .5 * far)); C.append(rng.integers(0, 4, n) if kind == 0 else rng.integers(4, 6, n))
    P, S, C = map(np.concatenate, (P, S, C)); scatter('WheatField', K, P, np.c_[rng.normal(0, .07, (len(P), 2)), rng.random(len(P)) * 6.28], S, C, .26); print('NOTE wheat', len(P))


def palm(name, h, leaf, bark):
    v, f = [], []; n = 16; bend = rng.normal(0, .10, 2); pts = np.array([[bend[0] * h * (i / n) ** 2, bend[1] * h * (i / n) ** 2, h * i / n - .2] for i in range(n + 1)]); w = merge(name + '.w', [(*A.tube(pts, [.20 - .07 * i / n + (.012 if i % 2 else 0) for i in range(n + 1)], 10), 0)], [bark]); top = pts[-1]; al, sh = [], []
    for k in range(34):
        a = rng.random() * 6.283; el = rng.uniform(-.55, 1.25); L = h * .11 + rng.uniform(1.9, 2.7); d = np.array([math.cos(a), math.sin(a), 0]); p = top.copy(); m_ = 22; q = rng.random() * .4
        for i in range(m_):
            t = i / m_; e = el - 1.7 * t * t - .25 * t; p1 = p + (d * math.cos(e) + np.array([0, 0, math.sin(e)])) * L / m_; s = np.array([-d[1], d[0], 0]); lw = .52 * math.sin(math.pi * min(1, t * .9 + .12)) ** .8
            for sg in (-1, 1): b = len(v); tip = p1 + s * sg * lw + d * .22 + np.array([0, 0, -.16 - .22 * rng.random()]); v += [p, p1 * .6 + p * .4, tip]; f.append((b, b + 1, b + 2)); al += [.4, .6, 1.]; sh += [q] * 3
            p = p1
    lm = mesh(name + '.l', v, f, leaf, False); [lm.attributes.new(nm, 'FLOAT', 'POINT').data.foreach_set('value', np.array(x, np.float32)) for nm, x in (('along', al), ('shade', sh))]; return w, lm


def palms():
    leaf = m_leafy('PalmLeaf', (.055, .080, .022), (.13, .15, .045), .35, REACH); bark = m_plain('PalmBark', (.17, .125, .085), .9, 0., .35, REACH, 1., 9.); K = [palm(f'palm{k}', h, leaf, bark) for k, h in enumerate((8.5, 10.5, 7.2, 12.))]; r = np.random.default_rng(3)
    for k in range(95):
        side = r.random() < .62; x = r.uniform(-150, -45) if side else r.uniform(34, 170); y = r.uniform(-230, -20) if side else r.uniform(-260, -70); t = r.integers(0, 4); s = r.uniform(.85, 1.2)
        for m in K[t]: o = link('Palm', m); o.location = (x, y, float(ground(x, y))); o.scale = (s,) * 3; o.rotation_euler[2] = k * 2.4


# ---------------------------------------------------------------- stones and pyramid
def standing_stones(c=(31., -6.), R=11.5):
    """A ring of rough uprights, some with lintels."""
    m = m_rock('Sarsen', (.16, .145, .125), (.34, .315, .27), .16); n = 15
    def slab(s, seed):
        r = np.random.default_rng(seed); b = bmesh.new(); bmesh.ops.create_cube(b, size=1); bmesh.ops.subdivide_edges(b, edges=b.edges[:], cuts=14, use_grid_fill=True); ph = r.random(9) * 6; q = r.normal(0, 1, (9, 3))
        for v in b.verts:
            p = np.array(v.co); e = 1 - .16 * (np.abs(p[0] * 2) ** 6 + np.abs(p[1] * 2) ** 6) * .5 - .05 * (p[2] + .5); p = p * [e, e, 1] * s; v.co = p + p / np.linalg.norm(p + 1e-6) * .10 * sum(math.sin(p @ q[i] * (1.2 + i * .5) + ph[i]) / (1 + i * .35) for i in range(9)) * .6
        me = bpy.data.meshes.new('Slab'); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(m); return me
    U = [slab((2.1, 1.05, 5.2), 5 + k) for k in range(4)]; T = [slab((3.6, 1.05, .95), 15 + k) for k in range(2)]
    for k in range(n):
        a = 2 * math.pi * k / n; x, y = c[0] + R * math.cos(a), c[1] + R * math.sin(a); g = float(ground(x, y)); o = link('Sarsen', U[k % 4]); o.location = (x, y, g + (2.2 if k not in (4, 11) else .4)); o.rotation_euler = (rng.normal(0, .02), rng.normal(0, .02) + (1.45 if k in (4, 11) else 0), a + math.pi / 2)
        if k in (0, 1, 2, 6, 7, 8, 9, 13): b = 2 * math.pi * (k + .5) / n; o = link('Lintel', T[k % 2]); o.location = (c[0] + R * .99 * math.cos(b), c[1] + R * .99 * math.sin(b), g + 5.2); o.rotation_euler[2] = b + math.pi / 2
    for k in range(3): a = 1.2 + k * 1.0; x, y = c[0] + 5.2 * math.cos(a), c[1] + 5.2 * math.sin(a); o = link('Sarsen', U[k]); o.scale = (1.1, 1.1, 1.25); o.location = (x, y, float(ground(x, y)) + 2.8); o.rotation_euler[2] = a + math.pi / 2


def pyramid(c=(-34., -700.), B=230., built=.60):
    """Two hundred courses of stone, the top still missing; a ramp up the near face and another round the corner."""
    m, N = material('Limestone'); P = N.n('ShaderNodeNewGeometry').outputs['Position']; x = N.n('ShaderNodeSeparateXYZ', Vector=P); uv = N.n('ShaderNodeCombineXYZ', X=N.math('ADD', x.outputs[0], x.outputs[1]), Y=x.outputs[2], Z=0.).outputs[0]; b = N.n('ShaderNodeTexBrick', dict(offset=.5), Vector=uv, Color1=(.36, .275, .185, 1), Color2=(.52, .42, .30, 1), Mortar=(.13, .095, .065, 1), Scale=1., Mortar_Size=.10, Brick_Width=2.6, Row_Height=1.35); n = N.n('ShaderNodeTexNoise', Vector=P, Scale=.09, Detail=10, Roughness=.65).outputs[0]; f = N.n('ShaderNodeTexNoise', Vector=P, Scale=2.5, Detail=8).outputs[0]
    cc = N.mix(N.math('MULTIPLY', N.ramp(n, .35, .7), .5), b.outputs[0], (.28, .20, .13)); N.n('ShaderNodeOutputMaterial', Surface=hazed(N, N.n('ShaderNodeBsdfPrincipled', Base_Color=cc, Roughness=.95, Normal=N.n('ShaderNodeBump', Height=N.math('ADD', N.math('MULTIPLY', b.outputs[1], -1.), f), Strength=1., Distance=.35)), REACH)); earth = m_plain('RampEarth', (.40, .29, .18), .95, 0., .25, REACH, 1., .4)
    h, H = 1.35, B * .636; parts = []; z = 0.
    while z < H * built: s = B * (1 - z / H); parts.append((*box((0, 0, z + h / 2), (s, s, h * 1.001)), 0)); z += h
    top = z; r = np.random.default_rng(2); s = B * (1 - z / H)
    for _ in range(240): u = r.uniform(-.5, .5, 2) * s * .94; parts.append((*box((u[0], u[1], z + .68), (r.uniform(1.6, 2.8), r.uniform(1.4, 2.2), 1.35), r.normal(0, .06)), 0))
    L = 330.; w = 15.; za = top * .80; ya = B / 2 * (1 - za / H); V = np.array([(-w * 1.9, ya + L, 0), (w * 1.9, ya + L, 0), (-w * .5, ya + L, .3), (w * .5, ya + L, .3), (-w * 2.6, ya - 30, 0), (w * 2.6, ya - 30, 0), (-w * .5, ya - 6, za), (w * .5, ya - 6, za)], float); parts.append((V, [(2, 3, 7, 6), (0, 2, 6, 4), (3, 1, 5, 7), (0, 1, 3, 2)], 1))
    o = link('Pyramid', merge('Pyramid', parts, [m, earth], False)); o.location = (*c, -1.); o.rotation_euler[2] = .30
    a = B * .5 * np.array([1, 1]); small = []; z = 0
    for bx, by, S in ((190., -120., 105.), (-255., -40., 70.)):
        z = 0.
        while z < S * .62: s = S * (1 - z / (S * .636)); small.append((*box((bx, by, z + h / 2), (s, s, h * 1.001)), 0)); z += h
    o2 = link('OldPyramids', merge('OldPyramids', small, [m], False)); o2.location = (*c, -1.); o2.rotation_euler[2] = .30; return o, top, ya, za, L


# ---------------------------------------------------------------- people
def people(body_file, poses=None, skins=None, paint=None):
    """Bare backs and linen kilts; posed, then thinned to what this camera can see. Facing -Y."""
    with bpy.data.libraries.load(body_file) as (src, dst): dst.objects = [n for n in src.objects if n in ('Caveman', 'Caveman.rig')]
    sc = bpy.context.scene; h, rig = bpy.data.objects['Caveman'], bpy.data.objects['Caveman.rig']; sc.collection.objects.link(h); sc.collection.objects.link(rig); rig.animation_data_clear(); rig.data.pose_position = 'POSE'
    if h.data.shape_keys: h.shape_key_clear()
    mats = [m_plain('BrownSkin', (.215, .110, .062), .5, 0., .2, REACH, .2, 3.), m_plain('Linen', (.60, .54, .43), .9, 0., .15, REACH, .5, 9.), m_plain('BlackHair', (.012, .010, .009), .7, 0., .2, REACH), m_plain('RedCloth', (.30, .055, .03), .9, 0., .25, REACH, .5, 9.)]
    rest = np.zeros(len(h.data.vertices) * 3, np.float32); h.data.attributes['rest'].data.foreach_get('vector', rest); rest = rest.reshape(-1, 3); out = {}; d = lambda **k: k
    P = {'haul': d(spine_01=(30, 0, 0), spine_02=(10, 0, 0), neck_01=(-14, 0, 0), thigh_l=(-58, 0, 0), calf_l=(48, 0, 0), thigh_r=(20, 0, 0), calf_r=(22, 0, 0), upperarm_r=(-52, -46, 0), lowerarm_r=(-48, 0, 0), upperarm_l=(-52, 46, 0), lowerarm_l=(-48, 0, 0)), 'haul2': d(spine_01=(34, 0, 0), spine_02=(8, 0, 0), neck_01=(-10, 0, 0), thigh_r=(-56, 0, 0), calf_r=(46, 0, 0), thigh_l=(18, 0, 0), calf_l=(20, 0, 0), upperarm_r=(-40, -46, 0), lowerarm_r=(-62, 0, 0), upperarm_l=(-60, 46, 0), lowerarm_l=(-36, 0, 0)),
         'reap': d(spine_01=(48, 0, 0), spine_02=(18, 0, 0), thigh_l=(-40, 0, 0), calf_l=(44, 0, 0), thigh_r=(-14, 0, 0), calf_r=(24, 0, 0), upperarm_r=(-50, -36, 0), upperarm_l=(-60, 36, 0), lowerarm_l=(-24, 0, 0)), 'drive': d(spine_01=(12, 0, 0), thigh_l=(-24, 0, 0), calf_l=(30, 0, 0), thigh_r=(-10, 0, 0), calf_r=(20, 0, 0), upperarm_r=(-58, -44, 0), lowerarm_r=(-34, 0, 0), upperarm_l=(-58, 44, 0), lowerarm_l=(-34, 0, 0)), 'point': d(upperarm_r=(-96, -46, 0), upperarm_l=(-8, 44, 0), lowerarm_l=(-60, 0, 30), thigh_l=(-8, 0, 0))}
    P, mats = poses or P, skins or mats
    for nm, pose in P.items():
        for b in rig.pose.bones: b.matrix_basis.identity(); b.rotation_mode = 'QUATERNION'
        for bn, e in pose.items(): m = rig.data.bones[bn].matrix_local.to_quaternion(); rig.pose.bones[bn].rotation_quaternion = m.inverted() @ Euler([math.radians(v) for v in e], 'XYZ').to_quaternion() @ m
        bpy.context.view_layer.update(); e = h.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = bpy.data.meshes.new_from_object(e); me.materials.clear(); [me.materials.append(x) for x in mats]; feet = min(v.co.z for v in me.vertices)
        for f in me.polygons: p = rest[list(f.vertices)].mean(0); f.material_index = paint(nm, p) if paint else 2 if (p[2] > 1.70 or (p[2] > 1.52 and p[1] > -.02)) else 0
        o = link('tmp', me); dc = o.modifiers.new('d', 'DECIMATE'); dc.ratio = .30; bpy.context.view_layer.update(); lo = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); W = lambda b: np.array(rig.matrix_world @ rig.pose.bones[b].head); pl = W('pelvis'); kn = (W('calf_l') + W('calf_r')) / 2; dn = (kn - pl) / np.linalg.norm(kn - pl); wide = abs(W('calf_l')[1] - W('calf_r')[1]); k = 24; q = np.arange(k) / k * 6.283
        rows = [np.c_[pl[0] + np.cos(q) * r_, pl[1] + np.sin(q) * (r_ * .85 + wide * .42 * t) + dn[1] * .55 * t, np.full(k, pl[2] + .13) + dn[2] * .60 * t + .012 * np.sin(q * 7)] for t, r_ in ((0, .175), (.12, .19), (.5, .225), (1., .25))]; ex = bpy.data.meshes.new('x') if paint else merge('x', [(np.concatenate(rows), [(i * k + j, (i + 1) * k + j, (i + 1) * k + (j + 1) % k, i * k + (j + 1) % k) for i in range(3) for j in range(k)], 3 if nm == 'drive' else 1)], mats); b = bmesh.new(); b.from_mesh(lo); b.from_mesh(ex); bmesh.ops.translate(b, verts=b.verts, vec=(0, 0, -feet)); fin = bpy.data.meshes.new('P_' + nm); b.to_mesh(fin); b.free(); [fin.materials.append(x) for x in mats]; fin.polygons.foreach_set('use_smooth', [True] * len(fin.polygons)); out[nm] = fin
    bpy.data.objects.remove(h); bpy.data.objects.remove(rig); print('PEOPLE', [len(m.polygons) for m in out.values()]); return out


def hauling(K, last, pace, ramp):
    """Teams dragging blocks along the road to the pyramid, and up its ramp."""
    block = bpy.data.materials['Limestone']; wood = m_plain('SledgeWood', (.16, .10, .055), .85, 0., .3, REACH); rope = m_plain('Rope', (.34, .26, .16), .95, 0., .2, REACH); r = np.random.default_rng(21); Pa, Ka, Ra, parts = [], [], [], []
    for t, y0 in enumerate(np.arange(8, -330, -30.)):
        y = y0 + r.normal(0, 3); x = 11. + r.normal(0, .5); g = lambda yy: float(ground(x, yy)); parts.append((*box((x, y, g(y) + 1.05), (1.7, 2.5, 1.35), r.normal(0, .05)), 0)); parts += [(*box((x + s * .7, y - .3, g(y) + .2), (.22, 3.7, .30)), 1) for s in (-1, 1)]
        for s in (-.55, .55):
            parts.append((*A.tube([(x + s * .8, y - 2.0, g(y) + .4), (x + s, y - 5, g(y) + 1.05), (x + s, y - 15.5, g(y - 15) + 1.05)], [.028] * 3, 5), 2))
            for i in range(9): yy = y - 4.2 - i * 1.28 + r.normal(0, .1); Pa.append((x + s + .32 * (1 if i % 2 else -1), yy, g(yy))); Ka.append(int(r.integers(0, 2))); Ra.append(r.normal(0, .06))
        Pa.append((x - 2.4, y - 7, g(y - 7))); Ka.append(4); Ra.append(.3)
    o = link('Sledges', merge('Sledges', parts, [block, wood, rope], False)); n = len(Pa); P2, K2, R2 = [], [], []
    for _ in range(170): x = r.uniform(-62, -9); y = r.uniform(-120, -4); P2.append((x, y, float(ground(x, y)))); K2.append(2 if r.random() < .8 else 4); R2.append(r.random() * 6.28)
    w = scatter('Haulers', [K['haul'], K['haul2'], K['reap'], K['drive'], K['point']], np.array(Pa), np.c_[np.zeros((n, 2)), Ra], r.uniform(.94, 1.05, n), Ka); scatter('Reapers', [K['haul'], K['haul2'], K['reap'], K['drive'], K['point']], np.array(P2), np.c_[np.zeros((len(P2), 2)), R2], r.uniform(.94, 1.05, len(P2)), K2)
    for q in (o, w):
        for t in (0, last + 2): q.location = (0, -.9 * pace * t / 24, 0); q.keyframe_insert('location', frame=t)
        for fc in q.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    py, top, ya, za, L = ramp; c, s = math.cos(py.rotation_euler[2]), math.sin(py.rotation_euler[2]); Q = []
    for u in r.random(420): yy = ya + L * (1 - u); xx = r.uniform(-6, 6); Q.append((py.location.x + xx * c - yy * s, py.location.y + xx * s + yy * c, za * u - .4))
    for _ in range(260): a = r.uniform(-.5, .5, 2) * 80; Q.append((py.location.x + a[0] * c - a[1] * s, py.location.y + a[0] * s + a[1] * c, top + .2))
    scatter('Builders', [K['haul'], K['point']], np.array(Q), np.c_[np.zeros((len(Q), 2)), r.normal(.3, .4, len(Q))], np.full(len(Q), 1.1), (r.random(len(Q)) < .3).astype(int))


def chariot(K, horse, name):
    """Two horses, a light car, a driver. Heading +Y, origin under the axle."""
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); wd = bpy.data.materials.get('CarWood') or m_plain('CarWood', (.26, .13, .055), .55, 0., .3, REACH); gd = bpy.data.materials.get('CarGold') or m_plain('CarGold', (.65, .40, .12), .35, .8, .2, REACH); le = bpy.data.materials.get('Harness') or m_plain('Harness', (.10, .04, .02), .6, 0., .2, REACH)
    parts = [(*box((0, .15, .62), (.95, .75, .06)), 0), (*A.tube([(-.75, 0, .46), (.75, 0, .46)], [.035] * 2, 8), 0), (*A.tube([(0, .4, .58), (0, 1.6, .66), (0, 2.6, 1.10), (0, 3.35, 1.32)], [.045, .04, .035, .03], 8), 0), (*A.tube([(-.72, 3.2, 1.40), (0, 3.25, 1.34), (.72, 3.2, 1.40)], [.03] * 3, 8), 1)]; a = np.linspace(-.25, math.pi + .25, 16)
    front = np.array([[.48 * math.cos(q), .15 + .42 * math.sin(q), .65] for q in a]); up = front + [0, 0, .78] - np.c_[a * 0, a * 0, .35 * np.abs(np.cos(a)) ** 3]; parts += [(np.concatenate([front, up]), [(i, i + 1, 17 + i, 16 + i) for i in range(15)], 0), (*A.tube(up, [.025] * 16, 6), 1)]; parts += [(*A.tube([(s * .55, 3.2, 1.36), (s * .2, .9, 1.42), (s * .1, .3, 1.35)], [.008] * 3, 4), 2) for s in (-1, 1)]
    o = link(name + '.car', merge(name + '.car', parts, [wd, gd, le])); o.parent = e
    for s in (-1, 1):
        w = [(*A.tube([(0, .46 * math.cos(q), .46 * math.sin(q)) for q in np.linspace(0, 6.2832, 41)], [.030] * 41, 8, False), 0), (*A.tube([(-.09, 0, 0), (.09, 0, 0)], [.06] * 2, 10), 1)] + [(*A.tube([(0, 0, 0), (0, .45 * math.cos(q), .45 * math.sin(q))], [.020, .016], 6), 0) for q in np.arange(6) * math.pi / 3]; q = link(name + '.wheel', merge(name + '.wheel', w, [wd, gd])); q.parent = e; q.location = (s * .66, 0, .46)
        for t in (0, 240): q.rotation_euler[0] = -t / 24 * 8.; q.keyframe_insert('rotation_euler', index=0, frame=t)
        for fc in q.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
        hs = link(name + '.horse', horse); hs.parent = e; hs.location = (s * .56, 2.75, 0); beasts.gallop(hs, .13 * s + .2 * (hash(name) % 5), 1.55, .66)
    d = link(name + '.driver', K['drive']); d.parent = e; d.location = (0, .12, .64); d.rotation_euler[2] = math.pi; return e


def spear():
    """Two metres of scraped ash, a flint head bound with sinew and birch tar. Points to +Y, balance point at the origin."""
    wd, N = material('SpearWood'); P = N.n('ShaderNodeTexCoord').outputs['Object']; g = N.n('ShaderNodeTexNoise', Vector=N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=P, i1=(300, 5, 300)).outputs[0], Scale=1., Detail=7, Roughness=.62).outputs[0]; d = N.n('ShaderNodeTexNoise', Vector=P, Scale=9, Detail=7).outputs[0]; c = N.mix(N.ramp(g, .3, .7), (.27, .165, .085), (.55, .385, .225)); c = N.mix(N.math('MULTIPLY', N.ramp(d, .48, .72), .65), c, (.075, .042, .024)); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.5, Normal=N.n('ShaderNodeBump', Height=N.math('ADD', g, d), Strength=.5, Distance=.0016)))
    fl, N = material('Flint'); P = N.n('ShaderNodeTexCoord').outputs['Object']; v = N.n('ShaderNodeTexVoronoi', dict(feature='SMOOTH_F1'), Vector=N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=P, i1=(1., 1.3, 1)).outputs[0], Scale=75., Smoothness=.25).outputs['Distance']; n = N.n('ShaderNodeTexNoise', Vector=P, Scale=40, Detail=7).outputs[0]; N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeBsdfPrincipled', Base_Color=N.mix(N.ramp(n, .35, .7), (.13, .115, .10), (.46, .39, .31)), Roughness=.26, Specular_IOR_Level=.7, Normal=N.n('ShaderNodeBump', Height=v, Strength=.8, Distance=.004)))
    si, N = material('Sinew'); P = N.n('ShaderNodeTexCoord').outputs['Object']; n = N.n('ShaderNodeTexNoise', Vector=P, Scale=90, Detail=6).outputs[0]; N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeBsdfPrincipled', Base_Color=N.mix(N.ramp(n, .4, .7), (.46, .33, .19), (.10, .058, .035)), Roughness=.45, Normal=N.n('ShaderNodeBump', Height=n, Strength=.6, Distance=.002)))
    y = np.linspace(-1.12, .86, 90); w = np.random.default_rng(4); knots = w.uniform(-1, .8, 9); R = np.interp(y, (-1.12, -.6, .3, .86), (.0085, .0125, .0145, .0115)) + sum(.0018 * np.exp(-((y - k) / .014) ** 2) for k in knots); bend = .008 * np.sin(y * 2.3) + .003 * np.sin(y * 6.1); parts = [(*A.tube(np.c_[bend, y, .6 * bend], R, 24), 0)]
    n = 34; L = .235; t = np.linspace(0, 1, n); W = .036 * np.sin(np.pi * np.clip(.18 + .82 * t, 0, 1)) ** .75 * (1 + .07 * w.normal(0, 1, n)); W[-1] = .0006; TH = .0085 * (1 - t) ** .5 + .0006; yy = .835 + L * t; bx = np.interp(yy, y, bend); V = []
    for a, b, c_, x in zip(yy, W, TH, bx): V += [[x - b, a, 0], [x - b * .45, a, c_ * .85], [x, a, c_], [x + b * .45, a, c_ * .85], [x + b, a, 0], [x + b * .45, a, -c_ * .85], [x, a, -c_], [x - b * .45, a, -c_ * .85]]
    parts.append((np.array(V), [(i * 8 + j, i * 8 + (j + 1) % 8, i * 8 + 8 + (j + 1) % 8, i * 8 + 8 + j) for i in range(n - 1) for j in range(8)] + [tuple(range(8))[::-1]], 1)); q = np.linspace(.785, .868, 120); parts.append((*A.tube(np.c_[np.interp(q, y, bend), q, .6 * np.interp(q, y, bend)], .0150 + .0016 * np.abs(np.sin(np.arange(120) * 1.05)), 20), 2))
    for a in (-.32, -.02): q = np.linspace(a, a + .20, 160); parts.append((*A.tube(np.c_[np.interp(q, y, bend), q, .6 * np.interp(q, y, bend)], .0150 + .0010 * np.abs(np.sin(np.arange(160) * 1.1)), 18), 2)) if a > -.1 else None
    o = link('Spear', merge('Spear', parts, [wd, fl, si])); o.rotation_mode = 'QUATERNION'; o.data.set_sharp_from_angle(angle=math.radians(50)); return o


def build(body_file, last, pace):
    land(); palms(); standing_stones(); ramp = pyramid(); K = people(body_file); hauling(K, last, pace, ramp); return K
