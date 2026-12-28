"""Modi incompatibili condensati UNA VOLTA con rigidezza sana (o secante di inizio passo) in una
matrice B modificata: stessi gdl e stessa sparsita' di Q4/H8, nessuna incognita interna.
 q6f: B modificata sempre;  q6s: B modificata solo nelle celle mai danneggiate (commutazione per cella)
 q6d: B ricondensata a inizio passo con la rigidezza secante danneggiata."""
import commuta as C, numpy as np
from commuta import *

class Q6g:
    def __init__(self, m, D, modo):
        q0 = m.B.shape[3]; ndof, gdl, edof, egdl = m.ndof, m.gdl, m.edof, m.egdl
        con_q6(m); self.Bi = m.B[..., q0:]; self.B0 = m.B[..., :q0].copy()
        m.gdl, m.edof, m.egdl, m.ndof, m.extra = gdl, edof, egdl, ndof, 0
        self.modo, ng = modo, m.w.shape[1]
        gp = np.array(list(itertools.product(range(4), repeat=m.dim))); self.cel = ((gp >= 2) @ 2**np.arange(m.dim)[::-1])
        self.D = D; m.B = self.B0.copy(); self.m = m; self.rotta = np.zeros((len(m.w), 2**m.dim), bool)
        self.B1 = self.condensa(np.broadcast_to(D, (*m.w.shape, *D.shape))); m.B = self.B1.copy()
        m.commuta = self.commuta; m.modo = 'q6'; m.calcola = self.ripristina
        m.sano = np.zeros(self.rotta.shape, bool)
    def condensa(self, D):
        w, Bi, B0 = self.m.w, self.Bi, self.B0; ne, ng, nv, na = Bi.shape
        X = (D @ Bi) * w[..., None, None]            # D simmetrica
        X = X.reshape(ne, ng * nv, na).transpose(0, 2, 1)
        Kaa = X @ Bi.reshape(ne, ng * nv, na); Kau = X @ B0.reshape(ne, ng * nv, -1)
        return B0 - (Bi.reshape(ne, ng * nv, na) @ np.linalg.solve(Kaa, Kau)).reshape(B0.shape)
    def applica(self):
        r = self.rotta[:, self.cel]
        self.m.B = np.where(r[..., None, None], self.B0, self.B1)
    def ripristina(self, _):                         # m.sano = copia di ~rotta gestita da AnalisiC
        self.rotta = self.m.sano.copy(); self.applica()
    def commuta(self, _dmax):
        if self.modo != 'q6s': return False
        d = self.an.d.reshape(len(self.m.w), -1)
        n = np.stack([d[:, self.cel == c].max(1) for c in range(self.rotta.shape[1])], 1) > 0
        if not (n & ~self.rotta).any(): return False
        self.rotta |= n; self.m.sano = self.rotta.copy(); self.applica(); return True

def prepara(geo, n, tipo, mat, **k):
    if tipo[:2] == 'q6' and len(tipo) == 3:
        m, f, ui, re = problema(geo, n, 'lin', **k); q = Q6g(m, mat.D, tipo)
        a = AnalisiC(m, mat, f, ui, re); q.an = a; a.q = q
        if tipo == 'q6d':
            passo = a.passo
            def nuovo(lam, maxit=25, secante=False):
                s = a.forze(a.u, a.lam, True)[3].reshape(*m.w.shape, a.nv, a.nv) if a.hist else None
                vecchia = m.B
                if s is not None: m.B = q.condensa((s + s.swapaxes(2, 3)) / 2 + 1e-4 * mat.D); a.sol.B = m.B
                ok = passo(lam, maxit, secante)
                if not ok: m.B = vecchia; a.sol.B = vecchia
                return ok
            a.passo = nuovo
        return a
    m, *r = problema(geo, n, tipo, **k); return AnalisiC(m, mat, *r)

def lancia(geo, n, tipo, lam, dl, mat=None, nome='', **k):
    mat = mat or (Materiale3D() if geo == 'pilastro' else Materiale()); a = prepara(geo, n, tipo, mat, **k); err = ''
    t0 = time.perf_counter()
    try: a.run(lam, dl)
    except RuntimeError as e: err = str(e); a.time = time.perf_counter() - t0
    os.makedirs('ris', exist_ok=True)
    if not err: np.savez_compressed(f'ris/{geo}{nome}_{n}_{tipo}.npz', hist=np.array(a.hist), d=a.d, e=a.fessure(), x=a.m.xg.reshape(-1, a.m.dim), w=a.m.w.ravel(), its=a.its)
    print(f'{geo}{nome} {n} {tipo:5s} gdl={a.m.ndof} its={a.its} tagli={a.tagli} sec={getattr(a,"secanti",0)} cambi={a.cambi} t={a.time:.1f} '
          f'(fatt {a.t["fattorizza"]:.1f} mat {a.t["materiale"]:.1f}) V={a.hist[-1][1]/1e3 if a.hist else 0:.2f} {err}', flush=True)
    return a

if __name__ == '__main__':
    import sys
    lancia(sys.argv[1], int(sys.argv[2]), sys.argv[3], float(sys.argv[4]), float(sys.argv[5]))
