"""Ricalcola i casi fini fermati senza vedere la discesa, con passi diversi."""
from casi2 import *; import glob
caso, q = sys.argv[1], int(sys.argv[2])
D = np.concatenate([np.load(f) for f in sorted(glob.glob(f'dati/{caso}_*.npy'))]); nz = dict(facciata=6, parete=5)[caso]
z = GEO[caso](.25); out = []; t0 = time.time()
for j in np.flatnonzero(D[:, 3] > 0)[q::4]:
    best, ok = D[j, 1], 0
    for k in (.45, 2., .2, .7):
        if time.time() - t0 > 260: break
        S = Spinta(z, .25, D[j, 10:10 + nz]); p = S.picco(k=k, itmax=500)
        if S.fine == 'calo': best, ok = p, 1; break
        best = max(best, p)
    out.append((D[j, 0], D[j, 1], best, ok))
np.save(f'dati/rip_{caso}_{q}.npy', np.array(out)); o = np.array(out)
print(caso, q, 'risolti %d/%d' % (o[:, 3].sum(), len(o)), 'cambio %', np.round(100 * (o[:, 2] / o[:, 1] - 1), 1), flush=True)
