"""Two aircraft: a fighter of the 1940s and a jet of today. Nose towards +Y, wings along X. No real type and no real air force."""
import bpy, math
import numpy as np
from mathutils import Vector, Quaternion
from caveman_look import Nodes, material, link, smooth
from siege import merge, box
from savanna import mesh
import astronaut as A


def curve(xs, ys, x):
    """Smooth, never overshooting line through the points (xs rising)."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float); h = np.diff(xs); d = np.diff(ys, axis=0) / h.reshape(-1, *[1] * (ys.ndim - 1)); m = np.zeros_like(ys); m[0], m[-1] = d[0], d[-1]; p = d[:-1] * d[1:]; w1, w2 = (2 * h[1:] + h[:-1]).reshape(-1, *[1] * (ys.ndim - 1)), (h[1:] + 2 * h[:-1]).reshape(-1, *[1] * (ys.ndim - 1))
    with np.errstate(all='ignore'): m[1:-1] = np.where(p > 0, (w1 + w2) / (w1 / d[:-1] + w2 / d[1:]), 0)
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2); t = ((x - xs[i]) / h[i]).reshape(-1, *[1] * (ys.ndim - 1)); H = h[i].reshape(t.shape); return ys[i] * (1 + 2 * t) * (1 - t) ** 2 + m[i] * H * t * (1 - t) ** 2 + ys[i + 1] * t * t * (3 - 2 * t) + m[i + 1] * H * t * t * (t - 1)


def loft(S, n=90, k=64, caps=(True, True), arc=None):
    """S rows: y, x, z, half width, height above, depth below, squareness. arc: (from, to) angles for an open shell."""
    S = np.array(sorted(S), float); y = np.linspace(S[0, 0], S[-1, 0], n); C = curve(S[:, 0], S[:, 1:], y); q = np.arange(k) / k * 2 * math.pi if arc is None else np.linspace(*arc, k); V = []
    for yy, (x, z, w, t, b, e) in zip(y, C): c, s = np.cos(q), np.sin(q); V.append(np.c_[x + w * np.sign(c) * np.abs(c) ** (2 / e), np.full(k, yy), z + np.where(s > 0, t, b) * np.sign(s) * np.abs(s) ** (2 / e)])
    kk = k if arc is None else k - 1; f = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(kk)]
    if arc is None: f += ([tuple(range(k))[::-1]] if caps[0] else []) + ([tuple((n - 1) * k + j for j in range(k))] if caps[1] else [])
    return np.concatenate(V), f


def wing(St, side=1, cant=0., n=60, groove=None, camber=.02, at=(0, 0, 0), straight=False):
    """St rows: span, y of the front edge, chord, height, thickness, twist in degrees. groove: (span from, span to, place along the chord) of a hinge line. cant 90 makes a fin."""
    St = np.array(St, float); x = np.linspace(St[0, 0], St[-1, 0], n); x = np.unique(np.r_[x, St[:, 0]]) if straight else x; n = len(x); C = np.stack([np.interp(x, St[:, 0], St[:, i]) for i in range(1, 6)], 1) if len(St) < 4 or straight else curve(St[:, 0], St[:, 1:], x); base = np.unique(np.r_[(1 - np.cos(np.linspace(0, math.pi, 30))) / 2, [(groove[2] + d) for d in (-.012, -.006, 0, .006, .012)] if groove else []]); m = len(base); V = []
    th = 5 * (.2969 * np.sqrt(base) - .126 * base - .3516 * base ** 2 + .2843 * base ** 3 - .1015 * base ** 4); cl = np.where(base < .4, camber / .16 * (.8 * base - base ** 2), camber / .36 * (.2 + .8 * base - base ** 2))
    for xx, (y, c, z, t, tw) in zip(x, C):
        g = np.where((groove is not None) and (groove[0] < xx < groove[1]), 1., 0.) * (np.exp(-((base - groove[2]) / .004) ** 2) * .5 if groove else 0); up, lo = cl + th * t * (1 - g), cl - th * t * (1 - g); s, k = math.sin(math.radians(tw)), math.cos(math.radians(tw))
        for u, h in list(zip(base, up)) + list(zip(base[::-1][1:-1], lo[::-1][1:-1])): V.append((xx, y - (u * k + h * s) * c, z + (h * k - (u - .3) * s) * c))
    V = np.array(V); r = 2 * m - 2; f = [(i * r + j, i * r + (j + 1) % r, (i + 1) * r + (j + 1) % r, (i + 1) * r + j) for i in range(n - 1) for j in range(r)] + [tuple(range(r))[::-1], tuple((n - 1) * r + j for j in range(r))]; a = math.radians(cant); V = np.c_[(V[:, 0] * math.cos(a) - V[:, 2] * math.sin(a)) * side, V[:, 1], V[:, 0] * math.sin(a) + V[:, 2] * math.cos(a)] + np.array(at) * [side, 1, 1]; return V, f


# ---------------------------------------------------------------- materials
def m_paint(name, a, b, under, blot=.42, panel=(.62, .38), wear=.5, soot=(), band=None, gloss=.42, edge=None, metal=(.52, .52, .53), line=.3):
    """Painted sheet metal: plates, rivets, chips, streaks. soot: (x, y, z, length, width) of exhaust stains running back."""
    m, N = material(name); P = N.n('ShaderNodeTexCoord').outputs['Object']; x = N.n('ShaderNodeSeparateXYZ', Vector=P); nz = N.n('ShaderNodeSeparateXYZ', Vector=N.n('ShaderNodeTexCoord').outputs['Normal']).outputs[2]; X, Y, Z = x.outputs; flat = N.ramp(N.math('ABSOLUTE', nz), .60, .68)
    n = lambda s, d=7, r=.62, v=P: N.n('ShaderNodeTexNoise', Vector=v, Scale=s, Detail=d, Roughness=r).outputs[0]; big = n(blot, 2.5, .5); mid = n(2.1); fine = n(23., 8, .7); flow = N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=P, i1=(7., .55, 7.)).outputs[0]; st = n(1., 8, .66, flow); lum = []; ht = []
    for uv in (N.n('ShaderNodeCombineXYZ', X=Y, Y=X, Z=0.).outputs[0], N.n('ShaderNodeCombineXYZ', X=Y, Y=Z, Z=0.).outputs[0]):
        br = N.n('ShaderNodeTexBrick', dict(offset=.37), Vector=uv, Color1=(.2, .2, .2, 1), Color2=(.8, .8, .8, 1), Mortar=(.5, .5, .5, 1), Scale=1., Mortar_Size=.0045, Mortar_Smooth=.2, Brick_Width=panel[0], Row_Height=panel[1]); w = N.n('ShaderNodeVectorMath', dict(operation='SCALE'), i0=uv, Scale=1 / .045).outputs[0]; fr = N.n('ShaderNodeVectorMath', dict(operation='FRACTION'), i0=w).outputs[0]; ri = N.ramp(N.n('ShaderNodeVectorMath', dict(operation='DISTANCE'), i0=fr, i1=(.5, .5, 0)).outputs['Value'], .10, .16, 1, 0)
        b2 = N.n('ShaderNodeTexBrick', dict(offset=.37), Vector=uv, Color1=(0, 0, 0, 1), Color2=(0, 0, 0, 1), Mortar=(1, 1, 1, 1), Scale=1., Mortar_Size=.030, Brick_Width=panel[0], Row_Height=panel[1]).outputs[1]; lum.append((N.n('ShaderNodeSeparateColor', Color=br.outputs[0]).outputs[0], br.outputs[1])); ht.append(N.math('ADD', N.math('MULTIPLY', br.outputs[1], -1.), N.math('MULTIPLY', N.math('MULTIPLY', ri, b2), .5)))
    f2 = lambda i0, i1: N.n('ShaderNodeMix', dict(data_type='FLOAT'), i0=flat, i2=i0, i3=i1).outputs[0]; tone = f2(lum[1][0], lum[0][0]); ln = f2(lum[1][1], lum[0][1]); h = f2(ht[1], ht[0]); c = N.mix(N.ramp(big, .485, .515), a, b); c = N.mix(N.ramp(N.math('ADD', nz, N.math('MULTIPLY', N.math('SUBTRACT', big, .5), .25)), -.18, -.26), c, under)
    if band: c = N.mix(N.math('MULTIPLY', N.ramp(Y, band[0] - .01, band[0]), N.ramp(Y, band[1] + .01, band[1])), c, band[2])
    c = N.mix(N.math('MULTIPLY', N.math('SUBTRACT', tone, .5), .30), c, (.5, .5, .5)); c = N.mix(N.math('MULTIPLY', N.ramp(mid, .35, .75), .28), c, N.mix(.5, c, (.42, .40, .36))); c = N.mix(N.math('MULTIPLY', N.ramp(st, .50, .75), .45 * wear), c, (.035, .032, .028)); c = N.mix(N.math('MULTIPLY', ln, line), c, (.02, .02, .02)); s = None
    for sx, sy, sz, L, W in soot:
        q = N.math('DIVIDE', N.math('SUBTRACT', sy, Y), L); near = N.math('ADD', N.math('POWER', N.math('DIVIDE', N.math('SUBTRACT', Z, N.math('SUBTRACT', sz, N.math('MULTIPLY', q, .12))), W), 2.), 0.); g = N.math('MULTIPLY', N.math('EXPONENT', N.math('MULTIPLY', near, -1.)), N.math('MULTIPLY', N.ramp(q, 0., .06), N.ramp(q, 1., .05))); g = N.math('MULTIPLY', g, N.ramp(N.math('MULTIPLY', X, math.copysign(1, sx)), .2, .3)); s = g if s is None else N.math('MAXIMUM', s, g)
    if s is not None: c = N.mix(N.math('MULTIPLY', s, N.ramp(st, .15, .6, .55, .95)), c, (.022, .019, .017))
    chip = N.math('MULTIPLY', N.ramp(fine, .635, .66), N.ramp(mid, .52, .66)); chip = N.math('MULTIPLY', chip, wear); c = N.mix(chip, c, metal); p = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Metallic=chip, Roughness=N.math('ADD', gloss, N.math('ADD', N.math('MULTIPLY', N.math('SUBTRACT', st, .5), .35), N.math('MULTIPLY', N.math('SUBTRACT', fine, .5), .18))), Normal=N.n('ShaderNodeBump', Height=N.math('ADD', h, N.math('MULTIPLY', mid, .8)), Strength=.6, Distance=.004)); N.n('ShaderNodeOutputMaterial', Surface=p); return m


def m_metal(name, col, rough=.35, metal=1., heat=0.):
    m, N = material(name); P = N.n('ShaderNodeTexCoord').outputs['Object']; a = N.n('ShaderNodeTexNoise', Vector=P, Scale=9., Detail=8, Roughness=.65).outputs[0]; c = N.mix(N.ramp(a, .35, .72), col, tuple(v * .45 for v in col)); p = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Metallic=metal, Roughness=N.math('ADD', rough, N.math('MULTIPLY', N.math('SUBTRACT', a, .5), .4)), Normal=N.n('ShaderNodeBump', Height=a, Strength=.2, Distance=.004)); N.n('ShaderNodeOutputMaterial', Surface=p); return m


def m_glass(name, tint=(.92, .96, .95), body=.10, rough=.02):
    """Thin curved plastic: see through, but it carries the sky on its outside."""
    m, N = material(name); f = N.n('ShaderNodeFresnel', IOR=1.5).outputs[0]; g = N.n('ShaderNodeBsdfGlossy', Color=(1, 1, 1, 1), Roughness=rough); t = N.n('ShaderNodeBsdfTransparent', Color=(*tint, 1)); back = N.n('ShaderNodeNewGeometry').outputs['Backfacing']; N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeMixShader', i0=N.math('MULTIPLY', N.math('ADD', N.math('MULTIPLY', f, 1.2), body), N.math('SUBTRACT', 1., back), clamp=True), i1=t, i2=g)); return m


def decal(text, size, at, target, mat, side=1, spin=0.):
    """Painted letters laid onto the side of a body."""
    c = bpy.data.curves.new('Letters', 'FONT'); c.body = text; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.space_character = 1.1; c.offset = size * .018; o = link('Letters', c); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); o = link('Decal', me); me.materials.clear(); me.materials.append(mat)
    import bmesh
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.triangulate(b, faces=b.faces[:]); bmesh.ops.subdivide_edges(b, edges=[e for e in b.edges if e.calc_length() > size * .12], cuts=3, use_grid_fill=True); b.to_mesh(me); b.free()
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons([v.co[:] for v in target.data.vertices], [p.vertices[:] for p in target.data.polygons]); d = Vector((-side, 0, 0))
    for v in me.vertices:
        p = v.co.copy(); q = Vector((side * 4., at[1] + p.x * side, at[2] + p.y)); hit = tree.ray_cast(q, d)[0]; v.co = (hit if hit else Vector((side * at[0], q.y, q.z))) - d * .004
    return o


def pilot(kind, at):
    """Shoulders, head, hands out of sight. Looks ahead (+Y)."""
    x, y, z = at; E = lambda c, r, k=28: loft([(c[1] + r[1] * math.sin(a), c[0], c[2], max(.002, r[0] * math.cos(a)), max(.002, r[2] * math.cos(a)), max(.002, r[2] * math.cos(a)), 2.) for a in np.linspace(-1.5, 1.5, 13)], 26, k); old = kind == 'old'
    M = [m_metal('Leather' if old else 'FlightSuit', (.075, .035, .018) if old else (.075, .085, .055), .5, 0.), m_metal('Helmet' if old else 'HelmetGrey', (.085, .040, .020) if old else (.42, .43, .44), .45 if old else .28, 0.), m_metal('Skin2', (.42, .23, .16), .5, 0.), A.m_hard('Goggles' + kind, (.01, .011, .013), .05, 0., 0., 0.), m_metal('Straps', (.20, .17, .11), .8, 0.)]
    P = [(*E((x, y - .06, z - .34), (.27, .15, .26)), 0), (*E((x, y, z), (.088, .108, .130)), 2), (*E((x, y - .012, z + .012), (.100, .112, .132 if old else .150)), 1)] + [(*A.tube([(x + s * .24, y - .05, z - .30), (x + s * .30, y + .14, z - .56), (x + s * .14, y + .42, z - .62)], [.075, .062, .045], 16), 0) for s in (-1, 1)] + [(*A.tube([(x + s * .10, y + .05, z - .13), (x + s * .11, y + .10, z - .36), (x + s * .08, y + .10, z - .6)], [.020] * 3, 6, True, (1.6, .4)), 4) for s in (-1, 1)]
    P += [(*E((x + s * .037, y + .098, z + .020), (.034, .016, .027)), 3) for s in (-1, 1)] + [(*E((x, y + .085, z - .070), (.048, .065, .045)), 0 if old else 3)] if old else [(*E((x, y + .035, z + .020), (.098, .098, .075)), 3), (*E((x, y + .095, z - .062), (.050, .062, .055)), 0), (*A.tube([(x, y + .15, z - .09), (x + .06, y + .17, z - .22), (x + .10, y + .12, z - .42)], [.017] * 3, 10), 0)]
    return link('Pilot', merge('Pilot', P, M))


def finish(parts, name, deg=38):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    for o in parts:
        o.parent = e
        if o.type == 'MESH' and o.name.split('.')[0] not in ('Decal',): o.data.set_sharp_from_angle(angle=math.radians(deg))
    e.rotation_mode = 'QUATERNION'; return e


def m_jet(folder):
    """Low-visibility grey over hand-laid plates (see paint_jet.py): sheen, stains that run back, lights that glow at dusk."""
    import os
    m, N = material('JetSkin'); tc = N.n('ShaderNodeTexCoord'); P = tc.outputs['Object']; X, Y, Z = N.n('ShaderNodeSeparateXYZ', Vector=P).outputs; nx, ny, nz = N.n('ShaderNodeSeparateXYZ', Vector=tc.outputs['Normal']).outputs; flat = N.ramp(N.math('ABSOLUTE', nz), .60, .68)
    def pic(f, uv): im = bpy.data.images.load(os.path.join(folder, f + '.png')); im.colorspace_settings.name = 'Non-Color'; im.pack(); return N.n('ShaderNodeTexImage', dict(image=im, interpolation='Cubic'), Vector=uv).outputs[0]
    sc = lambda v, a, k: N.math('DIVIDE', N.math('SUBTRACT', v, a), k); uv = N.n('ShaderNodeCombineXYZ', X=sc(X, -5.2, 10.4), Y=sc(Y, -7., 16.)).outputs[0]; us = N.n('ShaderNodeCombineXYZ', X=sc(Y, -7., 16.), Y=sc(Z, -1.6, 5.)).outputs[0]; right = N.math('GREATER_THAN', nx, 0.)
    both = lambda e: N.mix(flat, N.mix(right, pic('jet_left' + e, us), pic('jet_right' + e, us)), pic('jet_top' + e, uv)); ln, tone, mk = N.n('ShaderNodeSeparateColor', Color=both('')).outputs; glow = N.n('ShaderNodeSeparateColor', Color=both('_glow')).outputs[0]
    n = lambda s, d=7, r=.62, v=P: N.n('ShaderNodeTexNoise', Vector=v, Scale=s, Detail=d, Roughness=r).outputs[0]; big = n(.21, 1.5, .5); mid = n(1.7); fine = n(26., 8, .7); st = n(1., 8, .68, N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=P, i1=(9., .5, 9.)).outputs[0]); nose = N.ramp(Y, 6.73, 6.76)
    c = N.mix(N.ramp(big, .47, .53), (.105, .115, .130), (.190, .202, .218)); c = N.mix(N.ramp(nz, -.20, -.30), c, (.25, .265, .28)); c = N.mix(nose, c, (.075, .078, .083)); c = N.mix(N.math('MULTIPLY', N.math('ABSOLUTE', N.math('SUBTRACT', tone, .5)), 1.5), c, N.mix(N.math('GREATER_THAN', tone, .5), (.03, .032, .036), (.36, .37, .38)))
    c = N.mix(N.math('MULTIPLY', N.ramp(mid, .40, .72), .30), c, (.27, .265, .25)); c = N.mix(N.math('MULTIPLY', N.ramp(st, .52, .74), .42), c, (.030, .028, .026)); above = N.ramp(nz, -.35, -.25); c = N.mix(N.math('MULTIPLY', N.math('MULTIPLY', N.ramp(mk, .62, .85), N.ramp(fine, .30, .42)), above), c, (.40, .41, .42)); c = N.mix(N.math('MULTIPLY', N.ramp(mk, .38, .15), above), c, (.022, .022, .024)); c = N.mix(N.math('MULTIPLY', ln, .80), c, (.014, .014, .016))
    hot = N.ramp(Y, -4.2, -5.5); c = N.mix(N.math('MULTIPLY', hot, .55), c, N.mix(st, (.05, .042, .038), (.16, .125, .10))); rub = N.math('MULTIPLY', N.ramp(fine, .62, .66), N.math('MULTIPLY', N.ramp(mid, .55, .68), .5)); c = N.mix(rub, c, (.45, .45, .46))
    h = N.math('ADD', N.math('MULTIPLY', ln, -1.), N.math('ADD', N.math('MULTIPLY', n(2.6, 3), 1.1), N.math('MULTIPLY', tone, .25))); rough = N.math('ADD', .30, N.math('ADD', N.math('MULTIPLY', N.math('SUBTRACT', st, .5), .40), N.math('ADD', N.math('MULTIPLY', N.math('SUBTRACT', tone, .5), .25), N.math('MULTIPLY', ln, .3))), clamp=True)
    p = N.n('ShaderNodeBsdfPrincipled', Base_Color=c, Metallic=N.math('MULTIPLY', rub, .8), Roughness=rough, Specular_IOR_Level=.62, Normal=N.n('ShaderNodeBump', Height=h, Strength=.7, Distance=.004)); lamp = N.n('ShaderNodeEmission', Color=(.62, 1., .42, 1), Strength=N.math('MULTIPLY', N.math('MULTIPLY', glow, above), 1.6)); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeAddShader', i0=p, i1=lamp)); return m


# ---------------------------------------------------------------- about 1943
def fighter(last, rps=23.):
    pt = m_paint('Camouflage', (.066, .072, .036), (.115, .108, .092), (.36, .42, .44), soot=[(s * .4, 1.75, .17, 5.2, .16) for s in (-1, 1)], band=(-3.02, -2.66, (.50, .56, .50)), wear=.75, line=.22); yl = m_paint('YellowEdge', (.62, .40, .035), (.62, .40, .035), (.62, .40, .035), wear=.9); ex = m_metal('Exhaust', (.17, .10, .065), .55); dk = m_metal('Dark', (.012, .012, .013), .7, 0.); gl = m_glass('Canopy'); fr = m_paint('FramePaint', (.060, .066, .034), (.060, .066, .034), (.060, .066, .034), wear=.6); rd = m_paint('Spinner', (.30, .030, .020), (.30, .030, .020), (.30, .030, .020), wear=.7, gloss=.30, line=.15); bl = m_metal('Blade', (.018, .018, .019), .42, 0.); wh = m_metal('Letters', (.52, .52, .47), .6, 0.); gn = m_metal('Gun', (.06, .06, .062), .35); O = []
    body = [(3.78, 0, .02, .375, .375, .375, 2), (3.3, 0, .01, .425, .45, .46, 2.2), (2.4, 0, 0, .46, .53, .55, 2.45), (1.4, 0, 0, .48, .58, .60, 2.6), (.42, 0, 0, .49, .63, .64, 2.6), (.10, 0, 0, .49, .50, .65, 2.8), (-.3, 0, 0, .485, .44, .64, 3.0), (-1.38, 0, 0, .465, .45, .60, 2.9), (-1.56, 0, 0, .455, .74, .58, 2.4), (-2.2, 0, .02, .40, .70, .50, 2.3), (-3.2, 0, .10, .27, .50, .36, 2.1), (-4.2, 0, .20, .13, .29, .22, 2), (-4.86, 0, .27, .035, .13, .10, 2)]
    P = [(*loft(body, 220, 72), 0)]; W = [(0., 1.05, 2.62, -.42, .135, 1.8), (.45, 1.05, 2.60, -.40, .135, 1.8), (1.5, 1.02, 2.46, -.29, .128, 1.4), (2.8, .90, 2.12, -.15, .115, .9), (4.0, .66, 1.60, -.02, .10, .3), (4.9, .32, 1.02, .08, .085, 0), (5.35, .02, .58, .12, .075, 0), (5.58, -.25, .20, .14, .07, 0), (5.62, -.34, .06, .145, .07, 0)]
    T = [(0., -3.62, 1.02, .30, .10, 0), (.5, -3.66, .98, .30, .10, 0), (1.2, -3.84, .72, .30, .09, 0), (1.52, -4.04, .40, .30, .09, 0), (1.60, -4.16, .14, .30, .08, 0)]; F = [(0., -3.35, 1.42, 0, .09, 0), (.4, -3.55, 1.24, 0, .09, 0), (.95, -3.92, .92, 0, .085, 0), (1.22, -4.18, .55, 0, .08, 0), (1.30, -4.34, .22, 0, .08, 0)]
    for s in (-1, 1):
        P += [(*wing(W, s, n=110, groove=(2.9, 5.0, .76)), 0), (*wing(T, s, n=44, groove=(.2, 1.45, .58), camber=0), 0), (*loft([(.02, s * 1.62, -.50, .34, .02, .12, 4), (-.18, s * 1.62, -.50, .36, .02, .20, 4), (-1.1, s * 1.62, -.44, .33, .02, .17, 4), (-1.5, s * 1.62, -.40, .28, .02, .03, 4)], 30, 36), 0), (*loft([(1.6, s * .30, -.42, .30, .20, .22, 2.4), (.9, s * .52, -.42, .36, .16, .18, 2.6), (-.4, s * .60, -.40, .38, .13, .16, 2.6), (-1.6, s * .45, -.32, .20, .12, .12, 2.4)], 40, 36), 0)]
        P += [(*box((s * 1.62, .035, -.565), (.58, .02, .13)), 2)]; q = [(xx, yy, z) for xx, yy, _, z, _, _ in W[2:7]]
        for gx, L in ((2.05, .62), (2.38, .50), (3.3, .22)): yy, z = np.interp(gx, [a[0] for a in W], [a[1] for a in W]), np.interp(gx, [a[0] for a in W], [a[3] for a in W]); P.append((*A.tube([(s * gx, yy - .2, z - .0), (s * gx, yy + L * .55, z), (s * gx, yy + L * .56, z), (s * gx, yy + L, z)], [.046, .040, .024, .022], 14), 3))
        for i in range(6): y = 3.02 - i * .235; a = np.array([(s * .40, y, .19), (s * .545, y - .015, .185), (s * .585, y - .10, .180), (s * .59, y - .17, .178)]); P.append((*A.tube(a, [.050, .050, .047, .045], 14, False, (1, 1.25)), 4)); P.append((*A.tube([a[2] + [0, .03, 0], a[3] + [0, .02, 0]], [.036] * 2, 12), 2))
        P.append((*loft([(3.15, s * .445, .19, .035, .11, .11, 3), (1.7, s * .475, .18, .035, .11, .11, 3)], 6, 24), 4))
    P += [(*wing(F, 1, 90., n=44, groove=(.1, 1.2, .62), camber=0, at=(0, 0, .44)), 0), (*loft([(2.55, 0, -.60, .15, .10, .10, 3), (2.2, 0, -.62, .17, .14, .12, 3), (1.1, 0, -.58, .14, .10, .06, 3)], 24, 30), 0), (*box((0, 2.565, -.60), (.22, .02, .13)), 2), (*A.tube([(0, -1.75, .70), (0, -1.85, 1.18)], [.022, .010], 10), 0), (*A.tube([(-3.9, .55, -.10), (-3.9, .62, -.22), (-3.9, 1.10, -.22)], [.012] * 3, 8), 3), (*A.tube([(0, -1.85, 1.17), (0, -4.25, 1.70)], [.003] * 2, 4), 3)]
    fus = link('Airframe', merge('Airframe', P, [pt, yl, dk, gn, ex])); O.append(fus)
    O.append(link('LeadEdge', merge('LeadEdge', [(*wing([(a, b + .006, .10 * c / 2, z, .9, 0) for a, b, c, z, _, _ in W[3:8]], s, n=50, camber=0), 0) for s in (-1, 1)], [yl])))
    can = [(.50, 0, .52, .20, .03, .02, 2.), (.40, 0, .52, .27, .14, .02, 2.), (.02, 0, .46, .335, .50, .02, 2.3), (-.45, 0, .44, .355, .62, .02, 2.3), (-1.0, 0, .44, .350, .60, .02, 2.3), (-1.50, 0, .46, .325, .34, .02, 2.2), (-1.62, 0, .48, .30, .28, .02, 2.2)]; O.append(link('Glass', merge('Glass', [(*loft(can, 60, 60, (False, False), (-.02, math.pi + .02)), 0)], [gl]))); Q = []; S = np.array(sorted(can)); hoop = lambda y, r=.014: (*A.tube([(w * np.sign(math.cos(a)) * abs(math.cos(a)) ** (2 / e) * 1.004, y, z + t * math.sin(a) ** (2 / e) * 1.004) for a in np.linspace(.001, math.pi - .001, 34) for (_, z, w, t, _, e) in [curve(S[:, 0], S[:, 1:], np.array([y]))[0]]], [r] * 34, 8, True, (1.5, .6), (0, 1, 0)), 0)
    Q += [hoop(y) for y in (.02, -.44, -.98)] + [(*A.tube([(s * .285, .40, .55), (s * .185, .03, .925)], [.016] * 2, 8), 0) for s in (-1, 1)] + [(*A.tube([(s * .343, .05, .46), (s * .36, -.45, .455), (s * .352, -1.0, .455), (s * .325, -1.52, .47)], [.020] * 4, 8), 0) for s in (-1, 1)] + [(*A.tube([(0, -.44, 1.063), (0, -.98, 1.043)], [.012] * 2, 8), 0), (*box((0, -1.22, .62), (.34, .08, .52)), 1), (*box((0, .22, .52), (.55, .06, .16)), 1), (*A.tube([(0, .16, .60), (0, .16, .72)], [.03, .045], 12), 1)]; O.append(link('Frame', merge('Frame', Q, [fr, dk]))); O.append(pilot('old', (0, -.78, .77)))
    O += [decal(tx, .62, (.4, yy, .06), fus, wh, s) for s in (-1, 1) for tx, yy in (('EV', -1.98 if s > 0 else -1.98),)]
    # propeller
    B = []; r = np.linspace(.16, 1.64, 34)
    for k in range(4):
        a = k * math.pi / 2; V = []
        for q in r: c = np.interp(q, (.16, .45, 1.0, 1.5, 1.60, 1.64), (.10, .20, .25, .19, .12, .03)); t = np.interp(q, (.16, .5, 1.64), (.08, .035, .008)); tw = math.radians(np.interp(q, (.16, 1.64), (66, 24))); u = np.arange(16) / 16 * 6.283; x_, z_ = c * .5 * np.cos(u), t * .5 * np.sin(u); V.append(np.c_[x_ * math.cos(tw) - z_ * math.sin(tw), x_ * math.sin(tw) + z_ * math.cos(tw), np.full(16, q)])
        V = np.concatenate(V); V = np.c_[V[:, 0] * math.cos(a) + V[:, 2] * math.sin(a), V[:, 1], -V[:, 0] * math.sin(a) + V[:, 2] * math.cos(a)]; f = [(i * 16 + j, i * 16 + (j + 1) % 16, (i + 1) * 16 + (j + 1) % 16, (i + 1) * 16 + j) for i in range(33) for j in range(16)]; B += [(V, [x for x in f if x[0] // 16 < 30], 0), (V, [x for x in f if x[0] // 16 >= 30], 1)]
    pr = link('Propeller', merge('Propeller', B, [bl, yl])); pr.location = (0, 3.98, .02); sp = link('SpinnerCone', merge('SpinnerCone', [(*A.lathe([(.365, -.20), (.372, 0), (.33, .22), (.24, .42), (.12, .56), (.0, .61)], np.zeros(3), (0, 1, 0), 56), 0)], [rd])); sp.location = pr.location
    for o in (pr, sp):
        for t in (0, last + 2): o.rotation_euler[1] = t / 24 * rps * 2 * math.pi; o.keyframe_insert('rotation_euler', index=1, frame=t)
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
        o.cycles.motion_steps = 6; O.append(o)
    return finish(O, 'Fighter')


# ---------------------------------------------------------------- today
def jet():
    import os; pt = m_jet(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')); dk = m_metal('JetDark', (.045, .047, .05), .55, 0.); hot = m_metal('Nozzle', (.24, .20, .175), .42); gl = m_glass('GoldCanopy', (.78, .64, .40), .16); wh = m_metal('Missile', (.42, .43, .44), .4, 0.); ln = m_metal('JetLetters', (.075, .08, .085), .6, 0.); O = []; P = []
    body = [(8.05, 0, -.02, .015, .015, .015, 2), (7.75, 0, -.02, .085, .085, .08, 2), (7.1, 0, -.02, .225, .225, .20, 2), (6.2, 0, 0, .385, .37, .33, 2.1), (5.4, 0, .02, .47, .44, .42, 2.2), (4.2, 0, .04, .55, .52, .50, 2.3), (3.0, 0, .06, .62, .70, .56, 2.4), (2.0, 0, .05, .74, .78, .62, 2.6), (.4, 0, .02, .95, .76, .68, 3.), (-1.8, 0, 0, 1.02, .70, .66, 3.2), (-3.6, 0, 0, .92, .66, .64, 2.8), (-4.9, 0, 0, .72, .62, .62, 2.3), (-5.5, 0, 0, .60, .59, .59, 2.)]; P.append((*loft(body, 240, 80, (False, True)), 0))
    W = [(.7, 1.15, 4.9, .02, .046, 0), (4.62, -2.15, 1.50, .0, .036, -1.5), (4.74, -2.40, 1.22, .0, .030, -1.5)]; T = [(.75, -3.7, 2.45, -.05, .042, 0), (3.02, -5.23, .92, -.10, .036, 0), (3.12, -5.42, .70, -.10, .030, 0)]; F = [(0, -2.35, 2.75, 0, .045, 0), (2.24, -4.43, 1.01, 0, .036, 0), (2.32, -4.62, .80, 0, .030, 0)]; K = [(.35, 4.5, 6., .13, .012, 0), (.62, 3.6, 5., .10, .014, 0), (.95, 2.1, 3.5, .06, .018, 0), (1.25, .9, 2.2, .03, .022, 0)]
    for s in (-1, 1):
        P += [(*wing(W, s, n=90, groove=(1.05, 4.5, .80), camber=.006, straight=True), 0), (*wing(T, s, n=40, camber=0, straight=True), 0), (*wing(F, s, 68., n=44, groove=(.25, 2.0, .72), camber=0, at=(.86, 0, .50), straight=True), 0), (*wing(K, s, n=40, camber=0, straight=True), 0)]
        ink = [(2.95, s * .96, -.10, .30, .46, .42, 5.), (2.2, s * .98, -.10, .33, .48, .44, 5.), (.6, s * .90, -.06, .34, .48, .46, 4.), (-1.4, s * .66, -.02, .36, .46, .44, 3.)]; P.append((*loft(ink, 40, 48, (True, False)), 0)); P.append((*loft([(2.94, s * .96, -.10, .275, .435, .395, 5.), (1.6, s * .92, -.10, .27, .42, .38, 4.)], 12, 48, (True, False)), 1))
        x = s * 4.86; P += [(*A.tube([(x, y, 0) for y in (-1.05, -1.14, -1.3, -3.95, -4.0)], [.012, .045, .064, .064, .045], 18), 2)] + [(np.array([(x + math.cos(a) * r, y, math.sin(a) * r) for r, y in ((.06, y0), (.26, y0 - .22), (.26, y0 - .36), (.06, y0 - .36))]), [(0, 1, 2, 3)], 2) for a in np.arange(4) * math.pi / 2 + .785 for y0 in (-1.75, -3.55)]
        for x_ in (3.15, 3.55, 3.95, 4.35): P.append((*A.tube([(s * x_, -3.66, 0), (s * x_, -3.96, -.01)], [.007, .003], 6), 1))            # wicks that bleed off static
        for x_ in (2.2, 2.6, 3.0): P.append((*A.tube([(s * x_, -6.12, -.08), (s * x_, -6.38, -.09)], [.007, .003], 6), 1))
        for x_, y_ in ((2.0, -3.1), (3.05, -3.05)): P.append((*loft([(y_ + .95, s * x_, -.10, .015, .02, .02, 2), (y_ + .4, s * x_, -.11, .07, .06, .09, 2), (y_ - .5, s * x_, -.10, .07, .06, .08, 2), (y_ - 1.0, s * x_, -.06, .01, .02, .02, 2)], 20, 16), 0))                                                                     # what moves the flaps
        x_ = s * 2.62; P += [(*box((x_, -1.55, -.19), (.05, 1.7, .26)), 0), (*A.tube([(x_, y, -.42) for y in (.45, .36, .18, -.05, -3.15, -3.2)], [.012, .045, .082, .092, .092, .07], 20), 2)] + [(np.array([(x_ + math.cos(a) * r, y, -.42 + math.sin(a) * r) for r, y in ((.09, y0), (.30, y0 - .26), (.30, y0 - .42), (.09, y0 - .42))]), [(0, 1, 2, 3)], 2) for a in np.arange(4) * math.pi / 2 + .785 for y0 in (-.9, -2.75)]
        P.append((np.array([(s * .74, 2.95, .30), (s * .74, 1.9, .16), (s * .76, 1.9, .42), (s * .76, 2.5, .44)]), [(0, 1, 2, 3)], 0)); P.append((*A.tube([(s * .20, 6.6, .20), (s * .285, 6.72, .24), (s * .29, 6.95, .24)], [.016, .012, .006], 8), 1))
    P += [(*A.tube([(0, 8.0, -.02), (0, 8.75, -.02)], [.014, .006], 8), 1)] + [(np.array([(e * w, y, z) for y, z, w in ((y0, z0, .012), (y0 - .16, z0 + h_, .006), (y0 - .30, z0 + h_, .006), (y0 - .34, z0, .012)) for e in (-1, 1)]), [(0, 2, 4, 6), (1, 7, 5, 3), (0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6)], 0) for y0, z0, h_ in ((1.35, .80, .24), (-.75, .70, .17), (-3.0, .64, .14))]; fus = link('JetBody', merge('JetBody', P, [pt, dk, wh])); O.append(fus)
    a = np.arange(24) / 24 * 6.283; pet = []
    for q in a: c0, c1 = math.cos(q), math.sin(q); d = .115; pet.append((np.array([(math.cos(q + o) * r, y, math.sin(q + o) * r) for r, y in ((.605, -5.45), (.60, -5.9), (.50, -6.45), (.47, -6.45), (.56, -5.9)) for o in (-d, d)]), [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(4)], 0))
    O.append(link('Nozzle', merge('Nozzle', pet + [(*A.tube([(0, -5.3, 0), (0, -5.5, 0), (0, -5.95, 0), (0, -6.35, 0)], [.55, .59, .54, .455], 48, False), 0), (*A.lathe([(0, 0), (.50, 0), (.50, .04), (0, .04)], np.array([0, -5.5, 0]), (0, 1, 0), 40), 1)], [hot, A.m_glow('Burner', (1., .55, .28), 26.)])))
    can = [(5.75, 0, .30, .10, .10, .02, 2), (5.45, 0, .30, .25, .22, .02, 2), (4.7, 0, .34, .36, .56, .02, 2.1), (4.1, 0, .38, .39, .66, .02, 2.1), (3.3, 0, .46, .37, .52, .02, 2.1), (2.6, 0, .58, .22, .24, .02, 2)]; O.append(link('JetGlass', merge('JetGlass', [(*loft(can, 60, 60, (False, False), (-.02, math.pi + .02)), 0)], [gl]))); arch = lambda y, g=1.012: (lambda r: [(r[1] * g * math.cos(q), y, r[2] - .015 + r[3] * g * math.sin(q)) for q in np.linspace(-.03, math.pi + .03, 26)])([float(np.interp(y, [c[0] for c in can[::-1]], [c[i] for c in can[::-1]])) for i in (0, 3, 2, 4)])
    rail = lambda s: [(s * float(np.interp(y, [c[0] for c in can[::-1]], [c[3] for c in can[::-1]])) * 1.01, y, float(np.interp(y, [c[0] for c in can[::-1]], [c[2] for c in can[::-1]])) - .01) for y in np.linspace(5.72, 2.62, 24)]
    O.append(link('CanopyFrame', merge('CanopyFrame', [(*A.tube(arch(4.92), [.022] * 26, 8), 0), (*A.tube(arch(3.02), [.020] * 26, 8), 0)] + [(*A.tube(rail(s), [.024] * 24, 8), 0) for s in (-1, 1)] + [(*box((0, 5.12, .70), (.17, .02, .16)), 0)], [dk]))); O.append(link('JetSeat', merge('JetSeat', [(*box((0, 3.62, .66), (.42, .16, .62)), 0), (*box((0, 5.02, .50), (.50, .20, .16)), 0), (*loft([(5.3, 0, .28, .33, .10, .1, 2.6), (3.0, 0, .40, .36, .10, .1, 2.6)], 8, 30), 0)], [dk]))); O.append(pilot('new', (0, 3.98, .80)))
    O += [decal('17', .42, (.45, 5.35, -.02), fus, ln, s) for s in (-1, 1)]
    for y_, w_ in ((-6.75, 150.), (-7.9, 60.)): l = bpy.data.lights.new('EngineGlow', 'POINT'); l.energy = w_; l.shadow_soft_size = .4; l.color = (1., .50, .30); o = link('EngineGlow', l); o.location = (0, y_, 0); O.append(o)
    m, N = material('Afterburner'); P_ = N.n('ShaderNodeTexCoord').outputs['Object']; x = N.n('ShaderNodeSeparateXYZ', Vector=P_); g = N.n('ShaderNodeNewGeometry'); fc = N.math('ABSOLUTE', N.n('ShaderNodeVectorMath', dict(operation='DOT_PRODUCT'), i0=g.outputs['Normal'], i1=g.outputs['Incoming']).outputs['Value']); u = N.math('MULTIPLY', N.math('ADD', x.outputs[1], 6.3), -1.); di = N.math('POWER', N.math('ABSOLUTE', N.math('COSINE', N.math('MULTIPLY', u, 2.6))), 6.); fall = N.math('EXPONENT', N.math('MULTIPLY', u, -.55)); e = N.math('MULTIPLY', N.math('MULTIPLY', N.math('POWER', fc, 2.2), fall), N.math('ADD', .42, N.math('MULTIPLY', N.math('MULTIPLY', di, N.math('POWER', fc, 3.)), .75))); col = N.mix(N.math('MULTIPLY', N.math('POWER', fc, 1.5), N.math('ADD', N.math('MULTIPLY', di, .50), N.ramp(u, 3.4, 0., 0., .95)), clamp=True), (.34, .20, 1.), (1., .46, .17)); N.n('ShaderNodeOutputMaterial', Surface=N.n('ShaderNodeAddShader', i0=N.n('ShaderNodeBsdfTransparent'), i1=N.n('ShaderNodeEmission', Color=col, Strength=N.math('MULTIPLY', e, 3.6))))
    fl = link('Flame', merge('Flame', [(*A.tube([(0, -6.3 - y, 0) for y in np.linspace(0, 6.2, 30)], [.44 * (1 - (y / 6.4) ** 1.6) * (1 + .025 * abs(math.cos(y * 2.6))) + .003 for y in np.linspace(0, 6.2, 30)], 36, False), 0)], [m])); fl.visible_shadow = False; O.append(fl)
    for x, c in ((4.9, (.05, 1., .25)), (-4.9, (1., .05, .03))): b = link('NavLight', merge('NavLight', [(*A.tube([(x, -2.95, 0), (x, -2.85, 0)], [.035] * 2, 12), 0)], [A.m_glow(f'Nav{x > 0}', c, 60.)])); O.append(b)
    return finish(O, 'Jet')
