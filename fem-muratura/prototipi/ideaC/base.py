import os,sys
for v in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'): os.environ[v]='1'
import numpy as np,time
from fem_muratura import *
geo=sys.argv[1]; R=np.load('rif/pilastro_24_pardiso_0_0.9_latiNone.npz' if geo=='pilastro' else 'rif/pannello_128_pardiso_0_1.4_latiNone.npz')['hist']
print('curva',[(round(h[0],3),round(h[1]/1e3,1)) for h in R[::3]], 'iter rif',R[:,2].sum())
lam=.9 if geo=='pilastro' else 1.4
for a in sys.argv[2:]:
    n,dl=a.split(':');n=int(n);dl=float(dl)
    g=pilastro(n) if geo=='pilastro' else pannello(n)
    A=Analisi(g[0],(Materiale3D if geo=='pilastro' else Materiale)(),*g[1:],solutore='pardiso')
    try: A.run(lam,dl)
    except Exception as e: print(a,'FALLITO',e); continue
    H=np.array(A.hist)
    k=np.arange(1,round(lam/dl)+1)*dl
    v=lambda h:np.interp(k,h[:,0],h[:,1])
    e=abs(v(H)/v(R)-1)
    print(a,'gdl',g[0].ndof,'t %.1f'%A.time,'fatt',A.its,'tagli',A.tagli,'passi',len(H),'errmax %.2f%% fin %.2f%%'%(e.max()*100,e[-1]*100),{x:round(y,1) for x,y in A.t.items()},flush=True)
