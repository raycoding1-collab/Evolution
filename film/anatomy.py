"""Carves what the smooth base body lacks: kneecaps, shin edge, calf heads, ankle bones, thigh muscles, biceps, ribs.
Every form is a soft bump placed by how far along the limb it sits (t) and at which angle round it (degrees: 0 front, + outside, - inside, 180 back)."""
import bpy
import numpy as np

THIGH = [(.86, -50, .07, 25, .013), (.66, 62, .20, 28, .009), (.50, 0, .25, 22, .007), (.72, 31, .18, 9, -.006), (.80, -24, .12, 9, -.006), (.70, 97, .25, 10, -.006), (.55, 152, .22, 22, .007), (.55, -152, .22, 22, .007), (.82, 180, .16, 14, -.007), (.55, -86, .25, 11, -.005)]
SHIN = [(.30, -145, .15, 38, .016), (.26, 150, .13, 35, .013), (.54, 180, .07, 60, -.006), (.62, 112, .12, 22, .004), (.62, -112, .12, 22, .004), (.86, 180, .14, 17, .006), (.87, 138, .10, 20, -.006), (.87, -138, .10, 20, -.006), (.50, -8, .34, 10, .005), (.45, -47, .30, 22, -.006), (.32, 30, .20, 18, .006), (.975, -95, .040, 24, .010), (1.01, 100, .040, 24, .010), (.085, 0, .035, 15, .007), (.030, 30, .035, 14, -.006), (.030, -30, .035, 14, -.006)]
UPPER = [(.55, -15, .17, 35, .010), (.42, 140, .20, 28, .008), (.42, -150, .20, 26, .007), (.16, 75, .13, 45, .009), (.42, 80, .06, 38, -.006), (.68, 76, .16, 12, -.005), (.62, -85, .20, 10, -.005)]
FORE = [(.20, 60, .14, 40, .007), (.22, -60, .15, 40, .006), (.50, 5, .30, 12, -.003), (.80, 0, .14, 9, .0025), (.80, 22, .14, 8, -.002)]


def limb(p, a, b, side, forms):
    """Height to add at points p for one limb from a to b; `side` points to the outside of the body."""
    a, b = np.array(a), np.array(b); d = b - a; L = np.linalg.norm(d); d /= L; q = p - a; t = q @ d / L; r = q - np.outer(q @ d, d); front = np.array([0, -1., 0]); front -= d * (front @ d); front /= np.linalg.norm(front); out = np.array(side, float); out -= d * (out @ d); out -= front * (out @ front); out /= np.linalg.norm(out)
    th = np.degrees(np.arctan2(r @ out, r @ front)); near = np.linalg.norm(r, axis=1) < .16; h = np.zeros(len(p))
    for t0, a0, st, sa, k in forms: da = (th - a0 + 180) % 360 - 180; h += k * np.exp(-((t - t0) / st) ** 2 - (da / sa) ** 2)
    return h * near


def height(p):
    x = np.abs(p[:, 0]); q = np.c_[x, p[:, 1:]]; z = q[:, 2]; y = q[:, 1]; o = (1, 0, 0); leg = (z < .93) & (x < .33); arm = (x > .225) & (z > .95); h = np.zeros(len(p))
    j = dict(hip=(.105, .005, .926), knee=(.150, -.027, .519), ankle=(.194, -.010, .077), sh=(.222, -.016, 1.391), el=(.389, -.018, 1.205), wr=(.530, -.220, 1.070))
    h += leg * (z > .47) * limb(q, j['hip'], j['knee'], o, THIGH) + leg * (z < .57) * (z > .045) * limb(q, j['knee'], j['ankle'], o, SHIN); f = (y < -.045) & leg
    h += f * (.010 * np.exp(-((x - .149) ** 2 + (z - .528) ** 2) / .021 ** 2) - .007 * np.exp(-((np.abs(x - .149) - .036) / .012) ** 2 - ((z - .528) / .028) ** 2) - .004 * np.exp(-((x - .149) / .03) ** 2 - ((z - .562) / .011) ** 2))
    h += arm * (limb(q, j['sh'], j['el'], (.744, 0, .668), UPPER) + limb(q, j['el'], j['wr'], (.8, 0, .6), FORE) * (x > .37))
    tr = (z > .96) & (z < 1.40) & (x < .20); fr = tr & (y < -.02); ab = np.exp(-(x / .060) ** 4) * fr
    h += ab * (-.0045 * sum(np.exp(-((z - c) / .010) ** 2) for c in (1.075, 1.145, 1.215)) - .0050 * np.exp(-(x / .009) ** 2) * (z < 1.24)) - fr * .006 * np.exp(-((x - .073) / .012) ** 2) * (z < 1.24)
    ribs = tr & (x > .07) & (z > 1.10) & (z < 1.33); h += ribs * .0034 * np.sin((z + .55 * x + .25 * y) * 2 * np.pi / .040) * np.clip((x - .07) / .03, 0, 1) * np.clip((z - 1.10) / .03, 0, 1) * np.clip((1.33 - z) / .03, 0, 1); h -= fr * .006 * np.exp(-((z - (.985 + 1.0 * (x - .05))) / .010) ** 2) * (x > .05) * (x < .15)      # line above the hip bone
    return h


def sculpt(h):
    me = h.data; n = len(me.vertices); g = lambda c, k: (lambda a: (c.foreach_get(k, a), a.reshape(-1, 3).astype(float))[1])(np.zeros(n * 3, np.float32)); rest = g(me.attributes['rest'].data, 'vector'); nr = np.zeros(n * 3, np.float32); me.vertices.foreach_get('normal', nr); nr = nr.reshape(-1, 3); D = nr * (height(rest) * np.clip((1.46 - rest[:, 2]) / .04, 0, 1))[:, None]
    for b in (me.shape_keys.key_blocks if me.shape_keys else []): v = g(b.data, 'co'); b.data.foreach_set('co', (v + D).astype(np.float32).ravel())
    v = g(me.vertices, 'co'); me.vertices.foreach_set('co', (v + D).astype(np.float32).ravel()); me.attributes['rest'].data.foreach_set('vector', (rest + D).astype(np.float32).ravel()); me.update(); print('SCULPT', int((np.abs(D).sum(1) > 1e-4).sum()), 'points, up to', round(float(np.linalg.norm(D, axis=1).max()) * 1000, 1), 'mm')
