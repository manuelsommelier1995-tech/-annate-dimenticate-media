"""python lento.py caso Gf [mu= c= n= passi= giri= hv= cap=]: spostamento imposto a piccoli passi; a ogni passo danno e scorrimento
ritardati, ripetuti (giri) finche' la parete si assesta. Niente arco di lunghezza: attraversa le rotture improvvise."""
from prova import *
class Lento(Parete):
    def assesta(s, lam, giri, hv, tolF):
        th, h, f0 = .5, hv, None
        for k in range(giri):
            r0 = s.r.copy(); s.mat.r0 = r0; g0 = s.mat.gp.copy() if s.con_mu else 0.
            while True:
                s.mat.th, s.mat.hv = th, h
                if s.passo(lam, 20): break
                th /= 3; h *= 3; s.tagli += 1
                if th < 1e-4: return None
            r1 = r0 + th * (s.r - r0); dd = np.abs(s.d - s.dp).max(); s.dp = s.d.copy(); s.r = r1; f = s.hist[-1][1]
            if f0 is not None and abs(f - f0) < tolF * s.N0 and dd < 5e-3: return k + 1
            f0 = f; th, h = min(.7, th * 1.5), max(hv, h / 1.5)
        s.esauriti += 1; return giri
def lancia(c, Gf, o):
    d, Fe, ue, um = CASI[c]; d = dict(d); d['ft'] *= o['kft']; d['E'] *= o['kE']; d['fc'] *= o['kfc']; t0 = time.time()
    S = Lento(Gf=Gf, n=int(o['n']), lun=o['lun'], Gc=o['Gc'] or None, **d); S.mat.eta, S.tol = 1e-4, o['tol']; S.con_mu = o['mu'] > 0; S.esauriti = 0; S.dp = 0.
    if S.con_mu: S.attrito(o['mu'], o['c'])
    S.passo(0.); C = [(0., 0., S.V[-1][1], 0)]; fine = 'fine'; N = int(o['passi'])
    for k in range(1, N + 1):
        x = S.assesta(um * k / N, int(o['giri']), o['hv'], o['tolF'])
        if x is None: fine = 'stop'; break
        C.append((um * k / N, S.hist[-1][1] / 1e3, S.V[-1][1], x))
        if time.time() - t0 > o['cap']: fine = 'tempo'; break
    C = np.array(C); i = C[:, 1].argmax(); g = np.abs(S.mat.gp) if S.con_mu else np.zeros(1)
    print('%-5s %s | max %.0f a %.1f mm (prova %.0f a %.1f) | %s | V fine %.0f | gmax %.3f | giri medi %.0f, non assestati %d, tagli %d, %s %.1f mm %.0fs' % (c, ' '.join(sys.argv[2:]), C[i, 1], C[i, 0], Fe, ue,
          ' '.join('%.1f:%.0f' % tuple(x[:2]) for x in C[::max(1, len(C) // 9)]), C[-1, 2], g.max(), C[1:, 3].mean(), S.esauriti, S.tagli, fine, C[-1, 0], time.time() - t0), flush=True)
    os.makedirs('curve', exist_ok=True); np.savez('curve/lento_%s.npz' % '_'.join([c, *sys.argv[2:]]), q=C, d=S.d, x=S.xgp, g=S.mat.gp if S.con_mu else 0)
if __name__ == '__main__':
    o = dict(n=24, lun=42., kft=1., kE=1., kfc=1., Gc=0., mu=0., c=.25, passi=40, giri=25, hv=1000., tol=1e-3, tolF=2e-3, cap=100); o.update(a.split('=') for a in sys.argv[3:])
    lancia(sys.argv[1], float(sys.argv[2]), {k: float(v) for k, v in o.items()})
