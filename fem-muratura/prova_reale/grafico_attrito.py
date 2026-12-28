"""Cinque pareti: prova, modello senza attrito, con attrito 0,58 (fissato prima) e 0,4 (scelto dopo). Punti letti a occhio, +-2 kN."""
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
P = {'bassa': ([0, 1.3, 3, 3.5, 4.6, 5.9, 7.2], [0, 63, 83, 75, 67, 60, 50]), 'alta': ([0, 1.3, 2.5, 5, 7.5, 10, 12.5], [0, 37, 49, 60, 67, 68, 73]),
     'J4J5': ([0, .5, 1, 1.5, 2, 2.5, 3, 3.5], [0, 31, 46, 51, 52, 52, 46, 43]), 'J6': ([0, .5, .8, 1.2, 1.9, 2.2, 3.2, 3.7], [0, 56, 70, 73, 71, 61, 59, 55]),
     'J7': ([0, .5, 1, 1.25, 1.5, 2, 2.2, 3], [0, 43, 80, 94, 99, 94, 84, 68])}
T = dict(bassa='Ispra bassa', alta='Ispra alta', J4J5='Eindhoven, poco carico', J6='Eindhoven, carico medio', J7='Eindhoven, carico alto')
F = lambda c: ({'bassa': 'lento_bassa_.02', 'alta': 'crollo_alta_.02'}.get(c, c + '_.02'), f'lento_{c}_.02_mu=.58', f'lento_{c}_.02_mu=.4' + {'bassa': '_cap=60', 'alta': '_cap=50'}.get(c, ''))
plt.rcParams.update({'font.size': 10, 'text.color': '#191919', 'axes.labelcolor': '#666666', 'xtick.color': '#666666', 'ytick.color': '#666666'})
f, A = plt.subplots(2, 3, figsize=(12, 7), sharey=True); A = A.ravel()
for a, c in zip(A, P):
    for n, k, l in zip(F(c), ('#257de0', '#00b894', '#f2a600'), ('modello senza attrito', 'attrito 0,58 (fissato prima)', 'attrito 0,4 (scelto dopo)')):
        q = np.load(f'curve/{n}.npz')['q']; a.plot(q[:, 0], q[:, 1], color=k, lw=2, label=l)
    a.plot(*P[c], color='#191919', lw=2, ls=(0, (4, 2)), marker='o', ms=7, mec='white', mew=1.2, label='prova reale')
    a.set_title(T[c], loc='left', fontsize=11); a.grid(axis='y', color='#e6e6e6', lw=.8); a.set_axisbelow(True); a.spines[['top', 'right', 'left']].set_visible(False)
    a.spines['bottom'].set_color('#bbbbbb'); a.tick_params(length=0); a.set_xlim(0); a.set_ylim(0, 165); a.set_xlabel('spostamento orizzontale (mm)')
for a in (A[0], A[3]): a.set_ylabel('forza orizzontale (kN)')
A[5].axis('off'); A[5].legend(*A[0].get_legend_handles_labels(), loc='center left', frameon=False, fontsize=11)
f.suptitle("L'attrito avvicina il modello alle prove, ma non basta", x=.01, ha='left', fontsize=13); f.tight_layout(rect=(0, 0, 1, .98)); f.savefig('attrito.png', dpi=150)
