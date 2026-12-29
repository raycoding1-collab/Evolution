"""Shot 1: dawn, close to the ground. Dirty fingers close round a pale banded stone and lift it.   blender -b caveman.blend -P shot01.py -- out.blend"""
import bpy, sys, os, math, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Quaternion, Euler
import pick, stone, savanna, look
from savanna import mesh, scatter, m_rock, m_ground, tuft, m_leafy
from caveman_look import link, smooth
out = sys.argv[sys.argv.index('--') + 1]; t0 = time.time(); sc = bpy.context.scene; sc.render.fps = 24; LAST = 112; h, rig = bpy.data.objects['Caveman'], bpy.data.objects['Caveman.rig']; AT = Vector((0, -.5, .0315)); YAW = math.radians(112)
for o in list(bpy.data.objects):
    if o not in (h, rig) and not o.name.startswith('BodyHair'): bpy.data.objects.remove(o)                 # nobody sees his face here
hair = [o for o in bpy.data.objects if o.type == 'CURVES']; h.modifiers['fine'].show_viewport = False
for o in hair: o.hide_viewport = True
st = stone.make(); P = pick.act(rig, st, AT, YAW, LAST, [(1, .02, .15, .21), (12, .02, .15, .21), (38, .006, .022, .052), (45, .004, .016, .040), (55, 0, 0, .003), (68, 0, 0, -.001), (76, 0, .004, .006), (106, .015, .035, .135), (114, .017, .037, .142)], [(1, 20, 0), (40, 34, -4), (56, 30, 0), (72, 30, 0), (104, 12, 52), (114, 11, 56)], [(1, .30), (14, .22), (38, .02), (50, .06), (66, .90), (74, .97), (114, .95)], 66, Euler((.10, .06, .5)).to_quaternion())
savanna.build(density=.8); rng = np.random.default_rng(41)
# a square yard of river gravel and dust, fine enough for a lens this close
n = 720; W = .62; ax = np.linspace(-1, 1, n); ax = np.sign(ax) * (np.abs(ax) * .55 + np.abs(ax) ** 3 * .45) * W; X, Y = np.meshgrid(ax, ax); R = np.hypot(X, Y)
def fb(x, y, f0, o, s): r = np.random.default_rng(s); return sum(.5 ** k * sum(np.sin((x * math.cos(q) + y * math.sin(q)) * f0 * 2 ** k + p) for q, p in r.random((4, 2)) * 6.283) / 4 for k in range(o))
Z = .010 + .007 * fb(X, Y, 11, 3, 1) + .0022 * fb(X, Y, 70, 4, 2) + .0007 * fb(X, Y, 700, 2, 3); e = np.hypot(X * 1.05, Y) / .040; Z = Z * smooth(.7, 1.6, e) + np.where(e < 1.35, -.0015 - .008 * np.maximum(0, 1 - e ** 2) + .0045 * np.exp(-((e - 1.12) / .14) ** 2), 0) + .0035 * (1 - smooth(1.2, 2.2, e)); Z -= .05 * smooth(.40, .62, R)
i = np.arange(n * n).reshape(n, n); g = link('Patch', mesh('Patch', np.c_[X.ravel() + AT.x, Y.ravel() + AT.y, Z.ravel()], np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4))); m = bpy.data.materials['Ground'].copy(); m.name = 'NearGround'; m.displacement_method = 'BUMP'; g.data.materials.append(m)
hz = lambda x, y: Z[np.clip(np.searchsorted(ax, y), 0, n - 1), np.clip(np.searchsorted(ax, x), 0, n - 1)]; cols = [((.085, .060, .042), (.165, .125, .092)), ((.20, .15, .10), (.34, .26, .18)), ((.05, .045, .045), (.12, .11, .105)), ((.22, .11, .07), (.33, .19, .12)), ((.36, .31, .24), (.50, .44, .35))]; K = [savanna.stone(rng, f'peb{k}', m_rock(f'Peb{k}', *cols[k % 5], .25), 4, .15) for k in range(15)]
N_ = 9000; x, y = rng.normal(0, .26, (2, N_)); s = .0011 * rng.random(N_) ** -.62; s = np.minimum(s, .021); s = np.where(np.hypot(x, y) < .11, np.minimum(s, .0065), s); q = (np.abs(x) < W * .97) & (np.abs(y) < W * .97) & (np.hypot(x * 1.05, y) > .041 + s); x, y, s = x[q], y[q], s[q]; k = len(x); scatter('Pebbles', K, np.c_[x + AT.x, y + AT.y, hz(x, y) + s * .28], np.c_[rng.normal(0, .35, (k, 2)), rng.random(k) * 6.28], s, rng.integers(0, 15, k))
chaff = m_leafy('Chaff', (.42, .30, .14), (.60, .46, .24), .3); V, F, al, sh = [], [], [], []
for _ in range(420):                                                     # broken straw and seed husks lying about
    a, b = rng.normal(0, .22, 2)
    if math.hypot(a, b) < .05 or max(abs(a), abs(b)) > W * .9: continue
    L = rng.uniform(.006, .05); d = rng.random() * 6.283; w = rng.uniform(.0004, .0011); o = len(V); c = rng.normal(0, .25)
    for j in range(5): u = j / 4 - .5; X_, Y_ = a + math.cos(d + c * u) * L * u, b + math.sin(d + c * u) * L * u; z_ = float(hz(a, b)) + .003 + rng.random() * .001 + .010 * L / .05 * (u + .5) * (rng.random() * .3 + .3); V += [(X_ - math.sin(d) * w + AT.x, Y_ + math.cos(d) * w + AT.y, z_), (X_ + math.sin(d) * w + AT.x, Y_ - math.cos(d) * w + AT.y, z_ + w * .5)]; al += [.6 + .1 * j] * 2; sh += [rng.random()] * 2
    F += [(o + 2 * j, o + 2 * j + 1, o + 2 * j + 3, o + 2 * j + 2) for j in range(4)]
me = mesh('Chaff', V, F, chaff, False); [me.attributes.new(nm, 'FLOAT', 'POINT').data.foreach_set('value', np.array(v, np.float32)) for nm, v in (('along', al), ('shade', sh))]; link('Chaff', me)
K = [tuft(rng, int(rng.integers(22, 40)), hh, .05, bpy.data.materials['DryGrass'], f'near{k}') for k, hh in enumerate((.10, .16, .22, .13))]; c = rng.random(90) * 6.283; r = rng.uniform(.24, .60, 90); x, y = r * np.cos(c), r * np.sin(c); Yv = np.stack([x * math.cos(-YAW) - y * math.sin(-YAW), x * math.sin(-YAW) + y * math.cos(-YAW)], 1); q = ~((Yv[:, 0] > -.03) & (Yv[:, 1] > -.42) & (Yv[:, 1] < .24)); scatter('NearGrass', K, np.c_[x[q] + AT.x, y[q] + AT.y, hz(x[q], y[q])], np.c_[rng.normal(0, .2, (q.sum(), 2)), c[q] * 5], rng.uniform(.6, 1.2, q.sum()), rng.integers(0, 4, q.sum()), .25)
cam = look.camera(62, 5.6); cam.data.clip_start = .01; pick.film(cam, AT, YAW, P, LAST)
look.setup(exposure=.60); sc.frame_start, sc.frame_end = 1, LAST
for o in hair: o.hide_viewport = False
h.modifiers['fine'].show_viewport = True; sc.frame_set(1); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('BUILT', LAST, 'frames', round(time.time() - t0, 1), 's', round(os.path.getsize(out) / 1e6), 'MB')
