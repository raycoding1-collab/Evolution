"""Another world: airless, dark dust, hard sunlight, a ringed giant on the horizon and one small blue dot."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector
from caveman_look import Nodes, material, link, smooth
from savanna import direction, stone, mesh, scatter
import astronaut as A

SUN = (93., 14.); DOT = (27., 21.); GIANT = (-147., 11.5); G = 1.25


def fbm2(x, y, seed, octaves, f0, gain=.5):
    r = np.random.default_rng(seed); z = np.zeros_like(x); a = 1.; f = f0
    for _ in range(octaves):
        for _ in range(3):
            q, p = r.random(2) * 6.283; z += a / 3 * np.sin((x * math.cos(q) + y * math.sin(q)) * f + p + 1.3 * np.sin((x * math.sin(q) - y * math.cos(q)) * f * .7 + p * 2))
        a *= gain; f *= 2.07
    return z


class Land:
    def __init__(s, prints, flat=None):
        r = np.random.default_rng(9); s.prints = prints; n = 420; rad = np.sqrt(r.uniform(9, 160 ** 2, n)); a = r.random(n) * 6.283; s.cr = [(q * math.cos(b), q * math.sin(b), min(.10 / r.random() ** .62, 9) * (1 if q > 25 else .35)) for q, b in zip(rad, a)]
        s.cr = [c for c in s.cr if math.hypot(c[0], c[1]) > c[2] * 1.8 + 2.4]

    def z(s, x, y, fine=True):
        x, y = np.asarray(x, float), np.asarray(y, float); d = np.hypot(x, y); h = .035 * fbm2(x, y, 1, 4, .55) * smooth(.6, 4, d) + .9 * fbm2(x, y, 2, 3, .045) * smooth(12, 60, d) + 9 * fbm2(x, y, 5, 3, .012) * smooth(80, 300, d)
        for cx, cy, R in s.cr:
            m = (np.abs(x - cx) < R * 2.2) & (np.abs(y - cy) < R * 2.2)
            if m.any(): q = np.hypot(x[m] - cx, y[m] - cy) / R; h[m] += R * .22 * np.where(q < 1, (q ** 2 - 1) * .8 + .22, .22 * np.exp(-((q - 1) / .32) ** 2) * 1.) * (q < 2.2)
        if fine:
            for px, py, yaw, depth in s.prints:
                m = (np.abs(x - px) < .34) & (np.abs(y - py) < .34)
                if not m.any(): continue
                u = (x[m] - px) * math.cos(yaw) + (y[m] - py) * math.sin(yaw); v = -(x[m] - px) * math.sin(yaw) + (y[m] - py) * math.cos(yaw); w = .058 + .010 * np.cos(v * 14); e = np.sqrt((u / w) ** 2 + 0) ; k = np.maximum(np.abs(u) / w, np.abs(v) / .165); k = (np.abs(u / w) ** 3.2 + np.abs(v / .168) ** 3.2) ** (1 / 3.2)
                lug = .0045 * (np.sin(v * 2 * math.pi / .026) > .1) * (k < .92); h[m] += depth * np.where(k < 1, -(1 - smooth(.90, 1.0, k)) + 0, .42 * np.exp(-((k - 1.10) / .10) ** 2)) + lug * (k < 1)
        return h


def m_dust():
    m, N = material('Regolith'); m.displacement_method = 'BOTH'; P = N.n('ShaderNodeNewGeometry').outputs['Position']; n = lambda s, d=8, r=.6: N.n('ShaderNodeTexNoise', Vector=P, Scale=s, Detail=d, Roughness=r).outputs[0]
    a, b, c_, d_ = n(.35), n(6), n(60, 8, .68), n(420, 5, .7); g1 = N.ramp(N.n('ShaderNodeTexVoronoi', dict(feature='F1'), Vector=P, Scale=75).outputs['Distance'], .08, .40, 1, 0); g2 = N.ramp(N.n('ShaderNodeTexVoronoi', dict(feature='F1'), Vector=P, Scale=330).outputs['Distance'], .08, .45, 1, 0)
    col = N.mix(N.ramp(a, .35, .65), (.062, .055, .050), (.098, .086, .076)); col = N.mix(N.math('MULTIPLY', N.ramp(c_, .45, .75), .5), col, (.150, .132, .117)); col = N.mix(N.math('MULTIPLY', d_, .25), col, (.035, .031, .029))
    h = N.math('ADD', N.math('MULTIPLY', b, .020), N.math('ADD', N.math('MULTIPLY', c_, .0060), N.math('ADD', N.math('MULTIPLY', N.math('MULTIPLY', g1, N.ramp(b, .5, .65)), .0065), N.math('ADD', N.math('MULTIPLY', g2, .0011), N.math('MULTIPLY', d_, .0009)))))
    p = N.n('ShaderNodeBsdfPrincipled', Base_Color=col, Roughness=1., Diffuse_Roughness=1.); N.set(p, 'Specular IOR Level', .08); N.n('ShaderNodeOutputMaterial', Surface=p, Displacement=N.n('ShaderNodeDisplacement', Height=h, Midlevel=.0135, Scale=1.)); return m


def sky(stars=1., milky=1.):
    sc = bpy.context.scene; w = bpy.data.worlds.new('Space'); sc.world = w; w.use_nodes = True; N = Nodes(w.node_tree); V = N.n('ShaderNodeTexCoord').outputs['Generated']; tot = None
    for s, lo, e in ((60, .040, 26.), (150, .060, 9.), (330, .10, 3.2)):
        v = N.n('ShaderNodeTexVoronoi', dict(feature='F1'), Vector=V, Scale=s); r = N.n('ShaderNodeSeparateColor', Color=v.outputs['Color']); st = N.math('MULTIPLY', N.ramp(v.outputs['Distance'], lo * .3, lo, 1, 0), N.math('MULTIPLY', N.math('POWER', r.outputs[0], 7. / stars ** .5), e * stars)); c = N.n('ShaderNodeVectorMath', dict(operation='SCALE'), i0=N.mix(r.outputs[1], (1, .80, .62), (.70, .83, 1)), Scale=st).outputs[0]
        tot = c if tot is None else N.n('ShaderNodeVectorMath', dict(operation='ADD'), i0=tot, i1=c).outputs[0]
    mw = N.n('ShaderNodeVectorMath', dict(operation='DOT_PRODUCT'), i0=V, i1=(.35, .55, .76)).outputs['Value']; dust = N.n('ShaderNodeTexNoise', Vector=V, Scale=5, Detail=9, Roughness=.65).outputs[0]; band = N.math('MULTIPLY', N.math('EXPONENT', N.math('MULTIPLY', N.math('MULTIPLY', mw, mw), -14.)), N.ramp(dust, .38, .75)); mk = N.n('ShaderNodeVectorMath', dict(operation='SCALE'), i0=(.0065 * milky, .0060 * milky, .0072 * milky), Scale=band).outputs[0]
    cam = N.n('ShaderNodeLightPath').outputs['Is Camera Ray']; tot = N.n('ShaderNodeVectorMath', dict(operation='ADD'), i0=tot, i1=mk).outputs[0]; N.n('ShaderNodeOutputWorld', Surface=N.n('ShaderNodeBackground', Color=N.mix(cam, (.0035, .0038, .0045), tot), Strength=1.))
    l = bpy.data.lights.new('Sun', 'SUN'); l.energy = 9.5; l.color = (1, .965, .92); l.angle = math.radians(.35); o = link('Sun', l); o.rotation_euler = direction(*SUN).to_track_quat('Z', 'Y').to_euler()
    l = bpy.data.lights.new('PlanetShine', 'SUN'); l.energy = .55; l.color = (1, .82, .62); l.angle = math.radians(24); o = link('PlanetShine', l); o.rotation_euler = direction(GIANT[0], 25).to_track_quat('Z', 'Y').to_euler()


def deep_sky(pole, milky=1., stars=1.):
    """Night sky for a view with nothing else in it: few bright stars, more and more faint ones, crowded along a Milky Way with dark lanes. pole: axis of the Milky Way."""
    N = Nodes(bpy.context.scene.world.node_tree); V = N.n('ShaderNodeTexCoord').outputs['Generated']; vec = lambda op, a, b=None, s=None: N.n('ShaderNodeVectorMath', dict(operation=op), **{k: v for k, v in dict(i0=a, i1=b, Scale=s).items() if v is not None}).outputs[0]
    mw = N.n('ShaderNodeVectorMath', dict(operation='DOT_PRODUCT'), i0=V, i1=tuple(pole)).outputs['Value']; w1 = N.n('ShaderNodeTexNoise', Vector=V, Scale=4.5, Detail=12, Roughness=.66, Distortion=.08).outputs[0]; w2 = N.n('ShaderNodeTexNoise', Vector=vec('ADD', V, (3.1, 1.7, .4)), Scale=9., Detail=14, Roughness=.68, Distortion=.12).outputs[0]
    off = N.math('ADD', mw, N.math('MULTIPLY', N.math('SUBTRACT', w1, .5), .16)); g = lambda k: N.math('EXPONENT', N.math('MULTIPLY', N.math('MULTIPLY', off, off), -k)); wide, core = g(34.), g(210.)
    lane = N.math('MULTIPLY', N.ramp(w2, .47, .60), core); body = N.math('MULTIPLY', N.math('ADD', N.math('MULTIPLY', wide, .30), N.math('MULTIPLY', core, .85)), N.ramp(w1, .26, .72, .25, 1.)); body = N.math('MULTIPLY', body, N.math('SUBTRACT', 1., N.math('MULTIPLY', lane, .86))); tot = vec('SCALE', N.mix(core, (.46, .60, 1.), (1., .86, .74)), s=N.math('MULTIPLY', body, .040 * milky))
    for s, lo, dim, crowd in ((46, .024, .30, 0.), (120, .052, .085, .3), (280, .11, .036, .65), (520, .20, .020, .85)):
        v = N.n('ShaderNodeTexVoronoi', dict(feature='F1'), Vector=V, Scale=s); r = N.n('ShaderNodeSeparateColor', Color=v.outputs['Color']); L = N.math('MINIMUM', N.math('DIVIDE', dim * stars, N.math('MAXIMUM', r.outputs[0], .004)), 22.); near = N.ramp(v.outputs['Distance'], 0., lo, 1, 0); L = N.math('MULTIPLY', L, N.math('MULTIPLY', near, near))
        if crowd: L = N.math('MULTIPLY', L, N.math('LESS_THAN', r.outputs[2], N.math('ADD', 1. - crowd, N.math('MULTIPLY', body, crowd * 1.6))))
        tot = vec('ADD', tot, vec('SCALE', N.mix(r.outputs[1], (1, .78, .58), (.66, .80, 1)), s=L))
    cam = N.n('ShaderNodeLightPath').outputs['Is Camera Ray']; N.n('ShaderNodeOutputWorld', Surface=N.n('ShaderNodeBackground', Color=N.mix(cam, (.0035, .0038, .0045), tot), Strength=1.))


def across(cam, x, y, tilt):
    """Axis of a Milky Way that crosses this camera's picture at (x, y), in fractions of half its width, rising to the right by `tilt` degrees."""
    q = cam.matrix_world.to_quaternion(); k = .5 * cam.data.sensor_width / cam.data.lens; t = math.radians(tilt); return (q @ Vector((x * k, y * k, -1))).cross(q @ Vector((math.cos(t), math.sin(t), 0))).normalized()


def home(o, R, sun, glow=.030):
    """The blue planet seen from very far: sunlit side, cloud swirls, a breath of blue air round it. o: a ball of radius R; the light is worked out here, not by lamps."""
    m, N = material('HomeBall'); g = N.n('ShaderNodeNewGeometry'); dot = lambda a, b: N.n('ShaderNodeVectorMath', dict(operation='DOT_PRODUCT'), i0=a, i1=b).outputs['Value']; day = N.ramp(dot(g.outputs['Normal'], tuple(sun)), -.10, .75); face = N.math('ABSOLUTE', dot(g.outputs['Normal'], g.outputs['Incoming'])); P = N.n('ShaderNodeTexCoord').outputs['Object']
    c = N.n('ShaderNodeTexNoise', Vector=P, Scale=1.5 / R, Detail=4, Roughness=.55, Distortion=1.0).outputs[0]; l = N.n('ShaderNodeTexNoise', Vector=P, Scale=1.3 / R, Detail=4).outputs[0]; col = N.mix(N.ramp(l, .52, .60), (.012, .085, .48), (.09, .13, .07)); col = N.mix(N.ramp(c, .50, .68), col, (.92, .95, 1.)); col = N.mix(N.math('POWER', N.math('SUBTRACT', 1., face), 2.2), col, (.30, .62, 1.)); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeEmission', Color=col, Strength=N.math('MULTIPLY', day, 1.35))); o.data.materials.clear(); o.data.materials.append(m)
    m, N = material('HomeAir'); g = N.n('ShaderNodeNewGeometry'); face = N.math('ABSOLUTE', N.n('ShaderNodeVectorMath', dict(operation='DOT_PRODUCT'), i0=g.outputs['Normal'], i1=g.outputs['Incoming']).outputs['Value']); e = N.n('ShaderNodeEmission', Color=(.10, .36, 1., 1), Strength=N.math('MULTIPLY', N.math('POWER', face, 9.), glow)); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeAddShader', i0=N.n('ShaderNodeBsdfTransparent'), i1=e))
    b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=48, v_segments=24, radius=R * 4.5); me = bpy.data.meshes.new('HomeAir'); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(m); a = link('HomeAir', me); a.location = o.location; return a


def giant(D=5200., deg=16.5):
    """Banded gas giant with rings. The ball and the ring shadows are lit by the same Sun."""
    m, N = material('Giant'); P = N.n('ShaderNodeTexCoord').outputs['Object']; x = N.n('ShaderNodeSeparateXYZ', Vector=P); R = D * math.tan(math.radians(deg / 2)); lat = N.math('DIVIDE', x.outputs[2], R); sw = N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=P, i1=(1.6 / R, 1.6 / R, 9. / R)).outputs[0]
    t = N.n('ShaderNodeTexNoise', Vector=sw, Scale=1.7, Detail=9, Roughness=.58, Distortion=1.1).outputs[0]; l2 = N.math('ADD', lat, N.math('MULTIPLY', N.math('SUBTRACT', t, .5), .085)); b1 = N.n('ShaderNodeTexNoise', dict(noise_dimensions='1D'), W=l2, Scale=5.5, Detail=5, Roughness=.55).outputs[0]; b2 = N.n('ShaderNodeTexNoise', dict(noise_dimensions='1D'), W=N.math('ADD', l2, 7.), Scale=16, Detail=4).outputs[0]
    c = N.mix(N.ramp(b1, .32, .68), (.42, .27, .155), (.78, .64, .46)); c = N.mix(N.math('MULTIPLY', N.ramp(b2, .45, .7), .55), c, (.88, .78, .62)); c = N.mix(N.math('MULTIPLY', N.ramp(N.math('ABSOLUTE', lat), .55, 1.), .65), c, (.30, .27, .27)); p = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Roughness=1.); N.set(p, 'Specular IOR Level', 0.); N.n('ShaderNodeOutputMaterial', Surface=p)
    b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=192, v_segments=96, radius=R); me = bpy.data.meshes.new('Giant'); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(m); o = link('Giant', me); o.scale = (1, 1, .93); o.location = direction(*GIANT) * D; o.rotation_euler = (.30, .27, .0)
    m, N = material('Rings'); P = N.n('ShaderNodeTexCoord').outputs['Object']; r = N.n('ShaderNodeVectorMath', dict(operation='LENGTH'), i0=P).outputs['Value']; q = N.math('DIVIDE', r, R); n1 = N.n('ShaderNodeTexNoise', dict(noise_dimensions='1D'), W=q, Scale=15, Detail=8, Roughness=.7).outputs[0]; a = N.math('MULTIPLY', N.ramp(q, 1.24, 1.42), N.ramp(q, 2.18, 2.26, 1, 0)); gap = N.math('SUBTRACT', 1., N.math('MULTIPLY', N.ramp(q, 1.90, 1.915), N.ramp(q, 1.955, 1.97, 1, 0)))
    a = N.math('MULTIPLY', N.math('MULTIPLY', a, gap), N.ramp(n1, .25, .72, .12, .95)); c = N.mix(n1, (.44, .36, .28), (.82, .74, .62)); s = N.n('ShaderNodeAddShader', i0=N.n('ShaderNodeBsdfDiffuse', Color=c), i1=N.n('ShaderNodeBsdfTranslucent', Color=c)); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeMixShader', i0=a, i1=N.n('ShaderNodeBsdfTransparent'), i2=s))
    k = 256; q = np.arange(k) / k * 6.2832; v = np.concatenate([np.c_[np.cos(q) * R * f, np.sin(q) * R * f, 0 * q] for f in np.linspace(1.2, 2.3, 5)]); g = link('Rings', mesh('Rings', v, [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(4) for j in range(k)], m)); g.location = o.location; g.rotation_euler = o.rotation_euler
    m, N = material('BlueDot'); nr = N.n('ShaderNodeNewGeometry'); f = N.math('ABSOLUTE', N.n('ShaderNodeVectorMath', dict(operation='DOT_PRODUCT'), i0=nr.outputs['Normal'], i1=nr.outputs['Incoming']).outputs['Value']); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeMixShader', i0=N.math('POWER', f, 3.), i1=N.n('ShaderNodeBsdfTransparent'), i2=N.n('ShaderNodeEmission', Color=(.22, .50, 1., 1), Strength=14.)))
    b = bmesh.new(); bmesh.ops.create_uvsphere(b, u_segments=32, v_segments=16, radius=5000 * math.tan(math.radians(.17))); me = bpy.data.meshes.new('BlueDot'); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(m); o = link('BlueDot', me); o.location = direction(*DOT) * 5000


def ship(at, land):
    """The starship that brought him, standing on its legs a good walk away."""
    x, y = at; z0 = float(land.z(np.array([x]), np.array([y]))[0]); m, N = material('ShipSteel'); P = N.n('ShaderNodeTexCoord').outputs['Object']; br = N.n('ShaderNodeTexBrick', dict(offset=.5), Color1=(.60, .60, .59, 1), Color2=(.50, .50, .50, 1), Mortar=(.20, .20, .20, 1), Scale=.35, Mortar_Size=.004); xy = N.n('ShaderNodeSeparateXYZ', Vector=P); ang = N.math('ARCTAN2', xy.outputs[1], xy.outputs[0]); N.set(br, 'Vector', N.n('ShaderNodeCombineXYZ', X=N.math('MULTIPLY', ang, 4.4), Y=xy.outputs[2], Z=0.)); n = N.n('ShaderNodeTexNoise', Vector=P, Scale=1.4, Detail=8).outputs[0]
    c = N.mix(N.math('MULTIPLY', N.ramp(xy.outputs[2], 3, 16, 1, 0), N.ramp(n, .3, .7)), br.outputs[0], (.10, .085, .075)); p = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Metallic=.65, Roughness=N.math('ADD', .30, N.math('MULTIPLY', n, .22))); N.n('ShaderNodeOutputMaterial', Surface=p); A.materials(); M = A.MAT
    z = np.array([0, .3, 3, 24, 30, 35, 39, 42, 44, 45.2, 45.8]); r = np.array([3.6, 4.4, 4.5, 4.5, 4.35, 3.95, 3.25, 2.4, 1.5, .7, .05]); f = np.linspace(0, 45.8, 70); v, q = A.tube([(0, 0, a) for a in f], np.interp(f, z, r), 72, True, up=(1, 0, 0)); b = [A.obj('Ship', v, q, m)]
    for k in range(6):
        a = k / 6 * 6.2832 + .3; d = np.array([math.cos(a), math.sin(a), 0]); b.append(A.obj('Leg', *A.tube([d * 4.3 + [0, 0, 5.5], d * 6.4 + [0, 0, 1.4], d * 7.2 + [0, 0, -2.6]], [.34, .30, .26], 14), M['grey'])); b.append(A.obj('Strut', *A.tube([d * 4.2 + [0, 0, .8], d * 7.0 + [0, 0, -1.4]], [.17, .17], 10), M['metal'])); b.append(A.obj('Foot', *A.lathe([(0, 0), (1.05, 0), (1.05, .12), (.4, .34), (0, .34)], d * 7.2 + [0, 0, -2.85], (0, 0, 1), 28), M['dark']))
    for sx in (-1, 1): b.append(A.obj('Flap', np.array([[sx * 4.4, -.18, 3], [sx * 8.2, -.12, 3.4], [sx * 7.2, -.12, 10], [sx * 4.4, -.18, 13], [sx * 4.4, .18, 3], [sx * 8.2, .12, 3.4], [sx * 7.2, .12, 10], [sx * 4.4, .18, 13]]), [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3)], M['dark'], False))
    for a in np.linspace(-1.1, 1.1, 7): b.append(A.obj('Window', *A.lathe([(0, 0), (.36, 0), (.36, .05), (0, .05)], np.array([math.sin(a) * 4.32, -math.cos(a) * 4.32, 30.2]), (math.sin(a), -math.cos(a), .06), 20), A.m_glow('WindowGlow', (1., .72, .42), 7.) if a == -1.1 else bpy.data.materials['WindowGlow']))
    for a in (-.5, .6, 2.4): b.append(A.obj('Beacon', *A.lathe([(0, 0), (.22, 0), (.22, .1), (0, .1)], np.array([math.sin(a) * 4.5, -math.cos(a) * 4.5, 6.]), (math.sin(a), -math.cos(a), 0), 14), M['lamp']))
    e = bpy.data.objects.new('ShipRoot', None); bpy.context.scene.collection.objects.link(e)
    for o in b: o.parent = e
    e.location = (x, y, z0 + 2.7); e.rotation_euler = (.012, .008, math.atan2(x, -y) + 3.1416 + .5); return e


def fly(m, mat, clock):
    """Every vertex of the mesh is a grain with its own birth (t0), throw (v0) and size (rad)."""
    o = link(m.name, m)
    g = bpy.data.node_groups.new(m.name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); n = g.nodes.new; L = g.links.new
    def at(nm, t): x = n('GeometryNodeInputNamedAttribute'); x.data_type = t; x.inputs[0].default_value = nm; return x.outputs[0]
    def mt(op, a, b): x = n('ShaderNodeMath'); x.operation = op; [L(v, x.inputs[i]) if isinstance(v, bpy.types.NodeSocket) else setattr(x.inputs[i], 'default_value', v) for i, v in enumerate((a, b))]; return x.outputs[0]
    fr = n('GeometryNodeInputSceneTime').outputs['Frame']; vz = n('ShaderNodeSeparateXYZ'); L(at('v0', 'FLOAT_VECTOR'), vz.inputs[0]); dt = mt('MAXIMUM', mt('DIVIDE', mt('SUBTRACT', fr, at('t0', 'FLOAT')), 24. * clock), 0.); land_t = mt('DIVIDE', mt('MULTIPLY', vz.outputs[2], 2.), G); q = mt('MINIMUM', dt, land_t); c = n('ShaderNodeCombineXYZ'); L(mt('MULTIPLY', vz.outputs[0], q), c.inputs[0]); L(mt('MULTIPLY', vz.outputs[1], q), c.inputs[1]); L(mt('SUBTRACT', mt('MULTIPLY', vz.outputs[2], q), mt('MULTIPLY', mt('MULTIPLY', q, q), G / 2)), c.inputs[2])
    i, u = n('NodeGroupInput'), n('NodeGroupOutput'); sp = n('GeometryNodeSetPosition'); L(i.outputs[0], sp.inputs[0]); L(c.outputs[0], sp.inputs['Offset']); mp = n('GeometryNodeMeshToPoints'); L(sp.outputs[0], mp.inputs[0]); L(mt('MULTIPLY', at('rad', 'FLOAT'), mt('GREATER_THAN', dt, .0001)), mp.inputs['Radius']); sm = n('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value = mat; L(mp.outputs[0], sm.inputs[0]); L(sm.outputs[0], u.inputs[0]); o.modifiers.new('fly', 'NODES').node_group = g; return o


def spray(name, bursts, mat, land, clock, r=(.0008, .0035)):
    """Kicked dust: every grain flies its own arc in low gravity and drops, with no air to hold it up.  bursts: (film frame, place, heading, count, speed, spread)"""
    rg = np.random.default_rng(3); P, V, T, S = [], [], [], []
    for t, p, d, n, sp, wide in bursts:
        a = rg.normal(0, wide, n) + math.atan2(d[0], -d[1]); e = np.radians(rg.uniform(12, 58, n)); s = sp * rg.random(n) ** 1.4 * 1.25 + .05; o = rg.normal(0, .055, (n, 2)); P.append(np.c_[p[0] + o[:, 0], p[1] + o[:, 1], land.z(p[0] + o[:, 0], p[1] + o[:, 1], False) + .004]); V.append(np.c_[np.sin(a) * np.cos(e) * s, -np.cos(a) * np.cos(e) * s, np.sin(e) * s]); T.append(t + rg.exponential(1.8, n)); S.append(rg.uniform(*r, n) * (1 + 2.5 * (rg.random(n) < .03)))
    P, V, T, S = map(np.concatenate, (P, V, T, S)); m = bpy.data.meshes.new(name); m.from_pydata([tuple(map(float, p)) for p in P], [], []); m.attributes.new('v0', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', V.astype(np.float32).ravel()); m.attributes.new('t0', 'FLOAT', 'POINT').data.foreach_set('value', T.astype(np.float32)); m.attributes.new('rad', 'FLOAT', 'POINT').data.foreach_set('value', S.astype(np.float32)); m.materials.append(mat); o = link(name, m)
    o = fly(m, mat, clock); print('DUST grains', len(P)); return o


def veil(last, amount, at, size, turn, fine, dens, live, flow=3.2):
    """Fine dust between us and everything: a sheet of it streaming past. amount(t) 0..1; fine: 1 for a landscape, more for a close-up; live: the frames in which it is there at all."""
    m, N = material('DustVeil'); P = N.n('ShaderNodeNewGeometry').outputs['Position']; T = N.n('ShaderNodeValue').outputs[0]; A_ = N.n('ShaderNodeValue').outputs[0]
    for t in range(0, last + 2): T.default_value = t / 24; T.keyframe_insert('default_value', frame=t); A_.default_value = amount(t); A_.keyframe_insert('default_value', frame=t)
    f = N.n('ShaderNodeVectorRotate', dict(rotation_type='Z_AXIS'), Vector=N.n('ShaderNodeVectorMath', dict(operation='SCALE'), i0=P, Scale=fine).outputs[0], Angle=turn).outputs[0]; x = N.n('ShaderNodeSeparateXYZ', Vector=f).outputs; q = N.n('ShaderNodeCombineXYZ', X=N.math('MULTIPLY', x[0], .9), Y=N.math('ADD', N.math('MULTIPLY', x[1], .16), N.math('MULTIPLY', T, flow)), Z=N.math('SUBTRACT', N.math('MULTIPLY', x[2], 1.1), N.math('MULTIPLY', T, .9))).outputs[0]; n1 = N.n('ShaderNodeTexNoise', Vector=q, Scale=.55, Detail=6, Roughness=.62).outputs[0]
    d = N.math('MULTIPLY', N.math('MULTIPLY', A_, N.math('ADD', N.math('MULTIPLY', N.ramp(n1, .36, .66), 1.6), N.math('MULTIPLY', A_, 1.4))), dens); N.n('ShaderNodeOutputMaterial', Volume=N.n('ShaderNodeVolumePrincipled', Color=(.50, .45, .40, 1), Density=d, Anisotropy=.25, Emission_Color=(.30, .262, .228, 1), Emission_Strength=N.math('MULTIPLY', d, .24)))
    sc = bpy.context.scene; bpy.ops.mesh.primitive_cube_add(size=1, location=at); b = bpy.context.object; b.name = 'DustVeil'; b.scale = size; b.data.materials.append(m); b.visible_shadow = False
    for t in range(0, last + 2): b.hide_render = not live[0] <= t <= live[1]; b.keyframe_insert('hide_render', frame=t)
    sc.cycles.volume_step_rate = 3.; sc.cycles.volume_max_steps = 64; sc.cycles.volume_bounces = 0; return b


def build(prints, ship_at=(-158., 66.)):
    land = Land(prints); d = m_dust(); sky(); giant()
    q = np.linspace(-1, 1, 1001); ax = np.sign(q) * (np.abs(q) * 5.2 + np.abs(q) ** 9 * 1400); X, Y = np.meshgrid(ax, ax); Z = land.z(X, Y); n = len(q); i = np.arange(n * n).reshape(n, n); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    m = bpy.data.meshes.new('Land'); m.vertices.add(n * n); m.vertices.foreach_set('co', np.stack([X, Y, Z], -1).astype(np.float32).ravel()); m.loops.add(len(f) * 4); m.loops.foreach_set('vertex_index', f.astype(np.int32).ravel()); m.polygons.add(len(f)); m.polygons.foreach_set('loop_start', np.arange(len(f), dtype=np.int32) * 4); m.update(calc_edges=True); m.validate(); m.polygons.foreach_set('use_smooth', [True] * len(m.polygons)); m.materials.append(d); link('Land', m)
    rg = np.random.default_rng(12); from savanna import m_rock; mt, N = material('MoonRock'); P = N.n('ShaderNodeTexCoord').outputs['Object']; a = N.n('ShaderNodeTexNoise', Vector=P, Scale=3, Detail=10, Roughness=.65).outputs[0]; b = N.n('ShaderNodeTexNoise', Vector=P, Scale=25, Detail=8, Roughness=.7).outputs[0]; p = N.n('ShaderNodeBsdfPrincipled', Base_Color=N.mix(a, (.055, .049, .045), (.125, .110, .098)), Roughness=1., Normal=N.n('ShaderNodeBump', Height=N.math('ADD', a, N.math('MULTIPLY', b, .4)), Strength=1., Distance=.05)); N.set(p, 'Specular IOR Level', .1); N.n('ShaderNodeOutputMaterial', Surface=p)
    st = [stone(rg, f'moonrock{k}', mt, 4, .34) for k in range(8)]; c = 15000; r = rg.random(c) ** .8 * 120; a = rg.random(c) * 6.283; x, y = r * np.cos(a), r * np.sin(a); s = .004 * rg.random(c) ** -.75; s = np.minimum(s, np.where(r < 3.2, .022, np.where(r < 9, .11, np.where(r < 40, .40, .75)))) * (1 + r / 40); keep = np.array([min([math.hypot(px - i_, py - j_) for px, py, _, _ in prints] or [9]) > .20 for i_, j_ in zip(x, y)]); x, y, s, r = x[keep], y[keep], s[keep], r[keep]; k = len(x)
    scatter('MoonRocks', st, np.c_[x, y, land.z(x, y, False) + s * .12], np.c_[rg.normal(0, .5, (k, 2)), rg.random(k) * 6.28], s, rg.integers(0, 8, k))
    # Mountains as on the real Moon: huge, rounded, battered by impacts. No air, so no haze: only the hard shadow side tells the distance.
    t = np.linspace(0, 6.2832, 2401); u = np.linspace(0, 1, 170); T, U_ = np.meshgrid(t, u); R = 900 + 4700 * U_ ** 1.2; x, y = R * np.cos(T), R * np.sin(T); h = np.zeros_like(x); g = np.random.default_rng(31); wx, wy = 260 * fbm2(x, y, 60, 4, 1 / 900), 260 * fbm2(x, y, 61, 4, 1 / 900)
    for k in range(46): a = g.random() * 6.2832; q = g.uniform(2300, 4700); r_ = g.uniform(420, 1150); H = r_ * g.uniform(.24, .44); d = np.hypot(x + wx - q * np.cos(a), (y + wy - q * np.sin(a)) * g.uniform(.8, 1.25)) / r_; h = np.maximum(h, H * np.exp(-d ** 1.7 * 1.1)) + .22 * H * np.exp(-d ** 2)
    rough = fbm2(x, y, 62, 6, 1 / 170, .55); h = h * (1 + .10 * rough) + 5 * rough * smooth(.05, .3, U_)
    for k in range(420): a = g.random() * 6.2832; q = g.uniform(1000, 5000); r_ = min(26 / g.random() ** .6, 190); m_ = (np.abs(x - q * np.cos(a)) < 2 * r_) & (np.abs(y - q * np.sin(a)) < 2 * r_); d = np.hypot(x[m_] - q * np.cos(a), y[m_] - q * np.sin(a)) / r_; h[m_] += r_ * .20 * np.where(d < 1, (d ** 2 - 1) * .8 + .2, .2 * np.exp(-((d - 1) / .3) ** 2))
    h = h - 16 * (1 - smooth(0, .12, U_)); i = np.arange(x.size).reshape(x.shape); mm = mt.copy(); mm.name = 'FarRock'
    for nd in mm.node_tree.nodes:                                                         # the same rock, with grain that suits kilometres
        if nd.bl_idname == 'ShaderNodeTexNoise': nd.inputs['Scale'].default_value = .012 if nd.inputs['Scale'].default_value < 10 else .11
        if nd.bl_idname == 'ShaderNodeBump': nd.inputs['Distance'].default_value = 9.
    link('Mountains', mesh('Mountains', np.stack([x, y, h], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4), mm)); ship(ship_at, land); return land
