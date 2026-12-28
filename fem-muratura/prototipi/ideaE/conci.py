"""Tre modelli di danno nello stesso solutore: 'banda' (crack band locale),
'grad' (gradiente implicito monolitico, Peerlings) e 'conci' (danno uniforme su conci
di lato fisico fisso, pilotato dalla deformazione media; spostamenti su mesh qualsiasi)."""
import time, numpy as np, scipy.sparse as sp
from pypardiso import PyPardisoSolver
from fem_muratura import Materiale, Mesh, pannello, arco
W3 = np.array([1., 1., 2.])

def spettro(s):
    c, R0 = (s[:,0]+s[:,1])/2, (s[:,0]-s[:,1])/2
    R = np.hypot(R0, s[:,2]); Rs = np.maximum(R, 1e-12)
    c2, s2 = np.where(R<1e-12, 1., R0/Rs), np.where(R<1e-12, 0., s[:,2]/Rs)
    return c+R, c-R, R, c2, s2, np.stack([(1+c2)/2, (1-c2)/2, s2/2], 1)

def legge(eps, r, A, mat, ft):
    """sforzo con r assegnato: sig, d, sig+, Dsec, dd/dr, s1, ds1/deps"""
    s = eps @ mat.D; s1, s2, R, c2, st, M1 = spettro(s)
    M2 = np.stack([(1-c2)/2, (1+c2)/2, -st/2], 1)
    p1, p2 = np.maximum(s1,0), np.maximum(s2,0)
    sp_ = p1[:,None]*M1 + p2[:,None]*M2
    ex = np.exp(-A*(r-ft)/ft); d = 1-ft/r*ex; dd = ex*(ft/r**2+A/r)
    Ds = np.broadcast_to(mat.D, (len(s),3,3)).copy()
    a = np.flatnonzero((d>0)&(s1>0))
    if len(a):
        m1, m2 = M1[a], M2[a]
        g = np.where(R[a]>1e-9, (p1[a]-p2[a])/(2*np.maximum(R[a],1e-12)), 1.)
        q = np.stack([-st[a]/2, st[a]/2, c2[a]/2], 1)
        P = m1[:,:,None]*(m1*W3)[:,None] + (s2[a]>0)[:,None,None]*m2[:,:,None]*(m2*W3)[:,None] \
            + (2*g)[:,None,None]*q[:,:,None]*(q*W3)[:,None]
        Ds[a] -= (d[a][:,None,None]*P) @ mat.D
    return s-d[:,None]*sp_, d, sp_, Ds, dd, s1, (M1*W3) @ mat.D

class Modello:
    def __init__(s, geo, mat, tipo, conci=None, lun=40., A=None, tol=1e-5, ft_c=None, lc=None, guida='quad'):
        s.guida = guida
        m, s.fext, s.ui, s.reaz = geo; s.m, s.mat, s.tipo, s.tol = m, mat, tipo, tol
        ne = len(m.el); s.ngp = 4*ne; s.w = m.w.ravel(); s.nu = m.ndof
        a = 1/np.sqrt(3); X = m.xy[m.el]
        g = np.array([(-a,-a),(a,-a),(a,a),(-a,a)])
        s.N = np.array([[(1-x)*(1-y),(1+x)*(1-y),(1+x)*(1+y),(1-x)*(1+y)] for x,y in g])/4
        s.xgp = (s.N @ X).reshape(-1,2)
        ft = mat.ft
        if tipo == 'banda':
            s.ng = 0; s.A = np.repeat(mat.ammorbidimento(m.lch), 4); s.ft = np.full(s.ngp, ft); nr = s.ngp
        elif tipo == 'grad':
            s.ng = len(m.xy); s.A = np.full(s.ngp, A); s.ft = np.full(s.ngp, ft); nr = s.ngp
            G = np.stack([m.B[:,:,0,0::2], m.B[:,:,1,1::2]], 2)       # ne,4,2,4
            Mm = np.einsum('ka,kb,ek->eab', s.N, s.N, m.w); L = np.einsum('ekia,ekib,ek->eab', G, G, m.w)
            s.Mg = Mm + lun**2*L; s.sb = np.zeros(s.ng)
        else:
            s.con = conci; s.ng = conci.max()+1; nr = s.ng
            s.Wc = np.bincount(conci, s.w, s.ng)
            l = np.full(s.ng, lc) if lc else np.sqrt(s.Wc/m.t)
            s.fc = np.full(s.ng, ft) if ft_c is None else ft_c
            x = 2*mat.E*mat.Gf*(s.fc/ft)/s.fc**2   # Gf prop. a ft
            s.Ac = 2*l/(x-l); s.A = s.Ac[conci]; s.ft = s.fc[conci]
            e = np.repeat(np.arange(ne),4); I = np.repeat(conci,8); J = m.egdl[e].ravel()
            ok = J>=0; s.Bm = []
            Bw = m.B.reshape(-1,3,8)*(s.w/s.Wc[conci])[:,None,None]
            for k in range(3): s.Bm.append(sp.csr_matrix((Bw[:,k].ravel()[ok],(I[ok],J[ok])),(s.ng,s.nu)))
        s.r = np.full(nr, ft) if tipo!='conci' else s.fc.copy()
        n = s.nu+s.ng; s.n = n; eg = m.egdl
        if tipo=='grad': eg = np.concatenate([eg, s.nu+m.el],1)
        q = eg.shape[1]; i = np.repeat(eg,q,1).ravel(); j = np.tile(eg,(1,q)).ravel()
        s.ok = (i>=0)&(j>=0); s.i, s.j = i[s.ok], j[s.ok]
        s.u = np.zeros(s.nu); s.lam = 0.; s.d = np.zeros(s.ngp); s.its = s.tagli = 0
        s.hist = []; s.campi = []; s.rif = max(np.linalg.norm(s.fext), 1e-30); s.sol = PyPardisoSolver(); s.sol.set_iparm(8, 2)

    def eps(s, u, lam):
        m = s.m; lib = m.gdl>=0
        U = np.where(lib, u[np.maximum(m.gdl,0)], lam*s.ui)
        return (m.B @ U[m.edof][:,None,:,None])[...,0].reshape(-1,3)

    def valuta(s, u, sb, lam, sec=False):
        m, mat = s.m, s.mat; ep = s.eps(u, lam); s.ep = ep
        if s.tipo=='banda':
            s1, *_ = spettro(ep @ mat.D); r = np.maximum(s.r, s1); rg = r; car = s1>s.r
        elif s.tipo=='grad':
            rn = (sb[m.el] @ s.N.T).ravel(); r = np.maximum(s.r, rn); rg = r; car = rn>s.r
        else:
            em = np.stack([np.bincount(s.con, s.w*ep[:,k], s.ng) for k in range(3)],1)/s.Wc[:,None]
            s1, _,_,_,_, M1 = spettro((em if s.guida=='media' else ep) @ mat.D)
            if s.guida!='media':                      # media quadratica della trazione principale nel concio
                pg = np.maximum(s1,0); s1 = np.sqrt(np.bincount(s.con, s.w*pg**2, s.ng)/s.Wc)
                M1 = M1*(pg*s.w/s.Wc[s.con]/np.maximum(s1,1e-12)[s.con])[:,None]
            r = np.maximum(s.r, s1); rg = r[s.con]; car = s1>s.r
            gc = (M1*W3) @ mat.D
        sig, d, spl, Ds, dd, s1g, ds1 = legge(ep, rg, s.A, mat, s.ft)
        fe = ((sig.reshape(-1,4,1,3) @ m.B)[:,:,0]*m.w[:,:,None]).sum(1)
        F = np.bincount(m.edof.ravel(), fe.ravel(), len(m.gdl)); lib = m.gdl>=0
        R = s.fext - np.bincount(m.gdl[lib], F[lib], s.nu)
        cg = car if s.tipo!='conci' else car[s.con]
        if sec: cg = np.zeros_like(cg)
        v = -(cg*dd)[:,None]*spl                       # dsig/dr
        if s.tipo=='banda': Ds += v[:,:,None]*ds1[:,None]
        ne = len(m.el); Dw = Ds.reshape(ne,4,3,3)*m.w[:,:,None,None]
        Ke = (m.B.transpose(0,1,3,2) @ Dw @ m.B).sum(1)
        R2 = np.zeros(0)
        ae = (v.reshape(ne,4,1,3) @ m.B)[:,:,0]*m.w[:,:,None]        # ne,4,8
        if s.tipo=='grad':
            K = np.zeros((ne,12,12)); K[:,:8,:8] = Ke; K[:,8:,8:] = s.Mg*s.k
            K[:,:8,8:] = np.einsum('eka,kb->eab', ae, s.N)
            be = (ds1*(s1g>0)[:,None]).reshape(ne,4,1,3) @ m.B
            K[:,8:,:8] = -np.einsum('ka,ekb->eab', s.N, be[:,:,0]*m.w[:,:,None])*s.k
            if getattr(mat,'dsr',None) is not None:          # s1 dipende da r tramite lo scorrimento (prova_reale)
                K[:,8:,8:] -= np.einsum('ka,ek,kb->eab', s.N, (mat.dsr*cg*(s1g>0)).reshape(ne,4)*m.w, s.N)*s.k
            q = np.maximum(s1g,0).reshape(ne,4)*m.w
            R2e = q @ s.N - (s.Mg @ sb[m.el][:,:,None])[...,0]
            R2 = np.bincount(m.el.ravel(), R2e.ravel(), s.ng)*s.k; Ke = K
        K = lambda: s.assembla(Ke, ae, None if s.tipo!='conci' else (gc, car, sec))
        return R, R2, r, d, F, K

    def assembla(s, Ke, ae, c):
        V, I, J = Ke.ravel()[s.ok], s.i, s.j
        if c is not None:
            gc, car, sec = c; m = s.m; e = np.repeat(np.arange(len(m.el)),4)
            ii = m.egdl[e].ravel(); jj = np.repeat(s.con,8); vv = ae.reshape(-1); k = (ii>=0)&(vv!=0)
            K = sp.csr_matrix((V,(I,J)),(s.nu,s.nu)); a = sp.csr_matrix((vv[k],(ii[k],jj[k])),(s.nu,s.ng))
            car = car & (not sec)
            if s.guida=='media': b = sum(sp.diags(-gc[:,k]*car) @ s.Bm[k] for k in range(3))
            else:
                bb = -((gc*car[s.con][:,None])[:,None] @ m.B.reshape(-1,3,8))[:,0].ravel(); q = (ii>=0)&(bb!=0)
                b = sp.csr_matrix((bb[q],(jj[q],ii[q])),(s.ng,s.nu))
            return sp.bmat([[K,a],[b,sp.identity(s.ng)]],'csr')
        return sp.csr_matrix((V,(I,J)),(s.n,s.n))

    k = 1e-3
    def passo(s, lam, maxit=25, sec=False):
        u = s.u.copy(); sb = s.sb.copy() if s.tipo=='grad' else np.zeros(0)
        if len(s.hist)>1 and lam>s.lam and not sec and hasattr(s,'du'): u += s.du*(lam-s.lam)/s.dl; sb = sb+s.dsb*(lam-s.lam)/s.dl
        best = np.inf
        for it in range(maxit):
            R, R2, r, d, F, K = s.valuta(u, sb, lam, sec)
            e = np.linalg.norm(R)/s.rif
            if len(R2): e = max(e, np.linalg.norm(R2)/(s.k*s.mat.ft*s.w.sum())*np.sqrt(s.ng)*.1)
            if e<s.tol:
                if lam>s.lam: s.du, s.dsb, s.dl = u-s.u, (sb-s.sb if len(sb) else sb), lam-s.lam
                s.u, s.r, s.d, s.lam = u, r, d, lam
                if len(sb): s.sb = sb
                s.hist.append((lam, float(F@s.reaz), it)); return True
            if not np.isfinite(e) or (not sec and it>8 and e>50*best): return False
            best = min(best, e); s.its += 1
            t=time.perf_counter(); Km = K(); Km.sort_indices(); x = s.sol.solve(Km, np.concatenate([R, R2, np.zeros(s.n-s.nu-len(R2))]))
            u = u+x[:s.nu]
            if len(R2): sb = sb+x[s.nu:]
        return False

    def run(s, lm, dl, dlmin=None, v=False):
        t0 = time.perf_counter(); dlmin = dlmin or dl/64
        F, c, h = s.fext, 0., 1.
        while c<1:
            x = min(1.,c+h); s.fext = x*F
            if s.passo(0.): c = x
            else:
                h /= 2
                if h<1/256: raise RuntimeError('carico iniziale')
        s.fext = F; s.hist = s.hist[-1:]
        for k in range(1, round(lm/dl)+1):
            h = dl
            while s.lam<k*dl-1e-9:
                l = min(k*dl, s.lam+h)
                if s.passo(l): h = min(dl,2*h)
                elif h/2>=dlmin: h /= 2; s.tagli += 1
                elif s.passo(l,400,True): s.sec = getattr(s,'sec',0)+1
                else: raise RuntimeError(f'non converge {l:.4f}')
        s.time = time.perf_counter()-t0; return s

    def mappa(s, g, L=1280., cella=None):
        """danno e deformazione di fessura (per lato cella = apertura, mm) medi su griglia g x g"""
        if cella is None: c = np.minimum((s.xgp/L*g).astype(int), g-1); c = c[:,1]*g+c[:,0]; ng=g*g
        else: c, ng = cella
        st = s.ep @ s.mat.D; s1 = np.maximum(spettro(st)[0],0)
        W = np.bincount(c, s.w, ng); f = lambda q: np.bincount(c, s.w*q, ng)/W
        return f(s.d), f(s.d*s1/s.mat.E)

def conci_pan(xgp, l=160., L=1280., sfalsa=None, dy=0.):
    """corsi di altezza l; sfalsa: scorrimento orizzontale di ciascun corso"""
    j = np.floor((xgp[:,1]+dy)/l).astype(int); o = np.zeros(j.max()+1) if sfalsa is None else sfalsa
    i = np.floor((xgp[:,0]+o[j])/l).astype(int)
    return np.unique(j*1000+i, return_inverse=True)[1]

def storta(n, amp=.12, L=1280.):
    """mesh con linee ruotate (vortice): rotazione massima al centro circa amp*pi*2 rad"""
    M, f, ui, re = pannello(n); x, y = M.xy.T/L
    b = np.sin(np.pi*x)*np.sin(np.pi*y)*4*amp
    xy = np.stack([x-b*(y-.5), y+b*(x-.5)],1)*L
    return Mesh(xy, M.el, M.t, M.gdl), f, ui, re
L1 = lambda a,b: abs(a-b).sum()/abs(b).sum()
