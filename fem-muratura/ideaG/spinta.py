"""Moltiplicatore sismico di picco con danno a gradiente (nu=0), direttamente su maschera di pixel.
Peso proprio costante + forze orizzontali lam*peso. lam e' incognita; si impone lo
spostamento orizzontale medio pesato sulla massa. Unita' m, kPa, kN."""
import os, sys, time
for v in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS'): os.environ[v] = '1'
Q = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(Q)
sys.path[:0] = [P, P + '/prototipi/ideaE', P + '/prototipi/ideaF']
import numpy as np
from conci import Modello
from fem_muratura import Materiale, Mesh

E, GAMMA, FT, GF, LUN, KL = 1.5e6, 18., 60., .02, .25, 5.2   # KL*LUN: larghezza dissipativa (tarata in ideaE)

def maglia(z, h):
    ny, nx = z.shape; iy, ix = np.nonzero(z >= 0); k = iy * (nx + 1) + ix
    el = np.stack([k, k + 1, k + nx + 2, k + nx + 1], 1)
    nodi, el = np.unique(el, return_inverse=True); el = el.reshape(-1, 4)
    xy = np.stack([nodi % (nx + 1), nodi // (nx + 1)], 1) * float(h)
    lib = np.repeat(xy[:, 1] > 1e-9, 2); gdl = np.full(2 * len(xy), -1); gdl[lib] = np.arange(lib.sum())
    return Mesh(xy, el, 1., gdl), z[iy, ix]

class Spinta(Modello):
    def __init__(s, z, h, ft, lun=LUN, gf=None, tol=1e-4):
        """ft: resistenza a trazione per zona; Gf proporzionale a ft se non dato"""
        m, zona = maglia(z, h); fe = np.repeat(ft[zona], 4)
        g = np.zeros(m.ndof); q = np.zeros(m.ndof); A = GAMMA * m.w.sum(1) / 4
        for c, v in ((0, q), (1, g)):
            d = m.gdl[2 * m.el + c]; ok = d >= 0
            np.add.at(v, d[ok], np.repeat(A[:, None], 4, 1)[ok])
        s.peso, s.sisma = -g, q
        super().__init__((m, s.peso, np.zeros(2 * len(m.xy)), np.zeros(2 * len(m.xy))),
                         Materiale(E=E, nu=0., ft=FT, Gf=GF), 'grad', lun=lun, A=1., tol=tol)
        G = GF * fe / FT if gf is None else np.full(len(fe), gf)
        x = 2 * E * G / fe**2; l = KL * lun
        assert (x > l).all(), 'materiale troppo fragile per questa lunghezza interna'
        s.ft, s.A = fe, 2 * l / (x - l); s.r = fe.copy()
        s.c = q / q.sum()                                  # spostamento di controllo
        s.sb0 = None

    def newton(s, u, sb, lam, vinc, maxit=15):
        """vinc None: lam assegnato; (t, u0, ds): t.(u-u0) = ds (arco di lunghezza linearizzato)"""
        best = np.inf
        for it in range(maxit):
            s.fext = s.peso + lam * s.sisma
            R, R2, r, d, F, K = s.valuta(u, sb, 0.)
            gw = 0. if vinc is None else vinc[2] - vinc[0] @ (u - vinc[1])
            e = max(np.linalg.norm(R) / s.rif, np.linalg.norm(R2) / (s.k * FT * s.w.sum()) * np.sqrt(s.ng) * .1,
                    0 if vinc is None else abs(gw) / vinc[2])
            if e < s.tol: s.it = it; return u, sb, lam, r, d
            if not np.isfinite(e) or (it > 5 and e > 20 * best): return None
            best = min(best, e); s.its += 1
            Km = K(); Km.sort_indices(); z = np.zeros(s.ng)
            X = s.sol.solve(Km, np.stack([np.r_[R, R2], np.r_[s.sisma, z]], 1))
            dl = 0. if vinc is None else (gw - vinc[0] @ X[:s.nu, 0]) / (vinc[0] @ X[:s.nu, 1])
            X = X[:, 0] + dl * X[:, 1]; u = u + X[:s.nu]; sb = sb + X[s.nu:]; lam += dl
        return None

    def picco(s, dlam=.04, calo=.75, nmax=150, itmax=900, k=1.):
        """Curva (w, lam) fino a lam < calo*picco. k scala tutti i passi."""
        t0 = time.perf_counter(); u = np.zeros(s.nu); sb = np.zeros(s.ng); c, h = 0., 1.; pw = s.peso.copy()
        s.curva = np.zeros((1, 2)); s.fine = 'peso proprio'
        while c < 1:
            x = min(1, c + h); s.peso = x * pw; o = s.newton(u, sb, 0., None)
            if o is None:
                h /= 2
                if h < 1 / 64: s.time = time.perf_counter() - t0; s.peso = pw; return 0.
            else: c = x; u, sb, _, s.r, s.d = o
        C = [(s.c @ u, 0.)]; lam = 0.; o = None
        while o is None and dlam > 1e-4:
            o = s.newton(u, sb, dlam * k, None); dlam /= 2
        if o is None: return 0.
        du = o[0] - u, o[1] - sb, o[2]; ds = rif = np.linalg.norm(du[0])
        u, sb, lam, s.r, s.d = o; C.append((s.c @ u, lam)); s.fine = 'passi'
        while len(C) < nmax and s.its < itmax:
            n = np.linalg.norm(du[0]); q = ds / n
            o = s.newton(u + q * du[0], sb + q * du[1], lam + q * du[2], (du[0] / n, u, ds))
            if o is None:
                ds /= 2.5; s.tagli += 1
                if ds < rif / 2000: s.fine = 'stop'; break
                continue
            du = o[0] - u, o[1] - sb, o[2] - lam
            u, sb, lam, s.r, s.d = o; C.append((s.c @ u, lam))
            ds *= 1.5 if s.it <= 3 else 1. if s.it <= 5 else .7; ds = min(ds, 4 * rif)
            if lam < calo * max(x[1] for x in C): s.fine = 'calo'; break
        s.u, s.sb = u, sb; s.curva = np.array(C); s.time = time.perf_counter() - t0
        return s.curva[:, 1].max()
