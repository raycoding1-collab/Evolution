"""Puts rendered frames, dissolves, title, grain and sound together, in the order given by edit.py.
python3 assemble.py framesdir sound.wav out.mp4 [width] [first last]     (first/last: only that stretch of the film, without sound)
env CRF=12: a master for deliver.sh, which makes the file of the right size
env DRAFT=1: a shot or frame that is not there yet is replaced by the nearest one, or by grey"""
import sys, os, subprocess, glob, numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from edit import SEG, LEAD, FADE_IN, FADE_OUT, END_PICTURE, TOTAL, TITLE, FPS
FR, SND, OUT = sys.argv[1:4]; W = int(sys.argv[4]) if len(sys.argv) > 4 else 1920; H = int(round(W * 804 / 1920 / 2)) * 2; BH = int(round(W * 9 / 16 / 2)) * 2; A, B = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (0, TOTAL); DRAFT = os.environ.get('DRAFT') == '1'
rng = np.random.default_rng(1); grain = [rng.normal(0, 1, (H, W)).astype(np.float32) for _ in range(7)]; grain = [(g + np.roll(g, 1, 0) + np.roll(g, 1, 1) + np.roll(g, (1, 1), (0, 1))) / 2 for g in grain]
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); vig = 1 - .16 * np.clip(((xx / W - .5) ** 2 * 2.6 + (yy / H - .5) ** 2 * 1.2), 0, 1) ** 1.2 * 1.6
soft = lambda x: (lambda u: u * u * (3 - 2 * u))(min(1., max(0., x)))
FONT = lambda name, px: ImageFont.truetype(f'/usr/share/fonts/opentype/inter/{name}.otf', max(6, int(round(px * W / 1920))))


def load(s, k):
    p = f'{FR}/{s}/{k:04d}.jpg'
    if not os.path.exists(p):
        if not DRAFT: raise SystemExit(f'missing {p}')
        have = sorted(glob.glob(f'{FR}/{s}/*.jpg'), key=lambda q: abs(int(os.path.basename(q)[:4]) - k))
        if not have: return np.full((H, W, 3), .18, np.float32)
        p = have[0]
    im = Image.open(p).convert('RGB'); return np.asarray(im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS), np.float32) / 255


def finish(x, n):
    """Light bloom round the brightest parts, soft vignette, fine film grain that fades in the highlights."""
    s = Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8)).resize((W // 8, H // 8), Image.BOX); g = np.clip(np.asarray(s, np.float32) / 255 - .72, 0, 1) * 1.6
    b = np.asarray(Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(W / 8 * .018)).resize((W, H), Image.BICUBIC), np.float32) / 255
    x = 1 - (1 - np.clip(x, 0, 1)) * (1 - .35 * b); l = x.mean(2, keepdims=True); return x * vig[..., None] + grain[n % 7][..., None] * .0125 * (1 - l * .6)


def lettering(text, font, cx, y, gap, h=H):
    """Text set letter by letter with wide, even gaps; returns a mask."""
    k = 4; font = font.font_variant(size=font.size * k); im = Image.new('L', (W * k, h * k)); d = ImageDraw.Draw(im); w = [d.textlength(c, font=font) for c in text]; g = gap * W / 1920 * k; x = cx * W * k - (sum(w) + g * (len(text) - 1)) / 2
    for c, a in zip(text, w): d.text((round(x), round(y * h * k)), c, font=font, fill=255, anchor='ls'); x += a + g
    return np.asarray(im.resize((W, h), Image.BOX), np.float32)[..., None] / 255                    # drawn four times too big, so slow movement stays even


def title(x, n):
    """The name of the film comes up letter by letter from the middle, as light."""
    k = n - TITLE
    if k < 0: return x
    m = lettering('EVOLUTION', FONT('Inter-Light', 84), .5, .575, 46 + 9 * soft(k / 170)); u = np.abs(xx / W - .5)[..., None] * 2; a = np.clip((k / 24. - u * 1.1) / 1.0, 0, 1); a = a * a * (3 - 2 * a); g = np.asarray(Image.fromarray((m[..., 0] * a[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(W * .006)), np.float32)[..., None] / 255
    return 1 - (1 - x) * (1 - m * a * .93) * (1 - g * .22)


CREDITS = [(.44, 'Inter-Light', 25, 'Modelled, animated and rendered in Blender. Every sound made from scratch.'), (.535, 'Inter-Light', 20, 'The data used in this project was obtained from mocap.cs.cmu.edu.'), (.575, 'Inter-Light', 20, 'The database was created with funding from NSF EIA-0196217.')]
def credits(k): m = sum(lettering(t, FONT(f, px), .5, y, .6, BH) for y, f, px, t in CREDITS); return m * .72 * soft(k / 16) * soft((TOTAL - END_PICTURE - k) / 18)


def melt(p, q, t, m):
    """From one picture to the next. In the longer ones the old thing sinks into the haze before the new one comes out of it, so the two never lie on top of each other."""
    p, q = p ** 2.2, q ** 2.2; a = soft(t); mix = p * (1 - a) + q * a
    if m < 5: return mix ** (1 / 2.2)
    u, v = soft(1 - t * 1.55), soft(1 - (1 - t) * 1.55); s = [np.asarray(Image.fromarray(mix[..., c]).resize((19, 8), Image.BOX).resize((W, H), Image.BICUBIC), np.float32) for c in range(3)]
    return np.clip(p * u + q * v + np.dstack(s) * (1 - u - v), 0, 1) ** (1 / 2.2)


def picture(n):
    """The film's picture number n, before finishing: None is black."""
    here = [(s, a + n - k, k, m) for s, a, b, k, m in SEG if k <= n < k + b - a + 1]
    if not here: return None
    if len(here) == 1: x = load(*here[0][:2])
    else: (s, f, _, _), (s2, f2, k, m) = here; x = melt(load(s, f), load(s2, f2), (n - k + 1) / (m + 1), m)
    return title(x, n)


if __name__ == '__main__':
    snd = ['-i', SND, '-c:a', 'aac', '-b:a', '256k'] if (A, B) == (0, TOTAL) and SND != '-' else []
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{BH}', '-r', str(FPS), '-i', '-', *snd, '-c:v', 'libx264', '-preset', 'slow', '-crf', os.environ.get('CRF', '17' if W > 1300 else '20'), '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE); pad = (BH - H) // 2
    for n in range(A, B):
        f = np.zeros((BH, W, 3), np.uint8); x = picture(n)
        if x is not None: v = soft((n - LEAD + 1) / FADE_IN) * soft((END_PICTURE - n) / FADE_OUT); f[pad:pad + H] = (np.clip(finish(x, n) * v, 0, 1) * 255 + .5).astype(np.uint8)
        elif n >= END_PICTURE: f[:] = (np.repeat(credits(n - END_PICTURE), 3, 2) * 255 + .5).astype(np.uint8)
        ff.stdin.write(f.tobytes())
    ff.stdin.close(); assert ff.wait() == 0; print('MOVIE', B - A, 'frames', round((B - A) / FPS, 2), 's', round(os.path.getsize(OUT) / 1e6, 1), 'MB')
