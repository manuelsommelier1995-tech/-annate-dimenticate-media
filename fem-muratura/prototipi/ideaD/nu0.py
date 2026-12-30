import sys,numpy as np
from fessure import *; from salto import mio,fem
x=np.array([.4,1.4,2.,3.,5.,8.])
if sys.argv[1]=='fem':
    from fem_muratura import pannello,Analisi,Materiale
    for z in sys.argv[2:]:
        n,p,l=z.split(','); g=pannello(int(n)); m=g[0]; a=Analisi(m,Materiale(nu=0.),*g[1:],solutore='pardiso').run(float(l),float(p)); U=np.where(m.gdl>=0,a.u[np.maximum(m.gdl,0)],a.lam*a.u_imp); h=np.array(a.hist); y=x[x<=float(l)]
        print('FEM nu0',z,'t %.1f'%a.time,'V',np.round(np.interp(y,h[:,0],h[:,1])/1e3,1),fem(m,U,int(n)),flush=True)
else:
    for z in sys.argv[2:]:
        n,p,l=z.split(','); n=int(n); l=float(l); M=Modello(Struttura('pannello',(n,n),nu=0.)); t=time.perf_counter(); M.percorri((0,0),(1,0),.25); M.percorri((1,0),(1,l),float(p)/l); C=M.curva(); y=x[x<=l]
        print('mio nu0',z,'t %.1f'%(time.perf_counter()-t),'V',np.round(np.interp(y,C[:,0],C[:,1])/1e3,1),mio(M),'res',np.round(M.residuo(),1),flush=True)
