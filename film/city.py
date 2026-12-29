"""A city of today at dusk: towers, blocks, avenues full of headlights, a river. North is +Y."""
import bpy, math
import numpy as np
from mathutils import Vector
from caveman_look import Nodes, material, link, smooth
from siege import merge, box
from savanna import mesh, hazed, scatter
import astronaut as A

REACH = 5200.


def m_facade():
    """Every building is one box; the walls work out their own windows. Per building: tone, share of lit rooms, storey height, kind of glass."""
    m, N = material('Facade'); g = N.n('ShaderNodeNewGeometry'); P = g.outputs['Position']; x = N.n('ShaderNodeSeparateXYZ', Vector=P); nz = N.n('ShaderNodeSeparateXYZ', Vector=g.outputs['Normal']); r = N.n('ShaderNodeSeparateColor', Color=N.n('ShaderNodeAttribute', dict(attribute_name='look')).outputs['Color']); r2 = N.n('ShaderNodeSeparateColor', Color=N.n('ShaderNodeAttribute', dict(attribute_name='look2')).outputs['Color']); side = N.math('GREATER_THAN', N.math('ABSOLUTE', nz.outputs[0]), .5); u = N.n('ShaderNodeMix', dict(data_type='FLOAT'), i0=side, i2=x.outputs[0], i3=x.outputs[1]).outputs[0]
    fh = N.math('ADD', 3.3, N.math('MULTIPLY', r.outputs[2], 1.0)); bw = N.math('ADD', 1.6, N.math('MULTIPLY', r2.outputs[0], 3.2)); a = N.math('DIVIDE', u, bw); b = N.math('DIVIDE', x.outputs[2], fh); fa, fb = N.math('FRACT', a), N.math('FRACT', b); ia, ib = N.math('FLOOR', a), N.math('FLOOR', b); mull = N.math('ADD', .05, N.math('MULTIPLY', r2.outputs[1], .22)); wa = N.math('MULTIPLY', N.math('GREATER_THAN', fa, mull), N.math('LESS_THAN', fa, N.math('SUBTRACT', 1., mull))); wb = N.math('MULTIPLY', N.math('GREATER_THAN', fb, .26), N.math('LESS_THAN', fb, .92)); win = N.math('MULTIPLY', wa, wb); wall = N.math('SUBTRACT', 1., N.math('GREATER_THAN', N.math('ABSOLUTE', nz.outputs[2]), .5)); win = N.math('MULTIPLY', win, wall)
    room = N.n('ShaderNodeTexWhiteNoise', dict(noise_dimensions='4D'), Vector=N.n('ShaderNodeCombineXYZ', X=N.math('FLOOR', N.math('DIVIDE', ia, 2.)), Y=ib, Z=side).outputs[0], W=N.math('MULTIPLY', r.outputs[0], 97.)); rc = N.n('ShaderNodeSeparateColor', Color=room.outputs['Color']); fl = N.n('ShaderNodeTexWhiteNoise', dict(noise_dimensions='2D'), Vector=N.n('ShaderNodeCombineXYZ', X=ib, Y=N.math('MULTIPLY', r.outputs[0], 51.), Z=0.).outputs[0]).outputs[0]
    lit = N.math('MAXIMUM', N.math('LESS_THAN', rc.outputs[0], r.outputs[1]), N.math('LESS_THAN', fl, N.math('MULTIPLY', r.outputs[1], .22))); lamp = N.mix(rc.outputs[1], (1., .56, .24), (1., .82, .60)); lamp = N.mix(N.math('GREATER_THAN', rc.outputs[2], .80), lamp, (.72, .86, 1.)); e = N.math('MULTIPLY', N.math('MULTIPLY', win, lit), N.math('ADD', .5, N.math('MULTIPLY', rc.outputs[2], 1.8)))
    tone = N.mix(r.outputs[0], (.085, .080, .078), (.30, .27, .24)); tone = N.mix(N.math('GREATER_THAN', r2.outputs[2], .55), tone, (.040, .048, .058)); n = N.n('ShaderNodeTexNoise', Vector=P, Scale=.05, Detail=6).outputs[0]; roof = N.mix(n, (.05, .05, .052), (.14, .135, .13)); c = N.mix(wall, roof, tone); c = N.mix(win, c, (.018, .022, .028)); rough = N.math('SUBTRACT', .75, N.math('MULTIPLY', win, .66)); p = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=rough, Emission_Color=lamp, Emission_Strength=N.math('MULTIPLY', e, .62)); N.set(p, 'Specular IOR Level', .7); N.n('ShaderNodeOutputMaterial', Surface=hazed(N, p, REACH)); m.cycles.emission_sampling = 'NONE'; return m


def m_street(river):
    """Lamplit asphalt; cars are lights that crawl along the lanes."""
    m, N = material('Street'); P = N.n('ShaderNodeNewGeometry').outputs['Position']; x = N.n('ShaderNodeSeparateXYZ', Vector=P); X, Y = x.outputs[0], x.outputs[1]; T = N.n('ShaderNodeValue'); t = T.outputs[0]
    for f in (0, 240): t.default_value = f / 24.; t.keyframe_insert('default_value', frame=f)
    for fc in m.node_tree.animation_data.action.fcurves: fc.extrapolation = 'LINEAR'; [setattr(k, 'interpolation', 'LINEAR') for k in fc.keyframe_points]
    glow = None; cars = None
    for U, W, pu, seed in ((X, Y, BX, 1.), (Y, X, BY, 2.)):                                 # avenues one way, streets the other
        q = N.math('SUBTRACT', N.math('FRACT', N.math('ADD', N.math('DIVIDE', U, pu), .5)), .5); d = N.math('MULTIPLY', q, pu); k = N.math('FLOOR', N.math('ADD', N.math('DIVIDE', U, pu), .5)); on = N.math('LESS_THAN', N.math('ABSOLUTE', d), 11.); lampx = N.math('ABSOLUTE', N.math('SUBTRACT', N.math('FRACT', N.math('DIVIDE', W, 32.)), .5)); pool = N.math('MULTIPLY', on, N.math('ADD', .35, N.math('MULTIPLY', N.ramp(lampx, .5, .1, 0., 1.), .65))); glow = pool if glow is None else N.math('MAXIMUM', glow, pool)
        lane = N.math('FLOOR', N.math('DIVIDE', d, 3.4)); ld = N.math('ABSOLUTE', N.math('SUBTRACT', N.math('FRACT', N.math('DIVIDE', d, 3.4)), .5)); way = N.math('SIGN', N.math('ADD', lane, .5)); s = N.math('ADD', W, N.math('MULTIPLY', N.math('MULTIPLY', way, t), 12.)); cell = N.math('DIVIDE', s, 13.); h = N.n('ShaderNodeTexWhiteNoise', dict(noise_dimensions='3D'), Vector=N.n('ShaderNodeCombineXYZ', X=N.math('FLOOR', cell), Y=lane, Z=N.math('ADD', k, seed * 100)).outputs[0]).outputs[0]
        spot = N.math('MULTIPLY', N.math('LESS_THAN', N.math('ABSOLUTE', N.math('SUBTRACT', N.math('FRACT', cell), .5)), .10), N.math('MULTIPLY', N.math('LESS_THAN', ld, .30), N.math('MULTIPLY', N.math('LESS_THAN', N.math('ABSOLUTE', d), 8.5), N.math('LESS_THAN', h, .52)))); col = N.mix(N.math('GREATER_THAN', way, 0.), (1., .88, .66), (1., .05, .02)); v = N.n('ShaderNodeVectorMath', dict(operation='SCALE'), i0=col, Scale=N.math('MULTIPLY', spot, 2.2)).outputs[0]; cars = v if cars is None else N.n('ShaderNodeVectorMath', dict(operation='ADD'), i0=cars, i1=v).outputs[0]
    n = N.n('ShaderNodeTexNoise', Vector=P, Scale=.02, Detail=8).outputs[0]; c = N.mix(glow, N.mix(n, (.05, .052, .045), (.10, .095, .085)), (.045, .045, .047)); em = N.n('ShaderNodeVectorMath', dict(operation='ADD'), i0=cars, i1=N.n('ShaderNodeVectorMath', dict(operation='SCALE'), i0=(1., .52, .20), Scale=N.math('MULTIPLY', glow, .055)).outputs[0]).outputs[0]; p = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=.6, Emission_Color=em, Emission_Strength=1.)
    a, w = river; rx = N.math('ABSOLUTE', N.math('SUBTRACT', X, N.math('ADD', a[0], N.math('MULTIPLY', N.math('SINE', N.math('ADD', N.math('MULTIPLY', Y, a[2]), a[3])), a[1])))); wet = N.math('LESS_THAN', rx, w); wv = N.n('ShaderNodeTexNoise', Vector=P, Scale=.10, Detail=7, Roughness=.6).outputs[0]; water = N.n('ShaderNodeBsdfPrincipled', Base_Color=(.012, .020, .028, 1), Roughness=.10, Normal=N.n('ShaderNodeBump', Height=wv, Strength=.35, Distance=1.2)); N.n('ShaderNodeOutputMaterial', Surface=hazed(N, N.n('ShaderNodeMixShader', i0=wet, i1=p, i2=water), REACH)); m.cycles.emission_sampling = 'NONE'; return m


BX, BY = 118., 84.                                      # size of a block, street to street
RIVER = ((-900., 260., .00085, .6), 150.)
river_x = lambda y: RIVER[0][0] + RIVER[0][1] * np.sin(y * RIVER[0][2] + RIVER[0][3])


def build(seed=6, core=(500., 1500.), far=9000.):
    r = np.random.default_rng(seed); st = m_street(RIVER); fc = m_facade(); link('Streets', mesh('Streets', [(-30000, -30000, 0), (30000, -30000, 0), (30000, 30000, 0), (-30000, 30000, 0)], [(0, 1, 2, 3)], st)); V, F, L1, L2, top = [], [], [], [], []; n = 0; q = np.array([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)], float); fq = np.array([(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)])
    def add(x, y, z0, w, d, h, l1, l2):
        nonlocal n
        V.append(q * [w / 2, d / 2, h] + [x, y, z0]); F.append(fq + n); L1.append(l1); L2.append(l2); n += 8
    for i in range(int(-far // BX), int(far // BX)):
        for j in range(int(-1500 // BY), int(12000 // BY)):
            cx, cy = (i + .5) * BX, (j + .5) * BY
            if abs(cx - river_x(cy)) < RIVER[1] + 55: continue
            c = math.hypot((cx - core[0]) / 900, (cy - core[1]) / 1300); c2 = math.hypot((cx + 2700) / 700, (cy - 4600) / 900); hot = max(math.exp(-c * c), .7 * math.exp(-c2 * c2)); D = math.hypot(cx, cy); lod = 1 if D > 5200 else 0
            if r.random() < .05 * (1 - hot): continue                                       # parks and squares
            parts = [(0, 0, 1, 1)] if r.random() < .25 * hot + .05 or lod else [(-.25, -.25, .5, .5), (.25, -.25, .5, .5), (-.25, .25, .5, .5), (.25, .25, .5, .5)] if r.random() < .7 else [(-.25, 0, .5, 1), (.25, 0, .5, 1)]
            for px, py, pw, pd in parts:
                w, d = (BX - 26) * pw - 3, (BY - 24) * pd - 3; H = (14 + 26 * r.random() ** 1.5) * (1 + 1.6 * hot) + hot ** 1.6 * 250 * r.random() ** 2.3; x, y = cx + px * (BX - 26), cy + py * (BY - 24); l1 = (r.random(), r.uniform(.05, .36), r.random(), 1); l2 = (r.random(), r.random(), r.random() + .25 * (H > 90), 1)
                if H > 60 and not lod: pb = r.uniform(12, 26); add(x, y, 0, w, d, pb, l1, l2); s = r.uniform(.62, .88); w, d = w * s, d * s; add(x, y, pb, w, d, H - pb, l1, l2)
                else: add(x, y, 0, w, d, H, l1, l2)
                if H > 110 and r.random() < .6 and not lod: h2 = H * r.uniform(.08, .22); add(x, y, H, w * .66, d * .66, h2, l1, l2); H += h2; w, d = w * .66, d * .66
                if not lod and D < 3800:
                    for _ in range(r.integers(1, 5)): a, b = r.uniform(3, 9, 2); add(x + r.uniform(-.3, .3) * w, y + r.uniform(-.3, .3) * d, H, min(a, w * .4), min(b, d * .4), r.uniform(2, 5), (.3, 0, .5, 1), (0, 1, 0, 1))
                if H > 150: top.append((x, y, H, r.random()))
    V = np.concatenate(V).astype(np.float32); F = np.concatenate(F); m = bpy.data.meshes.new('City'); m.vertices.add(len(V)); m.vertices.foreach_set('co', V.ravel()); m.loops.add(len(F) * 4); m.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); m.polygons.add(len(F)); m.polygons.foreach_set('loop_start', np.arange(len(F), dtype=np.int32) * 4); m.update(calc_edges=True); m.polygons.foreach_set('use_smooth', [False] * len(m.polygons)); m.materials.append(fc)
    for nm, L in (('look', L1), ('look2', L2)): m.attributes.new(nm, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.repeat(np.array(L, np.float32), 8, 0).ravel())
    link('City', m); red = A.m_glow('MastLight', (1., .04, .02), 40.); P = []; sp = bpy.data.materials.new('Mast'); sp.diffuse_color = (.1, .1, .1, 1)
    for x, y, h, q_ in top: k = 10 + 40 * q_ * (h > 220); P += [(*A.tube([(x, y, h), (x, y, h + k)], [.7, .2], 6), 0), (*box((x, y, h + k), (2.2, 2.2, 2.2)), 1)]
    if P: link('Masts', merge('Masts', P, [sp, red]))
    print('CITY', len(F) // 5, 'boxes, tallest', round(float(V[:, 2].max()))); bridges(); return top


def bridges():
    m, N = material('BridgeSteel'); N.n('ShaderNodeOutputMaterial', Surface=hazed(N, N.n('ShaderNodeBsdfPrincipled', Base_Color=(.16, .15, .14, 1), Roughness=.6), REACH)); w = A.m_glow('BridgeLamp', (1., .72, .40), 14.); P = []
    for y in (980., 2660., 4400.):
        x = float(river_x(y)); L = RIVER[1] + 60; P.append((*box((x, y, 16), (2 * L, 17, 3)), 0))
        for s in (-1, 1):
            for e in (-1, 1): P.append((*box((x + s * L * .55, y + e * 8, 45), (5, 3.5, 92)), 0)); P.append((*A.tube([(x + u * L, y + e * 8, 22 + 66 * ((abs(u) - .0) / .55) ** 2 if abs(u) < .55 else 88 - 70 * (abs(u) - .55) / .45) for u in np.linspace(-1, 1, 50)], [.8] * 50, 6), 0))
            P.append((*box((x + s * L * .55, y, 80), (4, 16, 4)), 0))
        P += [(*box((x + u * L, y + e * 8, 20 + 0), (1.3, 1.3, 1.3)), 1) for u in np.linspace(-1, 1, 26) for e in (-1, 1)]
    link('Bridges', merge('Bridges', P, [m, w]))
