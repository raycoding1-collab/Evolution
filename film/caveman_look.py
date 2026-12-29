"""Skin, eyes, hair and beard for the hunter.  blender -b caveman_body.blend -P caveman_look.py -- out.blend maps_dir skins_dir"""
import bpy, sys, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

rng = np.random.default_rng(11)


# ---------------------------------------------------------------- helpers
class Nodes:
    """Tiny helper so that shaders read like formulas."""
    def __init__(s, tree):
        s.t = tree; tree.nodes.clear()

    def n(s, kind, props=None, **inp):
        x = s.t.nodes.new(kind)
        for k, v in (props or {}).items():
            setattr(x, k, v)
        for k, v in inp.items():
            s.set(x, k, v)
        return x

    def set(s, x, k, v):
        k = int(k[1:]) if k[0] == 'i' and k[1:].isdigit() else k.replace('_', ' ')
        sock = x.inputs[k]
        if isinstance(v, bpy.types.NodeSocket):
            s.t.links.new(v, sock)
        elif isinstance(v, bpy.types.Node):
            s.t.links.new(v.outputs[0], sock)
        else:
            sock.default_value = v

    def math(s, op, a, b=0., c=None, clamp=False):
        x = s.n('ShaderNodeMath', dict(operation=op, use_clamp=clamp), i0=a, i1=b)
        if c is not None:
            s.set(x, 'i2', c)
        return x.outputs[0]

    def ramp(s, v, lo, hi, a=0., b=1.):
        return s.n('ShaderNodeMapRange', dict(interpolation_type='SMOOTHSTEP'), Value=v, From_Min=lo, From_Max=hi, To_Min=a, To_Max=b).outputs[0]

    def mix(s, f, a, b, mode='MIX'):
        x = s.t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = mode
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket):
                s.t.links.new(v, x.inputs[i])
            else:
                x.inputs[i].default_value = v if i == 0 else (*v, 1)
        return x.outputs[2]

    def img(s, path, uv, data=False, ext='EXTEND'):
        im = bpy.data.images.load(path, check_existing=True)
        if data:
            im.colorspace_settings.name = 'Non-Color'
        return s.n('ShaderNodeTexImage', dict(image=im, extension=ext, interpolation='Cubic'), Vector=uv)

    def attr(s, name):
        return s.n('ShaderNodeAttribute', dict(attribute_name=name))


def material(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, Nodes(m.node_tree)


# ---------------------------------------------------------------- skin
def skin(maps, skins):
    m, N = material('Skin')
    m.displacement_method = 'BOTH'
    rest = N.attr('rest').outputs['Vector']; head = N.attr('headmask').outputs['Fac']; lip = N.attr('lipmask').outputs['Fac']
    huv = N.n('ShaderNodeUVMap', dict(uv_map='headuv')); buv = N.n('ShaderNodeUVMap', dict(uv_map='UVMap'))
    hc = N.img(maps + '/head_colour.png', huv).outputs[0]
    hh = N.img(maps + '/head_height.png', huv, True).outputs[0]
    wear = N.n('ShaderNodeSeparateColor', Color=N.img(maps + '/head_wear.png', huv, True).outputs[0])
    a = N.img(skins + '/old_lightskinned_male_diffuse2.png', buv).outputs[0]
    b = N.img(skins + '/old_darkskinned_male_diffuse.png', buv).outputs[0]
    body = N.mix(.5, a, b)
    big = N.n('ShaderNodeTexNoise', Vector=rest, Scale=14, Detail=6, Roughness=.62).outputs[0]
    fine = N.n('ShaderNodeTexNoise', Vector=rest, Scale=130, Detail=4, Roughness=.6).outputs[0]
    # the body: blotchy, sunburnt, rubbed with earth; knees and elbows darker; mud splashed up the legs
    ab = N.n('ShaderNodeVectorMath', dict(operation='ABSOLUTE'), i0=rest).outputs[0]; dst = lambda c, r0, r1: N.ramp(N.n('ShaderNodeVectorMath', dict(operation='DISTANCE'), i0=ab, i1=c).outputs['Value'], r1, r0)
    wide = N.n('ShaderNodeTexNoise', Vector=rest, Scale=4.5, Detail=6, Roughness=.6).outputs[0]; mid = N.n('ShaderNodeTexNoise', Vector=rest, Scale=42, Detail=7, Roughness=.66).outputs[0]
    body = N.mix(N.ramp(wide, .32, .68), N.mix(1., body, (.70, .62, .56), 'MULTIPLY'), N.mix(1., body, (1.10, 1.0, .92), 'MULTIPLY')); body = N.mix(N.math('MULTIPLY', N.ramp(mid, .42, .70), .45), body, N.mix(1., body, (.78, .56, .46), 'MULTIPLY'))
    joint = N.math('MAXIMUM', dst((.149, .080, .525), .012, .062), dst((.389, .035, 1.205), .010, .050)); body = N.mix(N.math('MULTIPLY', joint, .55), body, (.115, .050, .030))
    dirt_b = N.math('MULTIPLY', N.ramp(big, .40, .78), N.ramp(fine, .25, .75), clamp=True)
    zz = N.n('ShaderNodeSeparateXYZ', Vector=rest).outputs[2]; low = N.ramp(N.math('ADD', zz, N.math('MULTIPLY', N.math('SUBTRACT', big, .5), .75)), .04, .60, .95, 0.)      # dust climbs from the feet
    dirt_b = N.math('MAXIMUM', dirt_b, N.math('MULTIPLY', low, N.ramp(fine, .2, .6, .55, 1.)))
    rub = N.math('MULTIPLY', N.ramp(N.n('ShaderNodeTexNoise', Vector=N.n('ShaderNodeVectorMath', dict(operation='MULTIPLY'), i0=rest, i1=(1., 1., .38)).outputs[0], Scale=17, Detail=8, Roughness=.7).outputs[0], .50, .72), .75); dirt_b = N.math('MAXIMUM', dirt_b, rub)
    splash = N.math('MULTIPLY', N.ramp(N.n('ShaderNodeTexNoise', Vector=rest, Scale=62, Detail=4, Roughness=.55).outputs[0], .60, .655), N.ramp(zz, .85, .15))
    body = N.mix(N.math('MULTIPLY', dirt_b, .70), body, N.mix(fine, (.085, .052, .031), (.150, .102, .066))); body = N.mix(N.math('MULTIPLY', splash, .85), body, (.050, .030, .019)); dirt_b = N.math('MAXIMUM', dirt_b, splash)
    body = N.mix(1., body, (.90, 1.10, 1.22), 'MULTIPLY')
    col = N.mix(head, body, hc)
    # pores: small pits, denser on nose and cheeks; between them a fine net of skin lines
    warp = N.n('ShaderNodeVectorMath', dict(operation='ADD'), i0=rest,
               i1=N.n('ShaderNodeVectorMath', dict(operation='SCALE'), i0=N.n('ShaderNodeTexNoise', Vector=rest, Scale=600).outputs[1], Scale=.0009).outputs[0]).outputs[0]
    pore = N.n('ShaderNodeTexVoronoi', dict(feature='F1'), Vector=warp, Scale=1150, Randomness=1.).outputs['Distance']
    pit = N.ramp(pore, .05, .42)
    net = N.n('ShaderNodeTexVoronoi', dict(feature='DISTANCE_TO_EDGE'), Vector=warp, Scale=1500, Randomness=1.).outputs['Distance']
    net = N.ramp(net, .0, .16)
    grain = N.n('ShaderNodeTexNoise', Vector=rest, Scale=2600, Detail=3).outputs[0]
    micro = N.math('ADD', N.math('MULTIPLY', pit, .48), N.math('ADD', N.math('MULTIPLY', net, .09), N.math('MULTIPLY', grain, .55)))
    col = N.mix(N.math('MULTIPLY', N.math('SUBTRACT', 1., pit), .30), col, (.10, .035, .018))
    dirt = N.n('ShaderNodeMix', dict(data_type='FLOAT'), i0=head, i2=dirt_b, i3=wear.outputs[1]).outputs[0]
    oil = N.n('ShaderNodeMix', dict(data_type='FLOAT'), i0=head, i2=N.math('MULTIPLY', N.math('SUBTRACT', 1., dirt_b), N.ramp(big, .3, .7, .0, .10)), i3=wear.outputs[0]).outputs[0]
    rough = N.math('ADD', N.math('SUBTRACT', .56, N.math('MULTIPLY', oil, .24)), N.math('MULTIPLY', dirt, .28))
    rough = N.math('ADD', rough, N.math('MULTIPLY', N.math('SUBTRACT', 1., head), .13)); rough = N.math('ADD', rough, N.math('MULTIPLY', N.math('SUBTRACT', grain, .5), .22), clamp=True)
    vein = N.math('POWER', N.math('SUBTRACT', 1., N.math('ABSOLUTE', N.math('SUBTRACT', N.math('MULTIPLY', N.n('ShaderNodeTexNoise', Vector=rest, Scale=15, Detail=2, Distortion=.8).outputs[0], 2.), 1.))), 14.)
    form = N.math('ADD', N.math('MULTIPLY', mid, 1.), N.math('ADD', N.math('MULTIPLY', vein, .34), N.math('ADD', N.math('MULTIPLY', big, .9), N.math('MULTIPLY', splash, .35)))); coarse = N.n('ShaderNodeBump', Height=form, Strength=N.math('SUBTRACT', 1., head), Distance=.0030)
    bump = N.n('ShaderNodeBump', Height=micro, Strength=1., Distance=.00015, Normal=coarse)
    p = N.n('ShaderNodeBsdfPrincipled', dict(subsurface_method='RANDOM_WALK'), Base_Color=col, Roughness=rough, Normal=bump, Subsurface_Weight=.62, Subsurface_Scale=.0024,
            Subsurface_Radius=(1., .42, .26), Subsurface_Anisotropy=.75, IOR=1.42)
    N.set(p, 'Coat Weight', N.math('MULTIPLY', oil, .22)); N.set(p, 'Coat Roughness', .22); N.set(p, 'Coat Normal', bump)
    ht = N.math('MULTIPLY', N.math('SUBTRACT', hh, .5), N.math('MULTIPLY', head, .0034))
    d = N.n('ShaderNodeDisplacement', Height=ht, Midlevel=0., Scale=1.)
    o = N.n('ShaderNodeOutputMaterial', Surface=p, Displacement=d)
    return m


# ---------------------------------------------------------------- eyes
EYE_R = .01435


def eye_meshes():
    """Eyeball with a sunken iris, and the clear cornea dome that sits over it."""
    seg, ir = 96, .0063
    lim = math.asin(ir / EYE_R)
    th = np.r_[np.linspace(0, lim, 26), np.linspace(lim, math.pi, 60)[1:]]

    def lathe(name, r_of, push):
        v, f = [], []
        for i, t in enumerate(th):
            for k in range(seg):
                q = 2 * math.pi * k / seg; r = r_of(t)
                v.append((r * math.sin(t) * math.cos(q), -r * math.cos(t) + push(t), r * math.sin(t) * math.sin(q)))
        for i in range(len(th) - 1):
            for k in range(seg):
                f.append((i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k))
        m = bpy.data.meshes.new(name); m.from_pydata(v, [], f); m.polygons.foreach_set('use_smooth', [True] * len(f)); m.update()
        return m

    sm = lambda e: max(0, min(1, e)) ** 2 * (3 - 2 * max(0, min(1, e)))
    ball = lathe('Eyeball', lambda t: EYE_R, lambda t: .0021 * sm((lim * 1.02 - t) / (lim * .30)) * (1 - .25 * sm(1 - t / lim)) if t < lim * 1.02 else 0)
    cornea = lathe('Cornea', lambda t: EYE_R + .00007, lambda t: -.0013 * sm((lim * 1.18 - t) / (lim * 1.05)))
    return ball, cornea


def eye_materials():
    m, N = material('Eyeball')
    P = N.n('ShaderNodeTexCoord').outputs['Object']; x = N.n('ShaderNodeSeparateXYZ', Vector=P)
    r = N.math('SQRT', N.math('ADD', N.math('MULTIPLY', x.outputs[0], x.outputs[0]), N.math('MULTIPLY', x.outputs[2], x.outputs[2])))
    ang = N.math('ARCTAN2', x.outputs[2], x.outputs[0])
    rad = N.math('DIVIDE', r, .0063)
    v = N.n('ShaderNodeCombineXYZ', X=N.math('COSINE', ang), Y=N.math('SINE', ang), Z=N.math('MULTIPLY', rad, .28))
    fib = N.n('ShaderNodeTexNoise', Vector=v, Scale=26, Detail=5, Roughness=.7).outputs[0]
    fib2 = N.n('ShaderNodeTexNoise', Vector=v, Scale=7, Detail=3).outputs[0]
    iris = N.mix(N.ramp(fib, .36, .66), (.014, .0055, .0025), (.105, .046, .017))
    iris = N.mix(N.ramp(N.math('ADD', rad, N.math('MULTIPLY', fib2, .22)), .50, .72), N.mix(N.ramp(fib, .4, .6), (.034, .015, .006), (.115, .055, .021)), iris)
    iris = N.mix(N.ramp(rad, .74, .98), iris, (.010, .006, .004))
    pup = N.ramp(N.math('ADD', rad, N.math('MULTIPLY', N.math('SUBTRACT', fib, .5), .05)), .33, .37)
    iris = N.mix(pup, (.0015, .0012, .001), iris)
    # white of the eye: yellowed, bloodshot towards the corners
    vein = N.n('ShaderNodeTexNoise', Vector=P, Scale=230, Detail=5, Roughness=.62, Distortion=1.6).outputs[0]
    vein = N.math('SUBTRACT', 1., N.ramp(N.math('ABSOLUTE', N.math('SUBTRACT', vein, .5)), .0, .030), clamp=True)
    side = N.ramp(rad, 1.05, 1.9)
    white = N.mix(side, (.50, .43, .36), (.42, .24, .17))
    white = N.mix(N.math('MULTIPLY', vein, N.math('ADD', .30, N.math('MULTIPLY', side, .55))), white, (.36, .045, .025))
    col = N.mix(N.ramp(rad, .93, 1.10), iris, white)
    p = N.n('ShaderNodeBsdfPrincipled', Base_Color=col, Roughness=.45, Subsurface_Weight=.35, Subsurface_Scale=.002, Subsurface_Radius=(1., .4, .25))
    N.set(p, 'Specular IOR Level', .15)
    N.n('ShaderNodeOutputMaterial', Surface=p)
    w, N = material('Wet')                                       # clear film: reflects, never darkens what lies under it
    P = N.n('ShaderNodeTexCoord').outputs['Object']
    b = N.n('ShaderNodeBump', Height=N.n('ShaderNodeTexNoise', Vector=P, Scale=420, Detail=2).outputs[0], Strength=.10, Distance=.0002)
    f = N.math('MINIMUM', N.n('ShaderNodeFresnel', IOR=1.38, Normal=b).outputs[0], .13)
    s = N.n('ShaderNodeMixShader', i0=f, i1=N.n('ShaderNodeBsdfTransparent'), i2=N.n('ShaderNodeBsdfGlossy', Roughness=.035, Normal=b))
    N.n('ShaderNodeOutputMaterial', Surface=s)
    return m, w


def to_head(o, rig, M):
    o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = 'head'
    bpy.context.view_layer.update(); o.matrix_world = M


def link(name, data):
    o = bpy.data.objects.new(name, data); bpy.context.scene.collection.objects.link(o); return o


# ---------------------------------------------------------------- hair
def lerp_table(x, xs, ys):
    return np.interp(np.abs(x), xs, ys)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


class Head:
    def __init__(s, h):
        me = h.data; me.calc_loop_triangles()
        s.v = np.zeros(len(me.vertices) * 3, np.float32); me.attributes['rest'].data.foreach_get('vector', s.v); s.v = s.v.reshape(-1, 3).astype(float)
        tri = np.zeros(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', tri); s.tri = tri.reshape(-1, 3)
        lt = np.zeros(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('loops', lt); s.lt = lt.reshape(-1, 3)
        uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers['headuv'].data.foreach_get('uv', uv); s.uv = uv.reshape(-1, 2)
        s.lip = np.zeros(len(me.vertices), np.float32); me.attributes['lipmask'].data.foreach_get('value', s.lip)
        n = np.zeros((len(s.v), 3)); A, B, C = (s.v[s.tri[:, k]] for k in range(3)); fn = np.cross(B - A, C - A)
        for k in range(3):
            np.add.at(n, s.tri[:, k], fn)
        s.n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
        s.area = np.linalg.norm(fn, axis=1) / 2
        s.bvh = BVHTree.FromPolygons([Vector(p) for p in s.v], [tuple(int(i) for i in t) for t in s.tri])

    def scatter(s, density, count, zmin=1.46, xmax=.11, uv=None):
        """Roots spread over the skin in proportion to density(points)."""
        cen = s.v[s.tri].mean(1); ok = (cen[:, 2] > zmin) & (np.abs(cen[:, 0]) < xmax); UV = s.uv if uv is None else uv
        w = s.area * ok; got = []; tot = 0
        while tot < count:
            t = rng.choice(len(w), count * 6, p=w / w.sum()); r = rng.random((len(t), 2)); f = r.sum(1) > 1; r[f] = 1 - r[f]
            b = np.c_[1 - r.sum(1), r]
            p = (s.v[s.tri[t]] * b[..., None]).sum(1); lp = (s.lip[s.tri[t]] * b).sum(1)
            nn = (s.n[s.tri[t]] * b[..., None]).sum(1); nn /= np.linalg.norm(nn, axis=1)[:, None]
            k = rng.random(len(t)) < density(p, nn, lp)
            got.append((p[k], nn[k], (UV[s.lt[t[k]]] * b[k][..., None]).sum(1))); tot += k.sum()
            if len(got) > 60:
                break
        return tuple(np.concatenate([g[i] for g in got])[:count] for i in range(3))

    def push(s, p, margin):
        q, n, _, d = s.bvh.find_nearest(Vector(p))
        n = np.array(n); q = np.array(q); h = (p - q) @ n
        return p + n * (margin - h) if h < margin and d < .05 else p


def az(p):
    return np.arctan2(p[:, 0], -(p[:, 1] + .05))


HX, HZ = (0, .35, .62, .85, .98, 1.10, 1.24, 1.42, 1.78, 2.05, 2.5, 3.2), (1.7030, 1.7050, 1.7020, 1.6860, 1.6600, 1.6420, 1.6230, 1.6400, 1.6400, 1.5900, 1.5560, 1.5480)


def wavy(p, f, k):
    return np.sin(p[:, 0] * f + k) * np.sin(p[:, 1] * f * 1.13 + 2 * k) + np.sin(p[:, 2] * f * .91 + 3 * k)


def d_scalp(p, n, lip):
    line = lerp_table(az(p), HX, HZ) + .0022 * wavy(p, 420, 1.) + .0012 * wavy(p, 1300, 2.)
    ear = (np.abs(p[:, 0]) > .0735) & (p[:, 2] < 1.645) & (p[:, 2] > 1.575) & (p[:, 1] > -.062) & (p[:, 1] < -.005)
    return smooth(-.002, .011, p[:, 2] - line) * ~ear


CX, CZ = (0, .018, .030, .040, .052, .062, .070, .080), (1.5815, 1.5800, 1.5700, 1.5660, 1.5790, 1.5960, 1.6120, 1.6300)


def d_beard(p, n, lip):
    ax = np.abs(p[:, 0])
    line = np.interp(ax, CX, CZ) + .0030 * wavy(p, 380, 4.) + .0016 * wavy(p, 1100, 5.)
    up = 1 - smooth(-.012, .003, p[:, 2] - line)
    low = smooth(1.492, 1.512, p[:, 2]) * smooth(.030, -.004, p[:, 1] + .035)
    ear = (ax > .070) & (p[:, 1] > -.060)
    bare = np.exp(-(((ax - .0215) / .0075) ** 2 + ((p[:, 2] - 1.5405) / .0055) ** 2)) * .85          # thin patch beside the lower lip
    phil = np.exp(-((ax / .0030) ** 2)) * (p[:, 2] > 1.569) * .6
    patch = np.clip(.85 + .30 * wavy(p, 150, 7.), .35, 1)
    return up * low * ~ear * (lip < .04) * (1 - bare) * (1 - phil) * patch * (p[:, 1] < -.02)


def d_brow(p, n, lip):
    ax = np.abs(p[:, 0]); mid = np.interp(ax, (.008, .018, .030, .042, .054), BROW)
    th = np.interp(ax, (.006, .012, .024, .040, .055), (.0030, .0046, .0043, .0032, .0010))
    e = np.exp(-(((p[:, 2] - mid) / th) ** 2) * 1.3) * smooth(.005, .011, ax) * (1 - smooth(.048, .057, ax))
    return e * (p[:, 1] < -.10)


BROW = (1.6440, 1.6480, 1.6505, 1.6485, 1.6420)


def grow(H, root, nrm, start, length, steps, gravity, stiff, wander, margin):
    """Guide hairs: leave the skin along `start`, bend under their weight, slide over the head."""
    n = len(root); out = np.zeros((n, steps, 3)); out[:, 0] = root
    d = start / np.linalg.norm(start, axis=1)[:, None]; p = root.copy(); st = length / (steps - 1)
    drift = rng.normal(0, 1, (n, 3))
    for k in range(1, steps):
        drift = drift * .75 + rng.normal(0, .66, (n, 3))
        d = d * stiff + gravity * (k / steps) ** .6 + wander * drift; d /= np.linalg.norm(d, axis=1)[:, None]
        p = p + d * st[:, None]
        lift = margin * min(1, k / 3)
        p = np.array([H.push(q, lift[i]) for i, q in enumerate(p)])
        d = d * .5 + .5 * (p - out[:, k - 1]) / np.maximum(np.linalg.norm(p - out[:, k - 1], axis=1), 1e-9)[:, None]
        out[:, k] = p
    return out


def children(guides, groot, root, npt, clump, sub, frizz, curl, len_lo, len_hi, fly=.05):
    """Each hair follows the guide nearest to its root, gathered into locks and smaller strands inside the lock."""
    own = np.concatenate([((c[:, None] - groot[None]) ** 2).sum(-1).argmin(1) for c in np.array_split(root, max(1, len(root) // 4000))])
    N = len(root); ofs = root - groot[own]
    sid = own * 9 + rng.integers(0, 9, N); u, inv = np.unique(sid, return_inverse=True)
    cen = np.zeros((len(u), 3)); np.add.at(cen, inv, ofs); cen /= np.bincount(inv)[:, None]; so = cen[inv]
    L = rng.uniform(len_lo, len_hi, N) * (1 - .35 * rng.random(N) ** 3); L *= np.interp(rng.random(len(u))[inv], (0, 1), (.80, 1.0))
    t = np.linspace(0, 1, npt); steps = guides.shape[1]
    f = np.clip(L[:, None] * t[None] * (steps - 1), 0, steps - 1.001); i = f.astype(int); w = (f - i)[..., None]
    G = guides[own]; g = np.take_along_axis(G, i[..., None], 1) * (1 - w) + np.take_along_axis(G, i[..., None] + 1, 1) * w
    s = (f / (steps - 1))[..., None]; e = 1 - (1 - s) ** 2.2
    loose = (rng.random(N) < fly)[:, None, None]
    c1, c2 = np.where(loose, clump * .3, clump), np.where(loose, .2, sub)
    r = g + so[:, None] * (1 - c1 * e) + (ofs - so)[:, None] * (1 - c2 * e)
    ph = rng.random((len(u), 3))[inv][:, None] * 6.28; fq = rng.uniform(.75, 1.3, (len(u), 1, 1))[inv]
    k = s * fq
    wob = np.concatenate([np.sin(k * curl[1] + ph[..., :1]), np.sin(k * curl[1] * .9 + ph[..., 1:2]), np.sin(k * curl[1] * 1.1 + ph[..., 2:3])], -1)
    r = r + wob * curl[0] * e
    p2 = rng.random((N, 1, 3)) * 6.28; q2 = rng.uniform(5, 15, (N, 1, 3))
    r = r + np.sin(s * q2 + p2) * frizz * e * np.where(loose, 3.2, rng.uniform(.2, 1.4, (N, 1, 1)))
    r[:, 0] = root
    return r, own


def make_curves(name, pts, uv, radius, h, mat, tip=.15, tint=None, uvname='headuv'):
    N, K, _ = pts.shape
    c = bpy.data.hair_curves.new(name); c.add_curves([K] * N)
    c.attributes['position'].data.foreach_set('vector', pts.astype(np.float32).ravel())
    t = np.linspace(0, 1, K); prof = (1 - (1 - tip) * t ** 1.6) * np.minimum(1, .7 + 3 * t)
    ra = c.attributes.get('radius') or c.attributes.new('radius', 'FLOAT', 'POINT')
    ra.data.foreach_set('value', (radius[:, None] * prof).astype(np.float32).ravel())
    a = c.attributes.new('surface_uv_coordinate', 'FLOAT2', 'CURVE'); a.data.foreach_set('vector', uv.astype(np.float32).ravel())
    a = c.attributes.new('tint', 'FLOAT', 'CURVE'); a.data.foreach_set('value', (rng.random(N) if tint is None else tint).astype(np.float32))
    c.surface = h; c.surface_uv_map = uvname; c.materials.append(mat)
    o = link(name, c)
    ng = bpy.data.node_groups.get('StickToSkin')
    if not ng:
        ng = bpy.data.node_groups.new('StickToSkin', 'GeometryNodeTree')
        ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
        n, L = ng.nodes.new, ng.links.new; i, d, u = n('NodeGroupInput'), n('GeometryNodeDeformCurvesOnSurface'), n('NodeGroupOutput')
        # long hair lags behind the head (Sway, animated per shot) and stirs in the wind; short hair barely moves
        sp = n('GeometryNodeSplineParameter'); a = n('ShaderNodeMath'); a.operation = 'DIVIDE'; a.inputs[1].default_value = .20; b = n('ShaderNodeMath'); b.operation = 'POWER'; b.inputs[1].default_value = 1.6; L(sp.outputs['Length'], a.inputs[0]); L(a.outputs[0], b.inputs[0])
        sw = n('ShaderNodeCombineXYZ'); sw.name = 'Sway'; P = n('GeometryNodeInputPosition'); T = n('GeometryNodeInputSceneTime'); wd = n('ShaderNodeVectorMath'); wd.name = 'WindDrift'; wd.operation = 'SCALE'; wd.inputs[0].default_value = (1.3, .5, .35); L(T.outputs['Seconds'], wd.inputs['Scale'])
        ad = n('ShaderNodeVectorMath'); ad.operation = 'ADD'; L(P.outputs[0], ad.inputs[0]); L(wd.outputs[0], ad.inputs[1]); no = n('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 4.2; no.inputs['Detail'].default_value = 1.5; L(ad.outputs[0], no.inputs['Vector'])
        c = n('ShaderNodeVectorMath'); c.operation = 'SUBTRACT'; c.inputs[1].default_value = (.5, .5, .5); L(no.outputs['Color'], c.inputs[0]); w = n('ShaderNodeVectorMath'); w.name = 'Wind'; w.operation = 'MULTIPLY'; w.inputs[1].default_value = (.10, .08, .05); L(c.outputs[0], w.inputs[0])
        t = n('ShaderNodeVectorMath'); t.operation = 'ADD'; L(sw.outputs[0], t.inputs[0]); L(w.outputs[0], t.inputs[1]); m = n('ShaderNodeVectorMath'); m.operation = 'SCALE'; L(t.outputs[0], m.inputs[0]); L(b.outputs[0], m.inputs['Scale'])
        s_ = n('GeometryNodeSetPosition'); L(i.outputs[0], d.inputs[0]); L(d.outputs[0], s_.inputs['Geometry']); L(m.outputs[0], s_.inputs['Offset']); L(s_.outputs[0], u.inputs[0])
    o.modifiers.new('stick', 'NODES').node_group = ng
    return o


def hair_material(name, melanin, red, rough, grey=.06):
    m, N = material(name)
    t = N.attr('tint').outputs['Fac']; inter = N.n('ShaderNodeHairInfo').outputs['Intercept']
    mel = N.math('SUBTRACT', N.math('ADD', melanin, N.math('MULTIPLY', N.math('SUBTRACT', t, .5), .22)), N.math('MULTIPLY', inter, .16))
    mel = N.math('MULTIPLY', mel, N.math('SUBTRACT', 1., N.math('MULTIPLY', N.math('GREATER_THAN', t, 1 - grey), .80)))
    b = N.n('ShaderNodeBsdfHairPrincipled', dict(parametrization='MELANIN'), Melanin=mel, Melanin_Redness=red, Roughness=rough, Radial_Roughness=.38, Coat=.05, IOR=1.55)
    dust = N.n('ShaderNodeBsdfDiffuse', Color=(.16, .115, .075, 1))
    P = N.n('ShaderNodeNewGeometry').outputs['Position']
    s = N.n('ShaderNodeMixShader', i0=N.math('MULTIPLY', N.ramp(N.n('ShaderNodeTexNoise', Vector=P, Scale=60, Detail=3).outputs[0], .45, .72), .20), i1=b, i2=dust)
    N.n('ShaderNodeOutputMaterial', Surface=s)
    return m


def rim(H, cx, cy, cz):
    """Finds the edge of the eyelids by looking outwards from the middle of the eye."""
    up, lo = [], []
    c = Vector((cx, cy, cz)); side = 1 if cx > 0 else -1
    for a in np.linspace(-1.02, 1.02, 90):
        d0 = lambda e: Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        hit = [H.bvh.ray_cast(c + d0(e) * EYE_R * .97, d0(e), .010)[0] is not None for e in np.linspace(-.9, .9, 181)]
        op = [i for i in range(181) if not hit[i]]
        if not op:
            continue
        mid = min(op, key=lambda i: abs(i - 92)); i = mid
        while i < 180 and not hit[i]: i += 1
        j = mid
        while j > 0 and not hit[j]: j -= 1
        for k, L in ((i, up), (j, lo)):
            e = np.linspace(-.9, .9, 181)[k]; q = H.bvh.ray_cast(c + d0(e) * EYE_R * .97, d0(e), .010)
            if q[0] is not None:
                L.append((a, e, np.array(q[0]), q[2]))
    return up, lo


def build(maps, skins, scale=1.):
    h, rig = bpy.data.objects['Caveman'], bpy.data.objects['Caveman.rig']
    rig.data.pose_position = 'REST'; me = h.data
    if 'Icosphere' in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects['Icosphere'])       # bone-shape helper left by the motion importer
    import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import anatomy; anatomy.sculpt(h)
    H = Head(h)
    # which part of the skin uses the painted head maps
    uv = H.uv; vi = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', vi)
    hm = smooth(1.462, 1.480, H.v[:, 2]) * (np.abs(H.v[:, 0]) < .115)
    inside = np.ones(len(H.v), bool); bad = ((uv < 0) | (uv > 1)).any(1); inside[vi[bad]] = False
    a = me.attributes.get('headmask') or me.attributes.new('headmask', 'FLOAT', 'POINT'); a.data.foreach_set('value', (hm * inside).astype(np.float32))
    me.materials.clear(); me.materials.append(skin(maps, skins)); h.add_rest_position_attribute = True
    s = h.modifiers.new('fine', 'SUBSURF'); s.levels = 1; s.render_levels = 3; s.uv_smooth = 'PRESERVE_BOUNDARIES'
    # eyes
    ball, cornea = eye_meshes(); me_, mw = eye_materials(); ball.materials.append(me_); cornea.materials.append(mw)
    lashes = []
    for tag, cx in (('L', .029), ('R', -.029)):
        c = (cx, -.1293, 1.6290)
        for nm, d in (('Eye', ball), ('Cornea', cornea)):
            o = link(f'{nm}.{tag}', d); to_head(o, rig, Matrix.Translation(c)); o.visible_shadow = nm == 'Eye'
        up, lo = rim(H, *c); print('RIM', tag, len(up), len(lo), [round(math.degrees(x[1]), 1) for x in up[::12]], [round(math.degrees(x[1]), 1) for x in lo[::12]])
        # tear line: a thin bead of water where the lower lid meets the eye
        cu = bpy.data.curves.new('Tear.' + tag, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .00030; cu.bevel_resolution = 3
        sp = cu.splines.new('POLY'); L = lo[4:-4]; sp.points.add(len(L) - 1); cc = np.array(c)
        es = np.convolve(np.pad([x[1] for x in L], 4, 'edge'), np.ones(9) / 9, 'valid')
        for i, (x, e) in enumerate(zip(L, es)):
            q = cc + (EYE_R + .00012) * np.array([math.sin(x[0]) * math.cos(e + .012), -math.cos(x[0]) * math.cos(e + .012), math.sin(e + .012)])
            sp.points[i].co = (*q, 1); sp.points[i].radius = min(1, i / 8, (len(L) - 1 - i) / 8) * .9 + .1
        cu.materials.append(mw); o = link('Tear.' + tag, cu); to_head(o, rig, Matrix.Identity(4)); o.visible_shadow = False
        for L, n, ln, lift in ((up, 170, .0092, .42), (lo, 70, .0052, -.35)):
            L = L[3:-3]; sgn = 1 if cx > 0 else -1
            for _ in range(n):
                f = rng.random() * (len(L) - 1.01); i = int(f); q = L[i][2] * (1 - f + i) + L[i + 1][2] * (f - i); a_ = L[i][0]
                out = np.array([math.sin(a_ * 1.25), -math.cos(a_ * 1.25), 0]); q = q + out * (.0016 if lift > 0 else .0009)
                s_ = np.linspace(0, 1, 7)[:, None]; l = ln * rng.uniform(.6, 1.1) * (1 - .45 * abs(f / len(L) - .5 - .12 * sgn))
                bend = np.array([0, 0, lift]); path = q + l * (out * (s_ - .22 * s_ ** 2) + bend * (s_ ** 1.9) - np.array([0, 0, .22 * np.sign(lift)]) * s_ * (1 - s_)) + rng.normal(0, .00016, 3) * s_
                _, _, t, _ = H.bvh.find_nearest(Vector(q)); b = H.v[H.tri[t]]
                w = np.linalg.lstsq(np.c_[b, np.ones(3)].T, np.r_[q, 1], rcond=None)[0]; w = np.clip(w, 0, 1); w /= w.sum()
                lashes.append((path, (H.uv[H.lt[t]] * w[:, None]).sum(0)))
    dark = hair_material('HairDark', .93, .35, .30, .05); beard = hair_material('HairBeard', .92, .42, .34, .025); down = hair_material('HairDown', .30, .4, .45, 0)
    make_curves('Lashes', np.array([l[0] for l in lashes]), np.array([l[1] for l in lashes]), np.full(len(lashes), .000040), h, dark)
    cnt = lambda n: int(n * scale)
    # head hair: long, unwashed, pushed back from the face, a few locks falling forward
    gr, gn, _ = H.scatter(d_scalp, 1500); th = az(gr); sx = np.sign(gr[:, 0] + .006)
    front = 1 - smooth(.5, 1.5, np.abs(th))
    comb = np.c_[sx * (.55 + .35 * front), .95 * front + .25, .25 * front - .35]
    start = gn * .75 + comb * .8 + rng.normal(0, .20, gr.shape)
    ln = rng.uniform(.13, .24, len(gr)) * np.interp(np.abs(th), (0, .9, 1.3, 3.1), (1., .95, .85, 1.0))
    G = grow(H, gr, gn, start, ln, 22, np.array([0, .06, -.62]), .80, .13, rng.uniform(.003, .017, len(gr)))
    r, n, u = H.scatter(d_scalp, cnt(62000)); K, own = children(G, gr, r, 18, .80, .93, .0016, (.0034, 15.), .62, 1.0, .05)
    make_curves('Hair', K, u, rng.uniform(.000032, .000050, len(r)), h, dark)
    # baby hairs that soften the hairline
    f = lambda p, n, l: d_scalp(p + [0, 0, .006], n, l) * (1 - d_scalp(p, n, l)) * (np.abs(az(p)) < 1.3)
    r, n, u = H.scatter(f, cnt(2600)); st = n * .5 + np.c_[np.sign(r[:, 0]) * .5, np.full(len(r), .5), np.full(len(r), .35)] + rng.normal(0, .3, r.shape)
    make_curves('BabyHair', grow_free(r, st, rng.uniform(.008, .035, len(r)), 9, .5, .16), u, rng.uniform(.000016, .000026, len(r)), h, dark)
    # beard and moustache
    gr, gn, _ = H.scatter(d_beard, 900); ax = np.abs(gr[:, 0]); mous = (gr[:, 2] > 1.5665) & (ax < .034)
    start = gn * np.where(mous, .34, .62)[:, None] + np.c_[np.sign(gr[:, 0]) * np.where(mous, .80, .22), np.where(mous, 0., -.10), np.where(mous, -.70, -.75)] + rng.normal(0, .20, gr.shape) * np.where(mous, .6, 1.)[:, None]
    front = smooth(.062, .036, ax) * ~mous; start[:, 0] *= 1 - .55 * front; start[:, 2] -= front * (.45 + .9 * np.abs(start[:, 0]))                  # on the chin it falls; nothing sticks out sideways
    side = smooth(.045, .070, ax); ln = np.where(mous, rng.uniform(.011, .018, len(gr)) * (1 - .35 * smooth(.020, .034, ax)), rng.uniform(.036, .078, len(gr)) * (1 - .45 * side))
    G = grow(H, gr, gn, start, ln, 14, np.array([0, .02, -.34]), .85, .16, np.where(mous, .0024, .004))
    r, n, u = H.scatter(d_beard, cnt(30000)); K, own = children(G, gr, r, 12, .62, .82, .0013, (.0017, 11.), .5, 1.0, .10)
    make_curves('Beard', K, u, rng.uniform(.000036, .000062, len(r)), h, beard)
    # brows
    r, n, u = H.scatter(d_brow, cnt(1500)); ax = np.abs(r[:, 0]); o = smooth(.010, .032, ax)
    st = n * .42 + np.c_[np.sign(r[:, 0]) * (.35 + .8 * o), np.zeros(len(r)), .75 * (1 - o) - .22 * o] + rng.normal(0, .19, r.shape)
    make_curves('Brows', grow_free(r, st, rng.uniform(.007, .0135, len(r)), 7, .55, .06), u, rng.uniform(.000032, .000050, len(r)), h, beard)
    # down on the cheeks and short stubble between beard and skin
    r, n, u = H.scatter(lambda p, n, l: (p[:, 1] < -.03) * (l < .02) * (p[:, 2] < 1.70) * .8, cnt(9000)); st = n * .5 + [0, 0, -.6] + rng.normal(0, .2, r.shape)
    make_curves('Down', grow_free(r, st, rng.uniform(.0012, .0032, len(r)), 4, .2, .05), u, rng.uniform(.000009, .000014, len(r)), h, down)
    f = lambda p, n, l: np.clip(d_beard(p - [0, 0, .010], n, l) + d_beard(p, n, l), 0, 1) * (l < .04) * (p[:, 1] < -.03)
    r, n, u = H.scatter(f, cnt(11000)); st = n * .55 + [0, 0, -.55] + rng.normal(0, .22, r.shape)
    make_curves('Stubble', grow_free(r, st, rng.uniform(.0014, .0050, len(r)), 4, .3, .05), u, rng.uniform(.000028, .000044, len(r)), h, beard)
    # body hair: legs, forearms, chest and belly
    def fuzz(p, n, l):
        ax, z = np.abs(p[:, 0]), p[:, 2]; leg = smooth(.92, .80, z) * smooth(.085, .13, z) * (ax < .33); arm = (ax > .27) * (z > .95) * smooth(.52, .47, ax) * .9
        chest = np.exp(-((ax / .085) ** 2 + ((z - 1.32) / .085) ** 2)) * (p[:, 1] < -.03) + .7 * np.exp(-((ax / .035) ** 2)) * (p[:, 1] < -.03) * (z > .9) * (z < 1.3); return np.clip(leg * .85 + arm + chest, 0, 1) * (z < 1.46)
    ub = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers['UVMap'].data.foreach_get('uv', ub)
    r, n, u = H.scatter(fuzz, cnt(95000), .05, .7, ub.reshape(-1, 2)); arm = (np.abs(r[:, 0]) > .26) & (r[:, 2] > .93); dn = np.where(arm[:, None], np.c_[np.sign(r[:, 0]) * .55, np.full(len(r), -.15), np.full(len(r), -.7)], np.array([[0, 0, -.85]]))
    st = n * .48 + dn + rng.normal(0, .30, r.shape); make_curves('BodyHair', grow_free(r, st, rng.uniform(.009, .029, len(r)) * np.where(r[:, 2] > 1.2, 1.25, 1), 6, .3, .13), u, rng.uniform(.000040, .000075, len(r)), h, dark, uvname='UVMap')
    print('HAIR', {o.name: len(o.data.curves) for o in bpy.data.objects if o.type == 'CURVES'})


def grow_free(root, start, length, steps, gravity, wander):
    n = len(root); out = np.zeros((n, steps, 3)); out[:, 0] = root; d = start / np.linalg.norm(start, axis=1)[:, None]; p = root.copy(); st = length / (steps - 1)
    b = rng.normal(0, 1, (n, 3))
    for k in range(1, steps):
        p = p + d * st[:, None]; out[:, k] = p
        d = d + np.array([0, 0, -gravity / steps]) + b * wander; d /= np.linalg.norm(d, axis=1)[:, None]
    return out


if __name__ == '__main__':
    out, maps, skins = sys.argv[sys.argv.index('--') + 1:][:3]
    build(maps, skins)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=False); print('SAVED', out)
