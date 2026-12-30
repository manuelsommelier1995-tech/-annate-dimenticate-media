"""Rilancia i casi con rapporto fine/limite piu' basso (e alcuni a caso) con passo 0,4 e calo fino a 0,4."""
from casi2 import *; import glob
D = np.concatenate([np.load(f) for f in sorted(glob.glob('dati/facciata_*.npy'))]); r = D[:, 1] / D[:, 7]; o = np.argsort(r)
sel = np.r_[o[:9], o[40:115:25]]; z = GEO['facciata'](.25)
for j in sel[int(sys.argv[1])::4]:
    S = Spinta(z, .25, D[j, 10:16]); p = S.picco(k=.4, calo=.4, nmax=220, itmax=1100); C = S.curva; a = D[j, 1]; q = np.argmax(C[:, 1] >= .97 * min(a, p))
    print('caso %3d rapporto %.2f stato %d | prima %.3f ora %.3f (%s, fine %.3f, min dopo il primo picco %.3f) %.0fs' % (D[j, 0], r[j], D[j, 3], a, p, S.fine, C[-1, 1], C[q:, 1].min(), S.time), flush=True)
