"""python errori.py geo passo lam rif1,rif2 : errori sul taglio e sulle fessure (celle comuni)."""
import sys, glob, re, numpy as np
geo, passo, lam, rifs = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4].split(',')
k = np.arange(1, round(lam / passo) + 1) * passo
V = lambda z: np.array([z['hist'][np.argmin(abs(z['hist'][:, 0] - x)), 1] for x in k])
def campo(z, q):
    x, w = z['x'], z['w']
    if geo == 'arco':
        r = np.hypot(*x.T); t = np.pi - np.arctan2(x[:, 1], x[:, 0])
        s = [np.clip((t / np.pi * 64).astype(int), 0, 63), np.clip(((r - 1500) / 250 * 4).astype(int), 0, 3)]; n = [64, 4]
    else:
        m = 16 if x.shape[1] == 2 else 4; s = list(np.clip((x / (np.array([960., 960., 1440.]) if "medio" in geo else 1280.) * m).astype(int), 0, m - 1).T); n = [m] * len(s)
    c = np.ravel_multi_index(s, n); N = np.prod(n)
    return np.bincount(c, z[q] * w, N) / np.bincount(c, w, N)
R = [np.load(f'ris/{geo}_{r}.npz') for r in rifs]
print('caso'.ljust(16), 'tempo its |', ' | '.join(f'rif {r}: Vmax medio danno apertura' for r in rifs))
def chiave(f): m = re.match(rf'ris/{geo}_(\d+)_(.*).npz', f); return m[2], int(m[1])
for f in sorted(glob.glob(f'ris/{geo}_*.npz'), key=chiave):
    z = np.load(f); s = ''
    if z['hist'][-1, 0] < lam - 1e-6: continue
    for r in R:
        e = abs(V(z) / V(r) - 1)
        s += f' | {e.max():6.2%} {e.mean():6.2%}' + ''.join(f' {abs(campo(z, q) - campo(r, q)).sum() / campo(r, q).sum():6.1%}' for q in 'de')
    print(f[4:-4].ljust(16), f'{z["hist"][-1, 3]:6.1f} {int(z["its"]):4d}', s)
