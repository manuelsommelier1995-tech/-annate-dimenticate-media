"""Costo di UNA fattorizzazione + soluzione, 3D elastico, un thread."""
import os
for v in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS'): os.environ[v] = '1'
import sys, time
import numpy as np
from fem_muratura import *
for n in map(int, sys.argv[1:]):
    m, f, ui, _ = pilastro(n); mat = Materiale3D()
    D = np.broadcast_to(mat.D, (8 * len(m.el), 6, 6)).copy()
    for nome, S in (('pardiso', lambda: Completo(m, 'pardiso')), ('albero', lambda: Albero(m)),
                    ('albero+facce grosse', lambda: Albero(m, lati=True, u_imp=ui))):
        s = S()
        s.aggiorna(D); s.risolvi(f)          # scalda e analizza
        if nome != 'pardiso': s.Dref = None
        t = time.perf_counter(); s.aggiorna(D); a = time.perf_counter(); s.risolvi(f); b = time.perf_counter()
        r = ''
        if nome != 'pardiso':               # un solo blocco cambiato al centro
            D2 = D.copy(); e = np.flatnonzero(m.blocchi == m.blocchi[len(m.el) // 2 + n * n // 2 + n // 2]); D2.reshape(-1, 8, 6, 6)[e] *= .9
            c = time.perf_counter(); s.aggiorna(D2); r = f' un blocco cambiato {time.perf_counter()-c:.3f}s'
        print(f'n={n} gdl={m.ndof} {nome}: fattorizza {a-t:.3f}s risolvi {b-a:.3f}s{r}', flush=True)
