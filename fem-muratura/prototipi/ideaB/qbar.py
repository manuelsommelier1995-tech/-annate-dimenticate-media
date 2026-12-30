"""Q9/H27 con 'cella di fessura': spostamenti sempre quadratici e conformi; nelle sottocelle danneggiate la
deformazione diventa  media_cella(eps quadratica) + parte variabile di Q4/H8.  Cosi' la fessura e' larga una cella
(banda di fessura = h) e il patch test vale qualunque sia l'insieme di celle commutate (la media e' conservata).
 qbar: commuta e riequilibra nello stesso passo;  qbp: commuta a fine passo, senza riequilibrio (piu' economico)
 quadh: concorrente ovvio, Q9 normale con lunghezza caratteristica dimezzata."""
import q6g
from q6g import *

class QBar:
    def __init__(self, geo, n, modo, **k):
        m, *self.r = problema(geo, n, 'quad', **k); self.prepara(m, modo)
    def prepara(self, m, modo):
        self.m, self.modo = m, modo
        Bq, wq, x, m.modo = m.B.copy(), m.w.copy(), m.xg.copy(), 'lin'; m.calcola(np.arange(len(m.el))); Bl = m.B
        m.w, m.xg, m.modo = wq, x, 'quad'
        gp = np.array(list(itertools.product(range(4), repeat=m.dim))); self.cel = (gp >= 2) @ 2**np.arange(m.dim)[::-1]
        Bc = Bl.copy()
        for c in range(2**m.dim):
            k = np.flatnonzero(self.cel == c); w = wq[:, k, None, None]
            Bc[:, k] += ((Bq - Bl)[:, k] * w).sum(1, keepdims=True) / w.sum(1, keepdims=True)
        self.Bq, self.Bc = Bq, Bc; m.B = Bq.copy(); m.sano = np.ones((len(wq), 2**m.dim), bool)
        m.commuta, m.calcola = self.commuta, lambda _: self.applica()
    def applica(self): self.m.B = np.where(self.m.sano[:, self.cel][..., None, None], self.Bq, self.Bc)
    def commuta(self, _=None, pigro=False):
        if self.modo == 'qbp' and not pigro: return False
        d = self.an.d.reshape(len(self.m.w), -1)
        n = np.stack([d[:, self.cel == c].max(1) for c in range(self.m.sano.shape[1])], 1) > 0
        if not (n & self.m.sano).any(): return False
        self.m.sano = self.m.sano & ~n
        e = np.flatnonzero(n.any(1)); s = self.m.sano[e][:, self.cel][..., None, None]
        B = self.m.B if pigro else self.m.B.copy(); B[e] = np.where(s, self.Bq[e], self.Bc[e]); self.m.B = B
        return True

_prep = q6g.prepara
def prepara(geo, n, tipo, mat, **k):
    if tipo in ('qbar', 'qbp'):
        q = QBar(geo, n, tipo, **k); a = AnalisiC(q.m, mat, *q.r); q.an = a; a.q = q
        if tipo == 'qbp':
            passo = a.passo
            def nuovo(lam, maxit=25, secante=False):
                ok = passo(lam, maxit, secante)
                if ok and q.commuta(pigro=True): a.sol.B = a.m.B; a.cambi += 1
                return ok
            a.passo = nuovo
        return a
    if tipo == 'quadh':
        m, *r = problema(geo, n, 'quad', **k); m.lchg = m.lchg / 2; return AnalisiC(m, mat, *r)
    return _prep(geo, n, tipo, mat, **k)
q6g.prepara = prepara

if __name__ == '__main__':
    import sys
    q6g.lancia(sys.argv[1], int(sys.argv[2]), sys.argv[3], float(sys.argv[4]), float(sys.argv[5]))
