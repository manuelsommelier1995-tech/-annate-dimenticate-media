"""python crollo.py caso Gf [..]: arco di lunghezza fino all'arresto, poi spostamento imposto con danno ritardato,
rilassato a spostamento fermo finche' il danno non si assesta. Mostra se il carico cade davvero."""
from arco import *
class Crollo(Arco):
    def rilassa(s, lam, th=.3, nmax=60):
        """a spostamento fermo; ritorna (forza, residuo di danno)"""
        for k in range(nmax):
            r0, d0 = s.r.copy(), s.d.copy(); s.mat.r0 = r0
            while True:
                s.mat.th = th
                if s.passo(lam, 25): break
                th /= 2
                if th < 1e-3: return None
            s.r = r0 + th * (s.r - r0); th = min(.6, th * 1.5)
            if np.abs(s.d - d0).max() < 2e-3: break
        return s.hist[-1][1] / 1e3, k + 1
if __name__ == '__main__':
    c, Gf = sys.argv[1], float(sys.argv[2]); o = dict(n=24, lun=40., kft=1., eta=1e-4, tol=1e-3, du=.1, tmax=50., mu=0., c=.25); o.update(a.split('=') for a in sys.argv[3:]); o = {k: float(v) for k, v in o.items()}
    d, Fe, ue, um = CASI[c]; d = dict(d); d['ft'] *= o['kft']; t0 = time.time()
    S = Crollo(Gf=Gf, n=int(o['n']), lun=o['lun'], **d); S.mat.eta, S.tol = o['eta'], o['tol']
    if o['mu']: S.attrito(o['mu'], o['c'])
    q = S.segui(um, um / 80, 25); a = q[-1]; f1 = S.fine; C = [a[:2]]
    l = S.lam; f2 = 'fine'
    while l < um and f1 != 'fine':
        l += o['du']; x = S.rilassa(l)
        if x is None: f2 = 'stop'; break
        C.append((l, x[0]))
        if time.time() - t0 > o['tmax']: f2 = 'tempo'; break
    C = np.array(C); i = np.argmax(np.r_[q[:, 1], C[:, 1]]); T = np.r_[q[:, :2], C]
    print('%-6s Gf %.3f %s | arresto statico %.0f kN a %.2f mm (%s) | max %.0f kN a %.2f mm (prova %.0f a %.0f) | poi: %s | V finale %.0f | %s %.0fs' % (c, Gf, ' '.join(sys.argv[3:]), a[1], a[0], f1, T[i, 1], T[i, 0], Fe, ue, ' '.join('%.1fmm:%.0f' % tuple(x) for x in C[::max(1, len(C) // 10)]), S.V[-1][1], f2, time.time() - t0), flush=True)
    np.savez('curve/crollo_%s.npz' % '_'.join([c, *sys.argv[2:]]), q=T, d=S.d, x=S.xgp)
