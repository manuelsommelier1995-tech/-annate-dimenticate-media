"""Errore-tempo: ogni calcolo contro la mesh piu' fitta risolta con FEM completo."""
import glob, re, sys
import numpy as np
for geo, rif, passo, lam in (('pannello', 'risultati/pannello_128_pardiso_0_1.4_latiNone.npz', .025, '1.4'),
                             ('pilastro', 'risultati/pilastro_24_pardiso_0_0.9_latiNone.npz', .05, '0.9')):
    R = np.load(rif)['hist']; k = np.arange(1, round(float(lam) / passo) + 1) * passo
    v = lambda h: np.array([h[np.argmin(abs(h[:, 0] - x)), 1] for x in k])
    out = []
    for f in glob.glob(f'risultati/{geo}_*_0_{lam}_lati*.npz'):
        h = np.load(f)['hist']; e = abs(v(h) / v(R) - 1)
        out.append((h[-1, 3], f[10:-4], e.max(), e[-1]))
    for t, f, a, b in sorted(out): print(f'{f:45s} {t:7.1f}s  errore max {a:.2%}  finale {b:.2%}')
    # Richardson (errore ~ h^2) da due mesh rade
    for a, b in ((8, 12), (12, 16)) if geo == 'pilastro' else ((32, 64), (64, 96)):
        ha, hb = (np.load(f'risultati/{geo}_{n}_pardiso_0_{lam}_latiNone.npz')['hist'] for n in (a, b))
        q = (b / a)**2; e = abs((q * v(hb) - v(ha)) / (q - 1) / v(R) - 1)
        print(f'  Richardson {a}+{b}: {ha[-1,3]+hb[-1,3]:.1f}s  errore max {e.max():.2%}  finale {e[-1]:.2%}')
