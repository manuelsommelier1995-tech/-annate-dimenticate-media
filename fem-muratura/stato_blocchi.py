"""Quanti blocchi 16x16 aperti hanno il danno fermo? E dove costa l'albero?"""
import sys, collections
import numpy as np
from fem_muratura import *
z = np.load(sys.argv[1]); d = z['d']; h = z['hist']
B = lambda x: x.reshape(-1, 8, 16, 8, 16).any((2, 4)).mean((1, 2))
q = lambda t: np.concatenate([[0], B(np.diff(d, axis=0) > t)])
ap, e3, e6 = B(d > 0), q(1e-3), q(1e-6)
print('u mm | V kN | aperti | evolvono dd>1e-3 | dd>1e-6 | elementi d>0,01')
for u in (.3, .5, .7, .9, 1.1, 1.4):
    k = np.argmin(abs(h[:, 0] - u))
    print(f'{u} | {h[k,1]/1e3:.1f} | {ap[k]:.0%} | {e3[k]:.0%} | {e6[k]:.0%} | {(d[k]>.01).mean():.1%}')
print(f'media sui passi con blocchi aperti: aperti {ap[ap>0].mean():.0%}, evolvono {e3[ap>0].mean():.0%} / {e6[ap>0].mean():.0%}')
A = Albero(pannello(128)[0]); nd = A.nodi; liv = collections.defaultdict(float)
def giu(k, l):
    a = nd[k]['ni']; b = nd[k]['n'] - a
    liv[l] += 2/3*a**3 + 2*a*a*b + 2*a*b*b
    for f in nd[k]['figli']: giu(f, l + 1)
giu(len(nd) - 1, 0); T = sum(liv.values())
print(f'fattorizzazione completa {T/1e6:.0f} Mflop; quota per livello (0=radice):',
      {l: f'{v/T:.0%}' for l, v in sorted(liv.items())})
