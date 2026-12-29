"""Rockets and what they reach: the Moon rocket on its pad, the Earth from orbit, a space station, the starship. Rockets stand along +Z with the engine deck at z = 0."""
import bpy, math
import numpy as np
from mathutils import Vector, Quaternion, Matrix
from caveman_look import Nodes, material, link, smooth
from siege import merge, box
from savanna import mesh
import astronaut as A


# ---------------------------------------------------------------- skins
def m_hull(name, base=(.74, .74, .72), black=(), ribs=(), frost=(), r=5., panel=(2.6, 3.0), rough=.42, metal=0., grime=.5, spec=.5):
    """The skin of a round body. black: (z from, z to, phase) quarters painted black; ribs: (z from, z to) corrugated bands; frost: (z from, z to) where the cold tank has grown ice."""
    m, N = material(name); P = N.n('ShaderNodeTexCoord').outputs['Object']; x = N.n('ShaderNodeSeparateXYZ', Vector=P); X, Y, Z = x.outputs; an = N.math('ARCTAN2', Y, X); u = N.math('MULTIPLY', an, r); band = lambda a, b, e=.02: N.math('MULTIPLY', N.ramp(Z, a - e, a + e), N.ramp(Z, b + e, b - e)); cyl = lambda sx, sz: N.n('ShaderNodeCombineXYZ', X=N.math('MULTIPLY', N.math('COSINE', an), r * sx), Y=N.math('MULTIPLY', N.math('SINE', an), r * sx), Z=N.math('MULTIPLY', Z, sz)).outputs[0]
    uv = N.n('ShaderNodeCombineXYZ', X=u, Y=Z, Z=0.).outputs[0]; br = N.n('ShaderNodeTexBrick', dict(offset=.5), Vector=uv, Color1=(.3, .3, .3, 1), Color2=(.7, .7, .7, 1), Mortar=(.5, .5, .5, 1), Scale=1., Mortar_Size=.011, Brick_Width=panel[0], Row_Height=panel[1]); tone = N.n('ShaderNodeSeparateColor', Color=br.outputs[0]).outputs[0]; ln = br.outputs[1]; w = N.n('ShaderNodeVectorMath', dict(operation='FRACTION'), i0=N.n('ShaderNodeVectorMath', dict(operation='SCALE'), i0=uv, Scale=1 / .16).outputs[0]).outputs[0]; near = N.n('ShaderNodeTexBrick', dict(offset=.5), Vector=uv, Color1=(0, 0, 0, 1), Color2=(0, 0, 0, 1), Mortar=(1, 1, 1, 1), Scale=1., Mortar_Size=.10, Brick_Width=panel[0], Row_Height=panel[1]).outputs[1]; riv = N.math('MULTIPLY', N.ramp(N.n('ShaderNodeVectorMath', dict(operation='DISTANCE'), i0=w, i1=(.5, .5, 0)).outputs['Value'], .09, .15, 1, 0), near)
    a = N.n('ShaderNodeTexNoise', Vector=cyl(1.6, .16), Scale=1., Detail=8, Roughness=.62).outputs[0]; b = N.n('ShaderNodeTexNoise', Vector=P, Scale=.55, Detail=8, Roughness=.62).outputs[0]; f = N.n('ShaderNodeTexNoise', Vector=P, Scale=7., Detail=8, Roughness=.7).outputs[0]; blk = None; rib = None; ice = None
    for z0, z1, ph in black: k = N.math('MULTIPLY', band(z0, z1), N.math('GREATER_THAN', N.math('SINE', N.math('ADD', N.math('MULTIPLY', an, 2.), ph)), 0.) if ph is not None else 1.); blk = k if blk is None else N.math('MAXIMUM', blk, k)
    for z0, z1 in ribs: k = band(z0, z1, .05); rib = k if rib is None else N.math('MAXIMUM', rib, k)
    for z0, z1 in frost: k = band(z0, z1, 1.2); ice = k if ice is None else N.math('MAXIMUM', ice, k)
    c = N.mix(N.math('MULTIPLY', N.math('SUBTRACT', tone, .5), .35), base, tuple(.55 * v for v in base)); c = N.mix(blk, c, (.016, .016, .017)) if blk is not None else c; c = N.mix(N.math('MULTIPLY', N.ramp(a, .45, .75), grime), c, N.mix(.6, c, (.10, .085, .07))); c = N.mix(N.math('MULTIPLY', ln, .35), c, (.05, .05, .05)); h = N.math('ADD', N.math('MULTIPLY', ln, -.5), N.math('MULTIPLY', riv, .5)); ro = N.math('ADD', rough, N.math('MULTIPLY', N.math('SUBTRACT', b, .5), .35)); s = 0.
    if rib is not None: h = N.math('ADD', h, N.math('MULTIPLY', N.math('MULTIPLY', N.math('SINE', N.math('MULTIPLY', an, 216.)), rib), 1.6))
    if ice is not None: s = N.math('MULTIPLY', N.ramp(N.math('ADD', N.math('MULTIPLY', a, .55), N.math('MULTIPLY', b, .55)), .40, .60), ice); c = N.mix(N.math('MULTIPLY', s, .92), c, N.mix(f, (.70, .76, .82), (.90, .93, .95))); h = N.math('ADD', h, N.math('MULTIPLY', N.math('MULTIPLY', s, f), 6.)); ro = N.math('ADD', ro, N.math('MULTIPLY', s, .3))
    p = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Metallic=metal, Roughness=ro, Normal=N.n('ShaderNodeBump', Height=h, Strength=.7, Distance=.012)); N.set(p, 'Specular IOR Level', spec); N.n('ShaderNodeOutputMaterial', Surface=p); return m


def m_plume(name, core, edge, power, L, soft=2., glow=True):
    """Fire seen as a glowing column that thins out towards its rim and its end. Object space: the column hangs down from z = 0."""
    m, N = material(name); P = N.n('ShaderNodeTexCoord').outputs['Object']; x = N.n('ShaderNodeSeparateXYZ', Vector=P); g = N.n('ShaderNodeNewGeometry'); fc = N.math('ABSOLUTE', N.n('ShaderNodeVectorMath', dict(operation='DOT_PRODUCT'), i0=g.outputs['Normal'], i1=g.outputs['Incoming']).outputs['Value']); T = N.n('ShaderNodeValue'); t = T.outputs[0]
    for f in (0, 240): t.default_value = f * 1.; t.keyframe_insert('default_value', frame=f)
    for c in m.node_tree.animation_data.action.fcurves: c.extrapolation = 'LINEAR'; [setattr(k, 'interpolation', 'LINEAR') for k in c.keyframe_points]
    fl = N.n('ShaderNodeTexNoise', Vector=N.n('ShaderNodeCombineXYZ', X=x.outputs[0], Y=x.outputs[1], Z=N.math('ADD', N.math('MULTIPLY', x.outputs[2], .22), N.math('MULTIPLY', t, .55))).outputs[0], Scale=.8, Detail=6, Roughness=.62).outputs[0]; u = N.math('DIVIDE', N.math('MULTIPLY', x.outputs[2], -1.), L); a = N.math('MULTIPLY', N.math('POWER', fc, soft), N.math('MULTIPLY', N.ramp(u, 1., .25), N.ramp(fl, .18, .62, .35, 1.))); k = N.mix(N.math('MULTIPLY', a, N.ramp(u, .75, 0.)), edge, core); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeMixShader', i0=N.math('MINIMUM', N.math('MULTIPLY', a, 1.5), 1.), i1=N.n('ShaderNodeBsdfTransparent'), i2=N.n('ShaderNodeEmission', Color=k, Strength=power))); return m


ring = lambda z, r, h=.12, t=.10, k=96: A.lathe([(r - t, -h), (r, -h), (r, h), (r - t, h)], np.array([0, 0, z], float), (0, 0, 1), k)
turn = lambda prof, k=128: A.tube([(0, 0, z) for z, _ in prof], [r for _, r in prof], k, True, up=(1, 0, 0))


def bell(r0, r1, L, at=(0, 0, 0), hot=None):
    """Engine nozzle opening downwards, with cooling bands."""
    u = np.linspace(0, 1, 22); prof = [(-L * a, r0 + (r1 - r0) * (1 - (1 - a) ** 1.9) ** .8) for a in u]; o = [(*A.tube([(at[0], at[1], at[2] + z) for z, _ in prof], [r for _, r in prof], 44, False, up=(1, 0, 0)), 0), (*A.tube([(at[0], at[1], at[2] + z) for z, _ in prof], [r * .965 for _, r in prof], 44, False, up=(1, 0, 0)), 1)]
    return o + [(np.array(v) + at, f, 0) for z, r in prof[3::3] for v, f in [ring(z, r + .035 * r1, .03 * r1, .05 * r1, 44)]]


# ---------------------------------------------------------------- 1969
def moon_rocket(low=True, high=True):
    """Two pieces, so that they can part: first stage; everything above it."""
    B1 = [(3., 10.5, 0.), (18.2, 22.5, None), (38.5, 42., 0.)]; h1 = m_hull('Stage1', (.60, .60, .585), B1, [(18.2, 22.5), (38.5, 42.)], [(23., 38.)]); h2 = m_hull('Stage2', (.60, .60, .585), [(42., 47.5, 1.57), (62., 66.8, None), (85.2, 86.2, None)], [(42., 47.5), (62., 66.8), (67.4, 72.8)], [(48.5, 61.), (74., 84.)]); dk = m_hull('EngineIron', (.13, .12, .115), r=2., grime=.7, metal=.7); sm = m_hull('SilverModule', (.62, .62, .63), r=2., metal=.85, rough=.3); st = m_hull('StageSteel', (.36, .36, .37), r=1., metal=.6); wh = m_hull('WhiteParts', (.72, .72, .70), r=2.); O = []; M = [dk, bpy.data.materials.get('NozzleIn') or m_hull('NozzleIn', (.05, .04, .035), r=1.5), h1, st, wh]
    if low:
        P = [(*turn([(3., 5.03), (3.2, 5.05), (18, 5.05), (18.2, 5.05), (22.5, 5.05), (42, 5.05)]), 2), (*turn([(1.2, 4.6), (3., 5.03)]), 0)] + [(*ring(z, 5.13), 4) for z in (3.1, 10.6, 18.1, 22.6, 38.4, 41.9)]
        for k in range(5): a = k * math.pi / 2 + math.pi / 4; at = (0, 0, .6) if k == 4 else (3.75 * math.cos(a), 3.75 * math.sin(a), .6); P += bell(.55, 1.80, 5.4, at) + [(*A.tube([(at[0], at[1], 1.8), (at[0], at[1], .4)], [.9, .6], 24), 0)]
        for k in range(4):
            a = k * math.pi / 2 + math.pi / 4; d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0]); P.append((*A.tube([d * 4.6 + [0, 0, -.6], d * 4.5 + [0, 0, 4.2], d * 4.2 + [0, 0, 8.6]], [1.75, 1.15, .12], 40, True, (1, 1), (1, 0, 0)), 2)); V = np.array([d * 5.6 + [0, 0, 1.0] + s * .14, d * 8.3 + [0, 0, .5] + s * .05, d * 8.0 + [0, 0, 2.6] + s * .05, d * 5.4 + [0, 0, 6.2] + s * .10, d * 5.6 + [0, 0, 1.0] - s * .14, d * 8.3 + [0, 0, .5] - s * .05, d * 8.0 + [0, 0, 2.6] - s * .05, d * 5.4 + [0, 0, 6.2] - s * .10]); P.append((V, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3)], 4))
        for a, r in ((.35, .22), (2.2, .16), (3.9, .22), (5.2, .13)): c, s = math.cos(a), math.sin(a); P.append((*A.tube([(c * 5.12, s * 5.12, z) for z in (4., 38.)], [r] * 2, 14), 4)); P += [(*box((c * 5.2, s * 5.2, z), (.6, .6, .35), a), 3) for z in np.arange(7, 38, 4.4)]
        for a in np.arange(12) * .5236: c, s = math.cos(a), math.sin(a); P.append((*box((c * 5.09, s * 5.09, 24.2), (.30, .9, .5), a), 3))
        O.append(link('FirstStage', merge('FirstStage', P, M)))
    if high:
        P = [(*turn([(42.05, 5.05), (47.5, 5.05), (62, 5.05), (66.8, 5.05), (67.2, 5.04), (73., 3.32), (73.4, 3.30), (85.2, 3.30), (86.2, 3.30), (86.4, 3.29), (94.6, 1.97)]), 2)] + [(*ring(z, r), 4) for z, r in ((42.2, 5.13), (47.6, 5.13), (62., 5.13), (66.9, 5.12), (73.2, 3.40), (85.1, 3.38), (86.3, 3.38), (94.5, 2.02))] + bell(.35, 1.0, 2.6, (0, 0, 42.2)) + [q for k in range(4) for q in bell(.35, 1.0, 2.6, (2.7 * math.cos(k * 1.5708), 2.7 * math.sin(k * 1.5708), 42.2))] + [(*turn([(41.95, .3), (42.06, 5.0)]), 0)]
        P += [(*turn([(94.6, 1.97), (99.2, 1.97)]), 5), (*turn([(99.2, 1.97), (99.5, 1.99), (102.6, .72), (102.9, .55)]), 4), (*turn([(104.9, .33), (105.0, .36), (110.6, .36), (111., .30), (111.6, .10), (112.6, .03)]), 4)]; lat = [(.62, 102.9), (.30, 104.9)]
        for k in range(4): a, b = k * 1.5708, (k + 1) * 1.5708; q = lambda i, w: (lat[i][0] * math.cos(w), lat[i][0] * math.sin(w), lat[i][1]); P += [(*A.tube([q(0, a), q(1, a)], [.045] * 2, 8), 3), (*A.tube([q(0, a), q(1, b)], [.03] * 2, 6), 3)]; P.append((*A.tube([(.33 * math.cos(a), .33 * math.sin(a), 105.3), (.62 * math.cos(a), .62 * math.sin(a), 104.7)], [.09, .15], 12), 3))
        for k in range(4): a = k * 1.5708 + .4; P += [(*box((2.06 * math.cos(a), 2.06 * math.sin(a), 97.9), (.25, .5, .5), a), 3)]
        for a, r in ((.35, .2), (3.6, .2)): c, s = math.cos(a), math.sin(a); P.append((*A.tube([(c * 5.12, s * 5.12, z) for z in (48., 61.)], [r] * 2, 14), 4)); P.append((*A.tube([(c * 3.38, s * 3.38, z) for z in (74., 85.)], [r * .7] * 2, 12), 4))
        O.append(link('UpperStages', merge('UpperStages', P, [dk, M[1], h2, st, wh, sm])))
    for o in O: o.data.set_sharp_from_angle(angle=math.radians(35)); o.rotation_mode = 'QUATERNION'
    return O


def launch_tower(x0=15.5, w=11., H=118., level=8.4):
    """Red steel: columns, braces, decks, lifts, lamps. Returns the arms, each hinged at the tower."""
    red = m_hull('TowerRed', (.40, .070, .030), r=8., grime=.65, rough=.55); gr = m_hull('TowerGrey', (.20, .20, .20), r=8., grime=.6, rough=.6); lamp = A.m_glow('TowerLamp', (1., .82, .58), 22.); P = []; r = np.random.default_rng(3); c = [(x0, -w / 2), (x0 + w, -w / 2), (x0 + w, w / 2), (x0, w / 2)]; T = lambda a, b, q, m=0, k=6: P.append((*A.tube([a, b], [q, q], k), m)); Z = np.arange(-6, H, level)
    for x, y in c: T((x, y, -6), (x, y, H), .34, 0, 10)
    for i, z in enumerate(Z):
        for k in range(4):
            a, b = c[k], c[(k + 1) % 4]; T((*a, z), (*b, z), .22); m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if z + level <= H + 1: T((*a, z), (*m, z + level), .14); T((*b, z), (*m, z + level), .14)
            for h in (.55, 1.1): T((*a, z + h), (*b, z + h), .035, 1, 5)
            for u in np.linspace(0, 1, 7): p = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u); T((*p, z), (*p, z + 1.1), .03, 1, 4)
        P.append((*box((x0 + w / 2, 0, z - .1), (w, w, .14)), 1))
        for u in (0, .5, 1): P.append((*box((x0 + .3, -w / 2 + w * u, z + 2.6), (.30, .30, .22)), 2))
        for _ in range(5): P.append((*box((x0 + r.uniform(1, w - 1), r.uniform(-w / 2 + 1, w / 2 - 1), z + .9), (r.uniform(.6, 2.2), r.uniform(.6, 2.2), r.uniform(1., 2.4))), int(r.integers(0, 2))))
    P += [(*box((x0 + w * .6, 0, H / 2 - 3), (3.2, 3.2, H)), 1), (*A.tube([(x0 + 2, 3, -6), (x0 + 2, 3, H)], [.35] * 2, 10), 1), (*A.tube([(x0 + 3, 3, -6), (x0 + 3, 3, H)], [.22] * 2, 10), 0)]; T((x0 + w / 2, 0, H), (x0 + w / 2, 0, H + 22), .3); T((x0 + w / 2 - 14, 0, H + 7), (x0 + w / 2 + 12, 0, H + 7), .45); link('Tower', merge('Tower', P, [red, gr, lamp])); arms = []
    for z, L, d in ((20., 9.6, 1.6), (30., 9.8, 1.8), (46., 9.8, 1.9), (59., 9.8, 1.9), (75., 11.4, 1.7), (88., 12., 1.6), (99.5, 13., 1.8)):
        Q = []; t = lambda a, b, q, m=0: Q.append((*A.tube([a, b], [q, q], 6), m))
        for y in (-1.1, 1.1):
            for h in (0, d): t((0, y, h), (-L, y, h * .8), .11)
            for u in np.linspace(0, 1, 8)[:-1]: t((-L * u, y, 0), (-L * (u + 1 / 7), y, d * .85), .06); t((-L * u, y, 0), (-L * u, y, d * .9), .06)
        Q += [(*box((-L / 2, 0, 0), (L, 2.1, .10)), 1), (*box((-L + .4, 0, d * .45), (1.1, 2.4, d * 1.1)), 1)] + [(*A.tube([(0, y, d * .3), (-L * .5, y, -.5), (-L, y * .6, d * .3)], [.13] * 3, 8), 1) for y in (-.6, 0, .6)]; o = link('Arm', merge('Arm', Q, [red, gr])); o.location = (x0, 0, z); arms.append(o)
    return arms


# ---------------------------------------------------------------- from orbit
def earth(R=63710., alt=4100., sun=None, turn=(.62, .35, 1.1), drift=(0., 1)):
    """One unit is a hundred metres. Seen from the night side with dawn on the rim: cities, cloud, a hair of blue air."""
    def svec(N):
        c = N.n('ShaderNodeCombineXYZ')
        for t in range(0, drift[1] + 2):
            for k, v in enumerate(sun(t)): c.inputs[k].default_value = v; c.inputs[k].keyframe_insert('default_value', frame=t)
        return c.outputs[0]
    m, N = material('Earth'); P = N.n('ShaderNodeTexCoord').outputs['Object']; q = N.n('ShaderNodeVectorMath', dict(operation='SCALE'), i0=P, Scale=1. / R).outputs[0]; ro = N.n('ShaderNodeVectorRotate', dict(rotation_type='EULER_XYZ'), Vector=q, Rotation=turn)
    for t, x in ((0, 0.), (drift[1], drift[0])): ro.inputs['Rotation'].default_value = (turn[0] + x, turn[1], turn[2]); ro.inputs['Rotation'].keyframe_insert('default_value', frame=t)
    for k in [k for f_ in m.node_tree.animation_data.action.fcurves for k in f_.keyframe_points]: k.interpolation = 'LINEAR'
    q = ro.outputs[0]; n = lambda s, d=8, r=.6, v=q, w=0.: N.n('ShaderNodeTexNoise', Vector=v, Scale=s, Detail=d, Roughness=r, Distortion=w).outputs[0]
    land = N.ramp(n(3.3, 13, .56), .485, .497); mt = n(24., 10, .6); green = N.mix(N.ramp(n(6.), .4, .6), (.030, .048, .016), (.17, .125, .070)); green = N.mix(N.ramp(mt, .55, .75), green, (.20, .165, .125)); c = N.mix(land, (.006, .016, .040), green); cl = N.math('MULTIPLY', N.ramp(n(5.2, 14, .60, q, 1.3), .52, .70), N.ramp(n(19., 11, .62, q, .6), .28, .60)); c = N.mix(cl, c, (.74, .76, .79)); up = N.n('ShaderNodeNewGeometry').outputs['Normal']; s = N.n('ShaderNodeVectorMath', dict(operation='DOT_PRODUCT'), i0=up, i1=svec(N)).outputs['Value']; night = N.ramp(s, .04, -.10)
    dens = N.math('MULTIPLY', N.ramp(n(9., 6, .6), .47, .66), land); web = None                                                      # towns: bright knots, strung along roads
    for sc, w, k in ((150., .020, .55), (420., .035, .40), (1100., .06, .30)): v = N.n('ShaderNodeTexVoronoi', dict(feature='DISTANCE_TO_EDGE'), Vector=q, Scale=sc).outputs['Distance']; e = N.math('MULTIPLY', N.ramp(v, w, 0.), k); web = e if web is None else N.math('ADD', web, e)
    kn = N.ramp(N.n('ShaderNodeTexVoronoi', dict(feature='F1'), Vector=q, Scale=62.).outputs['Distance'], .20, .0); kn2 = N.ramp(N.n('ShaderNodeTexVoronoi', dict(feature='F1'), Vector=q, Scale=240.).outputs['Distance'], .22, .02); gr = n(2600., 4, .7); L = N.math('MULTIPLY', N.math('ADD', N.math('MULTIPLY', N.math('POWER', kn, 1.7), 2.6), N.math('ADD', N.math('MULTIPLY', kn2, .75), N.math('MULTIPLY', web, .55))), N.math('MULTIPLY', dens, N.ramp(gr, .42, .66))); L = N.math('MULTIPLY', L, N.math('MULTIPLY', night, N.math('SUBTRACT', 1., N.math('MULTIPLY', cl, .85))))
    e1 = N.n('ShaderNodeVectorMath', dict(operation='SCALE'), i0=N.mix(gr, (1., .50, .17), (1., .76, .46)), Scale=N.math('MULTIPLY', L, 2.6)).outputs[0]; p = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=N.math('ADD', .35, N.math('MULTIPLY', N.math('MAXIMUM', land, cl), .6)), Emission_Color=e1, Emission_Strength=1., Normal=N.n('ShaderNodeBump', Height=N.math('ADD', N.math('MULTIPLY', cl, .6), N.math('MULTIPLY', N.math('MULTIPLY', mt, land), .3)), Strength=.5, Distance=260.)); N.n('ShaderNodeOutputMaterial', Surface=p); m.cycles.emission_sampling = 'NONE'
    def cap(name, r, mat, deg=26., n1=420, n2=1200): t = np.radians(np.linspace(0, deg, n1)); a = np.arange(n2) / n2 * 6.28318; V = np.stack([np.outer(np.sin(t), np.cos(a)) * r, np.outer(np.sin(t), np.sin(a)) * r, np.repeat(np.cos(t)[:, None], n2, 1) * r], -1).reshape(-1, 3); i = np.arange(n1 * n2).reshape(n1, n2); j = np.roll(i, -1, 1); F = np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4); me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(len(F) * 4); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32) * 4); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', [True] * len(F)); me.materials.append(mat); o = link(name, me); o.location = (0, 0, -R - alt); return o
    g = cap('EarthBall', R, m); a, N = material('Air'); geo = N.n('ShaderNodeNewGeometry'); vec = lambda op, x, y=None: N.n('ShaderNodeVectorMath', dict(operation=op), i0=x, **({} if y is None else dict(i1=y)))                      # light scattered along the line of sight, from where that line comes closest to the ground
    I = geo.outputs['Incoming']; Q = N.n('ShaderNodeTexCoord').outputs['Object']; tca = vec('DOT_PRODUCT', Q, I).outputs['Value']; T = vec('SUBTRACT', Q, N.n('ShaderNodeVectorMath', dict(operation='SCALE'), i0=I, Scale=tca).outputs[0]).outputs[0]; d = vec('LENGTH', T).outputs['Value']; h = N.math('SUBTRACT', d, R); s = vec('DOT_PRODUCT', vec('NORMALIZE', T).outputs[0], svec(N)).outputs['Value']; day = N.math('POWER', N.ramp(s, -.24, .05), 1.6); up = N.math('MAXIMUM', h, 0.); dn = N.math('SQRT', N.math('MAXIMUM', N.math('SUBTRACT', 1., N.math('POWER', N.math('DIVIDE', d, R), 2.)), 0.))
    lum = N.math('MULTIPLY', N.math('EXPONENT', N.math('DIVIDE', up, -150.)), N.math('MULTIPLY', N.math('EXPONENT', N.math('DIVIDE', dn, -.055)), N.ramp(h, -40., 25., .45, 1.))); col = N.mix(N.ramp(up, 60., 210.), N.mix(N.ramp(up, 0., 75.), (1., .34, .10), (1., .66, .38)), N.mix(N.ramp(up, 210., 420.), (.42, .60, 1.), (.06, .20, 1.))); col = N.mix(N.ramp(dn, .0, .10), col, (.20, .34, .80)); em = N.n('ShaderNodeEmission', Color=col, Strength=N.math('MULTIPLY', N.math('MULTIPLY', lum, day), N.math('MULTIPLY', N.math('SUBTRACT', 1., geo.outputs['Backfacing']), 5.)))
    N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeAddShader', i0=N.n('ShaderNodeBsdfTransparent'), i1=em)); a.cycles.emission_sampling = 'NONE'; H = cap('AirShell', R * 1.0125, a); H.visible_shadow = H.visible_diffuse = H.visible_glossy = False; return g


def m_solar():
    m, N = material('SolarCells'); P = N.n('ShaderNodeTexCoord').outputs['Object']; x = N.n('ShaderNodeSeparateXYZ', Vector=P); uv = N.n('ShaderNodeCombineXYZ', X=x.outputs[0], Y=x.outputs[2], Z=0.).outputs[0]; b = N.n('ShaderNodeTexBrick', dict(offset=0.), Vector=uv, Color1=(.012, .020, .075, 1), Color2=(.022, .032, .105, 1), Mortar=(.34, .30, .22, 1), Scale=1., Mortar_Size=.028, Brick_Width=.52, Row_Height=.52); back = N.n('ShaderNodeNewGeometry').outputs['Backfacing']; p = N.n('ShaderNodeBsdfPrincipled', Base_Color=N.mix(back, b.outputs[0], (.42, .25, .10)), Roughness=.24, Metallic=.35, Emission_Color=(.9, .42, .13, 1), Emission_Strength=0.); N.n('ShaderNodeOutputMaterial', Surface=p); return m


def station():
    """A long truss with eight wings of cells and a cluster of modules. X along the truss, about 100 m."""
    wh = m_hull('ModuleWhite', (.66, .66, .64), r=2.1, panel=(1.4, 1.1), grime=.35); fo = m_hull('Foil', (.55, .36, .13), r=1.8, metal=.9, rough=.35, panel=(.6, .5)); gr = m_hull('TrussGrey', (.36, .36, .37), r=1., metal=.5); so = m_solar(); wn = A.m_glow('StationWindow', (1., .78, .48), 5.); P = []; T = lambda a, b, q, m=2, k=6: P.append((*A.tube([a, b], [q, q], k), m)); c = [(-1.6, -1.2), (1.6, -1.2), (1.6, 1.2), (-1.6, 1.2)]; X = np.linspace(-48, 48, 31)
    for i, x in enumerate(X[:-1]):
        for k in range(4): (y, z), (y2, z2) = c[k], c[(k + 1) % 4]; T((x, y, z), (X[i + 1], y, z), .10); T((x, y, z), (x, y2, z2), .07); T((x, y, z), (X[i + 1], y2, z2), .05)
        if i % 3 == 1: P.append((*box((x + 1.5, 0, 0), (1.7, 2., 1.5)), 0 if i % 2 else 1))
    for sx in (-1, 1):
        for x in (sx * 31., sx * 45.5):
            for sy in (-1, 1): T((x, sy * 1.5, 0), (x, sy * 36, 0), .16, 2, 8); P += [(np.array([(x + a, sy * 3.6, 0), (x + b, sy * 3.6, 0), (x + b, sy * 35, 0), (x + a, sy * 35, 0)]), [(0, 1, 2, 3)], 3) for a, b in ((-5.6, -.5), (.5, 5.6))]; P += [(*box((x, sy * y, 0), (11.6, .18, .12)), 2) for y in (3.5, 35.1)]
        P += [(np.array([(sx * 13 + a, -2 - 0, -2.), (sx * 13 + a + 3.2, -2, -2.), (sx * 13 + a + 3.2, -2, -17), (sx * 13 + a, -2, -17)]), [(0, 1, 2, 3)], 0) for a in (-5.4, -1.6, 2.2)]
    mod = lambda a, b, r=2.1, m=0: P.append((*A.tube([a, np.array(a) + (np.array(b) - a) * .03, np.array(a) + (np.array(b) - a) * .09, np.array(a) + (np.array(b) - a) * .91, np.array(a) + (np.array(b) - a) * .97, b], [r * .5, r * .78, r, r, r * .78, r * .5], 40), m)); z = -4.2
    for a, b, r, m in (((0, -20, z), (0, -11.5, z), 2.1, 0), ((0, -11, z), (0, -2.5, z), 2.1, 0), ((0, -2, z), (0, 6, z), 2.2, 0), ((0, 6.5, z), (0, 13.5, z), 2., 1), ((0, 14, z), (0, 26, z), 2.05, 0), ((-9.4, -13, z), (-2.3, -13, z), 2.1, 0), ((2.3, -13, z), (12.6, -13, z), 2.1, 0), ((0, 9, z - 2.2), (0, 9, z - 8.5), 1.5, 1), ((0, -6, z - 2.2), (0, -6, z - 6.6), 1.5, 0), ((0, 22, z + 2), (0, 22, z + 7), 1.3, 1)): mod(a, b, r, m)
    P += [(*A.tube([(0, -6, z - 6.6), (0, -6, z - 7.5), (0, -6, z - 8.1)], [1.5, 1.3, .6], 7), 4)]
    for y in np.arange(-19, 25, 3.1):
        for s in (-1, 1): P.append((*box((s * 2.12, y, z + .5), (.05, .42, .42)), 4))
    o = link('Station', merge('Station', P, [wh, fo, gr, so, wn])); o.data.set_sharp_from_angle(angle=math.radians(35)); o.rotation_mode = 'QUATERNION'; return o


# ---------------------------------------------------------------- after us
def starship(legs=True):
    """The same ship that stands behind the astronaut: brushed steel, dark tiles on its belly (-X side of the seam), two flaps, a row of windows. 46 m."""
    m, N = material('ShipSkin'); P = N.n('ShaderNodeTexCoord').outputs['Object']; x = N.n('ShaderNodeSeparateXYZ', Vector=P); X, Y, Z = x.outputs; an = N.math('ARCTAN2', Y, X); uv = N.n('ShaderNodeCombineXYZ', X=N.math('MULTIPLY', an, 4.5), Y=Z, Z=0.).outputs[0]; br = N.n('ShaderNodeTexBrick', dict(offset=.5), Vector=uv, Color1=(.25, .25, .25, 1), Color2=(.75, .75, .75, 1), Mortar=(.5, .5, .5, 1), Scale=1., Mortar_Size=.012, Brick_Width=3.6, Row_Height=1.82); tone = N.n('ShaderNodeSeparateColor', Color=br.outputs[0]).outputs[0]; hx = N.n('ShaderNodeTexVoronoi', dict(feature='DISTANCE_TO_EDGE', voronoi_dimensions='2D'), Vector=uv, Scale=2.7, Randomness=0.).outputs['Distance']; tl = N.ramp(hx, .0, .045)
    n = N.n('ShaderNodeTexNoise', Vector=P, Scale=.6, Detail=9, Roughness=.62).outputs[0]; st = N.n('ShaderNodeTexNoise', Vector=N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=P, i1=(2., 2., .10)).outputs[0], Scale=1., Detail=8, Roughness=.65).outputs[0]; f = N.n('ShaderNodeTexNoise', Vector=P, Scale=9., Detail=7, Roughness=.7).outputs[0]; rn = N.n('ShaderNodeTexVoronoi', dict(voronoi_dimensions='2D'), Vector=uv, Scale=2.7, Randomness=0.); rc = N.n('ShaderNodeSeparateColor', Color=rn.outputs['Color']).outputs[0]; belly = N.math('MULTIPLY', N.ramp(N.math('COSINE', N.math('ADD', an, 1.5708)), -.02, .02), N.ramp(Z, 1.9, 2.0))
    steel = N.mix(N.math('MULTIPLY', N.math('SUBTRACT', tone, .5), .4), (.60, .60, .59), (.42, .42, .43)); steel = N.mix(N.math('MULTIPLY', N.ramp(st, .45, .72), .5), steel, (.20, .18, .165)); heat = N.math('MULTIPLY', N.ramp(Z, 12., 1.), N.ramp(st, .3, .7)); steel = N.mix(N.math('MULTIPLY', heat, .7), steel, (.17, .12, .095)); tiles = N.mix(rc, (.018, .018, .020), (.050, .050, .054)); tiles = N.mix(N.math('MULTIPLY', N.ramp(st, .5, .72), .55), tiles, (.13, .115, .10)); tiles = N.mix(N.math('SUBTRACT', 1., tl), tiles, (.006, .006, .006)); tiles = N.mix(N.math('GREATER_THAN', rc, .985), tiles, (.30, .30, .29)); c = N.mix(belly, steel, tiles); h = N.n('ShaderNodeMix', dict(data_type='FLOAT'), i0=belly, i2=N.math('ADD', N.math('MULTIPLY', br.outputs[1], -.8), N.math('MULTIPLY', n, 1.2)), i3=N.math('ADD', N.math('MULTIPLY', tl, 1.2), N.math('MULTIPLY', rc, .5))).outputs[0]
    p = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Metallic=N.math('MULTIPLY', N.math('SUBTRACT', 1., belly), N.math('SUBTRACT', .92, N.math('MULTIPLY', heat, .5))), Roughness=N.math('ADD', N.math('ADD', .26, N.math('MULTIPLY', belly, .26)), N.math('ADD', N.math('MULTIPLY', N.math('SUBTRACT', st, .4), .35), N.math('MULTIPLY', N.math('SUBTRACT', f, .5), .15))), Normal=N.n('ShaderNodeBump', Height=h, Strength=.5, Distance=.02)); N.n('ShaderNodeOutputMaterial', Surface=p)
    A.materials(); M = A.MAT; dk = m_hull('ShipDark', (.045, .045, .05), r=4.5, grime=.4); iron = m_hull('ShipIron', (.17, .14, .12), r=1.3, metal=.8); ins = bpy.data.materials.get('NozzleIn') or m_hull('NozzleIn', (.05, .04, .035), r=1.5); gl = A.m_glow('ShipWindow', (1., .70, .40), 8.); lamp = A.m_glow('ShipLamp', (.8, .9, 1.), 40.); z = np.array([0, .3, 3, 24, 30, 35, 39, 42, 44, 45.2, 45.8]); r = np.array([4.2, 4.45, 4.5, 4.5, 4.35, 3.95, 3.25, 2.4, 1.5, .7, .05]); q = np.linspace(0, 45.8, 150); P = [(*A.tube([(0, 0, a) for a in q], np.interp(q, z, r), 128, True, up=(1, 0, 0)), 0)]
    for zz in (1.9, 12.8, 24., 29.): P.append((*ring(zz, 4.53, .06, .05, 128), 1))
    for sx in (-1, 1):
        def fin(pr, th=.32): V = np.array([[sx * a, e * th * (1 - .75 * u), b] for e in (-1, 1) for a, b, u in pr]); n_ = len(pr); return V, [tuple(range(n_))[::-1], tuple(range(n_, 2 * n_))] + [(i, (i + 1) % n_, n_ + (i + 1) % n_, n_ + i) for i in range(n_)]
        P += [(*fin([(4.35, 3., 0), (8.3, 3.4, .8), (8.7, 4.4, 1), (7.4, 10.4, 1), (4.35, 13.2, .1)]), 1), (*fin([(3.7, 36.2, 0), (6.4, 36.4, .9), (5.7, 39.8, 1), (2.75, 41.6, .1)], .22), 1), (*A.tube([(sx * 4.5, 0, 3), (sx * 4.5, 0, 13.2)], [.34] * 2, 18), 0), (*A.tube([(sx * 3.75, 0, 36.1), (sx * 2.8, 0, 41.5)], [.24, .20], 16), 0)]
    for a in np.linspace(-1.1, 1.1, 9):
        for zz in (27.6, 31.6): rr = float(np.interp(zz, z, r)); d = np.array([math.sin(a), math.cos(a), 0]); P += [(*A.lathe([(0, 0), (.40, 0), (.40, .05), (0, .05)], d * (rr - .02) + [0, 0, zz], tuple(d), 28), 4), (*A.lathe([(.40, 0), (.56, 0), (.56, .10), (.40, .10)], d * (rr - .02) + [0, 0, zz], tuple(d), 28), 1)]
    P += [(*box((0, 4.48, 20.), (2.6, .16, 4.2)), 1), (*box((0, 4.52, 20.), (2.2, .14, 3.8)), 0)] + [(*box((s * 1.7, 4.50, 22.6), (.26, .16, .26)), 5) for s in (-1, 1)]
    for a in np.arange(6) * math.pi / 3 + .3: d = np.array([math.cos(a), math.sin(a), 0]); P += [(np.array(v), f_, {0: 2, 1: 3}[k]) for v, f_, k in bell(.42, 1.12, 2.4, tuple(d * 2.55 + [0, 0, .5]))]
    P += [(np.array(v), f_, {0: 2, 1: 3}[k]) for v, f_, k in bell(.42, 1.12, 2.4, (0, 0, .5))] + [(*turn([(-.1, 3.9), (0., 4.2)]), 2)]
    if legs:
        for k in range(6): a = k / 6 * 6.2832; d = np.array([math.cos(a), math.sin(a), 0]); P += [(*A.tube([d * 4.3 + [0, 0, 5.5], d * 6.4 + [0, 0, 1.4], d * 7.2 + [0, 0, -2.6]], [.34, .30, .26], 18), 1), (*A.tube([d * 4.2 + [0, 0, .8], d * 7.0 + [0, 0, -1.4]], [.17, .17], 12), 2), (*A.lathe([(0, 0), (1.05, 0), (1.05, .12), (.4, .34), (0, .34)], d * 7.2 + [0, 0, -2.85], (0, 0, 1), 28), 1)]
    o = link('Starship', merge('Starship', P, [m, dk, iron, ins, gl, lamp])); o.data.set_sharp_from_angle(angle=math.radians(35)); o.rotation_mode = 'QUATERNION'; return o


def flakes(n, born, last, seed=5, size=(.05, .45), g=9.8 * .36, clock=1.):
    """Sheets of ice that crack off and fall, turning. born(r) -> (frame, place, velocity). Returns object, shapes."""
    r = np.random.default_rng(seed); m, N = material('IceSheet'); P_ = N.n('ShaderNodeTexCoord').outputs['Object']; k = N.n('ShaderNodeTexNoise', Vector=P_, Scale=3., Detail=6).outputs[0]; N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeBsdfPrincipled', Base_Color=N.mix(k, (.80, .87, .92), (.95, .97, .98)), Roughness=.35, Transmission_Weight=.25, Subsurface_Weight=.3, Subsurface_Scale=.05, IOR=1.31)); V, F, D = [], [], []
    for i in range(n):
        s = size[0] + (size[1] - size[0]) * r.random() ** 3.; k_ = int(r.integers(4, 8)); a = np.sort(r.random(k_)) * 6.283; q = r.uniform(.5, 1., k_) * s; th = min(.03, s * .16); o = len(V); ed = np.c_[np.cos(a) * q, np.sin(a) * q * r.uniform(.4, 1.)]; V += [(x, y, e * th + .10 * s * math.sin(x / s * 2)) for e in (-1, 1) for x, y in ed]; F += [tuple(range(o, o + k_))[::-1], tuple(range(o + k_, o + 2 * k_))] + [(o + j, o + (j + 1) % k_, o + k_ + (j + 1) % k_, o + k_ + j) for j in range(k_)]; t, p, v = born(r); D.append((o, o + 2 * k_, t, np.array(p, float), np.array(v, float), r.normal(0, 1, 3), r.uniform(1., 7.)))
    V = np.array(V, float); ob = link('Ice', mesh('Ice', V, F, m, False)); S = []
    for t in range(0, last + 2):
        X = np.zeros_like(V)
        for a, b, t0, p, v, ax, w in D:
            e = max(0., (t - t0) / 24 * clock); ax = ax / np.linalg.norm(ax); th = e * w + a; c, s = math.cos(th), math.sin(th); q = V[a:b]; X[a:b] = (q * c + np.cross(ax, q) * s + np.outer(q @ ax, ax) * (1 - c)) * (1. if t >= t0 - 1 else 0.) + p + v * e + [0, 0, -.5 * g * e * e]
        S.append(X.astype(np.float32).ravel())
    return ob, S
