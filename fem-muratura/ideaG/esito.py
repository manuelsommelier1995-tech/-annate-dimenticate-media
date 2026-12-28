"""Confronto a pari costo: frattile 5% (e 10%, mediana) del picco fine.
G  = meccanismi (12 analisi limite) + n calcoli a gradiente, rapporto costante
Gb = come G, pendenza stimata (ridge verso 1);  Gr = G + ridge sulle ft
LN = solo n calcoli, lognormale;  RS = superficie di risposta ridge sulle ft di zona
MR = mesh rada (superficie sulle ft) corretta con pochi calcoli fini
G3 = meccanismi -> alcuni calcoli a mesh rada -> pochissimi fini"""
import sys, glob
import numpy as np
def ridge(X, y, lam, b0=None):
    m = X.mean(0); Xc = X - m; b0 = np.zeros(X.shape[1]) if b0 is None else b0
    r = y - y.mean() - Xc @ b0; A = Xc.T @ Xc + lam * np.eye(X.shape[1]); b = b0 + np.linalg.solve(A, Xc.T @ r)
    H = np.einsum('ij,ji->i', Xc, np.linalg.solve(A, Xc.T)) + 1 / len(y)
    e = (y - y.mean() - Xc @ b) / np.maximum(1 - H, .1)
    return (lambda Z: y.mean() + (Z - m) @ b), e
def quant(p, e, q): return np.quantile(np.add.outer(p, e), q)
rm = lambda x: 100 * np.sqrt(np.mean(np.square(x), 0))
for caso in sys.argv[1:]:
    D = np.concatenate([np.load(f) for f in sorted(glob.glob(f'dati/{caso}_*.npy'))]); nz = {'facciata': 6, 'parete': 5}[caso]
    for f in glob.glob(f'dati/rip_{caso}_*.npy'):
        for a in np.load(f):
            D[D[:, 0] == a[0], 1] = a[2]; D[D[:, 0] == a[0], 3] = 1 - a[3]
    i, H, tH, fH, C, tC, fC, L, tL, g0 = D[:, :10].T; ft = D[:, 10:10 + nz]; G = D[:, 10 + nz:]
    print('\n', caso, 'N', len(H), 'cedono a peso proprio/scartati', (H <= 0).sum(), np.isnan(H).sum(), '| senza discesa vista: fine', (fH == 1).sum(), (fH > 1).sum(), 'rada', (fC >= 1).sum())
    print('  fine/limite: con calo %.3f, fermati prima %.3f' % (np.mean((H / L)[fH == 0]), np.mean((H / L)[fH == 1]) if (fH == 1).any() else np.nan))
    ok = (H > 0) & (C > 0); H, C, L, g0, G, ft, tH, tC, tL = (x[ok] for x in (H, C, L, g0, G, ft, tH, tC, tL)); N = len(H)
    TH = np.stack([ft, np.full_like(ft, 2500.), ft * 80 / 60], -1).reshape(N, -1)
    U = g0[None] + TH @ G.T; h, c, l, X = np.log(H), np.log(C), np.log(L), np.log(ft)
    print('  tempi medi: fine %.1f rada %.1f limite %.2f s' % (tH.mean(), tC.mean(), tL.mean()), '| rapporto fine/limite med %.2f (%.2f-%.2f)' % (np.median(H / L), *np.quantile(H / L, [.05, .95])),
          '| q5 fine %.3f, q5 limite %.3f' % (np.quantile(H, .05), np.quantile(L, .05)))
    sp = lambda v: np.std(v) * 100
    print('  dispersione log %%: H %.1f | H-limite %.1f | H-rada %.1f | corr limite %.2f rada %.2f' % (sp(h), sp(h - l), sp(h - c), np.corrcoef(h, l)[0, 1], np.corrcoef(h, c)[0, 1]))
    Q = [.05, .1, .5]; tq = np.quantile(H, Q); r = np.random.default_rng(1); kc = tC.mean() / tH.mean()
    for B in (6, 10, 20):
        O = {k: [] for k in ('G', 'Gb', 'Gr', 'LN', 'RS', 'MR', 'G3')}
        for _ in range(400):
            P = r.permutation(N); M = P[:12]; I = P[12:12 + B]; Ig = I[:-1]; u = np.log(U[:, M].min(1))   # G paga 1 calcolo per la biblioteca
            f = lambda p, e: np.exp(quant(p, e, Q)) / tq - 1
            d = h[Ig] - u[Ig]; e = (d - d.mean()) * np.sqrt(len(d) / (len(d) - 1)); O['G'].append(f(u + d.mean(), e))
            p, e = ridge(u[Ig, None], h[Ig], .25 * u.var() * 4, np.ones(1)); O['Gb'].append(f(p(u[:, None]), e))
            p, e = ridge(X[Ig], d, 2.); O['Gr'].append(f(u + p(X), e))
            O['LN'].append(np.exp(h[I].mean() + np.array([-1.645, -1.282, 0]) * h[I].std(ddof=1)) / tq - 1)
            p, e = ridge(X[I], h[I], .5); O['RS'].append(f(p(X), e))
            nf = max(3, B // 2); m = min(int((B - nf) / kc), N - 12); J = P[12:12 + max(m, 3)]; p1, e1 = ridge(X[J], c[J], .3)
            d = h[P[:nf]] - c[P[:nf]]                      # nf coppie fine+rada
            O['MR'].append(f(p1(X) + d.mean(), np.add.outer(e1, d - d.mean()).ravel()))
            # G3: meccanismi -> mesh rada -> fine
            uu = np.log(U[:, M].min(1)); nf3 = max(3, B // 3); m = min(int((B - 1 - nf3) / kc), N - 12); J = P[12:12 + max(m, 3)]
            d1 = c[J] - uu[J]; d2 = h[P[12:12 + nf3]] - c[P[12:12 + nf3]]
            O['G3'].append(f(uu + d1.mean() + d2.mean(), np.add.outer(d1 - d1.mean(), d2 - d2.mean()).ravel()))
        print(f'  costo {B:2d} calcoli fini, errore rms % su q5/q10/mediana:', ' | '.join(k + ' %.1f/%.1f/%.1f' % tuple(rm(v)) for k, v in O.items()))
