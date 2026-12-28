"""Prova contro modello. Punti sperimentali letti a occhio dalle figure 2.21, 2.24, 2.25 della tesi Gatta (circa +-2 kN);
per Ispra (prova ciclica) e' l'inviluppo dei cicli positivi."""
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
P = {'bassa': ([0, 1.3, 3, 3.5, 4.6, 5.9, 7.2], [0, 63, 83, 75, 67, 60, 50]), 'alta': ([0, 1.3, 2.5, 5, 7.5, 10, 12.5], [0, 37, 49, 60, 67, 68, 73]),
     'J': ([0, .5, 1, 1.5, 2, 2.5, 3, 3.5], [0, 31, 46, 51, 52, 52, 46, 43])}
M = dict(bassa='curve/crollo_bassa_.02_n=32.npz', alta='curve/crollo_alta_.02.npz', J='curve/J4J5_.02.npz')
T = dict(bassa='Ispra, parete bassa\ncarico verticale costante', alta='Ispra, parete alta\ncarico verticale costante', J='Eindhoven, J4D e J5D\naltezza bloccata')
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'text.color': '#191919', 'axes.labelcolor': '#666666', 'xtick.color': '#666666', 'ytick.color': '#666666'})
f, A = plt.subplots(1, 3, figsize=(12, 4.3), sharey=True)
for a, k in zip(A, P):
    q = np.load(M[k])['q']; a.plot(q[:, 0], q[:, 1], color='#257de0', lw=2, label='modello'); a.plot(*P[k], color='#f47230', lw=2, marker='o', ms=8, mec='white', mew=1.5, label='prova reale')
    a.set_title(T[k], loc='left', fontsize=11); a.set_xlabel('spostamento orizzontale (mm)'); a.grid(axis='y', color='#e6e6e6', lw=.8); a.set_axisbelow(True)
    a.spines[['top', 'right', 'left']].set_visible(False); a.spines['bottom'].set_color('#bbbbbb'); a.tick_params(length=0); a.set_xlim(0); a.set_ylim(0, 160)
A[0].set_ylabel('forza orizzontale (kN)')
for a, x, y, s, c in ((A[0], 3.15, 93, 'modello: massimo 90', 0), (A[0], 3.0, 42, 'prova: massimo 83', 1), (A[1], 5, 76, 'prova: massimo 73', 1), (A[1], 6, 48, 'modello: massimo 67', 0), (A[2], 1.1, 125, 'modello: 150\ne sale ancora', 0), (A[2], 1.9, 30, 'prova: massimo 51-53', 1)): a.text(x, y, s)
h, l = A[0].get_legend_handles_labels(); f.legend(h, l, loc='upper right', ncol=2, frameon=False); f.suptitle('Il modello regge con carico costante, fallisce con altezza bloccata', x=.01, ha='left', fontsize=13)
f.tight_layout(rect=(0, 0, 1, .97)); f.savefig('confronto.png', dpi=160)
