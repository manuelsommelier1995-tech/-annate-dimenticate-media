"""Come prova.py ma con arco di lunghezza (lo spostamento imposto e' incognito): segue anche gli scatti all'indietro.
python arco.py caso Gf [n= lun= kft= smax=]"""
from prova import *
class Arco(Parete):
    def newton(s, u, sb, lam, v, maxit=18):
        best = np.inf; s.errs = []
        for it in range(maxit):
            R, R2, r, d, F, K = s.valuta(u, sb, lam); rn = None if s.mat.fc is None else s.mat.rn.copy(); gn = getattr(s.mat, 'gn', None)
            gw = v[2] - v[0] @ (np.r_[u, lam * s.cl] - v[1])
            e = max(np.linalg.norm(R) / s.rif, np.linalg.norm(R2) / (s.k * s.mat.ft * s.w.sum()) * np.sqrt(s.ng) * .1, abs(gw) / v[2])
            s.errs.append((round(float(np.log10(e)), 1), int(((r > s.r) & (d > .0)).sum())))
            if e < s.tol: s.it = it; s.mat.rn = rn; s.mat.gn = gn; return u, sb, lam, r, d, F
            if not np.isfinite(e) or (it > 7 and e > 20 * best): return None
            best = min(best, e); s.its += 1; h = 1e-7
            Km = K(); Km.sort_indices(); Rh, R2h = s.valuta(u, sb, lam + h)[:2]
            X = s.sol.solve(Km, np.stack([np.r_[R, R2], np.r_[Rh - R, R2h - R2] / h], 1))
            a, b = X[:s.nu].T; dl = (gw - v[0][:-1] @ a) / (v[0][:-1] @ b + v[0][-1] * s.cl)
            X = X[:, 0] + dl * X[:, 1]; u = u + X[:s.nu]; sb = sb + X[s.nu:]; lam += dl
        return None
    def segui(s, um, passo, tmax=55, nmax=600):
        t0 = time.time(); s.cl = np.sqrt(len(s.m.xy)) * .5
        s.passo(0.); C = [(0., 0., s.V[-1][1], 0)]; 
        u0, b0 = s.u.copy(), s.sb.copy(); s.passo(passo / 4)
        z = lambda u, l: np.r_[u, l * s.cl]
        du, db, dl = s.u - u0, s.sb - b0, passo / 4; ds = rif = np.linalg.norm(z(du, dl)); C.append((s.lam, s.hist[-1][1] / 1e3, s.V[-1][1], 0)); s.fine = 'passi'
        while len(C) < nmax:
            if time.time() - t0 > tmax: s.fine = 'tempo'; break
            if s.lam > um: s.fine = 'fine'; break
            t = z(du, dl); n = np.linalg.norm(t); q = ds / n
            o = s.newton(s.u + q * du, s.sb + q * db, s.lam + q * dl, (t / n, z(s.u, s.lam), ds))
            if o is None:
                ds /= 3; s.tagli += 1; s.storia = s.errs
                if ds < rif / 3000: s.fine = 'stop'; break
                continue
            du, db, dl = o[0] - s.u, o[1] - s.sb, o[2] - s.lam; s.u, s.sb, s.lam, s.r, s.d = o[:5]
            if s.mat.fc: s.mat.rc = s.mat.rn.copy()
            if getattr(s.mat, 'mu', None) is not None: s.mat.gp = s.mat.gn.copy()
            C.append((s.lam, o[5] @ s.reaz / 1e3, -(o[5] @ s.vert) / 1e3, s.it)); ds *= 1.5 if s.it <= 4 else 1. if s.it <= 7 else .6; ds = min(ds, 4 * rif)
        return np.array(C)
if __name__ == '__main__':
    c, Gf = sys.argv[1], float(sys.argv[2]); o = dict(n=32, lun=40., Gc=0., kft=1., kE=1., smax=1., tmax=55., eta=0., nofc=0., tol=1e-4); o.update(a.split('=') for a in sys.argv[3:]); o = {k: float(v) for k, v in o.items()}
    d, Fe, ue, um = CASI[c]; d = dict(d); d['ft'] *= o['kft']; d['E'] *= o['kE']; t0 = time.time()
    S = Arco(Gf=Gf, n=int(o['n']), lun=o['lun'], Gc=o['Gc'] or None, **d); S.tol = o['tol']; S.mat.eta = o['eta']; S.mat.fc = None if o['nofc'] else S.mat.fc; q = S.segui(um, um / 80 * o['smax'], o['tmax']); i = q[:, 1].argmax()
    print('%-6s Gf %.3f %s | max %.1f kN a %.2f mm (prova %.0f a %.0f) | fine: %.1f kN a %.2f mm, min dopo max %.1f | %d punti %d tagli, %s %.0fs' % (c, Gf, ' '.join(sys.argv[3:]), q[i, 1], q[i, 0], Fe, ue, q[-1, 1], q[-1, 0], q[i:, 1].min(), len(q), S.tagli, S.fine, time.time() - t0), flush=True)
    if 'v' in os.environ: print('   ultimo tentativo fallito (log10 errore, punti che si danneggiano):', getattr(S, 'storia', None))
    os.makedirs('curve', exist_ok=True); np.savez('curve/arco_%s.npz' % '_'.join([c, *sys.argv[2:]]), q=q, d=S.d, x=S.xgp)
