"""tangente dello schiacciamento contro differenze finite, in stati casuali"""
from parete import *
import parete
r = np.random.default_rng(0); N = 400; m = Materiale(E=4000., nu=0., ft=.2, Gf=.05); m.fc = 8.; m.rc = np.zeros(N)
for m.Ac in (0., .3):
    e = r.normal(0, 3e-3, (N, 3)); f = lambda e: legge(e, np.full(N, .2), np.full(N, .1), m, np.full(N, .2))
    D = f(e)[3]; F = np.stack([(f(e + h)[0] - f(e - h)[0]) / 2e-8 for h in np.eye(3) * 1e-8], 2)
    q = np.abs(D - F).max((1, 2)) / 4000; print('Ac', m.Ac, 'errore tangente mediano %.1e, 99%% %.1e' % (np.median(q), np.quantile(q, .99)))
m.Ac = 0.; e = np.zeros((N, 3)); e[:, 1] = -np.linspace(0, .01, N); print('sforzo minimo a compressione semplice', f(e)[0][:, 1].min())

# scorrimento: tangenti rispetto a eps e a r
r1 = np.random.default_rng(1)
for m.Ac in (0., .3):
    e = r1.normal(0, 2e-3, (N, 3)) - [0, 1e-3, 0]; rr = .2 * r1.uniform(1.001, 6, N); m.hv, m.mu, m.c, m.gp = float(os.environ.get('HV', 0)), .58, .25, r1.normal(0, 5e-4, N); a = np.full(N, .1); t = np.full(N, .2)
    f = lambda e, rr: parete.legge(e, rr, a, m, t)
    o = f(e, rr); dsr = m.dsr.copy(); D, sp, dd, d1 = o[3], o[2], o[4], o[6]; h = 1e-8
    F = np.stack([(f(e + v, rr)[0] - f(e - v, rr)[0]) / 2 / h for v in np.eye(3) * h], 2); F1 = np.stack([(f(e + v, rr)[5] - f(e - v, rr)[5]) / 2 / h for v in np.eye(3) * h], 1)
    p, q = f(e, rr + 1e-7), f(e, rr - 1e-7); G = (p[0] - q[0]) / 2e-7; G1 = (p[5] - q[5]) / 2e-7
    tau, sy = np.abs(o[0][:, 2]), o[0][:, 1]; z = lambda x: 'med %.0e 98%% %.0e' % (np.median(x), np.quantile(x, .98))
    print('attrito Ac', m.Ac, '| dsig/deps', z(np.abs(D - F).max((1, 2)) / 4000), '| ds1/deps', z(np.abs(d1 - F1).max(1) / 4000), '| dsig/dr', z(np.abs(-dd[:, None] * sp - G).max(1)), '| ds1/dr', z(np.abs(dsr - G1)),
          '| violazione max %.1e' % (tau - .25 * (1 - o[1]) - .58 * np.maximum(-sy, 0)).max(), '| punti che scorrono', (m.gn != m.gp).sum())
