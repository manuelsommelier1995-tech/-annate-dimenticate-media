"""Tabelle da risultati/: tempi (min e max sui giri) e scarti rispetto al FEM completo."""
import json, sys
import numpy as np
R = [json.loads(l) for l in open('risultati/tempi.jsonl')]
C = [('splu', None), ('pardiso', None), ('albero', None), ('albero', 0.0)]
for geo in ('pannello', 'arco'):
    lam = 1.4 if geo == 'pannello' else 1.0
    hh = {}
    for s, l in C:
        q = [r for r in R if (r['geo'], r['sol'], r['lati']) == (geo, s, l)]
        if not q: continue
        h = np.load(f"risultati/{geo}_{q[0]['n']}_{s}_0_{lam:g}_lati{l}.npz")['hist']; hh[s, l] = h
        rif = hh['splu', None]
        passo = 0.025 if geo == 'pannello' else 0.05
        k = np.arange(1, round(lam / passo) + 1) * passo
        v = lambda h: np.array([h[np.argmin(abs(h[:, 0] - x)), 1] for x in k])
        e = np.abs(v(h) / v(rif) - 1)
        t07 = h[np.argmin(abs(h[:, 0] - lam / 2)), 3]
        T = [r['tempo'] for r in q]
        print(f"{geo:9s}{s:8s} lati={l}  meta'={t07:6.1f}s  fine={min(T):6.1f}-{max(T):6.1f}s  its={q[0]['its']} tagli={q[0]['tagli']}"
              f" secanti={q[0]['secanti']} mat={q[0]['materiale']} fatt={q[0]['fattorizza']} ris={q[0]['risolvi']} rifatte={q[0]['foglie_rifatte']}"
              f" scarto max={e.max():.2%} finale={e[-1]:.2%}")
