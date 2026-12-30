"""FEM non lineare per muratura con condensazione gerarchica "pigra".

Materiale: danno a sola trazione (Rankine su tensione effettiva, split spettrale
s+/s-, ammorbidimento esponenziale, crack band). Q4 in stato piano di tensione.

Solutori del sistema tangente (stesso Newton, stesso residuo, stessa tolleranza):
  'splu'    FEM completo, SuperLU (scipy)
  'pardiso' FEM completo, Intel MKL Pardiso (pypardiso)
  'albero'  condensazione gerarchica; si ricondensano solo i blocchi la cui
            rigidezza tangente e' cambiata piu' di `soglia` (relativa a E).
Il residuo e' sempre valutato sulla mesh completa: `soglia` influenza il numero
di iterazioni, non l'equilibrio della soluzione a convergenza.

Unita': N, mm, MPa.
"""
import time
import numpy as np
import scipy.sparse as sp
from scipy.sparse.linalg import splu
from scipy.linalg.lapack import dgetrf, dgetrs


class Materiale:
    def __init__(self, E=1500., nu=0.2, ft=0.10, Gf=0.02):
        self.E, self.nu, self.ft, self.Gf = E, nu, ft, Gf
        self.D = E / (1 - nu**2) * np.array([[1, nu, 0], [nu, 1, 0], [0, 0, (1 - nu) / 2]])

    def ammorbidimento(self, lch):
        x = 2 * self.E * self.Gf / self.ft**2
        if np.any(lch >= x):
            raise ValueError(f"elementi troppo grandi: servono < {x:.0f} mm")
        return 2 * lch / (x - lch)          # A nella legge d(r)

    def risposta(self, eps, r_old, A, tangente=True, secante=False):
        """eps (N,3), r_old (N,), A (N,) -> sig, r, d, Dt"""
        s = eps @ self.D
        c, R0 = 0.5 * (s[:, 0] + s[:, 1]), 0.5 * (s[:, 0] - s[:, 1])
        R = np.hypot(R0, s[:, 2])
        s1, s2 = c + R, c - R
        Rs = np.maximum(R, 1e-12)
        c2, s2t = R0 / Rs, s[:, 2] / Rs     # cos 2t, sin 2t
        zero = R < 1e-12
        c2[zero], s2t[zero] = 1., 0.
        # tensori n1xn1 e n2xn2 (Voigt: xx, yy, xy)
        m1 = np.stack([(1 + c2) / 2, (1 - c2) / 2, s2t / 2], 1)
        m2 = np.stack([(1 - c2) / 2, (1 + c2) / 2, -s2t / 2], 1)
        p1, p2 = np.maximum(s1, 0), np.maximum(s2, 0)
        sp_ = p1[:, None] * m1 + p2[:, None] * m2
        r = np.maximum(r_old, s1)
        ft = self.ft
        ex = np.exp(-A * (r - ft) / ft)
        d = 1 - ft / r * ex
        sig = s - d[:, None] * sp_
        if not tangente:
            return sig, r, d, None
        Dt = np.broadcast_to(self.D, (len(s), 3, 3)).copy()
        att = np.flatnonzero((d > 0) & (s1 > 0))
        if len(att):
            a = att
            w = np.array([1., 1., 2.])      # contrazione in Voigt sulle tensioni
            M1, M2 = m1[a], m2[a]
            g = np.where(R[a] > 1e-9, (p1[a] - p2[a]) / (2 * Rs[a]), (s1[a] > 0) * 1.)
            q = np.stack([-s2t[a] / 2, s2t[a] / 2, c2[a] / 2], 1)  # (n1xn2)sym
            H1, H2 = (s1[a] > 0) * 1., (s2[a] > 0) * 1.
            P = (H1[:, None, None] * M1[:, :, None] * (M1 * w)[:, None, :]
                 + H2[:, None, None] * M2[:, :, None] * (M2 * w)[:, None, :]
                 + (2 * g)[:, None, None] * q[:, :, None] * (q * w)[:, None, :])
            Q = d[a][:, None, None] * P
            if not secante:
                car = (s1[a] > r_old[a])
                dp = car * ex[a] * (ft / r[a]**2 + A[a] / r[a])
                Q += dp[:, None, None] * sp_[a][:, :, None] * (M1 * w)[:, None, :]
            Dt[a] -= Q @ self.D
        return sig, r, d, Dt


class Materiale3D(Materiale):
    """Stessa legge in 3D. Voigt: xx yy zz xy yz zx, scorrimenti ingegneristici."""
    IV = (np.array([0, 1, 2, 0, 1, 2]), np.array([0, 1, 2, 1, 2, 0]))

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        G = self.E / 2 / (1 + self.nu); l = self.E * self.nu / (1 + self.nu) / (1 - 2 * self.nu)
        self.D = np.diag([2 * G] * 3 + [G] * 3); self.D[:3, :3] += l

    def risposta(self, eps, r_old, A, tangente=True, secante=False):
        i, j = self.IV
        s = eps @ self.D; ft = self.ft; r = r_old.copy()
        # maggiorazione di Gershgorin: evita gli autovalori dove non servono
        sup = np.max([s[:, 0] + abs(s[:, 3]) + abs(s[:, 5]), s[:, 1] + abs(s[:, 3]) + abs(s[:, 4]),
                      s[:, 2] + abs(s[:, 4]) + abs(s[:, 5])], axis=0)
        a = np.flatnonzero((sup > r_old) | ((r_old > ft) & (sup > 0)))
        T = np.empty((len(a), 3, 3)); T[:, i, j] = s[a]; T[:, j, i] = s[a]
        va, ve = np.linalg.eigh(T)
        r[a] = np.maximum(r_old[a], va[:, 2])
        ex = np.exp(-A * (r - ft) / ft); d = 1 - ft / r * ex
        k = (d[a] > 0) & (va[:, 2] > 0); a, va, ve = a[k], va[k], ve[k]
        p = np.maximum(va, 0); da = d[a]
        spl = np.einsum('na,nka,nka->nk', p, ve[:, i], ve[:, j])
        sig = s.copy(); sig[a] -= da[:, None] * spl
        if not tangente:
            return sig, r, d, None
        Dt = np.broadcast_to(self.D, (len(s), 6, 6)).copy()
        if len(a):
            w = np.array([1., 1, 1, 2, 2, 2]); P = np.zeros((len(a), 6, 6))
            for x in range(3):
                for y in range(x, 3):
                    q = (ve[:, i, x] * ve[:, j, y] + ve[:, i, y] * ve[:, j, x]) / 2
                    dv = va[:, y] - va[:, x]
                    g = (va[:, x] > 0) * 1.
                    if x != y:
                        ok = dv > 1e-9
                        g[ok] = (p[ok, y] - p[ok, x]) / dv[ok]; g *= 2
                    P += (g[:, None] * q)[:, :, None] * (q * w)[:, None, :]
                    if x == y == 2:
                        n1 = q * w
            Q = da[:, None, None] * P
            if not secante:
                dp = (va[:, 2] > r_old[a]) * ex[a] * (ft / r[a]**2 + A[a] / r[a])
                Q += (dp[:, None] * spl)[:, :, None] * n1[:, None, :]
            Dt[a] -= Q @ self.D
        return sig, r, d, Dt


class Mesh:
    """xy (nn,2), el (ne,4). `gdl` (2nn,) mappa sui gdl ridotti: >=0 libero, -1 imposto."""
    def __init__(self, xy, el, spess, gdl):
        self.xy, self.el, self.t, self.gdl = xy, el, spess, gdl
        self.ndof = gdl.max() + 1
        ne = len(el)
        a = 1 / np.sqrt(3)
        self.B = np.zeros((ne, 4, 3, 8))
        self.w = np.zeros((ne, 4))
        X = xy[el]
        for k, (xi, et) in enumerate([(-a, -a), (a, -a), (a, a), (-a, a)]):
            dN = 0.25 * np.array([[-(1 - et), 1 - et, 1 + et, -(1 + et)],
                                  [-(1 - xi), -(1 + xi), 1 + xi, 1 - xi]])
            J = dN @ X
            self.w[:, k] = np.linalg.det(J) * spess
            G = np.linalg.solve(J, np.broadcast_to(dN, (ne, 2, 4)))
            self.B[:, k, 0, 0::2] = G[:, 0]
            self.B[:, k, 1, 1::2] = G[:, 1]
            self.B[:, k, 2, 0::2] = G[:, 1]
            self.B[:, k, 2, 1::2] = G[:, 0]
        assert self.w.min() > 0
        self.lch = np.sqrt(self.w.sum(1) / spess)
        self.edof = np.stack([2 * el, 2 * el + 1], 2).reshape(ne, 8)
        self.egdl = gdl[self.edof]
        self.blocchi = None                 # facoltativo: elemento -> foglia


class Mesh3D:
    """Esaedri a 8 nodi su griglia regolare n x n x nz, lato h; blocchi m^3."""
    def __init__(self, n, nz, h, m=4):
        self.griglia, self.passo = (n, n, nz), m
        I = np.stack(np.meshgrid(*[np.arange(k + 1) for k in self.griglia], indexing='ij'), -1).reshape(-1, 3)
        self.ijk, self.xy = I, I * float(h)
        num = lambda a: (a[..., 0] * (n + 1) + a[..., 1]) * (nz + 1) + a[..., 2]
        self.num = num
        E = np.stack(np.meshgrid(*[np.arange(k) for k in self.griglia], indexing='ij'), -1).reshape(-1, 3)
        v = np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]])
        self.el = num(E[:, None] + v)
        b = E // m
        self.blocchi = (b[:, 0] * 1000 + b[:, 1]) * 1000 + b[:, 2]
        ne = len(E); s = 2 * v - 1; B = np.zeros((8, 6, 24))
        for k, g in enumerate(s / np.sqrt(3)):
            q = 1 + s * g
            G = s * np.stack([q[:, 1] * q[:, 2], q[:, 0] * q[:, 2], q[:, 0] * q[:, 1]], 1) / 8 * 2 / h
            x, y, z = G.T
            B[k, 0, 0::3] = x; B[k, 1, 1::3] = y; B[k, 2, 2::3] = z
            B[k, 3, 0::3] = y; B[k, 3, 1::3] = x
            B[k, 4, 1::3] = z; B[k, 4, 2::3] = y
            B[k, 5, 0::3] = z; B[k, 5, 2::3] = x
        self.B = np.broadcast_to(B, (ne, 8, 6, 24))
        self.w = np.full((ne, 8), h**3 / 8)
        self.lch = np.full(ne, float(h))
        self.edof = (3 * self.el[:, :, None] + np.arange(3)).reshape(ne, 24)

    def imposta(self, gdl):
        self.gdl, self.ndof, self.egdl = gdl, gdl.max() + 1, gdl[self.edof]


class Completo:
    """FEM completo: assembla e fattorizza tutto a ogni aggiornamento."""
    def __init__(self, mesh, tipo):
        self.tipo, n = tipo, mesh.ndof
        q = mesh.egdl.shape[1]
        i = np.repeat(mesh.egdl, q, 1).ravel()
        j = np.tile(mesh.egdl, (1, q)).ravel()
        self.ok = (i >= 0) & (j >= 0)
        i, j = i[self.ok].astype(np.int64), j[self.ok]
        if tipo == 'pardiso':               # CSR
            u, self.pos = np.unique(i * n + j, return_inverse=True)
            righe, self.ind = np.divmod(u, n)
        else:                               # CSC
            u, self.pos = np.unique(j * n + i, return_inverse=True)
            righe, self.ind = np.divmod(u, n)
        self.ptr = np.concatenate([[0], np.cumsum(np.bincount(righe, minlength=n))])
        self.n = n
        self.B, self.w = mesh.B, mesh.w
        self.rifatti = self.possibili = 0
        if tipo == 'pardiso':
            from pypardiso import PyPardisoSolver
            self.ps = PyPardisoSolver(mtype=1)   # struttura simmetrica
            self.analizzato = False

    def aggiorna(self, Dt, esatto=False):
        K = rigidezze(self.B, self.w, Dt)
        v = np.bincount(self.pos, K.reshape(-1)[self.ok], len(self.ind))
        if self.tipo == 'pardiso':
            self.K = sp.csr_matrix((v, self.ind, self.ptr), (self.n, self.n))
            if not self.analizzato:
                self.ps.set_phase(11); self.ps._call_pardiso(self.K, np.zeros((self.n, 1)))
                self.analizzato = True
            self.ps.set_phase(22); self.ps._call_pardiso(self.K, np.zeros((self.n, 1)))
        else:
            K = sp.csc_matrix((v, self.ind, self.ptr), (self.n, self.n))
            self.lu = splu(K, permc_spec='MMD_AT_PLUS_A', diag_pivot_thresh=0.01,
                           options=dict(SymmetricMode=True))

    def risolvi(self, f):
        if self.tipo == 'pardiso':
            self.ps.set_phase(33)
            return self.ps._call_pardiso(self.K, f.reshape(-1, 1)).ravel()
        return self.lu.solve(f)


def rigidezze(B, w, Dt):
    ne, ng, nv, q = B.shape
    DB = (Dt.reshape(ne, ng, nv, nv) @ B) * w[:, :, None, None]
    return B.reshape(ne, ng * nv, q).transpose(0, 2, 1) @ DB.reshape(ne, ng * nv, q)


class Albero:
    """Bisezione ricorsiva degli elementi; ogni nodo elimina i gdl interni e passa
    al padre il complemento di Schur. Vale per qualsiasi geometria."""
    def __init__(self, mesh, foglia=64, soglia=0., E=1., lati=False, u_imp=None):
        self.mesh, self.soglia = mesh, soglia * E
        cen = mesh.xy[mesh.el].mean(1)
        self.nodi = []                      # ordine: figli prima dei padri
        self.foglie = []

        bl = mesh.blocchi
        if bl is not None:                  # si taglia solo fra blocchi
            bl = np.unique(bl, return_inverse=True)[1]; nb = np.bincount(bl)
            cen = np.stack([np.bincount(bl, c) / nb for c in cen.T], 1)[bl]

        def dividi(e):
            if (len(e) <= foglia) if bl is None else (bl[e] == bl[e[0]]).all():
                nodo = dict(e=e, figli=[], g=np.unique(mesh.egdl[e]))
                self.foglie.append(len(self.nodi))
            else:
                c = cen[e]
                o = np.argsort(c[:, np.argmax(np.ptp(c, axis=0))], kind='stable')
                h = len(e) // 2
                if bl is not None:
                    x = c[o, np.argmax(np.ptp(c, axis=0))]
                    t = np.flatnonzero(np.diff(x) > 1e-6) + 1
                    h = t[np.argmin(abs(t - h))]
                f = [dividi(np.sort(e[o[:h]])), dividi(np.sort(e[o[h:]]))]
                nodo = dict(e=None, figli=f, g=None)
            self.nodi.append(nodo)
            return len(self.nodi) - 1
        dividi(np.arange(len(mesh.el)))
        self.di_el = np.zeros(len(mesh.el), int)
        self.padre = np.full(len(self.nodi), -1)
        for k, nd in enumerate(self.nodi):
            for f in nd['figli']:
                self.padre[f] = k
        for k in self.foglie:
            nd = self.nodi[k]
            nd['g'] = nd['g'][nd['g'] >= 0]; nd['g0'] = nd['g']; nd['C'] = None
            self.di_el[nd['e']] = k
        self.tot = np.bincount(np.concatenate([self.nodi[k]['g'] for k in self.foglie]),
                               minlength=mesh.ndof)
        for k in range(len(self.nodi)):
            self.simbolica(k)
        self.u_imp = u_imp
        self.lati = [] if not lati else self.trova_facce() if hasattr(mesh, 'ijk') else self.trova_lati()
        self.C = None
        if self.lati:
            self.vincola(range(len(self.foglie)))
        self.Dref = None
        self.rifatti = self.possibili = 0

    def simbolica(self, k):
        nd, mesh = self.nodi[k], self.mesh
        if nd['figli']:
            a, b = (self.nodi[f] for f in nd['figli'])
            g = np.union1d(a['b'], b['b'])
            cnt = np.zeros(len(g), int)
            for x in (a, b):
                cnt[np.searchsorted(g, x['b'])] += x['cb']
        else:
            g = nd['g']; cnt = np.ones(len(g), int)
        # un gdl si elimina quando sono presenti tutte le foglie che lo toccano
        fin = cnt == self.tot[g]
        nd['i'], nd['b'], nd['cb'] = g[fin], g[~fin], cnt[~fin]
        ord_ = np.concatenate([g[fin], g[~fin]])
        nd['n'], nd['ni'] = len(ord_), int(fin.sum())
        loc = np.zeros(mesh.ndof + 1, int); loc[ord_] = np.arange(len(ord_))
        if nd['figli']:
            nd['m'] = [loc[self.nodi[f]['b']] for f in nd['figli']]
            return
        if nd['C'] is None:
            nd['perm'] = None; n = nd['n']
        else:                               # front sui gdl completi, poi C^T F C
            nd['perm'] = nd['C'][:, np.searchsorted(g, ord_)]
            loc[nd['g0']] = np.arange(len(nd['g0'])); n = len(nd['g0'])
        eg = mesh.egdl[nd['e']]
        l, q = loc[eg], eg.shape[1]
        i = np.repeat(l, q, 1).ravel(); j = np.tile(l, (1, q)).ravel()
        nd['ok'] = ((np.repeat(eg, q, 1) >= 0) & (np.tile(eg, (1, q)) >= 0)).ravel()
        nd['ij'], nd['nf'] = (i + j * n)[nd['ok']], n

    def trova_lati(self, ncap=3):
        """Lati interni fra due foglie: si tengono ncap nodi (interpolazione
        quadratica), gli altri diventano dipendenti finche' il lato e' 'grosso'."""
        m, per = self.mesh, {}
        tocca = [set() for _ in m.xy]
        for q, k in enumerate(self.foglie):
            for v in np.unique(m.el[self.nodi[k]['e']]):
                tocca[v].add(q)
        for v, t in enumerate(tocca):
            t = sorted(t)
            for i in range(len(t)):
                for j in range(i + 1, len(t)):
                    per.setdefault((t[i], t[j]), []).append(v)
        gd = m.gdl.reshape(-1, 2)
        nus = np.bincount(m.gdl[m.gdl >= 0], minlength=m.ndof)
        lati = []
        for (p, q), v in per.items():
            v = np.array(v)
            if len(v) < 2 * ncap - 1 or (gd[v] < 0).any() or (nus[gd[v]] > 1).any():
                continue
            X = m.xy[v]; o = np.argsort((X - X.mean(0)) @ np.linalg.svd(X - X.mean(0))[2][0])
            v = v[o]
            s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(m.xy[v], axis=0), axis=1))])
            cap = np.round(np.linspace(0, len(v) - 1, ncap)).astype(int)
            dip = np.setdiff1d(np.arange(len(v)), cap)
            if any(len(tocca[x]) != 2 for x in v[dip]):
                continue
            W = np.ones((len(dip), ncap))
            for a in range(ncap):
                for b in range(ncap):
                    if a != b:
                        W[:, a] *= (s_[dip] - s_[cap[b]]) / (s_[cap[a]] - s_[cap[b]])
            lati.append(dict(f=(p, q), dip=gd[v[dip]], cap=gd[v[cap]], W=W, grosso=True))
        for l in lati:
            n = len(l['dip'])
            l['t'] = [np.concatenate(x) for x in zip(*[
                (np.repeat(l['dip'][:, c], ncap), np.tile(l['cap'][:, c], n), l['W'].ravel()) for c in (0, 1)])]
            l['dip'] = l['dip'].ravel(); l['c'] = np.zeros(2 * n)
        return lati

    def trova_facce(self):
        """3D su griglia: nei nodi condivisi fra blocchi (facce e spigoli) restano
        liberi quelli con indici pari; gli altri seguono l'interpolazione quadratica
        prodotto. Raggruppati per insieme di blocchi che li toccano."""
        m, p = self.mesh, self.mesh.passo
        assert p == 4
        I = m.ijk; nb = [g // p for g in m.griglia]
        pos = {k: q for q, k in enumerate(self.foglie)}
        q_el = np.array([pos[k] for k in self.di_el])
        leaf = {}
        for e, q in enumerate(q_el):
            leaf[tuple(m.ijk[m.el[e, 0]] // p)] = q
        gd = m.gdl.reshape(-1, 3); ui = self.u_imp.reshape(-1, 3)
        gruppi = {}
        L = {1: (.375, .75, -.125), 3: (-.125, .75, .375)}
        for v in np.flatnonzero((I % 2 == 1).any(1)):
            a = I[v]
            blk = [[x // p] if x % p else [y for y in (x // p - 1, x // p) if 0 <= y < nb[d]]
                   for d, x in enumerate(a)]
            f = tuple(sorted(leaf[i, j, k] for i in blk[0] for j in blk[1] for k in blk[2]))
            if len(f) > 1:
                gruppi.setdefault(f, []).append(v)
        lati = []
        for f, vs in gruppi.items():
            i, j, w, dip, c0 = [], [], [], [], []
            for v in vs:
                a = I[v]
                op = [[(x, 1.)] if x % 2 == 0 else [(x // p * p + 2 * t, L[x % p][t]) for t in range(3)] for x in a]
                M = [(m.num(np.array([x, y, z])), wx * wy * wz) for x, wx in op[0] for y, wy in op[1] for z, wz in op[2]]
                for d in range(3):
                    s = gd[v, d]
                    if s < 0 or np.count_nonzero(gd[v] == s) > 1 or s == gd[-1, 2]:
                        continue            # nodo imposto o gdl condiviso
                    c = 0.
                    for n, x in M:
                        if gd[n, d] >= 0:
                            i.append(s); j.append(gd[n, d]); w.append(x)
                        else:
                            c += x * ui[n, d]
                    dip.append(s); c0.append(c)
            if dip:
                lati.append(dict(f=f, t=(np.array(i, int), np.array(j, int), np.array(w)),
                                 dip=np.array(dip), c=np.array(c0), grosso=True))
        return lati

    def vincola(self, foglie):
        """Ricostruisce vincoli e parte simbolica per le foglie date (indici) e antenati."""
        nd_g = self.mesh.ndof
        i, j, w = [], [], []
        dip = np.zeros(nd_g, bool); self.c0 = np.zeros(nd_g)   # u = C u + c0 lam
        for l in self.lati:
            if l['grosso']:
                dip[l['dip']] = True; self.c0[l['dip']] = l['c']
                for a, x in zip((i, j, w), l['t']):
                    a.append(x)
        lib = np.flatnonzero(~dip)
        i.append(lib); j.append(lib); w.append(np.ones(len(lib)))
        self.C = sp.csr_matrix((np.concatenate(w), (np.concatenate(i), np.concatenate(j))), (nd_g, nd_g))
        self.CT = self.C.T.tocsr()
        self.attivi = len(lib)
        da = np.zeros(len(self.nodi), bool)
        for q in foglie:
            k = self.foglie[q]; nd = self.nodi[k]
            Cl = self.C[nd['g0']]
            nd['g'] = np.unique(Cl.indices)
            nd['C'] = Cl[:, nd['g']].toarray() if len(nd['g']) < len(nd['g0']) else None
            while k >= 0 and not da[k]:
                da[k] = True; k = self.padre[k]
        self.tot = np.bincount(np.concatenate([self.nodi[k]['g'] for k in self.foglie]), minlength=nd_g)
        for k in np.flatnonzero(da):
            self.simbolica(k)
        self.forzate = np.array([self.foglie[q] for q in foglie], int)

    def apri_lati(self, d_el, soglia_d):
        """Raffina i lati accanto a foglie con danno oltre soglia. True se cambia."""
        if not self.lati:
            return False
        dm = np.array([d_el[self.nodi[k]['e']].max() for k in self.foglie])
        f = set()
        for l in self.lati:
            if l['grosso'] and dm[list(l['f'])].max() > soglia_d:
                l['grosso'] = False; f.update(l['f'])
        if f:
            self.vincola(sorted(f))
        return bool(f)

    def aggiorna(self, Dt, esatto=False):
        ne = len(self.mesh.el)
        if self.Dref is None:
            sporche = np.array(self.foglie)
            self.Dref = Dt.copy()
        else:
            diff = np.abs(Dt - self.Dref).reshape(ne, -1).max(1)
            sporche = np.unique(self.di_el[diff > (0. if esatto else self.soglia)])
        if self.C is not None and len(self.forzate):
            sporche = np.union1d(sporche, self.forzate); self.forzate = self.forzate[:0]
        self.possibili += len(self.foglie); self.rifatti += len(sporche)
        if not len(sporche):
            return
        el = np.concatenate([self.nodi[k]['e'] for k in sporche])
        ng = self.mesh.B.shape[1]
        gp = (el[:, None] * ng + np.arange(ng)).ravel()
        self.Dref[gp] = Dt[gp]
        K = rigidezze(self.mesh.B[el], self.mesh.w[el], Dt[gp])
        da_fare = np.zeros(len(self.nodi), bool); da_fare[sporche] = True
        q = 0
        for k, nd in enumerate(self.nodi):
            n, ni = nd['n'], nd['ni']
            if nd['figli']:
                f1, f2 = nd['figli']
                if not (da_fare[f1] or da_fare[f2]):
                    continue
                da_fare[k] = True
                F = np.zeros((n, n), order='F')
                for f, m in zip(nd['figli'], nd['m']):
                    F[np.ix_(m, m)] += self.nodi[f]['S']
            else:
                if not da_fare[k]:
                    continue
                nk = len(nd['e'])
                v = K[q:q + nk].reshape(-1)[nd['ok']]; q += nk
                nf = nd['nf']
                F = np.bincount(nd['ij'], v, nf * nf).reshape(nf, nf, order='F')
                if nd['perm'] is not None:
                    F = np.asfortranarray(nd['perm'].T @ (F @ nd['perm']))
            lu, piv, info = dgetrf(F[:ni, :ni])
            if info:
                raise np.linalg.LinAlgError
            X = dgetrs(lu, piv, F[:ni, ni:])[0] if ni < n else np.zeros((ni, 0))
            nd['lu'], nd['piv'], nd['X'], nd['Fbi'] = lu, piv, X, F[ni:, :ni].copy()
            nd['S'] = F[ni:, ni:] - nd['Fbi'] @ X

    def risolvi(self, f):
        f = f.copy() if self.C is None else self.CT @ f
        for nd in self.nodi:                # eliminazione
            y = dgetrs(nd['lu'], nd['piv'], f[nd['i']])[0]
            f[nd['i']] = y
            if len(nd['b']):
                f[nd['b']] -= nd['Fbi'] @ y
        for nd in reversed(self.nodi):      # sostituzione all'indietro
            if len(nd['b']):
                f[nd['i']] -= nd['X'] @ f[nd['b']]
        return f if self.C is None else self.C @ f


class Analisi:
    """gdl imposti = lam * u_imp; `fext` forze costanti sui gdl ridotti."""
    def __init__(self, mesh, mat, fext, u_imp, reaz, solutore='albero',
                 soglia=0., foglia=64, tol=1e-5, soglia_lati=None):
        self.m, self.mat, self.fext, self.reaz, self.tol = mesh, mat, fext, reaz, tol
        self.u_imp = u_imp                  # vettore 2nn, per lam = 1
        self.sol = (Albero(mesh, foglia, soglia, mat.E, soglia_lati is not None, u_imp) if solutore == 'albero'
                    else Completo(mesh, solutore))
        self.soglia_lati = soglia_lati
        self.ng, self.nv = mesh.B.shape[1:3]
        N = self.ng * len(mesh.el)
        self.A = np.repeat(mat.ammorbidimento(mesh.lch), self.ng)
        self.r = np.full(N, mat.ft); self.d = np.zeros(N)
        self.u = np.zeros(mesh.ndof); self.lam = 0.
        self.rif = np.linalg.norm(fext)
        self.its = 0; self.t = dict(materiale=0., fattorizza=0., risolvi=0.)
        self.hist = []; self.storia_d = []; self.tagli = 0; self.time = 0.

    def forze(self, u, lam, secante=False):
        t0 = time.perf_counter()
        m = self.m
        U = lam * self.u_imp
        lib = m.gdl >= 0
        U = np.where(lib, u[np.maximum(m.gdl, 0)], U)
        eps = (m.B @ U[m.edof][:, None, :, None])[..., 0].reshape(-1, self.nv)
        sig, r, d, Dt = self.mat.risposta(eps, self.r, self.A, secante=secante)
        fe = ((sig.reshape(-1, self.ng, 1, self.nv) @ m.B)[:, :, 0] * m.w[:, :, None]).sum(1)
        F = np.bincount(m.edof.ravel(), fe.ravel(), len(m.gdl))
        R = self.fext - np.bincount(m.gdl[lib], F[lib], m.ndof)
        self.t['materiale'] += time.perf_counter() - t0
        return R, r, d, Dt, F

    def passo(self, lam, maxit=25, secante=False):
        u = self.u.copy()
        if self.lam != 0 and self.hist and hasattr(self, 'du') and not secante:
            u = u + self.du * (lam - self.lam) / self.dl   # predittore
        if getattr(self.sol, 'CT', None) is not None:
            u = self.sol.C @ u + self.sol.c0 * lam
        best = prec = np.inf
        for it in range(maxit):
            R, r, d, Dt, F = self.forze(u, lam, secante)
            CT = getattr(self.sol, 'CT', None)
            e = np.linalg.norm(R if CT is None else CT @ R) / self.rif
            if e < self.tol and CT is not None:     # danno arrivato a un lato grosso?
                if self.sol.apri_lati(d.reshape(-1, self.ng).max(1), self.soglia_lati):
                    e = np.linalg.norm(self.sol.CT @ R) / self.rif
                    best = prec = np.inf
            if e < self.tol:
                dl = lam - self.lam
                if dl > 0:
                    self.du, self.dl = u - self.u, dl
                self.u, self.r, self.d, self.lam = u, r, d, lam
                self.hist.append((lam, float(F @ self.reaz), it, time.perf_counter() - self.t0))
                self.storia_d.append(d.reshape(-1, self.ng).max(1).astype(np.float32))
                return True
            if not np.isfinite(e) or (it > 8 and e > 50 * best):
                return False
            best = min(best, e)
            self.its += 1
            t0 = time.perf_counter()
            self.sol.aggiorna(Dt, esatto=e > 0.3 * prec)
            prec = e
            t1 = time.perf_counter()
            u = u + self.sol.risolvi(R)
            self.t['fattorizza'] += t1 - t0; self.t['risolvi'] += time.perf_counter() - t1
        return False

    def carico_iniziale(self, dmin=1/256):
        """Forze costanti a rampa, con passo dimezzato se Newton non converge."""
        F, c, h = self.fext, 0., 1.
        while c < 1:
            x = min(1., c + h)
            self.fext = x * F
            if self.passo(0.):
                c = x
            else:
                h /= 2; self.tagli += 1
                if h < dmin:
                    raise RuntimeError(f'carico iniziale: non converge a {x:.3f}')
        self.fext = F
        self.hist, self.storia_d = self.hist[-1:], self.storia_d[-1:]

    def run(self, lam_max, dl, dl_min=None, verbose=False):
        """Passi fissi sulla griglia k*dl, dimezzati se Newton non converge."""
        t0 = self.t0 = time.perf_counter()
        dl_min = dl_min or dl / 64
        self.carico_iniziale()
        for k in range(1, int(round(lam_max / dl)) + 1):
            meta, h = k * dl, dl
            while self.lam < meta - 1e-9:
                l = min(meta, self.lam + h)
                if self.passo(l):
                    h = min(dl, 2 * h)
                elif h / 2 >= dl_min:
                    h /= 2; self.tagli += 1
                elif self.passo(l, 400, True):
                    self.secanti = getattr(self, 'secanti', 0) + 1
                else:
                    raise RuntimeError(f'non converge a {l:.4f}')
            if verbose:
                print(f'{self.lam:.3f} {self.hist[-1][1]/1e3:.2f} kN its={self.its} '
                      f'tagli={self.tagli}', flush=True)
        self.time = time.perf_counter() - t0
        return self


def pannello(n=128, L=1280., t=250., p=0.5):
    """Base incastrata, testa a rotazione impedita e traslazione orizzontale imposta."""
    g = np.linspace(0, L, n + 1)
    X, Y = np.meshgrid(g, g)
    xy = np.stack([X.ravel(), Y.ravel()], 1)
    k = np.arange(n * (n + 1)).reshape(n, n + 1)[:, :-1].ravel()
    el = np.stack([k, k + 1, k + n + 2, k + n + 1], 1)
    nn = len(xy)
    gdl = np.full(2 * nn, -1)
    top = np.arange(n * (n + 1), nn)
    lib = np.ones(2 * nn, bool)
    lib[:2 * (n + 1)] = False; lib[2 * top] = False; lib[2 * top + 1] = False
    gdl[lib] = np.arange(lib.sum())
    gdl[2 * top + 1] = lib.sum()            # abbassamento unico della testa
    fext = np.zeros(lib.sum() + 1); fext[-1] = -p * L * t
    ui = np.zeros(2 * nn); ui[2 * top] = 1.
    return Mesh(xy, el, t, gdl), fext, ui, ui.copy()


def arco(ns=256, nr=16, Ri=1500., sp_=250., t=500., p=0.05, apertura=np.pi):
    """Arco a tutto sesto: peso proprio amplificato (p, MPa sull'estradosso) e
    allargamento dell'imposta destra. lam = spostamento dell'imposta in mm."""
    th = np.linspace(np.pi / 2 + apertura / 2, np.pi / 2 - apertura / 2, ns + 1)
    r = np.linspace(Ri, Ri + sp_, nr + 1)
    T, R = np.meshgrid(th, r, indexing='ij')
    xy = np.stack([(R * np.cos(T)).ravel(), (R * np.sin(T)).ravel()], 1)
    N = np.arange((ns + 1) * (nr + 1)).reshape(ns + 1, nr + 1)
    el = np.stack([N[:-1, :-1], N[1:, :-1], N[1:, 1:], N[:-1, 1:]], 2).reshape(-1, 4)
    nn = len(xy)
    lib = np.ones(2 * nn, bool)
    for a in (N[0], N[-1]):
        lib[2 * a] = lib[2 * a + 1] = False
    gdl = np.full(2 * nn, -1); gdl[lib] = np.arange(lib.sum())
    f = np.zeros(2 * nn)
    for a, b in zip(N[:-1, -1], N[1:, -1]):
        q = p * t * np.linalg.norm(xy[a] - xy[b]) / 2
        f[2 * a + 1] -= q; f[2 * b + 1] -= q
    ui = np.zeros(2 * nn); ui[2 * N[-1]] = 1.
    fr = np.zeros(lib.sum()); fr[:] = f[lib]
    return Mesh(xy, el, t, gdl), fr, ui, ui.copy()


def pilastro(n=16, nz=None, L=1280., p=0.5, angolo=30., m=4):
    """3D: pilastro tozzo a sezione quadrata L x L, base incastrata, testa rigida
    a rotazione impedita spinta in orizzontale in direzione obliqua."""
    nz = nz or n
    M = Mesh3D(n, nz, L / n, m)
    nn = len(M.xy); top, base = M.ijk[:, 2] == nz, M.ijk[:, 2] == 0
    lib = np.ones((nn, 3), bool); lib[base] = False; lib[top] = False
    gdl = np.full((nn, 3), -1); gdl[lib] = np.arange(lib.sum()); gdl[top, 2] = lib.sum()
    M.imposta(gdl.ravel())
    f = np.zeros(M.ndof); f[-1] = -p * L * L
    ui = np.zeros((nn, 3)); a = np.radians(angolo)
    ui[top, 0], ui[top, 1] = np.cos(a), np.sin(a)
    return M, f, ui.ravel(), ui.ravel().copy()
