"""python confronto.py geometria n solutore soglia foglia lam_max dl [soglia_lati]  -> una riga JSON
(+ risultati/<nome>.npz con curva e danno). Un solo thread per tutti i solutori."""
import os, sys, json
for v in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS'):
    os.environ[v] = '1'
import numpy as np
from fem_muratura import *

def lancia(geo, n, sol, soglia, foglia, lam, dl, salva=None, lati=None):
    g = pilastro(n) if geo == 'pilastro' else pannello(n) if geo == 'pannello' else arco(16 * n, n)
    a = Analisi(g[0], (Materiale3D if geo == 'pilastro' else Materiale)(), *g[1:], solutore=sol, soglia=soglia, foglia=foglia, soglia_lati=lati).run(lam, dl)
    if salva:
        np.savez_compressed(salva, hist=np.array(a.hist), d=np.array(a.storia_d), u=a.u)
    return dict(geo=geo, n=n, gdl=int(g[0].ndof), sol=sol, soglia=soglia, foglia=foglia, lam=lam,
                lati=lati, attivi=getattr(a.sol, 'attivi', None), tempo=round(a.time, 2), its=a.its, passi=len(a.hist), tagli=a.tagli,
                secanti=getattr(a, 'secanti', 0), **{k: round(v, 2) for k, v in a.t.items()},
                foglie_rifatte=round(float(a.sol.rifatti) / max(a.sol.possibili, 1), 3),
                V=round(a.hist[-1][1], 1))

if __name__ == '__main__':
    geo, n, sol, so, fo, lam, dl = sys.argv[1:8]
    os.makedirs('risultati', exist_ok=True)
    lati = float(sys.argv[8]) if len(sys.argv) > 8 else None
    nome = f'risultati/{geo}_{n}_{sol}_{float(so):g}_{float(lam):g}_lati{lati}.npz'
    print(json.dumps(lancia(geo, int(n), sol, float(so), int(fo), float(lam), float(dl), nome, lati)), flush=True)
