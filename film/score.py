"""The whole soundtrack, made from noise and simple tones only, timed by edit.py.   python3 score.py out.wav"""
import sys, numpy as np
from sound import *
from edit import at, TOTAL, END_PICTURE, FPS, START, LASTF
F = 1 / 24.; T = Track(TOTAL / FPS); f = at
BB1, G1, G2, AS2, C2, E2, FS3, G3, B3, CS4, D5, FS5, A5 = 58.27, 49., 98., 116.54, 65.41, 82.41, 185., 196., 246.94, 277.18, 587.33, 739.99, 880.
start = lambda s: at(s, START[s][0]); stop = lambda s: at(s, LASTF[s] + 1)


# ---------------------------------------------------------------- more things that make a sound
def scatter_of(x, times, gains, s, pans=None):
    """The same small sound many times over (hooves, gravel, crackle): stereo."""
    y = np.zeros((2, n_(s) + len(x)))
    for k, (a, g) in enumerate(zip(times, gains)):
        i = n_(a)
        if 0 <= i < n_(s): p = (0 if pans is None else pans[k]) * np.pi / 4 + np.pi / 4; y[0, i:i + len(x)] += x * db(g) * np.cos(p); y[1, i:i + len(x)] += x * db(g) * np.sin(p)
    return y[:, :n_(s)]
def pluck(fr, s=.5, bright=900): t = t_(s); return sum(np.sin(2 * np.pi * fr * h * t * (1 + .0003 * h * h)) / h * np.exp(-h * fr / bright) * np.exp(-t * (5 + 2.2 * h)) for h in range(1, 12)) * np.minimum(1, t * 500)
def ost(shot, a, b, notes, step, gain, bright=900, accent=4, s=.45):
    """A running figure on low strings; it pushes from cut to cut."""
    k = 0; t = a
    while t < b: x = pluck(notes[k % len(notes)], s, bright); T.put(x, f(shot, t), gain + (3. if k % accent == 0 else 0.) , (-1) ** k * .22); T.put(pluck(notes[k % len(notes)] * 1.004, s, bright), f(shot, t) + .008, gain - 3, -(-1) ** k * .4); k += 1; t += step
def rip(s=.7, seed=30): t = t_(s); r = np.random.default_rng(seed); y = np.zeros(len(t)); i = (r.random(260) ** .8 * len(t)).astype(int); y[i] = r.uniform(.3, 1, 260); c = np.convolve(y, noise(.012, 900, 14000, 0, seed) * np.exp(-t_(.012) * 300))[:len(t)]; return (c * 1.2 + noise(s, 1500, 12000, -1, seed + 1) * .35) * np.exp(-t * 3.2) * np.minimum(1, t * 300)
def chuffs(s, rate, seed=31):
    t = t_(s); ph = np.cumsum(np.broadcast_to(rate, t.shape)) / SR; u = ph % 1; e = np.minimum(1, u * 14) * np.exp(-u * 5.) * (1 + .45 * (np.floor(ph) % 4 == 0)); return (sweep(noise(s, 90, 6000, -4, seed), 420 + 700 * e, .8) * e * 1.8 + low(noise(s, 30, 300, -4, seed + 1), 160) * e)
def whistle(s, seed=32): t = t_(s); e = np.minimum(1, t / .10) * np.clip((s - t) / .25, 0, 1); b = 1 - .03 * np.exp(-t * 9); return (sum(a * np.sin(2 * np.pi * np.cumsum(fr * b * (1 + .003 * np.sin(2 * np.pi * 5.5 * t))) / SR) for fr, a in ((622, 1.), (740, .8), (932, .7), (1244, .25))) * .35 + noise(s, 1500, 8000, -2, seed) * .10) * e
def propeller(s, f0, seed=33):
    """A twelve-cylinder engine: firing pulses with a little unevenness, blades on top."""
    t = t_(s); r = np.random.default_rng(seed); ph = np.cumsum(np.broadcast_to(f0, t.shape) * (1 + .006 * slow(s, 9, seed, -1, 1))) / SR; x = sum(np.sin(2 * np.pi * h * ph + r.random() * 6) / h ** .75 * (1 + .5 * np.sin(np.pi * ph * .5 * (h % 3))) for h in range(1, 26)); am = 1 + .35 * np.sin(2 * np.pi * ph / 6) + .2 * np.sin(2 * np.pi * ph / 2); return np.tanh(x * am * .5) + noise(s, 200, 5000, -3, seed) * .20 * am
def turbine(s, seed=34, whine=2100.): t = t_(s); return sweep(noise(s, 40, 9000, -3, seed), 340 + 160 * slow(s, 3, seed + 1), .55) * 1.4 + low(noise(s, 25, 400, -4, seed + 2), 130) * 1.2 + noise(s, 2500, 9000, -2, seed + 3) * .14 * (.7 + .6 * slow(s, 22, seed + 4)) + np.sin(2 * np.pi * np.cumsum(np.full(len(t), whine)) / SR) * .015
def fire(s, seed=35):
    """A big rocket: a wall of low noise with the tearing crackle of shock waves in it."""
    r = np.random.default_rng(seed); k = int(s * 150); c = np.r_[np.linspace(1, -.8, n_(.0035)), np.linspace(-.8, 0, n_(.006))]; y = scatter_of(c, r.random(k) * s, r.uniform(-18, 0, k), s, r.uniform(-.8, .8, k)); return np.array([low(noise(s, 18, 900, -5, seed + 1 + q), 220) * 1.7 + sweep(noise(s, 80, 7000, -3, seed + 5 + q), 500 + 300 * slow(s, 6, seed + 9), .6) * .9 for q in (0, 1)]) + y * 1.6
def bird(seed): r = np.random.default_rng(seed); s = r.uniform(.10, .22); t = t_(s); f0 = r.uniform(2300, 3900); return np.sin(2 * np.pi * np.cumsum(f0 * (1 + r.uniform(-.25, .25) * t / s + .05 * np.sin(2 * np.pi * r.uniform(18, 38) * t))) / SR) * np.sin(np.pi * t / s) ** 1.5
def choir(s, notes, seed=36, att=1.6, rel=2.):
    """Voices without words, far away."""
    t = t_(s); r = np.random.default_rng(seed); x = np.zeros((2, len(t)))
    for fr in notes:
        for k in range(5):
            ph = 2 * np.pi * np.cumsum(fr * 2 ** (r.normal(0, 7) / 1200) * (1 + .0045 * np.sin(2 * np.pi * r.uniform(4.6, 5.8) * t + r.random() * 6))) / SR; v = sum(np.sin(ph * h + r.random() * 6) * (np.exp(-((h * fr - 560) / 170) ** 2) + .55 * np.exp(-((h * fr - 1050) / 220) ** 2) + .16 * np.exp(-((h * fr - 2700) / 380) ** 2) + .05 / h) for h in range(1, 18)); p = r.random() * np.pi / 2; x += v * np.array([[np.cos(p)], [np.sin(p)]])
    return x / len(notes) / 4 * np.minimum(1, t / att) ** 1.5 * np.clip((s - t) / rel, 0, 1) ** 1.3
def bell(fr, s=3.5): t = t_(s); return sum(a * np.sin(2 * np.pi * fr * m * t) * np.exp(-t * d) for m, a, d in ((1, 1, 1.0), (2.0, .5, 1.6), (2.76, .28, 2.6), (5.4, .12, 5.))) * np.minimum(1, t * 250)
def riser(s, f0, f1, seed=37): t = t_(s); u = t / s; return (sweep(noise(s, 100, 12000, -2, seed), f0 * (f1 / f0) ** u, 1.6) * 1.2 + np.sin(2 * np.pi * np.cumsum(f0 * .25 * (f1 / f0) ** (u * .7)) / SR) * .25) * u ** 2.2
def hit(when, gain, root=D1): T.wet(boom(3.6, root, .35), when, gain, 0., -7, length=3.6, bright=1500, seed=5)


def fades(L, a, b, top=1.): return env(L, (0, 0), (a, top), (L - b, top), (L, 0))


# ---------------------------------------------------------------- 1-3  the hunter: dawn, a stone, a throw
a, e = start('shot01') - .5, stop('shot03'); L = e - a + .35; w = env(L, (0, 0), (1.6, 1), (L - .3, 1), (L, 0)); T.bus = 7
T.put(wind(L, 1) * w, a, -25, -.2); T.put(wind(L, 21, 300) * w, a, -26, .3); T.put(grass(L, 2) * w, a, -36, .1); r = np.random.default_rng(4)
for k in range(26): u = r.random() * 8.6; T.wet(bird(k % 9), a + .5 + u, -44 + r.uniform(-6, 3) - u * .6, r.uniform(-.9, .9), -3, length=1.6)
cr = noise(L, 4200, 5600, 0, 77) * (.5 + .5 * np.sign(np.sin(2 * np.pi * 23 * t_(L)))) * slow(L, 1.4, 78, .3, 1.); T.put(cr * w, a, -46, .5)                      # insects
g = noise(.010, 900, 9000, -1, 50) * np.exp(-t_(.010) * 420); r = np.random.default_rng(5)
for s0, s1, n, lv in ((36, 47, 60, -24), (47, 66, 130, -20), (66, 80, 90, -18), (80, 100, 26, -27)): q = r.random(n) ** .9 * (s1 - s0) * F; T.put(scatter_of(g, q, r.uniform(-14, 0, n), (s1 - s0) * F + .1, r.uniform(-.25, .25, n)), f('shot01', s0), lv)      # fingers in gravel
T.put(low(noise(.5, 200, 3000, -3, 51), 1500) * env(.5, (0, 0), (.12, 1), (.5, 0)), f('shot01', 60), -27); T.put(thud(120, .3, 52), f('shot01', 67), -25)
T.put(breath(1.5, True, 10), f('shot01', 76), -29); T.put(breath(1.6, True, 10), f('shot02', 14), -29); T.put(breath(1.8, False, 14), f('shot02', 54), -28); T.put(breath(1.0, True, 15), f('shot02', 92), -27)
T.put(pad(6.2, (D1, D2, A2), 11, 500, 3.0, 1.2), a + .4, -19); T.put(pad(e - f('shot02', 1) + .8, (D2, A2, D3), 11, 700, 1.8, .7) * env(e - f('shot02', 1) + .8, (0, .5), (4.4, .85), (5.9, 1.3), (6.6, .5), (8, 0)), f('shot02', 1) - .2, -19); T.wet(bell(A3, 4.), f('shot02', 56), -33, .2, -4, length=3.)
T.put(thud(48, .8), f('shot03', 24), -17, -.1); T.put(noise(.5, 700, 6000, -3, 31) * env(.5, (0, 0), (.05, 1), (.5, 0)), f('shot03', 24), -33, -.1); T.wet(whoosh(1.6, .8, 160, 1500, 6), f('shot03', 36) - .8, -13, np.linspace(-.5, .7, n_(1.6)), -12); T.put(breath(.45, False, 16), f('shot03', 34), -20); T.put(low(whoosh(1.4, .4, 90, 420, 17), 500), f('shot03', 37), -15, .6); T.put(riser(29 * F, 180, 2200, 38), f('shot03', 39), -25)
# ---------------------------------------------------------------- 4  over the herd
s = 'shot04'; T.bus = 4; hit(f(s, 1), -13); a, e = start(s), stop(s); L = e - a + .1; w = env(L, (0, .6), (.1, 1), (L - .12, 1), (L, 0)); T.put(sweep(noise(L, 150, 11000, -2, 100), 700 + 500 * np.sin(2 * np.pi * 5.2 * t_(L)) ** 2, 1.1) * w * (.75 + .25 * np.sin(2 * np.pi * 5.2 * t_(L))), a, -20)
r = np.random.default_rng(6); n = 420; h = low(thud(72, .16, 53) * np.exp(-t_(.16) * 14), 420); T.put(scatter_of(h, np.sort(r.random(n)) * L, r.uniform(-14, 0, n), L, r.uniform(-.9, .9, n)) * env(L, (0, .5), (1.2, 1), (L, .7)), a, -17); T.put(low(noise(L, 25, 300, -4, 101), 90) * w, a, -19)
for b, p in ((18, -.7), (44, .6), (66, -.3)): q = 1.0; t = t_(q); m = 105 * (1 + .25 * np.sin(np.pi * t / q)); ph = 2 * np.pi * np.cumsum(m) / SR; T.wet(sum(np.sin(ph * k) * (np.exp(-((k * 105 - 380) / 170) ** 2) + .1) for k in range(1, 14)) * np.sin(np.pi * t / q) ** .7 * .35, f(s, b), -31, p, -3, length=2.)
ost(s, 1, 80, (D2, D2, A2, D2, F2, D2), 6, -23); T.put(pad(L + .6, (D2, A2, D3), 40, 800, .3, .5), a, -23); T.put(low(whoosh(.8, .42, 80, 600, 102, 1.8), 900), f(s, 80) - .42, -10)
# ---------------------------------------------------------------- 5  the spear over the old kingdoms
s = 'shot05'; hit(f(s, 3), -14, BB1 / 2 * 1.26); a, e = start(s), stop(s); L = e - a; w = env(L, (0, .2), (.12, 1), (L - .7, 1), (L, .25)); T.put(sweep(noise(L, 180, 13000, -2, 110), 620 + 160 * np.sin(2 * np.pi * 3.1 * t_(L)), 1.7) * w, a, -18); T.put(np.sin(2 * np.pi * np.cumsum(96 + 5 * np.sin(2 * np.pi * 3.1 * t_(L))) / SR) * w, a, -30)
for k, b in enumerate(range(8, 100, 18)): T.wet(crowd(.62, 111 + k % 3) * env(.62, (0, 0), (.08, 1), (.3, .7), (.62, 0)), f(s, b), -27, .35, -3, length=2.); T.wet(drum(58, 54), f(s, b), -19, .2, -6, length=2.4); T.wet(drum(88, 55), f(s, b + 9), -26, -.2, -6, length=2.)
r = np.random.default_rng(7); n = 150; q = (np.repeat(np.arange(n // 3), 3) * .16 + np.tile((0, .045, .10), n // 3)) + r.normal(0, .008, n); T.put(scatter_of(low(thud(95, .12, 56) * np.exp(-t_(.12) * 20), 900), q, r.uniform(-9, 0, n), L, r.uniform(-.1, .5, n)) * env(L, (0, 0), (1.6, .2), (3.0, 1), (L, .5)), a, -20); T.put(creak(1.2, 170, 57), f(s, 64), -34, .1); T.put(creak(1.0, 130, 58), f(s, 80), -34, -.1)
ost(s, 3, 98, (AS2 / 2, AS2, F2, AS2), 9, -23); T.put(pad(L + .8, (AS2 / 2, F2, AS2, D3), 41, 900, .3, .8), a, -21); T.put(low(noise(1.6, 60, 2500, -3, 112), 900) * env(1.6, (0, 0), (.9, 1), (1.6, .3)), f(s, 72), -20)
# ---------------------------------------------------------------- 6  the arrow over the siege
s = 'shot06'; a, e = start(s), stop(s); L = e - a + .4; w = env(L, (0, 0), (.25, 1), (59 * F, 1), (L, .15)); T.put(sweep(noise(L, 200, 14000, -2, 40), 900 + 500 * slow(L, 5, 41), 1.) * w, a, -19); T.put(sweep(noise(L, 1500, 15000, -1, 42), 4200 + 900 * np.sin(2 * np.pi * 7.5 * t_(L)), 2.4) * w, a, -21, .15 * np.sin(4 * np.pi * t_(L)))
T.wet(crowd(L, 9) * w * env(L, (0, .75), (1.2, 1), (L, .6)), a, -27, 0., -5, length=2.6, bright=3000)
for k, b in enumerate((4, 14, 26, 38, 44, 50, 56)): T.wet(drum(82 if k % 3 else 68, 50 + k), f(s, b), -20, (-1) ** k * .25, -8, length=2.4, bright=2500)
for k in range(16): q = R.random(); T.put(whoosh(.5, .25, 900, 3800, 60 + k, 1.6), a + .2 + 2.2 * q, -33 + 5 * R.random(), R.uniform(-.9, .9))
ost(s, 3, 60, (G1 * 2, D3, G2, AS2), 6, -23, 1100); T.put(pad(L + .7, (G2, D3, G3 / 1., AS2), 18, 900, .3, .7), a, -21)
T.wet(boom(4., 44, 1.), f(s, 62), -10, 0., -9, length=4., bright=1800, seed=3); T.put(low(noise(1.7, 30, 900, -4, 44), 260) * env(1.7, (0, 0), (.25, 1), (1.0, .8), (1.7, 0)), f(s, 66), -13)
# ---------------------------------------------------------------- 7  the cannonball between the ships
s = 'shot07'; a, e = start(s), stop(s); L = e - a; o = env(L, (0, .05), (4 * F, .1), (10 * F, 1), (L - .05, 1), (L, 0)); T.put(sweep(noise(L, 150, 12000, -1, 70), 260 + 500 * env(L, (0, 0), (.4, 1), (L, 1.7)), .9) * o, a, -13); T.put(sea(L, 12) * o, a, -19, -.2); T.put(sea(L, 22) * o, a, -20, .4); T.put(wind(L, 25, 600) * o, a, -25); t = t_(L); T.put(np.sin(2 * np.pi * np.cumsum(118 - 26 * t / L) / SR) * (.6 + .4 * np.sin(2 * np.pi * 9 * t)) * o * env(L, (0, 0), (.6, 1), (L, 1)), a, -27)
for k, (b, p) in enumerate(((8, -.6), (14, .7), (18, .1), (23, .15), (27, .1), (30, -.6), (33, .2), (40, .2), (44, .2), (47, .7), (52, .25), (58, -.7))): T.wet(low(boom(2.6, 40 + 3 * (k % 4), .5), 700 if abs(p) > .5 else 1500), f(s, b) + .10, -27 if abs(p) > .5 else -20, p, -5, length=3., bright=1400, seed=20 + k)
T.wet(crowd(2.4, 73) * fades(2.4, .6, .5), f(s, 26), -36, .3, -3); T.put(creak(1.1, 150, 13), f(s, 40), -33, .2); T.put(creak(.9, 110, 23), f(s, 62), -30, .1); ost(s, 6, 84, (A1 * 2, E3, A2, C3), 6, -22, 1200); T.put(pad(L + .2, (A1, E2, A2, C3, E3), 19, 1100, .4, .2), a, -19); T.put(riser(1.2, 300, 3000, 74), e - 1.2, -24)
# ---------------------------------------------------------------- 8  the bullet through the canvas, into the age of steam
s = 'shot08'; T.bus = 6.5; a, e = start(s), stop(s); L = e - a; T.put(thud(70, .5, 75), a, -9); hit(a, -13); T.put(rip(.9), a + .02, -12, .1); T.put(noise(.03, 1500, 16000, 0, 76) * np.exp(-t_(.03) * 160), a, -10)
w = env(L, (0, .3), (.3, 1), (L - .9, 1), (L, .2)); T.put(sweep(noise(L, 900, 15000, -1, 120), 2600 + 700 * np.sin(2 * np.pi * 9 * t_(L)), 2.) * w, a, -22, .2 * np.sin(2 * np.pi * 1.3 * t_(L))); T.put(chuffs(L, env(L, (0, 4.6), (L, 6.4)), 31) * env(L, (0, .25), (1.0, .8), (3.4, 1.), (L, .5)), a, -13, env(L, (0, .5), (L, -.2))); T.wet(whistle(1.15), f(s, 40), -26, .3, -4, length=2.6); T.wet(whistle(.5, 39), f(s, 34) - .25, -28, .3, -4, length=2.6)
r = np.random.default_rng(8); cl = sum(np.sin(2 * np.pi * q * t_(.10)) * np.exp(-t_(.10) * d) for q, d in ((1450, 60), (2310, 80), (3720, 110))) * .5 + thud(110, .10, 59) * .6; q = np.arange(0, L, .21); q = np.sort(np.r_[q, q + .06]); T.put(scatter_of(cl, q, r.uniform(-8, 0, len(q)), L, np.full(len(q), .15)) * env(L, (0, .2), (1.2, 1), (L, .4)), a, -28); T.put(low(noise(L, 40, 600, -4, 121), 170) * w, a, -19)
ost(s, 2, 116, (D2, D3, A2, D3, F2, D3, A2, C3), 3, -25, 1500, 4, .3); ost(s, 2, 116, (D1 * 2,), 12, -20, 700, 2, .7); T.put(pad(L + .5, (D2, A2, D3, F3), 42, 1200, .3, .5), a, -21); T.put(noise(1.7, 1200, 14000, -1, 122) * env(1.7, (0, 0), (.9, 1), (1.7, 0)), f(s, 92), -21)
# ---------------------------------------------------------------- 9  the fighter
s = 'shot09'; T.bus = 7.5; a, e = start(s), stop(s); L = e - a + .1; dop = env(L, (0, 1.10), (1.1, 1.05), (2.2, .97), (3.4, 1.0), (L, .92)); w = env(L, (0, 0), (.35, .7), (.7, 1), (3.9, 1), (4.35, .45), (L, 0)); T.put(low(propeller(L, 88 * dop, 33), 2400) * w, a, -14, env(L, (0, .5), (1.4, .1), (2.6, -.3), (L, -.1))); T.put(low(propeller(L, 44 * dop, 43), 500) * w, a, -18, .1); T.put(sweep(noise(L, 100, 11000, -2, 130), 900 + 700 * env(L, (0, 0), (1.6, .3), (2.2, 1.6), (3., .4), (L, .2)), .9) * w, a, -19); T.put(whoosh(1.4, .7, 200, 1500, 131), f(s, 50) - .3, -17, np.linspace(-.6, .6, n_(1.4)))
hit(f(s, 9), -15, F2 / 2); ost(s, 8, 108, (F2, C3, F3, C3, A2, C3), 4, -24, 1400, 6, .35); T.put(pad(L + .4, (F2, C3, F3, A3), 43, 1500, .5, .5), a, -19); T.put(low(noise(1.2, 60, 3000, -3, 132), 1200) * env(1.2, (0, 0), (.8, 1), (1.2, .4)), f(s, 88), -21)
# ---------------------------------------------------------------- 10  the jet; at frame 66 it goes through the sound of itself
s = 'shot10'; T.bus = 3; a, e = start(s), stop(s); L = e - a + .3; w = env(L, (0, 0), (.25, 1), (2.6, 1), (2.72, .28), (3.3, .35), (L, .1)); T.put(turbine(L) * w, a, -11, env(L, (0, .4), (1.6, -.2), (L, .2))); T.put(low(noise(L, 25, 260, -3, 140), 100) * w, a, -14); T.put(whoosh(1.3, .65, 300, 2600, 141), f(s, 20), -17, np.linspace(.7, -.5, n_(1.3)))
T.put(riser(1.4, 250, 5200, 142), f(s, 66) - 1.4, -19); T.wet(boom(3.4, 38, 1.1), f(s, 66), -7, 0., -6, length=3.8, bright=2600, seed=9); T.put(low(noise(1.5, 40, 1500, -4, 143), 420) * env(1.5, (0, 0), (.1, 1), (1.5, .3)), f(s, 67), -17)
ost(s, 2, 65, (AS2 / 2, AS2, F3, AS2, D3, AS2), 3, -24, 1900, 4, .28); T.put(pad(66 * F + .2, (AS2 / 2, AS2, F3, D4), 44, 1800, .25, .25), a, -19); T.put(choir(2.2, (F3, AS2 * 2, D4), 45, .5, .9), f(s, 66), -25)
# ---------------------------------------------------------------- 11  the Moon rocket
s = 'shot11'; T.bus = 2; a, e = start(s), stop(s); L = e - a + .25; T.put(noise(2.2, 1500, 13000, -1, 150) * env(2.2, (0, 0), (.3, 1), (1.0, .7), (2.2, 0)), a, -27, -.2); r = np.random.default_rng(9)
for k in range(9): T.wet(noise(.05, 1200, 12000, -1, 160 + k) * np.exp(-t_(.05) * 90), f(s, 16) + r.random() * 2.2, -24 + r.uniform(-6, 3), r.uniform(-.6, .6), -5, length=1.8)      # ice letting go
for b in (4, 16): T.put(tone(1000, .10), f(s, b), -36, .1)
q = e - f(s, 10) + .25; T.put(fire(q) * env(q, (0, 0), (.25, .28), (.7, .42), (1.6, .62), (3.0, 1.0), (3.45, 1.25), (q, .15)), f(s, 10), -7.5); T.put(low(noise(q, 16, 120, -4, 151), 60) * env(q, (0, 0), (1., .6), (3.4, 1.2), (q, 0)), f(s, 10), -10); T.wet(boom(3.6, 32, .5), f(s, 12), -11, 0., -8, length=4., bright=1200, seed=11)
T.put(pad(L + .3, (A1, A2, E3, D3, A3), 46, 1300, .6, .3) * env(L + .3, (0, .5), (L - .4, 1.4), (L + .3, .3)), a, -16); T.put(choir(L, (A2, E3, A3), 47, 1.2, .3), a, -21); T.put(riser(2.6, 200, 4200, 152), e - 2.7, -20)
# ---------------------------------------------------------------- 12  orbit: suddenly almost nothing
s = 'shot12'; T.bus = 5; a, e = start(s), stop(s); L = e - a; T.put(low(thud(38, 1.4, 153), 140), f(s, 9), -15); T.put(low(noise(L, 40, 300, -4, 154), 120) * fades(L, .5, .6), a, -34); T.put(pad(L + 1.4, (D2, A2, D3, FS3, A3), 48, 1500, 1.0, 1.2), a, -16); T.put(choir(L + 1., (D3, A3, D4, FS4), 49, 1.5, 1.2) * env(L + 1., (0, .6), (2.4, .9), (3.6, 1.5), (L + 1., .6)), a, -21)
for b, fr, p in ((14, A4, .3), (30, D5, -.4), (46, FS5, .5), (62, A5, -.1), (74, D5 * 2, .2)): T.wet(bell(fr, 3.), f(s, b), -35, p, 0, length=4., bright=7000, seed=13)
qd = lambda when, fr, g=-38: T.put(low(tone(fr, .22), 3000) + noise(.22, 400, 2800, -1, 155) * .08, when, g, .2); qd(f(s, 22), 2525); qd(f(s, 58), 2475); T.put(noise(1.3, 900, 9000, -2, 156) * env(1.3, (0, 0), (1.0, 1), (1.3, .5)), f(s, 72), -31)
# ---------------------------------------------------------------- 13  the starship comes down (felt through the ground, not heard)
s = 'shot13'; T.bus = 4; a, e = start(s), stop(s); L = e - a; w = env(L, (0, 0), (.6, .25), (2.4, .7), (3.6, 1.), (L - .2, .9), (L, .3)); T.put(low(fire(L, 170).mean(0), 480) * w, a, -13); T.put(np.sin(2 * np.pi * np.cumsum(env(L, (0, 52), (L, 34))) / SR) * w, a, -21); T.put(pad(L + .4, (B3 / 4, FS3 / 2, B3 / 2, D3, FS3), 171, 1900, .6, .5), a, -13); T.put(choir(L + .4, (D3, FS3, B3, D4), 172, 1., .6), a, -17); qd(f(s, 30), 2525, -39); qd(f(s, 70), 2475, -39)
hit(f(s, 14), -18, B3 / 8); r = np.random.default_rng(10); n = 700; T.put(scatter_of(noise(.006, 2500, 14000, 0, 173) * np.exp(-t_(.006) * 600), r.random(n) ** .6 * 2.1, r.uniform(-18, 0, n), 2.2, r.uniform(-1, 1, n)) * env(2.2, (0, 0), (1.5, 1), (2.2, .2)), f(s, 62), -25); T.put(low(noise(1.4, 60, 3500, -3, 174), 1500) * env(1.4, (0, 0), (.85, 1), (1.4, .1)), f(s, 82), -20)
# ---------------------------------------------------------------- 14-16  the astronaut: only what is heard inside the helmet
T.bus = 13; a, e = start('shot14'), stop('shot16'); L = e - a + .4; w = fades(L, 1., .5); T.put(low(noise(L, 50, 400, -4, 80), 180) * w, a, -36); T.put(np.sin(2 * np.pi * 98 * t_(L)) * w, a, -48)
for sh, b, inn, s, g in (('shot14', 8, True, 1.5, -26), ('shot14', 50, False, 1.6, -27), ('shot14', 88, True, 1.2, -27), ('shot15', 22, False, 1.7, -26), ('shot15', 62, True, 1.4, -25), ('shot15', 93, False, .9, -27), ('shot16', 20, True, .9, -25), ('shot16', 42, False, .6, -24), ('shot16', 52, True, .55, -23), ('shot16', 62, False, .8, -20), ('shot16', 82, True, 1.2, -27)): T.put(low(breath(s, inn, 90 + b % 7), 3000), f(sh, b), g)
for k in range(9): b = f('shot14', 20) + k * .98; T.put(low(thud(46, .3, 95), 120), b, -28 + .7 * k); T.put(low(thud(42, .3, 96), 110), b + .22, -31 + .7 * k)               # his heart
r = np.random.default_rng(11); n = 120; T.put(np.array([low(q, 700) for q in scatter_of(noise(.012, 200, 3000, -2, 97) * np.exp(-t_(.012) * 300), np.sort(r.random(n)) * 1.2, r.uniform(-14, 0, n), 1.4, r.uniform(-.2, .2, n))]), f('shot14', 42), -16); T.put(low(thud(70, .3, 98), 260), f('shot14', 61), -21)
T.put(pad(4.9, (D1, D2, A2), 180, 500, 1.6, 1.0), start('shot14'), -17); T.put(pad(6.4, (D2, A2, D3, FS3), 181, 900, 1.6, .9) * env(6.4, (0, .5), (3.6, .9), (5.0, 1.3), (6.4, .8)), start('shot15') - .2, -17); T.wet(bell(A3, 4.), f('shot15', 50), -31, .2, -2, length=3.); T.wet(bell(D5, 4.), f('shot15', 56), -35, .3, -1, length=4.); qd(f('shot15', 8), 2525, -42); qd(f('shot15', 80), 2475, -42)
for b in (46, 78): T.put(low(thud(44, .9, 95), 160), f('shot16', b), -16)
T.put(low(whoosh(1.2, .6, 100, 420, 96), 380), f('shot16', 64) - .6, -19); q = stop('shot16') - f('shot16', 60) + .3; T.put(riser(q, 160, 1800, 182), f('shot16', 60), -31)
# ---------------------------------------------------------------- 17  home
T.bus = 5; a = start('shot17'); e = END_PICTURE / FPS; L = TOTAL / FPS - a - .3; T.put(pad(L, (D2, A2, D3, FS3, A3, D4), 28, 1500, 1.4, 3.2) * env(L, (0, .8), (3.8, 1.), (4.6, 1.6), (7.5, 1.3), (L, .5)), a - .5, -16); T.put(choir(L, (D3, A3, D4, FS4, A4), 183, 2.2, 3.4) * env(L, (0, .4), (3.6, .8), (4.6, 1.5), (L, .5)), a - .4, -20); T.put(whoosh(2.4, 1.0, 90, 500, 184), a + .3, -24, np.linspace(-.6, .3, n_(2.4)))
title = f('shot17', 104); T.wet(boom(4.5, D1, .12), title, -12, 0., -7, length=4.5, bright=1000, seed=15); T.wet(bell(D4, 5.), title, -28, 0, -1, length=5.); T.wet(bell(A4, 5.), title + .12, -32, .3, -1, length=5.); T.wet(bell(D5, 5.), title + 2.0, -35, -.2, 0, length=5.)
X_ = np.fft.rfft(T.x); fr = np.fft.rfftfreq(T.x.shape[1], 1 / SR); T.x = np.fft.irfft(X_ * (1 - .42 / (1 + (fr / 115) ** 4)) * (1 + .35 / (1 + (1800 / np.maximum(fr, 1)) ** 4)), T.x.shape[1])                         # small speakers have no floor to shake: less of what they cannot play
x = T.save(sys.argv[1], -1.2, -19.5); print('SOUND', round(TOTAL / FPS, 2), 's  peak', round(20 * np.log10(np.abs(x).max()), 1), 'dB')
from edit import SEG
for nm, p, q, k, m in SEG: y = x[:, n_(k / FPS):n_((k + q - p + 1) / FPS)]; S_ = np.abs(np.fft.rfft(y.mean(0))) ** 2; fr = np.fft.rfftfreq(y.shape[1], 1 / SR); tot = S_.sum(); print(f'{nm} level {10 * np.log10((y ** 2).mean()):6.1f} dB  peak {20 * np.log10(np.abs(y).max()):5.1f}  <150 {S_[fr < 150].sum() / tot:.2f}  150-2k {S_[(fr >= 150) & (fr < 2000)].sum() / tot:.2f}  >2k {S_[fr >= 2000].sum() / tot:.3f}')
