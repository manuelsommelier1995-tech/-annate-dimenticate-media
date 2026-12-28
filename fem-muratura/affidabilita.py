"""Le fessure convergono con la mesh? E quanto dipende il risultato dal passo di carico?"""
import numpy as np
from fem_muratura import *
def griglia(d, n, g, dim):
    k = n // g
    if dim == 2: return d.reshape(g, k, g, k).mean((1, 3))
    return d.reshape(g, k, g, k, g, k).mean((1, 3, 5))
L1 = lambda a, b: abs(a - b).sum() / abs(b).sum()
def corri(geo, n, dl, tol, lam):
    g = (pannello if geo == 'pannello' else pilastro)(n)
    a = Analisi(g[0], (Materiale if geo == 'pannello' else Materiale3D)(), *g[1:], solutore='pardiso', tol=tol).run(lam, dl)
    h = np.array(a.hist); k = np.arange(1, 29) * lam / 28 if geo == 'pannello' else np.arange(1, 19) * .05
    return a.storia_d[-1], np.array([h[np.argmin(abs(h[:, 0] - x)), 1] for x in k]), a.its, a.time
if __name__ == '__main__':
    A = {dl: corri('pannello', 64, dl, 1e-5, 1.4) for dl in (.05, .025, .0125)}
    for dl in (.05, .0125):
        print(f'pannello 64, passo {dl} contro 0,025: taglio max {abs(A[dl][1]/A[.025][1]-1).max():.2%}, danno L1 {L1(griglia(A[dl][0],64,32,2), griglia(A[.025][0],64,32,2)):.0%}')
    P = {t: corri('pilastro', 16, .05, t, .9) for t in (1e-5, 1e-3)}
    print(f'cubo 16, tol 1e-3 contro 1e-5: taglio max {abs(P[1e-3][1]/P[1e-5][1]-1).max():.2%}, its {P[1e-3][2]}/{P[1e-5][2]}, danno L1 {L1(griglia(P[1e-3][0],16,8,3), griglia(P[1e-5][0],16,8,3)):.0%}')
    R = griglia(np.load('risultati/pilastro_24_pardiso_0_0.9_latiNone.npz')['d'][-1], 24, 8, 3)
    for n in (8, 16):
        d = np.load(f'risultati/pilastro_{n}_pardiso_0_0.9_latiNone.npz')['d'][-1]
        print(f'cubo {n} contro 24: danno L1 {L1(griglia(d, n, 8, 3), R):.0%}')
