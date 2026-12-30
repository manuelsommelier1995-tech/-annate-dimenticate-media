"""Giudizio secondo PROTOCOLLO.md. python giudizio.py [tag]"""
import csv, os, sys, numpy as np
tag = sys.argv[1] if len(sys.argv) > 1 else 'base'; R = [r for r in csv.DictReader(open('pareti.csv'), delimiter=';')]
G = {8: 7, 10: 9, 45: 44, 48: 47}                              # stessi dati di ingresso, prova ripetuta
D = []
for r in R:
    k = int(r['caso']); f = f'ris/{tag}_{G.get(k, k)}.npz'
    if not os.path.exists(f): continue
    q = np.load(f); D.append((k, r['tipo'].startswith('Clay'), r['rottura'], float(r['Vexp']), q['C'][:, 1].max(), float(r['Vmin_autori']), float(r['Vturnsek']), min(float(r['Vfless']), float(r['Vturnsek'])), float(r['Vfless']), str(q['fine'])))
k = np.array([d[0] for d in D]); pieno = np.array([d[1] for d in D]); rot = np.array([d[2] for d in D]); X = np.array([d[3:9] for d in D]); V = X[:, 0]
print('pareti', len(D), '| non arrivate in fondo:', [(d[0], d[9]) for d in D if d[9] != 'fine'])
nomi = ['modello', 'min autori', 'Turnsek', 'min(fless,Turnsek)', 'flessione']; b = k > 2; inc = k >= 44
for n, m in (('TUTTE (3-53): giudizio', b), ('senza 44-53 (ft incoerente nella fonte)', b & ~inc), ('mattoni pieni 31-34', b & pieno), ('rottura F/DSS/HSS', b & (rot != 'TDS') & ~inc), ('rottura TDS', b & (rot == 'TDS') & ~inc)):
    if not m.any(): continue
    print(f'\n{n}, {m.sum()} pareti')
    for i, a in enumerate(nomi, 1):
        q = X[m, i] / V[m]; print('  %-20s errore ass. medio %4.0f%%  media %.2f  dispersione %.2f  sovrastima oltre 20%%: %d' % (a, 100 * np.abs(q - 1).mean(), q.mean(), q.std(ddof=1) / q.mean() if len(q) > 1 else 0, (q > 1.2).sum()))
e = lambda i, m: np.abs(X[m, i] / V[m] - 1); r = np.random.default_rng(0)
for n, m in (('tutte', b), ('senza 44-53', b & ~inc)):
    J = r.integers(0, m.sum(), (5000, m.sum())); print('\nvantaggio del modello, punti % (intervallo 95%),', n)
    for i in (2, 3, 4): d = 100 * (e(i, m) - e(1, m)); print('  contro %-20s %+.0f (%+.0f, %+.0f)' % (nomi[i - 1], d.mean(), *np.quantile(d[J].mean(1), [.025, .975])))
