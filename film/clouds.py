"""Clouds as real volumes: towers built from swelling on swelling on swelling, a sea of cloud, and the cone of vapour round a jet near the speed of sound.
blender -b -P clouds.py -- outdir"""
import sys, os, math, time
import numpy as np


def noise(shape, beta, seed, lo=1.):
    """Fractal noise from its spectrum, mean 0, spread 1."""
    r = np.random.default_rng(seed); f = np.sqrt(sum(np.square(np.meshgrid(*[np.fft.fftfreq(n) * n if i < len(shape) - 1 else np.fft.rfftfreq(n) * n for i, n in enumerate(shape)], indexing='ij', sparse=True)[i] * (max(shape) / shape[i])) for i in range(len(shape)))); a = np.where(f >= lo, np.maximum(f, 1e-6) ** (-beta / 2), 0); n = np.fft.irfftn(np.fft.rfftn(r.normal(size=shape)) * a, s=shape, axes=range(len(shape))); return (n / n.std()).astype(np.float32)


def balls(shape, S, reach=9.):
    """Signed distance to a heap of balls (x, y, z, r), found only near them."""
    d = np.full(shape, reach, np.float32)
    for x, y, z, r in S:
        lo = [max(0, int(c - r - reach)) for c in (x, y, z)]; hi = [min(n, int(c + r + reach) + 1) for n, c in zip(shape, (x, y, z))]
        if any(a >= b for a, b in zip(lo, hi)): continue
        g = np.ogrid[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]]; q = np.sqrt((g[0] - x) ** 2 + (g[1] - y) ** 2 + (g[2] - z) ** 2) - r; s = d[lo[0]:hi[0], lo[1]:hi[1], lo[2]:hi[2]]; np.minimum(s, q, out=s)
    return d


def tower(seed, shape=(210, 210, 190), n=6, tall=1.):
    """A cumulus: flat foot, heaped top."""
    r = np.random.default_rng(seed); X, Y, Z = shape; S1 = []; base = 24
    for k in range(n): a = r.random() * 6.283; q = r.random() ** .6 * .24 * X; rad = r.uniform(.105, .175) * X * (1 - .45 * q / (.24 * X)); S1.append((X / 2 + q * math.cos(a), Y / 2 + q * math.sin(a), base + rad * .55 + (1 - q / (.24 * X)) * r.uniform(.15, .55) * Z * .62 * tall, rad))
    S1 += [(X / 2 + .30 * X * math.cos(a) * r.uniform(.5, 1), Y / 2 + .30 * X * math.sin(a) * r.uniform(.5, 1), base + 7, r.uniform(.07, .12) * X) for a in r.random(9) * 6.283]
    def grow(S, m, f, up):
        o = []
        for x, y, z, q in S:
            for _ in range(m): d = r.normal(size=3); d[2] = abs(d[2]) * up + d[2] * (1 - up); d /= np.linalg.norm(d); k = q * r.uniform(*f); o.append((x + d[0] * q * .92, y + d[1] * q * .92, z + d[2] * q * .92, k))
        return o
    S2 = grow(S1, 16, (.30, .50), .7); S3 = grow(S2, 12, (.28, .50), .4); d = balls(shape, S1 + S2 + [s for s in S3 if s[3] > 1.6]); n1 = noise(shape, 4.2, seed + 1, 3); n2 = noise(shape, 3.4, seed + 2, 14); d = d + 1.5 * n1 + 1.1 * n2; z = np.arange(Z)[None, None]; foot = np.clip((z - base + 5 * n1[:, :, base][:, :, None] * .5 + 2) / 7., 0, 1); den = np.clip(-d / 4.2, 0, 1) ** .9 * foot * (1 + .18 * n1); return np.clip(den, 0, 1.4)


def sea(seed=5, shape=(420, 420, 44)):
    """Cloud tops from horizon to horizon: heaps of every size, with gaps and lanes."""
    r = np.random.default_rng(seed); X, Y, Z = shape; h = np.full((X, Y), -9., np.float32); big = noise((X, Y), 3.4, seed, 2)
    for rad, cnt in ((30, 60), (17, 260), (9, 1100), (5, 3600), (3, 9000)):
        for x, y in r.random((cnt, 2)) * (X, Y):
            i, j = int(x), int(y); R = rad * r.uniform(.7, 1.25); lift = (9 + 5.5 * big[i % X, j % Y]) - R * .35; w = int(R) + 1; a, b = np.arange(i - w, i + w + 1), np.arange(j - w, j + w + 1); q = 1 - ((a[:, None] - x) ** 2 + (b[None] - y) ** 2) / R ** 2; v = np.where(q > 0, lift + R * .85 * np.sqrt(np.maximum(q, 0)), -9.); ix = np.ix_(a % X, b % Y); h[ix] = np.maximum(h[ix], v)
    n = noise(shape, 3.4, seed + 3, 10); z = np.arange(Z)[None, None]; d = np.clip((h[:, :, None] + 1.3 * n - z) / 4., 0, 1) * np.clip((z + 1) / 5., 0, 1); return np.clip(d * (1 + .2 * n), 0, 1.4)


def cone(seed=2, shape=(200, 200, 120)):
    """A skirt of mist standing on the aircraft, opening backwards. Axis along +Z (towards the tail)."""
    X, Y, Z = shape; g = np.ogrid[:X, :Y, :Z]; x, y, z = (g[0] - X / 2) / (X / 2), (g[1] - Y / 2) / (Y / 2), g[2] / Z; q = np.sqrt(x * x + y * y); n = noise(shape, 3.6, seed, 3); a = np.arctan2(y, x); streak = noise((720,), 2.2, seed + 1, 3)[((a + math.pi) / (2 * math.pi) * 719).astype(int)]
    R = .10 + .78 * np.clip((z - .10) / .72, 0, 1) ** .72; t = .030 + .16 * z ** 1.6; d = np.exp(-((q - R + .015 * n) / t) ** 2) * np.clip((z - .06) / .10, 0, 1) * np.clip((.97 - z - .05 * n) / .22, 0, 1); d += .30 * np.clip((R - q) / .2, 0, 1) * np.clip((z - .35) / .4, 0, 1) * np.clip((.97 - z - .05 * n) / .25, 0, 1); return np.clip(d * (1 + .28 * n + .22 * streak), 0, 1.4).astype(np.float32)


def save(den, path, unit):
    """unit: size of one cell; the foot of the cloud sits at the origin."""
    import openvdb as vdb
    den = np.where(den < .012, 0, den).astype(np.float32); g = vdb.FloatGrid(); g.copyFromArray(den, tolerance=0.); g.name = 'density'; g.gridClass = vdb.GridClass.FOG_VOLUME; g.saveFloatAsHalf = True; g.transform = vdb.createLinearTransform(voxelSize=unit); vdb.write(path, grids=[g]); print('CLOUD', os.path.basename(path), den.shape, round(float((den > 0).mean()), 3), round(os.path.getsize(path) / 1e6, 1), 'MB', flush=True)


def finer(den, eat, seed, a=11., b=4.):
    """Twice the resolution, with small billows eaten into the edges here once, instead of on every ray of every frame."""
    for ax in range(3): n = den.shape[ax]; o = np.empty(den.shape[:ax] + (2 * n,) + den.shape[ax + 1:], np.float32); ix = lambda s: (slice(None),) * ax + (s,); o[ix(slice(0, None, 2))] = den; nx = np.concatenate([den[ix(slice(1, None))], den[ix(slice(-1, None))]], ax); o[ix(slice(1, None, 2))] = (den + nx) * .5; den = o
    k = (240, 240, 240); m = np.clip(.5 - .33 * noise(k, 2.6, seed + 7, 240 / (2 * a)), 0, 1) * .6 + np.clip(.5 - .33 * noise(k, 2.4, seed + 8, 240 / (2 * b)), 0, 1) * .4; m = np.tile(m, [-(-n // 240) for n in den.shape])[tuple(slice(0, n) for n in den.shape)]; return np.maximum(den - m * eat * np.clip(1 - .75 * (den - .55) / .45, .25, 1), 0) * 1.3


KINDS = {'tower0': (lambda: finer(tower(11), .55, 11), .005), 'tower1': (lambda: finer(tower(23, n=5, tall=1.25), .55, 23), .005), 'tower2': (lambda: finer(tower(37, (250, 170, 130), 7, .6), .58, 37), .005), 'sea': (lambda: finer(sea(), .5, 5), .005), 'cone': (lambda: finer(cone(), .32, 2, 16., 5.), .005)}


# ---------------------------------------------------------------- in a shot
def m_cloud(name='Cloud', dense=.1, col=(.985, .987, .99), fill=(.55, .66, .86, .10), aniso=.45):
    """dense: per metre. fill: colour and strength of the light that has bounced inside more often than we follow."""
    import bpy
    from caveman_look import Nodes
    m = bpy.data.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); N = Nodes(m.node_tree); d = N.math('MULTIPLY', N.attr('density').outputs['Fac'], dense); p = N.n('ShaderNodeVolumePrincipled', Color=(*col, 1), Density=d, Anisotropy=aniso); N.set(p, 'Emission Color', (*fill[:3], 1)); N.set(p, 'Emission Strength', N.math('MULTIPLY', d, fill[3])); N.n('ShaderNodeOutputMaterial', Volume=p); return m


def put(folder, kind, at, size, mat, turn=0., tilt=(0., 0.), step=0., centre=None):
    """size: metres per unit (one unit is a hundred cells)."""
    import bpy
    from mathutils import Vector, Euler
    from caveman_look import link
    v = bpy.data.volumes.get('V' + kind + mat.name)
    if not v: v = bpy.data.volumes.new('V' + kind + mat.name); v.filepath = os.path.join(folder, kind + '.vdb'); assert os.path.exists(v.filepath), v.filepath; v.materials.append(mat); v.render.space = 'WORLD'; v.render.step_size = step
    shape = dict(tower0=(2.1, 2.1), tower1=(2.1, 2.1), tower2=(2.5, 1.7), sea=(4.2, 4.2), cone=(2., 2.))[kind]; o = link('Cloud', v); s = size if hasattr(size, '__len__') else (size,) * 3; o.scale = s; o.rotation_euler = (*tilt, turn); q = Euler((*tilt, turn)).to_matrix(); o.location = Vector(at) - q @ Vector((shape[0] / 2 * s[0], shape[1] / 2 * s[1], 0)); return o


def sky(az, el, up=(.035, .115, .36), low=(.42, .60, .86), glow=(1.5, 1.15, .82), strength=1., sun=5.5, col=(1, .90, .76), soft=.6, wide=3., disc=(420., 7.), band=.75):
    """Clear air above the weather."""
    import bpy
    from caveman_look import Nodes, link
    from savanna import direction
    sc = bpy.context.scene; w = bpy.data.worlds.new('High'); sc.world = w; w.use_nodes = True; N = Nodes(w.node_tree); V = N.n('ShaderNodeTexCoord').outputs['Generated']; z = N.n('ShaderNodeSeparateXYZ', Vector=V).outputs[2]; s = direction(az, el); d = N.math('MULTIPLY', N.math('ADD', N.n('ShaderNodeVectorMath', dict(operation='DOT_PRODUCT'), i0=V, i1=tuple(s)).outputs['Value'], 1.), .5); near = N.math('POWER', d, wide); c = N.mix(N.math('POWER', N.ramp(z, -.04, .75), .55), low, up); c = N.mix(N.math('MULTIPLY', near, N.ramp(z, band, -.05, .25 if band > .6 else 0., .85)), c, glow); hot = N.math('POWER', d, disc[0]); c = N.n('ShaderNodeVectorMath', dict(operation='ADD'), i0=c, i1=N.n('ShaderNodeVectorMath', dict(operation='SCALE'), i0=(1., .86, .66), Scale=N.math('MULTIPLY', hot, disc[1])).outputs[0]).outputs[0]
    N.n('ShaderNodeOutputWorld', Surface=N.n('ShaderNodeBackground', Color=c, Strength=strength)); l = bpy.data.lights.new('Sun', 'SUN'); l.energy = sun; l.color = col; l.angle = math.radians(soft); o = link('Sun', l); o.rotation_euler = s.to_track_quat('Z', 'Y').to_euler(); return s


if __name__ == '__main__':
    out = sys.argv[sys.argv.index('--') + 1]; os.makedirs(out, exist_ok=True)
    for k, (f, u) in KINDS.items():
        if not os.path.exists(f'{out}/{k}.vdb'): t = time.time(); d = f(); save(d, f'{out}/{k}.vdb', u); print('   ', round(time.time() - t, 1), 's', flush=True)
