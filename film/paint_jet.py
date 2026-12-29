"""Draws the jet's plates, rivets, stencils and lights as flat maps (from above, from the right, from the left).   python3 paint_jet.py assets
Red: lines and rivets. Green: how light each plate is. Blue: markings; below 100 dark paint, above 160 light paint, 128 nothing. Glow strips are a separate picture."""
import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
out = sys.argv[1]; R = np.random.default_rng(17); K = 300                                      # pixels per metre, drawn at twice that
F = lambda s: ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', int(s * K * 2))


class Sheet:
    def __init__(s, u0, u1, v0, v1, mirror, flip=False):
        s.flip = flip; s.o = (u0, v1); s.size = (int((u1 - u0) * K) * 2, int((v1 - v0) * K) * 2); s.L, s.T, s.M, s.G = Image.new('L', s.size, 0), Image.new('L', s.size, 128), Image.new('L', s.size, 128), Image.new('L', s.size, 0); s.l, s.t, s.m, s.g = map(ImageDraw.Draw, (s.L, s.T, s.M, s.G)); s.mir = mirror
    def p(s, P, k=1): return [((k * a - s.o[0]) * K * 2, (s.o[1] - b) * K * 2) for a, b in P]
    def sides(s): return (1, -1) if s.mir else (1,)
    def line(s, P, w=.007, v=255, rivets=.045):
        for k in s.sides(): s.l.line(s.p(P, k), fill=v, width=max(1, int(w * K * 2)), joint='curve')
        if rivets:
            P = np.array(P, float)
            for a, b in zip(P[:-1], P[1:]):
                d = b - a; L = np.hypot(*d)
                if L < .1: continue
                n = np.array([-d[1], d[0]]) / L * .022
                for q in np.arange(rivets / 2, L, rivets):
                    for e in (-1, 1):
                        c = a + d * q / L + n * e
                        for k in s.sides(): x, y = s.p([c], k)[0]; r = .0042 * K * 2; s.l.ellipse((x - r, y - r, x + r, y + r), fill=130)
    def plate(s, P, tone=None, line=True, rivets=.045):
        tone = int(128 + R.normal(0, 20)) if tone is None else tone
        for k in s.sides(): s.t.polygon(s.p(P, k), fill=int(np.clip(tone, 40, 215)))
        if line: s.line(list(P) + [P[0]], rivets=rivets)
    def door(s, u, v, a, b, r=.03, tone=None, teeth=False):
        """Small access door with round corners; or with a saw-tooth front and back."""
        if teeth: n = max(2, int(a / .16)); e = [(u - a / 2 + a * i / (2 * n), v + b / 2 + (.045 if i % 2 else 0)) for i in range(2 * n + 1)]; P = e + [(x, y - b) for x, y in e[::-1]]
        else: q = np.linspace(0, np.pi / 2, 5); P = [(u + sx * (a / 2 - r) + r * np.cos(t + o), v + sy * (b / 2 - r) + r * np.sin(t + o)) for sx, sy, o in ((1, 1, 0), (-1, 1, np.pi / 2), (-1, -1, np.pi), (1, -1, 3 * np.pi / 2)) for t in q]
        s.plate(P, tone, rivets=.03)
    def text(s, t, u, v, h, val, turn=0, both=True):
        f = F(h); b = f.getbbox(t); im = Image.new('L', (b[2] + 8, b[3] + 8)); ImageDraw.Draw(im).text((4, 4), t, font=f, fill=255); im = im.rotate(turn, expand=True, resample=Image.BICUBIC); im = im.transpose(Image.FLIP_LEFT_RIGHT) if s.flip else im
        for k in (s.sides() if both else (1,)): x, y = s.p([(u, v)], k)[0]; s.M.paste(val, (int(x - im.width / 2), int(y - im.height / 2)), im)
    def save(s, name):
        im = [x.resize((s.size[0] // 2, s.size[1] // 2), Image.LANCZOS) for x in (s.L, s.T, s.M)]; Image.merge('RGB', im).save(os.path.join(out, name + '.png'), optimize=True); s.G.resize((s.size[0] // 8, s.size[1] // 8), Image.BOX).save(os.path.join(out, name + '_glow.png'), optimize=True); print(name, im[0].size, round(os.path.getsize(os.path.join(out, name + '.png')) / 1e6, 2), 'MB')


# ------------------------------------------------------------ from above: across, forward
t = Sheet(-5.2, 5.2, -7., 9., True); LE = lambda x: 1.15 - (x - .7) * 3.30 / 3.92; TE = lambda x: -3.75 + (x - .7) * .10 / 3.92; W = lambda x, u: (x, LE(x) + (TE(x) - LE(x)) * u)
ribs = [1.02, 1.62, 2.28, 2.95, 3.55, 4.10, 4.62]; spars = [.0, .13, .33, .52, .70, .80, 1.]
for a, b in zip(ribs[:-1], ribs[1:]):
    for u, v in zip(spars[:-1], spars[1:]):
        if R.random() < .25 and u > .1 and v < .8: m = (a + b) / 2; t.plate([W(a, u), W(m, u), W(m, v), W(a, v)]); t.plate([W(m, u), W(b, u), W(b, v), W(m, v)])
        else: t.plate([W(a, u), W(b, u), W(b, v), W(a, v)])
t.line([W(1.02, .13), W(4.62, .13)], .012, rivets=0); t.line([W(1.02, .80), W(4.62, .80)], .016, rivets=0); t.line([W(2.95, .8), W(2.95, 1.)], .016, rivets=0)
for x, u, a, b in ((1.95, .42, .34, .24), (2.6, .6, .26, .30), (3.25, .42, .22, .22), (1.35, .62, .30, .42), (3.85, .55, .20, .26), (2.1, .24, .20, .16)): c = W(x, u); t.door(c[0], c[1], a, b, tone=150)
fr = [8.05, 6.75, 6.05, 5.75, 2.45, 1.55, .55, -.55, -1.7, -2.85, -3.9, -4.85, -5.5]; lo = [0, .30, .64, 1.02]
for a, b in zip(fr[:-1], fr[1:]):
    for u, v in zip(lo[:-1], lo[1:]): t.plate([(u, a), (v, a), (v, b), (u, b)], None if a < 8 else 60)
t.line([(0, 6.75), (.4, 6.75)], .018, rivets=0); t.door(.0, 1.98, .44, .36, tone=175); t.door(.0, -2.25, .72, 1.15, teeth=True, tone=110); t.door(.46, .05, .30, .40, teeth=True); t.door(.46, -1.15, .26, .30); t.door(.78, -3.35, .28, .52, teeth=True); t.door(.70, 1.0, .24, .36); t.door(.18, -3.5, .22, .22)
for x, y, n in ((.80, -.15, 7), (.50, -4.35, 9), (.84, -2.3, 6)):                                # louvres
    for i in range(n): t.plate([(x - .10, y - i * .055), (x + .10, y - i * .055), (x + .10, y - i * .055 - .022), (x - .10, y - i * .055 - .022)], 10, rivets=0); t.line([(x - .10, y - i * .055 - .010), (x + .10, y - i * .055 - .010)], .020, rivets=0)
sl = lambda x: -3.7 - (x - .75) * 1.55 / 2.30; sr = lambda x: -6.15 + (x - .75) * 0 / 2.3; q = lambda x, u: (x, sl(x) + (sr(x) - sl(x)) * u)
for a, b in ((.75, 1.35), (1.35, 2.1), (2.1, 2.8), (2.8, 3.1)):
    for u, v in ((0, .16), (.16, .5), (.5, .8), (.8, 1.)): t.plate([q(a, u), q(b, u), q(b, v), q(a, v)])
for P in ([W(1.3, .16), W(1.3, .78), W(1.85, .78), W(1.85, .16)],):                             # walk here and nowhere else
    P = P + [P[0]]
    for a, b in zip(P[:-1], P[1:]):
        a, b = np.array(a), np.array(b); L = np.hypot(*(b - a))
        for d in np.arange(0, L - .08, .16):
            for k in (1, -1): t.m.line(t.p([a + (b - a) * d / L, a + (b - a) * (d + .09) / L], k), fill=30, width=int(.018 * K * 2))
t.text('NO STEP', *W(2.6, .90), .055, 25); t.text('NO STEP', *W(3.6, .90), .055, 25); t.text('NO STEP', *W(2.2, .07), .05, 25, turn=40, both=False); t.text('LIFT', *W(4.2, .3), .05, 25); t.text('17', *W(3.45, .34), .62, 222, both=False)
for a, b in (((-.30, 2.24), (-.30, 1.72)), ((.30, 2.24), (.30, 1.72))): t.m.line(t.p([a, b]), fill=235, width=int(.022 * K * 2))
for k in (1, -1): t.g.line(t.p([W(4.45, .30), W(4.45, .62)], k), fill=255, width=int(.05 * K * 2)); t.m.line(t.p([W(4.45, .29), W(4.45, .63)], k), fill=240, width=int(.07 * K * 2))
for i in range(60): x, y = R.uniform(.1, 4.4), R.uniform(-3.6, 5.); t.text(R.choice(['OIL', 'GND', 'PUSH', 'HYD 2', 'FWD', 'J-4', '28V']), x, y, R.uniform(.022, .034), 40, both=False)
t.save('jet_top')
# ------------------------------------------------------------ from the side: forward, up
for name, flip in (('jet_right', False), ('jet_left', True)):                                 # lettering must read the right way round on both sides
    R = np.random.default_rng(23)
    s = Sheet(-7., 9., -1.6, 3.4, False, flip); zs = [-1.2, -.42, -.10, .26, .62, 1.05]
    for a, b in zip(fr[:-1], fr[1:]):
        for u, v in zip(zs[:-1], zs[1:]): s.plate([(a, u), (b, u), (b, v), (a, v)], 60 if a > 8 else None)
    s.line([(6.75, -.6), (6.75, .6)], .018, rivets=0)
    for y, z, a, b, te in ((6.4, .02, .34, .26, 0), (5.2, -.20, .5, .26, 1), (4.3, -.16, .62, .30, 0), (3.45, -.05, .34, .30, 1), (2.2, -.12, .44, .30, 0), (1.0, .02, .5, .30, 1), (-.2, -.15, .36, .36, 0), (-1.3, .05, .6, .30, 1), (-2.4, -.1, .4, .3, 0), (-3.4, .05, .44, .26, 0), (-4.4, .0, .36, .26, 1)): s.door(y, z, a, b, teeth=bool(te))
    z1 = lambda k: .50 + 2.32 * .927 * k; f0 = lambda k: -2.35 - 2.15 * k; f1 = lambda k: -5.10 - .35 * k; V = lambda u, k: (f0(k) + (f1(k) - f0(k)) * u, z1(k))
    for a, b in ((0, .22), (.22, .5), (.5, .78), (.78, .92), (.92, 1.)):
        for u, v in ((0, .14), (.14, .42), (.42, .72), (.72, 1.)): s.plate([V(u, a), V(v, a), V(v, b), V(u, b)], 70 if a > .9 else None)
    s.line([V(.72, .1), V(.72, .9)], .016, rivets=0); s.door(*V(.4, .35), .3, .22); s.text('E7', *V(.46, .62), .42, 222); s.m.rectangle([*s.p([(-5.6, V(0, .885)[1])])[0], *s.p([(-3.6, V(0, .80)[1])])[0]], fill=205)
    for a, b in ((V(.30, .18), V(.42, .44)), ((6.9 - .75, .16), (6.9 - 1.25, .16)), ((-.9, .22), (-1.6, .22))): s.g.line(s.p([a, b]), fill=255, width=int(.05 * K * 2)); s.m.line(s.p([a, b]), fill=240, width=int(.075 * K * 2))
    s.m.line(s.p([(3.12, -.55), (2.86, .42)]), fill=20, width=int(.05 * K * 2)); s.text('RESCUE', 4.75, .12, .06, 235); s.text('DANGER', 2.55, .08, .07, 235); s.text('INTAKE', 2.55, -.02, .07, 235)
    for i in range(70): s.text(R.choice(['OIL', 'GND', 'PUSH', 'HYD 2', 'FWD', 'J-4', '28V', 'O2']), R.uniform(-5, 6.4), R.uniform(-.4, .5), R.uniform(.022, .034), 40)
    s.save(name)
