"""Parete a taglio-compressione con sommita' che resta orizzontale (schema Eindhoven):
fase 1 compressione p, poi quota della sommita' bloccata e spostamento orizzontale imposto.
Unita' N, mm, MPa. nu=0: la compressione iniziale e' uniforme ed esatta."""
import os, sys, time
for v in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS'): os.environ[v] = '1'
Q = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(Q); sys.path[:0] = [P, P + '/prototipi/ideaE']
import numpy as np
import conci
from conci import Modello
from fem_muratura import Materiale, Mesh

_legge = conci.legge
def legge(eps, r, A, mat, ft):
    """aggiunge lo schiacciamento: danno d- sulla parte compressa, fc costante (Ac=0) o in calo (banda di fessura)"""
    th = getattr(mat, 'th', 1.)                           # danno ritardato (th<1): serve a superare le rotture improvvise
    if th < 1: r = mat.r0 + th * (r - mat.r0)
    sig, d, sp, Ds, dd, s1, ds1 = _legge(eps, r, A, mat, ft); dd = th * dd
    eta = getattr(mat, 'eta', 0.)                         # rigidezza residua: evita elementi staccati e liberi
    if eta: sig, Ds = sig + eta * eps @ mat.D, Ds + eta * mat.D
    if getattr(mat, 'fc', None) is None: return sig, d, sp, Ds, dd, s1, ds1
    s = eps @ mat.D; a1, a2, R, c2, st, M1 = conci.spettro(s); M2 = np.array([1., 1., 0.]) - M1
    rm = np.maximum(mat.rc, -a2); mat.rn = rm; k = np.flatnonzero(rm > mat.fc)
    if len(k):
        W = conci.W3; e = mat.fc * np.exp(-mat.Ac * (rm[k] - mat.fc) / mat.fc); dm = 1 - e / rm[k]
        ddm = e * (1 / rm[k]**2 + mat.Ac / mat.fc / rm[k]); n1, n2 = np.minimum(a1[k], 0), np.minimum(a2[k], 0); m1, m2 = M1[k], M2[k]
        sm = n1[:, None] * m1 + n2[:, None] * m2
        g = np.where(R[k] > 1e-9, (n1 - n2) / (2 * np.maximum(R[k], 1e-12)), 1.); q = np.stack([-st[k] / 2, st[k] / 2, c2[k] / 2], 1)
        o = lambda a, b: a[:, :, None] * (b * W)[:, None]
        Pm = (a1[k] < 0)[:, None, None] * o(m1, m1) + (a2[k] < 0)[:, None, None] * o(m2, m2) + (2 * g)[:, None, None] * o(q, q)
        car = -a2[k] > mat.rc[k]; Ds = Ds.copy()
        Ds[k] += -(dm[:, None, None] * Pm) @ mat.D + ((car * ddm)[:, None, None] * o(sm, m2)) @ mat.D      # drm = -m2:ds
        sig = sig.copy(); sig[k] -= dm[:, None] * sm
    return sig, d, sp, Ds, dd, s1, ds1
_senza = legge
def legge(eps, r, A, mat, ft):
    """scorrimento lungo i giunti orizzontali: |txy| <= c (1-d) + mu <-sy>, senza dilatanza; coesione persa con la fessura"""
    mu = getattr(mat, 'mu', None)
    if mu is None: mat.dsr = None; return _senza(eps, r, A, mat, ft)
    hv = getattr(mat, 'hv', 0.); E3 = np.array([0., 0., 1.]); N = len(eps)
    def f(g, k=slice(None)):
        kr = mat.rc; m0 = getattr(mat, 'r0', None)
        if not isinstance(k, slice):                        # sottoinsieme dei punti
            mat.rc = kr[k]
            if m0 is not None: mat.r0 = m0[k]
        o = _senza(eps[k] - g[:, None] * E3, r[k], A[k], mat, ft[k]); rn = getattr(mat, 'rn', None); mat.rc = kr
        if m0 is not None: mat.r0 = m0
        t, sy = o[0][:, 2], o[0][:, 1]; q = np.where(t >= 0, 1., -1.)
        F = q * t - mat.c * (1 - o[1]) - mu * np.maximum(-sy, 0) - hv * q * (g - mat.gp[k])
        n = q[:, None] * E3 + mu * (sy < 0)[:, None] * np.array([0., 1., 0.])       # dF/dsig
        return F, n, o, rn
    g = mat.gp.copy(); F, n, o, rn = f(g); k = np.flatnonzero(F > 1e-9)
    if len(k):
        a = g[k].copy(); b = eps[k, 2].copy(); x = a.copy(); Fk, nk, ok = F[k], n[k], [y[k] for y in o]      # F(a)>0, F(b)<=0 (taglio nullo)
        for it in range(40):
            dF = -np.einsum('ij,ij->i', nk, ok[3][:, :, 2]) - hv * np.where(ok[0][:, 2] >= 0, 1., -1.); y = np.where(np.abs(dF) > 1e-9, x - Fk / np.where(dF == 0, 1, dF), np.inf)
            lo, hi = np.minimum(a, b), np.maximum(a, b); x = np.where((y >= lo) & (y <= hi), y, .5 * (a + b))
            Fk, nk, ok, _ = f(x, k); p = Fk > 0; a = np.where(p, x, a); b = np.where(p, b, x)
            if np.abs(Fk).max() < 1e-9: break
        g[k] = x; F, n, o, rn = f(g)
    mat.gn = g; mat.rn = rn; sig, d, sp, Ds, dd, s1, ds1 = o; mat.dsr = None
    if len(k):
        H = np.einsum('ij,ij->i', n[k], Ds[k][:, :, 2]) + hv * np.where(sig[k][:, 2] >= 0, 1., -1.); H = np.where(np.abs(H) < 1e-6 * mat.E, 1e-6 * mat.E, H)
        ge = np.einsum('ij,ijl->il', n[k], Ds[k]) / H[:, None]                                       # dg/deps
        gr = dd[k] * (mat.c - np.einsum('ij,ij->i', n[k], sp[k])) / H                                # dg/dr (d cresce: coesione cala)
        Dg = Ds[k][:, :, 2].copy(); Ds = Ds.copy(); sp = sp.copy(); ds1 = np.array(ds1); s3 = ds1[k][:, 2].copy()
        Ds[k] -= Dg[:, :, None] * ge[:, None]; sp[k] += Dg * np.where(dd[k] > 0, gr / np.where(dd[k] > 0, dd[k], 1), 0)[:, None]
        mat.dsr = np.zeros(N); mat.dsr[k] = -s3 * gr; ds1[k] -= s3[:, None] * ge
    return sig, d, sp, Ds, dd, s1, ds1
conci.legge = legge

class Parete(Modello):
    def passo(s, lam, maxit=25, sec=False):
        o = super().passo(lam, maxit, sec)
        if o:
            s.V.append((lam, -(s.F @ s.vert) / 1e3))
            if s.mat.fc is not None: s.mat.rc = s.mat.rn.copy()
            if getattr(s.mat, 'mu', None) is not None: s.mat.gp = s.mat.gn.copy()
        return o
    def attrito(s, mu, c): s.mat.mu, s.mat.c, s.mat.gp = mu, c, np.zeros(s.ngp)
    def valuta(s, *a):
        o = super().valuta(*a); s.F = o[4]; return o
    def __init__(s, E, ft, Gf, p, L=990., H=1000., t=100., n=32, lun=None, KL=5.2, fc=None, Gc=None, libera=False):
        s.V = []; nx, ny = n, round(n * H / L); X, Y = np.meshgrid(np.linspace(0, L, nx + 1), np.linspace(0, H, ny + 1))
        xy = np.stack([X.ravel(), Y.ravel()], 1); k = (np.arange(ny)[:, None] * (nx + 1) + np.arange(nx)).ravel()
        el = np.stack([k, k + 1, k + nx + 2, k + nx + 1], 1); alto = xy[:, 1] > H - 1e-6
        lib = np.repeat((xy[:, 1] > 1e-6) & ~alto, 2); gdl = np.full(2 * len(xy), -1); gdl[lib] = np.arange(lib.sum())
        if libera: gdl[2 * np.flatnonzero(alto) + 1] = lib.sum()              # carico verticale costante, testa che non ruota
        m = Mesh(xy, el, t, gdl); ui = np.zeros(2 * len(xy)); ui[0::2] = alto
        s.u0 = np.zeros(2 * len(xy)); s.u0[1::2] = 0. if libera else -p / E * H * alto; f = np.zeros(m.ndof)
        if libera: f[-1] = -p * L * t
        lun = lun or L / 25
        super().__init__((m, f, ui, ui), Materiale(E=E, nu=0., ft=ft, Gf=Gf), 'grad', lun=lun, A=1., tol=1e-4)
        x = 2 * E * Gf / ft**2; l = KL * lun; assert x > l, f'troppo fragile: {x:.0f} mm < {l:.0f} mm'
        s.mat.fc = fc; s.mat.rc = np.zeros(s.ngp); xc = 0 if Gc is None else 2 * E * Gc / fc**2; b = L / nx
        assert Gc is None or xc > b, 'elementi troppo grandi per Gc'
        s.mat.Ac = 0. if Gc is None else 2 * b / (xc - b)
        s.A = np.full(s.ngp, 2 * l / (x - l)); u = np.zeros(2 * len(xy)); u[1::2] = -p / E * xy[:, 1]; q = gdl >= 0; s.u[gdl[q]] = u[q]; s.vert = np.repeat(alto, 2) * np.tile([0., 1.], len(xy)); s.rif = p * L * t; s.N0 = s.rif; s.alto = alto; s.t = t
    def eps(s, u, lam):
        m = s.m; U = np.where(m.gdl >= 0, u[np.maximum(m.gdl, 0)], s.u0 + lam * s.ui)
        return (m.B @ U[m.edof][:, None, :, None])[..., 0].reshape(-1, 3)
    def curva(s, dmax=4., passo=.05):
        try: s.run(dmax, passo); s.fine = 'fine'
        except RuntimeError as e: s.fine = str(e)
        h = np.array(s.hist)[:, :2]; h[:, 1] /= 1e3; v = np.array(s.V); return np.c_[h, np.interp(h[:, 0], v[:, 0], v[:, 1])]   # mm, kN, kN

if __name__ == '__main__':                                       # controlli con dati PROVVISORI, non quelli della prova
    from scipy.sparse import csr_matrix
    a = sys.argv; n = int(a[1]); E, ft, Gf, p = map(float, a[2:6]); fc, Gc = [float(x) if float(x) else None for x in a[6:8]] if len(a) > 6 else (None, None); t0 = time.time()
    S = Parete(E, ft, Gf, p, n=n); S.passo(0.); sig = S.ep[:, 1] * E
    S.passo(1e-3); k = S.hist[-1][1] / 1e-3; G, A, H = E / 2, 990 * 100., 1000.; I = 100 * 990**3 / 12
    print('compressione iniziale %.4f..%.4f (attesa -%.2f) | rigidezza %.1f kN/mm, trave %.1f' % (sig.min(), sig.max(), p, k / 1e3, 1e-3 / (H**3 / 12 / E / I + 1.2 * H / G / A)))
    S = Parete(E, ft, Gf, p, n=n, fc=fc, Gc=Gc); c = S.curva(); i = c[:, 1].argmax(); s2 = (S.ep @ S.mat.D)[:, 1].min()
    if '-c' in a: print(c[::4].round(2).tolist())
    print('n %d picco %.1f kN a %.2f mm; finale %.1f kN a %.2f mm; compressione max %.1f MPa; %s; %.0f s' % (n, c[i, 1], c[i, 0], c[-1, 1], c[-1, 0], s2, S.fine, time.time() - t0))
