"""Casi di verifica: 'snello' (3D, nz=2n, p=1, 10 gradi) e 'arco' con carico coerente col bordo quadratico."""
import sys, commuta as C, qbar, q6g
from qbar import *
_pr = C.problema
def problema(geo, n, tipo, soglia=0., **k):
    m, f, ui, re = _pr(geo, n, tipo, soglia, **k)
    if geo == 'arco' and tipo in ('quad', 'q9'):
        ns = 16 * n; N = np.arange((ns + 1) * (n + 1)).reshape(ns + 1, n + 1)[:, -1]; F_ = np.zeros(len(m.gdl))
        for a, b, c in zip(N[:-2:2], N[1:-1:2], N[2::2]):
            Q = .05 * 500 * (np.linalg.norm(m.xy[a] - m.xy[b]) + np.linalg.norm(m.xy[b] - m.xy[c]))
            for v, w in ((a, 1 / 6), (b, 4 / 6), (c, 1 / 6)): F_[2 * v + 1] -= w * Q
        lib = m.gdl >= 0; f = np.zeros(m.ndof); f[m.gdl[lib]] = F_[lib]
    return m, f, ui, re
C.problema = q6g.problema = qbar.problema = problema
geo, n, tipo, lam, dl = sys.argv[1:6]; n = int(n)
k = dict(nome='snello', nz=2 * n, L=640., p=1., angolo=10.) if geo == 'snello' else dict(nome='medio', nz=3 * n // 2, L=960., p=.8, angolo=15.) if geo == 'medio' else {}
q6g.lancia('pilastro' if geo in ('snello', 'medio') else geo, n, tipo, float(lam), float(dl), **k)
