"""python ricontrollo.py caso q: rifa' i picchi con rigidezza residua (eta=1e-4) su casi fermati senza discesa + un campione degli altri."""
from casi2 import *; import glob, conci
_l = conci.legge
def legge(eps, r, A, mat, ft, eta=1e-4):
    o = list(_l(eps, r, A, mat, ft)); o[0] = o[0] + eta * eps @ mat.D; o[3] = o[3] + eta * mat.D; return o
conci.legge = legge
caso, q = sys.argv[1], int(sys.argv[2]); nz = dict(facciata=6, parete=5)[caso]
D = np.concatenate([np.load(f) for f in sorted(glob.glob(f'dati/{caso}_*.npy'))]); st = D[:, 3] > 0
for f in glob.glob(f'dati/rip_{caso}_*.npy'):
    for a in np.load(f): D[D[:, 0] == a[0], 1] = a[2]
sel = np.r_[np.flatnonzero(st), np.random.default_rng(3).choice(np.flatnonzero(~st), 24, False)]; z = GEO[caso](.25); O = []; t0 = time.time()
for j in sel[q::4]:
    if time.time() - t0 > 170: break
    S = Spinta(z, .25, D[j, 10:10 + nz]); p = S.picco(itmax=600); O.append((D[j, 0], st[j], D[j, 1], p, S.fine == 'calo', D[j, 7]))
np.save(f'dati/ric_{caso}_{q}.npy', np.array(O)); print(caso, q, len(O), 'di', len(sel[q::4]))
