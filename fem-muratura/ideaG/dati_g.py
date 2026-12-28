"""python dati_g.py caso inizio fine -> picco fine (h .25), rado (h .5), analisi limite con meccanismi"""
from casi2 import *
caso, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
T = resist(caso, 400, 2024)[a:b]; o = []; zf, zc = GEO[caso](.25), GEO[caso](.5); F = Fela(zc, .5, 'UB')
for i, ft in enumerate(T):
    r = [a + i]
    for z, h in ((zf, .25), (zc, .5)):
        try: S = Spinta(z, h, ft); p = S.picco(); r += [p, S.time, dict(calo=0, stop=1, passi=2).get(S.fine, 3)]
        except AssertionError: r += [np.nan, 0, 4]
    t = time.perf_counter(); l, c = F.solve(th(ft)); r += [l, time.perf_counter() - t, c[0]]; o.append(np.r_[r, ft, c[1]])
np.save(f'dati/{caso}_{a:03d}.npy', np.array(o)); print(caso, a, 'fatto', flush=True)
