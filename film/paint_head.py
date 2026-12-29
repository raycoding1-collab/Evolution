"""Paints the hunter's head: creases, bags, scar, sun damage, dirt. Input: position map. Output: colour, height and wear maps."""
import sys, numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
pos_file, skins, out = sys.argv[1:4]
CLEAN = 'clean' in sys.argv; step = int(sys.argv[4]) if len(sys.argv) > 4 and not CLEAN else 1               # 2 = half-size maps for quick looks
rng = np.random.default_rng(7)
d = np.load(pos_file)
P0 = d['pos'][::step, ::step]; lip0 = d['lip'][::step, ::step]; off = d['off']; s = float(d['s']); R = P0.shape[0]
M = (P0[..., 2] > 1.44) & (np.abs(P0[..., 0]) < .105)
P = P0[M].astype(np.float32); lip = lip0[M]
x, y, z = P.T
th = np.arctan2(x, -(y + .05)); a = .09 * th                     # distance around the face, metres
front = np.clip((-.045 - y) / .03, 0, 1)
T = rng.random(1 << 16).astype(np.float32)


def noise(p, f, seed=0):
    q = p * np.float32(f); i = np.floor(q).astype(np.int64); t = (q - i).astype(np.float32); t = t * t * (3 - 2 * t)
    r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = ((i[:, 0] + dx) * 73856093 ^ (i[:, 1] + dy) * 19349663 ^ (i[:, 2] + dz) * 83492791 ^ seed * 7919) & 0xffff
                r = r + T[h] * (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2])
    return r * 2 - 1


pool = ThreadPoolExecutor(4); CH = np.array_split(np.arange(len(P)), 4)


def fbm(f, n=3, seed=0, p=P):
    one = lambda c: sum(noise(p[c[0]:c[-1] + 1], f * 2.03 ** k, seed + k) * .5 ** k for k in range(n))
    return np.concatenate(list(pool.map(one, CH)))


wob_a, wob_z = fbm(160, 2, 1) * .0011, fbm(160, 2, 5) * .0011
break_ = np.clip(.62 + 1.15 * fbm(85, 2, 9), .0, 1.15)            # creases fade in and out along their length
H = np.zeros(len(P), np.float32)                                 # height, millimetres
C = np.zeros(len(P), np.float32)                                 # how deep in a crease (dirt and shadow collect there)


def crease(pts, depth, width, sides=(1, -1), jitter=.0008):
    global H, C
    for sd in sides:
        q = np.array(pts, float) + rng.normal(0, jitter, (len(pts), 2)); q[:, 0] *= sd
        # smooth the hand-placed points into a curve
        t = np.linspace(0, len(q) - 1, 4 * len(q)); q = np.c_[np.interp(t, range(len(q)), q[:, 0]), np.interp(t, range(len(q)), q[:, 1])]
        for _ in range(3):
            q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        lo, hi = q.min(0) - 7 * width, q.max(0) + 7 * width
        k = np.where((a > lo[0]) & (a < hi[0]) & (z > lo[1]) & (z < hi[1]) & (y < -.02))[0]
        if not len(k):
            continue
        u = np.c_[a[k] + wob_a[k], z[k] + wob_z[k]]
        best = np.full(len(k), 9., np.float32); par = np.zeros(len(k), np.float32)
        for j in range(len(q) - 1):
            e = q[j + 1] - q[j]; w = np.clip(((u - q[j]) @ e) / (e @ e + 1e-12), 0, 1)
            r = np.hypot(*(u - q[j] - w[:, None] * e).T)
            b = r < best; best[b] = r[b]; par[b] = ((j + w[b]) / (len(q) - 1))
        taper = np.clip(np.minimum(par, 1 - par) * 5, 0, 1) ** .7 * break_[k]
        g = best / width
        prof = -.62 * np.exp(-(g / 1.5) ** 2) - .26 * np.exp(-(g / .55) ** 2) + .30 * np.exp(-((g - 3.0) / 1.5) ** 2)      # broad fold, fine line at the bottom, soft shoulders
        H[k] += depth * taper * prof
        C[k] = np.maximum(C[k], taper * np.exp(-(g / .8) ** 2) * min(1, depth / .5))


B = .0  # both sides at once unless said otherwise
for zz, dep in ((1.6630, .50), (1.6705, .62), (1.6785, .58), (1.6865, .42), (1.6935, .25)):        # forehead
    n = np.linspace(-.050, .050, 9)
    crease([(v, zz + .0022 * np.cos(v * 60) - .10 * abs(v) ** 1.35 * 1.0) for v in n], dep * .95, .00115, sides=(1,), jitter=.0014)
crease([(.0062, 1.6385), (.0070, 1.647), (.0060, 1.6575)], .45, .0011)                              # between the brows
crease([(.0110, 1.6420), (.0125, 1.650), (.0118, 1.656)], .28, .0008)
crease([(-.012, 1.6325), (0, 1.6305), (.012, 1.6325)], .40, .0010, sides=(1,))                      # root of the nose
for e, dz, L, dep in ((.0010, .0115, .021, .34), (.0004, .0062, .024, .46), (0, .0008, .026, .55), (-.0008, -.0058, .025, .46), (-.002, -.0125, .023, .36), (-.003, -.0190, .019, .22)):
    crease([(.0495, 1.6278 + e), (.0495 + L * .45, 1.6278 + dz * .42 + e), (.0495 + L, 1.6278 + dz)], dep, .00080)   # crow's feet
crease([(.0165, 1.6190), (.024, 1.6135), (.033, 1.6120), (.042, 1.6150), (.049, 1.6205)], .46, .0011)       # bags
crease([(.0170, 1.6140), (.026, 1.6070), (.036, 1.6055), (.046, 1.6095)], .30, .0012)
for k in range(5):
    crease([(.019 + .006 * k, 1.6165 - .0004 * k), (.0225 + .0062 * k, 1.6120), (.027 + .0064 * k, 1.6085)], .15, .00055)
crease([(.0185, 1.5900), (.0265, 1.5800), (.0325, 1.5680), (.0350, 1.5560)], .85, .0015)                     # nose to mouth
crease([(.0310, 1.5540), (.0345, 1.5450), (.0350, 1.5360)], .50, .0012)
for k in range(4):
    crease([(.045 + .005 * k, 1.603 - .003 * k), (.0485 + .0055 * k, 1.588 - .003 * k), (.050 + .005 * k, 1.571)], .20, .0009, jitter=.0014)   # cheek
crease([(-.0125, 1.5355), (0, 1.5375), (.0125, 1.5355)], .45, .0014, sides=(1,))
for zz in (1.500, 1.487, 1.473):
    crease([(v, zz + .005 * np.cos(v * 30)) for v in np.linspace(-.05, .05, 7)], .5, .0014, sides=(1,), jitter=.0015)
crease([(.0525, 1.6030), (.0475, 1.5935), (.0445, 1.5835)], -.42, .00085, sides=(-1,), jitter=.0006)          # old scar, raised
scar = np.zeros(len(P), np.float32)
r = np.hypot(a + .0485 + (1.594 - z) * -.42, 0); scar = np.exp(-(r / .0012) ** 2) * ((z > 1.583) & (z < 1.604))

# leathery cross-hatching: two families of fine folds, strongest on cheeks, neck and temples
for ang, f, amt in ((.9, 720, .055), (-.8, 650, .050), (.1, 540, .035)):
    ph = (a * np.cos(ang) + z * np.sin(ang)) * f + 2.6 * fbm(120, 2, 30 + int(f))
    H -= amt * np.clip(np.cos(ph * np.pi) - .35, 0, 1) * np.clip(.6 + fbm(45, 2, 41), 0, 1.2) * (1 - lip)
H += .10 * fbm(330, 3, 50) + .22 * fbm(70, 2, 60) * front                     # lumps under the skin
lipz = np.clip(lip, 0, 1)
lp = P * np.array([1, .25, .22], np.float32)
v1, v2 = fbm(520, 3, 71, lp), fbm(1100, 2, 77, lp)
crack = np.clip(1 - np.abs(v1) / .16, 0, 1) ** 1.5 * np.clip(.5 + 1.4 * fbm(170, 2, 78), 0, 1) + .35 * np.clip(1 - np.abs(v2) / .2, 0, 1)
H -= lipz * (.17 * crack + .06 * np.clip(fbm(500, 2, 73), 0, 1))
H[np.abs(H) > 1.6] = np.sign(H[np.abs(H) > 1.6]) * 1.6

# colour: two aligned photo skins, blended to a sun-browned tone
ij = np.argwhere(M); U = off[0] + s * (ij[:, 1] + .5) / R; V = off[1] + s * (ij[:, 0] + .5) / R


def sample(path):
    im = np.asarray(Image.open(path).convert('RGB'), np.float32) / 255; n = im.shape[0]
    fx, fy = np.clip(U * n - .5, 0, n - 1.01), np.clip((1 - V) * n - .5, 0, n - 1.01)
    i, j = fx.astype(int), fy.astype(int); u, v = (fx - i)[:, None], (fy - j)[:, None]
    return (im[j, i] * (1 - u) + im[j, i + 1] * u) * (1 - v) + (im[j + 1, i] * (1 - u) + im[j + 1, i + 1] * u) * v


lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
A, K = lin(sample(skins + '/old_lightskinned_male_diffuse2.png')), lin(sample(skins + '/old_darkskinned_male_diffuse.png'))
col = np.exp(np.log(A + 1e-4) * .52 + np.log(K + 1e-4) * .48)
nose = np.exp(-(np.hypot(x, z - 1.588) / .016) ** 2) * front; cheek = np.exp(-(np.hypot(np.abs(a) - .043, z - 1.598) / .017) ** 2)
fore = np.exp(-((z - 1.678) / .016) ** 2) * front
burn = np.clip(.75 * nose + .55 * cheek + .30 * fore, 0, 1) * (.7 + .5 * fbm(90, 3, 80)) * (.35 if CLEAN else 1.)
col = col * np.array([1.02, 1.42, 1.80])                          # the photos lean red; pull them towards sun-browned
col *= 1 + burn[:, None] * np.array([.24, .00, -.06])
eye = np.exp(-(np.hypot((np.abs(a) - .031) / 1.35, z - 1.622) / .0125) ** 2)
col *= 1 - eye[:, None] * np.array([.26, .34, .28])
col *= (1 + .16 * fbm(38, 3, 90) + .10 * fbm(260, 2, 95))[:, None]
sp = noise(P, 520, 100) + .5 * noise(P, 900, 101)
spots = np.clip((sp - .78) * 5, 0, 1) * np.clip(.4 + burn + fore, 0, 1)
col *= 1 - spots[:, None] * np.array([.32, .42, .46])
col = col * (1 - .35 * scar[:, None]) + .35 * scar[:, None] * np.array([.42, .24, .18])
col *= 1 - .20 * C[:, None] * np.array([.9, 1, 1])
dirt = np.clip(.26 * C + np.clip(fbm(26, 4, 110) - .05, 0, 1) * .9 + np.clip(fbm(210, 3, 115) - .45, 0, 1) * 1.1, 0, 1)
dirt *= np.clip(1 - .7 * nose, .2, 1) * (1 - .5 * lipz)
if CLEAN: dirt *= .10; H *= .80                                   # the same man, washed and rested
col = col * (1 - .62 * dirt[:, None]) + .62 * dirt[:, None] * np.array([.060, .040, .026])
dry = lipz * np.clip(fbm(420, 2, 120) + .1, 0, 1) * (.35 if CLEAN else 1.)
col = col * (1 - .4 * dry[:, None]) + .4 * dry[:, None] * np.array([.36, .23, .18])
col = np.clip(col, .004, .8)
oil = np.clip(.55 * nose + .45 * fore + .30 * cheek + .15 + .25 * fbm(60, 3, 130), 0, 1) * (1 - .8 * dirt)

srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def put(v, bits, ch):
    im = np.zeros((R, R, ch) if ch > 1 else (R, R), np.uint8 if bits == 8 else np.uint16)
    im[M] = v
    return im[::-1]


Image.fromarray(put((srgb(col) * 255 + rng.random((len(P), 1))).astype(np.uint8), 8, 3)).save(out + '/head_colour.png')
Image.fromarray(put(((H / 3.4 + .5) * 65535).astype(np.uint16), 16, 1)).save(out + '/head_height.png')
Image.fromarray(put((np.c_[oil, dirt, np.clip(C, 0, 1)] * 255).astype(np.uint8), 8, 3)).save(out + '/head_wear.png')
print('PAINTED', len(P), 'height mm', H.min().round(2), H.max().round(2), 'mean colour', col.mean(0).round(3))
im = Image.open(out + '/head_colour.png'); im.resize((R // 4, R // 4)).save(out + '/preview_colour.jpg')
hh = np.full((R, R), .5, np.float32); hh[M] = H / 3.4 + .5
gy, gx = np.gradient(hh[::-1][::2, ::2]); Image.fromarray(((.5 + 9 * (gx + gy)).clip(0, 1) * 255).astype(np.uint8)).save(out + '/preview_height.jpg')
