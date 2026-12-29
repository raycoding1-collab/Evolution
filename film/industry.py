"""Around 1885: a bullet beside an express engine, mills and chimneys behind. Everything travels towards +Y; rail tops are z = 0."""
import bpy, math
import numpy as np
from mathutils import Vector, Quaternion
from caveman_look import Nodes, material, link, smooth
import savanna, blast
from savanna import mesh, scatter, hazed, m_rock, stone, tuft, m_leafy
from siege import merge, box, m_plain
from throw_motion import key
import astronaut as A

REACH = 420.; TX = 5.4                 # distance of the haze; the track's middle line


# ---------------------------------------------------------------- materials
def m_metal(name, col, rough=.3, metal=0., grime=.5, coat=0., brush=0.):
    """Painted or bare metal that has worked for its living: soot, oil, wiped patches."""
    m, N = material(name); P = N.n('ShaderNodeTexCoord').outputs['Object']; z = N.n('ShaderNodeSeparateXYZ', Vector=P).outputs[2]; a = N.n('ShaderNodeTexNoise', Vector=P, Scale=2.2, Detail=9, Roughness=.64).outputs[0]; b = N.n('ShaderNodeTexNoise', Vector=P, Scale=26., Detail=8, Roughness=.7).outputs[0]; st = N.n('ShaderNodeTexNoise', Vector=N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=P, i1=(7., 7., .5)).outputs[0], Scale=1., Detail=7).outputs[0]
    g = N.math('MULTIPLY', N.math('MAXIMUM', N.ramp(a, .46, .72), N.math('MULTIPLY', N.ramp(st, .50, .72), .8)), grime); c = N.mix(g, col, (.045, .036, .030)); c = N.mix(N.math('MULTIPLY', N.ramp(b, .60, .80), grime * .35), c, (.20, .13, .085)); r = N.math('ADD', rough, N.math('ADD', N.math('MULTIPLY', g, .45), N.math('MULTIPLY', N.math('SUBTRACT', b, .5), .22)))
    p = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=r, Metallic=N.math('MULTIPLY', N.math('SUBTRACT', 1., N.math('MULTIPLY', g, .7)), metal), Coat_Weight=coat, Coat_Roughness=.12, Normal=N.n('ShaderNodeBump', Height=N.math('ADD', a, N.math('MULTIPLY', b, .3)), Strength=.22, Distance=.012)); N.n('ShaderNodeOutputMaterial', Surface=hazed(N, p, REACH)); return m


def m_brick(name, a=(.155, .062, .038), b=(.24, .105, .065)):
    m, N = material(name); P = N.n('ShaderNodeNewGeometry').outputs['Position']; x = N.n('ShaderNodeSeparateXYZ', Vector=P); uv = N.n('ShaderNodeCombineXYZ', X=N.math('ADD', x.outputs[0], x.outputs[1]), Y=x.outputs[2], Z=0.).outputs[0]; k = N.n('ShaderNodeTexBrick', dict(offset=.5), Vector=uv, Color1=(*a, 1), Color2=(*b, 1), Mortar=(.20, .17, .14, 1), Scale=1., Mortar_Size=.014, Brick_Width=.30, Row_Height=.10); n = N.n('ShaderNodeTexNoise', Vector=P, Scale=.16, Detail=9, Roughness=.65).outputs[0]; s = N.n('ShaderNodeTexNoise', Vector=N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=P, i1=(1.1, 1.1, .06)).outputs[0], Scale=1., Detail=7).outputs[0]
    c = N.mix(N.math('MULTIPLY', N.ramp(n, .35, .7), .6), k.outputs[0], (.055, .040, .034)); c = N.mix(N.math('MULTIPLY', N.ramp(s, .48, .72), .6), c, (.030, .024, .022)); N.n('ShaderNodeOutputMaterial', Surface=hazed(N, N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.9, Normal=N.n('ShaderNodeBump', Height=N.math('MULTIPLY', k.outputs[1], -1.), Strength=.7, Distance=.02)), REACH)); return m


def materials():
    return dict(green=m_metal('EngineGreen', (.012, .055, .030), .20, 0., .42, .7), black=m_metal('EngineBlack', (.012, .012, .013), .34, 0., .5, .3), steel=m_metal('RodSteel', (.52, .52, .53), .24, 1., .38), brass=m_metal('Brass', (.78, .50, .18), .20, 1., .30), red=m_metal('BufferRed', (.26, .022, .014), .28, 0., .45, .5), iron=m_metal('CastIron', (.055, .050, .048), .5, .6, .5), coal=m_metal('Coal', (.010, .010, .011), .35, 0., .1), wood=m_metal('CoachWood', (.115, .028, .020), .26, 0., .45, .6), cream=m_metal('CoachCream', (.50, .42, .28), .35, 0., .4, .4), roof=m_metal('CoachRoof', (.12, .115, .11), .7, 0., .6), copper=m_metal('CopperPipe', (.58, .25, .13), .28, 1., .35),
                line=m_metal('Lining', (.62, .40, .10), .35, 0., .3), glow=A.m_glow('Lamp', (1., .56, .22), 9.), pane=A.m_glow('CoachPane', (1., .60, .26), 2.6), fire=A.m_glow('FireGlow', (1., .26, .05), 22.))


# ---------------------------------------------------------------- the engine
def ring(c, axis, r, w, t, k=64): return A.lathe([(r - t, -w), (r, -w), (r, w), (r - t, w)], np.array(c, float), axis, k)


def wheel(r, spokes, crank=0., w=.07, k=72):
    """Turning about X. Returns (rim and tyre, spokes and hub)."""
    tyre = [(r - .035, -w), (r, -w), (r, w * .75), (r + .028, w * .80), (r + .028, w * 1.15), (r - .035, w * 1.15)]; rim = [(r * .90 - .02, -w * .7), (r - .034, -w * .7), (r - .034, w * .8), (r * .90 - .02, w * .8)]; X = (1, 0, 0); hub = A.tube([(-w * 1.2, 0, 0), (-w * .9, 0, 0), (w * 1.2, 0, 0)], [r * .13, r * .17, r * .17], 28); sp = []
    for i in range(spokes): a = 2 * math.pi * (i + .5) / spokes; d = np.array([0, math.cos(a), math.sin(a)]); sp.append(A.tube([d * r * .12, d * r * .55, d * r * .90], [r * .045, r * .033, r * .030], 8, False, (1.5, .75), (1, 0, 0)))
    if crank:
        sp.append(A.tube([(-w * .6, 0, -.09), (-w * .6, crank, -.0)], [.15, .10], 14)); q = np.linspace(math.pi * .72, math.pi * 1.28, 14); o = np.array([[0, r * .87 * math.cos(a), r * .87 * math.sin(a)] for a in q]); i = np.array([[0, r * .52, 0]] * 14) * [1, -1, 1]; V = np.concatenate([o + [-w * .75, 0, 0], np.c_[np.zeros(14) - w * .75, np.full(14, -r * .50), np.linspace(.45, -.45, 14) * r]]); sp.append((V, [(j, j + 1, 15 + j, 14 + j) for j in range(13)]))
    return [A.lathe(tyre, np.zeros(3), X, k)], [A.lathe(rim, np.zeros(3), X, k), hub] + sp


def rivets(P, r=.012):
    """Half-round heads, all in one mesh."""
    P = np.asarray(P, float); v, f = [], []; q = np.arange(6) / 6 * 6.283
    for p, n in zip(P[:, :3], P[:, 3:]): a, b, d = A.frame(n); o = len(v); v += [p + (a * math.cos(t) + b * math.sin(t)) * r for t in q] + [p + (a * math.cos(t) + b * math.sin(t)) * r * .62 + d * r * .55 for t in q] + [p + d * r * .75]; f += [(o + i, o + (i + 1) % 6, o + 6 + (i + 1) % 6, o + 6 + i) for i in range(6)] + [(o + 6 + i, o + 6 + (i + 1) % 6, o + 12) for i in range(6)]
    return np.array(v), f


def engine(M, last, dist, y0):
    """An express engine of the 1880s with tender and coaches. Everything that should turn, turns. dist(t): metres rolled since frame 1; y0: place of the origin (front driving axle) at frame 1."""
    root = bpy.data.objects.new('Train', None); bpy.context.scene.collection.objects.link(root); keys = list(M); ix = {k: i for i, k in enumerate(keys)}; G = []
    add = lambda k, *vf: [G.append((np.asarray(v, float), f, ix[k])) for v, f in vf]; cyl = lambda y0_, y1, z, r, k=64, x=0.: A.tube([(x, y0_, z), (x, y1, z)], [r, r], k); Zb = 2.38; Y = (0, 1, 0)
    add('green', cyl(-1.2, 3.45, Zb, .72)); add('black', cyl(3.45, 4.60, Zb, .79), A.tube([(0, 4.58, Zb), (0, 4.68, Zb), (0, 4.74, Zb)], [.70, .66, .50], 48), cyl(4.72, 4.80, Zb, .05), (np.array([[s * .035, 4.79, Zb + z] for s in (-1, 1) for z in (-.24, .24)]), [(0, 1, 3, 2)])); add('steel', cyl(4.76, 4.84, Zb, .035), A.tube([(-.16, 4.82, Zb - .02), (.16, 4.82, Zb + .02)], [.016] * 2, 8), A.tube([(-.05, 4.80, Zb - .15), (.05, 4.80, Zb + .15)], [.016] * 2, 8))
    for y in (-1.15, -.10, .95, 2.05, 3.10): add('brass', ring((0, y, Zb), Y, .735, .028, .02))
    for y in (3.47, 4.56): add('black', ring((0, y, Zb), Y, .81, .035, .03))
    add('green', box((0, -2.05, 2.42), (1.46, 1.72, 1.42))); add('green', A.tube([(0, -2.9, 3.0), (0, -1.2, 3.0)], [.74, .74], 40, True, (1, .5), (0, 0, 1)))
    ch = [(3.05, .30), (3.12, .215), (3.24, .185), (3.70, .205), (3.98, .235), (4.02, .285), (4.10, .285), (4.12, .24)]; add('black', A.tube([(0, 4.02, z) for z, _ in ch], [r for _, r in ch], 40)); add('copper', ring((0, 4.02, 4.06), (0, 0, 1), .295, .035, .03))
    dm = [(2.95, .44), (3.06, .36), (3.22, .315), (3.50, .315), (3.62, .27), (3.70, .17), (3.735, .02)]; add('brass', A.tube([(0, 1.55, z) for z, _ in dm], [r for _, r in dm], 44)); add('brass', A.tube([(0, -.75, 3.05), (0, -.75, 3.28), (0, -.75, 3.32)], [.20, .17, .10], 28), *[A.tube([(s * .08, -.75, 3.3), (s * .08, -.75, 3.55)], [.045, .055], 16) for s in (-1, 1)]); add('black', A.tube([(0, 2.6, 3.0), (0, 2.6, 3.22), (0, 2.6, 3.30)], [.34, .30, .12], 30))
    rv = []                                                                              # rows of rivets
    for y in (3.52, 3.62, 4.42, 4.52): rv += [(.79 * math.cos(a), y, Zb + .79 * math.sin(a), math.cos(a), 0, math.sin(a)) for a in np.linspace(-.9, math.pi + .9, 74)]
    rv += [(.62 * math.cos(a), 4.61, Zb + .62 * math.sin(a), 0, 1, 0) for a in np.linspace(0, 6.283, 48, False)]
    for s in (-1, 1):
        rv += [(s * .735, y, z, s, 0, 0) for z in (1.80, 3.02) for y in np.arange(-2.85, -1.2, .085)] + [(s * .735, y, z, s, 0, 0) for y in (-2.86, -1.26) for z in np.arange(1.85, 3.0, .085)]
        add('black', box((s * 1.03, 1.05, 1.58), (.46, 7.95, .035)), box((s * 1.245, 1.05, 1.50), (.03, 7.95, .16)), box((s * .58, .9, 1.02), (.035, 9.4, .42))); add('red', box((s * 1.262, 1.05, 1.50), (.004, 7.95, .035)))
        for ya in (.0, -2.62):                                                            # splashers with brass beading
            a = np.linspace(.62, math.pi - .62, 30); o = np.array([[0, ya + 1.06 * math.cos(q), .98 + 1.06 * math.sin(q)] for q in a]); V = np.concatenate([o + [s * .84, 0, 0], o + [s * 1.10, 0, 0], np.c_[np.full(30, s * 1.10), o[:, 1], np.full(30, 1.59)]]); add('green', (V, [(i, i + 1, 31 + i, 30 + i) for i in range(29)] + [(30 + i, 31 + i, 61 + i, 60 + i) for i in range(29)])); add('brass', A.tube(o + [s * 1.105, 0, 0], [.017] * 30, 8)); add('line', A.tube(o * [1, .93, 1] + [s * 1.104, ya * .07, -.06], [.006] * 30, 5))
        add('steel', A.tube([(s * .80, -1.1, 2.86), (s * .80, 4.4, 2.86)], [.017] * 2, 8), *[A.tube([(s * .66, y, 2.80), (s * .80, y, 2.86)], [.022, .026], 8) for y in np.arange(-1., 4.5, 1.05)])
        add('copper', A.tube([(s * .30, -1.0, 3.12), (s * .74, -.6, 2.5), (s * .80, -.1, 2.0), (s * .80, 2.9, 1.98), (s * .72, 3.4, 2.05)], [.024] * 5, 10), A.tube([(s * .76, -.9, 1.72), (s * .80, 1.6, 1.74), (s * .78, 3.5, 1.80)], [.017] * 3, 8)); add('brass', box((s * 1.112, -.0, 1.80), (.012, .66, .15)), A.tube([(s * .80, 1.2, 1.97), (s * .80, 1.2, 2.18)], [.05, .03], 12))
        # cylinder, slide bars, lamp irons, cab side, steps
        add('black', cyl(3.42, 4.42, .98, .265, 36, s * 1.06), box((s * 1.02, 3.92, 1.33), (.36, .84, .26))); add('steel', *[ring((s * 1.06, y, .98), Y, .285, .02, .10, 36) for y in (3.42, 4.42)], cyl(4.42, 4.50, .98, .13, 24, s * 1.06), *[box((s * 1.06, 2.72, .98 + dz), (.10, 1.32, .04)) for dz in (-.12, .12)]); add('copper', *[A.tube([(s * 1.06, y, .74), (s * 1.08, y + .02, .56), (s * 1.16, y + .05, .50)], [.02, .018, .018], 8) for y in (3.52, 3.92, 4.32)])
        rv += [(s * 1.06 + .235 * math.cos(a), 4.442, .98 + .235 * math.sin(a), 0, 1, 0) for a in np.linspace(0, 6.283, 14, False)]
        add('green', box((s * 1.12, -3.30, 2.05), (.03, .80, 1.0)), box((s * 1.12, -4.62, 2.05), (.03, .34, 1.0)), box((s * 1.12, -2.98, 2.95), (.03, .16, .85)), box((s * 1.12, -4.70, 2.95), (.03, .16, .85)), box((s * 1.12, -3.85, 1.68), (.03, 1.8, .22))); add('line', *[box((s * 1.137, -3.30, 2.05 + dz), (.004, .68, .012)) for dz in (-.42, .42)], *[box((s * 1.137, -3.30 + dy, 2.05), (.004, .012, .84)) for dy in (-.34, .34)]); add('brass', *[A.tube([(s * 1.16, y, 1.65), (s * 1.16, y, 2.9)], [.018] * 2, 8) for y in (-3.72, -4.44)]); add('black', *[box((s * 1.12, -4.08, z), (.34, .44, .03)) for z in (.55, 1.0)], box((s * .98, -4.08, 1.05), (.03, .10, 1.1)))
        add('iron', *[A.tube([(s * .86, 5.12, 1.08), (s * .86, 5.34, 1.08)], [.10, .10], 20)]); add('steel', A.tube([(s * .86, 5.34, 1.08), (s * .86, 5.52, 1.08), (s * .86, 5.55, 1.08)], [.06, .20, .19], 28)); add('black', A.tube([(s * .72, 5.0, .72), (s * .72, 5.1, .18)], [.04, .05], 8)); add('brass', A.tube([(s * .62, 4.86, 1.62), (s * .62, 4.86, 1.90), (s * .62, 4.86, 1.97)], [.085, .085, .03], 18)); add('glow', A.tube([(s * .62, 4.94, 1.76), (s * .62, 4.955, 1.76)], [.062] * 2, 20))
    a = np.linspace(-.05, math.pi + .05, 26); r_ = np.array([[1.24 * math.cos(q), 0, 3.32 + .34 * math.sin(q)] for q in a]); add('black', (np.concatenate([r_ + [0, -5.15, 0], r_ + [0, -2.80, 0]]), [(i, i + 1, 27 + i, 26 + i) for i in range(25)])); add('green', box((0, -2.92, 2.7), (2.22, .03, 1.5))); add('red', box((0, 5.08, 1.08), (2.5, .10, .42))); add('fire', box((0, -2.95, 1.95), (.42, .02, .30))); add('black', box((0, -3.95, 1.56), (2.2, 2.0, .06)), box((0, 1.0, 1.0), (1.0, 8.4, .30))); add('steel', A.tube([(0, 5.14, 1.02), (0, 5.36, 1.02), (0, 5.42, .92), (0, 5.36, .84)], [.03] * 4, 10))
    # tender
    add('green', box((0, -8.35, 2.0), (2.36, 5.0, 1.15))); add('black', box((0, -8.35, 1.30), (2.44, 5.3, .22)), box((0, -8.35, .92), (1.7, 5.0, .44)), *[A.tube([(s * 1.19, -10.8, 2.62), (s * 1.24, -8.35, 2.64), (s * 1.19, -5.9, 2.62)], [.04] * 3, 10) for s in (-1, 1)]); add('line', *[box((s * 1.183, -8.35 + dy, 2.0 + dz), (.004, w, h)) for s in (-1, 1) for dy, dz, w, h in ((0, .46, 4.6, .014), (0, -.46, 4.6, .014), (2.3, 0, .014, .92), (-2.3, 0, .014, .92))]); rg = np.random.default_rng(6)
    for s in (-1, 1): rv += [(s * 1.182, y, z, s, 0, 0) for z in (1.47, 2.53) for y in np.arange(-10.8, -5.9, .11)]
    for _ in range(420): y = rg.uniform(-10.4, -6.2); x = rg.uniform(-1., 1.); h = .55 * (1 - (x / 1.15) ** 2) * (1 - ((y + 8.3) / 2.6) ** 4); q = rg.uniform(.07, .17); v, f = box((0, 0, 0), (q, q * rg.uniform(.6, 1.2), q * .8), rg.random() * 6); t = rg.normal(0, .5); v = np.c_[v[:, 0], v[:, 1] * math.cos(t) - v[:, 2] * math.sin(t), v[:, 1] * math.sin(t) + v[:, 2] * math.cos(t)]; add('coal', (v + [x, y, 2.55 + h * rg.uniform(.7, 1.)], f))
    # coaches
    for c in range(3):
        yc = -16.6 - 10.6 * c; add('wood', box((0, yc, 1.95), (2.56, 9.9, 1.25))); add('cream', box((0, yc, 2.92), (2.50, 9.9, .74))); add('black', box((0, yc, 1.18), (2.3, 9.9, .30)), box((0, yc, .8), (1.6, 8.6, .3))); a = np.linspace(-.05, math.pi + .05, 22); r_ = np.array([[1.33 * math.cos(q), 0, 3.28 + .36 * math.sin(q)] for q in a]); add('roof', (np.concatenate([r_ + [0, yc - 5.0, 0], r_ + [0, yc + 5.0, 0]]), [(i, i + 1, 23 + i, 22 + i) for i in range(21)]))
        for s in (-1, 1):
            for j in range(7): y = yc - 4.05 + j * 1.35; add('pane', box((s * 1.256, y, 2.90), (.01, .78, .56))); add('wood', box((s * 1.262, y - .52, 2.92), (.03, .10, .74)), box((s * 1.262, y + .52, 2.92), (.03, .10, .74))); add('brass', A.tube([(s * 1.29, y + .60, 2.0), (s * 1.29, y + .60, 2.3)], [.012] * 2, 6))
            add('line', *[box((s * 1.283, yc, z), (.004, 9.7, .014)) for z in (1.42, 2.50)]); add('black', box((s * 1.36, yc, .95), (.26, 9.0, .04)))
    add('black', rivets(rv)); b = link('Engine', merge('Engine', G, [M[k] for k in keys])); b.data.set_sharp_from_angle(angle=math.radians(35)); b.parent = root
    # wheels and rods
    roll = lambda t, r: -dist(t) / r; T = np.arange(0, last + 2); lin = lambda o: [setattr(k, 'interpolation', 'LINEAR') for f in o.animation_data.action.fcurves for k in f.keyframe_points]; CR = .34; R = .98; W = {}
    def put(r, n, y, crank=0., off=.72):
        k_ = (r, n, crank)
        if k_ not in W: t_, s_ = wheel(r, n, crank); W[k_] = merge(f'Wheel{r}', [(*p, 0) for p in t_] + [(*p, 1) for p in s_], [M['steel'], M['green' if crank else 'black']]); W[k_].set_sharp_from_angle(angle=math.radians(35))
        for s in (-1, 1):
            o = link('Wheel', W[k_]); o.parent = root; o.location = (s * off, y, r); o.scale = (s * -1, 1, 1); ph = 0 if s < 0 else math.pi / 2
            for t in T: o.rotation_euler[0] = roll(t, r) + ph; o.keyframe_insert('rotation_euler', index=0, frame=int(t))
            lin(o)
    for y in (0., -2.62): put(R, 22, y, CR)
    for y in (3.10, 4.72): put(.50, 11, y)
    for y in (-6.5, -8.35, -10.2): put(.60, 12, y)
    for c in range(3): [put(.50, 11, -16.6 - 10.6 * c + d) for d in (-3.4, 3.4)]
    def rod(L, h, big): v = []; return merge('Rod', [(*box((0, L / 2, 0), (.045, L - .1, h)), 0), (*box((-.024, L / 2, 0), (.004, L - .5, h * .5)), 1), *[(*A.tube([(-.05, y, 0), (.05, y, 0)], [q, q], 24), 0) for y, q in ((0, big), (L, .085))], *[(*A.tube([(-.062, y, 0), (.05, y, 0)], [.045] * 2, 16), 2) for y in (0, L)]], [M['steel'], M['iron'], M['brass']])
    LC = 2.05
    for s in (-1, 1):
        ph = 0 if s < 0 else math.pi / 2; cp = link('CouplingRod', rod(2.62, .10, .10)); cn = link('ConnectingRod', rod(LC, .12, .125)); xh = link('Crosshead', merge('Crosshead', [(*box((0, 0, 0), (.12, .26, .20)), 0), (*A.tube([(0, .1, 0), (0, 1.35, 0)], [.032] * 2, 14), 0)], [M['steel']])); x = s * 1.16
        for o in (cp, cn, xh): o.parent = root
        for t in T:
            a = roll(t, R) + ph; py, pz = CR * math.cos(a), CR * math.sin(a); key(cp, 'location', (x, -2.62 + py, R + pz), int(t)); dz = .98 - (R + pz); yy = math.sqrt(LC ** 2 - dz ** 2); key(cn, 'location', (x + s * .07, py, R + pz), int(t)); key(cn, 'rotation_euler', (math.atan2(dz, yy), 0, 0), int(t)); key(xh, 'location', (s * 1.06, py + yy, .98), int(t))
        for o in (cp, cn, xh): lin(o)
    l = bpy.data.lights.new('Fire', 'POINT'); l.energy = 260; l.color = (1, .36, .10); l.shadow_soft_size = .3; q = link('Fire', l); q.parent = root; q.location = (0, -3.5, 2.1)
    for t in T: key(root, 'location', (TX, y0 + dist(t), 0), int(t))
    lin(root); print('NOTE engine faces', len(b.data.polygons)); return root


# ---------------------------------------------------------------- the line and the town
def track(M, x0=TX, y0=-60, y1=170):
    st = m_plain('Sleeper', (.075, .055, .042), .9, 0., .35, REACH, 1., 5.); bal = m_rock('Ballast', (.13, .115, .10), (.29, .265, .235), .2); parts = [(*box((x0, y, -.21), (2.6, .25, .14), 0), 0) for y in np.arange(y0, y1, .66)]
    pr = np.array([(-.036, 0), (.036, 0), (.036, -.035), (.010, -.05), (.010, -.125), (.065, -.145), (-.065, -.145), (-.010, -.125), (-.010, -.05), (-.036, -.035)])
    for s in (-1, 1): V = np.concatenate([np.c_[pr[:, 0] + x0 + s * .7525, np.full(10, y), pr[:, 1]] for y in (y0, y1)]); parts.append((V, [(i, (i + 1) % 10, 10 + (i + 1) % 10, 10 + i) for i in range(10)], 1)); parts += [(*box((x0 + s * .7525, y, -.12), (.20, .10, .07)), 2) for y in np.arange(y0, y1, .66)]
    link('Track', merge('Track', parts, [st, M['steel'], M['iron']], False)); r = np.random.default_rng(3); K = [stone(r, f'bal{k}', bal, 2) for k in range(6)]; n = 60000; x = np.r_[r.normal(0, 1.05, n)] + x0; y = r.uniform(-14, 34, n); z = -.21 - .20 * smooth(1.2, 2.3, np.abs(x - x0)); scatter('BallastStones', K, np.c_[x, y, z + r.uniform(-.03, .02, n)], r.random((n, 3)) * 6.28, r.uniform(.022, .042, n), r.integers(0, 6, n))


def yard():
    m, N = material('Cinders'); P = N.n('ShaderNodeNewGeometry').outputs['Position']; a = N.n('ShaderNodeTexNoise', Vector=P, Scale=.12, Detail=7).outputs[0]; b = N.n('ShaderNodeTexNoise', Vector=P, Scale=5., Detail=11, Roughness=.7).outputs[0]; wet = N.ramp(a, .52, .60); c = N.mix(N.ramp(b, .3, .7), (.040, .034, .030), (.115, .095, .078)); c = N.mix(N.math('MULTIPLY', N.ramp(a, .42, .34), .8), c, (.075, .080, .035)); N.n('ShaderNodeOutputMaterial', Surface=hazed(N, N.n('ShaderNodeBsdfPrincipled', Base_Color=N.mix(wet, c, (.022, .020, .019)), Roughness=N.math('SUBTRACT', .92, N.math('MULTIPLY', wet, .80)), Normal=N.n('ShaderNodeBump', Height=b, Strength=N.math('SUBTRACT', 1., N.math('MULTIPLY', wet, .9)), Distance=.06)), REACH))
    link('Yard', mesh('Yard', [(-900, -900, -.36), (900, -900, -.36), (900, 1200, -.36), (-900, 1200, -.36)], [(0, 1, 2, 3)], m)); r = np.random.default_rng(8); gm = m_leafy('RankGrass', (.085, .080, .030), (.19, .165, .070), .4, REACH); K = [tuft(r, int(r.integers(35, 60)), h, .2, gm, f'rank{k}') for k, h in enumerate((.34, .26, .45, .20))]; n = 9000; x = np.where(r.random(n) < .5, r.uniform(-14, TX - 2.4, n), r.uniform(TX + 3.1, 26, n)); y = r.uniform(-20, 110, n); k = np.sin(x * .8 + y * .3) + np.sin(y * .7 - x * .2) > .1; x, y = x[k], y[k]; scatter('RankGrass', K, np.c_[x, y, np.full(len(x), -.36)], np.c_[r.normal(0, .1, (len(x), 2)), r.random(len(x)) * 6], r.uniform(.6, 1.3, len(x)), r.integers(0, 4, len(x)), .2)


def town(SMOKE):
    """Mills, sheds and chimneys on the far side of the line."""
    br = [m_brick('BrickA'), m_brick('BrickB', (.115, .058, .042), (.18, .092, .062))]; sl = m_plain('Slate', (.050, .055, .065), .55, 0., .3, REACH, .8, 1.5); st = m_plain('SillStone', (.26, .225, .185), .9, 0., .25, REACH); lit = A.m_glow('MillLight', (1., .58, .24), 5.); dk = m_metal('DarkPane', (.02, .022, .028), .12, 0., .3); r = np.random.default_rng(31); P, W = [], []
    def mill(x, y, L, D, fl, m=0, rot=0.):
        H = fl * 4.1 + 1.; P.append((*box((x, y, H / 2 - .4), (D, L, H)), m)); P.append((*box((x, y, H - .2), (D + .5, L + .5, .5)), 3)); n = int(L // 3.4); h = 2.6; V = np.array([(x - D / 2 - .3, y - L / 2 - .3, H), (x + D / 2 + .3, y - L / 2 - .3, H), (x + D / 2 + .3, y + L / 2 + .3, H), (x - D / 2 - .3, y + L / 2 + .3, H), (x, y - L / 2 - .3, H + h), (x, y + L / 2 + .3, H + h)]); P.append((V, [(0, 3, 5, 4), (1, 4, 5, 2), (0, 4, 1), (3, 2, 5)], 2))
        for f in range(fl):
            for j in range(n):
                yy = y - L / 2 + (j + .5) * L / n; z = 1.9 + f * 4.1; W.append((*box((x - D / 2 - .03, yy, z), (.10, 1.5, 2.3)), 0 if r.random() < .62 else 1)); P.append((*box((x - D / 2 - .10, yy, z - 1.25), (.24, 1.8, .18)), 3)); P.extend([(*box((x - D / 2 - .10, yy + d, z), (.05, .06, 2.3)), 3) for d in (-.36, 0, .36)] + [(*box((x - D / 2 - .10, yy, z + d), (.05, 1.5, .06)), 3) for d in (-.5, .5)])
            for j in range(int(D // 3.6)): xx = x - D / 2 + (j + .5) * D / int(D // 3.6); W.append((*box((xx, y - L / 2 - .03, 1.9 + f * 4.1), (1.5, .10, 2.3)), 0 if r.random() < .6 else 1))
    def sheds(x, y, n, D, w=7.):
        for k in range(n): yy = y + k * w; V = np.array([(x, yy, -.4), (x + D, yy, -.4), (x + D, yy + w, -.4), (x, yy + w, -.4), (x, yy, 5.), (x + D, yy, 5.), (x + D, yy + w, 5.), (x, yy + w, 5.), (x, yy + .6, 8.6), (x + D, yy + .6, 8.6)], float); P.append((V, [(0, 3, 7, 8, 4), (0, 4, 5, 1), (1, 5, 9, 6, 2)], 0)); P.append((V, [(8, 7, 6, 9)], 2)); W.append((np.array([(x + .5, yy + .02, 5.3), (x + D - .5, yy + .02, 5.3), (x + D - .5, yy + .56, 8.3), (x + .5, yy + .56, 8.3)]), [(0, 1, 2, 3)], 0))
    mill(34, 42, 54, 17, 5); mill(58, 96, 64, 18, 6, 1); mill(30, 128, 46, 16, 4, 1); mill(84, 40, 60, 18, 6); sheds(26, -24, 8, 34); mill(40, 206, 70, 20, 6); mill(-52, 178, 60, 18, 5); mill(-84, 240, 80, 20, 6, 1); mill(95, 170, 70, 20, 7, 1); mill(20, 285, 90, 24, 6); mill(-24, 360, 80, 24, 5, 1); C = []
    for x, y, h, q in ((52, 28, 52, 2.1), (47, 74, 62, 2.4), (76, 118, 70, 2.6), (24, 158, 56, 2.2), (62, 180, 74, 2.8), (-38, 206, 60, 2.4), (-70, 262, 76, 2.8), (4, 250, 66, 2.6), (30, 320, 80, 3.), (110, 230, 84, 3.), (-104, 330, 80, 3.)): P.append((*A.tube([(x, y, -1), (x, y, 5), (x, y, h - 4), (x, y, h - 3), (x, y, h - 1.2), (x, y, h)], [q * 1.25, q * 1.05, q * .66, q * .82, q * .86, q * .74], 28), 0 if h % 4 else 1)); C.append((x, y, h))
    link('Town', merge('Town', P, br + [sl, st], False)); link('TownWindows', merge('TownWindows', W, [lit, dk], False)); s = blast.material_('MillSmoke', .50, (.30, .27, .26), far=True, fill=(.16, .10, .09, .05))
    for x, y, h in C: blast.puff(SMOKE, (x, y, h - 1), (-.55, .55, .62), 1, 9.5, s, float(r.random() * 6.28), int(r.integers(26, 34)), 4.)
    pl = m_plain('Pole', (.075, .055, .045), .9, 0., .3, REACH); Q = []
    for y in np.arange(-30, 260, 24.): Q += [(*A.tube([(TX + 3.6, y, -.4), (TX + 3.6, y, 7.6)], [.13, .09], 10), 0)] + [(*box((TX + 3.6, y, z), (1.5, .09, .11)), 0) for z in (7.2, 6.7)] + [(*A.tube([(TX + 3.6 + dx, y + 24 * u, z + .1 - 1.6 * u * (1 - u)) for u in np.linspace(0, 1, 9)], [.012] * 9, 4), 0) for dx in (-.65, .65) for z in (7.2, 6.7)]
    link('Poles', merge('Poles', Q, [pl]))


# ---------------------------------------------------------------- the bullet and the cloth
def bullet(r=.0056, L=.0265):
    """Copper jacket over lead, cut by the rifling, still smoking hot. Points to +Y."""
    m, N = material('Jacket'); P = N.n('ShaderNodeTexCoord').outputs['Object']; x = N.n('ShaderNodeSeparateXYZ', Vector=P); a = N.n('ShaderNodeTexNoise', Vector=N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=P, i1=(1, .12, 1)).outputs[0], Scale=2600, Detail=6, Roughness=.65).outputs[0]; b = N.n('ShaderNodeTexNoise', Vector=P, Scale=420, Detail=8, Roughness=.66).outputs[0]; soot = N.math('MULTIPLY', N.ramp(x.outputs[1], -.004, -.0125), N.ramp(b, .35, .62)); tip = N.ramp(x.outputs[1], .0098, .0104); c = N.mix(N.ramp(b, .35, .7), (.58, .31, .19), (.78, .48, .32)); c = N.mix(tip, c, (.26, .26, .275)); c = N.mix(N.math('MULTIPLY', soot, .85), c, (.02, .018, .017))
    N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Metallic=N.math('SUBTRACT', 1., N.math('MULTIPLY', soot, .8)), Roughness=N.math('ADD', .20, N.math('ADD', N.math('MULTIPLY', a, .22), N.math('MULTIPLY', N.math('ADD', soot, tip), .28))), Normal=N.n('ShaderNodeBump', Height=N.math('ADD', N.math('MULTIPLY', a, .6), b), Strength=.45, Distance=.00012)))
    n, k = 220, 168; y = np.linspace(-L * .48, L * .52, n); t = np.clip((y - .0022) / (L * .52 - .0022), 0, 1); R = r * (1 - t ** 2.15) ** .72; R[-1] = r * .05; R *= 1 - .10 * smooth(-L * .40, -L * .48, y) - .035 * (np.abs(y + .0035) < .0007) - .05 * np.exp(-((y - .0101) / .00016) ** 2); q = np.arange(k) / k * 2 * math.pi; V = []
    for yy, rr in zip(y, R): g = np.cos((q + yy * 62) * 6); cut = .038 * smooth(.55, .72, g) * smooth(.0030, .0018, yy); w = rr * (1 - cut + .010 * smooth(.40, .55, g) * smooth(.72, .55, g) * smooth(.003, .0018, yy)); V.append(np.c_[np.cos(q) * w, np.full(k, yy), np.sin(q) * w])
    f = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)] + [tuple(range(k))[::-1], tuple((n - 1) * k + j for j in range(k))]; o = link('Bullet', mesh('Bullet', np.concatenate(V), f, m)); o.rotation_mode = 'QUATERNION'; return o


def m_canvas():
    """Heavy woven cloth, back-lit; close enough to count the threads."""
    m, N = material('Tarpaulin'); P = N.attr('rest').outputs['Vector']; x = N.n('ShaderNodeSeparateXYZ', Vector=P); S = 5200.; u, v = N.math('MULTIPLY', x.outputs[0], S), N.math('MULTIPLY', x.outputs[2], S); su, sv = N.math('SINE', u), N.math('SINE', v); over = N.math('MULTIPLY', N.math('SINE', N.math('MULTIPLY', u, .5)), N.math('SINE', N.math('MULTIPLY', v, .5))); h = N.math('ADD', N.math('MULTIPLY', N.math('ABSOLUTE', N.math('SINE', N.math('MULTIPLY', u, .5))), N.ramp(over, -.2, .2)), N.math('MULTIPLY', N.math('ABSOLUTE', N.math('SINE', N.math('MULTIPLY', v, .5))), N.ramp(over, .2, -.2)))
    n = N.n('ShaderNodeTexNoise', Vector=P, Scale=9., Detail=9, Roughness=.62).outputs[0]; f = N.n('ShaderNodeTexNoise', Vector=P, Scale=160., Detail=6).outputs[0]; c = N.mix(N.ramp(n, .3, .7), (.47, .40, .29), (.66, .59, .46)); c = N.mix(N.math('MULTIPLY', N.ramp(f, .5, .75), .3), c, (.32, .25, .17)); c = N.mix(N.math('MULTIPLY', N.math('SUBTRACT', 1., h), .45), c, (.20, .15, .10)); b = N.n('ShaderNodeBump', Height=h, Strength=.8, Distance=.0005); s = N.n('ShaderNodeMixShader', i0=.45, i1=N.n('ShaderNodeBsdfDiffuse', Color=c, Normal=b), i2=N.n('ShaderNodeBsdfTranslucent', Color=c, Normal=b)); N.n('ShaderNodeOutputMaterial', Surface=s); return m


def cloth(hit, last, tip, r=.0056):
    """A stretched sheet at y = 0 that swells, splits into petals and springs back as the bullet passes. tip(t): place of the bullet's point along y."""
    k, nr = 9, 26; r0 = .0165; rg = np.random.default_rng(14); per = 14; V, F, info = [], [], []; cuts = np.sort((np.arange(k) + rg.uniform(-.28, .28, k)) / k * 2 * math.pi); cuts = np.r_[cuts, cuts[0] + 2 * math.pi]
    for p in range(k):                                                                    # petals: from the root ring to the middle
        a0, a1 = cuts[p], cuts[p + 1]; ln = rg.uniform(.82, 1.); o = len(V)
        for i in range(nr):
            s = i / (nr - 1) * ln
            for j in range(per): w = j / (per - 1); jag = .06 * rg.normal() * s; a = a0 + (a1 - a0) * min(1, max(0, w + (jag if 0 < j < per - 1 else abs(jag) * (1 if j == 0 else -1)))); info.append((a, r0 * (1 - s), s, p, w)); V.append((math.cos(a) * r0 * (1 - s), 0, math.sin(a) * r0 * (1 - s)))
        F += [(o + i * per + j, o + i * per + j + 1, o + (i + 1) * per + j + 1, o + (i + 1) * per + j) for i in range(nr - 1) for j in range(per - 1)]
    o = len(V); q = np.concatenate([np.linspace(cuts[p], cuts[p + 1], per) for p in range(k)]); R = np.r_[r0, r0 * np.exp(np.linspace(.08, math.log(2.2 / r0), 52))]
    for rr in R: V += [(math.cos(a) * rr, 0, math.sin(a) * rr) for a in q]; info += [(a, rr, 0, -1, 0) for a in q]
    m_ = len(q); F += [(o + i * m_ + j, o + i * m_ + (j + 1) % m_, o + (i + 1) * m_ + (j + 1) % m_, o + (i + 1) * m_ + j) for i in range(len(R) - 1) for j in range(m_)]
    V = np.array(V); I = np.array(info); whole = V.copy(); g_ = (I[:, 3] >= 0) & ((I[:, 4] < .001) | (I[:, 4] > .999)); ak = np.array([cuts[int(p) + (1 if w > .5 else 0)] for p, w in I[g_][:, 3:5]]); whole[g_, 0] = np.cos(ak) * r0 * (1 - I[g_, 2]); whole[g_, 2] = np.sin(ak) * r0 * (1 - I[g_, 2]); pe = I[:, 3] >= 0; far_ = np.array([I[(I[:, 3] == p_), 2].max() for p_ in range(k)])[I[pe, 3].astype(int)]; ang_ = np.arctan2(whole[pe, 2], whole[pe, 0]); ra_ = r0 * (1 - I[pe, 2] / far_); tip_ = ra_ < 1e-6; whole[pe, 0], whole[pe, 2] = np.cos(ang_) * ra_, np.sin(ang_) * ra_; me = mesh('Sheet', V, F, m_canvas()); me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', V.astype(np.float32).ravel()); ob = link('Sheet', me); shapes = []; flap = rg.uniform(.75, 1.15, k); late = rg.uniform(0, .5, k)
    for t in range(0, last + 2):
        y = tip(t); a, rr, s, p, w = I.T; c_ = min(1, max(0, (t - hit + 5) / 5)); X = whole * (1 - c_) + V * c_; push = .010 * np.clip((y + .010) / .016, 0, 1) * (np.exp(-max(0, t - hit) / 9.) if t > hit else 1.) + (.0022 * np.exp(-max(0, t - hit) / 14.) * math.sin((t - hit) * .9) if t > hit else 0); bul = push * np.exp(-np.maximum(rr - (0 if t <= hit else 0), 0) / .013) + .0035 * np.sin(rr * 26 - t * .16) * smooth(.03, .5, rr); X[:, 1] = bul
        if t > hit:
            e = t - hit; pet = p >= 0; pi = p.astype(int); th = np.zeros(len(V)); up = np.clip(e / 3.5, 0, 1); th = np.where(pet, (1.72 * up * up * (3 - 2 * up) * np.exp(-np.maximum(0, e - 4 - 4 * late[pi]) / 26.) + .75 * (1 - np.exp(-np.maximum(0, e - 6) / 26.))) * flap[pi] + .16 * np.exp(-np.maximum(0, e - 4) / 18.) * np.sin(e * .85 + pi * 2.1) * up, 0); d = s * r0; curl = th * (1 + .35 * s); root = push * math.exp(-r0 / .013); X[pet, 0] = (np.cos(a) * (r0 - d * np.cos(curl)))[pet]; X[pet, 2] = (np.sin(a) * (r0 - d * np.cos(curl)))[pet]; X[pet, 1] = (root + d * np.sin(curl))[pet]
        else: X[:, 1] = np.where(rr < r0 * 1.2, np.maximum(X[:, 1], np.minimum(y - np.maximum(0, rr - .0012) * .9, .03) if y > 0 else X[:, 1]), X[:, 1])
        shapes.append(X)
    return ob, shapes


def fluff(hit, at, last, n=260, seed=3):
    """Broken threads and dust thrown out with the bullet, slowing in the air."""
    rg = np.random.default_rng(seed); m = m_canvas(); m.name = 'Fluff'; V, F, C, D = [], [], [], []
    for i in range(n):
        L = rg.uniform(.0008, .0075) if i < n * .6 else rg.uniform(.0002, .0006); w = rg.uniform(.00005, .00011) if i < n * .6 else L * .6; d = rg.normal(0, 1, 3); d /= np.linalg.norm(d); a, b, _ = A.frame(d); c = rg.normal(0, .3) * L; o = len(V); pts = [d * L * (u - .5) + a * c * math.sin(math.pi * u) for u in np.linspace(0, 1, 6)]
        for p in pts: V += [p + b * w, p - b * w + a * w * .4]
        F += [(o + 2 * j, o + 2 * j + 1, o + 2 * j + 3, o + 2 * j + 2) for j in range(5)]; q = rg.random() * 6.283; v = np.array([math.cos(q) * rg.uniform(.05, 1.), 0, math.sin(q) * rg.uniform(.05, 1.)]) * .030; v[1] = rg.uniform(.01, .11) * (1.2 if rg.random() < .5 else .5); C += [v] * 12; D += [rg.normal(0, .8, 3)] * 12
    V, C, D = map(np.array, (V, C, D)); me = mesh('Fluff', V, F, m); me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', V.astype(np.float32).ravel()); ob = link('Fluff', me); S = []
    for t in range(0, last + 2):
        e = max(0, t - hit) / 24; k = (1 - math.exp(-e * 1.9)) / 1.9; ang = D * e * 2.2; X = V + np.cross(ang, V); S.append(np.zeros_like(V) - [0, 9, 0] if t < hit else X + C * k * 2.0 + [0, .004, 0])
    return ob, S
