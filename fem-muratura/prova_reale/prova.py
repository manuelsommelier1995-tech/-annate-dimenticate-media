"""python prova.py caso Gf [n lun Gc k_ft E]: previsione con dati presi dalla fonte (Gatta, tesi Sapienza), non tarati qui.
Curve lette dalle figure 2.21, 2.24, 2.25 della tesi (precisione circa 2 kN)."""
from parete import *
EI = dict(E=3910., ft=.18, fc=10., L=990., H=1000., t=100.); IS = dict(E=1700., ft=.25, fc=5.8, L=1000., t=250., p=.6, libera=True)
#            dati, picco sperimentale kN, spostamento al picco mm, spostamento massimo mm
CASI = dict(J4J5=(dict(EI, p=.3), 52.5, 2.3, 4.), J6=(dict(EI, p=1.21), 72., 1.2, 4.), J7=(dict(EI, p=2.12), 98., 1.5, 3.),
            bassa=(dict(IS, H=1350.), 83., 3., 7.), alta=(dict(IS, H=2000.), 72., 12., 12.))
if __name__ == '__main__':
    c, Gf = sys.argv[1], float(sys.argv[2]); o = dict(n=32, lun=40., Gc=0., kft=1., kE=1.); o.update(a.split('=') for a in sys.argv[3:]); o = {k: float(v) for k, v in o.items()}
    d, Fe, ue, um = CASI[c]; d = dict(d); d['ft'] *= o['kft']; d['E'] *= o['kE']; t0 = time.time()
    S = Parete(Gf=Gf, n=int(o['n']), lun=o['lun'], Gc=o['Gc'] or None, **d); q = S.curva(um, um / 80); i = q[:, 1].argmax()
    at = lambda x: np.interp(x, q[:, 0], q[:, 1])
    print('%-6s Gf %.3f %s | picco %.0f kN a %.1f mm (prova %.0f a %.1f: %+.0f%%) | F a 25/50/100%% di %.0f mm: %.0f %.0f %.0f | V %.0f->%.0f | danno max %.2f, %s %.1f mm, %.0fs' % (
        c, Gf, ' '.join(sys.argv[3:]), q[i, 1], q[i, 0], Fe, ue, 100 * (q[i, 1] / Fe - 1), um, at(um / 4), at(um / 2), at(um), q[0, 2], q[-1, 2], S.d.max(), S.fine, q[-1, 0], time.time() - t0), flush=True)
    os.makedirs('curve', exist_ok=True); np.savez('curve/%s.npz' % '_'.join([c, *sys.argv[2:]]), q=q, d=S.d, x=S.xgp)
