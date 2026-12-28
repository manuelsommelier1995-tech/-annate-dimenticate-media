"""Caso non usato prima: cubo spinto a 0 gradi, compressione 0,25 MPa; riferimento n=20."""
from salti import *
import sys; sys.argv=['x','pilastro']
from prova import rich
x=griglia('pilastro')
def go(n,tol):
    g=pilastro(n,p=.25,angolo=0.); a=Analisi(g[0],Materiale3D(),*g[1:],solutore='pardiso',tol=tol).run(.9,.05)
    h=np.array(a.hist); return np.array([h[np.argmin(abs(h[:,0]-k)),1] for k in x]),a.storia_d[-1],a.time,a.its
R=go(20,1e-5); print('rif n=20 t=%.1f its=%d'%R[2:],flush=True); e=lambda v:'max %.2f%% fin %.2f%%'%(100*abs(v/R[0]-1).max(),100*abs(v/R[0]-1)[-1])
S={}
for n in (8,12,16):
    for tol in (1e-5,1e-3):
        S[n,tol]=r=go(n,tol); print(n,tol,'t=%.2f its=%d'%r[2:],e(r[0]),'d %.3f'%errD(r[1],'pilastro',n,R[1],20,4),flush=True)
for a,b in ((8,12),(12,16)):
    for tol in (1e-5,1e-3): print('Rich',a,b,tol,'t=%.2f'%(S[a,tol][2]+S[b,tol][2]),e(rich(S[a,tol][0],a,S[b,tol][0],b)))
