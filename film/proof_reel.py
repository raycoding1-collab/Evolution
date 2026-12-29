"""Sound for the proof reel.   python3 proof_reel.py out.wav   (frames: shot02 108, shot03 67, shot06 to 87 + shot07 84 with 2 shared, shot16 frames 8-95)"""
import sys, numpy as np
from sound import *
F = 1 / 24.; G = .5                                         # half a second of black between the parts
a2 = .4; a3 = a2 + 108 * F; e3 = a3 + 67 * F; a6 = e3 + G; a7 = a6 + 85 * F; e7 = a7 + 84 * F; a16 = e7 + G - 7 * F; e16 = a16 + 95 * F; END = e16 + .8; T = Track(END)
f = lambda a, k: a + (k - 1) * F
# ---- the hunter: dawn wind, his breath, the throw
T.bus = 9
L = e3 - a2 + .3; e = env(L, (0, 0), (.8, 1), (L - .25, 1), (L, 0)); T.put(wind(L, 1) * e, a2, -25, -.2); T.put(wind(L, 21, 300) * e, a2, -26, .3); T.put(grass(L, 2) * e, a2, -36, .1)
T.put(breath(1.6, True, 10), f(a2, 8), -29); T.put(breath(1.9, False, 14), f(a2, 48), -28); T.put(breath(1.0, True, 15), f(a2, 90), -27)
p = pad(L + .3, (D2, A2, D3), 11, 700, 1.8, .5) * env(L + .3, (0, .5), (4.4, .8), (5.6, 1.3), (L, .5), (L + .3, .0)); T.put(p, a2, -19)
T.put(thud(48, .8), f(a3, 24), -18, -.1); T.put(noise(.5, 700, 6000, -3, 31) * env(.5, (0, 0), (.05, 1), (.5, 0)), f(a3, 24), -33, -.1); T.wet(whoosh(1.6, .8, 160, 1500, 6), f(a3, 36) - .8, -13, np.linspace(-.5, .7, n_(1.6)), -12); T.put(breath(.45, False, 16), f(a3, 34), -20)
T.put(low(whoosh(1.4, .4, 90, 420, 17), 500), f(a3, 37), -15, .6)
# ---- arrow over the siege
T.bus = 3
L = a7 - a6 + .5; e = env(L, (0, 0), (.12, 1), (62 * F, 1), (L, .15)); r = sweep(noise(L, 200, 14000, -2, 40), 900 + 500 * slow(L, 5, 41), 1.) * e; T.put(r, a6, -19); hiss = sweep(noise(L, 1500, 15000, -1, 42), 4200 + 900 * np.sin(2 * np.pi * 7.5 * t_(L)), 2.4) * e; T.put(hiss, a6, -20, .15 * np.sin(2 * np.pi * 2. * t_(L)))
T.wet(crowd(L, 9) * e * env(L, (0, .75), (1.2, 1), (L, .6)), a6, -27, 0., -5, length=2.6, bright=3000)
for k, b in enumerate((2, 14, 26, 38, 44, 50, 56)): T.wet(drum(82 if k % 3 else 68, 50 + k), f(a6, b), -21, (-1) ** k * .25, -8, length=2.4, bright=2500)
for k in range(16): q = R.random(); T.put(whoosh(.5, .25, 900, 3800, 60 + k, 1.6), a6 + .1 + 2.3 * q, -33 + 5 * R.random(), R.uniform(-.9, .9))
T.put(pad(L + 1, (D2, F2, A2, D3), 18, 900, .4, .8), a6, -21)
T.wet(boom(4., 44, 1.), f(a6, 62), -11, 0., -9, length=4., bright=1800, seed=3); T.put(low(noise(1.9, 30, 900, -4, 44), 260) * env(1.9, (0, 0), (.25, 1), (1.2, .8), (1.9, 0)), f(a6, 66), -13)      # inside the smoke everything is muffled
# ---- cannonball over the sea
T.bus = 3
L = e7 - a7; o = env(L, (0, .05), (4 * F, .1), (10 * F, 1), (L - .06, 1), (L, 0)); T.put(sweep(noise(L, 150, 12000, -1, 70), 260 + 500 * env(L, (0, 0), (.4, 1), (L, 1.7)), .9) * o, a7, -13); T.put(sea(L, 12) * o, a7, -19, -.2); T.put(sea(L, 22) * o, a7, -20, .4); T.put(wind(L, 25, 600) * o, a7, -25)
t = t_(L); T.put(np.sin(2 * np.pi * np.cumsum(118 - 26 * t / L) / SR) * (.6 + .4 * np.sin(2 * np.pi * 9 * t)) * o * env(L, (0, 0), (.6, 1), (L, 1)), a7, -27)          # the ball's own low hum
for k, (b, pan) in enumerate(((8, -.6), (14, .7), (18, .1), (23, .15), (27, .1), (30, -.6), (33, .2), (40, .2), (44, .2), (47, .7), (52, .25), (58, -.7))): T.wet(low(boom(2.6, 40 + 3 * (k % 4), .5), 700 if abs(pan) > .5 else 1500), f(a7, b) + .10, -27 if abs(pan) > .5 else -21, pan, -5, length=3., bright=1400, seed=20 + k)
T.put(creak(1.1, 150, 13), f(a7, 40), -33, .2); T.put(creak(.9, 110, 23), f(a7, 62), -30, .1); T.put(pad(L + .2, (A1, D2, A2, D3, F3), 19, 1100, .5, .3), a7, -19)
T.put(noise(.10, 300, 9000, -3, 71) * env(.10, (0, 0), (.09, 1), (.1, 0)), e7 - .10, -14)
# ---- the astronaut: no air, so only what he hears inside the helmet
T.bus = 14
s16 = a16 + 7 * F; L = END - s16; T.put(low(noise(L, 50, 400, -4, 80), 180) * env(L, (0, 0), (.3, 1), (L - .8, 1), (L, 0)), s16, -34); T.put(np.sin(2 * np.pi * 98 * t_(L)) * env(L, (0, 0), (.3, 1), (L - .8, 1), (L, 0)), s16, -45)
for k, (b, inn, s, g) in enumerate(((9, True, 1.3, -25), (32, False, 1.0, -24), (50, True, .7, -23), (62, False, .8, -20), (82, True, 1.3, -26))): T.put(low(breath(s, inn, 90 + k), 3000), f(a16, b), g)
for b in (46, 78): T.put(low(thud(44, .9, 95), 160), f(a16, b), -16)
T.put(low(whoosh(1.2, .6, 100, 420, 96), 380), f(a16, 64) - .6, -19); T.put(tone(1320, .09), f(a16, 20), -40, .3); T.put(tone(1320, .09), f(a16, 23), -41, .3)
T.put(pad(L, (D2, A2, D3, E3, A3, D4), 28, 1500, 2.2, 1.4) * env(L, (0, .5), (62 * F, .8), (78 * F, 1.5), (L, 1.2)), s16, -17)
x = T.save(sys.argv[1], -1.5, -20.); print('SOUND', round(END, 2), 's  peak', round(20 * np.log10(np.abs(x).max()), 1), 'dB')
for n, a, b in (('hunter', a2, e3), ('arrow', a6, f(a6, 61)), ('gun', f(a6, 62), a7), ('sea', a7 + .4, e7), ('astronaut', a16, e16)): s = x[:, n_(a):n_(b)]; S_ = np.abs(np.fft.rfft(s.mean(0))) ** 2; q = np.fft.rfftfreq(s.shape[1], 1 / SR); tot = S_.sum(); print(f'{n:10s} level {10 * np.log10((s ** 2).mean()):6.1f} dB  peak {20 * np.log10(np.abs(s).max()):5.1f}  low<150 {S_[q < 150].sum() / tot:.2f} mid {S_[(q >= 150) & (q < 2000)].sum() / tot:.2f} high {S_[q >= 2000].sum() / tot:.3f}')
