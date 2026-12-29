"""Around 1800: ships of the line fighting in a rising sea. We leave our own gun's smoke behind a cannonball, travelling +Y."""
import bpy, math
import numpy as np
from mathutils import Vector, Quaternion
from caveman_look import Nodes, material, link, smooth
import savanna, siege
from savanna import direction, mesh, hazed
from siege import merge, box, m_plain, cloth_flag
import astronaut as A

rng = np.random.default_rng(77); REACH = 900.


# ---------------------------------------------------------------- sky and water
def sky():
    savanna.HAZE[:] = [(.36, .355, .385), (1.05, .70, .42), .66]; sc = bpy.context.scene; w = bpy.data.worlds.new('Storm'); sc.world = w; w.use_nodes = True; N = Nodes(w.node_tree); V = N.n('ShaderNodeTexCoord').outputs['Generated']; x = N.n('ShaderNodeSeparateXYZ', Vector=V); z = x.outputs[2]; sun = direction(savanna.SUN_AZ, savanna.SUN_EL)
    s = N.n('ShaderNodeVectorMath', dict(operation='DOT_PRODUCT'), i0=V, i1=tuple(sun)).outputs['Value']; near = N.math('POWER', N.math('MULTIPLY', N.math('ADD', s, 1.), .5), 2.6); clear = N.mix(N.ramp(z, 0., .55), N.mix(near, (.46, .46, .50), (1.25, .82, .46)), (.13, .20, .33))
    pz = N.math('ADD', N.math('MAXIMUM', z, 0.), .16); cv = N.n('ShaderNodeCombineXYZ', X=N.math('DIVIDE', x.outputs[0], pz), Y=N.math('DIVIDE', x.outputs[1], pz), Z=N.math('MULTIPLY', z, 1.4)).outputs[0]; q = dict(Scale=.62, Detail=11, Roughness=.60, Distortion=.35)
    d0 = N.n('ShaderNodeTexNoise', Vector=cv, **q).outputs[0]; d1 = N.n('ShaderNodeTexNoise', Vector=N.n('ShaderNodeVectorMath', dict(operation='ADD'), i0=cv, i1=(sun.x * .30, sun.y * .30, .12)).outputs[0], **q).outputs[0]          # the same cloud a step nearer the Sun: tells lit side from shaded side
    lit = N.ramp(N.math('SUBTRACT', d0, d1), -.07, .09); dark = N.mix(near, (.060, .070, .095), (.16, .120, .105)); light = N.mix(near, (.50, .45, .43), (1.55, .98, .56)); cl = N.mix(lit, dark, light); cl = N.mix(N.ramp(d0, .55, .80), cl, dark); cover = N.math('MULTIPLY', N.ramp(d0, .40, .54), N.ramp(z, -.005, .05)); c = N.mix(cover, clear, cl); c = N.mix(N.ramp(z, .10, -.01), c, N.mix(near, (.36, .355, .385), (1.05, .70, .42)))
    N.n('ShaderNodeOutputWorld', Surface=N.n('ShaderNodeBackground', Color=c, Strength=.66)); l = bpy.data.lights.new('Sun', 'SUN'); l.energy = 7.5; l.color = (1, .78, .55); l.angle = math.radians(1.2); o = link('Sun', l); o.rotation_euler = sun.to_track_quat('Z', 'Y').to_euler()


def m_water():
    m, N = material('Water'); g = N.n('ShaderNodeNewGeometry'); P = g.outputs['Position']; T = N.n('ShaderNodeValue'); t = T.outputs[0]
    for f in (0, 240): t.default_value = f / 24.; t.keyframe_insert('default_value', frame=f)
    for fc in m.node_tree.animation_data.action.fcurves: fc.keyframe_points[0].interpolation = 'LINEAR'; fc.extrapolation = 'LINEAR'
    n4 = lambda s, d, w: N.n('ShaderNodeTexNoise', dict(noise_dimensions='4D'), Vector=P, W=N.math('MULTIPLY', t, w), Scale=s, Detail=d, Roughness=.62).outputs[0]; a, b = n4(.75, 7, .55), n4(5.5, 5, 1.2); foam = N.n('ShaderNodeAttribute', dict(attribute_name='foam')).outputs['Color']; fo = N.n('ShaderNodeSeparateColor', Color=foam).outputs[0]
    lace = N.n('ShaderNodeTexVoronoi', dict(feature='SMOOTH_F1'), Vector=N.n('ShaderNodeVectorMath', dict(operation='ADD'), i0=P, i1=N.n('ShaderNodeVectorMath', dict(operation='SCALE'), i0=N.n('ShaderNodeTexNoise', Vector=P, Scale=1.1, Detail=5).outputs[1], Scale=1.5).outputs[0]).outputs[0], Scale=1.5).outputs['Distance']; f = N.math('MULTIPLY', N.ramp(N.math('ADD', fo, N.math('MULTIPLY', N.math('SUBTRACT', b, .5), .55)), .32, .85), N.ramp(lace, .22, .50, .30, 1.))
    z = N.n('ShaderNodeSeparateXYZ', Vector=P).outputs[2]; body = N.mix(N.ramp(z, -1.4, 2.2), (.0045, .013, .017), (.016, .062, .060)); body = N.mix(f, body, (.62, .65, .65)); dist = N.n('ShaderNodeCameraData').outputs['View Distance']; rough = N.math('ADD', N.math('MULTIPLY', N.ramp(dist, 10, 700), .20), N.math('ADD', .055, N.math('MULTIPLY', f, .6)))
    bp = N.n('ShaderNodeBump', Height=N.math('ADD', N.math('MULTIPLY', a, 1.), N.math('MULTIPLY', b, .16)), Strength=.75, Distance=.32); p = N.n('ShaderNodeBsdfPrincipled', Base_Color=body, Roughness=rough, IOR=1.333, Normal=bp); N.n('ShaderNodeOutputMaterial', Surface=hazed(N, p, REACH)); return m


def water(last, size=130, res=17):
    """One piece of simulated ocean whose edges match, laid out like tiles."""
    me = bpy.data.meshes.new('SeaTile'); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); me.materials.append(m_water()); o = bpy.data.objects.new('SeaTile', me); c = bpy.data.collections.new('SeaTile'); c.objects.link(o); m = o.modifiers.new('ocean', 'OCEAN'); m.geometry_mode = 'GENERATE'; m.spatial_size = size; m.size = 1.; m.repeat_x = m.repeat_y = 1; m.resolution = m.viewport_resolution = res; m.wave_scale = 3.6; m.wave_scale_min = .02; m.choppiness = 1.15; m.wind_velocity = 15.; m.wave_alignment = .35; m.wave_direction = .7; m.random_seed = 4; m.depth = 200; m.use_normals = False; m.use_foam = True; m.foam_layer_name = 'foam'; m.foam_coverage = .10
    for f in (0, last + 10): m.time = 3 + f / 24. * .95; m.keyframe_insert('time', frame=f)
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    for i in range(-7, 8):
        for j in range(-1, 14):
            if abs(i) * .72 > j + 1.6: continue
            e = bpy.data.objects.new('Sea', None); e.instance_type = 'COLLECTION'; e.instance_collection = c; e.location = (i * size, j * size, 0); bpy.context.scene.collection.objects.link(e)


# ---------------------------------------------------------------- ship of the line
def sheer(u): return 13. * np.maximum(0, .42 - u) ** 2 + 8. * np.maximum(0, u - .62) ** 2
def beam(u): return 7.2 * (.70 + .30 * smooth(0, .30, u)) * np.sqrt(np.maximum(.0016, 1 - (np.maximum(0, u - .72) / .28) ** 2.5))
def tumble(z): return np.interp(z, (-3, 0, 1.6, 5, 9, 12), (.78, .965, 1., .945, .835, .79))
def rail(u): return 8.5 + 2.1 * smooth(.435, .425, u) + 1.9 * smooth(.205, .195, u) + 1.1 * smooth(.775, .785, u)
def hull_at(u, z, side): return np.array([-26 + 52 * u + .16 * (z + 3) * smooth(.86, 1, u) - .16 * z * smooth(.08, 0, u), side * beam(u) * tumble(z), z + float(sheer(u))])


def m_hull(col=(.46, .27, .085)):
    m, N = material('Hull'); h = N.attr('h').outputs['Fac']; P = N.n('ShaderNodeTexCoord').outputs['Object']; n = N.n('ShaderNodeTexNoise', Vector=N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=P, i1=(.35, .35, 2.2)).outputs[0], Scale=1.6, Detail=9, Roughness=.66).outputs[0]; st = N.n('ShaderNodeTexNoise', Vector=N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=P, i1=(2.4, 2.4, .12)).outputs[0], Scale=1., Detail=6).outputs[0]
    band = lambda lo, hi: N.math('MULTIPLY', N.ramp(h, lo, lo + .05), N.ramp(h, hi, hi - .05)); y = N.math('MAXIMUM', N.math('MAXIMUM', band(1.75, 3.45), band(4.20, 5.80)), band(6.55, 7.95)); c = N.mix(y, (.016, .015, .014), col); c = N.mix(N.ramp(h, .35, .15), c, (.10, .055, .035)); c = N.mix(N.math('MULTIPLY', N.ramp(n, .45, .72), .5), c, (.10, .075, .05)); c = N.mix(N.math('MULTIPLY', N.ramp(st, .52, .74), .55), c, (.25, .22, .18))
    pl = N.math('FRACT', N.math('MULTIPLY', h, 3.4)); seam = N.ramp(N.math('ABSOLUTE', N.math('SUBTRACT', pl, .5)), .40, .49); N.n('ShaderNodeOutputMaterial', Surface=hazed(N, N.n('ShaderNodeBsdfPrincipled', Base_Color=N.mix(N.math('MULTIPLY', seam, .5), c, (.01, .01, .01)), Roughness=.55, Normal=N.n('ShaderNodeBump', Height=N.math('ADD', N.math('MULTIPLY', seam, -1.), N.math('MULTIPLY', n, .5)), Strength=.6, Distance=.03)), REACH)); return m


def m_sail():
    m, N = material('Sail'); a = N.n('ShaderNodeAttribute', dict(attribute_name='sail')).outputs['Vector']; x = N.n('ShaderNodeSeparateXYZ', Vector=a); P = N.n('ShaderNodeTexCoord').outputs['Object']; n = N.n('ShaderNodeTexNoise', Vector=P, Scale=.45, Detail=9, Roughness=.62).outputs[0]; f = N.n('ShaderNodeTexNoise', Vector=P, Scale=5., Detail=7).outputs[0]; pan = N.math('FRACT', N.math('MULTIPLY', x.outputs[0], 1 / .61)); seam = N.ramp(N.math('ABSOLUTE', N.math('SUBTRACT', pan, .5)), .44, .485)
    c = N.mix(N.ramp(n, .3, .7), (.47, .40, .29), (.66, .59, .46)); c = N.mix(N.math('MULTIPLY', N.ramp(f, .55, .75), .30), c, (.32, .25, .17)); reef = N.math('MULTIPLY', N.ramp(N.math('ABSOLUTE', N.math('SUBTRACT', N.math('FRACT', N.math('MULTIPLY', x.outputs[1], 5.)), .5)), .035, .025), N.math('MULTIPLY', N.ramp(N.math('ABSOLUTE', N.math('SUBTRACT', pan, .5)), .09, .06), N.ramp(x.outputs[1], .62, .60, 1, 0))); c = N.mix(N.math('MAXIMUM', N.math('MULTIPLY', seam, .45), N.math('MULTIPLY', reef, .8)), c, (.13, .095, .06))
    vo = N.n('ShaderNodeTexVoronoi', dict(feature='F1'), Vector=P, Scale=.30); hole = N.math('ADD', vo.outputs['Distance'], N.math('MULTIPLY', N.math('SUBTRACT', f, .5), .16)); pick = N.math('GREATER_THAN', N.n('ShaderNodeSeparateColor', Color=vo.outputs['Color']).outputs[0], .72); op = N.math('SUBTRACT', 1., N.math('MULTIPLY', N.math('LESS_THAN', hole, .085), pick)); c = N.mix(N.math('MULTIPLY', N.ramp(hole, .22, .09), pick), c, (.05, .035, .025))
    b = N.n('ShaderNodeBump', Height=N.math('ADD', N.math('MULTIPLY', seam, .6), n), Strength=.5, Distance=.08); s = N.n('ShaderNodeMixShader', i0=.42, i1=N.n('ShaderNodeBsdfDiffuse', Color=c, Normal=b), i2=N.n('ShaderNodeBsdfTranslucent', Color=c, Normal=b)); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeMixShader', i0=op, i1=N.n('ShaderNodeBsdfTransparent'), i2=hazed(N, s, REACH))); return m


def canvas(top, bot, wt, wb, brace, depth, n=34, k=22):
    """A square sail filled by the wind (blowing towards the bow, +X)."""
    u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, k)); w = (wb + (wt - wb) * v) / 2 * (1 - .05 * np.sin(v * math.pi)); foot = .10 * (top[2] - bot[2]) * (1 - u ** 2) * (1 - v) ** 2; dx = depth * np.sin(np.pi * np.clip(v * .92 + .06, 0, 1)) ** .8 * (1 - np.abs(u) ** 2.4) + .10 * depth * np.sin(u * 9 + v * 3) * (1 - v) * (1 - u ** 2); z = bot[2] + (top[2] - bot[2]) * v + foot; x0 = bot[0] + (top[0] - bot[0]) * v; y = u * w; c, s = math.cos(brace), math.sin(brace)
    P = np.stack([x0 + dx * c - y * s + .25, dx * s + y * c, z], -1).reshape(-1, 3); i = np.arange(n * k).reshape(k, n); return P, np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), np.stack([y, v, y * 0], -1).reshape(-1, 3)


def ship(name, brace=.45, courses=(), flag=(.40, .04, .03), detail=True):
    M = SHIP or SHIP.update(hull=m_hull(), wood=m_plain('DeckWood', (.24, .16, .095), .75, 0., .3, REACH, .5, 3.), dark=m_plain('Pitch', (.018, .017, .016), .6, 0., .2, REACH, .3, 4.), port=m_plain('PortRed', (.16, .022, .014), .7, 0., .2, REACH), iron=m_plain('GunBlack', (.03, .03, .032), .42, .6, .2, REACH), rope=m_plain('Tar', (.040, .030, .022), .9, 0., .2, REACH), spar=m_plain('Spar', (.20, .115, .05), .55, 0., .3, REACH, .4, 3.), cream=m_plain('Hammocks', (.46, .42, .34), .95, 0., .2, REACH, 1., 5.), gold=m_plain('Gilt', (.55, .33, .09), .45, .5, .25, REACH), sail=m_sail()) or SHIP
    keys = ['hull', 'wood', 'dark', 'port', 'iron', 'rope', 'spar', 'cream', 'gold']; K = {k: i for i, k in enumerate(keys)}; parts, H = [], []
    def add(vf, k, h=None): v, f = np.asarray(vf[0], float), vf[1]; parts.append((v, f, K[k])); H.append(np.full(len(v), -9.) if h is None else h)
    nu, nz = 170, 30; U = np.linspace(0, 1, nu)
    for sd in (-1, 1):
        V, h = [], []
        for u in U:
            for q in np.linspace(0, 1, nz): z = -3 + (float(rail(u)) + 3) * q; V.append(hull_at(u, z, sd)); h.append(z)
        i = np.arange(nu * nz).reshape(nu, nz); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); add((V, f if sd < 0 else f[:, ::-1]), 'hull', np.array(h))
    dk = np.array([[hull_at(u, float(rail(u)) - 1.15, s) * [1, .985, 1] for s in (-1, 1)] for u in U]).reshape(-1, 3); i = np.arange(nu * 2).reshape(nu, 2); add((dk, np.stack([i[:-1, 0], i[1:, 0], i[1:, 1], i[:-1, 1]], -1)), 'wood')
    for a_, b_ in ((.002, .425), (.44, .772), (.787, .95)):                                        # rails with the crew's rolled hammocks as a breastwork
        for sd in (-1, 1): q = np.linspace(a_, b_, 40); c = np.array([hull_at(u, float(rail(u)) + .22, sd) for u in q]); add(A.tube(c, .26 + .03 * np.sin(np.arange(40) * 2.1), 8), 'cream'); add(A.tube(c - [0, 0, .30], [.13] * 40, 6), 'dark')
    q = np.linspace(0, 1, nz); tr = np.array([[hull_at(0, -3 + (float(rail(0)) + 3) * a, s) for s in (-1, 1)] for a in q]).reshape(-1, 3); i = np.arange(nz * 2).reshape(nz, 2); add((tr, np.stack([i[:-1, 0], i[1:, 0], i[1:, 1], i[:-1, 1]], -1)[:, ::-1]), 'dark')
    panes = []
    for z, n in ((4.9, 9), (7.4, 8), (9.9, 7)):                                                       # stern galleries
        for k in range(n): y = (k - (n - 1) / 2) * 1.02; b = hull_at(0, z, 0); panes.append((*box(b + [-.12, y, 0], (.10, .66, 1.25)), 0)); add(box(b + [-.10, y, 0], (.10, .82, 1.45)), 'gold')
        for dz in (-.95, .95): add(box(hull_at(0, z + dz, 0) + [-.14, 0, 0], (.24, 9.6, .16)), 'gold')
    for k in (-1, 0, 1): add(A.tube([hull_at(0, 13.2, 0) + [-.6, k * 2.6, z] for z in (0, .15, .9, 1.1)], [.1, .33, .40, .05], 8), 'gold')
    lid = lambda c, o, t: (np.array([c + t * sx * .46 + o * .05 + np.array([0, 0, .50]) + (o * .85 * sy + np.array([0, 0, .32 * sy])) for sx in (-1, 1) for sy in (0, 1)]), [(0, 1, 3, 2)])
    for z, us in ((2.60, np.linspace(.10, .885, 15)), (5.00, np.linspace(.075, .915, 16)), (7.25, np.r_[np.linspace(.045, .405, 8), np.linspace(.80, .90, 3)]), (9.6, np.linspace(.04, .19, 4))):
        for u in us:
            for sd in (-1, 1):
                c = hull_at(u, z, sd); t = hull_at(u + .004, z, sd) - hull_at(u - .004, z, sd); t /= np.linalg.norm(t); o = np.cross(t, [0, 0, 1]) * (-sd * -1); o = o * np.sign(o[1] * sd); up = np.array([0, 0, 1.]); R = lambda w_, h_, e: (np.array([c + o * e + t * sx * w_ + up * sy * h_ for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]), [(0, 1, 2, 3)]); add(R(.50, .52, .035), 'port'); add(R(.40, .42, .050), 'dark'); v, f = lid(c, o, t); add((v, f), 'dark'); add((v + [0, 0, -.04], f), 'port')
                if z < 9: add(A.tube([c - o * .2, c + o * .95, c + o * 1.0, c + o * 1.35, c + o * 1.42], [.23, .185, .20, .165, .215], 10), 'iron')
    # bow: stem, beakhead, bowsprit
    zs = np.linspace(-3, 7.6, 14); fr_ = np.interp(zs, (-3, 1, 4.4, 6.6, 8.), (26.7, 27.6, 29.6, 31.2, 31.8)); st = np.array([hull_at(.985, min(z, 8.4) - float(sheer(.985)), 1)[0] - .4 for z in zs]); w_ = .16
    v = np.array([[x_, y_, z] for z, a, b in zip(zs, st, fr_) for x_, y_ in ((a, -w_), (b, -w_), (b, w_), (a, w_))]); add((v, [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(13) for j in range(4)] + [(52, 53, 54, 55)]), 'dark')
    x = np.array([[26.6, 0, -3], [27.6, 0, 1], [29.6, 0, 4.4], [31.2, 0, 6.6], [31.8, 0, 8.0]]); add(A.tube(x, [.55, .55, .50, .42, .36], 10), 'dark'); add(A.tube([(31.5, 0, 7.2), (31.9, 0, 8.2), (31.9, 0, 9.2), (31.7, 0, 9.7)], [.40, .50, .34, .10], 10), 'gold')
    for sd in (-1, 1): add(A.tube([hull_at(.955, 7.4, sd), (29.2, sd * .9, 7.6), (31.4, 0, 7.7)], [.12] * 3, 6), 'gold'); add(A.tube([hull_at(.95, 5.6, sd), (29., sd * .8, 5.9), (30.8, 0, 6.5)], [.12] * 3, 6), 'gold')
    bs = lambda d: np.array([24 + d * .93, 0, 9.6 + d * .37]); add(A.tube([bs(0), bs(16)], [.48, .32], 12), 'spar'); add(A.tube([bs(12), bs(27)], [.26, .13], 10), 'spar')
    masts = dict(fore=(.80, 11.6, 1.), main=(.475, 11., 1.10), mizen=(.18, 12.5, .76)); lines = []; SV, SF, SA, so = [], [], [], 0; c, s = math.cos(brace), math.sin(brace)
    for nm, (u, z0, k) in masts.items():
        X = -26 + 52 * u; rk = -.035; at = lambda z: np.array([X + rk * (z - z0), 0, z]); h1, h2, h3 = z0 + 15.5 * k, z0 + 29.5 * k, z0 + 42 * k; add(A.tube([at(z0 - 3), at(h1 + 2.5)], [.52 * k, .42 * k], 14), 'spar'); add(A.tube([at(h1 - .6) + [.45, 0, 0], at(h2 + 1.5) + [.45, 0, 0]], [.30 * k, .22 * k], 10), 'spar'); add(A.tube([at(h2 - .5) + [.75, 0, 0], at(h3 + 3) + [.75, 0, 0]], [.19 * k, .08], 8), 'spar'); add(box(at(h1) + [.2, 0, 0], (3.0 * k, 5.0 * k, .22)), 'dark'); add(box(at(h2) + [.5, 0, 0], (1.3 * k, 2.3 * k, .14)), 'dark')
        yards = [(h1 - 1.6 * k, 27.5 * k), (h2 - 1.7 * k, 20.5 * k), (h3 - 1.2 * k, 13.5 * k)]
        for z, L in yards: p = at(z) + [.95, 0, 0]; e = np.array([-s, c, 0]) * L / 2; add(A.tube([p - e, p - e * .5, p, p + e * .5, p + e], np.array([.10, .22, .27, .22, .10]) * k, 8), 'spar'); lines += [(p + e * a, at(z + 6.5 * k) + [.5, 0, 0], .022) for a in (-.95, .95)] + [(p + e * a, at(z - 5 * k) * [1, 0, 1] - [13 * k, 0, 2], .018) for a in (-.98, .98)]
        sets = [(1, 0, 2.6), (2, 1, 1.5)] + ([(0, None, 2.4)] if nm in courses else [])
        for hi, lo, dep in sets:
            zt, Lt = yards[hi]; zb, Lb = yards[lo] if lo is not None else (z0 + 3.6, 27.5 * k); p, f, a = canvas(at(zt - .25) + [1.0, 0, 0], at(zb + .9 * k) + [1.0, 0, 0], Lt * .90, Lb * .88, brace, dep * k); SV.append(p); SF.append(np.asarray(f) + so); SA.append(a); so += len(p); e = np.array([-s, c, 0]); lines += [(p[0], at(zb) + [.95, 0, 0] - e * Lb * .46, .02), (p[33], at(zb) + [.95, 0, 0] + e * Lb * .46, .02)]
        if nm not in courses: z, L = yards[0]; q = np.linspace(-.9, .9, 60); p = at(z) + [.95, 0, .42]; add(A.tube([p + np.array([-s, c, 0]) * L / 2 * a for a in q], (.36 + .09 * np.abs(np.sin(q * 26))) * k, 10), 'cream')
        for sd in (-1, 1):                                                                               # shrouds and ratlines
            n = 8 if k > .9 else 6; ft = [hull_at(u - .062 * j / n * 2 + .012, 7.6, sd) + [0, sd * .55, 0] for j in range(n)]; tp = [at(h1 - .3) + [-.10 * j, sd * 1.0 * k, 0] for j in range(n)]; lines += [(a, b, .035) for a, b in zip(ft, tp)]
            if detail: lines += [tuple(np.array(ft[j]) + (np.array(tp[j]) - ft[j]) * w for j in (0, n - 1)) + (.013,) for w in np.linspace(.03, .97, 38)]
            f2 = [at(h1) + [.6 - .5 * j, sd * 2.4 * k, .1] for j in range(5)]; t2 = [at(h2 - .3) + [.3, sd * .5, 0]] * 5; lines += [(a, b, .024) for a, b in zip(f2, t2)]
            if detail: lines += [tuple(np.array(f2[j]) + (np.array(t2[j]) - f2[j]) * w for j in (0, 4)) + (.011,) for w in np.linspace(.04, .94, 26)]
            lines += [(hull_at(max(.02, u - .10 - .012 * j), 8., sd) + [0, sd * .5, 0], at(zz) + [.5, 0, 0], .024) for j, zz in enumerate((h2, h2 - .5, h3))]
        fw = dict(fore=[bs(15), bs(19), bs(26)], main=[hull_at(.86, 9., 0), np.array([-26 + 52 * .80, 0, 27.]), np.array([-26 + 52 * .8, 0, 41.])], mizen=[np.array([-26 + 52 * .475, 0, 13.]), np.array([-26 + 52 * .475, 0, 28.]), np.array([-26 + 52 * .475, 0, 43.])])[nm]; lines += [(at(zz) + [.4, 0, 0], np.asarray(b), r_) for zz, b, r_ in zip((h1, h2, h3), fw, (.055, .035, .022))]
        if nm == 'fore':                                                                                     # headsails
            for a, b, r_ in ((at(h2 - 1), bs(16), .86), (at(h3 - 3), bs(25), .80)):
                n = 18; T, B_ = np.array(a), np.array(b); C = np.array([X + 6.5, 1.2, z0 + 5.]); V = []
                for i in range(n):
                    for j in range(n): w = i / (n - 1); q = j / (n - 1); l = B_ + (T - B_) * (.06 + .88 * w); le = C + (T - C) * (.02 + .92 * w); p = l + (le - l) * q; V.append(p + [0, 1.5 * math.sin(math.pi * q) * (1 - w) ** .6 + .2, 0])
                i = np.arange(n * n).reshape(n, n); SV.append(np.array(V)); SF.append(np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4) + so); SA.append(np.array([[q * 7, w, 0] for w in np.linspace(0, 1, n) for q in np.linspace(0, 1, n)])); so += n * n
    gaff = [(-26 + 52 * .18 - .4, 0, 24.), (-26 + 52 * .18 - 9.5, 0, 29.)]; add(A.tube(gaff, [.2, .11], 8), 'spar'); add(A.tube([(-26 + 52 * .18 - .4, 0, 15.5), (-26 + 52 * .18 - 14, 0, 16.6)], [.24, .14], 8), 'spar')
    for a, b, r_ in lines: add(A.tube([a, b], [r_, r_], 4 if r_ > .02 else 3), 'rope')
    e = bpy.data.objects.new(name, None); e['brace'] = brace; e.rotation_mode = 'QUATERNION'; bpy.context.scene.collection.objects.link(e); me = merge(name + '.hull', parts, [M[k] for k in keys], True); me.attributes.new('h', 'FLOAT', 'POINT').data.foreach_set('value', np.concatenate(H).astype(np.float32)); o = link(name + '.hull', me); me.set_sharp_from_angle(angle=math.radians(38)); o.parent = e
    ms = mesh(name + '.sails', np.concatenate(SV), np.concatenate(SF), M['sail']); ms.attributes.new('sail', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.concatenate(SA).astype(np.float32).ravel()); w = link(name + '.sails', ms); w.parent = e; g = link(name + '.panes', merge(name + '.panes', panes, [bpy.data.materials.get('PaneGlow') or A.m_glow('PaneGlow', (1., .52, .20), 3.)], False)); g.parent = e
    for at_, L, Hh in ((np.array(gaff[1]), 8.5, 4.6), (np.array([-26 + 52 * .475 + .3, 0, 60.]), 9., 1.1)): fl = cloth_flag(tuple(at_), L, Hh, flag, (.8, .5), 8.); fl.parent = e
    return e


def crew(ships, body_file):
    """Sailors in the rigging, on the yards, in the fighting tops and along the rails."""
    import ancient; d = lambda **k: k; r = np.random.default_rng(17); skin = m_plain('SailorSkin', (.34, .185, .115), .55, 0., .25, REACH, .2, 3.); hair = m_plain('SailorHair', (.045, .028, .018), .8, 0., .3, REACH); duck = m_plain('Duck', (.46, .43, .36), .9, 0., .2, REACH, .5, 9.); blue = m_plain('NavyCloth', (.022, .032, .075), .85, 0., .2, REACH, .5, 9.); red = m_plain('RedCoat', (.34, .035, .025), .85, 0., .2, REACH, .5, 9.); lin = m_plain('Shirt', (.58, .56, .51), .9, 0., .2, REACH, .5, 9.); mats = [skin, hair, duck, blue, red, lin]
    P = {'climb': d(spine_01=(8, 0, 0), neck_01=(-16, 0, 0), thigh_l=(-78, 10, 0), calf_l=(84, 0, 0), thigh_r=(-14, -8, 0), calf_r=(18, 0, 0), upperarm_r=(-158, -12, 0), lowerarm_r=(-24, 0, 0), upperarm_l=(-112, 22, 0), lowerarm_l=(-46, 0, 0)), 'climb2': d(spine_01=(10, 0, 0), neck_01=(8, 0, 0), thigh_r=(-70, -10, 0), calf_r=(76, 0, 0), thigh_l=(-10, 8, 0), calf_l=(14, 0, 0), upperarm_l=(-150, 14, 0), lowerarm_l=(-30, 0, 0), upperarm_r=(-104, -24, 0), lowerarm_r=(-52, 0, 0)),
         'yard': d(spine_01=(52, 0, 0), spine_02=(20, 0, 0), neck_01=(-26, 0, 0), thigh_l=(-6, 8, 0), calf_l=(8, 0, 0), thigh_r=(-6, -8, 0), calf_r=(8, 0, 0), upperarm_r=(-60, -30, 0), lowerarm_r=(-20, 0, 0), upperarm_l=(-60, 30, 0), lowerarm_l=(-20, 0, 0)), 'shoot': d(spine_01=(8, 0, 0), upperarm_r=(-72, -40, 0), lowerarm_r=(-80, 0, 0), upperarm_l=(-84, 30, 0), lowerarm_l=(-20, 0, 0), thigh_l=(-20, 0, 0), calf_l=(16, 0, 0)), 'hail': d(upperarm_r=(-162, -16, 0), upperarm_l=(-8, 46, 0), lowerarm_l=(-50, 0, 30), thigh_l=(-8, 0, 0)), 'haul': d(spine_01=(30, 0, 0), thigh_l=(-50, 0, 0), calf_l=(48, 0, 0), thigh_r=(20, 0, 0), calf_r=(22, 0, 0), upperarm_r=(-62, -44, 0), lowerarm_r=(-40, 0, 0), upperarm_l=(-62, 44, 0), lowerarm_l=(-40, 0, 0))}
    top = dict(climb=5, climb2=3, yard=5, shoot=4, hail=3, haul=0)
    def paint(nm, p): return 1 if p[2] > 1.70 or (p[2] > 1.52 and p[1] > -.02) else top[nm] if .95 < p[2] < 1.47 and abs(p[0]) < .42 else 2 if .10 < p[2] <= .95 and abs(p[0]) < .30 else 0
    K = ancient.people(body_file, P, mats, paint); n = 0
    def man(e, nm, at, face, lean=0.):
        nonlocal n; o = link('Sailor', K[nm]); o.parent = e; o.location = at; o.rotation_euler = (math.radians(lean), 0, math.atan2(face[0], -face[1]) + r.normal(0, .15)); s = r.uniform(.94, 1.05); o.scale = (s, s, s); n += 1                                  # the figures face -Y
    for e in ships:
        for nm, (u, z0, k) in dict(fore=(.80, 11.6, 1.), main=(.475, 11., 1.10), mizen=(.18, 12.5, .76)).items():
            X = -26 + 52 * u; h1, h2 = z0 + 15.5 * k, z0 + 29.5 * k
            for sd in (-1, 1):
                for _ in range(5 if k > .9 else 3): j = r.uniform(1, 6); w = r.uniform(.10, .86); a = hull_at(u - .062 * j / 8 * 2 + .012, 7.6, sd) + [0, sd * .55, 0]; b = np.array([X - .1 * j, sd * k, h1 - .3]); p = a + (b - a) * w; man(e, ('climb', 'climb2')[int(r.integers(2))], p + [0, sd * .30, -1.0], (0, -sd), 0.)
            for _ in range(4): a = r.random() * 6.283; man(e, 'shoot', (X + .2 + 1.2 * math.cos(a), 1.7 * k * math.sin(a), h1 + .12), (math.cos(a) * .4, math.sin(a)))
            for z, L in ((h1 - 1.6 * k, 27.5 * k), (h2 - 1.7 * k, 20.5 * k)):
                for _ in range(4): q = r.uniform(-.42, .42) * L; man(e, 'yard', (X + .45 - math.sin(e['brace']) * q, math.cos(e['brace']) * q, z - 1.02), (1., 0.))
        for _ in range(46):
            u = r.uniform(.03, .93); sd = 1 if r.random() < .5 else -1; q = hull_at(u, float(rail(u)) - 1.15, sd); up = r.random() < .22; f = 1.0 if up else r.uniform(.45, .88); man(e, ('hail', 'shoot', 'haul')[int(r.integers(3))] if not up else 'hail', (q[0], q[1] * f, q[2] + (1.62 if up else 0.)), (r.normal(0, .5), sd))
    print('NOTE sailors', n)


SHIP = {}


def afloat(e, at, heading, last, seed, roll=3.2):
    """Riding the swell. heading: compass direction of the bow in the x-y plane, radians."""
    from throw_motion import key
    for t in range(0, last + 4, 3): s = t / 24.; q = Quaternion((0, 0, 1), heading) @ Quaternion((1, 0, 0), math.radians(roll * math.sin(s * .75 + seed) + 4.)) @ Quaternion((0, 1, 0), math.radians(1.1 * math.sin(s * .95 + seed * 1.7))); key(e, 'rotation_quaternion', q, t); key(e, 'location', Vector((at[0], at[1], -.3 + .55 * math.sin(s * .85 + seed * 2.1))), t)
    return e


def ball(r=.078):
    """A cast iron shot: mould seam, pits, rust, soot."""
    m, N = material('Shot'); P = N.n('ShaderNodeTexCoord').outputs['Object']; n = lambda s, d=8: N.n('ShaderNodeTexNoise', Vector=P, Scale=s, Detail=d, Roughness=.68).outputs[0]; a, b, c_ = n(14), n(60), n(260, 4); pit = N.n('ShaderNodeTexVoronoi', dict(feature='F1'), Vector=P, Scale=70); hole = N.math('MULTIPLY', N.ramp(pit.outputs['Distance'], .30, .05), N.math('GREATER_THAN', N.n('ShaderNodeSeparateColor', Color=pit.outputs['Color']).outputs[0], .62)); q = N.ramp(N.math('ADD', a, N.math('MULTIPLY', b, .4)), .68, .94); z = N.n('ShaderNodeSeparateXYZ', Vector=P).outputs[2]; seam = N.ramp(N.math('ABSOLUTE', z), .0022, .0008)
    h = N.math('ADD', N.math('MULTIPLY', hole, -1.2), N.math('ADD', N.math('MULTIPLY', a, .8), N.math('ADD', N.math('MULTIPLY', b, .5), N.math('ADD', N.math('MULTIPLY', c_, .12), N.math('MULTIPLY', seam, .5))))); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeBsdfPrincipled', Base_Color=N.mix(q, N.mix(b, (.028, .027, .028), (.13, .122, .115)), (.15, .062, .028)), Metallic=N.math('SUBTRACT', .9, N.math('MULTIPLY', q, .7)), Roughness=N.math('ADD', N.math('MULTIPLY', b, .34), N.math('ADD', .28, N.math('MULTIPLY', q, .4))), Normal=N.n('ShaderNodeBump', Height=h, Strength=1., Distance=.007)))
    import bmesh; b_ = bmesh.new(); bmesh.ops.create_uvsphere(b_, u_segments=128, v_segments=64, radius=r); me = bpy.data.meshes.new('Ball'); b_.to_mesh(me); b_.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(m); o = link('Ball', me); o.rotation_mode = 'QUATERNION'; return o
