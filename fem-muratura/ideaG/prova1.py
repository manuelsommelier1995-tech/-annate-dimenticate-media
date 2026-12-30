from spinta import *
from biblio import *           # Fela, facciata, sezione, fine, MED
caso, hs = sys.argv[1], [float(x) for x in sys.argv[2].split(',')]
g = dict(facciata=facciata, sezione=sezione)[caso]
for h in hs:
    for dl in ([1., .3] if h == hs[0] else [1.]):
        z = fine(g, h) if h <= .5 else g(h); S = Spinta(z, h, np.full(z.max() + 1, FT)); p = S.picco(k=dl); C = S.curva
        print(caso, 'h', h, 'passo', dl, 'lam %.4f a w=%.2f mm' % (p, 1e3 * C[C[:, 1].argmax(), 0]), S.fine, 'wfin %.2f lamfin %.3f' % (1e3 * C[-1, 0], C[-1, 1]), 'curva', [(round(1e3*a,1),round(b,2)) for a,b in C[::max(1,len(C)//9)]],
              'gdl', S.n, 'passi', len(C), 'its', S.its, 'tagli', S.tagli, 't %.1f' % S.time, flush=True)
if h == hs[-1]:
    m=S.d.reshape(-1,4).max(1); D=-np.ones(z.shape); D[z>=0]=m; q=round(.5/h) if h<=.5 else 1
    for r in D[::-2*q]: print(''.join(' ' if x<0 else '.' if x<.3 else 'x' if x<.9 else '#' for x in r[::q]))
    z = fine(g, .5); print('limite UB', Fela(z, .5, 'UB').solve(np.tile(MED, z.max() + 1))[0])
