import numpy as np, glob
k=np.arange(1,19)*.05; V=lambda h:np.array([h[np.argmin(abs(h[:,0]-x)),1] for x in k])
D='/home/user/-annate-dimenticate-media/fem-muratura/risultati/pilastro_%d_pardiso_0_0.9_latiNone.npz'
r=V(np.load(D%24)['hist']); o=V(np.load(D%16)['hist']); rr=(576*r-256*o)/320
print('caso, tempo, its, max/medio/finale contro n=24, poi contro Richardson 16-24')
for f in sorted(glob.glob('ris/pilastro_*')):
    z=np.load(f); h=z['hist']; print(f[13:-4].ljust(12),f'{h[-1,3]:6.1f}s {int(z["its"]):4d}', *[f'{x:7.2%}' for q in (r,rr) for x in (abs(V(h)/q-1).max(),abs(V(h)/q-1).mean(),V(h)[-1]/q[-1]-1)])
