from qbar import *
rng = np.random.default_rng(1)
for dim, n in ((2, 8), (3, 4)):
    geo = 'pannello' if dim == 2 else 'pilastro'; mat = Materiale() if dim == 2 else Materiale3D(); h = 1280 / n
    m, *_ = problema(geo, n, 'lin'); num = (lambda a: a[..., 1] * (n + 1) + a[..., 0]) if dim == 2 else F.Mesh3D(n, n, h).num
    for amp in (0, .1):
        xy = m.xy.copy()
        if amp and dim == 2: xy += rng.uniform(-amp, amp, xy.shape) * h
        if amp and dim == 3: xy += amp * h * np.sin(xy[:, [1, 2, 0]] / 1280 * 3)*0 + xy @ (amp * rng.standard_normal((3, 3)))   # distorsione affine
        M = MacroMesh(xy, (n,) * dim, num, 250. if dim == 2 else 1., m.gdl, 'quad'); q = QBar.__new__(QBar); q.prepara(M, 'qbar')
        M.sano = rng.random(M.sano.shape) < .5; q.applica()
        A = rng.standard_normal((dim, dim)) * 1e-5; U = (xy @ A).ravel(); s = (M.B @ U[M.edof][:, None, :, None])[..., 0] @ mat.D
        R = np.bincount(M.edof.ravel(), ((s[:, :, None] @ M.B)[:, :, 0] * M.w[..., None]).sum(1).ravel(), len(U)); z = m.xy
        I = np.repeat(((z > h / 2) & (z < 1280 - h / 2)).all(1), dim)
        Z = [np.linalg.eigvalsh(F.rigidezze(B[:1], M.w[:1], np.broadcast_to(mat.D, (B.shape[1],) + mat.D.shape))[0]) for B in (q.Bc, M.B)]
        print(dim, 'distorta' if amp else 'regolare', 'patch', abs(R[I]).max() / abs(R).max(), 'tens', np.ptp(s.reshape(-1, s.shape[-1]), axis=0).max() / abs(s).max(), 'modi nulli tutto fessurato', [(e < 1e-9 * e.max()).sum() for e in Z], 'min ev rel', [np.sort(e)[3 * dim - 3] / e.max() for e in Z])
    a = prepara(geo, n, 'qbar', mat); a.m.sano = rng.random(a.m.sano.shape) < .5; a.q.applica()
    u = rng.standard_normal(a.m.ndof) * .02; v = rng.standard_normal(a.m.ndof); a.r = a.forze(u, .1)[1]; u = u * 1.05
    R, r, d, Dt, _ = a.forze(u, .1); a.sol.B = a.m.B; a.sol.aggiorna(Dt); e = 1e-7
    nm = -(a.forze(u + e * v, .1)[0] - a.forze(u - e * v, .1)[0]) / 2 / e; print('tangente', dim, np.linalg.norm(a.sol.K @ v - nm) / np.linalg.norm(nm), 'danneggiati', (d > 0).mean())
# barra tirata (nu=0): energia dissipata / Gf A. Una colonna di celle piu' debole innesca la fessura.
def barra(tipo, nx=16, ny=2, L=640.):
    g = np.stack(np.meshgrid(np.linspace(0, L, nx + 1), np.linspace(0, L * ny / nx, ny + 1)), -1); xy = g.reshape(-1, 2); nn = len(xy)
    lib = np.ones(2 * nn, bool); s = xy[:, 0] < 1; dx = xy[:, 0] > L - 1; lib[2 * np.flatnonzero(s | dx)] = False; lib[1] = False
    gdl = np.full(2 * nn, -1); gdl[lib] = np.arange(lib.sum()); ui = np.zeros(2 * nn); ui[2 * np.flatnonzero(dx)] = 1.
    f = np.zeros(lib.sum()); num = lambda a: a[..., 1] * (nx + 1) + a[..., 0]
    m = MacroMesh(xy, (nx, ny), num, 1., gdl, 'lin' if tipo == 'lin' else 'quad'); mat = Materiale(nu=0.)
    q = None
    if tipo == 'qbar': q = QBar.__new__(QBar); q.prepara(m, 'qbar')
    if tipo == 'quadh': m.lchg = m.lchg / 2
    a = AnalisiC(m, mat, f, ui, ui.copy()); a.rif = 1.
    if q: q.an = a
    xg = m.xg.reshape(-1, 2)[:, 0]; h = L / nx
    m.w = np.where(((xg > 7 * h) & (xg < 8 * h)).reshape(m.w.shape), .97, 1.) * m.w      # sezione ridotta del 3% in una colonna di celle
    t0 = time.perf_counter(); a.t0 = t0; lam = 0; W = 0; hist = [(0., 0.)]; H = .002; fine = 1.2
    while lam < fine:
        l = min(lam + H, fine)
        if a.passo(l): lam = l; hist.append(a.hist[-1][:2]); H = min(.01, H * 1.3)
        else:
            H /= 2
            if H < 1e-6: print('barra', tipo, 'fermo a', lam); break
    hh = np.array(hist); W = np.sum((hh[1:, 1] + hh[:-1, 1]) / 2 * np.diff(hh[:, 0])); W -= hh[-1, 0] * hh[-1, 1] / 2
    print(f'barra {tipo:5s} energia/(Gf A) = {W / (mat.Gf * .97 * L * ny / nx):.3f}  Fmax={hh[:, 1].max():.3f} (teorico {.097 * L * ny / nx:.3f}) punti danneggiati {(a.d > .5).sum()} su {len(a.d)}', flush=True)
for t in ('lin', 'quad', 'quadh', 'qbar'): barra(t)
