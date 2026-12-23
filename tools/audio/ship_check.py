"""Measures the level 2 renders from tools/dev/audio/ship_mix.mjs: places, the engine dying, is the wind-up audible, the sunrise, marksman against carbine."""
import sys; from check import *
def bands(x, w=.05):
    """ERB-ish third octaves 200..8000 Hz, dB per window"""
    f = 200 * 2 ** (np.arange(17) / 3); k = N(w); m = np.abs(x).mean(1) * 0 + x.mean(1); E = np.stack([(bp(m, a / 2 ** (1 / 6), min(a * 2 ** (1 / 6), 20000), 2)[:len(m) // k * k].reshape(-1, k) ** 2).mean(1) for a in f]); return f, 10 * np.log10(E + 1e-12)
def octs(x): return ' '.join(f'{int(a)}:{10 * np.log10((bp(x.mean(1), a / 1.41, a * 1.41) ** 2).mean() + 1e-12):.0f}' for a in (63, 125, 250, 500, 1000, 2000, 4000, 8000))
A = sys.argv[1:] or ['walk', 'heart', 'warn', 'guns', 'dawn']; it = []
if 'walk' in A:
    x = load('ship_walk'); it.append(('walk', x))
    for i, n in enumerate(('deck', 'hold', 'hold by door', 'engine', 'crew', 'bridge', 'lift cab')): y = x[N(i * 6 + 2):N(i * 6 + 5.8)]; print(f'{n:13s} L {L(y):6.1f}  octaves dB  {octs(y)}')
if 'heart' in A: x = load('ship_heart'); it.append(('heart', x)); print('engine stops at 6 s, L per s:', ' '.join('%.0f' % L(x[N(i):N(i + 1)]) for i in range(22)))
if 'warn' in A:
    a, b = load('warn_rest'), load('warn_only'); it += [('rest', a), ('warning', b)]; f, P = bands(a); _, Q = bands(b); i, j = int(2.02 / .05), int(3.35 / .05); s = (Q - P)[:, i:j]; best = s.max(0); print('warning over everything else, best third-octave per 50 ms: median %.1f dB, worst %.1f dB, share of windows above 0 dB: %.0f %%' % (np.median(best), best.min(), (best > 0).mean() * 100)); print('   by band, median:', ' '.join(f'{int(q)}:{v:.0f}' for q, v in zip(f, np.median(s, 1)))); print('   L before %.1f, during (rest only) %.1f, warning alone %.1f' % (L(a[N(1):N(2)]), L(a[N(2.1):N(3.3)]), L(b[N(2.1):N(3.3)])))
if 'guns' in A:
    for n in ('deck', 'hold', 'engine', 'crew'):
        x = load('mk_' + n); it.append((n, x)); r = []
        for at in (.5, 4): y = x[N(at):N(at + 3)]; e = 10 * np.log10(np.convolve((y ** 2).sum(1), np.ones(N(.05)) / N(.05), 'valid')[::N(.01)] + 1e-12); p = int(e.argmax()); q = e[p:] < e.max() - 25; d = q.argmax() * .01 if q.any() else 9; r.append(f'peak {np.abs(y).max():.2f} L100 {loud(y):.1f} 63-125 Hz {10 * np.log10((bp(y[:N(.3)].mean(1), 45, 180) ** 2).mean()):.0f} dB, falls 25 dB in {d:.2f} s')
        print(f'{n:7s} marksman {r[0]} | carbine {r[1]}')
if 'dawn' in A: x = load('ship_dawn'); it.append(('dawn', x)); print('dawn, L per 4 s:', ' '.join('%.0f' % L(x[N(i):N(i + 4)]) for i in range(0, len(x) // SR - 3, 4)), '| peak %.2f, samples over .95: %d' % (np.abs(x).max(), (np.abs(x) > .95).sum()))
if it: sheet(D + 'ship.png', it, 2, w=900, h=300)
