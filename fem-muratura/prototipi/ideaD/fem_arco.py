from fem_muratura import *
import sys
for n in map(int,sys.argv[1:]):
    g=arco(16*n,n); a=Analisi(g[0],Materiale(),*g[1:],solutore='pardiso').run(1.,.05); h=np.array(a.hist); d=a.storia_d[-1].reshape(16*n,n)
    np.savez(f'fem_arco_{n}.npz',h=h,d=a.storia_d[-1],u=a.u); print(n,a.m.ndof,'V',np.round(np.interp([0,.25,.5,.75,1],h[:,0],h[:,1])/1e3,3),'its',a.its,'t %.1f'%a.time,'tagli',a.tagli,flush=True)
