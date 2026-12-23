"""Waveform + log-frequency spectrogram sheets as PNG (PIL only)."""
from dsp import *
from PIL import Image, ImageDraw
def cmap(v): v = np.clip(v, 0, 1); return np.stack([np.clip(v * 2.2 - .5, 0, 1), np.clip(v * 1.9 - .75, 0, 1) ** 1.2, np.clip(np.sin(v * np.pi) * .75 + (v > .85) * (v - .85) * 5, 0, 1)], -1)
def tile(x, name, w=460, h=300, sec=None):
    m = x if x.ndim == 1 else x.mean(1); sec = sec or len(m) / SR; m = pad(m, N(sec)); im = Image.new('RGB', (w, h), (14, 18, 24)); d = ImageDraw.Draw(im); wh = 90; e = np.linspace(0, len(m), w + 1).astype(int)
    for i in range(w):
        s = m[e[i]:max(e[i] + 1, e[i + 1])]; d.line([i, 16 + wh / 2 - s.max() * wh / 2, i, 16 + wh / 2 - s.min() * wh / 2], fill=(110, 215, 235))
    nf = 1024 if sec < 3 else 4096; hop = max(16, len(m) // w); f, t, Z = S.stft(m, SR, nperseg=nf, noverlap=nf - min(hop, nf - 1), boundary='zeros'); Z = 20 * np.log10(np.abs(Z) + 1e-9); Z -= Z.max(); hh = h - wh - 20
    fy = np.geomspace(20000, 30, hh); Y = Z[np.clip(np.searchsorted(f, fy), 0, len(f) - 1)]; Y = Y[:, np.linspace(0, Y.shape[1] - 1, w).astype(int)]; im.paste(Image.fromarray((cmap(Y / 80 + 1) * 255).astype(np.uint8)), (0, wh + 20))
    for fr in (100, 1000, 10000): y = wh + 20 + np.argmin(abs(fy - fr)); d.line([0, y, 5, y], fill=(255, 255, 255)); d.text((7, y - 5), str(fr), fill=(200, 200, 200))
    d.text((4, 2), f'{name}  {sec:.2f}s  pk {np.abs(x).max():.2f}  crest {crest(x):.1f}  L {loud(x):.1f}  att {attack_ms(x):.2f}ms  cen {centroid(x):.0f}', fill=(255, 220, 150)); return im
def sheet(path, items, cols=4, **k):
    t = [tile(x, n, **k) for n, x in items]; w, h = t[0].size; im = Image.new('RGB', (cols * (w + 6), -(-len(t) // cols) * (h + 6)), (0, 0, 0))
    for i, a in enumerate(t): im.paste(a, (i % cols * (w + 6), i // cols * (h + 6)))
    im.save(path)
