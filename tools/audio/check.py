"""Analyse offline engine renders (shots/audio/*.f32) : loudness by window, peaks, clipping, spectrogram sheet."""
import sys, glob, os
from plot import *
D = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../shots/audio')) + '/'
def L(x): p = (kweight(x) ** 2).sum(1).mean(); return -.691 + 10 * np.log10(p + 1e-12)
def load(n): return np.fromfile(D + n + '.f32', '<f4').reshape(-1, 2).astype(float)
if __name__ == '__main__':
    it = []
    for n in sys.argv[1:] or ['fight', 'gun_yard', 'gun_tunnel', 'gun_warehouse', 'gun_hut', 'walk', 'music']:
        x = load(n); w = 1. if n == 'fight' else 4 if n == 'walk' else 8 if n == 'music' else .5; print(f'{n:14s} peak {np.abs(x).max():.3f} ({todb(np.abs(x).max()):.1f} dBFS)  >0.95: {(np.abs(x) > .95).sum()}  dc {x.mean():.5f}  int {L(x):.1f}'); k = N(w)
        print('   per', w, 's  L:', ' '.join('%.0f' % L(x[i:i + k]) for i in range(0, len(x) - k + 1, k))); print('   peak:', ' '.join('%.2f' % np.abs(x[i:i + k]).max() for i in range(0, len(x) - k + 1, k))); it.append((n, x))
    sheet(D + 'mix.png', it, 2, w=900, h=300)
