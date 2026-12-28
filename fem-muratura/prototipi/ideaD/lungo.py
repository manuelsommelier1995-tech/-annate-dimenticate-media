import sys,numpy as np
from fessure import *
x=np.arange(1,9.)
if sys.argv[1]=='fem':
    from fem_muratura import pannello,Analisi,Materiale
    for n in map(int,sys.argv[2:]):
        g=pannello(n); a=Analisi(g[0],Materiale(),*g[1:],solutore='pardiso')
        try: a.run(8.,.1)
        except Exception as e: print(e)
        h=np.array(a.hist); print('FEM',n,np.round(h[-1,0],2),np.round(np.interp(x,h[:,0],h[:,1])/1e3,1),a.its,'t',round(a.time,1),flush=True)
else:
    for n in map(int,sys.argv[2:]):
        M=corri('pannello',(n,n),8.,40); C=M.curva(); print('mio',n,np.round(np.interp(x,C[:,0],C[:,1])/1e3,1),M.st,'na',M.na,'t %.1f'%sum(M.t),'res',np.round(M.residuo(),2)); print([((round(x[0]),round(x[1])),float(round(w,2)),round(L)) for x,w,L in M.aperture() if w>.05],flush=True)
