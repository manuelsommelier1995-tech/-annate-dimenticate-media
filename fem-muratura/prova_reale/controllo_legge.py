"""tangente dello schiacciamento contro differenze finite, in stati casuali"""
from parete import *
r = np.random.default_rng(0); N = 400; m = Materiale(E=4000., nu=0., ft=.2, Gf=.05); m.fc = 8.; m.rc = np.zeros(N)
for m.Ac in (0., .3):
    e = r.normal(0, 3e-3, (N, 3)); f = lambda e: legge(e, np.full(N, .2), np.full(N, .1), m, np.full(N, .2))
    D = f(e)[3]; F = np.stack([(f(e + h)[0] - f(e - h)[0]) / 2e-8 for h in np.eye(3) * 1e-8], 2)
    q = np.abs(D - F).max((1, 2)) / 4000; print('Ac', m.Ac, 'errore tangente mediano %.1e, 99%% %.1e' % (np.median(q), np.quantile(q, .99)))
m.Ac = 0.; e = np.zeros((N, 3)); e[:, 1] = -np.linspace(0, .01, N); print('sforzo minimo a compressione semplice', f(e)[0][:, 1].min())
