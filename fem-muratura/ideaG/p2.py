from casi2 import *
caso, h, lun, calo = sys.argv[1], *map(float, sys.argv[2:5])
z = GEO[caso](h); S = Spinta(z, h, np.full(z.max() + 1, FT), lun=lun); p = S.picco(calo=calo); C = S.curva
print(caso, h, 'lun', lun, 'lam %.4f' % p, S.fine, 'lamfin %.3f' % C[-1, 1], 'wfin %.1f' % (1e3 * C[-1, 0]), 'min dopo picco %.3f' % C[C[:, 1].argmax():, 1].min(), 'its', S.its, 't %.1f' % S.time, 'UB %.3f' % Fela(GEO[caso](.5), .5, 'UB').solve(th(np.full(z.max() + 1, FT)))[0], flush=True)
