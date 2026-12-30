import numpy as np
from commuta import *
rng = np.random.default_rng(1)
def distorci(M, amp):  # sposta i nodi: macro bilineari (nodi medi equispaziati) o generici
    pass
for dim, geo, n in ((2, 'pannello', 8), (3, 'pilastro', 4)):
    for tipo in ('lin', 'quad', 'comm', 'inv', 'q6', 'q9'):
        for curva in (0, 1):
            m, f, ui, re = problema(geo, n, 'lin'); xy = m.xy.copy(); h = 1280 / n
            xy += rng.uniform(-.12, .12, xy.shape) * h * curva
            gr = (n,) * dim; num = (lambda a: a[..., 1] * (n + 1) + a[..., 0]) if dim == 2 else F.Mesh3D(n, n, h).num
            M = MacroMesh(xy, gr, num, 250. if dim == 2 else 1., m.gdl, tipo if tipo in ('lin','quad','comm','inv') else 'lin')
            if tipo in ('comm', 'inv'): M.commuta((rng.random(len(M.el)) < .4) * 1.)
            if tipo == 'q6': con_q6(M)
            if tipo == 'q9': q9_std(M)
            A = rng.standard_normal((dim, dim)) * 1e-5; U = (xy @ A).ravel(); U = np.r_[U, np.zeros(len(M.gdl) - len(U))]
            eps = (M.B @ U[M.edof][:, None, :, None])[..., 0]; mat = Materiale() if dim == 2 else Materiale3D()
            s = eps @ mat.D; fe = ((s[:, :, None] @ M.B)[:, :, 0] * M.w[..., None]).sum(1)
            R = np.bincount(M.edof.ravel(), fe.ravel(), len(M.gdl))
            I = np.r_[np.repeat(((xy > h / 2) & (xy < 1280 - h / 2)).all(1), dim), np.ones(len(M.gdl) - xy.size, bool)]
            # rango K elementare: modi rigidi
            K = F.rigidezze(M.B[:1], M.w[:1], np.broadcast_to(mat.D, (M.B.shape[1],) + mat.D.shape)); ev = np.linalg.eigvalsh(K[0])
            print(dim, tipo, 'distorta' if curva else 'regolare', f'residuo interno {abs(R[I]).max()/abs(R).max():.1e}  var. tensione {np.ptp(s.reshape(-1, s.shape[-1]), axis=0).max()/abs(s).max():.1e}  modi nulli {(ev < 1e-9*ev.max()).sum()}')
# tangente numerica con danno attivo e mesh commutata
for geo, n in (('pannello', 8), ('pilastro', 4)):
    for tipo in ('comm', 'q6'):
        m, f, ui, re = problema(geo, n, tipo); a = AnalisiC(m, Materiale3D() if geo == 'pilastro' else Materiale(), f, ui, re)
        m.commuta((rng.random(len(m.el)) < .4) * 1.)
        u = rng.standard_normal(m.ndof) * .02; v = rng.standard_normal(m.ndof)
        if tipo == 'q6': u[-m.extra:] *= .1; v[-m.extra:] *= .1
        a.r = a.forze(u, .1)[1]; u = 1.05 * u
        R, r, d, Dt, _ = a.forze(u, .1); a.sol.B, a.sol.w = m.B, m.w; a.sol.aggiorna(Dt); h = 1e-7
        num = -(a.forze(u + h * v, .1)[0] - a.forze(u - h * v, .1)[0]) / 2 / h
        print(geo, tipo, 'danneggiati', (d > 0).mean().round(2), 'errore tangente', np.linalg.norm(a.sol.K @ v - num) / np.linalg.norm(num))
