"""Macro-elemento a commutazione h/p sugli stessi nodi (3^dim nodi, 2^dim celle).
Lungo ogni linea: campo = lineare a tratti + beta*(quadratico - lineare a tratti);
beta vive sui nodi condivisi (1 = sano ovunque attorno), quindi il campo resta conforme.
beta=0 ovunque: Q4/H8 fitto; beta=1 ovunque: Q9/H27 con integrazione a sottocelle.
modo: 'lin' | 'quad' | 'comm' (quadratico dove sano, a tratti dove danneggiato)
      | 'inv' (contrario, controllo). q6=True: modi incompatibili nella cella (solo 'lin')."""
import os
for v in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS'): os.environ[v] = '1'
import itertools, time, numpy as np
import fem_muratura as F
from fem_muratura import Materiale, Materiale3D, Analisi, Completo

_a = 1 / np.sqrt(3)
G1 = np.array([(c + s * _a) / 2 for c in (-1, 1) for s in (-1, 1)])      # 4 punti in [-1,1]
P = np.array([-1, 0, 1])
hat = np.maximum(0, 1 - abs(G1[:, None] - P)); dhat = np.where(abs(G1[:, None] - P) < 1, -np.sign(G1[:, None] - P), 0.)
g, dg = (G1**2 - abs(G1)) / 2, G1 - np.sign(G1) / 2
DL2 = np.array([1., -2., 1.])


class MacroMesh:
    def __init__(self, xy, griglia, num, spess, gdl, modo, soglia=0.):
        dim = self.dim = len(griglia); self.xy, self.t, self.gdl, self.modo, self.soglia = xy, spess, gdl, modo, soglia
        self.ndof = gdl.max() + 1
        E = np.stack(np.meshgrid(*[np.arange(0, k, 2) for k in griglia], indexing='ij'), -1).reshape(-1, dim)
        loc = np.array(list(itertools.product(range(3), repeat=dim))); self.el = num(E[:, None] + loc)
        ne, nq = self.el.shape
        gp = np.array(list(itertools.product(range(4), repeat=dim)))
        self.cen, self.D = [], []                 # per ogni S: nodo-centro e derivate di forma (ng,dim,nq)
        self.N = []
        for S in itertools.product((0, 1), repeat=dim):
            c = loc.copy(); D = np.ones((len(gp), dim, nq)); N = np.ones((len(gp), nq))
            for d in range(dim):
                f = np.outer(g, DL2) if S[d] else hat; df = np.outer(dg, DL2) if S[d] else dhat
                if S[d]: c[:, d] = 1
                N *= f[gp[:, d]][:, loc[:, d]]
                for k in range(dim): D[:, k] *= (df if k == d else f)[gp[:, d]][:, loc[:, d]]
            self.cen.append((c @ 3**np.arange(dim)[::-1]).astype(int)); self.D.append(D); self.N.append(N)
        self.edof = (dim * self.el[:, :, None] + np.arange(dim)).reshape(ne, -1)
        self.egdl = gdl[self.edof]
        self.sano = np.ones(ne, bool)
        self.B = np.zeros((ne, len(gp), 3 if dim == 2 else 6, nq * dim)); self.w = np.zeros((ne, len(gp)))
        self.xg = np.zeros((ne, len(gp), dim))
        self.calcola(np.arange(ne))
        ncel = 2**dim
        cel = np.zeros(len(gp), int)
        for d in range(dim): cel = 2 * cel + (gp[:, d] >= 2)
        W = np.stack([self.w[:, cel == c].sum(1) for c in range(ncel)], 1) / (spess if dim == 2 else 1)
        self.lchg = (W**(1 / dim))[:, cel].ravel()
        self.lch = self.lchg.reshape(ne, -1).mean(1)

    def beta_nodi(self):
        if self.modo == 'lin': return np.zeros(len(self.xy))
        if self.modo == 'quad': return np.ones(len(self.xy))
        b = np.ones(len(self.xy)); b[self.el[~self.sano].ravel()] = 0
        return b if self.modo == 'comm' else 1 - b

    def calcola(self, el):
        b = self.beta_nodi()[self.el[el]]; dim = self.dim
        dN = np.zeros((len(el),) + self.D[0].shape); N = np.zeros((len(el),) + self.N[0].shape)
        for k, (c, D, N0) in enumerate(zip(self.cen, self.D, self.N)):
            bb = b[:, None, c] if k else np.ones((len(el), 1, len(c)))
            dN += bb[:, None] * D; N += bb * N0
        X = self.xy[self.el[el]]
        J = dN @ X[:, None]
        self.w[el] = np.linalg.det(J) * (self.t if dim == 2 else 1) / 2**dim    # pesi: mezza cella
        assert self.w[el].min() > 0
        G = np.linalg.solve(J, dN); B = np.zeros((len(el),) + self.B.shape[1:])
        self.xg[el] = N @ X
        if dim == 2:
            B[:, :, 0, 0::2] = G[:, :, 0]; B[:, :, 1, 1::2] = G[:, :, 1]
            B[:, :, 2, 0::2] = G[:, :, 1]; B[:, :, 2, 1::2] = G[:, :, 0]
        else:
            x, y, z = G[:, :, 0], G[:, :, 1], G[:, :, 2]
            B[:, :, 0, 0::3] = x; B[:, :, 1, 1::3] = y; B[:, :, 2, 2::3] = z
            B[:, :, 3, 0::3] = y; B[:, :, 3, 1::3] = x
            B[:, :, 4, 1::3] = z; B[:, :, 4, 2::3] = y
            B[:, :, 5, 0::3] = z; B[:, :, 5, 2::3] = x
        self.B[el] = B

    def commuta(self, dmax):
        """dmax per macro; restituisce True se qualche macro ha cambiato stato."""
        if self.modo in ('lin', 'quad'): return False
        n = self.sano & (dmax > self.soglia)
        if not n.any(): return False
        self.sano &= ~n
        nod = np.zeros(len(self.xy), bool); nod[self.el[n].ravel()] = True
        self.calcola(np.flatnonzero(nod[self.el].any(1)))
        return True


def con_q6(M):
    """Aggiunge i modi incompatibili di Wilson-Taylor per cella Q4 (o H8), come gdl propri.
    M: MacroMesh 'lin'. Correzione di Taylor: media nulla di B_inc nella cella."""
    dim, ne, ng = M.dim, *M.w.shape
    gp = np.array(list(itertools.product(range(4), repeat=dim)))
    cel = np.zeros(ng, int)
    for d in range(dim): cel = 2 * cel + (gp[:, d] >= 2)
    s = np.array([-_a, _a, -_a, _a])[gp]             # coordinate locali della cella
    nc = 2**dim; nv = M.B.shape[2]; q0 = M.B.shape[3]
    # J della cella dalla B lineare: dN/dxi_loc = dN/dxi_macro / 2
    J = M.D[0] @ M.xy[M.el][:, None] / 2
    Bi = np.zeros((ne, ng, nv, nc * dim * dim))
    for c in range(nc):
        k = np.flatnonzero(cel == c); J0 = J[:, k].mean(1); j0 = np.linalg.det(J0); jg = np.linalg.det(J[:, k])
        for a in range(dim):                         # modo 1 - xi_a^2
            dloc = np.zeros((ne, len(k), dim)); dloc[:, :, a] = -2 * s[k, a]
            G = np.linalg.solve(J0[:, None], dloc[..., None])[..., 0] * (j0[:, None] / jg)[:, :, None]
            for d in range(dim):
                B = np.zeros((ne, len(k), nv))
                B[:, :, d] = G[:, :, d]
                if dim == 2: B[:, :, 2] = G[:, :, 1 - d]
                else:
                    for v, (i, j) in ((3, (0, 1)), (4, (1, 2)), (5, (0, 2))):
                        if d == i: B[:, :, v] = G[:, :, j]
                        if d == j: B[:, :, v] = G[:, :, i]
                Bi[:, k, :, (c * dim + a) * dim + d] = B.transpose(1, 0, 2)
    M.B = np.concatenate([M.B, Bi], 3)
    n0, nU = M.ndof, len(M.gdl); m = Bi.shape[3]
    M.edof = np.concatenate([M.edof, nU + np.arange(ne * m).reshape(ne, m)], 1)
    # testa: mantiene numerazione dei gdl; i nuovi in coda
    M.gdl = np.concatenate([M.gdl, n0 + np.arange(ne * m)]); M.ndof = n0 + ne * m
    M.egdl = M.gdl[M.edof]; M.extra = ne * m
    return M


def q9_std(M):
    """Q9/H27 classico: 3 punti di Gauss per direzione, lch = lato macro / 2 (come le celle)."""
    dim = M.dim; x, w = np.polynomial.legendre.leggauss(3)
    L = np.stack([x * (x - 1) / 2, 1 - x**2, x * (x + 1) / 2], 1); dL = np.stack([x - .5, -2 * x, x + .5], 1)
    gp = np.array(list(itertools.product(range(3), repeat=dim))); loc = gp
    dN = np.ones((len(gp), dim, len(loc))); N = np.ones((len(gp), len(loc)))
    for d in range(dim):
        N *= L[gp[:, d]][:, loc[:, d]]
        for k in range(dim): dN[:, k] *= (dL if k == d else L)[gp[:, d]][:, loc[:, d]]
    X = M.xy[M.el]; J = dN @ X[:, None]
    ne, ng = len(X), len(gp)
    M.w = np.linalg.det(J) * w[gp].prod(1) * (M.t if dim == 2 else 1); M.xg = N @ X
    G = np.linalg.solve(J, np.broadcast_to(dN, (ne,) + dN.shape)); B = np.zeros((ne, ng, 3 if dim == 2 else 6, len(loc) * dim))
    if dim == 2: T = [(0, 0, 0), (1, 1, 1), (2, 0, 1), (2, 1, 0)]
    else: T = [(0, 0, 0), (1, 1, 1), (2, 2, 2), (3, 0, 1), (3, 1, 0), (4, 1, 2), (4, 2, 1), (5, 0, 2), (5, 2, 0)]
    for v, c, k in T: B[:, :, v, c::dim] = G[:, :, k]
    M.B = B; A = M.w.sum(1) / (M.t if dim == 2 else 1)
    M.lch = A**(1 / dim) / 2; M.lchg = np.repeat(M.lch, ng); M.modo = 'quad'
    return M


class AnalisiC(Analisi):
    def __init__(self, mesh, mat, fext, u_imp, reaz, **k):
        x = getattr(mesh, 'extra', 0); z = np.zeros(x)
        super().__init__(mesh, mat, np.r_[fext, z], np.r_[u_imp, z], np.r_[reaz, z], solutore='pardiso', **k)
        self.A = mat.ammorbidimento(mesh.lchg); self.cambi = 0

    def passo(self, lam, maxit=25, secante=False):
        """Dopo la convergenza si commutano i macro appena danneggiati e si riequilibra."""
        stato = (self.u, self.r, self.d, self.lam, len(self.hist), getattr(self, 'du', None), getattr(self, 'dl', None))
        u0, l0 = self.u, self.lam; r0 = self.r
        sano0 = self.m.sano.copy(); ok = super().passo(lam, maxit, secante)
        giri = 0
        while ok and self.m.commuta(self.d.reshape(-1, self.ng).max(1)):
            self.sol.B, self.sol.w = self.m.B, self.m.w; self.cambi += 1; giri += 1
            u1, r1 = self.u, self.r
            self.hist.pop(); self.storia_d.pop()
            self.r = r0                               # riparte dalla storia a inizio passo
            du, dl_ = getattr(self, 'du', None), getattr(self, 'dl', None)
            self.lam = lam; ok = super().passo(lam, maxit, secante)     # stesso lam: niente predittore
            if ok and lam > l0: self.du, self.dl = self.u - u0, lam - l0
        if not ok:
            self.u, self.r, self.d, self.lam = stato[:4]
            del self.hist[stato[4]:], self.storia_d[stato[4]:]
            if stato[5] is not None: self.du, self.dl = stato[5:]
            if (self.m.sano != sano0).any():          # annulla la commutazione del passo fallito
                self.m.sano = sano0; self.m.calcola(np.arange(len(self.m.el)))
        return ok

    def carico_iniziale(self, **k):
        super().carico_iniziale(**k)

    def fessure(self):
        m = self.m; U = np.where(m.gdl >= 0, self.u[np.maximum(m.gdl, 0)], self.lam * self.u_imp)
        s = (m.B @ U[m.edof][:, None, :, None])[..., 0].reshape(-1, self.nv) @ self.mat.D
        if m.dim == 2: s1 = (s[:, 0] + s[:, 1]) / 2 + np.hypot((s[:, 0] - s[:, 1]) / 2, s[:, 2])
        else:
            i, j = self.mat.IV; T = np.empty((len(s), 3, 3)); T[:, i, j] = s; T[:, j, i] = s; s1 = np.linalg.eigvalsh(T)[:, 2]
        return self.d * np.maximum(s1, 0) / self.mat.E


def problema(geo, n, tipo, soglia=0., **k):
    """tipo: lin quad comm inv q6 q9"""
    modo = tipo if tipo in ('lin', 'quad', 'comm', 'inv') else 'lin'
    if geo == 'pilastro':
        M, f, ui, re = F.pilastro(n, m=1, **k); xy, gr, num, t = M.xy, M.griglia, M.num, 1.
    else:
        ns = 16 * n if geo == 'arco' else n
        M, f, ui, re = F.pannello(n, **k) if geo == 'pannello' else F.arco(ns, n, **k); xy, t = M.xy, M.t
        # nell'arco le direzioni (s, r) danno J<0 se non si inverte l'ordine
        gr = (n, ns)
        num = (lambda a: a[..., 1] * (n + 1) + a[..., 0]) if geo == 'pannello' else (lambda a: a[..., 1] * (n + 1) + a[..., 0])
    if geo == 'arco': gr = (ns, n); num = lambda a: a[..., 0] * (n + 1) + a[..., 1]    # J > 0
    m = MacroMesh(xy, gr, num, t, M.gdl, modo, soglia)
    if tipo == 'q6': con_q6(m)
    if tipo == 'q9': q9_std(m)
    return m, f, ui, re


def lancia(geo, n, tipo, lam, dl, soglia=0., salva=True, mat=None, **k):
    mat = mat or (Materiale3D() if geo == 'pilastro' else Materiale())
    a = AnalisiC(problema(geo, n, tipo, soglia, **k)[0], mat, *problema(geo, n, tipo, soglia, **k)[1:]).run(lam, dl)
    if salva:
        os.makedirs('ris', exist_ok=True)
        np.savez_compressed(f'ris/{geo}_{n}_{tipo}{soglia or ""}.npz', hist=np.array(a.hist), d=a.d, e=a.fessure(), x=a.m.xg.reshape(-1, a.m.dim), w=a.m.w.ravel(), its=a.its)
    print(f'{geo} {n} {tipo:5s} gdl={a.m.ndof} its={a.its} tagli={a.tagli} sec={getattr(a,"secanti",0)} cambi={a.cambi} t={a.time:.1f} '
          f'(fatt {a.t["fattorizza"]:.1f} mat {a.t["materiale"]:.1f}) V={a.hist[-1][1]/1e3:.2f} sani={a.m.sano.mean():.2f}', flush=True)
    return a

if __name__ == '__main__':
    import sys
    geo, n, tipo, lam, dl = sys.argv[1:6]
    lancia(geo, int(n), tipo, float(lam), float(dl), float(sys.argv[6]) if len(sys.argv) > 6 else 0.)
