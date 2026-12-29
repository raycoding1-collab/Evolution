"""Puts rendered frames, dissolves, grain and sound together.   python3 assemble.py framesdir sound.wav out.mp4 [width]"""
import sys, os, subprocess, numpy as np
from PIL import Image
FR, SND, OUT = sys.argv[1:4]; W = int(sys.argv[4]) if len(sys.argv) > 4 else 1920; H = int(round(W * 804 / 1920 / 2)) * 2; BH = int(round(W * 9 / 16 / 2)) * 2
# shot06 after 87 leaves the smoke on the far side, so the change happens in 86-87, where nothing but smoke is in frame
# (shot, first, last) in order; ('black', frames); ('mix', shot a, first a, shot b, first b, frames)
EDIT = [('black', 9.6), ('shot02', 1, 108), ('shot03', 1, 67), ('black', 12), ('shot06', 1, 85), ('mix', 'shot06', 86, 'shot07', 1, 2), ('shot07', 3, 84), ('black', 12), ('shot16', 8, 95), ('black', 19)]
rng = np.random.default_rng(1); grain = [rng.normal(0, 1, (H // 1, W // 1)).astype(np.float32) for _ in range(7)]; grain = [(g + np.roll(g, 1, 0) + np.roll(g, 1, 1) + np.roll(g, (1, 1), (0, 1))) / 2 for g in grain]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); vig = 1 - .16 * np.clip(((xx / W - .5) ** 2 * 2.6 + (yy / H - .5) ** 2 * 1.2), 0, 1) ** 1.2 * 1.6


def load(s, k):
    p = f'{FR}/{s}/{k:04d}.jpg'
    if not os.path.exists(p): raise SystemExit(f'missing {p}')
    im = Image.open(p).convert('RGB'); return np.asarray(im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS), np.float32) / 255


def finish(x, n):
    """Light bloom round the brightest parts, soft vignette, fine film grain that fades in the highlights."""
    s = Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8)).resize((W // 8, H // 8), Image.BOX); g = np.asarray(s, np.float32) / 255; g = np.clip(g - .72, 0, 1) * 1.6
    from PIL import ImageFilter
    b = np.asarray(Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(W / 8 * .018)).resize((W, H), Image.BICUBIC), np.float32) / 255
    x = 1 - (1 - np.clip(x, 0, 1)) * (1 - .35 * b); l = x.mean(2, keepdims=True); x = x * vig[..., None] + grain[n % 7][..., None] * .0125 * (1 - l * .6); return x


ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{BH}', '-r', '24', '-i', '-', '-i', SND, '-c:v', 'libx264', '-preset', 'slow', '-crf', '17' if W > 1300 else '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-c:a', 'aac', '-b:a', '256k', '-shortest', OUT], stdin=subprocess.PIPE)
n = 0; pad = (BH - H) // 2
def put(x):
    global n
    f = np.zeros((BH, W, 3), np.uint8)
    if x is not None: f[pad:pad + H] = (np.clip(finish(x, n), 0, 1) * 255 + .5).astype(np.uint8)
    ff.stdin.write(f.tobytes()); n += 1
due = 0.
for e in EDIT:
    if e[0] == 'black':
        due += e[1]
        while n < round(due): put(None)
        continue
    if e[0] == 'mix':
        for k in range(e[5]): a = (k + 1) / (e[5] + 1); a = a * a * (3 - 2 * a); put((load(e[1], e[2] + k) ** 2.2 * (1 - a) + load(e[3], e[4] + k) ** 2.2 * a) ** (1 / 2.2))
        due = n; continue
    for k in range(e[1], e[2] + 1): put(load(e[0], k))
    due = n
ff.stdin.close(); ff.wait(); print('MOVIE', n, 'frames', round(n / 24, 2), 's', round(os.path.getsize(OUT) / 1e6, 1), 'MB')
