"""Every sound in the film is made here from noise and simple tones; no recordings.   48 kHz stereo."""
import numpy as np, wave
SR = 48000; R = np.random.default_rng(2024)
n_ = lambda s: int(round(s * SR)); t_ = lambda s: np.arange(n_(s)) / SR; db = lambda x: 10 ** (x / 20)


def noise(s, lo=20, hi=20000, tilt=0., seed=None):
    """Noise limited to a band; tilt in dB per octave (-3 pink, -6 brown)."""
    r = np.random.default_rng(seed) if seed is not None else R; n = n_(s); m = 1 << int(np.ceil(np.log2(max(n, 64)))); f = np.fft.rfftfreq(m, 1 / SR); X = r.normal(size=len(f)) + 1j * r.normal(size=len(f)); g = np.where(f > 0, (np.maximum(f, 1) / 1000) ** (tilt / 6.02), 0) / (1 + (lo / np.maximum(f, 1)) ** 6) / (1 + (f / hi) ** 6); x = np.fft.irfft(X * g, m)[:n]; return x / (np.sqrt(np.mean(x ** 2)) + 1e-9)


def slow(s, rate, seed=None, lo=0., hi=1.):
    """A wandering curve, for gusts and swells."""
    r = np.random.default_rng(seed) if seed is not None else R; k = int(s * rate) + 4; y = r.random(k); x = np.linspace(0, k - 3.001, n_(s)); i = x.astype(int); f = x - i; f = f * f * (3 - 2 * f); return lo + (hi - lo) * (y[i] * (1 - f) + y[i + 1] * f)


def env(s, *pts):
    """Curve through (time, level) points with soft corners."""
    p = np.array(pts, float); return np.interp(t_(s), p[:, 0], p[:, 1])


def sweep(x, fc, q=1.2):
    """Band that moves: fc in Hz for every sample (state variable filter, in blocks)."""
    from numpy.fft import rfft, irfft
    B = 1024; w = np.hanning(2 * B + 1)[:-1]; y = np.zeros(len(x) + 2 * B); f = np.fft.rfftfreq(2 * B, 1 / SR); X = np.r_[x, np.zeros(2 * B)]
    for a in range(0, len(x), B): c = fc[min(a + B, len(fc) - 1)]; y[a:a + 2 * B] += irfft(rfft(X[a:a + 2 * B] * w) * np.exp(-(np.log2(np.maximum(f, 1) / c) * q) ** 2), 2 * B)
    return y[:len(x)]


def low(x, fc):
    X = np.fft.rfft(x, len(x) * 2); f = np.fft.rfftfreq(len(x) * 2, 1 / SR); return np.fft.irfft(X / (1 + (f / fc) ** 4), len(x) * 2)[:len(x)]


def room(x, length=2.2, bright=5000, seed=1, pre=.02):
    """Echo of a big open place."""
    out = []
    for c in (0, 1): h = noise(length, 40, bright, -3, seed * 10 + c) * np.exp(-t_(length) * 6.9 / length); h = np.r_[np.zeros(n_(pre)), h]; h /= np.sqrt((h ** 2).sum()); m = len(x) + len(h); k = 1 << int(np.ceil(np.log2(m))); out.append(np.fft.irfft(np.fft.rfft(x, k) * np.fft.rfft(h, k), k)[:m])
    return np.array(out)


class Track:
    def __init__(s, length): s.bus = 0.; s.x = np.zeros((2, n_(length + 6))); s.len = length
    def put(s, x, at=0., gain=0., pan=0.):
        """gain in dB; pan -1 left to 1 right, a number or a curve."""
        x = np.asarray(x); a = max(0, n_(at)); skip = max(0, -n_(at)); m = min(x.shape[-1] - skip, s.x.shape[1] - a)
        if m <= 0: return
        if x.ndim == 1: p = (np.broadcast_to(pan, x.shape) + 1) * np.pi / 4; x = np.array([x * np.cos(p), x * np.sin(p)]) * 1.0
        s.x[:, a:a + m] += x[:, skip:skip + m] * db(gain + s.bus)
    def wet(s, x, at, gain, pan=0., amount=-8, **k): s.put(x, at, gain, pan); s.put(room(x if x.ndim == 1 else x.mean(0), **k), at, gain + amount)
    def save(s, p, peak=-1.5, loud=None):
        x = s.x[:, :n_(s.len)]; f = np.fft.rfftfreq(x.shape[1], 1 / SR); x = np.fft.irfft(np.fft.rfft(x) * (1 / (1 + (24 / np.maximum(f, 1)) ** 6)), x.shape[1]); r = np.sqrt((x ** 2).mean()); x = x * (db(loud) / r if loud else 1.); x = np.tanh(x * .9) / .9; x *= min(1., db(peak) / np.abs(x).max()); w = wave.open(p, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x.T, -1, 1) * 32767).astype('<i2').tobytes()); w.close(); return x


# ------------------------------------------------------------------ things that make a sound
def wind(s, seed=1, f=420, gust=.6): g = slow(s, 1.1, seed, 1 - gust, 1.); return sweep(noise(s, 60, 6000, -3, seed), f * (.55 + g * .9), .8) * g * 2.2
def grass(s, seed=2): g = slow(s, 2.2, seed) ** 1.6; return noise(s, 2500, 11000, -2, seed) * g * (.6 + .4 * slow(s, 14, seed + 1))
def boom(s=3.5, f=46, crack=1.): t = t_(s); return (np.sin(2 * np.pi * (f * t + 34 * (1 - np.exp(-t * 16)) / 16 * 2.4)) * np.exp(-t * 3.0) * .75 + noise(s, 70, 900, -2, 3) * np.exp(-t * 3.6) * .55 + noise(s, 700, 9000, -3, 4) * np.exp(-t * 24) * 1.0 * crack + noise(s, 180, 3000, -3, 5) * np.exp(-t * 2.0) * .30) * np.minimum(1, t * 900)
def whoosh(s, peak, f0, f1, seed=6, sharp=2.2): t = t_(s); e = np.exp(-((t - peak) / (s * .16)) ** 2 * sharp); return sweep(noise(s, 80, 12000, -2, seed), f0 + (f1 - f0) * e, 1.1) * e * 2.4
def thud(f=60, s=.6, seed=7): t = t_(s); return np.sin(2 * np.pi * (f * t + 3 * (1 - np.exp(-t * 30)))) * np.exp(-t * 11) + noise(s, 80, 700, -4, seed) * np.exp(-t * 20) * .5
def drum(f=64, seed=8): s = 1.6; t = t_(s); return (np.sin(2 * np.pi * (f * t + 2.2 * (1 - np.exp(-t * 22)))) * np.exp(-t * 4.5) + np.sin(2 * np.pi * f * 1.59 * t) * np.exp(-t * 8) * .35 + noise(s, 200, 3500, -4, seed) * np.exp(-t * 38) * .5) * np.minimum(1, t * 700)
def crowd(s, seed=9):
    """An army shouting far off: many wavering vowels through a few throats' worth of formants."""
    x = np.zeros(n_(s)); r = np.random.default_rng(seed); t = t_(s)
    for k in range(70):
        f = r.uniform(95, 260) * (1 + .05 * np.cumsum(slow(s, 5, seed * 100 + k, -1, 1)) / SR * 5); ph = 2 * np.pi * np.cumsum(f) / SR; v = np.zeros_like(t); F = r.uniform(420, 900), r.uniform(1000, 1700)
        for h in range(1, 13): a = sum(np.exp(-((h * f.mean() - q) / (90 + .06 * q)) ** 2) for q in F) + .05; v += np.sin(ph * h + r.random() * 6) * a / h ** .3
        x += v * slow(s, 1.7, seed * 200 + k) ** 3
    x += noise(s, 300, 2500, -4, seed) * x.std() * .8; return x / (np.sqrt(np.mean(x ** 2)) + 1e-9)
def breath(s=1.7, inhale=True, seed=10): t = t_(s); e = np.sin(np.pi * np.clip(t / s, 0, 1)) ** (1.3 if inhale else .8) * (1 if inhale else np.exp(-t * 1.0)); return (sweep(noise(s, 200, 9000, -3, seed), (900 + 900 * t / s) if inhale else (1300 - 600 * t / s), 1.) + .5 * sweep(noise(s, 200, 9000, -3, seed + 1), np.full(len(t), 2600.), 1.6)) * e
def pad(s, notes, seed=11, bright=1200, att=1.2, rel=1.5):
    """Slow strings: detuned saws, heavily softened."""
    t = t_(s); x = np.zeros((2, len(t))); r = np.random.default_rng(seed)
    for f in notes:
        for k in range(6): d = f * 2 ** (r.normal(0, 5) / 1200); ph = d * t + r.random() + .0009 * d * np.sin(2 * np.pi * (4.2 + r.random()) * t + r.random() * 6) / 5; w = sum(np.sin(2 * np.pi * h * ph) / h * np.exp(-h * d / bright) for h in range(1, 14)); p = r.random() * np.pi / 2; x += w * np.array([[np.cos(p)], [np.sin(p)]]) * (110 / f) ** .3
    return x / len(notes) / 5 * np.minimum(1, t / att) ** 1.4 * np.clip((s - t) / rel, 0, 1) ** 1.2
def sea(s, seed=12): g = slow(s, .8, seed, .45, 1.); return low(noise(s, 40, 5000, -4, seed), 900) * g + noise(s, 1500, 9000, -3, seed + 1) * slow(s, 1.3, seed + 2) ** 3 * .6
def creak(s=1.1, f=140, seed=13): t = t_(s); r = np.random.default_rng(seed); ph = np.cumsum(f * (1 + .5 * slow(s, 6, seed)) * .22) / SR; p = np.diff(np.floor(ph), prepend=0) > 0; y = np.zeros(len(t)); y[p] = 1; h = np.exp(-t_(.05) * 120) * np.sin(2 * np.pi * 620 * t_(.05)) + .6 * np.exp(-t_(.05) * 90) * np.sin(2 * np.pi * 1130 * t_(.05)); return np.convolve(y, h)[:len(t)] * np.sin(np.pi * t / s) * r.uniform(.8, 1.)
def tone(f, s=.12): t = t_(s); return np.sin(2 * np.pi * f * t) * np.minimum(1, np.minimum(t, s - t) * 200)
D1, A1, D2, F2, A2, C3, D3, E3, F3, A3, D4, E4, FS4, A4 = 36.71, 55., 73.42, 87.31, 110., 130.81, 146.83, 164.81, 174.61, 220., 293.66, 329.63, 369.99, 440.
